"""Refresh os_normalizer/data/*.toml with releases newer than the data already knows.

Sources:
  - endoflife.date API: Windows client/server builds, macOS versions and codenames
  - Debian distro-info-data: Ubuntu and Debian codenames
  - NVD CPE dictionary: Huawei network-device firmware products (cpe:2.3:o:huawei:<series>_firmware)
  - virten.net ESXi release list: VMware ESXi build numbers and their release names

Policy: only releases *newer* than the newest row already in a file are added. Existing
(curated) rows are never changed or removed, and history isn't backfilled. ESXi builds are the
exception to "newer only": any build the data doesn't list yet is added, because VMware ships
patches for older release lines with lower build numbers than the newest line. That's a
curated decision, reviewed by a person. Rows are inserted as text so comments and layout
are kept. Every data file whose sources were checked gets meta.generated_at = today.

Usage:
  uv run python scripts/update_data.py              # fetch and update in place
  uv run python scripts/update_data.py --dry-run    # show what would change
  uv run python scripts/update_data.py --cache DIR  # read upstream files from DIR (offline/tests)

Prints a Markdown summary of the changes (used as the body of the scheduled PR).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
import tomllib
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # run as a script from a checkout: use this checkout's package

from os_normalizer._schema import validate_data  # noqa: E402 - needs the path above

DATA_DIR = ROOT / "os_normalizer" / "data"

SOURCES = {
    "windows.json": "https://endoflife.date/api/windows.json",
    "windows-server.json": "https://endoflife.date/api/windows-server.json",
    "macos.json": "https://endoflife.date/api/macos.json",
    "ubuntu.csv": "https://salsa.debian.org/debian/distro-info-data/-/raw/main/ubuntu.csv",
    "debian.csv": "https://salsa.debian.org/debian/distro-info-data/-/raw/main/debian.csv",
    "huawei-cpes.json": (
        "https://services.nvd.nist.gov/rest/json/cpes/2.0?cpeMatchString=cpe:2.3:o:huawei&resultsPerPage=10000"
    ),
    "esxiReleases.json": "https://www.virten.net/repo/esxiReleases.json",
}
USER_AGENT = "os-normalizer-data-updater"


# ----------------------------------------------------------------------------- fetching
def fetch(name: str, cache: Path | None) -> str:
    """Return an upstream file's text from the cache dir, or download it."""
    if cache is not None:
        return (cache / name).read_text(encoding="utf-8")
    req = urllib.request.Request(SOURCES[name], headers={"User-Agent": USER_AGENT})  # noqa: S310
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
        return resp.read().decode("utf-8")


# ----------------------------------------------------------------------------- deriving new rows
def _build_of(latest: str | None) -> int | None:
    parts = str(latest or "").split(".")
    return int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else None  # noqa: PLR2004


CLIENT_CYCLE_RE = re.compile(r"^(10|11)-(\d{4}|\d{2}h\d)(?:-|$)")
SERVER_CYCLE_RE = re.compile(r"^(\d{4})(-r2)?$")


