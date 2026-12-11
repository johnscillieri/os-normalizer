"""CPE 2.3 generation utilities for OSData.

This aims for pragmatic correctness for common operating systems based on
the fields present in OSData. Exact dictionary matching for all vendors
is out of scope; instead we provide a curated mapping for popular OSes.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from os_normalizer import _datastore as datastore
from os_normalizer._constants import OSFamily

if TYPE_CHECKING:
    from ._models import OSData

# Printable ASCII punctuation other than "-", "." and "_" is quoted with a backslash (NISTIR 7695 6.2).
_ESCAPE_CHARS = set("\\:?*(){}[]!\"#$%&'+,/;<=>@^`|~")
_WHITESPACE_RE = re.compile(r"\s+")


def _escape(s: str | None) -> str:
    """Return ``s`` as a CPE 2.3 formatted-string value: None is ANY ("*"), "" is NA ("-").

    A WFN value holds only printable ASCII with no whitespace (NISTIR 7695 5.3.2), so free text from
    a banner or ``data`` is made to fit: whitespace runs become "_" and other characters (control,
    non-ASCII) are dropped. A value with nothing left is unknown, so ANY.
    """
    if s is None:
        return "*"
    if s == "":
        return "-"
    if s in ("*", "-"):
        # Wildcard or N/A tokens are used verbatim in CPE
        return s
    s = _WHITESPACE_RE.sub("_", s.strip())
    out = []
    for ch in s:
        if ch in _ESCAPE_CHARS:
            out.append("\\" + ch)
        elif ch.isascii() and ch.isprintable():
            out.append(ch)
    return "".join(out) or "*"


def _coerce_family(raw_family: object) -> OSFamily | None:
    """Return ``raw_family`` as an OSFamily, or None if it is empty or not a known family.

    ``OSData.family`` is typed ``OSFamily | None``, but callers may build OSData with a plain string
    such as ``"linux"``; accept those too.
    """
    if isinstance(raw_family, OSFamily):
        return raw_family
    if not raw_family:
        return None
    try:
        return OSFamily(str(raw_family).lower())
    except ValueError:
        return None


def _map_vendor_product(p: OSData) -> tuple[str, str, str]:  # noqa: C901, PLR0911, PLR0912 - one branch per vendor
    """Return (vendor_token, product_token, strategy).

    strategy controls version/update selection rules.
    """
    raw_family = p.family
    family = _coerce_family(raw_family)
    vendor = (p.vendor or "").lower() if p.vendor else None
    product = (p.product or "").lower() if p.product else ""

    # Windows
    if family == OSFamily.WINDOWS:
        vtok = "microsoft"
        prod_map = datastore.tables().windows_cpe_products
        name = _WINDOWS_SP_SUFFIX_RE.sub("", product)
        base = prod_map.get(name) or _windows_slug(name)
        if base in ("windows_10", "windows_11"):
            token = _windows_release_token(p)
            if token:
                base = f"{base}_{token}"
        return vtok, base, "windows"

    # macOS
    if family == OSFamily.MACOS:
        return "apple", "macos", "macos"

    # Linux distros (use distro when present)
    if family == OSFamily.LINUX:
        d = (p.distro or "").lower()
        row = datastore.tables().distros.get(d)
        strategy = (row or {}).get("cpe_strategy", "linux")
        # Listed distros use the NVD-checked tokens from data/linux.toml; os-release CPE_NAME often
        # differs from NVD (SUSE ships "cpe:/o:suse:sles:15:sp6"), so it only covers unlisted distros.
        if row and row.get("cpe_product"):
            return row["cpe_vendor"], row["cpe_product"], strategy
        from_os_release = _vendor_product_from_cpe_name((p.evidence or {}).get("cpe_name"))
        if from_os_release:
            return (*from_os_release, strategy)
        # Generic Linux fallback: the family is known, so an unusable vendor/product gives linux:linux.
        return _token(vendor or "") or "linux", _token(product) or "linux", "linux"

    # BSDs: derivatives (data/bsd.toml) by distro id, then the three base systems
    if family == OSFamily.BSD:
        row = _bsd_derivative_cpe(p)
        if row:
            return row["vendor"], row["product"], "bsd_derivative"
        if product and "freebsd" in product:
            return "freebsd", "freebsd", "freebsd"
        if product and "openbsd" in product:
            return "openbsd", "openbsd", "openbsd"
        if product and "netbsd" in product:
            return "netbsd", "netbsd", "netbsd"
        return vendor or "bsd", product or "bsd", "bsd"

    if family == OSFamily.SOLARIS:
        return "oracle", "solaris", "solaris"

    if family == OSFamily.ESXI:
        # Classic ESX (service console, ended at 4.1) is a separate NVD product.
        return "vmware", "esx" if product == "vmware esx" else "esxi", "esxi"

    # Network OS
    if family == OSFamily.NETWORK:
        if vendor == "cisco":
            if product and ("ios xe" in product or "ios-xe" in product):
                return "cisco", "ios_xe", "ios_xe"
            if product and ("ios xr" in product or "ios-xr" in product):
                return "cisco", "ios_xr", "ios_xe"
            if product and ("nx-os" in product or "nxos" in product):
                return "cisco", "nx-os", "nx_os"
            if product == "asa":
                # NVD moved ASA from part "a" to "o" in 2023: o:cisco:adaptive_security_appliance_software
                return "cisco", "adaptive_security_appliance_software", "asa"
        if vendor == "juniper":
            if product == "screenos":
                return "juniper", "screenos", "screenos"
            return "juniper", "junos_os_evolved" if product == "junos os evolved" else "junos", "junos"
        if vendor == "fortinet":
            return "fortinet", "fortios", "fortios"
        if vendor == "huawei":
            fallback = "yunshan_os" if product and "yunshan" in product else "vrp"
            return "huawei", _huawei_firmware_product(p) or fallback, "vrp"
        if vendor == "netgear":
            return "netgear", _netgear_product(p, product), "firmware"
        if vendor == "dd-wrt":
            return "dd-wrt", "dd-wrt", "ddwrt"
        if vendor == "palo alto networks":
            return "paloaltonetworks", "pan-os", "panos"
        if vendor == "mikrotik":
            return "mikrotik", (product or "routeros").replace(" ", "_"), "routeros"
        return vendor or "network", (product or "firmware").replace(" ", "_"), "firmware"

    # Mobile
    if family == OSFamily.ANDROID:
        return "google", "android", OSFamily.ANDROID.value
    if family == OSFamily.IOS:
        return "apple", "iphone_os", OSFamily.IOS.value
    if family == OSFamily.HARMONYOS:
        return "huawei", "harmonyos", OSFamily.HARMONYOS.value

    # Fallback: every OSFamily returned above, so the family is empty or a string OSFamily doesn't know.
    # With no family, a missing vendor or product gives an empty token and build_cpe23 returns None.
    family_value = str(raw_family).lower() if raw_family else ""
    return (
        _token(vendor or family_value),
        _token(product or family_value),
        family_value,
    )


# SLES 12 and 15 number service packs as the minor version; SLES 16 doesn't use service packs.
_SLES_LAST_SP_MAJOR = 15

# NVD writes ESXi 7.0+ update levels as update_3c; older releases as 3c or the patch bulletin.
_ESXI_UPDATE_PREFIX_SINCE = 7
_ESXI_UPDATE_RE = re.compile(r"^Update (\d+)([a-z]?)$")
_ESXI_LETTER_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?([a-z])$")


def _esxi_version_update(p: OSData) -> tuple[str, str]:
    """NVD form: version is major.minor, the update field carries the release level.

    NVD writes 7.0 and later as ``esxi:7.0:update_3c`` (GA ``-``, lettered patches ``8.0:a``).
    5.x/6.x mostly use the patch bulletin (``esxi:6.7:670-201906002``) and otherwise the bare
    level (``esxi:5.5:3b``). Only an exact release level (evidence["release"], from the
    Alternate Names list) or bulletin is used; an update number alone (``vmware -vl``,
    esxcli) can't tell Update 3 from 3g, so it leaves ``*``.
    """
    maj, minr = p.version_major, p.version_minor
    if maj is None:
        return "*", "*"
    ver = f"{maj}.{minr if minr is not None else 0}"
    ev = p.evidence or {}
    release, bulletin = ev.get("release"), ev.get("bulletin")
    modern = maj >= _ESXI_UPDATE_PREFIX_SINCE
    update = "*"
    if bulletin and not modern:
        update = bulletin.lower().removeprefix("esxi")
    elif release == "GA":
        update = "-"
    elif release and (m := _ESXI_UPDATE_RE.match(release)):
        level = f"{m.group(1)}{m.group(2)}"
        update = f"update_{level}" if modern else level
    elif release and (m := _ESXI_LETTER_RE.match(release)):
        update = m.group(1)
    return ver, update


def _fmt_version(  # noqa: C901, PLR0911, PLR0912, PLR0915 - one branch per CPE strategy
    p: OSData, strategy: str
) -> tuple[str, str, str]:
    """Return (version, update, edition) strings per strategy."""
    maj, minr, pat = p.version_major, p.version_minor, p.version_patch
    build = p.version_build
    edition = (p.edition or "").lower() if p.edition else None

    if strategy == "windows":
        patch = p.version_patch
        if p.version_major is not None and p.version_minor is not None:
            base = f"{p.version_major}.{p.version_minor}"
            if p.version_build:
                ver = f"{base}.{p.version_build}"
                if patch not in (None, 0):
                    ver = f"{ver}.{patch}"
            else:
                ver = base
                if patch not in (None, 0):
                    ver = f"{ver}.{patch}"
        elif p.version_build:
            ver = p.version_build
            if patch not in (None, 0):
                ver = f"{ver}.{patch}"
        else:
            ver = "*"
        return ver, "*", "*"

    if strategy == "ubuntu":
        if maj is not None and minr is not None:
            ver = f"{maj}.{minr:02d}"
        elif maj is not None:
            ver = f"{maj}.00"
        else:
            ver = "*"
        return ver, "*", "*"

    if strategy == "rolling":
        # Rolling releases: VERSION_ID is a snapshot date or package version, not a release (NVD: "-").
        return "*", "*", "*"

    if strategy == "sles" and maj is not None and maj <= _SLES_LAST_SP_MAJOR:
        # NVD: linux_enterprise_server:15:sp6; VERSION_ID 15.6 is 15 SP6, 15.0 is the GA release.
        return str(maj), (f"sp{minr}" if minr else "*"), "*"

    if strategy in ("debian", "rhel", "sles", "opensuse", "fedora", "amazon"):
        if maj is not None and minr is not None and strategy in ("opensuse",):
            ver = f"{maj}.{minr}"
        elif maj is not None:
            ver = str(maj)
        else:
            ver = "*"
        return ver, "*", "*"

    if strategy == "yymm":
        # Year.month releases keep the month's zero: TrueNAS 24.04, 25.10.8 (but 27.0.0 is not a month)
        if maj is None:
            return "*", "*", "*"
        ver = str(maj) if minr is None else f"{maj}.{minr:02d}" if 1 <= minr <= 12 else f"{maj}.{minr}"  # noqa: PLR2004 - months
        return (f"{ver}.{pat}" if pat is not None and minr is not None else ver), "*", "*"

    if strategy == "macos":
        ver = f"{maj}.{minr if minr is not None else 0}" if maj is not None else "*"
        if maj is not None and minr is not None and pat is not None:
            ver = f"{ver}.{pat}"
        return ver, "*", "*"

    if strategy == "junos":
        # NVD: junos:21.4:r3-s3, X trains junos:15.1x49:d170; never the ".4" build number.
        if maj is None or minr is None:
            return "*", "*", "*"
        ev = p.evidence or {}
        return f"{maj}.{minr}{ev.get('train', '').lower()}", ev.get("release", "").lower() or "*", "*"

    if strategy == "screenos":
        # NVD: screenos:6.3.0:r12
        if maj is None or minr is None or pat is None:
            return "*", "*", "*"
        return f"{maj}.{minr}.{pat}", (p.evidence or {}).get("release") or "*", "*"

    if strategy in ("ios_xe", "nx_os"):
        # Prefer build if present; else compose from parts
        if build:
            ver = build.lower()
        elif maj is not None:
            if minr is not None and pat is not None:
                ver = f"{maj}.{minr}.{pat}"
            elif minr is not None:
                ver = f"{maj}.{minr}"
            else:
                ver = f"{maj}"
        else:
            ver = "*"
        return ver, "*", (edition or "*")

    if strategy == "asa":
        # NVD writes ASA versions dotted: 9.16(4)19 -> 9.16.4.19, interim 9.12(4.37) -> 9.12.4.37
        return (".".join(re.findall(r"\d+", build)) if build else "*"), "*", "*"

    if strategy == "esxi":
        return (*_esxi_version_update(p), "*")

    if strategy == "solaris":
        if maj is not None:
            ver = str(maj)
            if minr is not None:
                ver = f"{ver}.{minr}"
                if pat is not None:
                    ver = f"{ver}.{pat}"
        else:
            ver = "*"
        update = build or "*"
        return ver, update, "*"

    if strategy == "freebsd":
        # NVD: freebsd:14.1:p5, freebsd:14.0:beta5, freebsd:13.2:rc3, freebsd:14.0:rc4-p1
        ver = (f"{maj}.{minr}" if minr is not None else str(maj)) if maj is not None else "*"
        channel = (p.channel or "").lower()
        prerelease = channel if channel.startswith(("alpha", "beta", "rc")) else None
        update = "-".join(x for x in (prerelease, build) if x) or "*"
        return ver, update, "*"

    if strategy == "bsd_derivative":
        # NVD: pfsense:2.4.4:p1, pfsense_plus:24.11, truenas_firmware:13.0:u6.1, opnsense:24.1.5
        width = int((_bsd_derivative_cpe(p) or {}).get("minor_width", 1))
        minor = f"{minr:0{width}d}" if minr is not None else None
        ver = ".".join(str(x) for x in (maj, minor, pat) if x is not None) if maj is not None else "*"
        channel = (p.channel or "").lower()
        prerelease = channel if channel.startswith(("alpha", "beta", "rc")) else None
        update = "-".join(x for x in (prerelease, build.lower() if build else None) if x) or "*"
        return ver, update, "*"

    if strategy == "fortios":
        if maj is not None and minr is not None and pat is not None:
            ver = f"{maj}.{minr}.{pat}"
        elif build:
            # Fallback if only build available
            ver = build.split("+")[0]
        else:
            ver = "*"
        return ver, "*", "*"

    if strategy == "vrp":
        # NVD writes Huawei versions in lowercase, complete: v200r011c10spc500
        return (build.lower() if build else "*"), "*", "*"

    if strategy == "routeros":
        # NVD: routeros:6.49.18:*, pre-releases routeros:7.0:beta3 / routeros:6.42:rc11
        if maj is None or minr is None:
            return "*", "*", "*"
        ver = f"{maj}.{minr}" if pat is None else f"{maj}.{minr}.{pat}"
        return ver, (p.evidence or {}).get("prerelease") or "*", "*"

    if strategy == "panos":
        # NVD: pan-os:10.2.7:h3, base release pan-os:10.2.7:-. No hotfix in the text leaves "*".
        if maj is None or minr is None:
            return "*", "*", "*"
        ver = f"{maj}.{minr}" if pat is None else f"{maj}.{minr}.{pat}"
        return ver, (p.evidence or {}).get("hotfix") or "*", "*"

    if strategy == "ddwrt":
        # NVD versions DD-WRT by SVN revision alone (cpe:2.3:o:dd-wrt:dd-wrt:48599).
        return (p.evidence or {}).get("revision") or "*", "*", "*"

    if strategy == "firmware":
        if build:
            ver = build
        elif maj is not None:
            if minr is not None and pat is not None:
                ver = f"{maj}.{minr}.{pat}"
            elif minr is not None:
                ver = f"{maj}.{minr}"
            else:
                ver = f"{maj}"
        else:
            ver = "*"
        return ver, "*", "*"

    if strategy == "harmonyos":
        if maj is not None:
            if minr is not None and pat is not None:
                ver = f"{maj}.{minr}.{pat}"
            elif minr is not None:
                ver = f"{maj}.{minr}"
            else:
                ver = f"{maj}"
        else:
            ver = "*"
        update = build or "*"
        return ver, update, "*"

    # Generic fallback
    if build:
        ver = build
    elif maj is not None:
        if minr is not None and pat is not None:
            ver = f"{maj}.{minr}.{pat}"
        elif minr is not None:
            ver = f"{maj}.{minr}"
        else:
            ver = f"{maj}"
    else:
        ver = "*"
    return ver, "*", "*"


def _bsd_derivative_cpe(p: OSData) -> dict[str, Any] | None:
    """CPE part/vendor/product of a BSD derivative (data/bsd.toml), or None for FreeBSD/OpenBSD/NetBSD."""
    row = datastore.tables().bsd_derivative_ids.get((p.distro or "").lower())
    if not row:
        return None
    legacy = row.get("cpe_legacy")
    if legacy and p.version_major is not None and p.version_major < legacy["below"]:
        return {"part": legacy["part"], "vendor": legacy["vendor"], "product": legacy["product"]}
    return {
        "part": row.get("cpe_part", "o"),
        "vendor": row["cpe_vendor"],
        "product": row["cpe_product"],
        "minor_width": row.get("cpe_minor_width", 1),
    }


def _cpe_part(p: OSData) -> str:
    """CPE part: "o" (operating system), except BSD appliances NVD lists as applications ("a")."""
    family = str(p.family.value if isinstance(p.family, OSFamily) else p.family or "").lower()
    if family == OSFamily.BSD.value and (row := _bsd_derivative_cpe(p)):
        return row["part"]
    return "o"


def _token(value: str) -> str:
    """CPE vendor/product token: lowercase, runs of spaces and punctuation as one underscore.

    Empty when nothing usable is left; build_cpe23 then returns None rather than a placeholder.
    """
    return "_".join(re.split(r"[^a-z0-9._-]+", value.lower())).strip("_")


# CPE_NAME parsing follows NISTIR 7695 (CPE Naming 2.3): section 6.1 (URI binding, "cpe:/") and
# section 6.2 (formatted string binding, "cpe:2.3:"). https://doi.org/10.6028/NIST.IR.7695
_FS_COMPONENTS = 11  # part through other
_URI_COMPONENTS = 7  # part through language
_FS_PUNC = frozenset("!\"#$%&'()+,/:;<=>@[]^`{|}~")
# A quoted character: punctuation, the escape and wildcard characters, and the "." "-" "_" that
# unbind_fs (section 6.2.3) also accepts quoted.
_FS_QUOTABLE = _FS_PUNC | frozenset("\\*?.-_")
# The percent forms decode() accepts (section 6.1.3.2): punctuation plus "*" "?" "\"; %01/%02 are wildcards.
_URI_PCT = frozenset(f"%{ord(c):02x}" for c in _FS_PUNC | frozenset("\\*?"))
_PLAIN = re.compile(r"[a-z0-9._-]")


def _split_fs(body: str) -> list[str] | None:
    """Split formatted-string components on unquoted colons; None for a dangling backslash."""
    parts, cur, i = [], [], 0
    while i < len(body):
        ch = body[i]
        if ch == "\\":
            if i + 1 == len(body):
                return None
            cur.append(body[i : i + 2])
            i += 2
            continue
        if ch == ":":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _unquote_fs(value: str) -> str | None:
    """Literal value of a formatted-string vendor/product; None if not one concrete value.

    ANY ("*"), NA ("-"), unquoted wildcards and characters the grammar requires to be quoted are
    rejected rather than guessed at.
    """
    if value in ("", "*", "-"):
        return None
    out, i = [], 0
    while i < len(value):
        ch = value[i]
        if ch == "\\":
            nxt = value[i + 1]  # _split_fs guarantees a following character
            if nxt not in _FS_QUOTABLE:
                return None
            out.append(nxt)
            i += 2
        elif _PLAIN.fullmatch(ch):
            out.append(ch)
            i += 1
        else:  # unquoted "*" / "?" wildcard, punctuation, whitespace or non-ASCII
            return None
    return "".join(out)


def _decode_uri(value: str) -> str | None:
    """Literal value of a URI vendor/product; None for ANY (""), NA ("-"), wildcards or bad encoding."""
    if value in ("", "-"):
        return None
    out, i = [], 0
    while i < len(value):
        ch = value[i]
        if ch == "%":
            form = value[i : i + 3]
            if form not in _URI_PCT:  # includes the %01/%02 wildcards and truncated forms
                return None
            out.append(chr(int(form[1:], 16)))
            i += 3
        elif _PLAIN.fullmatch(ch) or ch == "~":
            out.append(ch)
            i += 1
        else:
            return None
    return "".join(out)


def _vendor_product_from_cpe_name(cpe_name: str | None) -> tuple[str, str] | None:
    r"""Literal (unquoted) vendor/product of an os-release CPE_NAME, for an OS ("o") part.

    Accepts the CPE 2.2 URI binding ('cpe:/o:v:p:…', percent-encoded) and the 2.3 formatted string
    ('cpe:2.3:o:v:p:…', backslash-quoted). Delimiters inside a value stay in it: 'acme\:labs' and
    'acme%3alabs' both give 'acme:labs', which build_cpe23 quotes again exactly once.

    Only vendor and product are read. Components after the product may be missing (Amazon Linux
    2023 ships 'cpe:2.3:o:amazon:amazon_linux:2023'), but a name with too many components, a
    malformed escape, or a vendor/product that is empty, ANY, NA, a wildcard pattern or not valid
    for its binding gives None, so a shifted or ambiguous token is never taken for a product.
    """
    text = (cpe_name or "").strip().lower()
    if text.startswith("cpe:2.3:"):
        parts, limit, unquote = _split_fs(text[len("cpe:2.3:") :]), _FS_COMPONENTS, _unquote_fs
    elif text.startswith("cpe:/"):
        parts, limit, unquote = text[len("cpe:/") :].split(":"), _URI_COMPONENTS, _decode_uri
    else:
        return None
    # At least part, vendor and product; never more components than the binding has.
    if parts is None or not 3 <= len(parts) <= limit or parts[0] != "o":  # noqa: PLR2004
        return None
    vendor, product = unquote(parts[1]), unquote(parts[2])
    # A lone quoted "*" or "-" ('\*', '%2a') is a literal, but _escape writes it back as ANY / NA.
    if vendor is None or product is None or {vendor, product} & {"*", "-"}:
        return None
    return vendor, product


_WINDOWS_SP_SUFFIX_RE = re.compile(r"\s+sp\d+$")
_WINDOWS_NAME_RE = re.compile(r"^windows(?: server)? \d+(?: r2)?$")


def _windows_slug(product: str) -> str:
    """CPE token for a Windows name not in the data file ('windows server 2031' -> 'windows_server_2031')."""
    if _WINDOWS_NAME_RE.match(product):
        return product.replace(" ", "_")
    return "windows"


def _windows_release_token(p: OSData) -> str | None:
    """Feature-update suffix of the Windows 10/11 CPE product (windows_11_23h2), from release or the build."""
    t = datastore.tables()
    release = (p.release or "").lower()
    if release in t.windows_releases:
        return release

    vb = p.version_build
    if vb and vb.isdigit():
        build = int(vb)
        for lo, hi, _product, marketing in t.windows_client_builds:
            if lo <= build <= hi and marketing:
                token = marketing.split("/")[-1].lower()
                if token:
                    return token

    return None


def _netgear_product(p: OSData, product: str) -> str:
    """NVD's Netgear product: per model (r7000_firmware, gs110tp_firmware), or readynas_os (#147).

    NVD has no netgear:firmware product; it stays only for banners without a model.
    """
    if product == "readynas os":
        return "readynas_os"
    if p.hw_model:
        return f"{p.hw_model.lower()}_firmware"
    return "firmware"


def _huawei_firmware_product(p: OSData) -> str | None:
    """NVD product for a Huawei device: '<series>_firmware' (S5720-28X-SI-AC -> s5700_firmware).

    Candidates come from the series in the version line, then the exact model; the first that NVD
    knows (data/huawei.toml) wins, otherwise the most specific candidate is used. A series that is
    only a name ("ATN", "Eudemon") comes after the model, so ATN910B gives atn910b_firmware.
    Editions (S5720-28X-EI) are ignored on purpose: NVD files current releases under the family
    (s5700_firmware), and its edition products (s5720ei_firmware) only list old releases.
    """
    t = datastore.tables()
    series = (p.evidence or {}).get("series")
    sources = [series, p.hw_model]
    if series and series.upper().replace(" ", "") in {prefix.upper() for prefix, _cpe in t.huawei_series}:
        # The series is only a name ("ATN", "Eudemon"): the exact model is more specific (ATN910B -> atn910b).
        sources.reverse()
    candidates: list[str] = []
    for model in sources:
        for cand in _huawei_candidates(model, t.huawei_series):
            if cand not in candidates:
                candidates.append(cand)
    for cand in candidates:
        if f"{cand}_firmware" in t.huawei_firmware:
            return f"{cand}_firmware"
    return f"{candidates[0]}_firmware" if candidates else None


def _huawei_candidates(model: str | None, series: tuple[tuple[str, str], ...]) -> list[str]:
    if not model:
        return []
    upper = model.upper().replace(" ", "")  # "NetEngine 8000" -> NETENGINE8000
    found = None
    for prefix, cpe in series:  # longest prefix first
        if upper == prefix.upper():
            return [cpe.rstrip("_")]  # the series is just the prefix: "SBC", "ATN"
        m = re.match(rf"{re.escape(prefix.upper())}(\d+)([A-Z]*\d*)", upper)
        if m:
            found = (cpe, m)
            break
    if found is None:
        return []
    cpe_prefix, m = found
    digits, suffix = m.group(1), m.group(2).lower()
    base = f"{cpe_prefix}{digits}"
    out = []
    if suffix:
        out.append(base + suffix)  # cloudengine_6850ei, usg6000v1, ne40e
        trimmed = suffix.rstrip("0123456789")
        if trimmed and trimmed != suffix:
            out.append(base + trimmed)  # usg6000v
    out.append(base)
    # Round down to tens, then hundreds, ... keeping two leading digits: 5735 -> 5730, 5700
    for k in range(1, len(digits) - 1):
        rounded = digits[:-k] + "0" * k
        if f"{cpe_prefix}{rounded}" not in out:
            out.append(f"{cpe_prefix}{rounded}")
    return out


def _cpe_target_hw(arch: str | None) -> str:
    if not arch:
        return "*"
    a = arch.lower()
    if a in ("x86_64", "amd64"):
        return "x64"
    if a in ("x86", "i386", "i686"):
        return "x86"
    if a in ("arm64", "aarch64"):
        return "arm64"
    if a.startswith("arm"):
        return "arm"
    return a


def build_cpe23(p: OSData) -> str | None:
    """Build a cpe:2.3 string from an OSData instance.

    Returns None when the vendor or product is unknown: a placeholder such as
    ``cpe:2.3:o:unknown:unknown`` would look like a real CPE and group every unrecognized host
    under one key. A known family with no product still gets its family key (``linux:linux``).
    """
    part = _cpe_part(p)
    vendor, product, strategy = _map_vendor_product(p)
    if not vendor or not product:
        return None
    version, update, edition = _fmt_version(p, strategy)

    # Always lower-case vendor/product tokens; keep version/update as-is case except we lowered some above
    vendor_token = _escape(vendor.lower())
    product_token = _escape(product.lower())
    version_token = _escape(version)
    update_token = _escape(update)
    edition_token = _escape(edition)

    fields = [
        "cpe:2.3",
        part,
        vendor_token,
        product_token,
        version_token,
        update_token,
        edition_token,
        "*",  # language
        "*",  # sw_edition
        "*",  # target_sw
        _escape(_cpe_target_hw(getattr(p, "arch", None))),  # target_hw
        "*",  # other
    ]
    return ":".join(fields)
