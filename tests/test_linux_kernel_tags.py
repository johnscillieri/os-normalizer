"""Distro inferred from kernel release tags (issue #8, kernel-tag part)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP


@pytest.mark.parametrize(
    ("text", "distro", "major", "cpe_prefix", "mentions_rebuilds"),
    [
        # An el tag also names the RHEL rebuilds it could be.
        ("Linux 5.14.0-427.el9.x86_64", "rhel", 9, "cpe:2.3:o:redhat:enterprise_linux:9:", True),
        ("Linux 6.9.5-200.fc40.x86_64", "fedora", 40, "cpe:2.3:o:fedoraproject:fedora:40:", False),
        ("Linux 6.1.0-amzn2023.x86_64", "amzn", 2023, "cpe:2.3:o:amazon:amazon_linux:2023:", False),
    ],
)
def test_kernel_tag_inference(text, distro, major, cpe_prefix, mentions_rebuilds):
    r = normalize_os(text)
    assert r.distro == distro
    assert r.version_major == major
    assert r.evidence["distro_source"] == "kernel_tag"
    assert "kernel release tag" in r.evidence["inferred"]["distro"]
    assert ("Rocky" in r.evidence["inferred"]["distro"]) is mentions_rebuilds
    assert r.confidence <= INFERRED_CONFIDENCE_CAP
    assert r.os_key.startswith(cpe_prefix)


def test_distro_name_beats_kernel_tag():
    r = normalize_os("Rocky Linux 9.3 Linux 5.14.0-362.el9.x86_64")
    assert r.distro == "rocky"
    assert "inferred" not in r.evidence
