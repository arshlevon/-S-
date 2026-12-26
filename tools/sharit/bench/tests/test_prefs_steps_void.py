# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Preferences steps call a sheet refused for a scene in the background a void (BENCH), not a
FAIL (-=S=- usd, 12-22, the master's word). On 12-22 core's paused-view test failed four times on
bench copy 2 with its window out of sight. The app said why in its trace ("the native sheet
refused: the scene is in the background"). But the runner asks whether the app is in the
background only after the test ends, and that test starts the app again in its `finally`, so the
new app, in front, made it a FAIL.

The steps are driven here against a stand-in for the app, so the case needs no window out of
sight: its trace says what the app says, and it shows no sheet."""

import os
import shutil
import tempfile

import bench
import prefs_steps as prefs


class _App:
    """Stand-in for `bench.Bench`: a Preferences button that brings no sheet, a trace the app
    writes to, and the app's own answer to whether it is in the background."""

    def __init__(self, refuses, background):
        self.run = tempfile.mkdtemp(prefix="sharit_prefs_void_")
        self.refuses = refuses
        self.background = background
        self.trace("61881.658 preferences: INTERFACE (native rows)")

    def trace(self, line):
        with open(os.path.join(self.run, "sharit_trace.log"), "a") as f:
            f.write(line + "\n")

    def one(self, **how):
        return {"how": how}

    def find(self, **how):
        return []

    def tap(self, where, **kw):
        if self.refuses:
            self.trace("64054.663 preferences: the native sheet refused: the scene is in the "
                       "background (scenes: 2)")

    def wait_for(self, timeout=5.0, **how):
        found = self.find(**how)
        if found:
            return found[0]
        raise AssertionError("no view for %r after %.1f s" % (how, timeout))

    def in_background(self):
        return self.background

    def done(self):
        shutil.rmtree(self.run, ignore_errors=True)


def _outcome(app, step):
    try:
        step(app)
    except bench.BenchError as e:
        return "void", str(e)
    except AssertionError as e:
        return "fail", str(e)
    finally:
        app.done()
    return "pass", ""


def test_a_sheet_refused_for_a_background_scene_is_a_void(b):
    """The app refused the sheet (its trace says so) and is in front again by the time the step
    gives up: a void, from the trace."""
    kind, said = _outcome(_App(refuses=True, background=False), prefs.open_native)
    assert kind == "void", (kind, said)
    assert "background" in said, said


def test_a_sheet_that_did_not_come_with_the_app_in_the_background_is_a_void(b):
    """No refusal in the trace, but the app is in the background now: a void."""
    kind, said = _outcome(_App(refuses=False, background=True), prefs.open_native)
    assert kind == "void", (kind, said)


def test_a_sheet_that_did_not_come_with_the_app_in_front_is_still_a_fail(b):
    """No refusal and the app in front (or unknown): the step's own failure, as before."""
    for background in (False, None):
        kind, said = _outcome(_App(refuses=False, background=background), prefs.open_native)
        assert kind == "fail", (background, kind, said)
        assert "prefs.sidebar" in said, said


def test_a_sheet_refused_on_its_way_back_is_a_void(b):
    """Blender's window closed, and the sheet coming back was refused (12-22, 11:16 on copy 2): a
    void there, not the next round's FAIL."""
    app = _App(refuses=False, background=False)
    mark = prefs.trace_mark(app)
    app.trace("65559.792 preferences: Blender's window closed, the sheet again")
    app.trace("65559.792 preferences: the native sheet refused: the scene is in the background "
              "(scenes: 2)")
    kind, said = _outcome(app, lambda a: prefs.sheet_back_closed(a, timeout=0.3, mark=mark))
    assert kind == "void", (kind, said)


# (The app is not used: no reset before them.)
for _test in (test_a_sheet_refused_for_a_background_scene_is_a_void,
              test_a_sheet_that_did_not_come_with_the_app_in_the_background_is_a_void,
              test_a_sheet_that_did_not_come_with_the_app_in_front_is_still_a_fail,
              test_a_sheet_refused_on_its_way_back_is_a_void):
    _test.keep_state = True
