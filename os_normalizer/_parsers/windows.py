"""Windows specific parsing logic."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, TypeVar

from os_normalizer import _datastore as datastore
from os_normalizer._constants import PrecisionLevel
from os_normalizer._helpers import extract_arch_from_text, mark_inferred, update_confidence

if TYPE_CHECKING:
    from collections.abc import Mapping

    from os_normalizer._models import OSData

VERSION_PATTERN = re.compile(r"\b(\d{1,9})\.(\d{1,9})\.(\d{1,9})(?:\.(\d{1,9}))?\b")
NT_PATTERN = re.compile(r"\bnt\s*(\d{1,9})(?:\.(\d{1,9}))?(?!\d)", re.IGNORECASE)
BUILD_PATTERN = re.compile(r"\bbuild\s*(?:number\s*)?[:=\s-]*?(\d{3,5})\b", re.IGNORECASE)
KERNEL_PATTERN = re.compile(r"\bkernel\s*[:=\s-]*?(\d{1,9})(?:\.(\d{1,9}))?(?!\d)", re.IGNORECASE)
SP_PATTERN = re.compile(r"\bsp(\d)\b", re.IGNORECASE)
# Feature update named in the text ("24H2", "1809"); only accepted if it's a known channel of the product.
FEATURE_UPDATE_PATTERN = re.compile(r"\b(\d{2}h[12]|\d{4})\b", re.IGNORECASE)
# Long-Term Servicing release: "LTSC 2021", "LTSB", "2019 LTSC".
LTS_PATTERN = re.compile(r"\b(?:(20\d{2})\s+)?lts([bc])\b(?:\s+(20\d{2})\b)?", re.IGNORECASE)
# Generic product names for releases not (yet) in the data file.
SERVER_YEAR_PATTERN = re.compile(r"\bwindows\s+server\s+(20\d{2})(\s+r2)?\b", re.IGNORECASE)
CLIENT_MAJOR_PATTERN = re.compile(r"\bwindows\s+(1[2-9])\b(?![.\d])", re.IGNORECASE)

EDITION_KEYWORDS: list[tuple[str, str]] = [
    ("iot enterprise", "Enterprise"),
    ("enterprise", "Enterprise"),
    ("education", "Education"),
    ("datacenter", "Datacenter"),
    ("standard", "Standard"),
    ("professional", "Professional"),
    (" pro ", "Professional"),
    (" home ", "Home"),
]


_T = TypeVar("_T")

# NT 10.0 covers Windows 10, Windows 11, and Server 2016 and later.
NT_10 = 10


@dataclass(frozen=True)
class ProductDefaults:
    """Default NT version numbers and kernel version for a Windows product."""

    version_major: int | None = None
    version_minor: int | None = None
    version_patch: int | None = None
    version_build: str | None = None
    kernel_version: str | None = None


def product_defaults(product: str) -> ProductDefaults | None:
    """Return the default NT version/build/kernel for a product name, from the Windows data file."""
    row = datastore.tables().windows_product_defaults.get(product)
    if row is None:
        return None
    major, minor, build, kernel = row
    return ProductDefaults(major, minor, None, build, kernel)


@dataclass
class VersionState:
    """Intermediate container for NT/build details discovered in the banner."""

    nt_major: int | None = None
    nt_minor: int | None = None
    build: str | None = None
    patch: int | None = None
    channel: str | None = None
    # Feature update named in the text or implied by an LTSC release, when no build gives one.
    text_channel: str | None = None
    explicit: bool = False
    # Why the product was inferred from rules rather than matched in the data, if it was.
    inferred: str | None = None
    inferred_product: str | None = None


def parse_windows(text: str, data: Mapping[str, Any], p: OSData) -> OSData:  # noqa: ARG001 - shared parser signature (text, data, p)
    """Populate an OSData instance with Windows-specific details."""
    tl = text.lower()

    p.vendor = "Microsoft"
    p.kernel_name = "nt"
    p.arch = extract_arch_from_text(tl)
    p.edition = _detect_edition(tl)

    product, name_inferred = _detect_product(tl)
    server_hint = _initial_server_hint(tl, product)
    state = _extract_version_state(tl)
    if name_inferred:
        state.inferred, state.inferred_product = name_inferred, product
    product, server_hint = _apply_build_context(state, product, server_hint=server_hint)
    p.product = _finalize_product_label(tl, product, state, server_hint=server_hint) or "Windows"
    p.channel, ltsc_update = _detect_lts(tl, p.product)
    if state.channel is None:
        state.text_channel = _feature_update_from_text(tl, p.product) or ltsc_update

    defaults = product_defaults(p.product or "")
    _apply_version_numbers(p, defaults, state)
    _set_kernel_version(p, defaults, state)
    _finalize_precision_and_confidence(p, state)

    if defaults is None and not state.explicit:
        p.kernel_name = None

    if state.inferred and p.product and p.product == state.inferred_product:
        mark_inferred(p, "product", state.inferred)

    return p


def _detect_product(text: str) -> tuple[str | None, str | None]:
    """Return (product, inferred_reason) for a product named in the text."""
    for product, patterns in datastore.tables().windows_product_patterns:
        for token in patterns:
            if token in text:
                return product, None
    m = SERVER_YEAR_PATTERN.search(text)
    if m:
        product = f"Windows Server {m.group(1)}{' R2' if m.group(2) else ''}"
        return product, f"'{product}' is not in the Windows data file; name taken from the text"
    m = CLIENT_MAJOR_PATTERN.search(text)
    if m:
        product = f"Windows {m.group(1)}"
        return product, f"'{product}' is not in the Windows data file; name taken from the text"
    return None, None


def _initial_server_hint(tl: str, product: str | None) -> bool:
    """Return True when the banner or product implies a Windows Server build."""
    return "server" in tl or (product is not None and "server" in product.lower())


def _extract_version_state(text: str) -> VersionState:
    """Collect NT version, build, and patch information from the banner."""
    state = VersionState()

    best = _select_best_version(text)
    if best:
        state.nt_major, state.nt_minor, state.build, state.patch = best
        state.explicit = True

    nt_match = NT_PATTERN.search(text)
    if nt_match:
        maj = int(nt_match.group(1))
        minr = int(nt_match.group(2)) if nt_match.group(2) else 0
        if state.nt_major is None:
            state.nt_major = maj
            state.nt_minor = minr
        else:
            state.nt_minor = state.nt_minor if state.nt_minor is not None else minr
        state.explicit = True

    if state.nt_major is None:
        kernel_match = KERNEL_PATTERN.search(text)
        if kernel_match:
            state.nt_major = int(kernel_match.group(1))
            state.nt_minor = int(kernel_match.group(2)) if kernel_match.group(2) else 0
            state.explicit = True

    if state.build is None:
        build_match = BUILD_PATTERN.search(text)
        if build_match:
            state.build = str(int(build_match.group(1)))
            state.explicit = True

    return state


def _apply_build_context(state: VersionState, product: str | None, *, server_hint: bool) -> tuple[str | None, bool]:
    """Use build numbers to infer product/channel metadata and refine server hint."""
    build_num = int(state.build) if state.build and state.build.isdigit() else None
    if build_num is None:
        return product, server_hint

    product_from_build, channel, is_server_build = _lookup_build(build_num, server_hint=server_hint)
    inferred = None
    if product_from_build is None:
        product_from_build, inferred = _infer_from_build(build_num, state, server_hint=server_hint)
        is_server_build = bool(product_from_build and product_from_build.startswith("Windows Server"))
    if product_from_build and inferred and product:
        # A product named in the text beats a rule-based guess.
        product_from_build = None
    if product_from_build and (not product or _build_inference_should_replace(product, product_from_build)):
        product = product_from_build
        if inferred:
            state.inferred, state.inferred_product = inferred, product
    if is_server_build:
        server_hint = True
    state.channel = channel
    return product, server_hint


def _finalize_product_label(tl: str, product: str | None, state: VersionState, *, server_hint: bool) -> str | None:
    """Resolve the most precise product name available for the banner."""
    if product is None and state.nt_major is not None and state.nt_minor is not None:
        product = _product_from_nt(state.nt_major, state.nt_minor, server_hint=server_hint)

    if product:
        sp_match = SP_PATTERN.search(tl)
        if sp_match and "windows 7" in product.lower():
            product = f"Windows 7 SP{sp_match.group(1)}"

    return product


def _apply_version_numbers(p: OSData, defaults: ProductDefaults | None, state: VersionState) -> None:
    """Move version components from the parse state into the OSData payload."""

    def pick(explicit: _T, fallback: _T) -> _T:
        return explicit if explicit is not None else fallback

    p.version_major = pick(state.nt_major, defaults.version_major if defaults else None)
    p.version_minor = pick(state.nt_minor, defaults.version_minor if defaults else None)
    p.version_patch = pick(state.patch, defaults.version_patch if defaults else None)
    p.version_build = pick(state.build, defaults.version_build if defaults else None)


def _set_kernel_version(p: OSData, defaults: ProductDefaults | None, state: VersionState) -> None:
    """Populate kernel_version using explicit tokens, build channel, or defaults."""
    kernel_version: str | None = None
    if (
        state.explicit
        and state.channel
        and (state.nt_major is None or state.nt_major >= NT_10)
        and (defaults is None or defaults.kernel_version is None)
    ):
        kernel_version = state.channel
    elif state.explicit and state.nt_major is not None:
        if state.nt_minor is not None:
            kernel_version = f"{state.nt_major}.{state.nt_minor}"
        elif state.nt_major >= NT_10 and state.channel:
            kernel_version = state.channel
    if (
        state.channel is None
        and state.text_channel
        and (state.nt_major is None or state.nt_major >= NT_10)
        and (defaults is None or defaults.kernel_version is None)
    ):
        kernel_version = state.text_channel
    if kernel_version is None and defaults and defaults.kernel_version:
        kernel_version = defaults.kernel_version
    if kernel_version:
        p.kernel_version = kernel_version


def _finalize_precision_and_confidence(p: OSData, state: VersionState) -> None:
    """Derive precision/confidence and record evidence for explicit NT versions."""
    p.precision = _derive_precision(p.version_major, p.version_minor, p.version_patch, p.version_build)

    if (
        p.precision == PrecisionLevel.PRODUCT
        and p.version_major is None
        and p.version_minor is None
        and p.version_patch is None
        and p.version_build is None
    ):
        p.precision = PrecisionLevel.FAMILY

    if state.explicit and state.nt_major is not None:
        norm_major = min(10, state.nt_major)
        norm_minor = state.nt_minor if state.nt_minor is not None else 0
        p.evidence["nt_version"] = f"{norm_major}.{norm_minor}"

    update_confidence(p, p.precision)


def _feature_update_from_text(tl: str, product: str) -> str | None:
    """Return the feature update ("24H2", "1809") named in the text, if it's a known channel of the product."""
    known = datastore.tables().windows_product_channels.get(product, {})
    for m in FEATURE_UPDATE_PATTERN.finditer(tl):
        channel = known.get(m.group(1).lower())
        if channel:
            return channel
    return None


