import threading

from elegance_common.worker import Step, run_forever


def test_steps_run_and_a_failing_step_does_not_stop_the_others(tmp_path):
    stop = threading.Event()
    calls = {"ok": 0}

    def ok():
        calls["ok"] += 1
        if calls["ok"] >= 3:
            stop.set()

    def boom():
        raise RuntimeError("downstream is down")

    beat = tmp_path / "heartbeat"
    run_forever([Step("boom", boom, every_s=0), Step("ok", ok, every_s=0)], stop=stop, tick_s=0.01, heartbeat=beat)

    assert calls["ok"] == 3
    assert beat.exists()
