"""-=S=- (usd, 12-24, A47) What a mouse's or trackpad's pointer does over our own controls.

Apple's "Pointing devices": highlight for controls grouped in a glass bar, lift for a glass control
standing alone or a small filled one, hover (a tint) for large ones, the text cursor over text
fields; nothing over what the pointer works on (a curve, a color wheel) or over plain text.

The bench can't make UIKit's own hover, so the app's `sharit_pointer_kinds_request` asks every
control shown for its style, as UIKit does, and says the effect it gave. How the effect looks, and
that UIKit asks, is the hand test's.
"""

import json
import os
import time

import test_header_hold as hold

HIGHLIGHT, LIFT, HOVER = ("UIPointer%sEffect" % n for n in ("Highlight", "Lift", "Hover"))
BEAM, NONE = "beam", ""

# What each kind may answer (more than one where it depends on where the control sits).
KINDS = {
    "SKTabButton": {HIGHLIGHT},
    "SKSegmentedControl": {HIGHLIGHT},
    "SKMenuBarItem": {HIGHLIGHT},
    "SKNumberField": {HOVER},
    "SKSectionHeader": {HOVER},
    "SKPreviewTile": {HOVER},
    "SKSwitch": {HOVER, LIFT},
    "SKColorSwatch": {HOVER, LIFT},
    "SKPuck": {LIFT},
    "SKPuckShoulder": {LIFT},
    "SKTextField": {BEAM},
    "SKSearchField": {BEAM},
    "SKTextBox": {BEAM},
    "SKLabel": {NONE},
    "SKGrip": {NONE},
    "SKCurveView": {NONE},
    "SKColorWheel": {NONE},
    "SKColorSquare": {NONE},
    "SKColorStrip": {NONE},
    "SKColorRamp": {NONE},
}


def _kinds(b):
    token = b._token()
    out = os.path.join(b.run, "sharit_pointer_kinds.json")
    b._remove(out)
    b._write(os.path.join(b.docs, "sharit_pointer_kinds_request"), "id %s\n" % token)
    b._wait_file(out, 10.0, "the controls' pointer styles")
    with open(out) as f:
        got = json.load(f)
    assert got["token"] == token, got["token"]
    return got["views"]


def _panes_open(b):
    b.reset()
    b.py("import ctypes\n"
         "_f = ctypes.CDLL(None).SHARIT_benchDockPane\n"
         "_f.argtypes = [ctypes.c_char_p, ctypes.c_int]\n"
         "for _n in (b'Outliner', b'Properties', b'NPanel'):\n"
         "    _f(_n, 1)\n")
    b.wait_until(lambda: b.find(cls="SKNumberField") and b.find(ident="SHARiTOutlinerSearch"),
                 timeout=20.0, what="the panes' controls")
    time.sleep(0.5)


def test_each_control_shown_gives_the_effect_of_its_kind(b):
    _panes_open(b)
    views = _kinds(b)
    assert len(views) > 40, len(views)
    wrong = ["%s %r: %r" % (v["c"], v["l"], v["e"]) for v in views
             if v["e"] == "raised" or v["n"] > 1 or
             (v["on"] and v["c"] in KINDS and v["e"] not in KINDS[v["c"]])]
    assert not wrong, wrong
    seen = {v["c"] for v in views}
    assert {"SKNumberField", "SKTabButton", "SKSectionHeader", "SKLabel"} <= seen, sorted(seen)


def test_a_bars_button_highlights_in_its_own_shape(b):
    """The top bar's and the tool column's buttons: a highlight, as large as the glass that lights
    up under a press and with its corners, inside the button."""
    _panes_open(b)
    buttons = [v for v in _kinds(b) if v["c"] in ("SKButton", "SKToggleButton") and v["on"] and
               max(v["b"][2:]) <= 60.0 and v["e"] == HIGHLIGHT]
    assert len(buttons) >= 8, [(v["c"], v["l"], v["e"], v["b"]) for v in buttons]
    for v in buttons:
        x, y, w, h = v["p"]
        assert w > 0 and h > 0 and w <= v["b"][2] + 0.5 and h <= v["b"][3] + 0.5, v
        assert 4.0 <= v["cr"] <= max(w, h), v


def test_filled_toggles_that_stand_edge_to_edge_do_not_grow(b):
    """The axis locks of Location, Rotation and Scale: a tint, no lift over the neighbours."""
    _panes_open(b)
    locks = [v for v in _kinds(b) if v["c"] == "SKToggleButton" and v["l"] in ("X", "Y", "Z")]
    assert len(locks) >= 3 and {v["e"] for v in locks} == {HOVER}, [(v["l"], v["e"]) for v in locks]


def test_a_segment_has_its_own_effect_not_the_whole_row(b):
    b.reset()
    hold.open_options(b, "Gizmos")  # (Its Puck Style: Classic and Slim.)
    b.wait_for(cls="SKSegmentedControl", timeout=10.0)
    rows = [v for v in _kinds(b) if v["c"] == "SKSegmentedControl"]
    assert rows, "no segmented control is shown"
    for v in rows:
        assert v["r"][2] < v["b"][2] * 0.75, "the effect takes the whole row: %r" % v


def test_the_outliners_plain_buttons_have_an_effect(b):
    _panes_open(b)
    views = {v["l"]: v for v in _kinds(b) if v["c"] == "SKPointerButton"}
    for name in ("Search Outliner", "Display Mode", "Filter"):
        got = views.get(name)
        assert got and got["n"] == 1 and got["e"] not in ("", "raised"), (name, got, list(views))


def test_the_puck_lifts(b):
    b.reset()
    b.py("bpy.context.preferences.view.show_touch_puck = True")
    b._write(os.path.join(b.docs, "touch_puck_request"), "pointer|show")
    b.wait_until(lambda: b.find(cls="SKPuck"), timeout=10.0, what="the puck")
    puck = [v for v in _kinds(b) if v["c"] == "SKPuck"]
    assert puck and puck[0]["e"] == LIFT, puck
