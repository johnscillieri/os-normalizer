"""Data model definitions for OS fingerprinting."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from dataclasses import fields as dataclass_fields
from enum import Enum
from typing import Any

from ._constants import OSFamily, PrecisionLevel


@dataclass
class OSData:
    """Structured representation of a parsed operating system.

    Each field holds the same kind of value on every platform. README.md ("OSData") has the full
    rules for which field a value goes in, and a per-platform table that tests check.
    """

    # Identity
    family: OSFamily | None = None  # windows, linux, macos, ios, android, harmonyos, bsd, solaris, esxi, network-os
    vendor: str | None = None  # maker of the OS: Microsoft, Canonical, Cisco, Huawei
    product: str | None = None  # marketing name without the version (Windows: with it, Windows 11): Ubuntu, IOS XE
    edition: str | None = None  # SKU or feature set: Enterprise, Pro, universalk9
    codename: str | None = None  # the release's name: Sonoma, Jammy, IOS XE Amsterdam
    channel: str | None = None  # release stream or maturity: LTS, GA, RELEASE, long-term, LTSC 2021
    release: str | None = None  # named release within a version line: Windows 23H2, ESXi Update 3f

    # Version of the product itself (never a kernel's)
    version_major: int | None = None
    version_minor: int | None = None
    version_patch: int | None = None
    version_build: str | None = None  # vendor's full version (15.0(2)SE11, V200R011C10SPC500) or build number (22631)

    # Kernel or base platform, when versioned apart from the product
    kernel_name: str | None = None  # linux, darwin, nt, vmkernel, freebsd, vrp; a network OS's own short name
    kernel_version: str | None = None  # 5.15.0-91-generic, 23.4.0, 10.0.22631, VRP platform 5.170
    arch: str | None = None  # x86_64, arm64, x86
    distro: str | None = None  # os-release ID of a Linux/BSD derivative
    like_distros: list[str] = field(default_factory=list)  # os-release ID_LIKE
    pretty_name: str | None = None  # os-release PRETTY_NAME

    # Device
    hw_model: str | None = None  # device model as written: C9300-24T, S5720-28X-SI-AC
    build_id: str | None = None  # firmware image / package file name: cat9k_iosxe.17.03.04a.SPA.bin

    # Meta information
    precision: PrecisionLevel = PrecisionLevel.UNKNOWN  # family|product|major|minor|patch|build
    confidence: float = 0.0
    evidence: dict[str, Any] = field(default_factory=dict)

    # Canonical key for deduplication / indexing. It takes part in equality (issue #106): it's
    # derived from the other fields, so two results differ here only when one is inconsistent.
    os_key: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return every field as plain JSON types, ready for ``json.dumps``.

        Enums become their string values, tuples and sets become lists and mapping keys become
        strings, recursively (``evidence`` included). Any other non-JSON value becomes
        ``str(value)``. The result is a new object: changing it doesn't change this ``OSData``.
        """
        return {f.name: _json_safe(getattr(self, f.name)) for f in dataclass_fields(self)}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> OSData:
        """Build an ``OSData`` from a mapping such as ``to_dict()`` returns.

        ``family`` and ``precision`` strings become their enums, and missing keys take their
        defaults. Raises ``TypeError`` for a non-mapping or a key that isn't an ``OSData`` field,
        and ``ValueError`` for an unknown ``family`` or ``precision`` value.
        """
        if not isinstance(data, Mapping):
            msg = f"OSData.from_dict() expects a mapping, got {type(data).__name__}"
            raise TypeError(msg)
        names = {f.name for f in dataclass_fields(cls)}
        unknown = sorted(str(k) for k in data if k not in names)
        if unknown:
            msg = f"OSData.from_dict() got unknown field(s): {', '.join(unknown)}"
            raise TypeError(msg)
        kwargs = dict(data)
        if kwargs.get("family") is not None:
            kwargs["family"] = OSFamily(kwargs["family"])
        if kwargs.get("precision") is not None:
            kwargs["precision"] = PrecisionLevel(kwargs["precision"])
        if "like_distros" in kwargs:
            kwargs["like_distros"] = list(kwargs["like_distros"] or [])
        if "evidence" in kwargs:
            kwargs["evidence"] = dict(kwargs["evidence"] or {})
        return cls(**kwargs)

    def __str__(self) -> str:  # noqa: C901, PLR0912
        """Return a one-line human-readable summary."""
        parts: list[str] = []

        if self.family == OSFamily.WINDOWS:
            return _format_windows(self)

        # Prefer vendor + product; fallback to pretty_name; then family
        name_bits = [x for x in (self.vendor, self.product) if x]
        if name_bits:
            parts.append(" ".join(name_bits))
        elif self.pretty_name:
            parts.append(self.pretty_name)
        elif isinstance(self.family, OSFamily):
            parts.append(self.family.value)
        else:
            parts.append(self.family or "Unknown OS")

        # Version string (major[.minor[.patch]]) and optional build
        ver_chunks: list[str] = []
        if self.version_major is not None:
            ver = str(self.version_major)
            if self.version_minor is not None:
                ver += f".{self.version_minor}"
                if self.version_patch is not None:
                    ver += f".{self.version_patch}"
            ver_chunks.append(ver)
        if self.version_build:
            ver_chunks.append(f"build {self.version_build}")
        if ver_chunks:
            parts.append(" ".join(ver_chunks))

        # Edition (e.g., Enterprise, LTSC)
        if self.edition:
            parts.append(self.edition)

        # Codename, channel and release in parentheses
        codchan = ", ".join([x for x in (self.codename, self.channel, self.release) if x])
        if codchan:
            parts.append(f"({codchan})")

        # Architecture
        if self.arch:
            parts.append(self.arch)

        # Kernel info
        kernel_bits = " ".join([x for x in (self.kernel_name, self.kernel_version) if x])
        if kernel_bits:
            parts.append(f"[kernel: {kernel_bits}]")

        # Hardware model (common for network devices)
        if self.hw_model:
            parts.append(f"[hw: {self.hw_model}]")

        # Separate build identifier if distinct from version_build
        if self.build_id and self.build_id != self.version_build:
            parts.append(f"[build: {self.build_id}]")

        # Precision/confidence summary
        if self.precision and self.precision != PrecisionLevel.UNKNOWN:
            label = self.precision.value if isinstance(self.precision, PrecisionLevel) else str(self.precision)
            parts.append(f"{{{label}:{self.confidence:.2f}}}")
        elif self.confidence:
            parts.append(f"{{{self.confidence:.2f}}}")

        return " ".join(parts)

    def __repr__(self) -> str:
        """Return the concise __str__ summary wrapped in OSData(...)."""
        return f"OSData({self!s})"

    def full(self, none_str: str = "<None>") -> str:
        """Return all fields in a neat two-column, aligned layout.

        Example:
        family        : linux
        vendor        : Canonical
        ...
        If a field is None, prints "<None>" or none_val.

        """
        # Collect (name, value) pairs in declared order
        rows: list[tuple[str, str]] = []
        for f in dataclass_fields(self):
            name = f.name
            val = getattr(self, name)
            if val is None:
                sval = none_str
            elif name == "confidence" and isinstance(val, (int, float)):
                sval = f"{float(val):.2f}"
            elif isinstance(val, Enum):
                sval = val.value
            elif isinstance(val, list):
                sval = ", ".join(str(x) for x in val)
            elif isinstance(val, dict):
                # Shallow, compact dict repr with sorted keys for stability
                items = ", ".join(f"{k}={val[k]!r}" for k in sorted(val))
                sval = "{" + items + "}"
            else:
                sval = str(val)
            rows.append((name, sval))

        width = max(len(name) for name, _ in rows) if rows else 0
        lines = [f"{name:<{width}} : {sval}" for name, sval in rows]
        return "\n".join(lines)


