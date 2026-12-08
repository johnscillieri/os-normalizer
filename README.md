# OS Normalizer

A Python library for identifying and parsing operating system information from various sources.

## Overview

The OS Normalizer library parses raw operating system strings and supplemental data to identify the OS family, version, architecture, and other details. It supports parsing of:

- Windows (NT builds, versions)
- macOS (Darwin versions, codenames)
- Linux distributions (Ubuntu, Debian, Red Hat, etc.)
- iOS, Android and HarmonyOS mobile OS
- Solaris (SunOS 5.x)
- VMware ESXi
- BSD variants (FreeBSD, OpenBSD, NetBSD) and derivatives (DragonFly BSD, pfSense, OPNsense, TrueNAS CORE, FreeNAS, GhostBSD, MidnightBSD, HardenedBSD)
- Network operating systems (Cisco IOS, Junos, ScreenOS, FortiOS, Huawei VRP, MikroTik RouterOS, Palo Alto PAN-OS, etc.)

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
print(result.version_major)  # 10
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

## Supported inputs

`normalize_os(text, data=None)` takes free text (a banner, command output, user agent or product
name) and, optionally, a dict of structured data. These are the formats recognized today; the
[CHANGELOG](CHANGELOG.md) has the details and the real banners each was checked against. Text that
matches nothing gives `family=None` and `precision="unknown"`.

The `data` dict is read for these keys:

- `os_release`: the contents of `/etc/os-release` as a string, or a dict of its keys (Linux and BSD).
- `os`: `"windows"` marks the input as Windows when the text doesn't say so.
- MikroTik REST/API fields (`version`, `board-name`, `platform`, `architecture-name`,
  `routerboard`, `model`, ...), as returned by `/rest/system/resource` and `/rest/system/routerboard`.

Each example below is checked by `tests/test_readme.py`: `normalize_os(example).os_key` must equal
the `os_key` shown under it.

