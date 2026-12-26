# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, A15) The Preferences sheet shows at once.

The user, of the toolbar's panes: "I want them all to be pretty snappy." Presented with UIKit's
animation the sheet showed nothing for about half a second, then all at once: 680-750 ms, at every
open (reports/usd-1223-touch-open-times.md). Timed by the app's pane watch, as
test_panes_open_at_once times the panes: from the tap's first touch to the first frame it shows
whole."""

import time

import prefs_steps as prefs
import test_panes_open_at_once as watch

HOLD_MS = 70.0  # `b.tap`'s touch: the button acts on its lift.
# The goal is 300 ms (264 to 280 measured with the change, 635 to 651 without); the rest is room for
# a busy Mac, so that only the wait's return fails here.
LIMIT_MS = 400.0


def _open_ms(b):
    button = b.one(text="Preferences", cls="SKButton")
    assert watch._ask(b, "arm view:" + prefs.SIDEBAR) == ["armed"]
    b.tap(button, hold_ms=int(HOLD_MS), settle=0.0)
    end = time.time() + 4.0
    while True:
        t = {k: float(v) for k, v in (w.split("=", 1) for w in watch._ask(b, "result") if "=" in w)}
        if t["full"] >= 0.0:
            return t["full"] - t["tap"] - HOLD_MS
        if time.time() > end:
            prefs.void_if_background(b, "the Preferences sheet did not open")
            raise AssertionError("the Preferences sheet never showed whole (%r)" % t)
        time.sleep(0.1)


def test_the_preferences_sheet_shows_at_once(b):
    """The first open after a reset and two later ones; its Done still closes it each time."""
    b.reset()
    took = []
    for _ in range(3):
        took.append(_open_ms(b))
        b.wait_still(b.one(ident=prefs.SIDEBAR))
        prefs.close_native(b)
        time.sleep(0.6)
    print("the Preferences sheet: %s ms after the lift" % ", ".join("%.0f" % t for t in took))
    assert max(took) <= LIMIT_MS, "the sheet took %s ms" % ", ".join("%.0f" % t for t in took)
