"""CPE 2.3 syntax edge cases: quoting, wildcard vs N/A, and CPE_NAME unbinding (issue #89).

Expectations are literal strings taken from NISTIR 7695 (CPE Naming 2.3,
https://doi.org/10.6028/NIST.IR.7695): section 6.2 for the formatted string binding
("cpe:2.3:", backslash quoting, "*" = ANY, "-" = NA, unquoted "-" "." "_") and section 6.1 for the
URI binding ("cpe:/", percent-encoding, "" = ANY, "-" = NA, %01/%02 = wildcards). Nothing here
splits on ":" to check a result.
"""

import pytest

from os_normalizer import OSData, normalize_os
from os_normalizer.constants import OSFamily
from os_normalizer.cpe import _escape, _vendor_product_from_cpe_name, build_cpe23


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "*"),  # unknown -> ANY
        ("", "-"),  # not applicable -> NA
        ("*", "*"),
        ("-", "-"),
        ("ubuntu_linux", "ubuntu_linux"),
        ("10.0.22631", "10.0.22631"),  # "." "-" "_" stay unquoted (section 6.2)
        ("r3-s3", "r3-s3"),
        ("v1:beta", r"v1\:beta"),
        ("a*b", r"a\*b"),
        ("a?b", r"a\?b"),
        ("*b", r"\*b"),  # a literal asterisk is quoted even where a wildcard could be
        ("a\\b", r"a\\b"),
        ("15.2(7)e8", r"15.2\(7\)e8"),
        ("a~b!c", r"a\~b\!c"),
        # A WFN value has no whitespace and only printable ASCII (NISTIR 7695 5.3.2; issue #115).
        ("x86 64", "x86_64"),
        (" Windows \t Windows ", "Windows_Windows"),
        ("a\x08b", "ab"),
        ("ärm", "rm"),
        ("\u00e9", "*"),
    ],
)
def test_escape_formatted_string_value(value, expected):
    assert _escape(value) == expected


def test_build_cpe23_quotes_literal_punctuation_once():
    p = OSData(family=OSFamily.NETWORK, vendor="acme:labs", product="a*b?c", version_build="v1:beta\\x")
    assert build_cpe23(p) == r"cpe:2.3:o:acme\:labs:a\*b\?c:v1\:beta\\x:*:*:*:*:*:*:*"


def test_build_cpe23_any_and_na():
    # Unknown fields are ANY; ESXi GA has no update, which NVD writes as NA.
    assert build_cpe23(OSData(family=OSFamily.MACOS)) == "cpe:2.3:o:apple:macos:*:*:*:*:*:*:*:*"
    ga = OSData(
        family=OSFamily.ESXI, product="VMware ESXi", version_major=8, version_minor=0, evidence={"release": "GA"}
    )
    assert build_cpe23(ga) == "cpe:2.3:o:vmware:esxi:8.0:-:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("cpe", "expected"),
    [
        # Formatted string: quoted delimiters stay inside the value and come back unquoted.
        (r"cpe:2.3:o:acme\:labs:widget:1:*:*:*:*:*:*:*", ("acme:labs", "widget")),
        (r"cpe:2.3:o:acme:wid\*get:1:*:*:*:*:*:*:*", ("acme", "wid*get")),
        (r"cpe:2.3:o:a\\b:w:1:*:*:*:*:*:*:*", ("a\\b", "w")),
        (r"cpe:2.3:o:acme:w\.x\-y\_z:1:*:*:*:*:*:*:*", ("acme", "w.x-y_z")),
        ("CPE:2.3:O:Acme:Widget:1:*:*:*:*:*:*:*", ("acme", "widget")),
        ("cpe:2.3:o:amazon:amazon_linux:2023", ("amazon", "amazon_linux")),  # truncated after product
        # URI: percent-encoded punctuation decodes to a literal.
        ("cpe:/o:acme%3alabs:widget:1", ("acme:labs", "widget")),
        ("cpe:/o:acme%3Alabs:widget", ("acme:labs", "widget")),
        ("cpe:/o:acme:wid%2aget", ("acme", "wid*get")),
        ("cpe:/o:acme:w.x-y_z~1", ("acme", "w.x-y_z~1")),
        ("cpe:/o:almalinux:almalinux:9::baseos", ("almalinux", "almalinux")),
    ],
)
def test_cpe_name_unbinding(cpe, expected):
    assert _vendor_product_from_cpe_name(cpe) == expected


@pytest.mark.parametrize(
    "cpe",
    [
        # Empty, ANY or NA vendor/product: no concrete token, and nothing shifts into its place.
        "cpe:2.3:o::widget:1:*:*:*:*:*:*:*",
        "cpe:2.3:o:*:widget:1:*:*:*:*:*:*:*",
        "cpe:2.3:o:acme:-:1:*:*:*:*:*:*:*",
        "cpe:/o::widget:1",
        "cpe:/o:acme:-:1",
        # Truncated before the product.
        "cpe:2.3:o:acme",
        "cpe:/o:acme",
        # Unquoted wildcards or punctuation, and malformed escapes.
        "cpe:2.3:o:acme*:widget:1:*:*:*:*:*:*:*",
        "cpe:2.3:o:acme:wid?get:1:*:*:*:*:*:*:*",
        "cpe:2.3:o:acme:wid(get):1:*:*:*:*:*:*:*",
        r"cpe:2.3:o:acme:wid\get:1:*:*:*:*:*:*:*",
        "cpe:2.3:o:acme:widget:1:*:*:*:*:*:*:\\",
        "cpe:2.3:o:acme labs:widget:1:*:*:*:*:*:*:*",
        # A lone quoted "*" / "-" is a literal that would serialize as ANY / NA.
        r"cpe:2.3:o:acme:\*:1:*:*:*:*:*:*:*",
        "cpe:/o:acme:%2a",
        # URI wildcards and percent forms decode() rejects.
        "cpe:/o:acme%02:widget",
        "cpe:/o:acme:%01widget",
        "cpe:/o:acme%41:widget",
        "cpe:/o:acme%3:widget",
        "cpe:/o:acme+labs:widget",
        # Too many components: an unquoted colon split a value.
        "cpe:2.3:o:acme:labs:widget:1:*:*:*:*:*:*:*",
        "cpe:/o:acme:labs:widget:1:u:e:en:extra",
        # Not an OS, or not a CPE.
        "cpe:2.3:a:acme:widget:1:*:*:*:*:*:*:*",
        "cpe:2.3:-:acme:widget:1:*:*:*:*:*:*:*",
        "cpe:acme:widget",
    ],
)
def test_cpe_name_rejected(cpe):
    assert _vendor_product_from_cpe_name(cpe) is None


def _unlisted(cpe_name):
    return normalize_os(
        "Linux", {"os_release": {"NAME": "NewDistro", "ID": "newdistro", "VERSION_ID": "1", "CPE_NAME": cpe_name}}
    ).os_key


@pytest.mark.parametrize(
    "cpe",
    [r"cpe:2.3:o:acme\:labs:widget:1:*:*:*:*:*:*:*", "cpe:/o:acme%3alabs:widget:1"],
)
def test_escaped_cpe_name_rebuilds_with_one_level_of_quoting(cpe):
    assert _unlisted(cpe) == r"cpe:2.3:o:acme\:labs:widget:1:*:*:*:*:*:*:*"


def test_rejected_cpe_name_falls_back_to_generic_linux_tokens():
    assert _unlisted("cpe:2.3:o:acme:labs:widget:1:*:*:*:*:*:*:*") == "cpe:2.3:o:linux:newdistro:1:*:*:*:*:*:*:*"