| Platform | Recognized inputs | Example and its `os_key` |
| --- | --- | --- |
| Windows | Product names with edition (`Windows 11 Pro`, `Windows Server 2022 Datacenter`), NT versions and builds (`Windows NT 10.0 build 22631`, `10.0.22631`), browser user agents (`Windows NT 10.0; Win64`), SNMP sysDescr (`Software: Windows Version 6.3 (Build 9600 …)`) | `Windows NT 10.0 build 22631 Enterprise x64`<br>→ `cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:x64:*` |
| macOS | `macOS 14.7.2`, `Mac OS X 10.6.8`, `OS X 10.9.5`, Python's `macOS-14.1-arm64`, Darwin versions from `uname -a`, CFNetwork (`Darwin/23.2.0`) and target triples (`apple-darwin19.6.0`), codenames | `macOS 14.7.2`<br>→ `cpe:2.3:o:apple:macos:14.7.2:*:*:*:*:*:*:*` |
| iOS / iPadOS | `iOS 17.5.1`, `iPadOS 16.7.6`, Safari user agents (`CPU iPhone OS 17_5`) | `Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15`<br>→ `cpe:2.3:o:apple:iphone_os:17.5:*:*:*:*:*:*:*` |
| Android | `Android 14`, user agents (`Linux; Android 14; Pixel 8`) | `Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36`<br>→ `cpe:2.3:o:google:android:14:*:*:*:*:*:*:*` |
| HarmonyOS | `HarmonyOS 4.2.0`, `Huawei HARMONYOS 5.0.0.107 SP8` | `HarmonyOS 4.2.0`<br>→ `cpe:2.3:o:huawei:harmonyos:4.2.0:*:*:*:*:*:*:*` |
| Linux | `os_release` data, `uname -a`, distro names with or without the word Linux (`PRETTY_NAME`, `/etc/redhat-release`, `openSUSE Leap 15.6`); distros and their NVD tokens are listed in `data/linux.toml` | `Red Hat Enterprise Linux release 9.4 (Plow)`<br>→ `cpe:2.3:o:redhat:enterprise_linux:9:*:*:*:*:*:*:*` |
| FreeBSD, OpenBSD, NetBSD | `uname -a`, SNMP sysDescr, `freebsd-version -ku`, `os_release` data, SSH banners (`OpenSSH_9.6 FreeBSD-20240104`, `NetBSD_Secure_Shell`) | `FreeBSD fw-01 14.1-RELEASE-p5 FreeBSD 14.1-RELEASE-p5 GENERIC amd64`<br>→ `cpe:2.3:o:freebsd:freebsd:14.1:p5:*:*:*:*:x64:*` |
| BSD derivatives | DragonFly BSD, pfSense, OPNsense, TrueNAS CORE, FreeNAS, GhostBSD, MidnightBSD, HardenedBSD by name or uname (`data/bsd.toml`) | `pfSense host 2.7.2-RELEASE FreeBSD 14.0-CURRENT`<br>→ `cpe:2.3:a:netgate:pfsense:2.7.2:*:*:*:*:*:*:*` |
| Solaris | `uname -a` (`SunOS host 5.11 11.4.0.15.0 i86pc`), `Oracle Solaris 11.3` | `SunOS sol11-prod 5.11 11.4.0.15.0 i86pc i386 i86pc`<br>→ `cpe:2.3:o:oracle:solaris:11.4.0:15.0:*:*:*:*:x86:*` |
| VMware ESXi / ESX | SNMP sysDescr, `vmware -vl`, `esxcli system version get`, `uname -a` (`VMkernel`), the `/sdk` `AboutInfo` | `VMware ESXi 7.0.3 build-20036589`<br>→ `cpe:2.3:o:vmware:esxi:7.0:update_3f:*:*:*:*:*:*` |
| Cisco IOS | `show version`, SNMP sysDescr | `Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE11, RELEASE SOFTWARE (fc3)`<br>→ `cpe:2.3:o:cisco:ios:15.0\(2\)SE11:*:*:*:*:*:*:*` |
| Cisco IOS XE | `show version`, SNMP sysDescr, image file names | `Cisco IOS XE Software, Version 17.9.4a (Amsterdam) C9300-24T, universalk9`<br>→ `cpe:2.3:o:cisco:ios_xe:17.9.4a:*:universalk9:*:*:*:*:*` |
| Cisco IOS XR | SNMP sysDescr (32- and 64-bit formats), `IOS-XR` HTTP `Server:` header | `Cisco IOS XR Software (Cisco ASR9K Series),  Version 6.1.4[Default]`<br>→ `cpe:2.3:o:cisco:ios_xr:6.1.4:*:*:*:*:*:*:*` |
| Cisco NX-OS | `show version`, image file names (`nxos.9.3.5.bin`) | `Cisco Nexus Operating System (NX-OS) Software nxos.9.3.5.bin N9K-C93180YC-FX`<br>→ `cpe:2.3:o:cisco:nx-os:9.3.5:*:*:*:*:*:*:*` |
| Cisco ASA | SNMP sysDescr, AnyConnect `config-auth` responses, WebVPN portal cookies, Telnet banners | `Cisco Adaptive Security Appliance Version 9.16(4)19`<br>→ `cpe:2.3:o:cisco:adaptive_security_appliance_software:9.16.4.19:*:*:*:*:*:*:*` |
| Juniper Junos / Junos OS Evolved / ScreenOS | SNMP sysDescr (all release shapes: `21.4R3-S3.4`, X trains such as `15.1X49-D170.4`, `-EVO`), the JUNOScript greeting (TCP 3221), the Telnet banner, the J-Web login title, `show version`, package names (`jinstall-ex-4300-…`); ScreenOS SSH banners and `get system` | `Juniper Networks, Inc. srx345 internet router, kernel JUNOS 15.1X49-D170.4`<br>→ `cpe:2.3:o:juniper:junos:15.1x49:d170:*:*:*:*:*:*` |
| Fortinet FortiOS | FortiGate banners and image names (`FGT_7.2.7-build1600`) | `FortiGate-100F v7.2.7 build1600 (GA) FGT_7.2.7-build1600`<br>→ `cpe:2.3:o:fortinet:fortios:7.2.7:*:*:*:*:*:*:*` |
| Huawei VRP / YunShan OS | SNMP sysDescr and `display version`; the model maps to NVD's firmware product (`data/huawei.toml`) | `Huawei VRP V800R012C00SPC500 S5720-28X-SI-AC`<br>→ `cpe:2.3:o:huawei:s5700_firmware:v800r012c00spc500:*:*:*:*:*:*:*` |
| MikroTik RouterOS / SwOS | SNMP sysDescr, FTP, Telnet, SSH, WebFig and Winbox banners, `/system resource print` and related CLI/API output, REST data | `RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)`<br>→ `cpe:2.3:o:mikrotik:routeros:7.23.8:*:*:*:*:*:*:*` |
| Palo Alto PAN-OS | SNMP sysDescr, SSH banners, the GlobalProtect portal, `PAN-OS 10.2.7-h3`, `show system info` / XML API output | `PAN-OS 10.2.7-h3`<br>→ `cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:h3:*:*:*:*:*:*` |
| Netgear | Firmware banners with a model | `NETGEAR Firmware V1.0.9.88_10.2.88 R7000`<br>→ `cpe:2.3:o:netgear:firmware:1.0.9.88_10.2.88:*:*:*:*:*:*:*` |

