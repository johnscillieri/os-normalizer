"""The normalize_os / update_os input contract (#101): text must be a str, data any Mapping, never mutated."""

import copy
from collections import UserDict
from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any

import pytest

from os_normalizer import OSData, normalize_os, update_os
from os_normalizer.constants import OSFamily

UBUNTU_OS_RELEASE = (
    'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy\nPRETTY_NAME="Ubuntu 22.04.4 LTS"'
)


@pytest.mark.parametrize(
    ("text", "type_name"),
    [(None, "NoneType"), (123, "int"), (b"Linux", "bytes"), (bytearray(b"Linux"), "bytearray"), (["Linux"], "list")],
)
def test_non_str_text_raises_type_error(text: object, type_name: str) -> None:
    with pytest.raises(TypeError, match=rf"normalize_os\(\) argument 'text' must be str, not {type_name}"):
        normalize_os(text)  # ty: ignore[invalid-argument-type] - the wrong type is the test


def test_bytes_text_error_says_to_decode() -> None:
    with pytest.raises(TypeError, match="decode bytes first"):
        normalize_os(b"Linux")  # ty: ignore[invalid-argument-type] - the wrong type is the test


def test_str_subclass_text_is_accepted() -> None:
    class Banner(str):
        __slots__ = ()

    assert normalize_os(Banner("Windows 11 Pro")).product == "Windows 11"


@pytest.mark.parametrize("data", [["os_release"], "ID=ubuntu", 5, ("ID", "ubuntu")])
def test_non_mapping_data_raises_type_error(data: object) -> None:
    with pytest.raises(TypeError, match=r"normalize_os\(\) argument 'data' must be a Mapping or None"):
        normalize_os("Linux", data)  # ty: ignore[invalid-argument-type] - the wrong type is the test


def test_update_os_validates_inputs() -> None:
    with pytest.raises(TypeError, match=r"update_os\(\) argument 'text' must be str or None, not int"):
        update_os(OSData(), 0)  # ty: ignore[invalid-argument-type] - the wrong type is the test
    with pytest.raises(TypeError, match=r"update_os\(\) argument 'data' must be a Mapping or None, not list"):
        update_os(OSData(), "Linux", [])  # ty: ignore[invalid-argument-type] - the wrong type is the test


@pytest.mark.parametrize("wrap", [dict, MappingProxyType, UserDict], ids=["dict", "proxy", "userdict"])
def test_any_mapping_gives_the_same_result(wrap: Callable[[dict[str, Any]], Mapping[str, Any]]) -> None:
    cases = [
        ("Linux host 5.15.0-122-generic x86_64", {"os_release": UBUNTU_OS_RELEASE}),
        ("", {"os_release": wrap({"ID": "ubuntu", "VERSION_ID": "22.04.4", "VERSION_CODENAME": "jammy"})}),
        ("", {"os_release": 'NAME=FreeBSD\nID=freebsd\nVERSION_ID="14.1-RELEASE"'}),
        ("", {"version": "7.16 (stable)", "board-name": "hAP", "platform": "MikroTik"}),
        ("", {"routerboard": True, "model": "RB750Gr3", "current-firmware": "6.48.6"}),
        ("", {"os": "Windows"}),
    ]
    for text, data in cases:
        expected = normalize_os(text, dict(data))
        assert expected.family is not None, data
        assert normalize_os(text, wrap(data)) == expected, data


def test_os_release_mapping_proxy_is_read() -> None:
    """A read-only os_release mapping was ignored when the parsers checked isinstance(data, dict)."""
    p = normalize_os("", MappingProxyType({"os_release": MappingProxyType({"ID": "ubuntu", "VERSION_ID": "22.04"})}))
    assert (p.family, p.distro, p.version_major, p.version_minor) == (OSFamily.LINUX, "ubuntu", 22, 4)


def test_caller_mapping_is_not_mutated() -> None:
    data = {
        "os_release": {"id": "ubuntu", "ID_LIKE": "debian", "VERSION_ID": "22.04.4"},
        "version": "7.16 (stable)",
        "os": "linux",
    }
    before = copy.deepcopy(data)
    normalize_os("Linux host 5.15.0-122-generic x86_64", data)
    update_os(normalize_os("Linux"), data=data, inplace=True)
    assert data == before


def test_top_level_os_release_keys_are_read() -> None:
    """Top-level os-release keys marked the input as Linux but were otherwise ignored."""
    p = normalize_os("", {"ID": "ubuntu", "VERSION_ID": "22.04.4", "VERSION_CODENAME": "jammy"})
    assert (p.family, p.distro, p.version_major, p.version_minor, p.codename) == (
        OSFamily.LINUX,
        "ubuntu",
        22,
        4,
        "Jammy",
    )


