"""Override layers and cached tables under concurrent use, with and without the GIL (issue #96).

The interleavings are forced with events and barriers; the assertions are on the final state, never
on timing. Joins have timeouts only so a regression fails instead of hanging the suite.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import _overrides as overrides
from os_normalizer import clear_overrides, load_overrides, normalize_os
from os_normalizer._overrides import ENV_VAR

JOIN_S = 30
THREADS = 8


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    clear_overrides()
    yield
    clear_overrides()
    monkeypatch.delenv(ENV_VAR, raising=False)
    datastore.reset()


B = max(end for _s, end, _p, _c in datastore.tables().windows_client_builds) + 500
NEW_BUILD = f"Windows NT 10.0 build {B}"
TEXTS = [
    "Windows 11 Pro",
    "Ubuntu 22.04.4 LTS",
    "macOS 14.7.2",
    "FreeBSD 14.1-RELEASE-p5",
    "VMware ESXi 7.0.3 build-20036589",
    "Huawei Versatile Routing Platform Software VRP (R) software, Version 8.180 (CE6850 V200R005C10SPC800)",
    "Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE11, RELEASE SOFTWARE (fc3)",
    NEW_BUILD,
]


def _layer(start: int, channel: str) -> dict:
    return {"windows": {"client_builds": [{"start": start, "product": "Windows 11", "channel": channel}]}}


def test_update_during_table_build_is_not_lost(monkeypatch):
    """A reader building the tables while load_overrides runs must not cache tables without the new layer.

    Before #96 the reader captured the old layers, the update cleared the caches, and the reader then
    stored its stale tables: every later parse missed the layer until the next reset().
    """
    datastore.reset()
    reader_building, release_reader, writer_started = threading.Event(), threading.Event(), threading.Event()
    real_packaged, real_read = datastore.packaged, overrides._read  # noqa: SLF001 - the hook must run before load_overrides takes the lock
    reader_thread: list[threading.Thread] = []

    def packaged(name):
        if threading.current_thread() in reader_thread and name == "windows":
            reader_building.set()
            assert release_reader.wait(JOIN_S)
        return real_packaged(name)

    def read(source):
        writer_started.set()
        return real_read(source)

    monkeypatch.setattr(datastore, "packaged", packaged)
    monkeypatch.setattr(overrides, "_read", read)
    errors: list[BaseException] = []

    def guarded(fn):
        def run():
            try:
                fn()
            except BaseException as exc:  # noqa: BLE001 - reported by the main thread
                errors.append(exc)

        return run

    reader = threading.Thread(target=guarded(lambda: normalize_os("Windows 11 Pro")))
    writer = threading.Thread(target=guarded(lambda: load_overrides(_layer(B, "99H9"))))
    reader_thread.append(reader)
    reader.start()
    assert reader_building.wait(JOIN_S)
    writer.start()
    assert writer_started.wait(JOIN_S)
    # Give the writer the chance to finish while the reader is mid-build (it did, before #96; now it
    # waits for the reader's build). The assertions below hold either way.
    writer.join(0.2)
    release_reader.set()
    for t in (reader, writer):
        t.join(JOIN_S)
        assert not t.is_alive()
    assert not errors
    assert normalize_os(NEW_BUILD).kernel_version == "99H9"


def test_first_use_from_many_threads_builds_once(monkeypatch):
    serial = [normalize_os(t) for t in TEXTS]
    datastore.reset()
    builds = []
    real_build = datastore.build_tables

    def build_tables(data):
        builds.append(1)
        return real_build(data)

    monkeypatch.setattr(datastore, "build_tables", build_tables)
    barrier = threading.Barrier(THREADS)

    def work(i: int):
        barrier.wait(JOIN_S)
        return [normalize_os(t) for t in TEXTS[i % len(TEXTS) :] + TEXTS[: i % len(TEXTS)]]

    with ThreadPoolExecutor(THREADS) as pool:
        results = list(pool.map(work, range(THREADS)))
    assert len(builds) == 1
    for i, got in enumerate(results):
        k = i % len(TEXTS)
        assert got == serial[k:] + serial[:k]


def test_concurrent_loads_all_apply():
    barrier = threading.Barrier(THREADS)
    channels = [f"9{i}H1" for i in range(THREADS)]

    def load(i: int) -> None:
        barrier.wait(JOIN_S)
        load_overrides(_layer(B + 10 * i, channels[i]))

    with ThreadPoolExecutor(THREADS) as pool:
        list(pool.map(load, range(THREADS)))
    assert len(overrides.active_layers()) == THREADS
    for i in range(THREADS):
        assert normalize_os(f"Windows NT 10.0 build {B + 10 * i}").kernel_version == channels[i]


def test_readers_during_loads_clears_and_rejected_layers():
    """Readers running through updates see valid data; after the last update, its data."""
    serial = {t: normalize_os(t) for t in TEXTS if t != NEW_BUILD}
    unloaded = normalize_os(NEW_BUILD).kernel_version  # the packaged data's answer
    stop = threading.Event()
    readers_n = 4  # with the GIL, more busy readers mostly starve the writer
    barrier = threading.Barrier(readers_n + 1)
    errors: list[BaseException] = []

    def read() -> None:
        barrier.wait(JOIN_S)
        try:
            while not stop.is_set():
                for t, expected in serial.items():
                    assert normalize_os(t) == expected
                assert normalize_os(NEW_BUILD).kernel_version in {"99H9", "99H8", unloaded}
        except BaseException as exc:  # noqa: BLE001 - reported by the main thread
            errors.append(exc)

    readers = [threading.Thread(target=read) for _ in range(readers_n)]
    for t in readers:
        t.start()
    barrier.wait(JOIN_S)
    try:
        for _ in range(3):
            load_overrides(_layer(B, "99H9"))
            with pytest.raises(ValueError, match="missing required field"):
                load_overrides({"windows": {"client_builds": [{"start": B + 1}]}})
            load_overrides({"windows": {"client_builds": [{"start": B, "channel": "99H8"}]}})
            clear_overrides()
        load_overrides(_layer(B, "99H9"))
    finally:
        stop.set()
        for t in readers:
            t.join(JOIN_S)
            assert not t.is_alive()
    assert not errors
    assert normalize_os(NEW_BUILD).kernel_version == "99H9"
    assert len(overrides.active_layers()) == 1


def test_multi_file_layer_is_published_together():
    layer = {
        **_layer(B, "99H9"),
        "apple": {"macos": [{"darwin": 23, "codename": "Concurrent"}]},
    }
    barrier = threading.Barrier(2)
    seen: list[tuple[str | None, str | None]] = []

    def read() -> None:
        barrier.wait(JOIN_S)
        for _ in range(200):
            t = datastore.tables()  # one lookup: both files from the same snapshot
            win = next((c for s, _e, _p, c in t.windows_client_builds if s == B), None)
            seen.append((win, t.macos_darwin[23][2]))

    reader = threading.Thread(target=read)
    reader.start()
    barrier.wait(JOIN_S)
    load_overrides(layer)
    reader.join(JOIN_S)
    assert not reader.is_alive()
    assert set(seen) <= {(None, "Sonoma"), ("99H9", "Concurrent")}


def test_environment_layer_first_use_from_many_threads(tmp_path, monkeypatch):
    path = tmp_path / "env.toml"
    path.write_text(f'[[windows.client_builds]]\nstart = {B}\nproduct = "Windows 11"\nchannel = "99H7"\n', "utf-8")
    monkeypatch.setenv(ENV_VAR, str(path))
    monkeypatch.setattr(overrides, "_env_cache", None)
    datastore.reset()
    barrier = threading.Barrier(THREADS)

    def work(_i: int) -> str | None:
        barrier.wait(JOIN_S)
        return normalize_os(NEW_BUILD).kernel_version

    with ThreadPoolExecutor(THREADS) as pool:
        assert set(pool.map(work, range(THREADS))) == {"99H7"}
