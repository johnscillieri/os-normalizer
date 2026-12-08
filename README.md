# OS Normalizer

A Python library for identifying and parsing operating system information from various sources.

## Overview

The OS Normalizer library parses raw operating system strings and supplimental data to identify the OS family, version, architecture, and other details. It supports parsing of:

- Windows (NT builds, versions)
- macOS (Darwin versions, codenames)
- Linux distributions (Ubuntu, Debian, Red Hat, etc.)
- iOS and Android mobile OS
- BSD variants (FreeBSD, OpenBSD, NetBSD) and derivatives (DragonFly BSD, pfSense, OPNsense, TrueNAS CORE, FreeNAS, GhostBSD, MidnightBSD, HardenedBSD)
- Network operating systems (Cisco IOS, Junos, FortiOS, Huawei VRP, MikroTik RouterOS, Palo Alto PAN-OS, etc.)

## Installation

```bash
pip install os-normalizer
```

## Usage

The main entry point is the `normalize_os` function, which takes a string and an optional data dictionary and returns a structured `OSData` result.

### Basic Usage

```python
from os_normalizer import normalize_os

# Parse the OS information
result = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
print(result.family)  # windows
print(result.product)  # Windows 11
print(result.version_major)  # 11
```

### Using OS Release Data

```python
from os_normalizer import normalize_os

# Fingerprint with both raw string and contents of os-release file
raw_os_string="Linux host 5.15.0-122-generic x86_64"
os_release_data={
    "os_release": 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy\nPRETTY_NAME="Ubuntu 22.04.4 LTS"'
}

result = normalize_os(raw_os_string, os_release_data)
print(result.family)  # linux
print(result.product)  # Ubuntu
print(result.codename)  # Jammy
print(result.arch)  # x86_64
```

### Parsing Network Operating Systems

```python
from os_normalizer import normalize_os

# Parse Cisco IOS XE
raw_os_string="Cisco IOS XE Software, Version 17.9.4a (Amsterdam) C9300-24T, universalk9, c9300-universalk9.17.09.04a.SPA.bin"

result = normalize_os(raw_os_string)
print(result.family)  # network-os
print(result.vendor)  # Cisco
print(result.product)  # IOS XE

# MikroTik RouterOS: scan banners, SNMP sysDescr, or /system resource print output
result = normalize_os("RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)")
print(result.hw_model, result.channel)  # CCR1036-8G-2S+ long-term
print(result.os_key)  # cpe:2.3:o:mikrotik:routeros:7.23.8:*:*:*:*:*:*:*

# A REST API /rest/system/resource response can be passed as data
result = normalize_os("", {"version": "7.16 (stable)", "board-name": "hAP", "platform": "MikroTik"})

# Palo Alto PAN-OS: the hotfix goes in the CPE update field, as NVD writes it
result = normalize_os("PAN-OS 10.2.7-h3")
print(result.os_key)  # cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:h3:*:*:*:*:*:*
```

## Models

### OSData

Represents structured operating system information:

- `family`: OS family (windows, linux, macos, ios, android, bsd, network-os)
- `vendor`: Vendor name (Microsoft, Apple, Cisco, etc.)
- `product`: Product name (Windows 11, Ubuntu, macOS, etc.)
- `edition`: Edition information (Pro, Enterprise, etc.)
- `codename`: Release codename (Sequoia, Ventura, etc.)
- `channel`: Release channel (GA, LTS, etc.)
- `version_major`, `version_minor`, `version_patch`, `version_build`: Version components
- `kernel_name`, `kernel_version`: Kernel details
- `arch`: Architecture (x86_64, arm64, etc.)
- `distro`: Distribution name
- `like_distros`: List of similar distributions
- `pretty_name`: Pretty formatted name
- `hw_model`, `build_id`: Network device details
- `precision`: Precision level (family, product, major, minor, patch, build)
- `confidence`: Confidence score (0.0 to 1.0)
- `evidence`: Evidence used for parsing decisions. `evidence["inferred"]` maps a field to the reason
  it was inferred by rule rather than found in the release data (e.g. a Windows build newer than
  the data); confidence is capped at 0.65 for such results.
- `os_key`: Canonical key for deduplication (CPE 2.3)

## Release data and new OS versions

Version knowledge (Windows builds and products, macOS Darwin versions and codenames, Linux
distribution names, codenames and CPE tokens, Huawei model series and the NVD firmware CPE products
they map to, VMware ESXi build numbers and their release levels) lives in TOML files shipped with the
package: `os_normalizer/data/windows.toml`, `apple.toml`, `linux.toml`, `huawei.toml`, and `vmware.toml`.

Releases newer than the data are still recognized where a rule allows it: unknown Windows 11 builds,
`Windows Server <year>` / `Windows 1N` names, and Darwin versions map to the expected product/version
and are flagged in `evidence["inferred"]`.

To teach the library about a release before a new version of the package ships, layer your own
data over the packaged files. Use the same keys, nested under the file name:

```toml
# my-os-data.toml
[[windows.client_builds]]
start = 26300
end = 26399
product = "Windows 11"
channel = "26H2"

[[linux.distros]]
id = "newdistro"
name = "New Distro"
aliases = ["new distro"]
vendor = "NewCo"
```

```python
from os_normalizer import load_overrides, clear_overrides, normalize_os

load_overrides("my-os-data.toml")   # or a dict with the same structure
normalize_os("Windows NT 10.0 build 26300").kernel_version  # '26H2'
clear_overrides()
```

Or set `OS_NORMALIZER_DATA=/path/to/my-os-data.toml` (several files separated by `:` on
macOS/Linux, `;` on Windows). Rows merge by key (`start` for builds, `name` for products,
`darwin` for macOS, `id` for distros). The library never fetches data from the network.

## Architecture

The library follows a modular architecture:

- **os_normalizer.py**: Main orchestration logic that delegates to appropriate parsers
- **parsers/**: OS-specific parsers (macOS, Linux, Windows, Network, Mobile, BSD)
- **models.py**: Data models for parsed results
- **data/*.toml**: Release data (build maps, products, codenames, distros, CPE tokens)
- **datastore.py** / **overrides.py**: Load the release data and apply user override layers
- **constants.py**: Enums and architecture tables; release-table names kept for compatibility
- **helpers.py**: Utility functions (architecture extraction, confidence calculation)

## Testing

You can run tests with uv in a few ways:

- Ephemeral runner (downloads pytest if needed):
  - `uvx pytest`
- Use the project environment and dev dependencies declared in `pyproject.toml`:
  - `uv run --group dev pytest`
- Optional editable install for import paths:
  - `uv pip install -e .`
  - `uv run pytest`

### Using Nox

Nox runs the test suite on every supported Python version: 3.11 through 3.15, plus the free-threaded
(no-GIL) 3.14t and 3.15t builds. Each session runs `uv run --python <request>` in its own
environment (regular builds are requested as `X.Y+gil`), checks that it got the intended version
and build, then runs pytest. uv downloads missing interpreters; a session fails if it can't get one.

- Run every session: `uv run nox`
- Run one version: `uv run nox -s tests-3.15t`
- List the sessions: `uv run nox -l`

## Contributing

Contributions are welcome! Please ensure that any new parsers or improvements follow the existing code patterns and include appropriate tests.

## License

MIT