def new_client_builds(current: dict[str, Any], releases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Windows 10/11 releases with a build newer than any Windows 10/11 row in the data."""
    rows = [r for r in current.get("client_builds", []) if r["product"] in ("Windows 10", "Windows 11")]
    newest = max((int(r.get("end", r["start"])) for r in rows), default=0)
    found: dict[int, dict[str, Any]] = {}
    for rel in releases:
        m = CLIENT_CYCLE_RE.match(str(rel.get("cycle", "")))
        build = _build_of(rel.get("latest"))
        if not m or build is None or build <= newest:
            continue
        found.setdefault(build, {"start": build, "product": f"Windows {m.group(1)}", "release": m.group(2).upper()})
    return [found[b] for b in sorted(found)]


def new_server_releases(current: dict[str, Any], releases: list[dict[str, Any]]) -> tuple[list[dict], list[dict]]:
    """(server build rows, product rows) for long-term Server releases newer than the data."""
    rows = current.get("server_builds", [])
    newest = max((int(r.get("end", r["start"])) for r in rows), default=0)
    known_products = {p["name"] for p in current.get("products", [])}
    builds: list[dict[str, Any]] = []
    products: list[dict[str, Any]] = []
    for rel in sorted(releases, key=lambda r: _build_of(r.get("latest")) or 0):
        m = SERVER_CYCLE_RE.match(str(rel.get("cycle", "")))  # annual/semi-annual channels are skipped
        build = _build_of(rel.get("latest"))
        if not m or build is None or build <= newest:
            continue
        year, r2 = m.group(1), bool(m.group(2))
        name = f"Windows Server {year}{' R2' if r2 else ''}"
        builds.append({"start": build, "product": name, "release": "RTM"})
        newest = build
        if name not in known_products:
            suffix, short = (" r2", "r2") if r2 else ("", "")
            products.append(
                {
                    "name": name,
                    "aliases": [
                        f"windows server {year}{suffix}",
                        f"windows {year}{suffix}",
                        f"win2k{year[2:]}{short}",
                        f"win{year}{short}",
                    ],
                    "nt": "10.0",
                    "cpe": name.lower().replace(" ", "_"),
                }
            )
    return builds, products


def darwin_for_macos(version: str) -> int | None:
    """Darwin major for a macOS version (inverse of _parsers/macos.py version_for_darwin)."""
    parts = [int(p) for p in version.split(".") if p.isdigit()]
    if not parts:
        return None
    major = parts[0]
    if major >= 26:  # noqa: PLR2004 - year-based numbering: macOS = Darwin + 1
        return major - 1
    if major >= 11:  # noqa: PLR2004 - macOS 11-15: Darwin 20-24
        return major + 9
    if major == 10 and len(parts) > 1:  # noqa: PLR2004
        return parts[1] + 4
    return None


def new_macos(current: dict[str, Any], releases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return macOS rows for releases newer than the newest Darwin major in the current data."""
    newest = max((int(r["darwin"]) for r in current.get("macos", [])), default=0)
    out = []
    for rel in releases:
        version, codename = str(rel.get("cycle", "")), rel.get("codename")
        darwin = darwin_for_macos(version)
        if darwin is None or darwin <= newest or not codename:
            continue
        out.append({"darwin": darwin, "version": version, "codename": str(codename)})
    return sorted(out, key=lambda r: r["darwin"])


def _vkey(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in version.split(".") if p.isdigit())


def new_codenames(current_codenames: dict[str, str], csv_text: str) -> dict[str, str]:
    """distro-info-data rows (version, codename, series, …) newer than the newest known version."""
    newest = max((_vkey(v) for v in current_codenames), default=())
    out: dict[str, str] = {}
    for row in csv.DictReader(io.StringIO(csv_text)):
        version = (row.get("version") or "").replace("LTS", "").strip()
        series = (row.get("series") or "").strip().lower()
        if not version or not series or _vkey(version) <= newest:
            continue
        out[version] = series
    return out


# ----------------------------------------------------------------------------- writing (text edits)
def new_huawei_firmware(current: dict[str, Any], cpes: dict[str, Any]) -> list[str]:
    """Network-device firmware products in the NVD response that the data doesn't list yet (sorted)."""
    prefixes = "|".join(re.escape(row["cpe"].lower()) for row in current.get("series", []))
    network = re.compile(rf"^(?:{prefixes})\d[a-z0-9_-]*_firmware$")
    known = set(current.get("firmware", []))
    found = set()
    for item in cpes.get("products", []):
        cpe = item.get("cpe", {})
        parts = cpe.get("cpeName", "").split(":")
        if cpe.get("deprecated") or len(parts) < 5 or parts[2:4] != ["o", "huawei"]:  # noqa: PLR2004
            continue
        if network.match(parts[4]):
            found.add(parts[4])
    return sorted(found - known)


# ESXi release names in virten.net's friendlyName: "ESXi 7.0 Update 3f", "ESXi 6.0 U3e (Security Only)",
# "ESXi 6.5 GA", "ESXi 8.0 IA" (initial availability, the same build as GA), "ESXi 8.0b", and "ESXi 5.0.0"
# (a bare version is the GA release).
_ESXI_UPDATE_NAME_RE = re.compile(r"^ESXi\s+\d+\.\d+(?:\.\d+)?\s+(?:Update\s*|U)(\d+)([a-z]?)\b", re.IGNORECASE)
_ESXI_GA_NAME_RE = re.compile(r"^ESXi\s+\d+\.\d+(?:\.\d+)?(?:\s+(?:GA|IA)\b.*)?$", re.IGNORECASE)
_ESXI_LETTER_NAME_RE = re.compile(r"^ESXi\s+(\d+\.\d+(?:\.\d+)?)([a-z])\b", re.IGNORECASE)
# releaseLevel: "VMware ESXi 6.5.0 Update 1", "VMware ESXi 6.0.0 GA"
_ESXI_LEVEL_RE = re.compile(r"\b(?:Update\s*(\d+)|(GA))\s*$", re.IGNORECASE)
_ESXI_BULLETIN_RE = re.compile(r"^ESXi\d{3}-\d{9}$")
# ESXi 9 dropped update levels for x.y.z.patch versions (9.1.0.0200); NVD has no update form for them yet.
_ESXI_LAST_UPDATE_MAJOR = 8


def esxi_build_row(rel: dict[str, Any]) -> dict[str, Any] | None:
    """One esxi_builds row from a virten.net release, or None if it has no usable build.

    release: the exact release level (``Update 3f``, ``GA``, ``8.0b``), when the name gives one.
    level: the update the build belongs to (``Update 3``), used as the release when there is no release.
    bulletin: the 5.x/6.x patch bulletin (``ESXi600-201803001``), which NVD uses as the update field.
    """
    try:
        build = int(rel.get("build", ""))
    except (TypeError, ValueError):
        return None
    version = str(rel.get("minorRelease", "")).removesuffix("ARM")
    name = " ".join(str(rel.get("friendlyName", "")).split())
    row: dict[str, Any] = {"build": build, "version": version, "name": name}
    major = int(version.split(".")[0]) if version.split(".")[0].isdigit() else 0
    arm = "arm" in name.lower()
    if 0 < major <= _ESXI_LAST_UPDATE_MAJOR and not arm:
        if m := _ESXI_UPDATE_NAME_RE.match(name):
            row["release"] = f"Update {m.group(1)}{m.group(2).lower()}"
        elif m := _ESXI_LETTER_NAME_RE.match(name):
            row["release"] = f"{m.group(1)}{m.group(2).lower()}"
        elif _ESXI_GA_NAME_RE.match(name):
            row["release"] = "GA"
        if m := _ESXI_LEVEL_RE.search(str(rel.get("releaseLevel", ""))):
            row["level"] = f"Update {m.group(1)}" if m.group(1) else "GA"
    bulletin = str(rel.get("patchRelease", "")).strip()
    if _ESXI_BULLETIN_RE.match(bulletin):
        row["bulletin"] = bulletin
    if rel.get("releaseDate"):
        row["date"] = str(rel["releaseDate"])
    return row


def new_esxi_builds(current: dict[str, Any], feed: dict[str, Any]) -> list[dict[str, Any]]:
    """Rows for ESXi builds the data doesn't list yet, lowest build first."""
    known = {int(r["build"]) for r in current.get("esxi_builds", [])}
    found: dict[int, dict[str, Any]] = {}
    for rel in feed.get("data", {}).get("esxiReleases", []):
        row = esxi_build_row(rel)
        if row is not None and row["build"] not in known:
            found.setdefault(row["build"], row)
    return [found[b] for b in sorted(found)]


def set_string_array(text: str, key: str, values: list[str]) -> str:
    """Rewrite a top-level `key = [ ... ]` string array, one value per line."""
    body = "".join(f'  "{v}",\n' for v in values)
    pattern = re.compile(rf"^{key} = \[.*?^\]", re.MULTILINE | re.DOTALL)
    return pattern.sub(lambda _m: f"{key} = [\n{body}]", text, count=1)


def _toml_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(v) for v in value) + "]"
    return str(value)