def test_id_like_string_in_a_mapping_is_split_like_the_file() -> None:
    from_file = normalize_os("", {"os_release": 'ID=rocky\nID_LIKE="rhel centos fedora"\nVERSION_ID=9.3'})
    from_mapping = normalize_os(
        "", {"os_release": {"ID": "rocky", "ID_LIKE": "rhel centos fedora", "VERSION_ID": "9.3"}}
    )
    assert from_mapping.like_distros == from_file.like_distros == ["rhel", "centos", "fedora"]


@pytest.mark.parametrize(
    "data",
    [{"os_release": 5}, {"os_release": None}, {"os_release": ["ID=ubuntu"]}, {"os": None}, {"os": 1}],
)
def test_values_of_the_wrong_type_are_ignored(data: dict[str, Any]) -> None:
    """A recognized key with a value of the wrong type counts as absent; it doesn't raise or get stringified."""
    assert normalize_os("x", data) == normalize_os("x")


def test_os_windows_is_case_and_space_insensitive() -> None:
    assert normalize_os("", {"os": " Windows "}).family == OSFamily.WINDOWS


ROCKY_TEXT = 'ID=rocky\nNAME="Rocky Linux"\nVERSION_ID="9.3"\nID_LIKE="rhel fedora"'
ROCKY_FIELDS = {"ID": "rocky", "NAME": "Rocky Linux", "VERSION_ID": "9.3"}
FREEBSD_TEXT = 'NAME=FreeBSD\nID=freebsd\nVERSION_ID=14.1\nID_LIKE="freebsd bsd"'
FREEBSD_FIELDS = {"NAME": "FreeBSD", "ID": "freebsd", "VERSION_ID": "14.1"}


def _id_like_forms(fields: dict[str, str], ids: list[str]) -> list[dict[str, Any]]:
    """Equivalent os_release mappings: ID_LIKE as the file's string, a list, messy lists, lower-case keys."""
    forms: list[dict[str, Any]] = [
        {**fields, "ID_LIKE": " ".join(ids)},
        {**fields, "ID_LIKE": ids},
        {**fields, "ID_LIKE": tuple(ids)},
        {**fields, "ID_LIKE": [" ".join(ids)]},
        {**fields, "ID_LIKE": ["", *(f" {i.upper()} " for i in ids), "  "]},
        {**fields, "ID_LIKE": f"  {', '.join(ids)}\t"},
    ]
    return [*forms, *({k.lower(): v for k, v in form.items()} for form in forms)]


@pytest.mark.parametrize(
    ("text", "osrel_text", "fields", "ids"),
    [
        ("Linux", ROCKY_TEXT, ROCKY_FIELDS, ["rhel", "fedora"]),
        ("FreeBSD", FREEBSD_TEXT, FREEBSD_FIELDS, ["freebsd", "bsd"]),
    ],
)
def test_id_like_is_the_same_for_text_string_and_list_forms(
    text: str, osrel_text: str, fields: dict[str, str], ids: list[str]
) -> None:
    """Issue #78: a mapping's ID_LIKE list was not trimmed, split or emptied of blanks like the file's string."""
    from_file = normalize_os(text, {"os_release": osrel_text})
    assert from_file.like_distros == ids
    for osrel in _id_like_forms(fields, ids):
        before = copy.deepcopy(osrel)
        p = normalize_os(text, {"os_release": osrel})
        assert osrel == before, osrel  # neither the mapping nor its ID_LIKE list is mutated
        assert p.like_distros == ids, osrel
        # Identity, version and CPE don't depend on the representation.
        assert p == from_file, osrel
        assert p.os_key == from_file.os_key, osrel


@pytest.mark.parametrize("text", ["Linux", "FreeBSD"])
@pytest.mark.parametrize("empty", ["", "  ", [], [""], [" ", ","], ()])
def test_empty_id_like_in_a_mapping_gives_no_like_distros(text: str, empty: object) -> None:
    fields = ROCKY_FIELDS if text == "Linux" else FREEBSD_FIELDS
    assert normalize_os(text, {"os_release": {**fields, "ID_LIKE": empty}}).like_distros == []


@pytest.mark.parametrize("text", ["Linux", "FreeBSD"])
@pytest.mark.parametrize("empty", ["", '""', "' '", '" , "'])
def test_empty_id_like_in_the_file_gives_no_like_distros(text: str, empty: str) -> None:
    osrel_text = ROCKY_TEXT if text == "Linux" else FREEBSD_TEXT
    osrel_text = osrel_text.rsplit("\n", 1)[0] + f"\nID_LIKE={empty}"
    assert normalize_os(text, {"os_release": osrel_text}).like_distros == []