def _detect_lts(tl: str, product: str) -> tuple[str | None, str | None]:
    """Return (channel label, feature update) for an LTSB/LTSC release named in the text.

    The label keeps the year when given ("LTSC 2021"); the feature update comes from the curated
    ltsc table in windows.toml and is None when the release isn't listed.
    """
    m = LTS_PATTERN.search(tl)
    if not m:
        return None, None
    kind = f"LTS{m.group(2).upper()}"
    year = m.group(1) or m.group(3)
    if year is None:
        return kind, None
    return f"{kind} {year}", datastore.tables().windows_ltsc.get((product, kind, int(year)))


def _detect_edition(tl: str) -> str | None:
    for token, label in EDITION_KEYWORDS:
        if token.strip() in {"pro", "home"}:
            pattern = rf"\b{token.strip()}\b"
            if re.search(pattern, tl):
                return label
        elif token in tl:
            return label
    return None


def _select_best_version(text: str) -> tuple[int, int, str | None, int | None] | None:
    best: tuple[int, int, str | None, int | None] | None = None
    best_score = -1
    for match in VERSION_PATTERN.finditer(text):
        major, minor, build, patch = match.groups()
        score = 2 if patch is not None else 1
        if score > best_score:
            best_score = score
            bpatch = int(patch) if patch is not None else None
            best = (int(major), int(minor), str(int(build)), bpatch)
    return best