def _inline(row: dict[str, Any]) -> str:
    return "{ " + ", ".join(f"{k} = {_toml_value(v)}" for k, v in row.items()) + " }"


def insert_inline_rows(text: str, array: str, rows: list[dict[str, Any]]) -> str:
    """Append rows to a top-level `array = [ … ]` of inline tables."""
    if not rows:
        return text
    start = text.index(f"\n{array} = [")
    end = text.index("\n]", start)
    lines = "".join(f"\n  {_inline(r)}," for r in rows)
    return text[:end] + lines + text[end:]


def insert_product_blocks(text: str, products: list[dict[str, Any]]) -> str:
    """Insert [[products]] blocks after the last product that has aliases (keeps match order)."""
    if not products:
        return text
    blocks = "".join(
        "[[products]]\n" + "".join(f"{k} = {_toml_value(v)}\n" for k, v in p.items()) + "\n" for p in products
    )
    marker = "# Products recognised by build/NT mapping only"
    at = text.index(marker) if marker in text else text.index("[meta]")
    return text[:at] + blocks + text[at:]


def set_codenames(text: str, distro_id: str, codenames: dict[str, str]) -> str:
    """Rewrite the `codenames = { … }` line of one [[distros]] block."""
    block = text.index(f'[[distros]]\nid = "{distro_id}"\n')
    m = re.compile(r"^codenames = \{.*\}$", re.MULTILINE).search(text, block)
    if m is None:
        msg = f"no codenames line in the {distro_id!r} [[distros]] block"
        raise ValueError(msg)
    line = "codenames = { " + ", ".join(f"{json.dumps(k)} = {json.dumps(v)}" for k, v in codenames.items()) + " }"
    return text[: m.start()] + line + text[m.end() :]


def set_generated_at(text: str, today: str) -> str:
    """Set the file's meta.generated_at to today."""
    return re.sub(r'^generated_at = ".*"$', f'generated_at = "{today}"', text, count=1, flags=re.MULTILINE)


