"""Linux specific parsing logic (refactored)."""

import re
from collections.abc import Mapping
from typing import Any

from os_normalizer import _datastore as datastore
from os_normalizer._constants import PrecisionLevel
from os_normalizer._helpers import mark_inferred, os_release_from_data, update_confidence
from os_normalizer._models import OSData

# Regex patterns used only by the Linux parser
KERNEL_RE = re.compile(
    # The scan after the keyword stops at the next keyword, so repeated keywords stay linear (#176).
    r"\b(kernel|uname)\b(?:(?!\b(?:kernel|uname)\b).)*?\b(\d+\.\d+(?:\.\d+)?(?:-\S+)?)",
    re.IGNORECASE,
)
_VERSION_ID_PART_RE = re.compile(r"\d{1,9}")
# "Linux <release>"; the suffix may carry "+" ("6.12.113-production+truenas", "5.10.142+truenas").
LINUX_VER_FALLBACK_RE = re.compile(
    r"\bLinux\b(?:(?!\bLinux\b)[^\n])*?\b(\d+\.\d+(?:\.\d+)?(?:[-+][A-Za-z0-9._+-]*[A-Za-z0-9])?)\b",
    re.IGNORECASE,
)


def parse_linux(text: str, data: Mapping[str, Any], p: OSData) -> OSData:
    """Populate an OSData instance with Linux-specific details."""
    p.kernel_name = "linux"

    osrel = os_release_from_data(data)

    # 1) A distro named in the text, and where its release number sits
    named = _distro_named_in_text(text)

    # 2) Kernel version, ignoring the distro's own release ("Rocky Linux 9.3" is not kernel 9.3)
    p.kernel_version = _extract_kernel_version(text, named[1] if named else None)

    # 3) Apply os-release information when present, else the distro named in the text or a kernel tag
    inferred = None
    if not osrel:
        if named:
            osrel, source = named[0], "text"
        else:
            osrel, source, inferred = _distro_from_kernel_tag(p.kernel_version)
        if osrel:
            p.evidence["distro_source"] = source
    if osrel:
        _apply_os_release(osrel, p)
    else:
        p.product = p.product or "Linux"
        p.precision = PrecisionLevel.FAMILY

    update_confidence(p, p.precision)
    if inferred:
        mark_inferred(p, "distro", inferred)
    return p


# `uname -a`: "Linux <hostname> <kernel release>". The release has a third number or a suffix
# ("6.1.0-18-amd64", "5.15.0-122-generic"), which tells it apart from "Linux Mint 21.3".
UNAME_HOST_RE = re.compile(r"^(\s*linux\s+)\S+\s+(?=\d+\.\d+(?:\.\d|-))")
# A PRETTY_NAME parenthetical naming an edition or image ("Workstation Edition", "Container Image"),
# not a release codename.
VARIANT_LABEL_RE = re.compile(r"\b(?:edition|image|spin)$", re.IGNORECASE)


def _version_pattern(alias: str) -> re.Pattern[str]:
    # "<alias> [linux|server|release|lts|os ...] [v]<version>", e.g. "Red Hat Enterprise Linux release 9.4"
    return re.compile(
        rf"(?<!\w){re.escape(alias)}(?!\w)(?:[\s-]+(?:linux|server|release|lts|os))*[\s-]*v?(\d{{1,9}}(?:\.\d{{1,9}}){{0,2}})?\b",
        re.IGNORECASE,
    )


def distro_alias_in_text(text: str) -> bool:
    """Return True when the text names a known Linux distribution ("openSUSE Leap 15.6", "Pop!_OS 22.04")."""
    tl = text.lower()
    for alias, row in datastore.tables().distro_aliases:
        if "min_major" in row:
            # Without "Linux" in the text only a Linux-era release names it: "TrueNAS-25.10" is Linux,
            # "TrueNAS-13.0" is the FreeBSD-based CORE.
            m = _version_pattern(alias).search(tl)
            if m and _release_allowed(row, m.group(1)):
                return True
        elif _alias_re(alias).search(tl):
            return True
    return False


def _release_allowed(row: dict[str, Any], version: str | None) -> bool:
    """Check a release against the row's min_major (no release fails)."""
    if "min_major" not in row:
        return True
    return bool(version) and int(version.split(".")[0]) >= int(row["min_major"])


def _alias_re(alias: str) -> re.Pattern[str]:
    # Word boundaries only where the alias starts/ends with a word character ("pop!_os" ends in one).
    return re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)")


def _distro_named_in_text(text: str) -> tuple[dict[str, Any], tuple[int, int] | None] | None:
    """Build os-release-like fields from a distro named in free text.

    Returns (fields, span), where span is where the distro's release number sits in `text` (None without one).
    """
    # In `uname -a` output the 2nd field is the hostname ("Linux debian 6.1.0-18-amd64"); blank it so a
    # host named after a distro isn't read as one, and its kernel version as the distro version.
    # Blanking (not deleting) keeps match offsets valid in `text`.
    tl = UNAME_HOST_RE.sub(lambda m: m.group(1) + " " * (m.end() - m.end(1)), text.lower())
    for alias, row in datastore.tables().distro_aliases:
        m = _version_pattern(alias).search(tl)
        if not m:
            continue
        fields = {"ID": row["id"], "NAME": row.get("name", row["id"])}
        if re.search(r"\blts\b", tl):
            fields["PRETTY_NAME"] = f"{fields['NAME']} {m.group(1) or ''} LTS".replace("  ", " ")
        version = _with_service_pack(row, m.group(1), tl[m.end() :])
        if version:
            fields["VERSION_ID"] = version
            codename = _codename_for(row, version)
            if codename:
                fields["VERSION_CODENAME"] = codename
        return fields, (m.span(1) if m.group(1) else None)
    return None


