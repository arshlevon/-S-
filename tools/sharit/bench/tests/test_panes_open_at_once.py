"""-=S=- (interface, 12-23, rule 22) The toolbar's N Panel and Add-ons panes open at once.

The user, on the iPad: the Outliner's, Properties' and the Asset Library's icons show their panes
"pretty quickly", the N Panel and Add-ons "there's a delay and they kind of fade in slowly. I want
them all to be pretty snappy."

The app times each pane from the tap (`sharit_pane_watch_request`): every display frame after the
tap's first touch it reads how much of the pane shows, the N Panel's and Add-ons' glass by its
layers' on-screen opacity, as the Outliner's native host and Properties' first native section
are. `full` is the first frame the pane shows whole. The N Panel and
Add-ons must be whole no later than the Outliner (the quick one; the
master's bar, 12-23) plus three display frames (50 ms at 60 Hz: the refresh runs on the run-loop
turn after Blender's tick, a frame; the tap's frames land either side of a vsync; and a first
open reads its panels on that turn), and show with no fade (first frame whole, within that).
Quick taps (open, close, open; and close, open, close) end in the last tap's state.
"""

import json
import os
import time

import workspace_steps as steps

REQUEST, ANSWER = "sharit_pane_watch_request", "sharit_pane_watch.txt"
NOTE = "panes_open_at_once.jsonl"
MARGIN_MS = 50.0
QUICK = ("Outliner",)  # (-=S=- 12-24, rule 41: the Asset Browser has no pane now.)
HELD = ("N Panel", "Add-ons")
# (name, toggle: an accessibility identifier or the toggle's text, what the app watches)
PANES = (
    ("N Panel", ("ident", steps.NPANEL), "view:" + steps.NPANEL_PANE),
    ("Add-ons", ("ident", steps.ADDONS), "view:" + steps.ADDONS_PANE),
    ("Outliner", ("text", "Outliner"), "view:SHARiTOutlinerIcon"),
    ("Properties", ("text", "Properties"), "view:OBJECT_PT_context_object"),
)


def _ask(b, line):
    return b._answered(REQUEST, ANSWER, [line], "the pane watch")


def _toggle(b, how):
    kind, key = how
    if kind == "ident":
        return b.wait_for(ident=key, timeout=6.0)
    return b.one(text=key, cls="SKToggleButton")


def _lit(b, how):
    return (_toggle(b, how).get("v") or "") == "1"


def _close_all(b):
    for _name, how, _what in PANES:
        if _lit(b, how):
            b.tap(_toggle(b, how), settle=0.8)
    b.wait_until(lambda: not any(_lit(b, how) for _n, how, _w in PANES), timeout=6.0,
                 what="every pane closed")
    time.sleep(0.6)


def _timed(b, name, how, what):
    """One opening: the tap's time and the first and whole frames, ms from the arm."""
    view = _toggle(b, how)
    assert _ask(b, "arm " + what) == ["armed"]
    b.tap(view, settle=0.0)
    time.sleep(3.2)
    words = _ask(b, "result")
    got = dict(w.split("=", 1) for w in words if "=" in w)
    t = {k: float(v) for k, v in got.items()}
    assert t["full"] >= 0, "%s: never shown whole after its tap (%r)" % (name, t)
    t["full_after_tap"] = t["full"] - t["tap"]
    t["first_after_tap"] = t["first"] - t["tap"]
    b.tap(_toggle(b, how), settle=0.8)  # (Closed again for the next.)
    return t


def _round(b):
    _close_all(b)
    out = {}
    for name, how, what in PANES:
        out[name] = _timed(b, name, how, what)
        time.sleep(0.5)
    return out


def _record(b, label, times):
    with open(os.path.join(b.docs, "run", NOTE), "a") as f:
        f.write(json.dumps({"round": label, "times": times}) + "\n")
    print("timing %s: %s" % (label, ", ".join(
        "%s %.0f/%.0f ms" % (n, t["first_after_tap"], t["full_after_tap"])
        for n, t in times.items())))


def _check(times, label):
    others = max(times[n]["full_after_tap"] for n in QUICK)
    for name in HELD:
        t = times[name]
        assert t["full_after_tap"] <= others + MARGIN_MS, (
            "%s, %s: whole %.0f ms after the tap, the others by %.0f ms (all: %r)"
            % (label, name, t["full_after_tap"], others, times))
        assert t["full"] - t["first"] <= MARGIN_MS, (
            "%s, %s: a fade of %.0f ms (first %.0f ms, whole %.0f ms after the tap)"
            % (label, name, t["full"] - t["first"], t["first_after_tap"], t["full_after_tap"]))


def test_the_n_panel_and_add_ons_panes_open_as_fast_as_the_outliner(b):
    """First opens after the start, then a second round: the N Panel and Add-ons whole as soon
    as the Outliner, with no fade. (Properties is timed and reported, not
    held: its panels' build is its own decision, 12-23.)"""
    b.reset()
    first = _round(b)
    _record(b, "first", first)
    later = _round(b)
    _record(b, "later", later)
    _check(first, "first open")
    _check(later, "a later open")


def test_quick_taps_on_an_icon_end_in_the_last_taps_state(b):
    """Open, close, open in quick taps (0.15 s apart): the pane shows and its icon is lit; then
    close, open, close: the pane is gone and the icon off. For the N Panel, Add-ons and
    Properties (whose icon's edit asks the refresh now too)."""
    b.reset()
    _close_all(b)
    for name, how, what in PANES:
        if name not in HELD + ("Properties",):
            continue
        for want in (True, False):
            for _ in range(3):
                b.tap(_toggle(b, how), settle=0.15)
            time.sleep(1.2)
            lit = _lit(b, how)
            ident = what.split(":", 1)[1]
            shown = any(v["vis"][2] > 0 for v in b.find(ident=ident))
            assert lit == want and shown == want, (
                "%s after three quick taps from %s: icon %s, pane %s"
                % (name, "closed" if want else "open", "on" if lit else "off",
                   "shown" if shown else "gone"))
