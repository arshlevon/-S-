# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The runner waits while the bench is out of sight, and runs a test voided by it again after the
wait (-=S=- usd, 12-22, the master's word). The user works on this Mac: from 12:15 on 12-22 an app
of theirs had the screen, every bench window was on no shown desktop, and tests were lost as
voids or as FAILs, landing after landing.

`run_tests.run_once` is driven here against a stand-in for the app, whose sight comes and goes
as the test scripts it (so no window has to be put out of sight). The real case, the bench's own
window minimized during a run, is `usd_u6/prefs_paused/sight_probe.py` (12-22: 3 of 3)."""

import contextlib
import io
import os
import sys

import bench

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run_tests  # noqa: E402


class _App:
    """Stand-in for `bench.Bench`: in the background for the next `hidden` questions."""

    def __init__(self, hidden=0):
        self.hidden = hidden
        self.asked = 0
        self.launches = 0

    def screen_locked(self):
        return False

    def alive(self):
        return True

    def in_background(self):
        self.asked += 1
        if self.hidden > 0:
            self.hidden -= 1
            return True
        return False

    def launch(self, **kw):
        self.launches += 1

    def reset(self, *a, **kw):
        pass

    def py(self, code, timeout=30.0, window=True):
        return 1

    def views(self, refresh=True, timeout=10.0):
        raise bench.BenchError("a stand-in has no views")


def _run(app, fn):
    """`run_tests.run_once` on one stand-in test, its wait's poll made short. Its lines are kept
    here, not printed: the run's own output must not show a stand-in's results (`integrate.sh`
    reads every "BENCH <name>" line as a test of the run). Returns (failed, what it said)."""
    was = run_tests.SIGHT_POLL, run_tests.SIGHT_CEILING
    run_tests.SIGHT_POLL, run_tests.SIGHT_CEILING = 0.01, 5.0
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            failed = run_tests.run_once(app, [("stand_in.a_test", fn)], False)
    finally:
        run_tests.SIGHT_POLL, run_tests.SIGHT_CEILING = was
    return failed, said.getvalue()


def _wait(app, ceiling):
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        waited = run_tests.wait_in_sight(app, poll=0.01, ceiling=ceiling)
    return waited, said.getvalue()


def test_the_runner_waits_until_the_bench_is_back_in_sight(b):
    app = _App(hidden=4)
    waited, said = _wait(app, 5.0)
    assert waited > 0.0
    assert app.hidden == 0, "it went on while the bench was still out of sight"
    assert "WAITING: the bench is out of sight since " in said, said
    assert "WAITING: back in sight " in said, said
    waited, said = _wait(app, 5.0)
    assert waited == 0.0 and said == "", said


def test_the_wait_gives_up_at_its_ceiling(b):
    app = _App(hidden=10 ** 6)
    waited, said = _wait(app, 0.2)
    assert 0.2 <= waited < 3.0, waited
    assert "still out of sight" in said, said


def test_a_test_voided_out_of_sight_passes_on_its_run_after_the_wait(b):
    app = _App()
    tries = []

    def a_test(_b):
        tries.append(1)
        if len(tries) == 1:
            app.hidden = 3  # (The window goes as the test runs: its sheet refused.)
            raise bench.BenchError("the Preferences sheet did not open: the app's scene was in "
                                   "the background (its window out of sight): void, run it again")

    failed, said = _run(app, a_test)
    assert len(tries) == 2, "run %d times" % len(tries)
    assert failed == [], (failed, said)
    assert "WAITING: back in sight" in said, said
    assert app.hidden == 0, "its run again came before the bench was back in sight"


def test_a_void_out_of_sight_runs_again_three_times_at_most(b):
    app = _App()
    tries = []

    def a_test(_b):
        tries.append(1)
        raise bench.BenchError("the main view was paused at launch: the app's scene was in the "
                               "background (its window out of sight): void, run it again")

    failed, said = _run(app, a_test)
    assert len(tries) == 1 + run_tests.SIGHT_RERUNS, len(tries)
    assert failed == [("stand_in.a_test", "bench")], failed


def test_a_fail_with_the_bench_in_sight_is_not_run_again(b):
    app = _App()
    tries = []

    def a_test(_b):
        tries.append(1)
        raise bench.BenchError("a translocation mount is still there")

    failed, said = _run(app, a_test)
    assert len(tries) == 1, len(tries)
    assert failed == [("stand_in.a_test", "bench")], failed


# (The app is not used: no reset before them.)
for _test in (test_the_runner_waits_until_the_bench_is_back_in_sight,
              test_the_wait_gives_up_at_its_ceiling,
              test_a_test_voided_out_of_sight_passes_on_its_run_after_the_wait,
              test_a_void_out_of_sight_runs_again_three_times_at_most,
              test_a_fail_with_the_bench_in_sight_is_not_run_again):
    _test.keep_state = True


def test_the_wait_is_said_in_the_bench_lock_while_it_lasts(b):
    """(usd, 12-23) While the runner waits, `<lock>/waiting` says so, for a session queued behind
    it (bench_test.sh pauses its hour); gone again when the wait ends."""
    import tempfile
    lock = tempfile.mkdtemp(prefix="sharit_lock_")
    marker = os.path.join(lock, "waiting")
    seen = []

    class _Seen(_App):
        def in_background(self):
            seen.append(open(marker).read() if os.path.exists(marker) else None)
            return _App.in_background(self)

    was = os.environ.get("SHARIT_BENCH_LOCK")
    os.environ["SHARIT_BENCH_LOCK"] = lock
    try:
        _wait(_Seen(hidden=3), 5.0)
    finally:
        if was is None:
            del os.environ["SHARIT_BENCH_LOCK"]
        else:
            os.environ["SHARIT_BENCH_LOCK"] = was
    said = [s for s in seen if s]
    assert said and said[0].startswith("the bench is out of sight since "), seen
    assert "for up to 5 s" in said[0], said[0]
    assert not os.path.exists(marker), "the marker outlived the wait"


test_the_wait_is_said_in_the_bench_lock_while_it_lasts.keep_state = True
