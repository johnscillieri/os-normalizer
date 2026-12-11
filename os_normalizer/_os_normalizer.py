"""Family detection, parser dispatch, and the public normalize/merge/update API."""

import copy
import re
from collections.abc import Iterable, Mapping
from dataclasses import fields, replace
from datetime import UTC, datetime
from typing import Any

from os_normalizer._constants import PRECISION_ORDER, OSFamily, PrecisionLevel
from os_normalizer._cpe import build_cpe23
from os_normalizer._helpers import (
    INFERRED_CONFIDENCE_CAP,
    OS_RELEASE_KEYS,
    extract_arch_from_text,
    os_release_from_data,
    precision_from_parts,
    update_confidence,
)
from os_normalizer._models import OSData
from os_normalizer._parsers.bsd import match_derivative, parse_bsd
from os_normalizer._parsers.esxi import parse_esxi
from os_normalizer._parsers.linux import distro_alias_in_text, parse_linux
from os_normalizer._parsers.macos import parse_macos
from os_normalizer._parsers.mobile import IOS_WORD_RE, parse_mobile
from os_normalizer._parsers.network import (
    CISCO_IOS_XR_RE,
    MIKROTIK_RE,
    is_cisco_asa,
    is_mikrotik_data,
    is_netgear_text,
    is_panos_text,
    parse_network,
)
from os_normalizer._parsers.solaris import parse_solaris
from os_normalizer._parsers.windows import parse_windows

# ============================================================
# Family detection (orchestrator logic)
# ============================================================
# Mobile user agents mention other platforms ("like Mac OS X", "Linux; Android", vendor names
# such as HUAWEI), so they're recognised before the network/Linux/macOS checks.
IOS_UA_RE = re.compile(r"\b(?:iphone|ipad|ipod|iphone os|ipados)\b|\bcpu os \d+[_.]\d+", re.IGNORECASE)
ANDROID_RE = re.compile(r"\bandroid\b", re.IGNORECASE)
# macOS words, whole: "macos"/"macosx", "mac os x", or "Darwin" with a kernel version ("Darwin 24.0.0",
# CFNetwork's "Darwin/23.2.0", Python's "Darwin-19.6.0-x86_64", "apple-darwin19.6.0") or uname's "Darwin Kernel".
# A bare "darwin" is also an HTTP header value ("X-Powered-By: Darwin") or a surname, and the substring
# "os x" is inside "macos x86_64". Darwin majors have at most two digits, so "Darwin 1859" isn't one.
MACOS_RE = re.compile(r"\bmacosx?\b|\bos x\b|\bdarwin(?:[ /-]?\d{1,2}(?:\.\d+)*\b|\s+kernel\b)", re.IGNORECASE)
# "NT" as a whole word with a version ("NT 6.1", "NT10.0") or a Windows-only word after it
# ("NT kernel", "NT AUTHORITY"). A bare "nt " substring also matched "content ", "client ", "agent ".
WINDOWS_NT_RE = re.compile(r"\bnt(?:\s*\d+\.\d+|\s+(?:kernel|build|server|workstation|authority))\b", re.IGNORECASE)


