"""Property-based tests for normalize_os over generated input (issue #115).

``normalize_os`` runs on untrusted scan banners, user agents and device output, so these check the
guarantees that hold for every input rather than for chosen examples: it never raises, ``os_key`` is
None or a well-formed CPE 2.3 formatted string, version fields and ``precision`` agree, confidence
stays in range (and under the cap when a field was inferred), and long repetitive input is fast.

Input is built mostly from realistic fragments (vendor and product names, version shapes, separators)
so the generator reaches the parsers instead of stopping at family detection, mixed with arbitrary
text. The default ``fast`` profile keeps the run to a few seconds; set
``OS_NORMALIZER_HYPOTHESIS_PROFILE=long`` for a deeper search (5000 examples per test, about 20 s).
"""

import os
import re
import time

import pytest

hypothesis = pytest.importorskip("hypothesis")  # a dev dependency; the sdist's tests run without it

from hypothesis import HealthCheck, given, settings  # noqa: E402 - after the importorskip above
from hypothesis import strategies as st  # noqa: E402

from os_normalizer import normalize_os  # noqa: E402
from os_normalizer._constants import PRECISION_ORDER, PrecisionLevel  # noqa: E402
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP, OS_RELEASE_KEYS  # noqa: E402

settings.register_profile(
    "fast",
    max_examples=150,
    deadline=None,  # the per-call time limit is its own test; first calls also load the data tables
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile("long", max_examples=5000, deadline=None, suppress_health_check=[HealthCheck.too_slow])
settings.load_profile(os.environ.get("OS_NORMALIZER_HYPOTHESIS_PROFILE", "fast"))

# ---------------------------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------------------------

# Words that steer detect_family and the parsers: vendors, products, codenames, editions, keywords.
WORDS = [
    "Windows", "Windows NT", "Microsoft", "Server", "Pro", "Enterprise", "LTSC", "build", "Build", "SP2",
    "Service Pack", "Home", "Datacenter", "R2", "Linux", "GNU/Linux", "Ubuntu", "Debian", "CentOS", "Red Hat",
    "Enterprise Linux", "Fedora", "Rocky", "AlmaLinux", "openSUSE", "Leap", "SUSE", "Alpine", "Arch", "Pop!_OS",
    "Kali", "Raspbian", "TrueNAS", "SCALE", "CORE", "Amazon Linux", "Oracle Linux", "LTS", "jammy", "noble",
    "bookworm", "generic", "el9", "fc40", "Darwin", "Darwin Kernel Version", "macOS", "Mac OS X", "OS X", "Sequoia",
    "Sonoma", "iPhone", "iPad", "CPU OS", "CPU iPhone OS", "like Mac OS X", "iOS", "iPadOS", "Android", "HarmonyOS",
    "HUAWEI", "Mobile", "Mozilla/5.0", "AppleWebKit", "Cisco", "IOS", "IOS XE", "IOS-XE", "IOS XR", "NX-OS",
    "Adaptive Security Appliance", "ASA", "Software", "Version", "RELEASE SOFTWARE", "universalk9", "Junos", "JUNOS",
    "Juniper", "FortiOS", "FortiGate", "Huawei", "VRP", "Versatile Routing Platform", "YunShan", "Netgear",
    "ProSafe", "Smart Switch", "MikroTik", "RouterOS", "PAN-OS", "Palo Alto Networks", "ScreenOS", "NetScreen",
    "DD-WRT", "firmware", "VMware", "ESXi", "VMkernel", "vmnix-x86", "SunOS", "Solaris", "FreeBSD", "OpenBSD",
    "NetBSD", "DragonFly", "pfSense", "OPNsense", "RELEASE", "STABLE", "CURRENT", "p1", "x86_64", "amd64",
    "aarch64", "arm64", "i386", "i686", "x64", "x86", "ppc64le", "s390x", "armv7l", "SPARC", "Kernel", "SMP",
    "PREEMPT", "stable", "long-term", "beta", "GA", "Update 3", "OpenSSH_9.6p1", "SSH-2.0-", "Server:",
    "User-Agent:", "jinstall-ex-4200-12.3R12.4-domestic-signed.tgz", "jinstall-x.tgz", "c9300-universalk9.bin",
    "nxos.9.3.10.bin", "Software Release", "unknown", "none", "",
]  # fmt: skip

SEPARATORS = [" ", "  ", ".", "-", "_", "/", ";", ":", ",", "(", ")", "[", "]", "\t", "\n", "\r\n", "; ", ", ", "="]


def version_shapes() -> st.SearchStrategy[str]:
    """Version-like tokens: 10, 10.0, 10.0.22631, 15.2(7)E8, 7.16rc1, 5.15.0-122-generic, 17_4_1, R3-S3."""
    num = st.integers(min_value=0, max_value=99999).map(str)
    small = st.integers(min_value=0, max_value=40).map(str)
    dotted = st.lists(small, min_size=1, max_size=5).map(".".join)
    underscored = st.lists(small, min_size=2, max_size=3).map("_".join)
    paren = st.tuples(small, small, small, st.sampled_from(["", "E", "M", "T", "a", "SE"]), small).map(
        lambda t: f"{t[0]}.{t[1]}({t[2]}){t[3]}{t[4]}"
    )
    suffixed = st.tuples(dotted, st.sampled_from(["rc", "a", "b", "-generic", "-RELEASE-p", "R", "-S", "+", "~"]), num)
    return st.one_of(num, dotted, underscored, paren, suffixed.map("".join))


# Non-ASCII digits, escaped: "\d", str.isdecimal() and int() accept Arabic-Indic, fullwidth and N'Ko
# digits; str.isdigit() also accepts the superscript "²", which int() rejects; "Ⅻ" is no digit at all.
UNICODE_DIGITS = ["\u00b2", "\u0663", "\u0661\u0662.\u0660\u0664", "\uff11\uff12", "\u07c1", "\u216b"]
FRAGMENT = st.one_of(st.sampled_from(WORDS), st.sampled_from(UNICODE_DIGITS), version_shapes(), st.text(max_size=6))
fragments_text = st.lists(st.tuples(FRAGMENT, st.sampled_from(SEPARATORS)), max_size=12).map(
    lambda parts: "".join(f + s for f, s in parts)
)
any_text = st.one_of(fragments_text, st.text(max_size=200))

# The data keys normalize_os reads (README "The data mapping"), plus a few it doesn't.
DATA_KEYS = [
    *OS_RELEASE_KEYS,
    "os_release", "os", "platform", "routerboard", "model", "current-firmware", "version", "installed-version",
    "channel", "board-name", "board", "architecture-name", "factory-firmware", "upgrade-firmware",
    "firmware-type", "factory-software", "id", "name", "VERSION", "NAME",
]  # fmt: skip
os_release_blob = st.lists(
    st.tuples(
        st.sampled_from([*OS_RELEASE_KEYS, "NAME", "VERSION", "BUILD_ID"]), st.one_of(FRAGMENT, version_shapes())
    ),
    max_size=6,
).map(lambda kv: "\n".join(f'{k}="{v}"' if i % 2 else f"{k}={v}" for i, (k, v) in enumerate(kv)))
data_value = st.one_of(fragments_text, version_shapes(), os_release_blob, st.text(max_size=40))
any_data = st.one_of(
    st.none(),
    st.dictionaries(st.sampled_from(DATA_KEYS), data_value, max_size=5),
    st.dictionaries(st.text(max_size=10), st.text(max_size=20), max_size=4),
)

# ---------------------------------------------------------------------------------------------
# CPE 2.3 formatted-string grammar (NISTIR 7695 section 6.2, as the CPE 2.3 dictionary schema's
# regular expression writes it): part, then ten components; language has its own shape.
# ---------------------------------------------------------------------------------------------
_QUOTED = r"""\\[\\*?!"#$%&'()+,/:;<=>@\[\]^`{|}~]"""
_AVSTRING = rf"(?:(?:\?*|\*?)(?:[a-zA-Z0-9\-._]|{_QUOTED})+(?:\?*|\*?)|[*\-])"
_LANGUAGE = r"(?:[a-zA-Z]{2,3}(?:-(?:[a-zA-Z]{2}|[0-9]{3}))?|[*\-])"
CPE23_RE = re.compile(rf"cpe:2\.3:[aho*\-](?::{_AVSTRING}){{5}}:{_LANGUAGE}(?::{_AVSTRING}){{4}}")

_VERSION_FIELDS = ("version_major", "version_minor", "version_patch")
_PRECISION_FOR_FIELD = {
    "version_major": PrecisionLevel.MAJOR,
    "version_minor": PrecisionLevel.MINOR,
    "version_patch": PrecisionLevel.PATCH,
}


def _check_version_fields(r):
    """Version parts are non-negative ints that fill from the left: a patch needs a minor, a minor a major."""
    for name in _VERSION_FIELDS:
        value = getattr(r, name)
        assert value is None or (isinstance(value, int) and value >= 0), (name, value)
    if r.version_patch is not None:
        assert r.version_minor is not None, r
    if r.version_minor is not None:
        assert r.version_major is not None, r


def _check_precision(r):
    """Precision agrees with the family and the populated version fields (README "Precision and confidence").

    It's ``unknown`` exactly when no family was recognized, at least as fine as the finest version part
    present, and claims no part that's missing. ``version_build`` stands in for a finer numeric part:
    Junos "21.4R3" is major.minor with the release level as ``patch``, kept as written in version_build,
    and a Windows "build 22631" alone is ``build`` precision.
    """
    assert isinstance(r.precision, PrecisionLevel), r.precision
    assert (r.family is None) == (r.precision == PrecisionLevel.UNKNOWN), (r.family, r.precision, r)
    rank = PRECISION_ORDER[r.precision]
    for name, level in _PRECISION_FOR_FIELD.items():
        if getattr(r, name) is not None:
            assert rank >= PRECISION_ORDER[level], (name, r.precision, r)
        if rank >= PRECISION_ORDER[level] and not r.version_build:
            assert getattr(r, name) is not None or rank > PRECISION_ORDER[PrecisionLevel.PATCH], (r.precision, r)
    if r.precision == PrecisionLevel.BUILD:
        assert r.version_build or r.version_major is not None, r


def check_invariants(text, data):
    """Normalize and assert every per-result guarantee; return the result for further checks."""
    r = normalize_os(text, data)
    # os_key: None, or an 11-component CPE 2.3 formatted string with correct quoting.
    assert r.os_key is None or CPE23_RE.fullmatch(r.os_key), r.os_key
    _check_version_fields(r)
    _check_precision(r)
    # Confidence is in range; an inferred field caps it (README "Precision and confidence").
    assert 0.0 <= r.confidence <= 1.0, r.confidence
    if r.evidence.get("inferred"):
        assert r.confidence <= INFERRED_CONFIDENCE_CAP, (r.confidence, r.evidence)

    # The result renders.
    str(r)
    repr(r)
    r.full()
    return r


@given(text=st.text(), data=any_data)
def test_any_text_never_raises(text, data):
    check_invariants(text, data)


@given(text=fragments_text, data=any_data)
def test_realistic_fragments_keep_invariants(text, data):
    check_invariants(text, data)


@given(data=st.dictionaries(st.sampled_from(DATA_KEYS), data_value, min_size=1, max_size=6))
def test_data_only_keeps_invariants(data):
    check_invariants("", data)


@given(text=any_text)
def test_result_is_deterministic(text):
    assert normalize_os(text) == normalize_os(text)


# ---------------------------------------------------------------------------------------------
# Time limit on long and repetitive input (catastrophic regex backtracking)
# ---------------------------------------------------------------------------------------------
# Spot checks in the pre-1.0 review took at most about 0.12 s on 200 KB; the limit leaves room for
# slow CI machines and free-threaded builds while still catching quadratic or exponential blowups.
TIME_LIMIT_S = 2.0
LONG = 200_000


def _quadratic(text: str) -> object:
    """Mark a known-slow input (issue #176) without running it: each takes seconds to minutes today."""
    return pytest.param(text, marks=pytest.mark.xfail(run=False, reason="#176: quadratic-time regex"))


ADVERSARIAL = [
    "a" * LONG,
    "(" * LONG,
    "1." * (LONG // 2),
    "9(" * (LONG // 2),
    "CPU OS " * (LONG // 7),
    "Windows " * (LONG // 8),
    "Darwin " + "1" * LONG,
    "NT " * (LONG // 3),
    " " * LONG + "x",
    "\n" * LONG,
    "-" * LONG,
    "_" * LONG,
    "1" * LONG,
    "a1" * (LONG // 2),
    "Version " * (LONG // 8),
    "build " * (LONG // 6),
    "macos " * (LONG // 6),
    "iphone os " + "1_" * (LONG // 2),
    "android " + "1." * (LONG // 2),
    "junos " + "1" * LONG,
    "FreeBSD " + "1.0-RELEASE-p" * (LONG // 13),
    _quadratic("Linux " * (LONG // 6)),
    _quadratic("linux uname " * (LONG // 12)),
    _quadratic("Cisco IOS Software, Version " + "1." * (LONG // 2)),
    _quadratic("DD-WRT\n" + "\n" * LONG + "x"),
    _quadratic("NETGEAR" + "\n" * LONG + "x"),
    _quadratic("pfSense " + "_" * LONG),
    _quadratic("pfSense" + "\n" * LONG + "x"),
    _quadratic("FreeBSD " + "1." * (LONG // 2)),
    _quadratic("Huawei " + "vrp " * (LONG // 4)),
    _quadratic("VMkernel " + "1" * LONG),
    _quadratic("macOS darwin " * (LONG // 13)),
    _quadratic("Windows 10" + " " * LONG + "x"),
]


def _case_id(text: object) -> str:
    return f"{text[:12]!r}x{len(text)}" if isinstance(text, str) else "case"


@pytest.mark.parametrize("text", ADVERSARIAL, ids=_case_id)
def test_long_repetitive_input_is_fast(text):
    start = time.perf_counter()
    check_invariants(text, None)
    assert time.perf_counter() - start < TIME_LIMIT_S


# 4 KB keeps the known quadratic cases (#176) far under the limit, so this only fails on worse blowups,
# and keeps digit runs under the 4300 int() can convert (#175).
@settings(max_examples=25)
@given(
    unit=st.one_of(FRAGMENT, st.lists(st.tuples(FRAGMENT, st.sampled_from(SEPARATORS)), min_size=1, max_size=3)),
    prefix=fragments_text,
)
def test_generated_repetitive_input_is_fast(unit, prefix):
    unit = unit if isinstance(unit, str) else "".join(f + s for f, s in unit)
    text = prefix + unit * (4_000 // max(len(unit), 1))
    start = time.perf_counter()
    check_invariants(text, None)
    assert time.perf_counter() - start < TIME_LIMIT_S


@pytest.mark.xfail(strict=True, raises=ValueError, reason="#175: int() refuses strings over 4300 digits")
def test_huge_number_does_not_raise():
    check_invariants("Ubuntu " + "1" * 5000 + ".04", None)


# Regressions found by the properties above.


@pytest.mark.parametrize("version_id", ["²", "2²", ".0. ", "0.0(0)0 .0. ", "1.x.3", "..", "\u0663.\u0661"])
def test_os_release_version_id_fills_from_the_left(version_id):
    r = check_invariants("", {"ID": "ubuntu", "VERSION_ID": version_id})
    assert r.family is not None


@pytest.mark.parametrize("arch", ["Windows Windows ", "\x08", "x86 64", "ärm", "\t", "\u00a0"])
def test_free_text_field_gives_well_formed_os_key(arch):
    r = check_invariants("", {"routerboard": "", "model": "", "architecture-name": arch})
    assert r.os_key is not None


@pytest.mark.parametrize(
    ("text", "precision"),
    [
        # A recognized family with nothing to version is "product" (or "family"), never "unknown".
        ("Cisco IOS", PrecisionLevel.PRODUCT),
        ("CISCO", PrecisionLevel.PRODUCT),
        ("FortiGate", PrecisionLevel.PRODUCT),
        ("macOS", PrecisionLevel.PRODUCT),
        ("Darwin Kernel Version ", PrecisionLevel.PRODUCT),
        ("Linux", PrecisionLevel.FAMILY),
        ("hello world", PrecisionLevel.UNKNOWN),
        # An image or package name is a build beyond the version: "build" only when there's a version.
        ("Cisco IOS c9300-universalk9.bin", PrecisionLevel.PRODUCT),
        ("Cisco IOS Software, Version 17.9.4a c9300-universalk9.17.09.04a.SPA.bin", PrecisionLevel.BUILD),
        ("Junos jinstall-x.tgz", PrecisionLevel.PRODUCT),
        ("Junos 12.3R12.4 jinstall-ex-4200-12.3R12.4-domestic-signed.tgz", PrecisionLevel.BUILD),
    ],
)
def test_precision_matches_what_was_found(text, precision):
    assert check_invariants(text, None).precision == precision
