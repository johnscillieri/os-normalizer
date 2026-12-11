# Changelog

All notable changes to this project are documented here.
This file adheres to Keep a Changelog and Semantic Versioning.

## Unreleased

## `v0.11.0` — [2026-12-11]

Settles what each `OSData` field means before 1.0 freezes it: a new `release` field, Windows
`kernel_version` as the NT kernel version, `build_id` only for image file names, and a README field
reference that tests keep in step with the parsers.

### Upgrading from 0.10

- **Windows:** read the feature update (`23H2`) from `release`, not `kernel_version`.
  `kernel_version` is now the NT kernel version (`10.0.22631`) (#190).
- **ESXi:** read the update level (`Update 3f`) from `release`, not `channel` (#190).
- **Override files:** in `windows.client_builds`/`server_builds` rename `channel` to `release`,
  and drop `kernel` from `windows.products` (#190). The old names now raise `ValueError`.
- **`build_id`** is only ever an image or package file name: Huawei results no longer copy
  `version_build` into it (#191).
- `os_key` doesn't change for any of these.

### Added

- **README: what each `OSData` field holds** (#193). The field list is now a reference that says, for every field, what it holds, with examples and what doesn't belong in it (for example `release` vs `channel` vs `version_build`, and `build_id` only for file names). A new "What each platform puts in each field" table shows one example per platform. `tests/test_field_reference.py` checks every cell against `normalize_os`, so the table can't drift from the parsers. The `OSData` field comments match the README, and AGENTS.md points parser work at the reference.

### Changed

- **New `release` field; Windows `kernel_version` is now the NT version** (#190). **Breaking.** `OSData.release` holds the vendor's named release within a version line. Two platforms had put one in a field that means something else:
  - **Windows:** the feature update (`23H2`, `1809`) moves from `kernel_version` to `release`. `kernel_version` is now the NT kernel version, `major.minor` plus the build and update build revision when known: `Windows NT 10.0 build 22631` gives `kernel_version="10.0.22631"`, `release="23H2"` (it was `kernel_version="23H2"`), and `Windows NT 6.1 build 7601` gives `kernel_version="6.1.7601"` (was `"6.1"`). Releases before NT 10.0 have `release=None`.
  - **VMware ESXi:** the update level (`Update 3f`, `GA`, `8.0b`) moves from `channel` to `release`, so `channel` is `None` for ESXi.

  `os_key` doesn't change. `str()` prints `release` in parentheses where it printed the Windows feature update or the ESXi channel. `merge_os`/`update_os` treat `release` as version-bound, like `channel`. **Override format:** the Windows `client_builds`/`server_builds` field `channel` is renamed `release`, and the unused `windows.products` field `kernel` is removed (it always equalled `nt`). An override file that uses either now raises `ValueError`; rename `channel` to `release` and drop `kernel`.

### Fixed

- **`build_id` is the image or package file name, checked against real names** (#191, #192). **Behavior change.** The patterns were written from made-up examples and missed real file names:
  - **Huawei** copied `version_build` into `build_id` (`V200R011C10SPC500` in both). `build_id` is now the `.cc` system software file when the text names one (`flash:/AR160E-V200R009C10SPC200.cc`), and `None` otherwise.
  - **Fortinet** images are named `FGT_<model>-v<version>-build<n>-FORTINET.out` (`FGT_101F-v7.6.0.F-build3401-FORTINET.out`, also `FWF_` and VM images). The pattern only accepted `FGT_7.2.7-build1600`, which no Fortinet source uses, so real names gave no `build_id`. A build number with no version (`FortiOS build0523`) no longer gives `version_build="+build.0523"`. The 7.x release types `(GA.M)`/`(GA.F)` now give `channel="GA"` like `(GA)`.
  - **Juniper** packages named `junos-install-mx-x86-64-17.3R3.10.tgz` (and other `junos-*.tgz`/`.iso`) are read, not only `jinstall-*.tgz`.
  - **Cisco**: ASA's image (`asa9-16-1-smp-k8.bin`) is read, and `.SPA` images (`asa9-16-3-23-lfbff-k8.SPA`) are accepted. IOS XE's `packages.conf` is still not taken as an image.

  `tests/test_build_id.py` pins each vendor's names, with their public sources.
- **ESXi banners with the update level in words keep their build** (#194). In `VMware ESXi 8.0 Update 2 build-22380479` and `VMware ESXi 7.0 Update 3 (build-20036589)`, the words between the version and the build stopped the build from being read, so `version_build` was `None`, the build lookup was skipped and the CPE had no update field. They now give the same build, release level and `os_key` as the numeric form (`cpe:2.3:o:vmware:esxi:8.0:update_2:…`, `cpe:2.3:o:vmware:esxi:7.0:update_3f:…`).

## `v0.10.0` — [2026-12-09]

The last planned release before 1.0. It finishes the pre-1.0 API and behavior changes, so code
written against 0.10 should need no changes for 1.0.

### Upgrading from 0.9

- **Import only from `os_normalizer`** (#99). The submodules are private now (`os_normalizer.models`
  → `os_normalizer._models`, and so on) and the old paths raise `ModuleNotFoundError`.
  `from os_normalizer import OSData, OSFamily, PrecisionLevel, normalize_os, merge_os, update_os,
  choose_best_fact, load_overrides, clear_overrides` covers the public API. The release-table
  snapshots in `constants` (`WINDOWS_BUILD_MAP`, `MACOS_DARWIN_MAP`, ...) and
  `helpers.canonical_key()` are gone (#99, #165): use `OSData.os_key`, and `load_overrides` to
  change the data.
- **Drop `policy=`** from `merge_os` and `update_os` calls, and pass `inplace` to `update_os` by
  keyword (#100). Both now raise `TypeError` otherwise.
- **Unrecognized input has `os_key=None`**, not `cpe:2.3:o:unknown:unknown:…` (#102). Filter or
  group on `None` where you relied on the placeholder.
- **`OSData` equality includes `os_key`** (#106). `OSData.to_dict()` and `OSData.from_dict()` are
  the supported way to serialize results.
- **Overrides are validated** (#107). A layer with an unknown file, table or field, a wrong type
  or an incomplete new row now raises `ValueError` instead of being ignored or breaking later
  parses. Check override files with a `load_overrides` call in your tests.
- **Merging keeps one OS** (#80). `merge_os`/`update_os` fill in fields only from an input that
  describes the same OS, version-bound fields only when the versions agree, and no longer raise
  confidence for an input that adds nothing. The base input's diagnostic evidence wins a clash.
- **Some `os_key`s change**: every Junos (#133) and every Netgear key with a model (#147) now
  matches NVD. `normalize_os` raises `TypeError` for a non-`str` `text` or non-mapping `data`
  (#101).

### Added

- **`OSFamily` and `PrecisionLevel` are exported from `os_normalizer`** (#99). They are the types of `OSData.family` and `OSData.precision`, so `from os_normalizer import OSFamily, PrecisionLevel` is now the supported import. The README has a "Public API" section listing every public name, and `tests/test_public_api.py` pins `os_normalizer.__all__`.
- **README: which `evidence` keys are stable** (#103). A new "Evidence" section lists the stable keys and their shapes: `inferred` (field name to a reason string; the field is `product`, `distro` or `version` today), `conflicts` (field name to `[kept, other]`) and `alt` (field name to the value not kept). Every other key (`hit`, `nt_version`, `version_raw`, `release`, MikroTik's firmware fields, ...) is diagnostic and may change in any release. `tests/test_evidence.py` checks each stable key's shape and that every evidence value is a plain type, so `json.dumps(result.evidence)` works.
- **`OSData.to_dict()` and `OSData.from_dict()`** (#106). `to_dict()` returns every field as plain JSON types (`family` and `precision` as strings; enums, tuples, sets and non-string keys in `evidence` converted), so `json.dumps(result.to_dict())` works for every result. `from_dict()` builds an `OSData` back and raises `TypeError` for an unknown key. Results from `normalize_os`, `merge_os` and `update_os` round-trip through JSON to an equal `OSData`. `dataclasses.asdict` only worked before because the enums are `StrEnum`s and `evidence` happened to hold JSON-friendly values.
- **`py.typed` marker** (#108). The package now ships the PEP 561 marker, so mypy and pyright use its type annotations instead of treating it as untyped. `tests/test_packaging.py` builds the sdist and wheel with `uv build` and checks both contain `py.typed` and every `data/*.toml`.
- **README: supported inputs, combining results, precision/confidence and a versioning policy** (#117). A table lists the recognized input formats per platform with an example and its `os_key`; `merge_os`, `update_os` and `choose_best_fact` are documented (precedence, `evidence["conflicts"]`/`["alt"]`, `inplace`); `precision` levels and how `confidence` is set are explained; and "Versioning and stability" says what SemVer covers from 1.0 and that output for the same input may change in minor and patch releases. `tests/test_readme.py` checks the table examples too.
- **README: what the Windows version fields mean** (#104). For Windows, `version_major`/`version_minor` are the NT version (`10.0` for Windows 11), `version_build` the NT build, `version_patch` the update build revision, and `kernel_version` the feature update (`23H2`) for NT 10.0 or the NT version for older releases. The marketing name stays in `product`. No output changed: this documents the behavior and `tests/test_windows_version_semantics.py` pins it.
- **Type checking with ty** (#113). `uv run ty check` checks the package, tests and scripts, and runs in CI and as the `typecheck` nox session. Fixing its findings changed no output: the iOS/Android version tuple is built without a `type: ignore`, and test expectations use `OSFamily`/`PrecisionLevel` instead of plain strings.
- **Test coverage with branch coverage and a CI threshold** (#114). `uv run pytest --cov` reports line and branch coverage of `os_normalizer` (config in `[tool.coverage]` in `pyproject.toml`), and the CI `coverage` job fails below 95% (baseline 95.37%). Module `if __name__ == "__main__":` demo blocks are excluded.
- **Full test coverage of the public entry points** (#167). `os_normalizer/os_normalizer.py` (`normalize_os`, `merge_os`, `update_os`, family detection) goes from 92% to 100%: tests now pin that a failing CPE build leaves `os_key=None` instead of raising, that `like_distros` from both inputs are merged in order without duplicates, that an inferred macOS `version` survives a merge unless the other input confirms or replaces it, and two family-detection fallbacks (a network keyword with a bare `iOS`, and `android` inside a longer word such as `AndroidTV`). The CI threshold rises to 96%.

- **Netgear switches, ReadyNAS and DD-WRT** (#147, from live Shodan data). ProSAFE switch SNMP sysDescr never says NETGEAR and was unknown. `GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19, B1.0.0.4` now gives `vendor="Netgear"`, `hw_model="GS724Tv4"`, version 6.3.1.19 (boot code in `evidence["boot_version"]`) and `cpe:2.3:o:netgear:gs724tv4_firmware:6.3.1.19`. The same holds for the GS, GSM, XS, M4100/M4300/M5300, S3300 and WC lines, and for a sysDescr that is just the model (`GS110TP`). Switch HTTP titles (`NETGEAR GS748Tv5`, `NETGEAR M4300-8X8F`) and UPnP `Model Number` lines give the model. `ProSafe` without a Netgear model (another company's name) is not taken as Netgear. ReadyNAS banners (`220 ProFTPD Server (NETGEAR ReadyNAS) [NAS]`) give `product="ReadyNAS OS"` and `cpe:2.3:o:netgear:readynas_os`. DD-WRT Telnet banners give `vendor="DD-WRT"`, the board model in `hw_model` and `cpe:2.3:o:dd-wrt:dd-wrt:44715` (NVD versions DD-WRT by SVN revision). On a Netgear board they were taken as Netgear firmware.

- **Junos OS Evolved, ScreenOS and more Juniper banners** (#133, from live Shodan data). Releases ending in `-EVO` (`acx7348 , kernel JUNOS 24.2R2-S4.2-EVO`) and ACX7000 models give `product="Junos OS Evolved"` and `cpe:2.3:o:juniper:junos_os_evolved:24.2:r2-s4`. ScreenOS is recognized from the `SSH-2.0-NetScreen` banner (product only) and from `ScreenOS 6.3.0r12` / `Software Version: 6.3.0r12.0` (`cpe:2.3:o:juniper:screenos:6.3.0:r12`), with NetScreen/SSG/ISG models. The J-Web login title (`Log In - Juniper Web Device Manager`) gives Junos at product precision. The JUNOScript greeting (`os="JUNOS" release="…"`, TCP 3221) and the Telnet banner (`--- JUNOS 21.3R1.7 built …`) are read. `hw_model` now also covers PTX, ACX, NFX, J-series (`j6350`), `vMX`/`vSRX`/`vQFX` and letter-digit suffixes (`srx210he2`, `srx100h2`).
- **Property-based tests** (#115). `tests/test_properties.py` uses Hypothesis (a new dev dependency) on generated input built from vendor names, version shapes and separators, mixed with arbitrary text. It checks that `normalize_os` never raises, `os_key` is `None` or matches the CPE 2.3 formatted-string grammar, version parts fill from the left, `precision` agrees with them, `confidence` is in 0–1 and under the 0.65 cap when a field is inferred, and 200 KB of repetitive input takes under 2 s. `OS_NORMALIZER_HYPOTHESIS_PROFILE=long` runs a deeper search. Known failures were filed and marked: numbers over 4300 digits raised `ValueError` (#175, fixed below) and some regexes were quadratic on long input (#176, fixed below).

### Changed

- **Releases are built, checked and published by CI** (#112). Pushing a `v*` tag runs `.github/workflows/release.yml`: the full CI on the tag, a check that the tag names `project.version`, one build of the sdist and wheel with `twine check --strict` and recorded checksums, the installed wheel smoke-tested from outside the checkout on 3.11, 3.15 and 3.15t, the built sdist's test suite run with pytest only and no `uv` on `PATH`, and then an upload of those same files to PyPI with trusted publishing (once the owner enables it). `RELEASING.md` describes the process and no longer uses API tokens. The package-building tests in `tests/test_packaging.py` now skip outside a git checkout with uv, like `tests/test_sdist.py`: from an unpacked sdist without uv they failed with `uv is needed to build the package`. CI's `sdist` job now runs the suite with uv off `PATH` to keep that working.
- **Package metadata** (#110). The license is the PEP 639 SPDX expression `MIT` with `license-files = ["LICENSE"]` (the `License :: OSI Approved` classifier is dropped, as PEP 639 requires; the build needs `hatchling>=1.27`). New classifiers: `Programming Language :: Python :: 3.15`, `Programming Language :: Python :: Free Threading :: 3 - Stable` (the suite runs on 3.14t and 3.15t, and shared state is locked and tested under threads, #96) and `Typing :: Typed`. The `Changelog` URL points to `CHANGELOG.md` instead of the releases page, and the summary mentions the CPE output. `tests/test_packaging.py` checks the built wheel's METADATA and the sdist's PKG-INFO. `Development Status` stays `4 - Beta` until the 1.0 release.
- **`merge_os` and `update_os` no longer mix different operating systems, and merging in nothing changes nothing** (#80). **Behavior change.** Every field the base lacked was filled from the other input, whatever OS it described: `merge_os(normalize_os("Windows NT 10.0 build 22631 x64"), normalize_os("Ubuntu 22.04.4 LTS"))` gave Windows 11 with `distro="ubuntu"`, `codename="Jammy"`, `version_patch=4` and the CPE version `10.0.22631.4`, and `update_os(normalize_os("aaaa"))` raised confidence from 0.0 to 0.5. The other input now fills in identity and host fields only when both describe the same OS (same family, and the same product, a generic one such as plain `Linux`, or a Linux/BSD distribution of the other's base OS), and version parts, `codename`, `channel`, `pretty_name`, `kernel_version` and `build_id` only when every version part both give also agrees. Disagreements are still recorded in `evidence["conflicts"]`/`["alt"]`. Precision and confidence stay the base's unless the other input filled something in, so merging an empty, unknown or incompatible result, or the same result again, returns an equal result. On a clash of diagnostic evidence keys the base's value now wins (it was the other input's, so `evidence["hit"]` could describe the losing OS); `conflicts`/`alt` entries from earlier merges are kept from both inputs, and a new conflict replaces an earlier one for the same field. The result shares no lists or dicts with the inputs (it shared `like_distros` and nested evidence), so changing it never changes an input. The README describes the rules, and `tests/test_merge_contract.py` pins them.
- **Override layers are checked against the data schema** (#107). **Behavior change.** `load_overrides` and `OS_NORMALIZER_DATA` files only checked the top-level file names, so a misspelled table (`windows.client_buildz`) or field was silently ignored, and an incomplete new row was installed and broke later parses: `load_overrides({"windows": {"client_builds": [{"start": 99999}]}})` made `normalize_os("Ubuntu 22.04")` raise `KeyError('product')`. Every layer is now checked on its own and merged over the data and earlier layers, and the lookup tables are built from the result, before it is installed. An unknown file, table or field, a row without its merge key, a duplicate key, a value of the wrong type, an incomplete new row or an invalid BSD `match` regex raises `ValueError` naming the file, table, row and field, and the data stays as it was. A partial row that updates an existing one is still accepted. A dict passed to `load_overrides` is copied, so changing it afterwards has no effect. An invalid `OS_NORMALIZER_DATA` file makes `normalize_os` and `load_overrides` raise the same `ValueError` until it is fixed. The README documents each table's key and required fields, and `scripts/update_data.py` refuses to write data that doesn't match the schema.
- **Internal modules are renamed with a leading underscore** (#99). **Breaking.** Only the names exported from `os_normalizer` are public. `os_normalizer.constants`, `.cpe`, `.datastore`, `.helpers`, `.models`, `.os_normalizer`, `.overrides` and `.parsers` are now `_constants`, `_cpe`, `_datastore`, `_helpers`, `_models`, `_os_normalizer`, `_overrides` and `_parsers`, and the old paths raise `ModuleNotFoundError`. Import from the package root instead: `from os_normalizer import OSData, OSFamily, PrecisionLevel`. The underscore modules can change in any release.
- **`OSData` equality compares `os_key`** (#106). **Breaking.** `os_key` was `compare=False`, so two results that differed only in their CPE compared equal (`replace(a, os_key="different") == a` was `True`, now `False`). `os_key` is derived from the other fields, so it differs only when one result is inconsistent, and then inequality is the right answer. Code that compares results it built itself must now set the same `os_key`.
- **Unrecognized input gives `os_key=None`** (#102). **Breaking.** It was the placeholder `cpe:2.3:o:unknown:unknown:*:*:*:*:*:*:*:*`, which looks like a real CPE but isn't in NVD, so anything that indexed or joined on `os_key` grouped every unrecognized host under one key. `normalize_os("")`, `normalize_os("aaaa")` and `merge_os` of two unknown results now give `os_key=None`, as does `build_cpe23` for an `OSData` with no family unless both vendor and product are known (`OSData(product="Windows 10")` was `cpe:2.3:o:unknown:windows_10:…`). A recognized family with no product keeps its family key (`normalize_os("Linux")` is still `cpe:2.3:o:linux:linux:*:…`).
- **`normalize_os` checks its input types** (#101). `text` must be a `str` and `data` a `Mapping` or `None`; anything else raises `TypeError` with the argument name and the type given (`normalize_os(None)`, `normalize_os(123)` and `normalize_os(b"Linux")` raised an internal `AttributeError` or a confusing `TypeError`). `update_os` checks the same, with `text` also allowed to be `None`. A recognized `data` key with a value of the wrong type is now ignored: `{"os_release": 5}` was stringified and gave Linux (now unknown), and `{"os": None}` raised `AttributeError`. The README lists every `data` key by platform.
- **`merge_os` and `update_os` no longer take `policy`; `update_os`'s `inplace` is keyword-only** (#100). **Breaking.** `policy` did nothing (any value behaved like `"auto"`), and from 1.0 its name and position would have been frozen. `merge_os(a, b, policy=...)` and `update_os(..., policy=...)` now raise `TypeError`; drop the argument. `update_os(existing, text, data, inplace=True)` is unchanged, but passing `inplace` positionally (`update_os(e, t, d, "auto", True)` or `update_os(e, t, d, True)`) now raises `TypeError`, so an old positional `policy` value can't silently turn on in-place mutation. A keyword-only `policy` can come back in a minor release if real merge policies are added.
- **Netgear `os_key` uses NVD's per-model product** (#147). **Every Netgear `os_key` with a model changes.** NVD has no `netgear:firmware` product; it names firmware per model. `NETGEAR Firmware V1.0.9.88_10.2.88 R7000` now gives `cpe:2.3:o:netgear:r7000_firmware:1.0.9.88_10.2.88` (was `netgear:firmware:…`). Banners without a model keep `netgear:firmware`. A Netgear banner without a version now has `precision="product"`.
- **Junos `os_key` matches NVD** (#133). **Every Junos `os_key` changes.** NVD writes the release level in the CPE `update` field, so `20.4R3-S3` now gives `cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*` (was `junos:20.4r3-s3:*:…`, which matched no NVD entry). X-train releases, which gave no version at all, now parse: `15.1X49-D170.4` gives version 15.1 and `junos:15.1x49:d170`. `version_build` keeps the full release as written, build number included (`21.4R3-S3.4`, was `21.4R3-S3`), and the release level is in `evidence["release"]` (plus `evidence["train"]` for X trains). Precision is `patch` for a release level and `build` when a build number or package is present (was `minor`).

### Removed

- **Release-table snapshots in `constants`** (#99). **Breaking.** `WINDOWS_BUILD_MAP`, `WINDOWS_SERVER_BUILD_MAP`, `WINDOWS_NT_CLIENT_MAP`, `WINDOWS_NT_SERVER_MAP`, `WINDOWS_PRODUCT_PATTERNS`, `MACOS_ALIASES` and `MACOS_DARWIN_MAP` were copies of the packaged data taken at import, kept for compatibility. They ignored `load_overrides()` and `OS_NORMALIZER_DATA`, so they could disagree with what `normalize_os` used. There is no public replacement; the release data is in `os_normalizer/data/*.toml`.
- **`os_normalizer.helpers.canonical_key()`** (#165). It was never called and was not exported from `os_normalizer`; `OSData.os_key` replaced it. Code that imported it from `os_normalizer.helpers` should use `os_key` instead.

### Fixed

- **Long repetitive input no longer takes quadratic time** (#176). Several regexes rescanned the rest of a line, or a long run of characters, from every starting point, so a large banner made `normalize_os` take seconds to minutes on untrusted input: 200 KB of `"Linux "` took 23 s, and a Cisco version banner followed by `"1." * 100000` took 56 s. Fixed: the Linux kernel and release fallbacks, the Darwin and Huawei VRP version regexes (the scan after a keyword stops at the next keyword), Cisco image names and BSD SSH date stamps (a token is matched only from its start), the DD-WRT `Board:`, UPnP `Model Number:` and MikroTik `routerboard:` lines (`^\s*` no longer spans blank lines), BSD derivative versions (possessive separators), ESXi `VMkernel`, FreeBSD patch levels, the Huawei model regexes (a model has one way to match, and the uptime line is searched up to its last `uptime is`), and MikroTik SNMP board names (the same one-way split). The captured values are unchanged. All twelve known slow inputs in `tests/test_properties.py`, plus eight found by scanning the suite's inputs repeated or padded to 8 and 16 KB, run in under 0.2 s at 200 KB. There is still no limit on input length.
- **An override loaded while another thread built the release tables could be lost** (#96). A thread that started building the cached tables before `load_overrides` (or `clear_overrides`) and finished after it stored tables made from the old layers, so every later parse ignored the change until the next reset; on first use several threads could also each build the tables. Reproduced deterministically on the regular and free-threaded builds. The merged data and the tables are now one snapshot, built under a lock that `load_overrides` and `clear_overrides` also hold, so a lookup that starts after either returns sees the change, and first use builds once. The README's new "Threads" section lists what is and isn't guaranteed. `tests/test_concurrency.py` forces the interleavings with events and barriers.
- **`normalize_os` no longer raises on a number longer than 4300 digits** (#175). Python's `int()` refuses longer decimal strings, so a banner or `data` value with a huge run of digits (`Ubuntu 111…1.04`, `Windows NT 111…1.0`, `{"ID": "ubuntu", "VERSION_ID": "111…1"}`, and the same in every parser) raised `ValueError` on untrusted input. Version number parts are now read with at most 9 digits and never from inside a longer run of digits, so a longer number gives no version part (not its first or last 9 digits), and the rest of the result is unchanged. Python's integer-conversion limit is left on. The Huawei VRP `R` part no longer takes the first 3 digits of a longer number either (`V200R8888888888C00` gave minor 888, now none).
- **Odd os-release `VERSION_ID` values** (#115). `VERSION_ID="²"` raised `ValueError` (`str.isdigit()` accepts superscripts, `int()` doesn't). `VERSION_ID=".0."` set `version_minor` with no `version_major`, and `"0.0(0)0 .0."` set a patch with no minor. Version parts now fill from the left and stop at the first part that isn't a number.
- **`precision` is `unknown` only when no family was recognized** (#115). A banner whose family and product were found but no version, such as `Cisco IOS`, `FortiGate` or `macOS`, gave `precision="unknown"`; it now gives `"product"` (or `"family"` when there's no product either). A Cisco image or Junos package name with no version (`Cisco IOS c9300-universalk9.bin`, `Junos jinstall-x.tgz`) gave `"build"` with no version fields; it's now `"product"`, and `"build"` still applies when a version is known. The name stays in `build_id`.
- **`os_key` stays a valid CPE for free-text fields** (#115). A value taken from the input, such as a MikroTik `architecture-name` of `"x86 64"`, was written with an escaped space (`x86\ 64`), and control or non-ASCII characters went in unquoted, neither of which CPE 2.3 allows. Whitespace now becomes `_` (`x86_64`) and other characters outside printable ASCII are dropped. A value with nothing left is `*`.
- **`merge_os` records a longer `kernel_version` conflict the right way round** (#103). When the other input's longer `kernel_version` won (`5.15.0-122-generic` over the base's `5.15`), `evidence["conflicts"]["kernel_version"]` was `["5.15", "5.15.0-122-generic"]`, with the kept value second, and `evidence["alt"]["kernel_version"]` held the kept value. It is now `["5.15.0-122-generic", "5.15"]` and `alt` holds `"5.15"`, as documented.
- **`evidence["hit"]` is a plain string** (#103). It held the `OSFamily` member (`OSFamily.WINDOWS`); it now holds `"windows"`. The two compare equal and serialize the same, so only code checking `type()` or `is` notices.
- **Windows feature update and LTSC release in the text are kept** (#155). With no build number, the feature update was dropped: `Windows 11 24H2` gave `kernel_version=None` and `cpe:2.3:o:microsoft:windows_11:10.0`. It now gives `kernel_version="24H2"` and `cpe:2.3:o:microsoft:windows_11_24h2:10.0`. The same holds for `Windows 11 version 24H2`, `Windows 10 1809` and `Windows Server 2022 21H2`. A token counts only if it is a known release of that product in `data/windows.toml`, so years such as `Server 2016` and unknown tokens such as `99H2` are ignored. A build number in the text still wins (`Windows 11 24H2 build 22631` is `23H2`). LTSB/LTSC releases now go in `channel` (`LTSC 2021`, `LTSB 2016`, or `LTSC` with no year; was dropped). `edition` stays `Enterprise`. A new `ltsc` table in `windows.toml` gives each known LTSC release's feature update, so `Windows 10 Enterprise LTSC 2021` gives `kernel_version="21H2"` and `windows_10_21h2`. The `Windows 11 IoT Enterprise LTSC` snapshot now has `channel="LTSC"`.
- **Escaped characters in an os-release `CPE_NAME`** (#89). For a distro not in `data/linux.toml`, the vendor and product come from `CPE_NAME`, which was split on every colon. A quoted colon moved the components: `cpe:2.3:o:acme\:labs:widget:1:…` gave vendor `acme\` and product `labs`, and `os_key` became `cpe:2.3:o:acme\\:labs:1:…` (double-quoted, `widget` lost). The value is now read as NISTIR 7695 defines: backslash quoting for `cpe:2.3:` and percent-encoding for `cpe:/` (`acme%3alabs`). Both now give `cpe:2.3:o:acme\:labs:widget:1:…`. A `CPE_NAME` with an empty, `*` or `-` vendor or product, an unquoted wildcard, a bad escape, or too many components is ignored, and the generic `linux:<id>` tokens are used. Components after the product may still be missing (`cpe:2.3:o:amazon:amazon_linux:2023`).
- **`data` may be any mapping, and top-level os-release keys are read** (#101). The Linux and BSD parsers only read `os_release` when `data` was a real `dict`, so a `MappingProxyType` (or an `os_release` given as one) was ignored: `normalize_os("", MappingProxyType({"os_release": "ID=ubuntu\nVERSION_ID=22.04"}))` gave plain Linux (now Ubuntu 22.4). Top-level os-release keys (`{"ID": "ubuntu", "VERSION_ID": "22.04"}`) marked the input as Linux but were otherwise dropped; they're now read as os-release when there's no `os_release`. An `ID_LIKE` string in an os-release mapping is split like the file's (`"rhel centos fedora"` gives three `like_distros`, was one). `data` is never modified.
- **Netgear `hw_model` covers RAX and other current model families** (#83). Only `R` or `N` followed by three or four digits was read, so `NETGEAR Firmware V1.0.9.88_10.2.88 RAX50` gave `hw_model=None` (now `RAX50`). Nighthawk (`RAX`, `RAXE`, `RS`, `XR`), Orbi (`RBR`, `RBS`, `RBK`, `RBE`, `CBR`), cable and DSL (`C`, `CAX`, `D`), mesh and extenders (`MR`, `MK`, `EX`, `EAX`), LTE (`LAX`, `LBR`), `WNR`/`WNDR` and `WAC`/`WAX` models are now read in full, including a hardware revision (`R6400v2` was `R6400`). A model joined to other letters or digits, or a serial-port name such as `RS232`, is not taken as a model, and an `N300` speed class gives way to a real model in the same text. A model token without the word `netgear` still names no vendor. Version and `os_key` are unchanged.
- **Juniper `hw_model` keeps the full model** (#82). QFX models were cut at the first hyphen: `Junos: 20.4R3-S3 … QFX5120-48Y` gave `QFX5120` (now `QFX5120-48Y`), and `QFX5120-48Y-8C` and `QFX10002-36Q` gave the series only. EX models with a two-letter suffix, a letter segment or no suffix were missed: `EX4300-48MP`, `EX2300-C-12P` and `EX9208` gave None. `hw_model` is now the model as written (case kept), with up to three hyphenated suffixes; version, package, precision and `os_key` are unchanged.
- **A Linux distro's release is no longer reported as the kernel version** (#74). When the text had no `kernel`/`uname` keyword, the first dotted number after "Linux" became `kernel_version`, even when it was the distro's release: `Rocky Linux 9.3 Linux 5.14.0` gave `9.3` (now `5.14.0`), and `Linux Mint 21.3`, `Red Hat Enterprise Linux release 9.4`, `CentOS Linux 7.9.2009`, `Kali Linux 2024.1` and `Amazon Linux 2023.4.20240401` gave their release (now None). 12 of the real os-release `PRETTY_NAME` fixtures were affected. The distro and version fields were already right and `os_key` is unchanged.
- **macOS versions are read in full and from every recognized spelling** (#75). The patch was dropped and only the `macOS` spelling was read: `macOS 14.7.2` gave 14.7 (now 14.7.2, `precision="patch"`, `cpe:2.3:o:apple:macos:14.7.2`), and `Mac OS X 10.6.8`, `MacOSX 10.15`, `OS X 10.9.5` and `macOS-14.1-arm64-arm-64bit` gave no version (now 10.6.8, 10.15, 10.9.5 and 14.1). A written version also adds what a Darwin or codename hint lacks when they agree (`Mac OS X 10.15.7 Darwin 19.6.0` gives 10.15.7); when they disagree the hint still wins. The browser user-agent token `Mac OS X 10_15_7` is still not read as a version, because browsers freeze it.
- **A generic firmware string is no longer taken as Netgear** (#77). Any text with the word `firmware` went to the Netgear parser: `Acme firmware V1.2.3`, `Firmware V2.0.1 build 5` and `Printer firmware version 3.1` gave `vendor="Netgear"`, `family="network-os"` and `cpe:2.3:o:netgear:firmware:…`. Netgear now needs the word `netgear`, and a bare `firmware v…` is no longer a network-OS signal. Such text is now unknown (`family=None`, `os_key=None`, see #102), like any other unrecognized text. Text already known to be network OS but with no vendor stays `Unknown-Network`. Banners that name Netgear (`NETGEAR Firmware V1.0.9.88_10.2.88 R7000`) are unchanged.
- **TrueNAS kernels keep their `+truenas` tag** (#74): `Linux 6.12.113-production+truenas` gives `kernel_version="6.12.113-production+truenas"` (was `6.12.113-production`) and `5.10.142+truenas` gives `5.10.142+truenas` (was `5.10.142`).

## `v0.9.0` — [2026-12-06]

### Added

- **Palo Alto Networks PAN-OS is recognized** (#44). It used to give `cpe:2.3:o:unknown:unknown`. Checked against 383 live Shodan SNMP banners and 28 SSH banners: all now give `vendor="Palo Alto Networks"`, `product="PAN-OS"`. No live banner carries a version, so these are `precision="product"`. Now:
  - banners: SNMP sysDescr (`Palo Alto Networks PA-400 series firewall`, `VM-Series firewall`, `WildFire Appliance`), with the series in `hw_model` (`PA-400`); SSH (`SSH-2.0-PaloAltoNetworks_0.2`); the GlobalProtect portal title or `/global-protect/login.esp`;
  - versions from `PAN-OS 10.2.7-h3` text and from `show system info` / XML API output (`sw-version`, `model`);
  - `os_key` follows NVD: `cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:h3`, with the hotfix in the update field (`*` when the text has none);
  - text that only names the vendor (Palo Alto's Cortex Xpanse scanner user agent, URL-filtering block pages) is not taken as PAN-OS.
- **TrueNAS on Linux** (#60): TrueNAS SCALE (22.02-24.10) and TrueNAS 25.04+ are Linux distros (`data/linux.toml`): `TrueNAS-25.10.8. … Software: Linux 6.12.113-production+truenas` gives `product="TrueNAS"`, vendor iXsystems, 25.10.8, `cpe:2.3:o:ixsystems:truenas:25.10.8`; `TrueNAS-SCALE-24.10.2` gives `TrueNAS SCALE` (it was unknown). NVD has no token for these releases, so the CPE tokens follow the name, and year.month releases keep the month's zero (`25.04.2`). A new `min_major` distro field keeps the FreeBSD-based TrueNAS CORE 12/13 out of Linux when the text doesn't say Linux.
- **MikroTik RouterOS is recognized** (#43). It used to give `family=None` and `cpe:2.3:o:unknown:unknown` for every banner. Checked against 1,407 live Shodan banners: all now give `vendor="MikroTik"`, `product="RouterOS"`, and all 788 that carry a version parse it. Now:
  - banners: SNMP sysDescr (`RouterOS RB4011iGS+`, `RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)`), FTP (`MikroTik FTP server (MikroTik 6.44.3) ready`), Telnet (`MikroTik v6.34.3 (stable)`), WebFig, Winbox (`roteros.jg: 7.24.4`), SSH (`ROSSSH`), PPTP/L2TP (`Vendor: MikroTik`);
  - device output: `/system resource print`, `/system routerboard print`, `/ip neighbor print detail` (MNDP) and `/export` headers, as CLI `key: value` lines, API `=key=value` words, or a REST JSON dict passed as `data`;
  - the board goes in `hw_model` (`model` from `routerboard print` first, then `board-name`), the release channel in `channel`, and `architecture-name` in `arch`. RouterBOOT `current-firmware`/`factory-firmware` are the bootloader, not RouterOS, so they go only in `evidence`;
  - `os_key` follows NVD: `cpe:2.3:o:mikrotik:routeros:6.49.10`, with pre-releases in the update field (`routeros:7.15:rc2`);
  - MikroTik SwOS (`MikroTik SwOS`, `SwOS Lite`) is kept apart as `product="SwOS"`.
- **ESXi update level from the build number** (#56). New `data/vmware.toml` lists all 401 ESXi builds (4.0–9.1), refreshed by `scripts/update_data.py`. When the text names no exact release, the build sets `channel`, `evidence["release"]`, `evidence["bulletin"]` and the NVD update field: `VMware ESXi 7.0.3 build-20036589` gives `esxi:7.0:update_3f` (was `esxi:7.0:*`), `VMware ESXi 6.0.0 build-7967664` gives `esxi:6.0:600-201803001`, and `VMware ESXi 8.0.0 build-20513097` gives `esxi:8.0:-` (GA). The lookup is skipped when the build belongs to a different release line, and for classic ESX. ESXi 9.x builds set only `evidence["release_name"]`.

### Changed

- **VMware ESXi `os_key` follows NVD** (#46). The version is `major.minor` and the update field carries the release level, as NVD writes it. Before: `cpe:2.3:o:vmware:esxi:7.0.3:20036589` (no NVD CPE has a build in the update field). After:
  - 7.0 and later: `esxi:7.0:update_3l`, `esxi:8.0:b` for lettered patches, `-` for GA;
  - 5.x/6.x: the patch bulletin (`esxi:6.0:600-201803001`) when known, otherwise the bare level (`esxi:4.1:2`);
  - the update field is set only from an exact release: a release name (the `Alternate Names` list in an `/sdk` summary, or a lettered `vmware -vl` line such as `VMware ESXi 7.0 Update 3d`), or the build number looked up in `data/vmware.toml` (#56). An unlettered `Update 3` with an unknown build sets `channel` and leaves the CPE update as `*`.

### Fixed

- **Cisco IOS versions keep their closing parenthesis** (#65). Versions such as `12.4(25d)` and `15.0(2)` lost their final `)` in `version_build`, `evidence["version_raw"]` and the CPE (`cisco:ios:12.4\(25d`). They now give `12.4(25d)` and `cpe:2.3:o:cisco:ios:12.4\(25d\)`, as NVD lists it; an enclosing `(Version 15.0(2))` gives `15.0(2)`, and a sentence-ending `.` is still left out. Truncated text with an unclosed bracket (`Version 12.4(25d`) now gives `12.4` instead of `12.4(25d`.
- **"ios" and "darwin" inside other words are no longer iOS / macOS** (#66). Family detection matched substrings, so `Nagios Core 4.4.6`, "scenarios" or "radios" gave `family=ios`, `FortiOS 7.2.4` gave iOS instead of `network-os`, and an `X-Powered-By: Darwin` HTTP header gave macOS. iOS now needs the whole word `iOS`/`iPadOS`. macOS needs `macOS`/`MacOSX`, `Mac OS X`, or `Darwin` with a kernel version (`Darwin 24.0.0`, `Darwin/23.2.0`, `Darwin-19.6.0`, `apple-darwin19.6.0`) or `Darwin Kernel`. In the saved #44 Shodan pulls (6,043 banners), 13 change family: 11 Nagios pages and 2 `X-Powered-By: Darwin` pages, all false positives.
- **Text with a word ending in "nt" is no longer Windows** (#64). Family detection matched the substring `"nt "`, so `541 5.4.1 Content blocked by Palo Alto Networks Firewall` gave `family=windows` and `cpe:2.3:o:microsoft:windows:5.4.1`, and "client ", "agent " or "parent " did the same. "NT" now counts only as a whole word with a version (`NT 6.1`, `NT10.0`) or followed by `kernel`, `build`, `server`, `workstation` or `authority`. In the saved #44 Shodan pulls, 52 banners (SMTP rejects and HTTP responses) that were Windows no longer are; none of them was a Windows host.
- **Cisco ASA is recognized** (#45). It used to give `product="Cisco OS"` with a malformed CPE (`cisco_os:9.6\(1`, closing parenthesis dropped), and WebVPN portals weren't detected at all. Checked against 190 unique live Shodan ASA banners: all now give `product="ASA"` and `kernel_name="asa"`, and all 89 that carry a version parse it. Now:
  - banners: SNMP sysDescr (`Cisco Adaptive Security Appliance Version 9.6(4)3`), the AnyConnect `config-auth` response (`Version: 9.3(1)`), WebVPN portals recognised by their `webvpnlogin`/`webvpn_portal` cookies alone, and `Cisco ASA` Telnet banners;
  - `version_build` keeps Cisco's spelling (`9.16(4)19`, interim `9.12(4.37)`), with major/minor/patch from its numbers;
  - `os_key` follows NVD, which moved ASA to part `o` in 2023 and writes versions dotted: `cpe:2.3:o:cisco:adaptive_security_appliance_software:9.16.4.19`;
  - Firepower Threat Defense text that mentions an ASA version isn't labelled ASA.
- **BSD derivatives and appliances** (#48): DragonFly BSD, pfSense, pfSense Plus, OPNsense, TrueNAS CORE, FreeNAS, GhostBSD, MidnightBSD and HardenedBSD are recognized (data in `data/bsd.toml`). `family` stays `bsd`. `product`/`vendor`/version name the derivative, and the BSD underneath goes to `kernel_name`/`kernel_version` (`pfSense host 2.7.2-RELEASE FreeBSD 14.0-CURRENT` gives pfSense 2.7.2, kernel `freebsd 14.0-CURRENT`, `cpe:2.3:a:netgate:pfsense:2.7.2`). `os_key` uses NVD's token, including the `a` part where NVD lists an appliance as an application. OPNsense and HardenedBSD are also inferred from their source branch in FreeBSD uname output (marked `evidence["inferred"]`). TrueNAS SCALE / 24.10+ (Linux) is unchanged. **Behavior change:** pfSense and TrueNAS banners that used to give `product="FreeBSD"` now give the appliance.
- **Linux distros from real os-release files** (#49). 49 verbatim `/etc/os-release` files (official container images and chef/os_release) are now test fixtures, with their `PRETTY_NAME` as free-text cases. Fixed what they exposed:
  - new distros in `data/linux.toml`: openSUSE Leap / Leap Micro / Tumbleweed, SLE Micro, Linux Mint, Kali, Raspbian, Devuan, Pop!_OS, elementary OS, Zorin OS, Parrot, Ubuntu Core, Manjaro, EndeavourOS, Gentoo, NixOS, Void, Photon OS, Flatcar, CoreOS, Bottlerocket, Talos, Clear Linux, Wolfi; `sles_sap` is an ID of SLES;
  - `os_key` uses NVD's tokens: `opensuse-leap` 15.6 gives `opensuse:leap:15.6` (was `linux:opensuse_leap`), Mint `linuxmint:linux_mint:21.3`, Rocky `resf:rocky_linux:9.5` (was `rocky:rocky`), SLES `suse:linux_enterprise_server:15:sp6` (was `suse:sles:15`, from CPE_NAME). Distros with no NVD entry (Kali, Raspbian, Pop!_OS, ...) use the vendor's naming, e.g. `kali:kali_linux:2024.1` (was `linux:kali_gnu\/linux`);
  - an os-release `CPE_NAME` is used only for distros not in the data file, since SUSE's (`suse:sles`, `suse:suse-microos`) aren't NVD names; an unlisted distro's product token no longer carries punctuation from `NAME`;
  - rolling releases (Arch, Tumbleweed, Gentoo, Void, EndeavourOS, Wolfi) leave the CPE version as `*` instead of a snapshot date or package version; NixOS and Pop!_OS keep the zero-padded `YY.MM`;
  - free text names a distro without the word "Linux": `openSUSE Leap 15.6`, `Pop!_OS 22.04 LTS`, `CentOS Stream 9`, `Ubuntu 22.04.4 LTS` used to give `family=None`. `Linux Mint 21.3` is no longer read as `uname -a` from a host called "Mint", and `SUSE Linux Enterprise Server 15 SP6` keeps the service pack;
  - an `os_release` with no text is detected (Linux, or BSD for FreeBSD/OpenBSD/NetBSD files).
- **BSD patch levels, SSH banners and uname output** (#47). Now:
  - the FreeBSD patch level is kept: `FreeBSD 14.1-RELEASE-p5` gives `version_build="p5"` (precision `build`), from free text, `uname -a`, SNMP sysDescr, `freebsd-version -ku` (highest level wins) and os-release `VERSION`;
  - FreeBSD `os_key` follows NVD's update field: `freebsd:14.1:p5`, `freebsd:14.0:beta3`, `freebsd:13.2:rc1`, `freebsd:14.0:rc4-p1`; `-ALPHAn` is a recognized channel;
  - SSH banners no longer invent a version: `OpenSSH_9.6 FreeBSD-20240104` used to give FreeBSD 6 and `SSH-2.0-OpenSSH_8.8 FreeBSD-20211221` FreeBSD 2.0; both now give FreeBSD with no version. `NetBSD_Secure_Shell` banners now give `product="NetBSD"` instead of `BSD`;
  - `uname -a` with a `-CURRENT` release or OpenBSD `-current (GENERIC.MP)` is no longer detected as Windows (the `"nt "` check matched "current"), and a hostname such as `fw-01` no longer supplies the version. Bare integers and IP addresses are never read as a release.
  - appliance banners built on FreeBSD take the channel and patch level from the FreeBSD release, not the appliance's: `pfSense host 2.4.5-RELEASE-p1 pfSense FreeBSD 11.3-STABLE` gives FreeBSD 11.3, `STABLE`, no patch level (it used to give `RELEASE` and `freebsd:11.3:p1`).
  - checked against 257 live Shodan banners (66 unique: FreeBSD/OpenBSD SNMP sysDescr, including pfSense and TrueNAS, plus FreeBSD and NetBSD SSH banners); all give the right variant, release, channel and patch level.
- **VMware ESXi coverage** (#46), checked against 1,178 live Shodan ESXi banners (SNMP sysDescr, `/sdk` summaries, Host Client page):
  - the release level goes in `channel` (`Update 3l`, `GA`, `8.0b`) on 769 banners (0 before), with the patch bulletin in `evidence["bulletin"]`;
  - now parsed: ESXi 3.5 (`VMware ESX Server 3i 3.5.0`), classic ESX (`VMware ESX 4.1.0`, `product="VMware ESX"`, NVD `vmware:esx`), and ESXi 9's `VMware ESXi 9.1.0.0200.25557999`;
  - command output: `esxcli system version get` (`Build: Releasebuild-18538813`, indented or PowerCLI `Build : …`), `vmware -vl`'s release line, and `uname -a`, where `#1` used to be taken for the build;
  - SOAP `/sdk` `AboutInfo` elements (`<version>`, `<build>`, `<apiVersion>`);
  - `OS Type: vmnix-x86` is no longer read as a 32-bit `x86` arch.
- **Cisco IOS XR is no longer reported as classic IOS** (#42). Every live IOS XR SNMP banner checked (371 from Shodan) used to give `product="IOS"` and `cisco:ios:<version>`, so IOS XR CVEs were matched against IOS CPEs. Now:
  - `product="IOS XR"`, `kernel_name="ios-xr"`, and `os_key` uses NVD's `cisco:ios_xr` product (`cpe:2.3:o:cisco:ios_xr:6.1.4:*:*:*:*:*:*:*`);
  - the platform goes in `hw_model` (`ASR9K`, `NCS-5500`, `NCS540L`, `ASR9001`), from 32-bit `(Cisco ASR9K Series)`, 64-bit `(NCS-5500)` and line-separated formats;
  - the version stays plain dotted, as NVD writes it; a train tag (`[Default]`, `[Fretta]`) goes in `evidence["train"]`, SMU IDs (`.CSCvd12345`) in `evidence["smu"]`, and the eXR `LNT` suffix in `evidence["variant"]`;
  - `IOS-XR` (an HTTP `Server:` header) and `IOS XRv 9000` are recognized, and an `IOS XR` banner without the word Cisco is no longer taken for Apple iOS.

## `v0.8.0` — [2026-12-05]

### Added

- Huawei YunShan OS (VRP's successor) is recognized (#27). Its banners used to be reported as `product="VRP"` with no platform version. Now:
  - `product="YunShan OS"`, `kernel_name="yunshan"`, and the YunShan OS version (`Version 1.25.0.1`) goes in `kernel_version`;
  - the product version (`V600R025C00SPC100`), series and model are parsed as for VRP;
  - `os_key` uses the same NVD `<series>_firmware` scheme as VRP (`huawei:ar5700_firmware:v600r025c00spc100`), and `huawei:yunshan_os` when there is no model. NVD had no YunShan products on 2026-12-05.

### Changed

- **Huawei `os_key` for series that are only a name:** when the version line gives just a name (`ATN`, `Eudemon`), the CPE product now comes from the exact model when there is one. Before: `huawei:atn_firmware`, `huawei:eudemon_firmware`. After: `huawei:atn910b_firmware`, `huawei:eudemon9000e_firmware`. Banners with no model (`SBC`) are unchanged (#27).

## `v0.7.1` — [2026-12-05]

### Fixed

Huawei VRP banner formats found in live SNMP data (649 Shodan banners). Fully parsed banners go from 557 to 614 (#31).
- The series is now read when it contains `&` or `+` (`NE40E&80E`, `AR207G-HSPA+7`).
- The series is now read when it comes after the version without parentheses (`Version 5.170 USG6500 V500R…`, `Version 3.30 Eudemon 1000E V100R…`).
- A version glued to the series (`SVN5560V200R001C01`) is now split into series and version.
- The VRP platform version is now read from old VRP 1.x/3.x/5.20 banners (`VRP Software Version 5.20, Release 2207P02`).
- `Patch:` lines are read like `Patch Version:`.
- Models with a `Quidway` prefix, and a bare model on the last line (`ATN910B`), are recognized.
- Series ASG, ATN, MA, ME and SBC now get a series-based CPE product (`sbc_firmware`) instead of falling back to `huawei:vrp`.

## `v0.7.0` — [2026-12-05]

### Added

- Huawei VRP `display version` and SNMP `sysDescr` parsing (#26):
  - the VRP platform version (`Version 5.170`) goes in `kernel_version`;
  - the product version's V/R/C parts (`V200R011C10SPC500`) fill version_major/minor/patch, and the parts go in `evidence["vrp_version"]`;
  - the model series goes in `evidence["series"]`, and `Patch Version:` goes in `evidence["patch"]`;
  - the exact model (`hw_model`) is read from the `uptime is` line, the start of the banner, or its last line.
- All version formats NVD uses are accepted: `SPH017`, `SPCc00`, `…T`, `…PWE`, `…B023`, and V/R only. Versions with a service pack or hot patch get `build` precision.
- New data file `os_normalizer/data/huawei.toml` with the Huawei model-series rules and the network firmware products listed in NVD. `scripts/update_data.py` refreshes the product list from the NVD CPE API (#26).
- Tests built from 22 real Huawei `sysDescr` captures (LibreNMS test data) (#26).

### Changed

- **Huawei `os_key` format:** it now matches NVD, which has no `huawei:vrp` product and names Huawei OS CPEs per model series with lowercase versions. Before: `cpe:2.3:o:huawei:vrp:V200R011C10SPC500:…`. After: `cpe:2.3:o:huawei:s5700_firmware:v200r011c10spc500:…`. Devices with no model still get `huawei:vrp`, now with a lowercase version (#26).

### Fixed

- Huawei model names are no longer cut off at the first dash (`CE6857-48S6C` was returned as `CE6857-`) (#26).

## `v0.6.0` — [2026-12-05]

### Added

- OS release knowledge (Windows builds/products, macOS Darwin map, Linux distros, CPE tokens) now lives in packaged data files, `os_normalizer/data/*.toml`, instead of code (#3).
- Runtime data overrides: `load_overrides()` / `clear_overrides()` and the `OS_NORMALIZER_DATA` environment variable add or replace data without a new release. No network access at runtime (#10).
- Newer releases: Windows 11 25H2, 26H1 and 26H2, macOS 27 "Golden Gate", Ubuntu 26.04–27.04 and Debian 15 (#4, #12).
- Windows Server 2025 is detected by name, and `Windows Server <year>` / `Windows 12+` names work as a generic fallback (#5).
- Linux distro, version and codename are read from free text when os-release data is absent (#8).
- When nothing else names the distro, a kernel release tag picks it: `el9` → RHEL 9, `fc40` → Fedora 40, `amzn2023` → Amazon Linux 2023. Confidence is capped at 0.65, and the result is marked with `evidence["distro_source"] = "kernel_tag"` (#8).
- macOS versions are derived from the Darwin major when it isn't in the data: Darwin 5–18 map to Mac OS X 10.1–10.14, and Darwin 26+ to future macOS versions (#6).
- `scripts/update_data.py` and a monthly GitHub Action refresh the data files and open a PR (#12).

### Changed

- Results guessed by rule rather than found in the data are marked in `evidence["inferred"]`, with confidence capped at 0.65.
- Unknown NT 10.0 builds ≥ 22000 are inferred as Windows 11, and newer Server builds stay Server (#4).
- An os-release `CPE_NAME` wins over the generated CPE when present (#9).
- Windows results fill in the version from the kernel version or the build the product implies. For example, `Windows Server 2016 10.0.20348` is now Windows Server 2022, the OS that build belongs to (#13).

### Fixed

- iOS and Android browser user agents ("like Mac OS X") are no longer classified as macOS, Linux or network gear, and underscore versions are parsed (#7).
- CPE tokens for Rocky, AlmaLinux, CentOS, Oracle, Alpine, Arch, Windows Server 2025/2003 and the new Windows channels, and tokens no longer contain escaped spaces (#9).
- `Win7 SP1` and other Windows product names with an `SP<n>` suffix map to the right CPE product, `windows_7`, instead of the generic `windows` (#19).
- Windows ME and Windows 98 get explicit `windows_me` / `windows_98` CPE tokens and keep their full version (#20).
- Codename matching prefers the longest name, so "Mountain Lion" is no longer read as "Lion" (#6).

## `v0.5.1` — [2025-11-10]

- Added BSD parser support for `/etc/os-release` blobs (FreeBSD, OpenBSD, NetBSD) plus fixtures that lock codename/channel/distro handling.
- Normalized the hyphenated `x86-64` architecture alias to `x86_64` and added regression coverage in the Linux suite.
- Fixed Windows fallback parsing so bare “Windows” banners no longer crash, now emit family-level `OSData`, and keep kernel metadata unset when unknown.

## `v0.5.0` — [2025-10-30]

- Update release docs, add 3.14 classifier, sort imports [b7e07de]
- Add a ton more architectures and extract into constants [bd481f8]
- Add esxi and solaris support [8c14505]
- Set the unreleased tag for uv-ship [791361c]

## `v0.4.4` — [2025-10-25]

- Add uv-ship config [afd3bed]
- Merge pull request #2 from johnscillieri/codex/refactor-family-strings-into-constants [cf84c0f]
- Polish enum usage and update changelog [c3fb7f4]
- Merge pull request #1 from johnscillieri/codex/add-support-for-huawei-harmonyos [45fe0f9]
- Document HarmonyOS support addition [584ed2f]
- Added: HarmonyOS detection for Huawei devices, including dedicated parsing and metadata.
- Added: HarmonyOS normalization captures build identifiers (e.g., `5.0.0.107`) and propagates them into generated CPE data.
- Changed: Replaced string literals for OS families and precision tiers with shared enums and ordering constants across the normalization pipeline.

## [0.4.3] - 2025-10-20

- Fixed: Windows build parsing and inconsistent strings

## [0.4.2] - 2025-10-20

- Fixed: Windows product fingerprinting by build number

## [0.4.1] - 2025-09-25

- Added: Broadened Windows product aliases (e.g., Win11, Win2k) and recognized the macOS 26 codename `Tahoe`.
- Changed: Windows normalization now always fills NT version major/minor fields and treats marketing releases (21H2/24H2/etc.) as the kernel version for richer telemetry.
- Changed: Windows CPE generation derives release-channel tokens from build numbers so clients emit `windows_10_21h2`, `windows_11_24h2`, and similar slugs automatically.
- Fixed: Windows 11 and Server 2025 inputs no longer fall back to Windows 10 defaults, and legacy server builds keep their correct product names.
- Fixed: Windows `OSData` string formatting avoids duplicate fragments and skips redundant kernel numbers when printing friendly names.

## [0.4.0] - 2025-09-22

- Changed: Windows parser now normalizes typoed `windws` tokens, infers server editions from `Windows 2008/2012/2003` strings, and derives build numbers from generic `6.x.yyyy` patterns.
- Fixed: Windows Server 2012 R2 and older NT-based servers are correctly identified when only kernel/build identifiers are present.
- Fixed: OSData now always captures `kernel_version`/`version_build` for telemetry-only inputs.

## [0.3.4] - 2025-09-21

- Added: Extensive Windows kernel/build fixtures (e.g., `Windows 7601 6.1.7601 ...`) to lock in parsing of raw telemetry strings.
- Added: Coverage for Windows Server kernel identifiers to ensure server products are emitted with matching CPE metadata.
- Added: Regression tests for Redstone/Windows 10 marketing channels and mixed-case architecture tokens.

## [0.3.3] - 2025-09-21

- Added: `tests/case_utils.py` to share parametrization helpers across suites.
- Added: Platform-specific suites for clearer test changes.
- Removed: Legacy `tests/test_os_normalizer.py` harness now that coverage lives beside each platform.

## [0.3.2] - 2025-09-11

- Added: More `pyproject.toml` metadata (description, keywords, classifiers, project URLs).
- Added: `LICENSE` (MIT) and referenced it from project metadata.
- Added: `RELEASING.md` with step-by-step TestPyPI/PyPI instructions.
- Changed: Switched to Hatchling build backend via `[build-system]` in `pyproject.toml`.
- Changed: Exclude dev artifacts from sdist (`tests/`, caches, lockfiles, egg-info).

## [0.3.1] - 2025-09-09

- Added: Table printing of all OS values.

## [0.3.0] - 2025-09-09

- Added: Support merging in new data to combine observations.
- Added: Tests covering merge behavior.

## [0.2.0] - 2025-09-09

- Added: Additional `os_key` data for broader OS coverage.
- Changed: Improve Linux and macOS parsing; update BSD product extraction; better Windows version identification; fix Darwin kernel parsing.
- Changed: Break up network parsing into vendor-specific modules; general code cleanup; repo structure tidy-up.
- Changed: Rename `OSParse` to `OSData`; project renamed to `os_normalizer`.
- Changed: Adopt Ruff and reformat codebase; fix linter errors; improve test harness.
- Fixed: Failing tests (including `tests/test_full.py`).
- Removed: Old `Observation` class; now parse text and data directly.

## [0.1.0] - 2025-09-06

- Initial release.

[Unreleased]: https://github.com/johnscillieri/os-normalizer/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/johnscillieri/os-normalizer/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/johnscillieri/os-normalizer/compare/v0.3.4...v0.4.0
[0.3.4]: https://github.com/johnscillieri/os-normalizer/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/johnscillieri/os-normalizer/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/johnscillieri/os-normalizer/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/johnscillieri/os-normalizer/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/johnscillieri/os-normalizer/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/johnscillieri/os-normalizer/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/johnscillieri/os-normalizer/releases/tag/v0.1.0
