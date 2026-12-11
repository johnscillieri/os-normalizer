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

The main entry point is the `normalize_os` function, which takes a string and an optional data mapping and returns a structured `OSData` result.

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
name) and, optionally, a mapping of structured data. These are the formats recognized today; the
[CHANGELOG](CHANGELOG.md) has the details and the real banners each was checked against. Text that
matches nothing gives `family=None` and `precision="unknown"`.

Each example below is checked by `tests/test_readme.py`: `normalize_os(example).os_key` must equal
the `os_key` shown under it.

| Platform | Recognized inputs | Example and its `os_key` |
| --- | --- | --- |
| Windows | Product names with edition (`Windows 11 Pro`, `Windows Server 2022 Datacenter`), NT versions and builds (`Windows NT 10.0 build 22631`), browser user agents (`Windows NT 10.0; Win64`), SNMP sysDescr (`Software: Windows Version 6.3 (Build 9600 …)`) | `Windows NT 10.0 build 22631 Enterprise x64`<br>→ `cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:x64:*` |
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
| Juniper Junos / Junos OS Evolved / ScreenOS | SNMP sysDescr (all release shapes: `21.4R3-S3.4`, X trains such as `15.1X49-D170.4`, `-EVO`), the JUNOScript greeting (TCP 3221), the Telnet banner, the J-Web login title, `show version`, package names (`jinstall-ex-4300-…`, `junos-install-mx-x86-64-…`); ScreenOS SSH banners and `get system` | `Juniper Networks, Inc. srx345 internet router, kernel JUNOS 15.1X49-D170.4`<br>→ `cpe:2.3:o:juniper:junos:15.1x49:d170:*:*:*:*:*:*` |
| Fortinet FortiOS | FortiGate banners and `get system status` (`FortiGate-100F v7.2.7,build1600,240207 (GA.M)`), firmware image names (`FGT_100F-v7.2.7.M-build1600-FORTINET.out`) | `FortiGate-100F v7.2.7 build1600 (GA) FGT_100F-v7.2.7.M-build1600-FORTINET.out`<br>→ `cpe:2.3:o:fortinet:fortios:7.2.7:*:*:*:*:*:*:*` |
| Huawei VRP / YunShan OS | SNMP sysDescr and `display version`; the model maps to NVD's firmware product (`data/huawei.toml`) | `Huawei VRP V800R012C00SPC500 S5720-28X-SI-AC`<br>→ `cpe:2.3:o:huawei:s5700_firmware:v800r012c00spc500:*:*:*:*:*:*:*` |
| MikroTik RouterOS / SwOS | SNMP sysDescr, FTP, Telnet, SSH, WebFig and Winbox banners, `/system resource print` and related CLI/API output, REST data | `RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)`<br>→ `cpe:2.3:o:mikrotik:routeros:7.23.8:*:*:*:*:*:*:*` |
| Palo Alto PAN-OS | SNMP sysDescr, SSH banners, the GlobalProtect portal, `PAN-OS 10.2.7-h3`, `show system info` / XML API output | `PAN-OS 10.2.7-h3`<br>→ `cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:h3:*:*:*:*:*:*` |
| Netgear | Router and Orbi banners naming NETGEAR (`V1.0.9.88_10.2.88` versions, HTTP titles `NETGEAR Router R6850`, realms `NETGEAR R6400v2`, UPnP); ProSAFE switch SNMP sysDescr, which never says NETGEAR (`GS724Tv4 ProSafe … Smart Switch, 6.3.1.19, B1.0.0.4`, or the bare model `GS110TP`); ReadyNAS (`readynas_os`). `hw_model` is the model as written, and `os_key` uses NVD's per-model product | `NETGEAR Firmware V1.0.9.88_10.2.88 R7000`<br>→ `cpe:2.3:o:netgear:r7000_firmware:1.0.9.88_10.2.88:*:*:*:*:*:*:*` |
| DD-WRT | Telnet banners, with the board in `hw_model` (`Board: Netgear R7000`) | `DD-WRT v3.0-r44715 std (c) 2020 NewMedia-NET GmbH`<br>→ `cpe:2.3:o:dd-wrt:dd-wrt:44715:*:*:*:*:*:*:*` |

