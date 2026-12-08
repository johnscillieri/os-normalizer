"""OSData equality includes os_key, and to_dict/from_dict round-trip through JSON (#106)."""

from __future__ import annotations

import json
from dataclasses import fields, replace
from enum import Enum

import pytest

from os_normalizer import OSData, merge_os, normalize_os, update_os
from os_normalizer.constants import OSFamily, PrecisionLevel
from tests.test_case_utils import SNAPSHOT_CASES

JSON_TYPES = (dict, list, str, int, float, bool, type(None))

# One (text, data) input per snapshot case, from every parser family, plus inputs whose evidence
# holds nested values (Huawei's vrp_version dict, MikroTik data keys, ESXi release fields).
INPUTS = [
    pytest.param(text, data, id=f"{group}-{i}")
    for group, cases in sorted(SNAPSHOT_CASES.items())
    for i, (text, data, _expected) in enumerate(cases)
] + [
    pytest.param("Huawei Versatile Routing Platform Software VRP (R) software, Version 8.180 (CE6800 V200R005C10SPC607B607)", None, id="huawei-vrp"),
    pytest.param("RouterOS", {"version": "7.23.8 (stable)", "board-name": "hEX", "model": "RB750Gr3", "current-firmware": "7.23.8"}, id="mikrotik-data"),
    pytest.param("VMware ESXi 8.0.2 build-22380479", None, id="esxi-build"),
    pytest.param("Windows 11 Pro build 99999", None, id="windows-inferred"),
    pytest.param("", None, id="empty"),
    pytest.param("aaaa", None, id="unknown"),
]  # fmt: skip


