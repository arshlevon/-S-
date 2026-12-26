"""-=S=- (interface, 12-23, A8) What a tap brings up is whole at once: popovers, menus, the puck.

The user, of the panes: "I want them all to be pretty snappy." usd's audit of 12-23 (from the
finger's lift): the kit's popovers and menus showed a first frame at 30 to 130 ms and were whole
at 280 to 380, the rest being the grow-in's 0.35 s spring; the puck's keys 276. The grow-in is
now the same spring in 0.12 s (`SKTheme animateArrival:`). The master's bar: whole under 200 ms
from the lift. A popover's rows are made while the finger is still down (`sk_prepares:`).

Timed by the app (`sharit_pane_watch_request`), as test_panes_open_at_once. A tap's lift is 70 ms
after its touch; a hold popover counts from the hold's own recognition, 0.5 s after the touch.
"""
import time

import test_header_hold as hh
import test_panes_open_at_once as pao
import test_puck_stick as ps

LIFT_MS, HOLD_MS = 70.0, 500.0
BAR_MS = 200.0
HOLDS = (("Snapping", "Snap", "VIEW3D_PT_snapping"),
         ("Gizmos", "Show Gizmo", "VIEW3D_PT_gizmo_display"),
         ("Overlays", "Show Overlays", "VIEW3D_PT_overlay"),
         ("Shading", "Viewport Shading", "VIEW3D_PT_shading"))


def _gone(b):
    for _ in range(3):
        if not b.find(cls="SKMenuPopover") and not b.find(cls="SKPopoverContainer"):
            return
        b.tap(b.view3d_point(0.5, 0.88), settle=0.6)
    b.wait_until(lambda: not b.find(cls="SKPopoverContainer"), timeout=5.0, what="popups gone")


def _timed(b, watch, act, start_ms):
    assert pao._ask(b, "arm " + watch) == ["armed"]
    act()
    time.sleep(1.2)
    got = dict(w.split("=", 1) for w in pao._ask(b, "result") if "=" in w)
    t = {k: float(v) for k, v in got.items()}
    assert t["tap"] >= 0 and t["full"] >= 0, "%s: never shown whole (%r)" % (watch, t)
    assert t["first"] > t["tap"] + 1.0, "%s: shown already when tapped (%r)" % (watch, t)
    return {"first_after_tap": t["first"] - t["tap"] - start_ms,
            "full_after_tap": t["full"] - t["tap"] - start_ms}


def _hold_to_the_bar(b, label, times):
    pao._record(b, label, times)
    slow = {n: round(t["full_after_tap"]) for n, t in times.items()
            if t["full_after_tap"] > BAR_MS}
    assert not slow, "whole too late after the lift, ms: %r (all: %r)" % (slow, times)


def test_menus_are_whole_under_200_ms(b):
    b.reset()
    times = {}
    menus = min(b.find(text="Menus", cls="SKButton"), key=lambda v: v.frame[1])
    for name, view in (("Menus", menus), ("Mode", b.one(text="Mode", cls="SKButton")),
                       ("Add", b.one(text="View, Select, Add, Object", cls="SKButton"))):
        times[name] = _timed(b, "class:SKMenuPopover", lambda v=view: b.tap(v, settle=0.0), LIFT_MS)
        _gone(b)
    _hold_to_the_bar(b, "menus", times)


def test_popovers_are_whole_under_200_ms(b):
    b.reset()
    times = {}
    for name, button, section in HOLDS:
        view = hh._button(b, button)
        times[name] = _timed(b, "view:" + section,
                             lambda v=view: b.long_press(v, ms=800, settle=0.0), HOLD_MS)
        _gone(b)
    eye = b.one(text="Selectability & Visibility", cls="SKButton")
    times["Visibility"] = _timed(b, "class:SKPopoverContainer", lambda: b.tap(eye, settle=0.0),
                                 LIFT_MS)
    _gone(b)
    _hold_to_the_bar(b, "popovers", times)


def test_the_pucks_keys_are_whole_under_200_ms(b):
    b.reset()

    def middle():
        r = ps._controls(b)["group"]
        return (r[0] + r[2] / 2.0, r[1] + r[3] / 2.0)
    state = ps._controls(b)
    assert not state.get("hidden"), "the puck is hidden: %r" % state
    ps._controls(b, "collapse")
    b.wait_until(lambda: ps._controls(b).get("collapsed"), timeout=5.0, what="the puck closed")
    time.sleep(0.8)  # (Its keys' fade.)
    at = middle()
    try:
        _hold_to_the_bar(b, "puck", {"puck": _timed(b, "class:SKPuckStick",
                                                    lambda: b.tap(at, settle=0.0), LIFT_MS)})
    finally:
        ps._controls(b, "collapse")
