"""The stable evidence keys and their shapes, as the README's "Evidence" section documents (issue #103).

``inferred``, ``conflicts`` and ``alt`` are stable. Other keys are diagnostic, but every value must
still be a plain type so ``json.dumps(result.evidence)`` works.
"""

import json
from dataclasses import fields, replace

import pytest

from os_normalizer import OSData, merge_os, normalize_os, update_os
from os_normalizer.constants import OSFamily, PrecisionLevel

FIELD_NAMES = {f.name for f in fields(OSData)}
VERSION_FIELDS = {"version_major", "version_minor", "version_patch", "version_build"}
STABLE = {"inferred", "conflicts", "alt"}

# One input per parser that marks a field inferred, with the field it marks.
INFERRED_CASES = [
    ("Windows NT 10.0 build 99999", "product"),
    ("Linux 5.14.0-427.el9.x86_64", "distro"),
    ("Darwin 99.0.0", "version"),
    (
        "FreeBSD host 14.2-RELEASE-p3 FreeBSD 14.2-RELEASE-p3 stable/25.1-n269769-0381600e81a4 SMP amd64",
        "product",
    ),
]

# A spread of inputs across the parsers, for the diagnostic keys' value types.
CORPUS = [
    "Windows NT 10.0 build 22631 Enterprise x64",
    "Linux host 5.15.0-122-generic x86_64",
    "Linux 5.14.0-427.el9.x86_64",
    "Darwin 23.4.0",
    "Darwin 99.0.0",
    "VMware ESXi 7.0.3 build-21424296",
    "Cisco IOS Software, C2960X Software (C2960X-UNIVERSALK9-M), Version 15.2(7)E8, RELEASE SOFTWARE (fc3)",
    "Junos: 20.4R3-S3.4",
    "RouterOS 7.15rc2",
    "Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5720 V200R019C10SPC500)",
    "PAN-OS 10.2.4-h4",
    "DD-WRT v3.0-r44715 std (c) 2020 NewMedia-NET GmbH",
    "GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19, B1.0.0.4",
    "FreeBSD 14.1-RELEASE",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X)",
    "aaaa",
]

OS_RELEASE = 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\n'

PLAIN = (str, int, float, bool, type(None))


def _assert_plain(value: object, where: str) -> None:
    """Values the parsers write are plain JSON types, not enum members or other objects."""
    if isinstance(value, dict):
        for k, v in value.items():
            assert type(k) is str, where
            _assert_plain(v, f"{where}[{k!r}]")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _assert_plain(v, f"{where}[{i}]")
    else:
        assert type(value) in PLAIN, f"{where} is {type(value).__name__}"


@pytest.mark.parametrize(("text", "field"), INFERRED_CASES)
def test_inferred_shape(text, field):
    inferred = normalize_os(text).evidence["inferred"]
    assert isinstance(inferred, dict)
    assert field in inferred
    for key, reason in inferred.items():
        assert key in FIELD_NAMES | {"version"}
        assert type(reason) is str
        assert reason


def test_inferred_absent_when_nothing_inferred():
    assert "inferred" not in normalize_os("Windows NT 10.0 build 22631").evidence


UBUNTU = OSData(
    family=OSFamily.LINUX,
    vendor="Canonical",
    product="Ubuntu",
    version_major=22,
    version_minor=4,
    codename="Jammy",
    kernel_name="linux",
    kernel_version="5.15.0-122-generic",
    precision=PrecisionLevel.MINOR,
    confidence=0.9,
)


def _ubuntu(**changes: object) -> OSData:
    return replace(UBUNTU, **changes)


def test_conflicts_and_alt_shape():
    kept = _ubuntu()
    other = _ubuntu(
        family=OSFamily.BSD, version_major=20, codename="Focal", precision=PrecisionLevel.MAJOR, confidence=0.5
    )
    ev = merge_os(kept, other).evidence
    assert ev["conflicts"] == {
        "family": [OSFamily.LINUX, OSFamily.BSD],
        "codename": ["Jammy", "Focal"],
        "version_major": [22, 20],
    }
    assert ev["alt"] == {"family": OSFamily.BSD, "codename": "Focal"}
    for field, pair in ev["conflicts"].items():
        assert field in FIELD_NAMES
        assert isinstance(pair, list)
        assert len(pair) == 2
        # alt holds the value not kept, for every conflicting field except the version_* fields
        if field in VERSION_FIELDS:
            assert field not in ev["alt"]
        else:
            assert ev["alt"][field] == pair[1]
    assert set(ev["alt"]) <= set(ev["conflicts"])
    # The family values are OSFamily members, which serialize as their plain strings
    assert json.loads(json.dumps(ev["alt"]))["family"] == "bsd"


def test_conflicts_first_item_is_the_kept_value_for_kernel_version():
    """The other input's longer kernel_version wins over the base's; conflicts and alt must say so."""
    base = _ubuntu(kernel_version="5.15")
    other = _ubuntu(kernel_version="5.15.0-122-generic", precision=PrecisionLevel.MAJOR, confidence=0.5)
    merged = merge_os(base, other)
    assert merged.kernel_version == "5.15.0-122-generic"
    assert merged.evidence["conflicts"]["kernel_version"] == ["5.15.0-122-generic", "5.15"]
    assert merged.evidence["alt"]["kernel_version"] == "5.15"


def test_no_conflicts_or_alt_when_inputs_agree():
    ev = merge_os(_ubuntu(), _ubuntu(arch="x86_64")).evidence
    assert "conflicts" not in ev
    assert "alt" not in ev


def test_update_os_records_conflicts():
    host = update_os(normalize_os("Linux host 5.15.0-122-generic x86_64"), data={"os_release": OS_RELEASE})
    assert host.evidence["conflicts"]["product"] == ["Ubuntu", "Linux"]
    assert host.evidence["alt"]["product"] == "Linux"


@pytest.mark.parametrize("text", CORPUS)
def test_diagnostic_values_are_plain_types(text):
    ev = normalize_os(text).evidence
    for key, value in ev.items():
        _assert_plain(value, f"evidence[{key!r}]")
    assert json.loads(json.dumps(ev)) == ev


def test_hit_is_a_plain_string():
    hit = normalize_os("Windows NT 10.0 build 22631 Enterprise x64").evidence["hit"]
    assert type(hit) is str
    assert hit == "windows"


def test_merged_evidence_serializes():
    merged = merge_os(normalize_os("Windows NT 10.0 build 22631"), normalize_os("Linux 5.15"))
    assert STABLE & set(merged.evidence) == {"conflicts", "alt"}
    assert json.loads(json.dumps(merged.evidence))["conflicts"]["family"] == ["windows", "linux"]
