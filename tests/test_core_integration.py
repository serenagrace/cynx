from cynthia.utils.drive import Drive

from cynx.nxbt import NXBTDaemon


def test_watchdog_timeout_never_drops_below_default(tmp_path):
    drive = Drive(tmp_path)
    stamps = [f"00:00:{i:02d}" for i in range(20)]
    with drive.open("fast.csv", "w") as f:
        f.writelines(f"2026-01-01 {t}.0,Game,500\n" for t in stamps)
    assert NXBTDaemon.watchdog_timeout(drive, "fast.csv") == 600.0


def test_ternary_waits_out_stale_cv_data(monkeypatch):
    import asyncio
    import time
    from types import SimpleNamespace

    from cynx.macros import Ternary

    monkeypatch.setattr(Ternary, "CV_WAIT_TIMEOUT", 0.5)
    uns = SimpleNamespace(cv_frame_time=time.time() - 60, scene_matched=False)
    try:
        asyncio.run(Ternary("a", "b", "c")._evaluate(uns=uns))
    except TimeoutError:
        pass
    else:
        raise AssertionError("stale CV data must not yield a false result")

    uns.cv_frame_time = time.time() + 100
    assert asyncio.run(Ternary("a", "b", "c")._evaluate(uns=uns)) is False