def _json_safe(value: object) -> Any:  # noqa: ANN401 - returns whichever JSON type fits
    """Convert ``value`` to JSON types: enums to values, containers recursively, the rest to str."""
    if isinstance(value, Enum):
        value = value.value
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Mapping):
        return {str(_json_safe(k)): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return [_json_safe(v) for v in sorted(value, key=str)]
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return str(value)


def _format_windows(p: OSData) -> str:
    """Format a Windows result, printing only the version parts that are known."""
    parts = [
        p.vendor,
        p.product,
        p.edition,
        p.codename,
        f"({p.release})" if p.release else None,
        _windows_version(p),
        p.arch,
    ]
    return " ".join(part for part in parts if part)


def _windows_version(p: OSData) -> str | None:
    """Return the known part of major.minor.build, e.g. "10.0.22631", "10.0", "10 build 22631"."""
    if p.version_major is None:
        return f"build {p.version_build}" if p.version_build else None
    if p.version_minor is None:
        return f"{p.version_major} build {p.version_build}" if p.version_build else str(p.version_major)
    version = f"{p.version_major}.{p.version_minor}"
    return f"{version}.{p.version_build}" if p.version_build else version


if __name__ == "__main__":
    x = OSData(
        family=OSFamily.LINUX,
        vendor="Fedora Project",
        product="Fedora Linux",
        version_major=33,
        kernel_name="linux",
        kernel_version="5.4.0-70-generic",
        distro="fedora",
        like_distros=[],
        pretty_name="Fedora Linux",
        precision=PrecisionLevel.MAJOR,
        confidence=0.7,
        evidence={"hit": "linux"},
    )
    print("Normal:", x, "\nFull:", x.full(none_str=""), sep="\n", end="\n\n")
