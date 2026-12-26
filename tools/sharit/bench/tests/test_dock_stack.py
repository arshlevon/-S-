# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-21, the user's toolbar, piece U6) The dock is a stack of panes.

The user (12-21): the N panel, the add-ons and the data editors become icons in the right-hand
toolbar, and each opens "a little panel ... just as we do for the outliner ... And you can stack
them like you can the outliner and the properties." The master's design (notes/ux-1221-toolbar,
rules 2, 3, 13):
- A pane opens left of the toolbar, in the dock's column.
- Panes stack in the toolbar's order (Outliner, Properties, File Browser, Asset Browser,
  Spreadsheet, N Panel, Add-ons), sharing the column's height.
- A pane is never under 240 pt: when one more would not fit, the pane opened longest ago closes.
- Open panes are kept as the dock's are (a workspace change).

Outliner and Properties are opened by their dock toggles, as a finger does. The N Panel and the
Add-ons are native panes (a place for SHARiT's own views, no Blender editor); until their toolbar
icons are made (interface's part) they are opened through the frame's own entry
(`SHARIT_benchDockPane`, `sharit_screen_frame.cc`), and every pane's place is read from it
(`SHARIT_benchDockSlot`: points from the window's top left)."""

import time

import workspace_steps as steps

GAP = 8.0   # Between two panes (the dock's own gap).
MIN = 240.0

DOCK = ("import ctypes\n"
        "_l = ctypes.CDLL(None)\n"
        "_set = _l.SHARIT_benchDockPane\n"
        "_set.argtypes = [ctypes.c_char_p, ctypes.c_int]\n"
        "_set.restype = ctypes.c_int\n"
        "_slot = _l.SHARIT_benchDockSlot\n"
        "_slot.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_float)]\n"
        "_slot.restype = ctypes.c_int\n")
SET = DOCK + "result = _set(%r.encode(), %d)"
SLOTS = DOCK + ("_out = {}\n"
                "for _n in ('Outliner', 'Properties', 'NPanel', 'Addons'):\n"
                "    _f = (ctypes.c_float * 4)()\n"
                "    if _slot(_n.encode(), _f):\n"
                "        _out[_n] = [round(v, 1) for v in _f]\n"
                "result = _out")
ORDER = ("Outliner", "Properties", "NPanel", "Addons")


def _set(b, name, open_):
    answer = b.py(SET % (name, 1 if open_ else 0))
    _toggles_agree(b)
    return answer


def _toggles_agree(b):
    """The dock toggles show what the frame has (a pane set from the bench reaches its toggle at
    the layout's next refresh; a tap before that would turn it the other way)."""
    def agree():
        for text, name in (("Outliner", "Outliner"), ("Properties", "Properties")):
            if _toggle_value(b, text) != (b.py(SET % (name, -1)) == 1):
                return False
        return True
    b.wait_until(agree, timeout=5.0, what="the dock toggles showing the frame's panes")


def _slots(b):
    """Each open pane's place: [x, y, width, height] in points."""
    return b.py(SLOTS)


def _toggle_value(b, text):
    return b.one(text=text, cls="SKToggleButton").get("v") == "1"


def _open_by_toggle(b, text):
    _toggles_agree(b)
    if not _toggle_value(b, text):
        steps.toggle(b, text)
    b.wait_until(lambda: _toggle_value(b, text), timeout=5.0, what="%s's toggle on" % text)


def _start(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    for name in ORDER:
        _set(b, name, False)
    b.wait_until(lambda: not _slots(b), timeout=5.0, what="the dock empty")


def _close_all(b):
    for name in ORDER:
        _set(b, name, False)


def _column_height(b):
    """The column's whole height: the Outliner alone."""
    _set(b, "Outliner", True)
    b.wait_until(lambda: "Outliner" in _slots(b), timeout=5.0, what="the Outliner's pane")
    height = _slots(b)["Outliner"][3]
    _set(b, "Outliner", False)
    return height


WIDTH = ("import ctypes\n"
         "_f = ctypes.CDLL(None).SHARIT_benchDockWidth\n"
         "_f.argtypes = [ctypes.c_float]\n"
         "_f.restype = ctypes.c_float\n"
         "result = float(_f(%r))")


def _width(b, width_pt):
    """The dock column's width asked (rule 14: the person drags it), as the drag will; the width
    laid out after the frame's clamp."""
    b.py(WIDTH % (float(width_pt),))
    b.wait_until(lambda: abs(b.py(WIDTH % (0.0,)) - b.py(WIDTH % (0.0,))) < 0.5, timeout=3.0,
                 what="the column laid out")
    time.sleep(0.6)
    return b.py(WIDTH % (0.0,))


def _stacked_in_order(slots):
    names = [n for n in ORDER if n in slots]
    for upper, lower in zip(names, names[1:]):
        a, c = slots[upper], slots[lower]
        assert abs(a[0] - c[0]) < 1.0 and abs(a[2] - c[2]) < 1.0, \
            "%s and %s are not in one column: %r %r" % (upper, lower, a, c)
        assert a[1] + a[3] <= c[1] + 0.5, "%s is not above %s: %r %r" % (upper, lower, a, c)
        assert c[1] - (a[1] + a[3]) <= GAP + 2.0, "a gap between %s and %s: %r %r" % (upper, lower, a, c)
    return names


def test_panes_stack_in_the_toolbars_order_sharing_the_column(b):
    _start(b)
    try:
        # Opened out of order: Properties and the N Panel first, the Outliner last.
        _open_by_toggle(b, "Properties")
        _set(b, "NPanel", True)
        _open_by_toggle(b, "Outliner")
        slots = _slots(b)
        assert _stacked_in_order(slots) == ["Outliner", "Properties", "NPanel"], slots
        for name, (_x, _y, _w, h) in slots.items():
            assert h >= MIN - 0.5, "%s is %.0f pt tall" % (name, h)
    finally:
        _close_all(b)


def test_outliner_and_properties_alone_keep_todays_split(b):
    """Today's dock: both open, the Outliner has 35 % of the column, Properties the rest."""
    _start(b)
    try:
        height = _column_height(b)
        _open_by_toggle(b, "Outliner")
        _open_by_toggle(b, "Properties")
        slots = _slots(b)
        assert set(slots) == {"Outliner", "Properties"}, slots
        outliner = slots["Outliner"][3]
        assert abs(outliner - (0.35 * height - GAP / 2.0)) <= 2.0, \
            "the Outliner is %.1f pt of %.1f (today: 35 %%)" % (outliner, height)
    finally:
        _close_all(b)


def test_a_pane_is_never_under_240_pt_the_one_opened_longest_ago_closes(b):
    _start(b)
    try:
        height = _column_height(b)
        fit = int((height + GAP) // (MIN + GAP))
        assert 1 <= fit <= 3, (height, fit)  # (Three panes to open after the Outliner.)
        # One more than fits, the Outliner (by its toggle) first: it is the one opened longest ago.
        _open_by_toggle(b, "Outliner")
        opened = ["Outliner"]
        # (-=S=- 12-24, rules 26 and 41: no Spreadsheet or Asset Browser pane.)
        for name in ("Properties", "NPanel", "Addons")[:fit]:
            if name == "Properties":
                _open_by_toggle(b, "Properties")
            else:
                _set(b, name, True)
            opened.append(name)
        slots = _slots(b)
        assert "Outliner" not in slots, "the oldest pane stayed open: %r (fit %d)" % (slots, fit)
        b.wait_until(lambda: not _toggle_value(b, "Outliner"), timeout=5.0,
                     what="the Outliner's toggle off")
        assert set(slots) == set(opened[1:]), "%r (opened %r)" % (slots, opened)
        for name, (_x, _y, _w, h) in slots.items():
            assert h >= MIN - 0.5, "%s is %.0f pt tall (%r)" % (name, h, slots)
    finally:
        _close_all(b)


def test_a_native_panes_place_is_the_dock_column_left_of_the_toolbar(b):
    _start(b)
    try:
        _open_by_toggle(b, "Outliner")
        outliner = _slots(b)["Outliner"]
        _set(b, "Outliner", False)
        _set(b, "Addons", True)
        slots = _slots(b)
        assert list(slots) == ["Addons"], slots
        assert all(abs(a - o) < 1.0 for a, o in zip(slots["Addons"], outliner)), \
            "the Add-ons pane %r is not where the Outliner alone is %r" % (slots["Addons"], outliner)
        toolbar = b.one(text="Outliner", cls="SKToggleButton").frame
        x, _y, w, _h = slots["Addons"]
        assert x + w <= toolbar[0], "the pane reaches under the toolbar: %r, toolbar x %.0f" % (slots, toolbar[0])
    finally:
        _close_all(b)


def test_open_panes_are_kept_across_a_workspace_switch(b):
    _start(b)
    try:
        _open_by_toggle(b, "Outliner")
        _set(b, "NPanel", True)
        steps.switch_workspace(b, "Shading")
        steps.switch_workspace(b, "Layout")
        assert set(_slots(b)) == {"Outliner", "NPanel"}, _slots(b)
        assert _toggle_value(b, "Outliner")
    finally:
        _close_all(b)
