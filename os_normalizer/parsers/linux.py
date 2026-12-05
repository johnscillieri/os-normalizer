"""Linux specific parsing logic (refactored)."""

import re
from typing import Any, Optional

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


UNAME_HOST_RE = re.compile(r"^(\s*linux\s+)\S+\s+(?=\d+\.\d+)")


def _version_pattern(alias: str) -> re.Pattern[str]:
    # "<alias> [linux|server|release ...] [v]<version>", e.g. "Red Hat Enterprise Linux release 9.4"
    return re.compile(
        rf"\b{re.escape(alias)}\b(?:[\s-]+(?:linux|server|release|lts))*[\s-]*v?(\d+(?:\.\d+){{0,2}})?\b",
        re.IGNORECASE,
    )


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
        version = m.group(1)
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


def _coerce_os_release(obj: Any) -> dict[str, Any] | None:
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


def _apply_os_release(osrel: dict[str, Any], p: OSData) -> None:
    distro_id = osrel.get("ID")
    if distro_id:
        p.distro = str(distro_id).lower()

    like = osrel.get("ID_LIKE")
    if like:
        p.like_distros = [s.lower() for s in like] if isinstance(like, list) else [str(like).lower()]

    p.pretty_name = osrel.get("PRETTY_NAME") or osrel.get("NAME")

    if osrel.get("CPE_NAME"):
        # The distro's own CPE (e.g. Rocky "cpe:/o:rocky:rocky:9::baseos"); cpe.py prefers its vendor/product.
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


def _apply_version_id(vid: Any, p: OSData) -> None:
    if not vid:
        return
    parts = re.split(r"[.]+", str(vid))
    if len(parts) >= 1 and parts[0].isdigit():
        p.version_major = int(parts[0])
    if len(parts) >= 2 and parts[1].isdigit():
        p.version_minor = int(parts[1])
    if len(parts) >= 3 and parts[2].isdigit():
        p.version_patch = int(parts[2])


def _vendor_for_distro(distro: str | None) -> str | None:
    row = datastore.tables().distros.get(distro) if distro else None
    return row.get("vendor") if row else None