def detect_family(  # noqa: C901, PLR0911, PLR0912 - ordered first-match rules; the order is the logic
    text: str, data: Mapping[str, Any]
) -> tuple[OSFamily | None, float, dict[str, Any]]:
    """Guess the OS family from lowercased text and data keys: (family, base confidence, evidence)."""
    t = text.lower()
    ev = {}
    if OSFamily.HARMONYOS.value in t:
        ev["hit"] = OSFamily.HARMONYOS.value
        return OSFamily.HARMONYOS, 0.6, ev
    if IOS_UA_RE.search(t):
        ev["hit"] = OSFamily.IOS.value
        return OSFamily.IOS, 0.6, ev
    if ANDROID_RE.search(t):
        ev["hit"] = OSFamily.ANDROID.value
        return OSFamily.ANDROID, 0.6, ev
    # Obvious network signals first. MikroTik: banners, print output ("routerboard: yes") or a REST dict.
    # PAN-OS: sysDescr, SSH, GlobalProtect or "show system info", never the vendor name alone.
    # Cisco ASA's WebVPN portal can be recognised by its cookies alone, with no "cisco" in the text.
    # A ProSAFE switch sysDescr names no vendor ("GS724Tv4 ProSafe ... Smart Switch, 6.3.1.19, B1.0.0.4").
    if (
        MIKROTIK_RE.search(text)
        or is_mikrotik_data(data)
        or is_panos_text(text)
        or is_cisco_asa(text)
        or is_netgear_text(text)
    ):
        ev["hit"] = OSFamily.NETWORK.value
        return OSFamily.NETWORK, 0.7, ev
    if any(
        x in t
        for x in [
            "cisco",
            "nx-os",
            "ios xe",
            "ios-xe",
            "ios xr",
            "ios-xr",
            "junos",
            "juniper web device manager",  # J-Web login page title
            "netscreen",  # ScreenOS: "SSH-2.0-NetScreen"
            "screenos",
            "fortios",
            "fortigate",
            "huawei",
            "vrp",
            "yunshan",
            "versatile routing platform",
            "versatile security platform",
            "netgear",  # a bare "firmware v..." is no network signal: printers and BIOSes say it too (#77)
            "dd-wrt",
        ]
    ):
        # Special handling for 'ios' - if it's just 'ios' without 'cisco', treat as mobile, not network
        if IOS_WORD_RE.search(t) and "cisco" not in t and not CISCO_IOS_XR_RE.search(t):
            ev["hit"] = OSFamily.IOS.value
            return OSFamily.IOS, 0.6, ev

        ev["hit"] = OSFamily.NETWORK.value
        return OSFamily.NETWORK, 0.7, ev
    # VMware ESXi
    if "vmkernel" in t or "vmware esx" in t or " esxi" in t or t.startswith("esxi"):
        ev["hit"] = OSFamily.ESXI.value
        return OSFamily.ESXI, 0.65, ev
    # Solaris / SunOS
    if "sunos" in t or "solaris" in t:
        ev["hit"] = OSFamily.SOLARIS.value
        return OSFamily.SOLARIS, 0.65, ev
    # Linux, including a distro named without the word "Linux" ("openSUSE Leap 15.6", "Pop!_OS 22.04")
    if OSFamily.LINUX.value in t or any(k in data for k in OS_RELEASE_KEYS) or distro_alias_in_text(t):
        ev["hit"] = OSFamily.LINUX.value
        return OSFamily.LINUX, 0.6, ev
    # BSD, including derivatives such as pfSense, TrueNAS CORE or DragonFly (data/bsd.toml).
    if "freebsd" in t or "openbsd" in t or "netbsd" in t or match_derivative(t):
        ev["hit"] = OSFamily.BSD.value
        return OSFamily.BSD, 0.6, ev
    # An os-release file with no other hint in the text. BSDs ship one too.
    osrel = os_release_from_data(data)
    if osrel:
        values = " ".join(str(v) for v in osrel.values()).lower()
        family = OSFamily.BSD if any(b in values for b in ("freebsd", "openbsd", "netbsd")) else OSFamily.LINUX
        ev["hit"] = family.value
        return family, 0.6, ev
    # Windows
    if (
        OSFamily.WINDOWS.value in t
        or WINDOWS_NT_RE.search(t)
        or t.startswith("win")
        or str(data.get("os") or "").strip().lower() == OSFamily.WINDOWS.value
    ):
        ev["hit"] = OSFamily.WINDOWS.value
        return OSFamily.WINDOWS, 0.6, ev
    # Apple
    if MACOS_RE.search(t):
        ev["hit"] = OSFamily.MACOS.value
        return OSFamily.MACOS, 0.6, ev
    if IOS_WORD_RE.search(t):
        ev["hit"] = OSFamily.IOS.value
        return OSFamily.IOS, 0.6, ev
    # Android
    if OSFamily.ANDROID.value in t:
        ev["hit"] = OSFamily.ANDROID.value
        return OSFamily.ANDROID, 0.6, ev
    return None, 0.0, ev


