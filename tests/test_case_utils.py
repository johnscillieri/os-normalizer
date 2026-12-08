"""The snapshot helper checks os_key, which OSData equality ignores (#13, #88)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from os_normalizer import normalize_os
from os_normalizer.constants import OSFamily
from os_normalizer.models import OSData
from tests.case_utils import assert_osdata
from tests.test_bsd import BSD_OSDATA_CASES
from tests.test_esxi import ESXI_CASES
from tests.test_huawei_vrp import HUAWEI_CASES
from tests.test_linux import LINUX_OSDATA_CASES
from tests.test_macos import MACOS_OSDATA_CASES
from tests.test_mobile import MOBILE_OSDATA_CASES
from tests.test_network import NETWORK_OSDATA_CASES
from tests.test_solaris import SOLARIS_CASES
from tests.test_windows import WINDOWS_OSDATA_CASES

SNAPSHOT_CASES = {
    "bsd": BSD_OSDATA_CASES,
    "esxi": ESXI_CASES,
    "huawei": HUAWEI_CASES,
    "linux": LINUX_OSDATA_CASES,
    "macos": MACOS_OSDATA_CASES,
    "mobile": MOBILE_OSDATA_CASES,
    "network": NETWORK_OSDATA_CASES,
    "solaris": SOLARIS_CASES,
    "windows": WINDOWS_OSDATA_CASES,
}

KEY = "cpe:2.3:o:apple:macos:15.0:*:*:*:*:*:*:*"


def test_equal_fields_but_different_key_fails() -> None:
    expected = OSData(family=OSFamily.MACOS, version_major=15, os_key=KEY)
    corrupted = replace(expected, os_key=KEY.replace("15.0", "14.0"))
    assert corrupted == expected  # dataclass equality alone can't see the difference
    with pytest.raises(AssertionError):
        assert_osdata(corrupted, expected)


def test_expected_absent_key_is_checked() -> None:
    """expected.os_key=None means "no key", not "don't check the key"."""
    expected = OSData(family=OSFamily.MACOS)
    assert_osdata(expected, expected)
    with pytest.raises(AssertionError):
        assert_osdata(replace(expected, os_key=KEY), expected)


@pytest.mark.parametrize("group", sorted(SNAPSHOT_CASES))
def test_every_snapshot_declares_and_checks_its_key(group: str) -> None:
    """Each complete snapshot fails when only the result's os_key is wrong or missing."""
    for text, data, expected in SNAPSHOT_CASES[group]:
        assert expected.os_key is not None, f"{group} snapshot {text!r} omits os_key"
        result = normalize_os(text, data)
        assert_osdata(result, expected)
        for wrong in (None, f"{expected.os_key}-corrupted"):
            with pytest.raises(AssertionError):
                assert_osdata(replace(result, os_key=wrong), expected)
