"""-=S=- (interface, 12-23, rule 22b) Every side pane closes at once, as it opens.

The user, on iPad build O: "the N panel does pop out immediately, but when you try to close it, if
you press N again, there's a big lag before it closes. It doesn't close immediately. All the other
ones do fine." The N Panel follows Blender's own switch, and Blender fades a region out before it
says it is hidden: 0.22 s, then up to 0.2 s more for the layout's next refresh.
test_panes_open_at_once timed only the opening.

Timed by the app (`sharit_pane_watch_request`, `gone:`): from the tap or the key press to the first
frame with nothing of the pane left. The bar is the opening's, 200 ms from the finger's lift (70 ms
after its touch), or from the key's press.
"""
import time

import test_panes_open_at_once as pao

LIFT_MS, BAR_MS = 70.0, 200.0
NPANEL = [p for p in pao.PANES if p[0] == "N Panel"][0]


def _times(b, what, act, start_ms):
    assert pao._ask(b, "arm " + what) == ["armed"]
    act()
    time.sleep(1.5)
    got = dict(w.split("=", 1) for w in pao._ask(b, "result") if "=" in w)
    t = {k: float(v) for k, v in got.items()}
    assert t["tap"] >= 0 and t["full"] >= 0, "%s: not seen to finish (%r)" % (what, t)
    assert t["first"] > t["tap"] + 1.0, "%s: so already before the tap (%r)" % (what, t)
    return {"first_after_tap": t["first"] - t["tap"] - start_ms,
            "full_after_tap": t["full"] - t["tap"] - start_ms}


def _held(b, label, times):
    pao._record(b, label, times)
    slow = {n: round(t["full_after_tap"]) for n, t in times.items() if t["full_after_tap"] > BAR_MS}
    assert not slow, "gone later than %.0f ms: %r (all: %r)" % (BAR_MS, slow, times)


def test_every_side_pane_closes_as_fast_as_it_opens(b):
    b.reset()
    pao._close_all(b)
    times = {}
    try:
        for name, how, what in pao.PANES:
            for i in range(2):
                b.tap(pao._toggle(b, how), settle=1.2)
                assert pao._lit(b, how), "%s did not open" % name
                view = pao._toggle(b, how)
                times["%s %d" % (name, i)] = _times(b, "gone:" + what,
                                                    lambda: b.tap(view, settle=0.0), LIFT_MS)
        _held(b, "panes close", times)
    finally:
        pao._close_all(b)


def test_the_n_key_opens_and_closes_the_n_panel_at_once(b):
    b.reset()
    pao._close_all(b)
    b.tap(b.view3d_point(0.4, 0.8), settle=0.6)  # (The 3D view has the keyboard.)
    _name, how, what = NPANEL
    times = {}
    try:
        for i in range(2):
            times["N opens %d" % i] = _times(b, what, lambda: b.key("n", settle=0.0), 0.0)
            assert pao._lit(b, how), "the icon is off with the pane open"
            times["N closes %d" % i] = _times(b, "gone:" + what,
                                              lambda: b.key("n", settle=0.0), 0.0)
            assert not pao._lit(b, how), "the icon is lit with the pane closed"
        _held(b, "the N key", times)
    finally:
        pao._close_all(b)
