#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Runs the bench's tests against the running Mac bench app.

    python3 run_tests.py                 every test, once
    python3 run_tests.py -k modifier     the tests whose name has "modifier"
    python3 run_tests.py --repeat 3      the gate of R5: three clean runs in a row
    python3 run_tests.py --list
    python3 run_tests.py --part 2/6      the second of six even slices (short bench turns)
    python3 run_tests.py --only names    the tests named in a file, one a line

A test is a function `test_*(b)` in `tests/test_*.py`; `b` is a `bench.Bench`. Each test starts
from Blender's factory file in Touch (`b.reset()`), unless the function has `keep_state = True`.
A failed test leaves a picture and the view list in ~/Developer/sharit_bench/results/<test>/
(a worker's run: results/<who>/<test>/, so sessions do not write over each other's evidence).
An error that is not one of a test's own checks (a mistake in a test or in the bench's code)
fails that test and leaves its traceback there; a launch macOS refuses is tried again once and
then costs that one test as "BENCH". Neither ends the run.
A test for a fault that is known and not fixed yet carries `test_x.open_fault = "<what>"`: it is
run, listed as "open", and does not fail the run; once it passes it fails the run as "FIXED" until
the mark is taken off (so a fix always ends with the test counting).
An app crash fails the test, is reported as a crash, and the app is started again.
While the bench is out of sight (its window on no shown desktop, minimized, the screen locked:
its scene in the background) the runner waits before the next test, up to 4 h, and says so
("WAITING: ..."); a test voided by it ("BENCH") runs again at the end, after the wait (up to
three times).
An app that is still running but no longer answers after a failed test is frozen: its threads are
sampled into the test's results folder (hang_sample.txt), the test is reported as "HANG", and
the app is killed, so the next test starts a fresh one (a freeze costs one test, not the rest).
"""

import argparse
import glob
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bench  # noqa: E402
import layout_check  # noqa: E402


def discover(pattern):
    tests = []
    for path in sorted(glob.glob(os.path.join(HERE, "tests", "test_*.py"))):
        name = os.path.basename(path)[:-3]
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for attr in sorted(dir(module)):
            if attr.startswith("test_") and callable(getattr(module, attr)):
                full = "%s.%s" % (name[5:], attr[5:])
                if pattern is None or pattern in full:
                    tests.append((full, getattr(module, attr)))
    return tests


def keep_evidence(b, name):
    out = os.path.join(bench.RESULTS_DIR, name)
    os.makedirs(out, exist_ok=True)
    try:
        os.replace(b.shot("_fail"), os.path.join(out, "screen.png"))
    except Exception:
        pass
    try:
        with open(os.path.join(out, "views.json"), "w") as f:
            json.dump(b.views(), f)
    except Exception:
        pass
    return out


def keep_crash_evidence(b, name):
    """After the app went away: what is known of its end (`Bench.crash_evidence`), printed in a
    line under the CRASH. Never raises: the run goes on."""
    out = os.path.join(bench.RESULTS_DIR, name)
    try:
        summary = b.crash_evidence(out)
    except Exception as e:
        summary = "no evidence kept: %s: %s" % (type(e).__name__, e)
    print("       end: %s" % summary, flush=True)
    print("       evidence: %s" % out, flush=True)


def frozen(b, name):
    """After a test that did not pass. True when the app is running and does not answer: its
    threads are sampled (what it is stuck in) and it is killed, so the next test gets a new app."""
    if not b.alive():
        return False
    try:
        if b.py("result = 1", timeout=15.0) == 1:
            return False
    except (bench.BenchError, bench.AppCrashed):
        pass
    if not b.alive():
        return False
    out = os.path.join(bench.RESULTS_DIR, name)
    os.makedirs(out, exist_ok=True)
    sample = os.path.join(out, "hang_sample.txt")
    pids = subprocess.run(["pgrep", "-f", bench.PROCESS_MATCH], capture_output=True, text=True).stdout.split()
    if pids:
        try:
            subprocess.run(["sample", pids[0], "3", "-file", sample], capture_output=True, timeout=120)
        except Exception:
            pass
    b.quit()
    if b.alive():
        subprocess.run(["pkill", "-9", "-f", bench.PROCESS_MATCH])
        time.sleep(1.0)
    print("HANG   %-52s the app stopped answering; it was sampled and killed" % name, flush=True)
    print("       sample: %s" % sample, flush=True)
    return True


# The layout check's findings of this run, by test (F5): written to
# `<results>/layout_run.json` at the end, for `tools/sharit/checks/check_layout.py`.
LAYOUT = {}


# -=S=- (usd, 12-22, the master's word) The bench waits while it is out of sight. The user works
# on this Mac: an app of theirs full screen, another desktop shown or the screen locked puts the
# bench windows out of sight, their scenes in the background, and UIKit then holds back sheets
# and pauses the Metal view, so every test run then is void (or worse, read as a FAIL). Before
# each test (and before a void's re-run) the runner waits until the bench is back in sight,
# looking every SIGHT_POLL seconds, for up to SIGHT_CEILING; then it goes on as before.
SIGHT_POLL = 10.0
SIGHT_CEILING = 4 * 3600.0
# A test voided out of sight runs again at the end, after the wait, up to this many times (the
# window may come and go: 12-22, back in sight at 12:31:14 and out again at 12:31:37).
SIGHT_RERUNS = 3


def out_of_sight(b):
    """Why the bench can't run a test now, or None: the Mac's screen locked, or the app (when it
    runs) in the background. Not knowing counts as in sight (the test then says)."""
    if b.screen_locked():
        return "the Mac's screen is locked"
    if b.alive() and b.in_background():
        return "the bench is out of sight"
    return None


def _span(seconds):
    return "%d min" % round(seconds / 60.0) if seconds >= 90 else "%d s" % round(seconds)


def wait_in_sight(b, poll=None, ceiling=None):
    """Waits while #out_of_sight says why; says so once when it starts and once when it ends.
    Returns the seconds waited (0 when the bench was in sight)."""
    poll = SIGHT_POLL if poll is None else poll
    ceiling = SIGHT_CEILING if ceiling is None else ceiling
    why = out_of_sight(b)
    if not why:
        return 0.0
    since = time.time()
    print("WAITING: %s since %s (looked at every %d s, for up to %s)" % (
        why, time.strftime("%H:%M:%S"), poll, _span(ceiling)), flush=True)
    # -=S=- (usd, 12-23) Said in the bench's lock too, so a session queued behind this one does not
    # count these minutes toward its own hour (bench_test.sh).
    marker = _waiting_marker()
    _write_marker(marker, "%s since %s, for up to %s" % (
        why, time.strftime("%H:%M:%S"), _span(ceiling)))
    try:
        while time.time() - since < ceiling:
            time.sleep(poll)
            if not out_of_sight(b):
                print("WAITING: back in sight %s, waited %s" % (
                    time.strftime("%H:%M:%S"), _span(time.time() - since)), flush=True)
                return time.time() - since
        print("WAITING: still out of sight after %s: going on (its tests may be void)" % (
            _span(ceiling)), flush=True)
        return time.time() - since
    finally:
        _write_marker(marker, None)


def _waiting_marker():
    """`<lock>/waiting` while this run waits out of sight (bench_test.sh exports the lock's
    folder as SHARIT_BENCH_LOCK); None when run without bench_test.sh."""
    lock = os.environ.get("SHARIT_BENCH_LOCK")
    return os.path.join(lock, "waiting") if lock and os.path.isdir(lock) else None


def _write_marker(path, text):
    if path is None:
        return
    try:
        if text is None:
            os.remove(path)
        else:
            with open(path, "w") as f:
                f.write(text + "\n")
    except OSError:
        pass


def _void_for_sight(text):
    """A void that the bench's being out of sight explains (re-run once after #wait_in_sight)."""
    return "in the background" in text or "screen was locked" in text


