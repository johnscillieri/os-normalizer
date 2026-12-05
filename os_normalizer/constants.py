"""Constants and static lookup tables for the OS fingerprinting package."""

from enum import StrEnum

from os_normalizer import datastore as _datastore


class OSFamily(StrEnum):
    """Canonical OS family identifiers used throughout the project."""

    ANDROID = "android"
    BSD = "bsd"
    ESXI = "esxi"
    HARMONYOS = "harmonyos"
    IOS = "ios"
    LINUX = "linux"
    MACOS = "macos"
    NETWORK = "network-os"
    SOLARIS = "solaris"
    WINDOWS = "windows"


class PrecisionLevel(StrEnum):
    """Granularity levels for parsed OS version information."""

    UNKNOWN = "unknown"
    FAMILY = "family"
    PRODUCT = "product"
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    BUILD = "build"


PRECISION_ORDER = {
    PrecisionLevel.BUILD: 6,
    PrecisionLevel.PATCH: 5,
    PrecisionLevel.MINOR: 4,
    PrecisionLevel.MAJOR: 3,
    PrecisionLevel.PRODUCT: 2,
    PrecisionLevel.FAMILY: 1,
    PrecisionLevel.UNKNOWN: 0,
}


# Architecture tokens recognised across parsers.
ARCHITECTURE_TOKENS = (
    "x86_64",
    "amd64",
    "x64",
    "x86-64",
    "x86",
    "ia32",
    "i386",
    "i486",
    "i586",
    "i686",
    "arm64",
    "aarch64",
    "arm64e",
    "armv8",
    "armv8l",
    "arm",
    "armv7",
    "armv7l",
    "armv7hf",
    "armv6",
    "armhf",
    "armel",
    "ppc64le",
    "powerpc64le",
    "ppc64",
    "powerpc64",
    "ppc",
    "ppc32",
    "ppcle",
    "powerpc",
    "sparc",
    "sparc64",
    "sparcv9",
    "sun4u",
    "sun4v",
    "mips",
    "mips32",
    "mipsel",
    "mips64",
    "mips64el",
    "mips64le",
    "s390x",
    "s390",
    "riscv64",
    "riscv",
    "loongarch64",
    "tilegx",
    "alpha",
    "ia64",
    "itanium",
    "hppa",
    "parisc",
    "m68k",
)

# Architecture synonyms
ARCH_SYNONYMS = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "x64": "x86_64",
    "x86-64": "x86_64",
    "x86": "x86",
    "ia32": "x86",
    "i386": "x86",
    "i486": "x86",
    "i586": "x86",
    "i686": "x86",
    "arm64": "arm64",
    "aarch64": "arm64",
    "arm64e": "arm64",
    "armv8": "arm64",
    "armv8l": "arm64",
    "arm": "arm",
    "armv7": "arm",
    "armv7l": "arm",
    "armv7hf": "arm",
    "armv6": "arm",
    "armhf": "arm",
    "armel": "arm",
    "ppc64le": "ppc64le",
    "powerpc64le": "ppc64le",
    "ppc64": "ppc64",
    "powerpc64": "ppc64",
    "ppc": "ppc",
    "ppc32": "ppc",
    "ppcle": "ppc",
    "powerpc": "ppc",
    "sparc": "sparc",
    "sparc64": "sparc",
    "sparcv9": "sparc",
    "sun4u": "sparc",
    "sun4v": "sparc",
    "mips": "mips",
    "mips32": "mips",
    "mipsel": "mips",
    "mips64": "mips64",
    "mips64el": "mips64",
    "mips64le": "mips64",
    "s390x": "s390x",
    "s390": "s390x",
    "riscv64": "riscv64",
    "riscv": "riscv64",
    "loongarch64": "loongarch64",
    "tilegx": "tilegx",
    "alpha": "alpha",
    "ia64": "ia64",
    "itanium": "ia64",
    "hppa": "parisc",
    "parisc": "parisc",
    "m68k": "m68k",
}

# Release lookup tables. The data lives in os_normalizer/data/*.toml (see os_normalizer.datastore);
# these names are kept for backward compatibility and reflect the packaged data at import time.
# Parsers read os_normalizer.datastore.tables() so runtime overrides apply.
_T = _datastore.tables()
WINDOWS_BUILD_MAP = _T.windows_client_builds
WINDOWS_SERVER_BUILD_MAP = _T.windows_server_builds
WINDOWS_NT_CLIENT_MAP = _T.windows_nt_client
WINDOWS_NT_SERVER_MAP = _T.windows_nt_server
WINDOWS_PRODUCT_PATTERNS: list[tuple[str, tuple[str, ...]]] = _T.windows_product_patterns
MACOS_ALIASES = _T.macos_aliases
MACOS_DARWIN_MAP = _T.macos_darwin
del _T

# Cisco train names (used for codename detection)
CISCO_TRAIN_NAMES = {"Everest", "Fuji", "Gibraltar", "Amsterdam", "Denali"}
