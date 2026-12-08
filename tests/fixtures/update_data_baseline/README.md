# Fixed baseline tables for `tests/test_update_data_script.py`

Small, hand-written stand-ins for `os_normalizer/data/*.toml`. The updater algorithm tests run
`scripts/update_data.py` against these tables and the upstream files in `../update_data/`, so which
releases count as "known" or "new" is fixed here and doesn't move when the shipped tables are
refreshed (issue #86). These are test fixtures, not generated data: edit them by hand, and keep each
one to the rows, comments and layout the tests depend on.

Known versus new, against `../update_data/`:

- `windows.toml`: newest Windows 10/11 client build is 28000 (26100 has `end = 26199`), so only 39500
  is new; newest server build is 26199 (Server 2025), so only Server 2028 (49000) is new. The
  `# Products recognised by build/NT mapping only` marker must stay: new products go before it.
- `apple.toml`: newest Darwin is 26, so macOS 40 (Darwin 39) is new; Tahoe and Mojave are known.
- `linux.toml`: newest Ubuntu is 24.04 and newest Debian is 12, so 40.04 and 40 are new.
- `huawei.toml`: `s5700_firmware` is known; `s9999_firmware` and `cloudengine_16800_firmware` are
  new; `ar9999_firmware` is deprecated, `rh9999_v9_firmware` has no series prefix, and `emui` isn't
  firmware, so none of those are added.
- `vmware.toml`: build 20036589 is known (upstream renamed it; the row must not change). 1500,
  99999001, 99999002 and 99999003 are new; 1500 is below the newest known build.
