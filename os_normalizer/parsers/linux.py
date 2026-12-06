"""Linux specific parsing logic (refactored)."""

import re
from typing import Any

from os_normalizer import datastore
from os_normalizer.constants import PrecisionLevel
from os_normalizer.helpers import mark_inferred, parse_os_release, update_confidence
from os_normalizer.models import OSData

# Regex patterns used only by the Linux parser
KERNEL_RE = re.compile(
    r"\b(kernel|uname)\b.*?\b(\d+\.\d+(?:\.\d+)?(?:-\S+)?)",
    re.IGNORECASE,
)
LINUX_VER_FALLBACK_RE = re.compile(
    r"\bLinux\b[^\n]*?\b(\d+\.\d+(?:\.\d+)?(?:-[A-Za-z0-9._-]+)?)\b",
    re.IGNORECASE,
)


def parse_linux(text: str, data: dict[str, Any], p: OSData) -> OSData:
    """Populate an OSData instance with Linux-specific details."""
    p.kernel_name = "linux"

    osrel = _coerce_os_release(data.get("os_release")) if isinstance(data, dict) else None

    # 1) Kernel version extraction
    p.kernel_version = _extract_kernel_version(text)

    # 2) Apply os-release information when present, else look for a distro in the text
    inferred = None
    if not osrel:
        osrel, source, inferred = _distro_from_text(text, p.kernel_version)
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


def _version_pattern(alias: str) -> re.Pattern[str]:
    # "<alias> [linux|server|release|lts|os ...] [v]<version>", e.g. "Red Hat Enterprise Linux release 9.4"
    return re.compile(
        rf"(?<!\w){re.escape(alias)}(?!\w)(?:[\s-]+(?:linux|server|release|lts|os))*[\s-]*v?(\d+(?:\.\d+){{0,2}})?\b",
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


def _distro_from_text(text: str, kernel_version: str | None) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Build os-release-like fields from a distro named in free text, or from a kernel release tag.

    Returns (fields, source, inferred_reason).
    """
    tables = datastore.tables()
    # In `uname -a` output the 2nd field is the hostname ("Linux debian 6.1.0-18-amd64"); drop it so a
    # host named after a distro isn't read as one, and its kernel version as the distro version.
    tl = UNAME_HOST_RE.sub(r"\1", text.lower())
    for alias, row in tables.distro_aliases:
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
        return fields, "text", None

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


def _coerce_os_release(obj: object) -> dict[str, Any] | None:
    if isinstance(obj, str):
        return parse_os_release(obj)
    if isinstance(obj, dict):
        return {k.upper(): v for k, v in obj.items()}
    return None


def _extract_kernel_version(text: str) -> str | None:
    m = KERNEL_RE.search(text)
    if m:
        return m.group(2)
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
        p.like_distros = [s.lower() for s in like] if isinstance(like, list) else [str(like).lower()]

    p.pretty_name = osrel.get("PRETTY_NAME") or osrel.get("NAME")

    if osrel.get("CPE_NAME"):
        # The distro's own CPE (e.g. "cpe:/o:rocky:rocky:9::baseos"); cpe.py uses it only for unlisted distros.
        p.evidence["cpe_name"] = str(osrel["CPE_NAME"])

    if not p.codename and p.pretty_name:
        # Fallback: try to extract codename from parenthetical in pretty name (e.g. "Debian ... (buster)")
        m = re.search(r"\(([^)]+)\)", str(p.pretty_name))
        if m:
            candidate = m.group(1).strip()
            if candidate:
                p.codename = candidate.title()

    _apply_version_id(osrel.get("VERSION_ID"), p)

    vcode = osrel.get("VERSION_CODENAME")
    if vcode:
        p.codename = str(vcode).title()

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


def _apply_version_id(vid: object, p: OSData) -> None:
    if not vid:
        return
    parts = re.split(r"[.]+", str(vid))
    for name, part in zip(("version_major", "version_minor", "version_patch"), parts, strict=False):
        if part.isdigit():
            setattr(p, name, int(part))


def _vendor_for_distro(distro: str | None) -> str | None:
    row = datastore.tables().distros.get(distro) if distro else None
    return row.get("vendor") if row else None
