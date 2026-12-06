r"""Palo Alto Networks PAN-OS parsing.

Live scan data (issue #44, Shodan 2026-12-06) never carries a PAN-OS version:

- SNMP sysDescr: ``Palo Alto Networks PA-400 series firewall`` (the series, not the exact model),
  ``Palo Alto Networks VM-Series firewall``, ``Palo Alto Networks WildFire Appliance``
- SSH: ``SSH-2.0-PaloAltoNetworks_0.2`` (``0.2`` is the SSH implementation, not PAN-OS)
- HTTPS: the GlobalProtect portal (title ``GlobalProtect Portal``, ``/global-protect/login.esp``)

A version comes from text that names it: ``PAN-OS 10.2.7-h3``, or ``show system info`` / XML API
output (``sw-version: 11.1.2-h1``, ``<sw-version>…</sw-version>``, ``model: PA-850``). Versions are
``major.minor.maintenance`` with an optional hotfix ``-hN``; NVD files the hotfix in the CPE update
field (``pan-os:10.2.7:h3``).

The vendor name alone is not enough: Palo Alto's own Internet scanner (``User-Agent: Hello from
Palo Alto Networks…``), URL-filtering block pages and ``Content blocked by Palo Alto Networks
Firewall`` SMTP rejects all name the vendor without being a PAN-OS host.
"""

import re

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import update_confidence
from os_normalizer.models import OSData

# Device names that follow "Palo Alto Networks" in a sysDescr or product string
_DEVICE = r"PA-\d{2,4}[A-Za-z]?(?:-[A-Z0-9]+)?|PA-VM|VM-Series|WildFire\s+Appliance|Panorama|M-\d{3}"

PANOS_RE = re.compile(
    r"\bPAN-OS\b(?![-.]\w)|(?-i:\bPANOS\b)"
    rf"|\bPalo\s+Alto\s+Networks\s+(?:{_DEVICE})\b"
    r"|\bSSH-2\.0-PaloAltoNetworks"
    r"|\bGlobalProtect\s+(?:Portal|Gateway)\b|/global-protect/(?:login|portal|getconfig)\.esp\b",
    re.IGNORECASE,
)

# "show system info" (CLI "key: value") and the XML API (<key>value</key>)
_KV = r"^[ \t]*(?:{key}):[ \t]*(?P<val>[^\r\n]*)|<(?:{key})>(?P<xval>[^<\r\n]*)</(?:{key})>"
SW_VERSION_RE = re.compile(_KV.format(key="sw-version"), re.IGNORECASE | re.MULTILINE)
MODEL_KV_RE = re.compile(_KV.format(key="model"), re.IGNORECASE | re.MULTILINE)
_PANOS_MODEL_VALUE_RE = re.compile(rf"^(?:{_DEVICE}|WF-500(?:-B)?)$", re.IGNORECASE)

SYSDESCR_RE = re.compile(
    rf"\bPalo\s+Alto\s+Networks\s+(?P<device>{_DEVICE})(?:\s+series)?(?:\s+(?:firewall|appliance))?\b",
    re.IGNORECASE,
)
# A model named anywhere else in the text: "PA-850", "PA-5450", "PA-7000-B", "PA-VM"
MODEL_RE = re.compile(r"\b(PA-\d{2,4}[A-Za-z]?(?:-[A-Z0-9]+)?|PA-VM)\b")

# 10.2.7, 10.2.7-h3, 11.1 ; not part of a longer dotted number
_VER = r"(?P<maj>\d{1,2})\.(?P<min>\d{1,2})(?:\.(?P<pat>\d{1,3}))?(?:-h(?P<hotfix>\d+))?(?![\w.])"
VERSION_VALUE_RE = re.compile(rf"^\s*{_VER}")
PANOS_VERSION_RE = re.compile(rf"\bPAN-?OS\s*(?:(?:software\s+)?version\s*:?\s*)?v?{_VER}", re.IGNORECASE)


def is_panos_text(text: str) -> bool:
    """Return True for a PAN-OS banner, sysDescr or ``show system info`` output."""
    if PANOS_RE.search(text):
        return True
    if not SW_VERSION_RE.search(text):
        return False
    model = _kv(MODEL_KV_RE, text)
    return bool(model and _PANOS_MODEL_VALUE_RE.match(model))


def parse_paloalto(text: str, p: OSData) -> OSData:
    """Fill ``p`` from a PAN-OS banner, SNMP sysDescr or ``show system info`` output."""
    p.vendor = "Palo Alto Networks"
    p.product = "PAN-OS"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "pan-os"

    sw = _kv(SW_VERSION_RE, text)
    vm = (VERSION_VALUE_RE.match(sw) if sw else None) or PANOS_VERSION_RE.search(text)
    if vm:
        _apply_version(vm, p)

    model = _kv(MODEL_KV_RE, text)
    sysdescr = SYSDESCR_RE.search(text)
    if model and _PANOS_MODEL_VALUE_RE.match(model):
        p.hw_model = model
    elif sysdescr:
        p.hw_model = re.sub(r"\s+", " ", sysdescr.group("device"))
    elif m := MODEL_RE.search(text):
        p.hw_model = m.group(1)

    if p.precision == PrecisionLevel.UNKNOWN:
        p.precision = PrecisionLevel.PRODUCT
    update_confidence(p, p.precision)
    return p


def _kv(regex: re.Pattern[str], text: str) -> str | None:
    m = regex.search(text)
    if not m:
        return None
    value = (m.group("val") if m.group("val") is not None else m.group("xval")).strip().strip('"').strip()
    return value or None


def _apply_version(m: re.Match[str], p: OSData) -> None:
    p.version_major, p.version_minor = int(m.group("maj")), int(m.group("min"))
    p.version_patch = int(m.group("pat")) if m.group("pat") is not None else None
    ver = f"{p.version_major}.{p.version_minor}" + (f".{p.version_patch}" if p.version_patch is not None else "")
    if m.group("hotfix") is not None:
        p.evidence["hotfix"] = f"h{m.group('hotfix')}"
        p.version_build = f"{ver}-h{m.group('hotfix')}"
        p.precision = PrecisionLevel.BUILD
    else:
        p.precision = PrecisionLevel.PATCH if p.version_patch is not None else PrecisionLevel.MINOR