# ----------------------------------------------------------------------------- main
def update(data_dir: Path, cache: Path | None, today: str) -> tuple[dict[str, str], list[str]]:
    """Return ({file name: new text}, summary lines)."""
    summary: list[str] = []
    out: dict[str, str] = {}

    # Windows
    path = data_dir / "windows.toml"
    text = path.read_text(encoding="utf-8")
    current = tomllib.loads(text)
    client = new_client_builds(current, json.loads(fetch("windows.json", cache)))
    server, products = new_server_releases(current, json.loads(fetch("windows-server.json", cache)))
    text = insert_inline_rows(text, "client_builds", client)
    text = insert_inline_rows(text, "server_builds", server)
    text = insert_product_blocks(text, products)
    out["windows.toml"] = set_generated_at(text, today)
    summary += [f"- Windows client build {r['start']}: {r['product']} {r['release']}" for r in client]
    summary += [f"- Windows Server build {r['start']}: {r['product']}" for r in server]
    summary += [f"- Windows product: {p['name']}" for p in products]

    # Apple
    path = data_dir / "apple.toml"
    text = path.read_text(encoding="utf-8")
    macos = new_macos(tomllib.loads(text), json.loads(fetch("macos.json", cache)))
    out["apple.toml"] = set_generated_at(insert_inline_rows(text, "macos", macos), today)
    summary += [f"- macOS {r['version']} {r['codename']} (Darwin {r['darwin']})" for r in macos]

    # Linux codenames
    path = data_dir / "linux.toml"
    text = path.read_text(encoding="utf-8")
    distros = {d["id"]: d for d in tomllib.loads(text).get("distros", [])}
    for distro_id, source in (("ubuntu", "ubuntu.csv"), ("debian", "debian.csv")):
        known = distros.get(distro_id, {}).get("codenames")
        if known is None:
            continue
        added = new_codenames(known, fetch(source, cache))
        if added:
            text = set_codenames(text, distro_id, {**known, **added})
            summary += [f"- {distro_id.title()} {v}: {c}" for v, c in added.items()]
    out["linux.toml"] = set_generated_at(text, today)

    # Huawei firmware products (NVD CPE dictionary)
    path = data_dir / "huawei.toml"
    text = path.read_text(encoding="utf-8")
    current = tomllib.loads(text)
    cpes = json.loads(fetch("huawei-cpes.json", cache))
    added = new_huawei_firmware(current, cpes)
    if added:
        text = set_string_array(text, "firmware", sorted({*current.get("firmware", []), *added}))
        summary += [f"- Huawei CPE product: {name}" for name in added]
    if cpes.get("totalResults", 0) > len(cpes.get("products", [])):
        summary.append(
            f"- WARNING: NVD returned {len(cpes.get('products', []))} of {cpes['totalResults']} Huawei CPEs; "
            "the firmware list may be incomplete"
        )
    out["huawei.toml"] = set_generated_at(text, today)

    out["vmware.toml"], vmware_summary = update_vmware(data_dir, cache, today)
    summary += vmware_summary

    for file_name, new_text in out.items():
        # Never write a file that doesn't parse or doesn't match the data schema the package checks.
        validate_data(file_name.removesuffix(".toml"), tomllib.loads(new_text))
    return out, summary


def update_vmware(data_dir: Path, cache: Path | None, today: str) -> tuple[str, list[str]]:
    """Return (new vmware.toml text, summary lines): ESXi builds from virten.net."""
    text = (data_dir / "vmware.toml").read_text(encoding="utf-8")
    feed = json.loads(fetch("esxiReleases.json", cache))
    esxi = new_esxi_builds(tomllib.loads(text), feed)
    text = insert_inline_rows(text, "esxi_builds", esxi)
    summary = [f"- ESXi build {r['build']}: {r['name']}" for r in esxi]
    releases = feed.get("data", {}).get("esxiReleases", [])
    if feed.get("totalCount", 0) > len(releases):
        summary.append(
            f"- WARNING: virten.net listed {len(releases)} of {feed['totalCount']} ESXi releases; "
            "the build table may be incomplete"
        )
    return set_generated_at(text, today), summary


def main(argv: list[str] | None = None) -> int:
    """Run the updater from the command line and return the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--cache", type=Path, help="read upstream files from this directory instead of fetching")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--today", default=dt.datetime.now(tz=dt.UTC).date().isoformat())
    args = parser.parse_args(argv)

    files, summary = update(args.data_dir, args.cache, args.today)
    if not args.dry_run:
        for name, text in files.items():
            (args.data_dir / name).write_text(text, encoding="utf-8")
    print("## Release data refresh\n")
    print("\n".join(summary) if summary else "No new releases found; generated_at updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