_PARSERS = {
    OSFamily.NETWORK: parse_network,
    OSFamily.WINDOWS: parse_windows,
    OSFamily.MACOS: parse_macos,
    OSFamily.LINUX: parse_linux,
    OSFamily.SOLARIS: parse_solaris,
    OSFamily.ESXI: parse_esxi,
    OSFamily.ANDROID: parse_mobile,
    OSFamily.IOS: parse_mobile,
    OSFamily.HARMONYOS: parse_mobile,
    OSFamily.BSD: parse_bsd,
}


def _check_inputs(func: str, text: object, data: object, *, text_optional: bool = False) -> None:
    """Raise TypeError unless ``text`` is a str (or None when optional) and ``data`` a Mapping or None."""
    if not isinstance(text, str) and not (text_optional and text is None):
        expected = "str or None" if text_optional else "str"
        hint = ""
        if isinstance(text, bytes | bytearray):
            hint = "; decode bytes first, e.g. text.decode('utf-8', 'replace')"
        msg = f"{func}() argument 'text' must be {expected}, not {type(text).__name__}{hint}"
        raise TypeError(msg)
    if data is not None and not isinstance(data, Mapping):
        msg = f"{func}() argument 'data' must be a Mapping or None, not {type(data).__name__}"
        raise TypeError(msg)


def normalize_os(text: str, data: Mapping[str, Any] | None = None) -> OSData:
    """Parse a raw OS string, plus optional structured data (e.g. os_release), into OSData.

    ``text`` must be a str and ``data`` any Mapping (or None); other types raise TypeError. ``data`` is
    only read, never modified. The keys it's read for are listed in the README ("The data mapping").
    """
    _check_inputs("normalize_os", text, data)
    text = text.strip()
    data = data or {}
    t = text.lower()

    p = OSData()

    # Family detection
    fam, base_conf, ev = detect_family(t, data)
    p.family = fam
    p.confidence = max(p.confidence, base_conf)
    p.evidence.update(ev)

    parser = _PARSERS.get(fam) if fam is not None else None
    if parser is not None:
        p = parser(text, data, p)
    else:
        p.precision = PrecisionLevel.UNKNOWN
    # "unknown" means no family was recognized; a parser that found nothing to version ("Cisco IOS",
    # "macOS", "FortiGate") still knows the family, and usually the product.
    if p.family is not None and p.precision == PrecisionLevel.UNKNOWN:
        p.precision = PrecisionLevel.PRODUCT if p.product else PrecisionLevel.FAMILY

    # Fallback arch from text if not already set elsewhere
    if not p.arch:
        p.arch = extract_arch_from_text(text)

    # Populate canonical os_key as CPE 2.3
    try:
        p.os_key = build_cpe23(p)
    except Exception:  # noqa: BLE001 - never fail normalization over the CPE key; leave it unset
        p.os_key = None

    return p


def choose_best_fact(candidates: list[OSData]) -> OSData:
    """Return the candidate with the highest (precision, confidence)."""
    if not candidates:
        msg = "No candidates"
        raise ValueError(msg)
    return sorted(
        candidates,
        key=lambda c: (PRECISION_ORDER.get(_ensure_precision_enum(c.precision), 0), c.confidence),
        reverse=True,
    )[0]


# ============================================================
# Merge/update APIs
# ============================================================


def _score(p: OSData) -> tuple[int, float]:
    return (PRECISION_ORDER.get(_ensure_precision_enum(p.precision), 0), p.confidence)


def _ensure_precision_enum(value: PrecisionLevel | str | None) -> PrecisionLevel:
    if isinstance(value, PrecisionLevel):
        return value
    if value is None:
        return PrecisionLevel.UNKNOWN
    try:
        return PrecisionLevel(str(value))
    except ValueError:
        return PrecisionLevel.UNKNOWN