### Input types

- `text` must be a `str` (a subclass is fine). Anything else, `None` and `bytes` included, raises
  `TypeError`; decode bytes yourself first, e.g. `banner.decode("utf-8", "replace")`. Use `""`
  when you only have `data`.
- `data` may be any `collections.abc.Mapping` (a `dict`, `types.MappingProxyType`, ...) or `None`.
  Anything else raises `TypeError`. It's only read, never modified, and nested values aren't
  modified either. Keys it doesn't recognize are ignored.
- A recognized key whose value has the wrong type (for example `{"os_release": 5}` or
  `{"os": None}`) is treated as absent: it doesn't raise and isn't converted to a string.
- `update_os(existing, text=None, data=None)` follows the same rules, except that `text` may also
  be `None`.

### The data mapping

Every key `data` is read for, by platform:

| Platform | Key | Value | Effect |
| --- | --- | --- | --- |
| Linux, BSD | `os_release` | The text of `/etc/os-release`, or a mapping of its keys (any case; `ID_LIKE` may be a list or the file's space-separated string) | Distro, version, codename and `like_distros`. On its own it gives Linux, or BSD when its values name FreeBSD, OpenBSD or NetBSD. |
| Linux | `ID`, `ID_LIKE`, `PRETTY_NAME`, `VERSION_ID`, `VERSION_CODENAME` at the top level of `data` | As in os-release | Any of them marks the input as Linux. When there's no `os_release`, they're read as os-release. |
| Windows | `os` | A string; `"windows"` in any case | Marks the input as Windows when nothing earlier matched. |
| MikroTik RouterOS | `platform` | A string; `"MikroTik"` in any case | Marks the input as RouterOS. |
| MikroTik RouterOS | `routerboard` with `model` or `current-firmware` | Any value | Marks the input as RouterOS (a `/rest/system/routerboard` response). |
| MikroTik RouterOS | `version`, `installed-version` | A string, e.g. `"7.16 (stable)"` | Version and release channel. |
| MikroTik RouterOS | `channel` | A string | Release channel, when the version doesn't give one. |
| MikroTik RouterOS | `model`, `board-name`, `board` | A string | `hw_model` (the model first); a differing board name goes in `evidence["board_name"]`. |
| MikroTik RouterOS | `architecture-name` | A string | `arch`. |
| MikroTik RouterOS | `current-firmware`, `factory-firmware`, `upgrade-firmware`, `firmware-type`, `factory-software` | A string | Copied to `evidence` (RouterBOOT, not RouterOS, versions). |

The MikroTik keys are those of `/rest/system/resource`, `/rest/system/routerboard` and
`/rest/system/package/update`; they're only read once the input is recognized as RouterOS, and
non-string values are ignored. Other platforms take no `data` keys: pass their banner or command
output as `text`.

## Combining results

When several sources describe the same host (a scan banner, then `uname -a`, then os-release), parse
each and combine them:

- `choose_best_fact(candidates)` returns the candidate with the highest `precision`, breaking ties
  by `confidence`, then by list order (the earlier one wins). It raises `ValueError` for an empty
  list. Nothing is merged.
- `merge_os(a, b)` returns a new `OSData`. It leaves both inputs unchanged, and the result shares no
  lists or dicts with them, so changing the result (its `like_distros` or nested `evidence`) never
  changes an input.
  - The input that ranks higher (as in `choose_best_fact`: precision, then confidence, then `a` on
    an exact tie) is the base. The other input fills in only what the base lacks, and only when it
    is compatible:
    - **Same OS.** The two inputs have the same `family` (or one has none), and the same `product`,
      or one is generic (precision `family`, such as plain `Linux`), or one is a distribution or
      derivative of the other's base OS (a Linux or BSD result with `distro` set merged with one
      without: `Linux` + `Ubuntu`, `FreeBSD` + `pfSense`). An input with no family and no product
      is compatible with anything. A different OS (Windows and Ubuntu, Ubuntu and Debian, IOS and
      IOS XE) fills in nothing.
    - **Same version.** The version-bound fields (`version_*`, `codename`, `channel`, `release`,
      `pretty_name`, `kernel_version`, `build_id`) are filled in only when the inputs are the same OS and every
      version part both give is equal (one build string containing the other counts as equal).
      The other identity and host fields (`vendor`, `distro`, `kernel_name`, `edition`, `arch`,
      `hw_model`, `like_distros`) need the same OS only.
  - When both have a different value, the base's value is kept, compatible or not.
    `evidence["conflicts"][field]` records `[kept, other]`, and for descriptive fields (not the
    `version_*` fields) `evidence["alt"][field]` records the other value (see [Evidence](#evidence)).
  - Exceptions: for the same OS and version, the longer `kernel_version` wins
    (`5.15.0-122-generic` over `5.15.0`), and for the same OS `like_distros` is the union of both
    lists, in order, without duplicates.
  - Evidence: the base's diagnostic keys (`hit`, `matched_versions`, ...) win when both inputs have
    one, and the other input's keys are added only when it is the same OS. `conflicts` and `alt`
    entries from earlier merges are kept from both inputs (the base's wins for a field both name),
    and a conflict found by this merge replaces an earlier entry for the same field.
  - `precision` and `confidence` stay the base's unless the other input filled something in. Then
    `confidence` is the higher of the two, a filled version part can raise `precision`, and the
    confidence floor for the precision applies (see below). An input that adds nothing (no
    identity, another OS, or nothing new) never raises either, so `update_os(result)` with no new
    input returns an equal result. Inference is handled as described under
    [Precision and confidence](#precision-and-confidence). `os_key` is rebuilt from the merged result.
- `update_os(existing, text=None, data=None, *, inplace=False)` runs `normalize_os(text, data)` and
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

Represents structured operating system information. Each field holds the same kind of value on
every platform. When a value could fit more than one field, the rules below decide where it goes;
[What each platform puts in each field](#what-each-platform-puts-in-each-field) shows them side by
side. Unknown values are `None` (an empty list for `like_distros`).

**Identity**

| Field | Holds | Examples | Not for |
|---|---|---|---|
| `family` | The OS family (`OSFamily`): `windows`, `linux`, `macos`, `ios`, `android`, `harmonyos`, `bsd`, `solaris`, `esxi`, `network-os`. | `linux` | |
| `vendor` | The company or project that makes the OS. | `Microsoft`, `Canonical`, `Cisco`, `Huawei` | the hardware maker, when that's different |
| `product` | The OS's marketing name, without its version. Windows is the exception, where the name includes the marketing version (`Windows 11`, `Windows Server 2022`) because NVD names it that way. | `Ubuntu`, `macOS`, `IOS XE`, `Junos`, `VRP` | the version, edition or device model |
| `edition` | The SKU or feature set of the same release. | `Enterprise`, `Pro`, `universalk9` | release streams (`channel`) |
| `codename` | The release's name. | `Sonoma`, `Jammy`, IOS XE `Amsterdam` | version labels such as `23H2` (`release`) |
| `channel` | The release stream or maturity: which line of releases this belongs to, or how stable it is. | `LTS`, `GA`, `Patch`, `RELEASE`, `CURRENT`, `long-term`, `LTSC 2021` | a specific release in a version line (`release`) |
| `release` | The vendor's named release or update level within a version line, when the vendor names it apart from the version numbers. | Windows `23H2`, ESXi `Update 3f`, `GA`, `8.0b` | anything already spelled out in `version_build` (Junos `R3-S3`, Huawei `SPC500`) |

**Version**

| Field | Holds | Examples | Not for |
|---|---|---|---|
| `version_major`, `version_minor`, `version_patch` | The product's own version as numbers, filled from the left: no minor without a major. Windows uses the NT version (see [Windows version fields](#windows-version-fields)). | Ubuntu `22`, `4`, `3`; Huawei `V200R011C10` → `200`, `11`, `10` | a kernel's version (`kernel_version`) |
| `version_build` | The full version as the vendor writes it, when it has more than three numbers or carries letters (the form NVD and advisories use), or else the build number. | `15.0(2)SE11`, `15.1X49-D170.4`, `V200R011C10SPC500`, `10.2.7-h3`, Windows `22631`, ESXi `20036589`, FreeBSD `p5` | file names (`build_id`) |

**Kernel and platform**

| Field | Holds | Examples | Not for |
|---|---|---|---|
| `kernel_name` | The kernel or base platform, in lowercase. A network OS with no separate kernel uses its own short name. | `linux`, `darwin`, `nt`, `vmkernel`, `freebsd`, `vrp`, `ios-xe` | |
| `kernel_version` | The version of that kernel or base platform, when it is versioned apart from the product. | Linux `5.15.0-91-generic`, Darwin `23.4.0`, NT `10.0.22631`, SunOS `5.11`, VRP platform `5.170`, pfSense's FreeBSD `14.0-CURRENT` | the product's version or a release label |
| `arch` | The CPU architecture. | `x86_64`, `arm64`, `x86` | |
| `distro`, `like_distros` | For Linux and BSD derivatives: the os-release `ID`, and `ID_LIKE` as a list. | `ubuntu`, `["debian"]`; `pfsense` | |
| `pretty_name` | os-release `PRETTY_NAME` (or `NAME`), as given. | `Ubuntu 22.04.4 LTS` | |

**Device**

| Field | Holds | Examples | Not for |
|---|---|---|---|
| `hw_model` | The device model, as written. | `C9300-24T`, `S5720-28X-SI-AC`, `FG-100F`, `R7000` | the product series used for the CPE (in `evidence["series"]`) |
| `build_id` | The firmware image or install package file name, when the text has one. | `cat9k_iosxe.17.03.04a.SPA.bin`, `junos-install-mx-x86-64-17.3R3.10.tgz`, `FGT_100F-v7.2.7.M-build1600-FORTINET.out`, `AR160E-V200R009C10SPC200.cc` | a version string, even one shaped like a build |

**Result metadata**

- `precision`: How much of the version is known (unknown, family, product, major, minor, patch, build;
  see [Precision and confidence](#precision-and-confidence))
- `confidence`: Heuristic score from 0.0 to 1.0, for ranking results
- `evidence`: Details behind the result. `inferred`, `conflicts` and `alt` are stable; the other keys
  are diagnostic and may change in any release (see [Evidence](#evidence)).
- `os_key`: Canonical key for deduplication (CPE 2.3), or `None` when the input isn't recognized
  (no family and no known vendor and product, e.g. `normalize_os("aaaa")`). A recognized family
  with no product still gets its family key: `normalize_os("Linux").os_key` is
  `cpe:2.3:o:linux:linux:*:*:*:*:*:*:*:*`.

#### What each platform puts in each field

One example per platform, with the fields it sets (– is `None`). `tests/test_field_reference.py`
checks every cell against `normalize_os(example)`, so the table can't drift from the parsers. A new
parser adds a row here.

| Example | `product` | `version_*` | `version_build` | `release` | `channel` | `codename` | `kernel_name` | `kernel_version` | `hw_model` | `build_id` |
|---|---|---|---|---|---|---|---|---|---|---|
| `Windows NT 10.0 build 22631 Enterprise x64` | `Windows 11` | `10.0` | `22631` | `23H2` | – | – | `nt` | `10.0.22631` | – | – |
| `Windows 10 Enterprise LTSC 2021` | `Windows 10` | `10.0` | – | `21H2` | `LTSC 2021` | – | `nt` | `10.0` | – | – |
| `Windows NT 6.1 build 7601` | `Windows 7` | `6.1` | `7601` | – | – | – | `nt` | `6.1.7601` | – | – |
| `macOS 14.7.2` | `macOS` | `14.7.2` | – | – | – | – | – | – | – | – |
| `Darwin host 23.4.0 Darwin Kernel Version 23.4.0` | `macOS` | `14` | – | – | – | `Sonoma` | `darwin` | `23.4.0` | – | – |
| `Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X)` | `iOS/iPadOS` | `17.5` | – | – | – | – | – | – | – | – |
| `Mozilla/5.0 (Linux; Android 14; Pixel 8)` | `Android` | `14` | – | – | – | – | – | – | – | – |
| `Huawei HARMONYOS 5.0.0.107 SP8` | `HarmonyOS` | `5.0.0` | `107` | – | – | – | – | – | – | – |
| `Red Hat Enterprise Linux release 9.4 (Plow)` | `Red Hat Enterprise Linux` | `9.4` | – | – | – | – | `linux` | – | – | – |
| `Linux host 5.15.0-91-generic #101-Ubuntu SMP x86_64` | `Ubuntu` | – | – | – | – | – | `linux` | `5.15.0-91-generic` | – | – |
| `FreeBSD fw-01 14.1-RELEASE-p5 FreeBSD 14.1-RELEASE-p5 GENERIC amd64` | `FreeBSD` | `14.1` | `p5` | – | `RELEASE` | – | `freebsd` | – | – | – |
| `pfSense host 2.7.2-RELEASE FreeBSD 14.0-CURRENT` | `pfSense` | `2.7.2` | – | – | `RELEASE` | – | `freebsd` | `14.0-CURRENT` | – | – |
| `SunOS sol11-prod 5.11 11.4.0.15.0 i86pc i386 i86pc` | `Oracle Solaris` | `11.4.0` | `15.0` | – | – | – | `sunos` | `5.11` | – | – |
| `VMware ESXi 7.0.3 build-20036589` | `VMware ESXi` | `7.0.3` | `20036589` | `Update 3f` | – | – | `vmkernel` | `7.0.3` | – | – |
| `Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE11, RELEASE SOFTWARE (fc3)` | `IOS` | `15.0.2` | `15.0(2)SE11` | – | – | – | `ios` | – | `C2960` | – |
| `Cisco IOS XE Software, Version 17.9.4a (Amsterdam) C9300-24T, universalk9` | `IOS XE` | `17.9.4` | `17.9.4a` | – | – | `Amsterdam` | `ios-xe` | – | `C9300-24T` | – |
| `Cisco Nexus Operating System (NX-OS) Software nxos.9.3.5.bin N9K-C93180YC-FX` | `NX-OS` | `9.3.5` | `9.3.5` | – | – | – | `nx-os` | – | `N9K-C93180YC-FX` | `nxos.9.3.5.bin` |
| `Cisco Adaptive Security Appliance Version 9.16(4)19` | `ASA` | `9.16.4` | `9.16(4)19` | – | – | – | `asa` | – | – | – |
| `Juniper Networks, Inc. srx345 internet router, kernel JUNOS 15.1X49-D170.4` | `Junos` | `15.1` | `15.1X49-D170.4` | – | – | – | `junos` | – | `srx345` | – |
| `Junos: 17.3R3.10 junos-install-mx-x86-64-17.3R3.10.tgz` | `Junos` | `17.3` | `17.3R3.10` | – | – | – | `junos` | – | – | `junos-install-mx-x86-64-17.3R3.10.tgz` |
| `FortiGate-100F v7.2.7 build1600 (GA) FGT_100F-v7.2.7.M-build1600-FORTINET.out` | `FortiOS` | `7.2.7` | `7.2.7+build.1600` | – | `GA` | – | `fortios` | – | `FG-100F` | `FGT_100F-v7.2.7.M-build1600-FORTINET.out` |
| `Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5720 V200R011C10SPC500)` | `VRP` | `200.11.10` | `V200R011C10SPC500` | – | – | – | `vrp` | `5.170` | `S5720` | – |
| `RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)` | `RouterOS` | `7.23.8` | – | – | `long-term` | – | `routeros` | – | `CCR1036-8G-2S+` | – |
| `PAN-OS 10.2.7-h3` | `PAN-OS` | `10.2.7` | `10.2.7-h3` | – | – | – | `pan-os` | – | – | – |
| `NETGEAR Firmware V1.0.9.88_10.2.88 R7000` | `Firmware` | `1.0.9` | `1.0.9.88_10.2.88` | – | – | – | `firmware` | – | `R7000` | – |
| `DD-WRT v3.0-r44715 std (c) 2020 NewMedia-NET GmbH` | `DD-WRT` | `3.0` | `r44715` | – | – | – | – | – | – | – |

#### Equality and serialization

Two `OSData` objects are equal when every field is equal, `os_key` included. `OSData` is a mutable
dataclass, so it isn't hashable; use `os_key` (or `to_dict()`) as the key when grouping results.

`to_dict()` returns every field as plain JSON types, ready for `json.dumps`. `family` and
`precision` become their string values. In `evidence`, enums become values, tuples and sets become
lists (sets sorted), mapping keys become strings, and any other non-JSON value becomes `str(value)`.
The dict is a copy, so changing it doesn't change the result. `OSData.from_dict(d)` builds an
`OSData` back: `family` and `precision` strings become enums and missing keys take their defaults.
A key that isn't an `OSData` field raises `TypeError`, and an unknown `family` or `precision` value
raises `ValueError`.

```python
import json

from os_normalizer import OSData, normalize_os

result = normalize_os("Ubuntu 22.04")
data = result.to_dict()
data["family"], data["precision"], data["version_major"]  # ('linux', 'minor', 22)
text = json.dumps(data)
OSData.from_dict(json.loads(text)) == result  # True
```

A value that `to_dict()` converted (a tuple, a set, an enum or an object in `evidence`) comes back
as the converted value, so such a result isn't equal to the original after the round trip. The
results `normalize_os`, `merge_os` and `update_os` return round-trip exactly.

#### Windows version fields

For Windows, the `version_*` fields hold the NT version, not the marketing version. The marketing
name is in `product`. This matches the build numbers Windows reports and the versions NVD uses in
its CPEs (`cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631`).

- `version_major`, `version_minor`: the NT version, e.g. `10.0` for Windows 10, 11 and Server
  2016–2025, `6.3` for Windows 8.1 and `6.1` for Windows 7. A product name with no NT version in the text
  (`Windows 11 Pro`) gets the product's NT version.
- `version_build`: the NT build (`22631`), when the input has one or the product has only one.
- `version_patch`: the update build revision (UBR), when the input has one
  (`10.0.26100.2605` → `2605`).
- `kernel_name`: `nt`.
- `kernel_version`: the NT kernel version: `major.minor`, plus the build and update build revision
  when known (`10.0.22631`, `10.0.26100.2605`, `6.1.7601`).
- `release`: for NT 10.0, the feature update (`23H2`, `1809`) when it is known from the build or
  the text (`Windows 11 24H2`). A feature update in the text counts only if it is a known release
  of that product, and a build number wins over it. Older releases have no feature updates, so it
  is `None`.
- `channel`: the Long-Term Servicing release (`LTSC 2021`, `LTSB 2016`, or `LTSC` without a year).
  When the input has no build, a known LTSC release also gives its feature update in `release`
  (`Windows 10 Enterprise LTSC 2021` → `21H2`).

```python
from os_normalizer import normalize_os

result = normalize_os("Microsoft Windows [Version 10.0.26100.2605]")
print(result.product, result.release, result.kernel_version)  # Windows 11 24H2 10.0.26100.2605
print(result.version_major, result.version_minor, result.version_build, result.version_patch)  # 10 0 26100 2605

result = normalize_os("Windows NT 6.1 build 7601")
print(result.product, result.release, result.kernel_version)  # Windows 7 None 6.1.7601
```

### Evidence

`evidence` is a dict. Three of its keys are stable: from 1.0, their names and shapes change only in a
major release. Each one is present only when it has an entry.

| Key | Shape | Written by |
| --- | --- | --- |
| `inferred` | `dict[str, str]`: field name to the reason it was inferred | parsers; kept or dropped by `merge_os` |
| `conflicts` | `dict[str, list]`: field name to `[kept, other]` | `merge_os`, `update_os` |
| `alt` | `dict[str, value]`: field name to the value that wasn't kept | `merge_os`, `update_os` |

- `inferred`: the keys are `OSData` field names, plus `version` for the `version_major`,
  `version_minor` and `version_patch` fields together. Today they are `product` (a Windows build or
  BSD derivative newer than the data), `distro` (a Linux distribution guessed from a kernel release
  tag such as `.el9`) and `version` (macOS from a Darwin version newer than the data). New keys may
  appear. The reason is text for people to read; don't parse it, it may change in any release. A
  result with `inferred` has `confidence` capped at 0.65.
- `conflicts`: the keys are the `OSData` fields both inputs set to different values, the
  `version_*` fields included. Each value is a two-item list: the value `merge_os` kept, then the
  value it set aside. Entries from earlier merges are kept, and a new conflict for the same field
  replaces the earlier one.
- `alt`: the same keys as `conflicts`, except the `version_*` fields. Each value is the one set
  aside (the second item of the `conflicts` entry).
- The values in `conflicts` and `alt` have the field's own type: `str`, `int`, or `OSFamily` for
  `family`. `OSFamily` is a `StrEnum`, so it equals its string (`'linux'`) and serializes as one.

Every other key (`hit`, `nt_version`, `version_raw`, `release`, MikroTik's firmware fields, ...) is
diagnostic: which parser writes it, its name and its value may change in any release, so don't
depend on them. All evidence values are plain `str`, `int`, `float`, `bool`, `list` and `dict` (and
`OSFamily`), so `json.dumps(result.evidence)` always works.

```python
from os_normalizer import merge_os, normalize_os

guess = normalize_os("Windows NT 10.0 build 99999")
guess.product, guess.confidence  # ('Windows 11', 0.65)
sorted(guess.evidence["inferred"])  # ['product']

merged = merge_os(normalize_os("Linux 5.15.0-122-generic"), normalize_os("Linux 5.15"))
merged.evidence["conflicts"]["kernel_version"]  # ['5.15.0-122-generic', '5.15']
merged.evidence["alt"]["kernel_version"]  # '5.15'
```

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
  `evidence["inferred"]` and confidence is capped at 0.65. `merge_os` and `update_os` keep the flag
  and the cap, unless the other input gives the same value without inferring it.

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
release = "26H2"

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
normalize_os("Windows NT 10.0 build 26300").release  # '26H2'
clear_overrides()
```

Or set `OS_NORMALIZER_DATA=/path/to/my-os-data.toml` (several files separated by `:` on
macOS/Linux, `;` on Windows). The library never fetches data from the network.

### Override format

An override uses the tables and fields of the packaged files. Rows in these tables merge by a key:
a row whose key matches an existing row changes only the fields it gives, and a row with a new key
is added and must then have every required field.

| Table | Key | Required in a new row | Optional |
|---|---|---|---|
| `windows.client_builds`, `windows.server_builds` | `start` | `product` | `end`, `release` |
| `windows.products` | `name` | | `aliases`, `nt`, `cpe`, `build` |
| `apple.macos` | `darwin` | `version`, `codename` | `aliases` |
| `linux.distros` | `id` | | `name`, `aliases`, `codenames`, `vendor`, `cpe_vendor`, `cpe_product` (needs `cpe_vendor`), `cpe_strategy`, `ids`, `min_major` |
| `huawei.series` | `prefix` | `cpe` | |
| `vmware.esxi_builds` | `build` | `version`, `name` | `release`, `level`, `date`, `bulletin` |
| `bsd.derivatives` | `id` | `name`, `vendor`, `kernel`, `match`, `cpe_vendor`, `cpe_product` | `inferred`, `exclude`, `cpe_part`, `cpe_minor_width`, `cpe_legacy`, `version_from_base` |

`windows.ltsc` and `linux.kernel_tags` have no key: an override replaces the whole list, so give
every row in full. `windows.nt_client`/`nt_server` (`"10.0" = "Windows 10"`),
`windows.windows11_min_build`, `huawei.firmware` and `linux.distros.codenames` are replaced or
merged as plain values. The types are those of the packaged files: build numbers, `darwin`,
`year` and `min_major` are integers, lists hold strings.

Every layer is checked before it is used. A misspelled file, table or field, a row without its
key, a value of the wrong type or an incomplete new row raises `ValueError` naming the file,
table, row and field:

```text
>>> load_overrides({"windows": {"client_buildz": [{"start": 26300}]}})
ValueError: override: windows: unknown table(s) windows.client_buildz; expected some of [...]
>>> load_overrides({"windows": {"client_builds": [{"start": 26300}]}})
ValueError: release data with override layers applied: windows.client_builds[34] (start=26300):
missing required field(s) ['product'] (a new row must be complete)
```

`load_overrides` checks the layer on its own and merged with the data and the earlier layers, so
a rejected layer leaves the data exactly as it was. A dict is copied when it is loaded, so
changing it afterwards has no effect. An invalid `OS_NORMALIZER_DATA` file makes every
`normalize_os` call (and `load_overrides`) raise the same `ValueError` until the file is fixed or
the variable unset.

### Threads

`normalize_os`, `merge_os`, `update_os`, `load_overrides` and `clear_overrides` can be called from
several threads at once, on the regular and the free-threaded (no-GIL) CPython builds:

- Each lookup reads a complete, valid snapshot of the release data. The snapshot is built once,
  on first use, and rebuilt after an override changes.
- `load_overrides` and `clear_overrides` run one at a time. A call made after one of them returns
  sees its change, and a rejected layer never becomes visible.
- A single `normalize_os` call that overlaps an override change may use the data from before the
  change for some lookups and from after it for others. Load overrides before parsing if that
  matters.
- `OSData` results are plain objects with no locking: don't change one from one thread while
  another reads it.

## Public API

Everything you need is importable from the package root, and only these names are public:

| Name | What it is |
|---|---|
| `normalize_os` | Parse a string and/or data mapping into an `OSData` |
| `merge_os` | Combine two results (see [Combining results](#combining-results)) |
| `update_os` | Normalize new input and merge it into an existing result |
| `choose_best_fact` | Pick the best of several results |
| `load_overrides` | Add a layer of release-data overrides |
| `clear_overrides` | Remove every override layer |
| `OSData` | The result type |
| `OSFamily` | The enum of `OSData.family` values |
| `PrecisionLevel` | The enum of `OSData.precision` values |

```python
from os_normalizer import OSFamily, PrecisionLevel, normalize_os

r = normalize_os("macOS 14.7.2")
r.family is OSFamily.MACOS  # True
r.precision is PrecisionLevel.PATCH  # True
```

Modules whose names start with an underscore (`os_normalizer._helpers`, `os_normalizer._parsers`,
...) are internal: they can change or disappear in any release, so don't import from them.

## Versioning and stability

The project follows [Semantic Versioning](https://semver.org/). From 1.0, a major release is needed
to break any of these:

- **The public API**: the names exported from `os_normalizer` (see [Public API](#public-api)),
  their parameters and the exceptions they raise. Modules starting with `_` are internal.
- **The `OSData` fields**: their names, types and meanings, and the existing values of `family` and
  `precision`. A new `family` value (a newly supported OS family) is not a breaking change.
- **The stable `evidence` keys** (`inferred`, `conflicts`, `alt`) and their shapes (see
  [Evidence](#evidence)). Other evidence keys are diagnostic and may change in any release.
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

Internal layout, for contributors (none of these modules is public):

- **_os_normalizer.py**: Main orchestration logic that delegates to appropriate parsers
- **_parsers/**: OS-specific parsers (macOS, Linux, Windows, Network, Mobile, BSD, Solaris, ESXi)
- **_models.py**: The `OSData` result type
- **data/*.toml**: Release data (build maps, products, codenames, distros, CPE tokens)
- **_datastore.py** / **_overrides.py**: Load the release data and apply user override layers
- **_constants.py**: Enums and architecture tables
- **_cpe.py**: Build the CPE 2.3 `os_key`
- **_helpers.py**: Utility functions (architecture extraction, confidence calculation)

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

`tests/test_properties.py` uses [Hypothesis](https://hypothesis.readthedocs.io/) to check
guarantees that hold for every input: `normalize_os` never raises, `os_key` is `None` or a
well-formed CPE 2.3 string, `precision` agrees with the version fields, `confidence` stays in range,
and long repetitive input stays fast. The default run is a few seconds; for a deeper search run
`OS_NORMALIZER_HYPOTHESIS_PROFILE=long uv run pytest -q tests/test_properties.py`.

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