def popups_refused(b, name):
    """-=S=- (usd, 12-25) The popups the native layer left to Blender in Touch since the last
    call, as the app names them (`dev_bench_popup_refused`): said, never failed. A test that
    opens one on purpose is named too."""
    path = os.path.join(b.run, "sharit_popups_refused.txt")
    try:
        with open(path) as f:
            lines = f.read().splitlines()
        os.remove(path)
    except OSError:
        return
    for line in dict.fromkeys(lines):
        print("bench: left to Blender in %s: %s" % (name, line), flush=True)


def run_once(b, tests, verbose):
    failed = []
    queue = list(tests)
    again = {}  # (Voided out of sight: run again, after the wait, up to SIGHT_RERUNS times.)

    def run_again(name, fn):
        if again.get(name, 0) >= SIGHT_RERUNS:
            return False
        again[name] = again.get(name, 0) + 1
        queue.append((name, fn))
        print("       (run again at the end, when the bench is in sight: %d of %d)" % (
            again[name], SIGHT_RERUNS), flush=True)
        return True

    i, name = 0, "what ran before"
    while i < len(queue):
        popups_refused(b, name)
        name, fn = queue[i]
        i += 1
        if name in again:
            failed[:] = [f for f in failed if f[0] != name]
        wait_in_sight(b)
        started = time.time()
        try:
            b.launch()
            if wait_in_sight(b):
                started = time.time()
            if not getattr(fn, "keep_state", False):
                b.reset(getattr(fn, "style", "TOUCH"))
            open_fault = getattr(fn, "open_fault", None)
            if open_fault:
                try:
                    fn(b)
                except (AssertionError, bench.ScriptError):
                    print("open   %-52s %s" % (name, open_fault), flush=True)
                    continue
                except bench.AppCrashed:
                    # (A known fault that ends the app: still open; the next test starts a new app.)
                    print("open   %-52s %s (the app crashed)" % (name, open_fault), flush=True)
                    keep_crash_evidence(b, name)
                    continue
                except bench.BenchError as e:
                    # An open fault may not freeze the app unseen.
                    print("BENCH  %-52s %s" % (name, e), flush=True)
                    failed.append((name, "hang" if frozen(b, name) else "bench"))
                    continue
                print("FIXED  %-52s it passes now: take its open_fault mark off" % name, flush=True)
                failed.append((name, "fixed"))
                continue
            fn(b)
            if not b.alive():
                raise bench.AppCrashed("the app went away at the end of the test")
            print("pass   %-52s %5.1f s" % (name, time.time() - started), flush=True)
            # F5 (editors, 12-06): the screen the test left, checked for overlapping controls,
            # small targets and cut text; reported, never failed (`layout_check.py`).
            LAYOUT[name] = layout_check.after_test(b, name, bench.RESULTS_DIR)
        except bench.AppCrashed as e:
            print("CRASH  %-52s %s" % (name, e), flush=True)
            keep_crash_evidence(b, name)
            failed.append((name, "crash"))
        except (AssertionError, bench.ScriptError) as e:
            where = keep_evidence(b, name)
            said = str(e).strip().splitlines()
            if said:
                said = said[-1]
            else:
                # A bare `assert`: the line that failed says it.
                frame = traceback.extract_tb(e.__traceback__)[-1]
                said = "line %d: %s" % (frame.lineno, frame.line)
            alive = b.alive()
            if alive and b.screen_locked():
                # (The Mac, not SHARiT: its screen locked, every scene in the background.)
                print("BENCH  %-52s the Mac's screen was locked: void, run it again when it is "
                      "unlocked; evidence: %s" % (name, where), flush=True)
                print("       the test said: %s" % said[:220], flush=True)
                failed.append((name, "bench"))
                run_again(name, fn)
                continue
            background = b.in_background() if alive else False
            if background:
                # (The Mac, not SHARiT: the window out of sight, e.g. under another bench's.)
                # What the test said is printed too: a void that hides a real fault is found by
                # its words (12-03, a whole build's failures read as void).
                print("BENCH  %-52s the app was in the background (its window out of sight): "
                      "void, run it again; evidence: %s" % (name, where), flush=True)
                print("       the test said: %s" % said[:220], flush=True)
                if verbose:
                    traceback.print_exc()
                failed.append((name, "bench"))
                run_again(name, fn)
                continue
            print("FAIL   %-52s %s" % (name, said[:220]), flush=True)
            if verbose:
                traceback.print_exc()
            print("       evidence: %s" % where, flush=True)
            if background is None:
                print("       (whether the app was in the background is unknown: the bench "
                      "couldn't ask it)", flush=True)
            failed.append((name, "hang" if frozen(b, name) else "fail"))
        except bench.BenchError as e:
            print("BENCH  %-52s %s" % (name, e), flush=True)
            # (Its reason in the evidence folder too: a filtered output cuts the line, 12-06.)
            out = os.path.join(bench.RESULTS_DIR, name)
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, "bench_error.txt"), "w") as f:
                f.write("%s\n" % e)
            hung = frozen(b, name)
            failed.append((name, "hang" if hung else "bench"))
            if not hung and (_void_for_sight(str(e)) or out_of_sight(b)):
                run_again(name, fn)
        except Exception as e:
            # Anything else (a mistake in a test or in the bench's own code): that test fails and
            # says why; the run goes on to its total. (It used to end the whole run with a
            # traceback and no total, which a filtered output then hid.)
            out = os.path.join(bench.RESULTS_DIR, name)
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, "traceback.txt"), "w") as f:
                traceback.print_exc(file=f)
            print("FAIL   %-52s an error outside the test's own checks: %s: %s" % (
                name, type(e).__name__, str(e).strip().splitlines()[-1][:160] if str(e).strip() else ""),
                flush=True)
            print("       traceback: %s" % os.path.join(out, "traceback.txt"), flush=True)
            failed.append((name, "hang" if frozen(b, name) else "fail"))
    popups_refused(b, name)
    return failed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-k", dest="pattern")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--part", help="i/n: the i-th of n even slices of the (sorted) tests, "
                        "so a long set runs in several short bench turns")
    parser.add_argument("--only", help="a file of test names, one a line: just those tests "
                        "(the ones a run lost to the Mac's sleep, run again)")
    parser.add_argument("-v", dest="verbose", action="store_true")
    args = parser.parse_args()
    tests = discover(args.pattern)
    if args.only:
        with open(args.only) as f:
            wanted = set(line.strip() for line in f if line.strip())
        tests = [t for t in tests if t[0] in wanted]
    else:
        # -=S=- (sculpt, 12-25) Long repeats run only when a list names them.
        tests = [t for t in tests if not getattr(t[1], "only_named", False)]
    if args.part:
        i, n = (int(v) for v in args.part.split("/"))
        size = -(-len(tests) // n)
        tests = tests[(i - 1) * size:i * size]
    if args.list:
        for name, _ in tests:
            print(name)
        return 0
    if not tests:
        print("no tests match")
        return 2
    b = bench.Bench()
    worst = 0
    for turn in range(args.repeat):
        if args.repeat > 1:
            print("--- run %d of %d" % (turn + 1, args.repeat), flush=True)
        failed = run_once(b, tests, args.verbose)
        print("%d of %d passed" % (len(tests) - len(failed), len(tests)), flush=True)
        if LAYOUT:
            total = sum(len(v) for v in LAYOUT.values())
            # Merged into what earlier runs wrote, test by test (a set run in parts, `--part`, adds
            # up; delete the file to start a count afresh).
            path = os.path.join(bench.RESULTS_DIR, "layout_run.json")
            try:
                with open(path) as f:
                    merged = json.load(f)
            except (OSError, ValueError):
                merged = {}
            merged.update({k: [list(x) for x in v] for k, v in LAYOUT.items()})
            with open(path, "w") as f:
                json.dump(merged, f, indent=1, sort_keys=True)
            # -=S=- (interface, 12-25) When each result was made, beside it: one of days ago read
            # as today's app (a marker's rename, native since 12-14, was called Blender's).
            dates_path = os.path.join(bench.RESULTS_DIR, "layout_dates.json")
            try:
                with open(dates_path) as f:
                    dates = json.load(f)
            except (OSError, ValueError):
                dates = {}
            dates.update({k: time.strftime("%Y-%m-%d %H:%M") for k in LAYOUT})
            with open(dates_path, "w") as f:
                json.dump(dates, f, indent=1, sort_keys=True)
            print("layout: %d finding(s) in %d of %d checked test(s) (%s)" % (
                total, sum(1 for v in LAYOUT.values() if v), len(LAYOUT),
                os.path.join(bench.RESULTS_DIR, "layout_run.json")), flush=True)
        if failed:
            worst = 1
    return worst


if __name__ == "__main__":
    sys.exit(main())