def _union_unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _inferred_value(p: OSData, field: str) -> object:
    """Return the value an ``evidence["inferred"]`` entry refers to (``version`` covers all its parts)."""
    if field == "version":
        return (p.version_major, p.version_minor, p.version_patch)
    return getattr(p, field, None)


def _inferred(p: OSData) -> dict[str, str]:
    return dict((p.evidence or {}).get("inferred") or {})


def _merge_inferred(r: OSData, a: OSData, b: OSData) -> dict[str, str]:
    """Return the inferences from ``a`` and ``b`` that still apply to the merged result ``r``.

    An inferred field stays inferred unless the merged value didn't come from the inference (the
    other input's value won), or the other input gave the same value without inferring it.
    """
    kept: dict[str, str] = {}
    for src, other in ((a, b), (b, a)):
        other_inferred = _inferred(other)
        for field, reason in _inferred(src).items():
            value = _inferred_value(r, field)
            if value != _inferred_value(src, field):
                continue
            confirmed = _inferred_value(other, field)
            if field not in other_inferred and confirmed not in (None, (None, None, None)) and confirmed == value:
                continue
            kept.setdefault(field, reason)
    return kept


# Field groups for merge_os (issue #80). An input donates identity and host fields only when it describes
# the same OS as the base, and version-bound fields only when its version also agrees.
_IDENTITY_FIELDS = ("family", "vendor", "product", "distro", "kernel_name")
_HOST_FIELDS = ("edition", "arch", "hw_model")
_VERSION_BOUND_FIELDS = ("codename", "channel", "release", "pretty_name", "kernel_version", "build_id")
_VERSION_PARTS = ("version_major", "version_minor", "version_patch")
# Families where a distribution or derivative (distro set) refines the base OS (distro unset).
_DISTRO_FAMILIES = (OSFamily.LINUX, OSFamily.BSD)


def _has_identity(p: OSData) -> bool:
    return p.family is not None or p.product is not None


def _same_os(x: OSData, y: OSData) -> bool:
    """Return True when x and y can describe the same OS, so one may fill in the other's details.

    Different families never are. Within a family, different products are only when one is generic
    (precision "family", e.g. plain "Linux") or one is a distribution/derivative of the other's base
    OS (Linux + Ubuntu, FreeBSD + pfSense).
    """
    if not _has_identity(x) or not _has_identity(y):
        return True
    if x.family is not None and y.family is not None and x.family != y.family:
        return False
    if x.product is None or y.product is None or x.product == y.product:
        return True
    if PrecisionLevel.FAMILY in (_ensure_precision_enum(x.precision), _ensure_precision_enum(y.precision)):
        return True
    family = x.family or y.family
    return family in _DISTRO_FAMILIES and (x.distro is None) != (y.distro is None)


def _same_version(x: OSData, y: OSData) -> bool:
    """Return True when every version part both give agrees (a missing part agrees with anything).

    Builds agree when one contains the other: parsers write the same build differently
    ("+build.1600" from an image name, "7.2.7+build.1600" from a banner).
    """
    for name in _VERSION_PARTS:
        xv, yv = getattr(x, name), getattr(y, name)
        if xv is not None and yv is not None and xv != yv:
            return False
    xb, yb = (str(p.version_build).lower() if p.version_build else None for p in (x, y))
    return xb is None or yb is None or xb in yb or yb in xb


def _merge_evidence(base: OSData, other: OSData | None) -> dict[str, Any]:
    """Independent copy of the base's evidence, with the other input's diagnostic keys it lacks.

    The base wins a diagnostic key both have. ``conflicts`` and ``alt`` from earlier merges are kept
    from both (the base's entry wins a field both name); ``inferred`` is recomputed by the caller.
    """
    out = copy.deepcopy(dict(base.evidence or {}))
    if other is None or not other.evidence:
        return out
    theirs = copy.deepcopy(dict(other.evidence))
    for key in ("conflicts", "alt"):
        prior = {**(theirs.pop(key, None) or {}), **(out.get(key) or {})}
        if prior:
            out[key] = prior
    theirs.pop("inferred", None)
    for key, value in theirs.items():
        out.setdefault(key, value)
    return out