## Combining results

When several sources describe the same host (a scan banner, then `uname -a`, then os-release), parse
each and combine them:

- `choose_best_fact(candidates)` returns the candidate with the highest `precision`, breaking ties
  by `confidence`, then by list order (the earlier one wins). It raises `ValueError` for an empty
  list. Nothing is merged.
- `merge_os(a, b)` returns a new `OSData` and leaves both inputs unchanged:
  - The input that ranks higher (as in `choose_best_fact`; `a` on a tie) is the base. Each of its
    fields that is `None` is filled from the other.
  - When both have a different value, the base's value is kept. `evidence["conflicts"][field]`
    records `[kept, other]`, and for descriptive fields (not the `version_*` fields)
    `evidence["alt"][field]` records the other value.
  - Exceptions: the longer `kernel_version` wins (`5.15.0-122-generic` over `5.15.0`), and
    `like_distros` is the union of both lists, in order, without duplicates.
  - The other evidence keys are combined key by key. When both inputs have the same key, the other
    input's value currently replaces the base's ([#80](https://github.com/johnscillieri/os-normalizer/issues/80) will pin this down).
  - `precision` is recomputed from the merged version fields, `confidence` is the higher of the two
    (raised to the floor for the new precision, see below), and `os_key` is rebuilt.
  - The `policy` argument is reserved; `"auto"` is the only behavior.
- `update_os(existing, text=None, data=None, inplace=False)` runs `normalize_os(text, data)` and
  merges the result into `existing` with `merge_os`. By default it returns a new object; with
  `inplace=True` it copies the merged fields onto `existing` and returns it.

```python
from os_normalizer import choose_best_fact, merge_os, normalize_os, update_os

banner = normalize_os("Linux host 5.15.0-122-generic x86_64")
print(banner.product, banner.precision)  # Linux family

os_release = {"os_release": 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy'}
host = update_os(banner, data=os_release)
print(host.product, host.precision, host.kernel_version)  # Ubuntu patch 5.15.0-122-generic
host.evidence["conflicts"]  # {'product': ['Ubuntu', 'Linux']}
banner.product  # 'Linux'

# A disagreeing source doesn't change the kept values; the conflict is recorded
merged = merge_os(host, normalize_os("Ubuntu 20.04.6 LTS"))
print(merged.version_major, merged.codename)  # 22 Jammy
merged.evidence["conflicts"]["version_major"]  # [22, 20]
merged.evidence["alt"]["codename"]  # 'Focal'

print(choose_best_fact([banner, host]).product)  # Ubuntu
```

## Models

### OSData

Represents structured operating system information:

- `family`: OS family (windows, linux, macos, ios, android, harmonyos, bsd, solaris, esxi, network-os)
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
- `precision`: How much of the version is known (unknown, family, product, major, minor, patch, build;
  see [Precision and confidence](#precision-and-confidence))
- `confidence`: Heuristic score from 0.0 to 1.0, for ranking results
- `evidence`: Evidence used for parsing decisions. `evidence["inferred"]` maps a field to the reason
  it was inferred by rule rather than found in the release data (e.g. a Windows build newer than
  the data); confidence is capped at 0.65 for such results. `merge_os` records conflicts in
  `evidence["conflicts"]` and `evidence["alt"]` (see [Combining results](#combining-results)).
- `os_key`: Canonical key for deduplication (CPE 2.3)

### Precision and confidence

`precision` says how much of the version is known, from least to most specific:

| `precision` | Meaning | Example |
| --- | --- | --- |
| `unknown` | The OS family wasn't recognized. | `hello world` |
| `family` | Only the family is known. | `Linux host` |
| `product` | The product is known but not its version. | `SSH-2.0-PaloAltoNetworks_0.2` |
| `major` | Major version. | `Android 14` |
| `minor` | Major and minor version. | `OpenBSD 7.5` |
| `patch` | Major, minor and patch version. | `macOS 14.7.2` |
| `build` | A build, patch level or similar beyond the version is also known. | `FreeBSD 14.1-RELEASE-p5` |

`confidence` (0.0 to 1.0) is a heuristic score, not a probability. Use it to rank results for the
same host, not as a threshold with a fixed meaning. It's set like this:

- Family detection gives a starting value: 0.6 for most families, 0.65 for ESXi and Solaris, 0.7 for
  network OSes. Unrecognized input gives 0.0.
- The parser raises it to a floor for the precision it reached: 0.60 `product`, 0.70 `major`,
  0.75 `minor`, 0.80 `patch`, 0.85 `build`.
- When a field was inferred by rule rather than found in the release data, it's listed in
  `evidence["inferred"]` and confidence is capped at 0.65. (`merge_os` doesn't keep this cap yet:
  [#73](https://github.com/johnscillieri/os-normalizer/issues/73).)

The exact numbers can change between releases (see
[Versioning and stability](#versioning-and-stability)); the order of `precision` levels won't.

## Release data and new OS versions

Version knowledge (Windows builds and products, macOS Darwin versions and codenames, Linux
distribution names, codenames and CPE tokens, BSD derivatives and their CPE tokens, Huawei model
series and the NVD firmware CPE products they map to, VMware ESXi build numbers and their release
levels) lives in TOML files shipped with the package: `os_normalizer/data/windows.toml`,
`apple.toml`, `linux.toml`, `bsd.toml`, `huawei.toml`, and `vmware.toml`.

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

# load_overrides also accepts a dict with the same structure
load_overrides("my-os-data.toml")
normalize_os("Windows NT 10.0 build 26300").kernel_version  # '26H2'
clear_overrides()
```

Or set `OS_NORMALIZER_DATA=/path/to/my-os-data.toml` (several files separated by `:` on
macOS/Linux, `;` on Windows). Rows merge by key (`start` for builds, `name` for products,
`darwin` for macOS, `id` for distros and BSD derivatives). The library never fetches data from the
network.

## Versioning and stability

The project follows [Semantic Versioning](https://semver.org/). From 1.0, a major release is needed
to break any of these:

- **The public API**: the names exported from `os_normalizer` (`normalize_os`, `merge_os`,
  `update_os`, `choose_best_fact`, `load_overrides`, `clear_overrides`, `OSData`), their parameters
  and the exceptions they raise. Other modules are internal.
- **The `OSData` fields**: their names, types and meanings, and the existing values of `family` and
  `precision`. A new `family` value (a newly supported OS family) is not a breaking change.
- **The `evidence` keys documented as stable**, and their shapes ([#103](https://github.com/johnscillieri/os-normalizer/issues/103)). Other evidence
  keys are diagnostic and may change in any release.
- **The override file format**: the table names and row keys `load_overrides` and
  `OS_NORMALIZER_DATA` accept.

The output for a given input is **not** frozen. Recognizing more input, fixing a wrong result and
refreshing the release data can change any field, including `product` and `os_key`, in a minor or
patch release. For example, a banner that gave `family=None` may now be recognized, or an `os_key`
may change to match the name NVD uses. Such changes are listed under "Fixed" or "Changed" in the
[CHANGELOG](CHANGELOG.md), and ones likely to affect stored results are marked **Behavior change**.
If you store results, store the version of `os-normalizer` that produced them, or re-normalize the
raw input after upgrading.

`confidence` values are heuristic and may change in any release (see
[Precision and confidence](#precision-and-confidence)).

Before 1.0, minor releases may also break the API.

## Architecture

The library follows a modular architecture:

- **os_normalizer.py**: Main orchestration logic that delegates to appropriate parsers
- **parsers/**: OS-specific parsers (macOS, Linux, Windows, Network, Mobile, BSD, Solaris, ESXi)
- **models.py**: Data models for parsed results
- **data/*.toml**: Release data (build maps, products, codenames, distros, CPE tokens)
- **datastore.py** / **overrides.py**: Load the release data and apply user override layers
- **constants.py**: Enums and architecture tables; release-table names kept for compatibility
- **helpers.py**: Utility functions (architecture extraction, confidence calculation)

## Testing

Development uses [uv](https://docs.astral.sh/uv/). `uv run` installs the project and its dev
dependencies into `.venv` on first use.

- Run the tests: `uv run pytest -q` (on Python 3.11, pinned in `.python-version`, the lowest
  supported version)
- Check formatting and lint with Ruff; both must pass with no findings:
  - `uv run ruff format --check .`
  - `uv run ruff check .`
- Type-check with [ty](https://docs.astral.sh/ty/) (settings in `pyproject.toml`); it must pass
  with no findings: `uv run ty check`

`tests/test_readme.py` runs the Python examples in this README and checks each `# value` comment
against the real output, so update those comments when the output changes.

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