def _distro_from_kernel_tag(kernel_version: str | None) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Build os-release-like fields from a kernel release tag ("5.14.0-362.el9" is RHEL 9).

    Returns (fields, source, inferred_reason).
    """
    tables = datastore.tables()
    if kernel_version:
        for tag in tables.kernel_tags:
            km = re.search(rf"[.-]{re.escape(tag['tag'])}(\d+)(?:[._]|$)", kernel_version)
            if km and tag["distro"] in tables.distros:
                row = tables.distros[tag["distro"]]
                fields = {"ID": row["id"], "NAME": row.get("name", row["id"]), "VERSION_ID": km.group(1)}
                reason = f"kernel release tag '{tag['tag']}{km.group(1)}' in {kernel_version}"
                if tag.get("note"):
                    reason += f"; {tag['note']}"
                return fields, "kernel_tag", reason
    return None, None, None


def _with_service_pack(row: dict[str, Any], version: str | None, rest: str) -> str | None:
    """'SUSE Linux Enterprise Server 15 SP6' is VERSION_ID 15.6."""
    sp = re.match(r"\s*sp(\d+)\b", rest) if row.get("cpe_strategy") == "sles" else None
    if version and sp and "." not in version:
        return f"{version}.{sp.group(1)}"
    return version


def _codename_for(row: dict[str, Any], version: str) -> str | None:
    codenames = row.get("codenames", {})
    if version in codenames:
        return codenames[version]
    # "24.04.1" -> "24.04", "12.5" -> "12"
    parts = version.split(".")
    for n in (2, 1):
        key = ".".join(parts[:n])
        if key in codenames:
            return codenames[key]
    return None


def _extract_kernel_version(text: str, distro_span: tuple[int, int] | None = None) -> str | None:
    m = KERNEL_RE.search(text)
    if m:
        return m.group(2)
    if distro_span:
        # Blank the distro's release so "Linux Mint 21.3" or "Rocky Linux 9.3" isn't a kernel. Only the number:
        # a bare name can sit inside the kernel release ("6.12.15-production+truenas").
        start, end = distro_span
        text = text[:start] + " " * (end - start) + text[end:]
    m2 = LINUX_VER_FALLBACK_RE.search(text)
    if m2:
        return m2.group(1)
    return None


def _apply_os_release(osrel: dict[str, Any], p: OSData) -> None:  # noqa: C901 - one step per os-release key
    distro_id = osrel.get("ID")
    if distro_id:
        p.distro = str(distro_id).lower()

    like = osrel.get("ID_LIKE")
    if like:
        p.like_distros = list(like) if isinstance(like, list) else [str(like).lower()]

    p.pretty_name = osrel.get("PRETTY_NAME") or osrel.get("NAME")

    if osrel.get("CPE_NAME"):
        # The distro's own CPE (e.g. "cpe:/o:rocky:rocky:9::baseos"); _cpe.py uses it only for unlisted distros.
        p.evidence["cpe_name"] = str(osrel["CPE_NAME"])

    # Codename precedence: a nonempty VERSION_CODENAME wins. A present-but-empty one (Fedora ships
    # VERSION_CODENAME="") means the distro has none, so don't guess. Otherwise fall back to the
    # PRETTY_NAME parenthetical ("Debian GNU/Linux 10 (buster)"), unless it names a variant or edition
    # ("Fedora Linux 41 (Container Image)") rather than a release.
    vcode = osrel.get("VERSION_CODENAME")
    if vcode is not None and str(vcode).strip():
        p.codename = str(vcode).strip().title()
    elif vcode is None and not p.codename and p.pretty_name:
        candidate = _pretty_name_codename(str(p.pretty_name), osrel.get("VARIANT"))
        if candidate:
            p.codename = candidate.title()

    _apply_version_id(osrel.get("VERSION_ID"), p)

    if p.pretty_name and "LTS" in str(p.pretty_name).upper():
        p.channel = "LTS"

    p.vendor = _vendor_for_distro(p.distro) if p.distro else p.vendor

    name = osrel.get("NAME")
    p.product = (
        (name if name else (p.distro or "Linux")).replace('"', "") if isinstance(name, str) else (p.distro or "Linux")
    )

    # Precision from version parts
    if p.version_patch is not None:
        p.precision = PrecisionLevel.PATCH
    elif p.version_minor is not None:
        p.precision = PrecisionLevel.MINOR
    elif p.version_major is not None:
        p.precision = PrecisionLevel.MAJOR
    else:
        p.precision = PrecisionLevel.FAMILY


def _pretty_name_codename(pretty_name: str, variant: object) -> str | None:
    """Return the PRETTY_NAME parenthetical if it reads as a release codename, else None."""
    m = re.search(r"\(([^)]+)\)", pretty_name)
    candidate = m.group(1).strip() if m else ""
    if not candidate:
        return None
    if variant and candidate.casefold() == str(variant).strip().casefold():
        return None
    if VARIANT_LABEL_RE.search(candidate):
        return None
    return candidate


def _apply_version_id(vid: object, p: OSData) -> None:
    if not vid:
        return
    # Fill from the left and stop at the first part that isn't a number, so ".0." or "1.x.3" never sets
    # a minor or patch without the parts before it. \d (not isdigit) because int() rejects "²"; at most
    # 9 digits, so an absurd VERSION_ID stops there instead of int() raising.
    parts = str(vid).split(".")
    for name, part in zip(("version_major", "version_minor", "version_patch"), parts, strict=False):
        if not _VERSION_ID_PART_RE.fullmatch(part):
            break
        setattr(p, name, int(part))


def _vendor_for_distro(distro: str | None) -> str | None:
    row = datastore.tables().distros.get(distro) if distro else None
    return row.get("vendor") if row else None