def _fill_fields(
    r: OSData, other: OSData, *, same_os: bool, same_version: bool
) -> tuple[dict[str, list], dict[str, object], set[str]]:
    """Fill r's missing fields from ``other`` where allowed; return (conflicts, alts, filled fields)."""
    conflicts: dict[str, list] = {}
    alts: dict[str, object] = {}
    filled: set[str] = set()
    groups = (
        ((*_IDENTITY_FIELDS, *_HOST_FIELDS), same_os, True),
        (_VERSION_BOUND_FIELDS, same_version, True),
        (("version_build", *_VERSION_PARTS), same_version, False),
    )
    for names, allowed, alt in groups:
        for field in names:
            av, bv = getattr(r, field), getattr(other, field)
            if bv is None or av == bv:
                continue
            if av is None:
                if allowed:
                    setattr(r, field, bv)
                    filled.add(field)
                continue
            conflicts[field] = [av, bv]
            if alt:
                alts[field] = bv
    return conflicts, alts, filled


def _prefer_longer_kernel(  # noqa: PLR0913 - the merge state it updates
    r: OSData, base: OSData, other: OSData, conflicts: dict[str, list], alts: dict[str, object], filled: set[str]
) -> None:
    """Take the other input's kernel_version when it is longer (more specific), e.g. 5.15 -> 5.15.0-122-generic.

    The conflict is then recorded the other way round, so it stays ``[kept, other]`` (issue #103).
    """
    bk, ok = base.kernel_version, other.kernel_version
    if bk and ok and len(ok) > len(bk):
        r.kernel_version = ok
        conflicts["kernel_version"] = [ok, bk]
        alts["kernel_version"] = bk
        filled.add("kernel_version")


def _merge_precision(r: OSData, base: OSData, other: OSData, filled: set[str]) -> None:
    """Set r's precision, confidence and evidence["inferred"] after merging ``other`` into ``base``.

    The base has the higher precision, so it keeps its precision and confidence unless the other
    input contributed: an input that adds nothing (no identity, another OS, or nothing new) can't
    raise either. A filled version part can raise the precision. Inference survives unless the other
    input confirmed the value (issue #73); confirming it lifts the inference cap.
    """
    base_prec = _ensure_precision_enum(base.precision)
    r.precision, r.confidence = base_prec, base.confidence
    if filled:
        r.confidence = max(base.confidence, other.confidence)
    if filled & {"version_build", *_VERSION_PARTS}:
        parts_prec = precision_from_parts(r.version_major, r.version_minor, r.version_patch, r.version_build)
        if PRECISION_ORDER[parts_prec] > PRECISION_ORDER[base_prec]:
            r.precision = parts_prec
    inferred = _merge_inferred(r, base, other)
    changed = filled or len(inferred) < len(_inferred(base)) or r.precision != base_prec
    if changed and r.precision != PrecisionLevel.UNKNOWN:
        update_confidence(r, r.precision)
    if inferred:
        r.evidence["inferred"] = inferred
        r.confidence = min(r.confidence, INFERRED_CONFIDENCE_CAP)
    else:
        r.evidence.pop("inferred", None)