def _merged() -> list[OSData]:
    """Merge results, whose evidence holds conflicts and alternates (an OSFamily among them)."""
    linux = normalize_os("Linux host 5.15.0-122-generic x86_64")
    ubuntu = update_os(linux, data={"os_release": 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"'})
    return [
        ubuntu,
        merge_os(ubuntu, normalize_os("Ubuntu 20.04.6 LTS")),
        merge_os(normalize_os("Windows 10 build 19045"), normalize_os("macOS 14.7.2")),
    ]


def _assert_plain_json(value: object, path: str = "result") -> None:
    """Every value is exactly a JSON type (no enums or other subclasses), with string keys."""
    assert type(value) in JSON_TYPES, f"{path} is {type(value).__name__}"
    if isinstance(value, dict):
        for k, v in value.items():
            assert type(k) is str, f"{path} has key {k!r}"
            _assert_plain_json(v, f"{path}[{k!r}]")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _assert_plain_json(v, f"{path}[{i}]")


def _assert_round_trip(result: OSData) -> None:
    d = result.to_dict()
    _assert_plain_json(d)
    assert list(d) == [f.name for f in fields(OSData)]
    loaded = json.loads(json.dumps(d))
    assert loaded == d
    back = OSData.from_dict(loaded)
    assert back == result
    assert back.os_key == result.os_key
    assert back.family is None or isinstance(back.family, OSFamily)
    assert isinstance(back.precision, PrecisionLevel)


# --- equality ---


def test_os_key_takes_part_in_equality() -> None:
    a = normalize_os("Ubuntu 22.04")
    assert a.os_key is not None
    assert replace(a, os_key="different") != a
    assert replace(a, os_key=None) != a
    assert replace(a) == a
    assert normalize_os("Ubuntu 22.04") == a


# --- to_dict / from_dict round trip ---


@pytest.mark.parametrize(("text", "data"), INPUTS)
def test_to_dict_round_trips_through_json(text: str, data: dict | None) -> None:
    _assert_round_trip(normalize_os(text, data))


@pytest.mark.parametrize("index", range(3))
def test_merged_results_round_trip(index: int) -> None:
    result = _merged()[index]
    assert "conflicts" in result.evidence or index == 0
    _assert_round_trip(result)


def test_to_dict_values() -> None:
    result = normalize_os("Ubuntu 22.04")
    d = result.to_dict()
    assert d["family"] == "linux"
    assert type(d["family"]) is str
    assert d["precision"] == "minor"
    assert d["os_key"] == result.os_key
    assert d["version_major"] == 22


def test_merged_family_conflict_is_plain_strings() -> None:
    merged = _merged()[2]
    assert merged.evidence["conflicts"]["family"] == [OSFamily.WINDOWS, OSFamily.MACOS]
    d = merged.to_dict()
    assert d["evidence"]["conflicts"]["family"] == ["windows", "macos"]
    assert d["evidence"]["alt"]["family"] == "macos"


def test_to_dict_is_a_copy() -> None:
    result = normalize_os("Ubuntu 22.04", {"os_release": "ID=ubuntu\nID_LIKE=debian\nVERSION_ID=22.04"})
    before = replace(result, like_distros=list(result.like_distros), evidence=dict(result.evidence))
    d = result.to_dict()
    d["like_distros"].append("x")
    d["evidence"]["hit"] = "changed"
    assert result == before


def test_to_dict_converts_non_json_evidence() -> None:
    class Thing:
        def __str__(self) -> str:
            return "thing"

    p = OSData(
        family=OSFamily.LINUX,
        evidence={
            "tuple": (1, "a"),
            "set": {"b", "a"},
            "enum": PrecisionLevel.BUILD,
            "nested": {"list": [OSFamily.BSD, (2.5, None, True)], 1: "int key"},
            "other": Thing(),
        },
    )
    d = p.to_dict()
    _assert_plain_json(d)
    assert d["evidence"] == {
        "tuple": [1, "a"],
        "set": ["a", "b"],
        "enum": "build",
        "nested": {"list": ["bsd", [2.5, None, True]], "1": "int key"},
        "other": "thing",
    }


def test_default_osdata_round_trips() -> None:
    assert OSData().to_dict()["family"] is None
    _assert_round_trip(OSData())


# --- from_dict input handling ---


def test_from_dict_missing_keys_take_defaults() -> None:
    p = OSData.from_dict({"family": "macos", "version_major": 15})
    assert p == OSData(family=OSFamily.MACOS, version_major=15)
    assert p.like_distros == []
    assert p.evidence == {}
    assert p.precision is PrecisionLevel.UNKNOWN


def test_from_dict_accepts_enums_and_copies_containers() -> None:
    likes = ["debian"]
    evidence = {"hit": "linux"}
    p = OSData.from_dict(
        {"family": OSFamily.LINUX, "precision": PrecisionLevel.MAJOR, "like_distros": likes, "evidence": evidence}
    )
    assert p.family is OSFamily.LINUX
    assert p.precision is PrecisionLevel.MAJOR
    likes.append("x")
    evidence["hit"] = "changed"
    assert p.like_distros == ["debian"]
    assert p.evidence == {"hit": "linux"}


def test_from_dict_rejects_unknown_fields() -> None:
    with pytest.raises(TypeError, match="unknown field\\(s\\): bogus, extra"):
        OSData.from_dict({"family": "linux", "extra": 1, "bogus": 2})


@pytest.mark.parametrize("data", [None, "linux", [("family", "linux")]])
def test_from_dict_rejects_non_mapping(data: object) -> None:
    with pytest.raises(TypeError, match="expects a mapping"):
        OSData.from_dict(data)  # ty: ignore[invalid-argument-type] - checking the runtime error


@pytest.mark.parametrize(("key", "value"), [("family", "plan9"), ("precision", "exact")])
def test_from_dict_rejects_unknown_enum_values(key: str, value: str) -> None:
    with pytest.raises(ValueError, match=value):
        OSData.from_dict({key: value})


def test_enums_are_str_enums() -> None:
    """to_dict relies on Enum.value; both enums are StrEnums, so their values are plain str."""
    for enum in (OSFamily, PrecisionLevel):
        assert issubclass(enum, Enum)
        assert all(type(member.value) is str for member in enum)
