"""Netgear firmware parsing: routers, Orbi, ProSAFE switches and ReadyNAS."""

import re

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import apply_version_parts, update_confidence
from os_normalizer.models import OSData

NETGEAR_RE = re.compile(r"\bnetgear\b", re.IGNORECASE)  # "firmware" alone names no vendor (#77)
NETGEAR_VER_RE = re.compile(r"\bV(\d+\.\d+\.\d+(?:\.\d+)?(?:_\d+\.\d+\.\d+)?)\b", re.IGNORECASE)

# Switch and controller models (#147): GS724Tv4, GS108PEv3, GS728TPP, GSM7248V2, XS712T, WC7500, and
# the hyphenated M4100/M4300/M5300 and S3300 lines (M4100-D12G, M4300-8X8F, M4250-10G2F-PoE+).
_SWITCH_MODEL = (
    r"GSM[0-9]{4}[A-Z]{0,2}(?:V[0-9]{1,2})?"
    r"|(?:GS|XS)[0-9]{3}[A-Z]{0,3}(?:V[0-9]{1,2})?"
    r"|WC[0-9]{4}"
    r"|(?:M[4-7][0-9]{3}|S3300)(?:-[A-Z0-9]+){1,2}\+?"
)
# Router, Orbi, gateway, extender and access-point models (#83): a family prefix, digits, up to two
# suffix letters and a hardware revision (R7000, R7000P, R6400v2, RAX50, RAXE500, RS700S, RBK752,
# WNR2000v5). A one-letter prefix needs three or four digits.
_ROUTER_MODEL = (
    r"(?:(?:RAXE|RAX|RBR|RBS|RBK|RBE|CBR|CAX|DGND|DGN|JWNR|JNR|WNDR|WNR|WAC|WAX|LAX|LBR|EAX|RS|XR|MR|MK|EX)"
    r"[0-9]{2,4}"
    r"|[RNCD][0-9]{3,4})"
    r"[A-Z]{0,2}(?:V[0-9]{1,2})?"
)
# A model token is kept as written. One joined to other letters or digits is not a model, and
# serial-port names (RS232, RS422, RS485) are not RS models.
NETGEAR_MODEL_RE = re.compile(
    rf"(?<![A-Za-z0-9])(?!RS(?:232|422|485)(?![A-Za-z0-9]))({_SWITCH_MODEL}|{_ROUTER_MODEL})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
# A ProSAFE sysDescr names no vendor: "GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19,
# B1.0.0.4", "GSM7248V2 - ProSafe 48G". "ProSafe" with a switch model is a Netgear signal; the word
# alone is not (it is also a company and product name elsewhere).
PROSAFE_RE = re.compile(r"\bprosafe\b", re.IGNORECASE)
_SWITCH_MODEL_RE = re.compile(rf"(?<![A-Za-z0-9])(?:{_SWITCH_MODEL})(?![A-Za-z0-9])", re.IGNORECASE)
# Some smart switches answer SNMP with the bare model as the whole sysDescr ("GS110TP"). Only the GS,
# GSM and XS lines count here: a bare "S5735-L24T4S-A" or "M4300-..." could be another vendor's.
_BARE_SWITCH_RE = re.compile(r"\s*(?:GSM[0-9]{4}|(?:GS|XS)[0-9]{3})[A-Z]{0,3}(?:V[0-9]{1,2})?\s*", re.IGNORECASE)
# The ProSAFE sysDescr ends in the firmware and boot code versions: ", 6.3.1.19, B1.0.0.4".
SWITCH_VER_RE = re.compile(r",\s*(\d+\.\d+\.\d+\.\d+)\s*,\s*B(\d+(?:\.\d+)+)\b")
# UPnP descriptions name the model on its own line; the Friendly Name may add a MAC suffix
# ("Friendly Name: M4300-8X8F-746200" beside "Model Number: M4300-8X8F").
UPNP_MODEL_NUMBER_RE = re.compile(r"^\s*Model Number:\s*(\S+)\s*$", re.IGNORECASE | re.MULTILINE)
READYNAS_RE = re.compile(r"\breadynas\b", re.IGNORECASE)
READYNAS_VER_RE = re.compile(r"\breadynas(?:\s+os)?\s+v?(\d+\.\d+(?:\.\d+)?)\b", re.IGNORECASE)
# The ReadyNAS SNMP sysDescr is the bare "ReadyNAS OS" (#171), with no "NETGEAR". The product name is a
# Netgear signal; "ReadyNAS" alone is not, since it is also a host name ("ReadyNas - Synology DiskStation").
READYNAS_OS_RE = re.compile(r"\breadynas\s+os\b", re.IGNORECASE)


def is_netgear_text(text: str) -> bool:
    """Return True when the text names Netgear or ReadyNAS OS, or is a ProSAFE switch sysDescr."""
    if NETGEAR_RE.search(text) or READYNAS_OS_RE.search(text):
        return True
    if PROSAFE_RE.search(text) and _SWITCH_MODEL_RE.search(text):
        return True
    return _BARE_SWITCH_RE.fullmatch(text) is not None


def _set_version(p: OSData, version: str) -> None:
    # Every version pattern above needs at least major.minor, so precision is MINOR or PATCH (#166).
    apply_version_parts(p, re.findall(r"\d+", version))
    p.version_build = version
    p.precision = PrecisionLevel.PATCH if p.version_patch is not None else PrecisionLevel.MINOR


def parse_netgear(text: str, p: OSData) -> OSData:
    """Parse a Netgear banner (router, Orbi, ProSAFE switch or ReadyNAS) into p."""
    p.vendor = "Netgear"
    p.product = "Firmware"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "firmware"
    p.precision = PrecisionLevel.PRODUCT

    if READYNAS_RE.search(text):
        # ReadyNAS OS: its banners carry a host name, not a model ("ProFTPD Server (NETGEAR ReadyNAS) [NAS]").
        p.product = "ReadyNAS OS"
        p.kernel_name = None
        vm = READYNAS_VER_RE.search(text)
        if vm:
            _set_version(p, vm.group(1))
        update_confidence(p, p.precision)
        return p

    vm = NETGEAR_VER_RE.search(text)
    sm = SWITCH_VER_RE.search(text)
    if vm:
        _set_version(p, vm.group(1))
    elif sm:
        _set_version(p, sm.group(1))
        p.evidence["boot_version"] = sm.group(2)

    # N300/N600 also name a Wi-Fi speed class ("N300 WiFi Router WNR2000"), so a model with any other
    # prefix wins over an N token.
    models = [m.group(1) for m in NETGEAR_MODEL_RE.finditer(text)]
    um = UPNP_MODEL_NUMBER_RE.search(text)
    if um and NETGEAR_MODEL_RE.fullmatch(um.group(1)):
        p.hw_model = um.group(1)
    elif models:
        p.hw_model = next((m for m in models if m[0] not in "Nn"), models[0])

    update_confidence(p, p.precision)
    return p