def _lookup_build(build_num: int, *, server_hint: bool) -> tuple[str | None, str | None, bool]:
    candidate: tuple[str | None, str | None, bool] = (None, None, False)
    tables_to_try: list[tuple[int, int, str, str]] = []
    t = datastore.tables()
    if server_hint:
        tables_to_try.extend(t.windows_server_builds)
        if t.windows_server_builds and build_num > t.windows_server_builds[-1][1]:
            # Newer than any known server release: don't mislabel it as a client build.
            return candidate
    tables_to_try.extend(t.windows_client_builds)
    for start, end, prod, channel in tables_to_try:
        if start <= build_num <= end:
            is_server = prod.lower().startswith("windows server")
            candidate = (prod, channel, is_server)
            break
    return candidate


def _infer_from_build(build_num: int, state: VersionState, *, server_hint: bool) -> tuple[str | None, str | None]:
    """Guess the product for an NT 10.0 build that isn't in the build tables.

    Returns (product, reason) or (None, None). Newer-than-known server builds map to the
    newest known Server release; client builds at/above the Windows 11 threshold to Windows 11.
    """
    if state.nt_major is not None and state.nt_major != NT_10:
        return None, None
    t = datastore.tables()
    if server_hint and t.windows_server_builds:
        _start, newest_end, newest, _ch = t.windows_server_builds[-1]
        if build_num > newest_end:
            return newest, f"build {build_num} is newer than the newest known server build ({newest_end})"
    if not server_hint and build_num >= t.windows11_min_build:
        return (
            "Windows 11",
            f"build {build_num} is not in the build table; NT 10.0 builds >= {t.windows11_min_build} are Windows 11",
        )
    return None, None


def _build_inference_should_replace(existing: str, inferred: str) -> bool:
    """Return True when build metadata should override a detected product label."""
    existing_lower = existing.lower()
    inferred_lower = inferred.lower()

    if existing_lower == inferred_lower:
        return False
    return not inferred_lower.startswith(existing_lower)


def _product_from_nt(major: int, minor: int, *, server_hint: bool) -> str | None:
    key = (major, minor)
    t = datastore.tables()
    if server_hint and key in t.windows_nt_server:
        return t.windows_nt_server[key]
    return t.windows_nt_client.get(key)


def _derive_precision(
    major: int | None,
    minor: int | None,
    patch: int | None,
    build: str | None,
) -> PrecisionLevel:
    if build:
        return PrecisionLevel.BUILD
    if patch is not None and patch != 0:
        return PrecisionLevel.PATCH
    if minor is not None:
        return PrecisionLevel.MINOR
    if major is not None:
        return PrecisionLevel.MAJOR
    return PrecisionLevel.PRODUCT