def merge_os(a: OSData, b: OSData) -> OSData:
    """Merge two OSData objects into a new one.

    The input with higher (precision, confidence) is the base, the first one on a tie. The other
    fills in what the base lacks, but only when both can describe the same OS (see _same_os), and
    version parts and the fields tied to them (codename, channel, release, pretty_name,
    kernel_version, build_id) only when their versions also agree. Every field both give differently is recorded
    under evidence["conflicts"] as [kept, other], identity and descriptive fields also under
    evidence["alt"]. Neither input is changed, and the result shares no lists or dicts with them.
    """
    base, other = (a, b) if _score(a) >= _score(b) else (b, a)
    same_os = _same_os(base, other)
    same_version = same_os and _same_version(base, other)
    r = replace(base, like_distros=list(base.like_distros or []))
    r.evidence = _merge_evidence(base, other if same_os else None)
    conflicts, alts, filled = _fill_fields(r, other, same_os=same_os, same_version=same_version)
    if same_version:
        _prefer_longer_kernel(r, base, other, conflicts, alts, filled)
    if same_os and other.like_distros:
        union = _union_unique([*r.like_distros, *other.like_distros])
        if union != r.like_distros:
            r.like_distros = union
            filled.add("like_distros")

    _merge_precision(r, base, other if same_os else OSData(), filled)

    # This merge's conflicts replace earlier entries for the same field.
    if conflicts:
        r.evidence["conflicts"] = {**r.evidence.get("conflicts", {}), **conflicts}
    if alts:
        r.evidence["alt"] = {**r.evidence.get("alt", {}), **alts}

    try:
        r.os_key = build_cpe23(r)
    except Exception:  # noqa: BLE001 - never fail a merge over the CPE key; leave it unset
        r.os_key = None

    return r


def update_os(
    existing: OSData,
    text: str | None = None,
    data: Mapping[str, Any] | None = None,
    *,
    inplace: bool = False,
) -> OSData:
    """Parse new input, merge into existing OSData, and return the result.

    Set inplace=True to mutate the existing instance. ``text`` and ``data`` follow normalize_os's
    rules, except that both may be None.
    """
    _check_inputs("update_os", text, data, text_optional=True)
    incoming = normalize_os(text or "", data or {}) if (text or data) else OSData()
    merged = merge_os(existing, incoming)
    if inplace:
        # Generic copy of dataclass fields with shallow copy for common containers
        for f in fields(OSData):
            val = getattr(merged, f.name)
            if isinstance(val, (dict, list, set)):
                val = copy.copy(val)
            setattr(existing, f.name, val)
        return existing
    return merged


if __name__ == "__main__":
    now = datetime.now(tz=UTC)
    samples: list[dict[str, Any]] = [
        {
            "text": "Windows NT 10.0 build 22631 Enterprise x64",
        },
        {
            "text": "Darwin 24.0.0; macOS Sequoia arm64",
        },
        {
            "text": "Linux host 5.15.0-122-generic x86_64",
            "data": {
                "os_release": (
                    'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy\n'
                    'PRETTY_NAME="Ubuntu 22.04.4 LTS"'
                ),
            },
        },
        {
            "text": (
                "Cisco IOS XE Software, Version 17.9.4a (Amsterdam) C9300-24T, universalk9, "
                "c9300-universalk9.17.09.04a.SPA.bin"
            ),
        },
        {
            "text": "FortiGate-100F v7.2.7 build1600 (GA) FGT_7.2.7-build1600",
        },
        {
            "text": "Cisco Nexus Operating System (NX-OS) Software nxos.9.3.5.bin N9K-C93180YC-FX",
        },
        {
            "text": "Junos: 20.4R3-S3 jinstall-ex-4300-20.4R3-S3.tgz EX4300-48T",
        },
        {
            "text": "Huawei VRP V800R012C00SPC500 S5720-28X-SI-AC",
        },
        {
            "text": "NETGEAR Firmware V1.0.9.88_10.2.88 R7000",
        },
        {
            "text": (
                "Darwin Mac-Studio.local 24.6.0 Darwin Kernel Version 24.6.0: Mon Jul 14 11:30:40 PDT 2025; "
                "root:xnu-11417.140.69~1/RELEASE_ARM64_T6041 arm64"
            ),
        },
    ]

    for s in samples:
        parsed = normalize_os(text=s["text"], data=s.get("data"))
        print("----", s.get("text"))
        print(parsed)
        print()
