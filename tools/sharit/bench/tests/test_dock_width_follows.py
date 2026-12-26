# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rule 27 (sculpt, 12-23): while the dock's width edge is dragged, everything in the
column moves in the same frame. The user: "it lags behind the cursor a lot, whether it's my finger
or the mouse ... there are aspects of the interface that lag far behind and snap to it."

The app reads, just before each frame is shown, where every native view at the column's left side
stands (`bench.dock_watch`, `sharit_dev_bench.mm`): the panes' own cards, bars and backgrounds, the
edge's line, Properties' tabs. None may be more than 1 pt off the column in any frame."""

import time

import test_dock_width_drag as dock
import workspace_steps as ws

PANES = ("Outliner", "Properties", "NPanel", "Addons")
SET_PANE = ("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchDockPane\n"
            "_f.argtypes = [ctypes.c_char_p, ctypes.c_int]\n_f.restype = ctypes.c_int\n"
            "result = _f(%r.encode(), %d)")


WATCHED = {"Outliner": "SHOutlinerHost", "Properties": "SHPanelHost",
           "NPanel": "view3d-sidebar", "Addons": "addons-pane"}


def _panes(b, names):
    b.reset("TOUCH")
    b.dock_edge(default=True)
    for name in PANES:
        b.py(SET_PANE % (name, int(name in names)))
    time.sleep(1.8)
    for name in names:
        assert b.py(SET_PANE % (name, -1)) == 1, "the pane %s did not open" % name
    e = b.dock_edge()
    assert e["shown"] == 1, "the edge does not show: %r" % e
    return e


def _drags(b, e, mouse):
    y = (e["top"] + e["bottom"]) / 2.0
    x = e["x"] - 6.0
    b.dock_watch()
    for start, end in ((x, x - 180.0), (x - 180.0, x)):
        if mouse:
            b.mouse_drag((start, y), (end, y), ms=900, settle=0.2)
        else:
            b.drag((start, y), (end, y), ms=900, settle=0.2)
    return b.dock_seen()


def _all_follow(b, names, mouse):
    e = _panes(b, names)
    try:
        seen = _drags(b, e, mouse)
    finally:
        for name in PANES:
            b.py(SET_PANE % (name, 0))
        dock._close_both(b)
    print("DOCK", "mouse" if mouse else "finger", names, "frames", seen["frames"], "moves",
          seen["moves"], seen["views"])
    assert seen["moves"] >= 20, "the column moved in only %d frames" % seen["moves"]
    # What must be among the views watched: a pane whose views were not seen proves nothing.
    watched = " ".join(v[0] for v in seen["views"])
    for name in names:
        assert WATCHED[name] in watched, "%s's view is not among those watched: %s" % (name, watched)
    late = [v for v in seen["views"] if v[1]]
    assert not late, "behind the column (name, frames, worst pt): %r of %d frames" % (
        late, seen["frames"])


def test_the_outliner_and_properties_follow_a_finger_in_the_same_frame(b):
    _all_follow(b, ("Outliner", "Properties"), mouse=False)


def test_the_outliner_and_properties_follow_a_mouse_in_the_same_frame(b):
    _all_follow(b, ("Outliner", "Properties"), mouse=True)


def test_the_n_panel_and_addons_follow_a_finger_in_the_same_frame(b):
    _all_follow(b, ("NPanel", "Addons"), mouse=False)


def test_the_n_panel_and_addons_follow_a_mouse_in_the_same_frame(b):
    _all_follow(b, ("NPanel", "Addons"), mouse=True)


# ---------------------------------------------------------------------------- the edge's drag only

SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"


def test_a_mouse_drag_of_the_edge_box_selects_nothing(b):
    """The user's recording of 12-23: a dashed box from the edge to the pointer, Blender's Select
    Box, run by the same drag; it deselected everything. (The N Panel alone: beside Properties the
    tab rail covers the 3D view's half of the zone.) From 26 pt off, outside the zone, the same
    drag is Blender's box select, as it should be."""
    b.reset("TOUCH")
    _panes(b, ("NPanel",))
    try:
        got = []
        for back in (3.0, 14.0, 26.0):
            b.dock_edge(default=True)
            e = b.dock_edge()
            b.py("bpy.ops.object.select_all(action='DESELECT')\n"
                 "bpy.data.objects['Cube'].select_set(True)\nresult = 1")
            x, y = e["x"] - back, e["top"] + (e["bottom"] - e["top"]) * 0.8
            b.mouse_drag((x, y), (x - 120.0, y + 30.0), ms=700, settle=0.8)
            got.append((back, round(b.dock_edge()["width"] - e["width"]), b.py(SELECTED)))
    finally:
        for name in PANES:
            b.py(SET_PANE % (name, 0))
        dock._close_both(b)
    assert got == [(3.0, 120, ["Cube"]), (14.0, 120, ["Cube"]), (26.0, 0, [])], (
        "(points from the edge, the column's change, what is selected): %r" % got)


def test_a_mouse_click_beside_the_edge_is_still_blenders(b):
    """A left click in the edge's zone, over the 3D view, that is no drag: Blender gets it (it
    deselects, as on empty space)."""
    e = _panes(b, ("NPanel",))  # (No tab rail beside it.)
    try:
        b.py("bpy.ops.object.select_all(action='SELECT')\nresult = 1")
        y = (e["top"] + e["bottom"]) / 2.0
        b.mouse_click((e["x"] - 16.0, y), settle=1.0)
        selected = b.py(SELECTED)
    finally:
        dock._close_both(b)
    assert selected == [], "a click on empty space beside the edge left %r selected" % selected


def test_a_mouse_right_click_beside_the_edge_is_still_blenders(b):
    """The same with the right button: Blender's context menu."""
    e = _panes(b, ("NPanel",))  # (No tab rail beside it.)
    try:
        assert not b.find(cls=ws.MENU_ROW), "a menu was open before the click"
        b.mouse_click((e["x"] - 16.0, (e["top"] + e["bottom"]) / 2.0), button="RIGHT", settle=1.0)
        opened = bool(b.find(cls=ws.MENU_ROW))
        b.key("ESC", settle=0.4)
    finally:
        dock._close_both(b)
    assert opened, "a right click beside the edge opened no menu"


def _keeps_the_selection(b, drag, what):
    b.py("bpy.ops.object.select_all(action='DESELECT')\n"
         "bpy.data.objects['Cube'].select_set(True)\nresult = 1")
    drag()
    selected = b.py(SELECTED)
    assert selected == ["Cube"], "%s changed the selection to %r" % (what, selected)


def test_a_mouse_drag_of_the_drawers_divider_box_selects_nothing(b):
    b.reset("TOUCH")
    b.tap(b.one(text="Drawer", cls="SKToggleButton"), settle=1.2)
    try:
        divider = b.one(text="Drawer divider")
        top, (x, y) = divider.frame, divider.center
        _keeps_the_selection(b, lambda: b.mouse_drag((x, y), (x + 40.0, y - 90.0), ms=700,
                                                     settle=0.8), "the divider's drag")
        after = b.one(text="Drawer divider").frame
    finally:
        b.tap(b.one(text="Drawer", cls="SKToggleButton"), settle=0.8)
    assert after[1] < top[1] - 40.0, "the drag did not raise the drawer: %r -> %r" % (top, after)


def test_a_mouse_drag_over_a_panels_rows_box_selects_nothing(b):
    """The panes are views of their own, which take the mouse themselves."""
    _panes(b, ("Outliner", "Properties"))
    try:
        field = b.find(cls="SKNumberField")[0]
        x, y = b._point(field)
        _keeps_the_selection(b, lambda: b.mouse_drag((x, y), (x + 60.0, y), ms=600, settle=0.8),
                             "a drag on a number field")
    finally:
        b.py("bpy.ops.ed.undo_push(message='x')\nresult = 1")
        dock._close_both(b)


# The left press as Blender's window gets it, and the button's state in the app's pointer.
RECORD = r'''
import bpy, time
_ns = bpy.app.driver_namespace
if "sharit_press_op" not in _ns:
    class SHARIT_OT_bench_press_watch(bpy.types.Operator):
        """Notes the time and place of each left press and release (a bench check)."""
        bl_idname = "sharit.bench_press_watch"
        bl_label = "Bench Press Watch"

        def invoke(self, context, event):
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}

        def modal(self, context, event):
            if event.type == 'ESC':
                return {'CANCELLED'}
            if event.type == 'LEFTMOUSE':
                bpy.app.driver_namespace["sharit_presses"].append(
                    [event.value, time.time(), event.mouse_x, event.mouse_y])
            return {'PASS_THROUGH'}
    bpy.utils.register_class(SHARIT_OT_bench_press_watch)
    _ns["sharit_press_op"] = SHARIT_OT_bench_press_watch
_ns["sharit_presses"] = []
with bpy.context.temp_override(window=bpy.context.window):
    bpy.ops.sharit.bench_press_watch('INVOKE_DEFAULT')
result = 1
'''


def test_a_mouse_press_away_from_the_edge_reaches_blender_as_it_lands(b):
    """The edge holds a press back in its own zone only: anywhere else a press held still for
    0.8 s is Blender's at once, not at the lift (editors' caution, 12-23)."""
    e = _panes(b, ("Outliner", "Properties"))
    try:
        b.py(RECORD)
        b.mouse_click((e["x"] - 200.0, (e["top"] + e["bottom"]) / 2.0), hold_ms=800, settle=0.8)
        got = b.py("result = bpy.app.driver_namespace['sharit_presses']")
        b.key("ESC", settle=0.3)
    finally:
        dock._close_both(b)
    down = [p for p in got if p[0] == 'PRESS']
    up = [p for p in got if p[0] == 'RELEASE']
    assert down and up, "Blender got %r" % got
    assert up[0][1] - down[0][1] > 0.5, (
        "the press came %.2f s before the release of a 0.8 s hold" % (up[0][1] - down[0][1]))


# ---------------------------------------------------------------------------- rule 31: no grab line

# A view's own drawing by its address (`bench.views`' "a"): its background's alpha, and its
# subviews'.
DRAWN = r"""
_a = ctypes.CDLL(None).CGColorGetAlpha
_a.restype, _a.argtypes = ctypes.c_double, [ctypes.c_void_p]
def _alpha(v):
    _c = _msg(v, b'backgroundColor')
    return _a(_msg(_c, b'CGColor')) if _c else 0.0
_v = %d
_s = _msg(_v, b'subviews')
result = [round(_alpha(_v), 2)] + [
    round(_alpha(_msg(_s, b'objectAtIndex:', _i, argtypes=(ctypes.c_ulong,))), 2)
    for _i in range(_msg(_s, b'count', restype=ctypes.c_ulong))]
"""


def _drawn(b, view):
    a = view["a"]
    return b.py(b._OBJC + DRAWN % (a if isinstance(a, int) else int(str(a), 0)))


def test_the_docks_edge_draws_nothing_at_rest_and_glows_under_a_finger(b):
    """The user, 12-23: "it's a white, long, thin capsule looking shape. I don't like that ...
    some sort of light effect ... like we do for the toolbar on the left"."""
    e = _panes(b, ("Outliner", "Properties"))
    try:
        assert e["drawn"] == 0.0 and e["glow"] == 0.0, "at rest the edge draws: %r" % e
        y = (e["top"] + e["bottom"]) / 2.0
        b.dock_watch()
        b.drag((e["x"] - 6.0, y), (e["x"] - 66.0, y), ms=700, settle=0.2)
        seen = b.dock_seen()
        time.sleep(0.6)
        after = b.dock_edge()
    finally:
        dock._close_both(b)
    assert seen["glow_upright"] >= 90, "no light under the finger: %r" % seen
    assert after["drawn"] == 0.0 and after["glow"] == 0.0, "after the lift it draws: %r" % after


def test_the_drawers_divider_draws_nothing_at_rest_and_glows_under_a_finger(b):
    b.reset("TOUCH")
    b.tap(b.one(text="Drawer", cls="SKToggleButton"), settle=1.2)
    try:
        divider = b.one(text="Drawer divider")
        at_rest = _drawn(b, divider)
        x, y = divider.center
        b.dock_watch()
        b.drag((x, y - 2.0), (x, y - 62.0), ms=700, settle=0.2)
        seen = b.dock_seen()
        time.sleep(0.6)
        b.dock_watch()
        time.sleep(0.4)
        after = b.dock_seen()
    finally:
        b.tap(b.one(text="Drawer", cls="SKToggleButton"), settle=0.8)
    assert not any(at_rest), "at rest the divider draws (alphas): %r" % at_rest
    assert seen["glow_level"] >= 90, "no light under the finger: %r" % seen
    assert after["glow_level"] == 0, "the light stays after the lift: %r" % after


# ---------------------------------------------------------------------------- rule 32: the drawer

def _drawer(b, open_):
    toggle = b.one(text="Drawer", cls="SKToggleButton")
    if (toggle.get("v") == "1") != open_:
        b.tap(toggle, settle=1.2)


def _drawer_covers_smoothly(b, names, mouse):
    _panes(b, names)
    try:
        _drawer(b, True)
        x, y = b.one(text="Drawer divider").center
        b.dock_watch()
        for start, end in ((y, y - 220.0), (y - 220.0, y - 60.0), (y - 60.0, y - 200.0)):
            if mouse:
                b.mouse_drag((x, start), (x, end), ms=800, settle=0.25)
            else:
                b.drag((x, start), (x, end), ms=800, settle=0.25)
        seen = b.dock_seen()
        raised = y - b.one(text="Drawer divider").center[1]
    finally:
        _drawer(b, False)
        for name in PANES:
            b.py(SET_PANE % (name, 0))
        dock._close_both(b)
    print("DRAWER", "mouse" if mouse else "finger", names, "raised", raised, seen)
    assert raised > 120.0, "the drags did not raise the drawer: %.0f pt" % raised
    assert seen["moves"] >= 20, "the dock's height changed in only %d frames" % seen["moves"]
    assert seen["below"] == 0, (
        "in %d of %d frames a part of the dock was over the drawer, %d pt at worst (%s)" % (
            seen["below"], seen["frames"], seen["below_worst"], seen["below_name"]))


def test_a_drawer_raised_by_a_finger_never_has_the_dock_over_it(b):
    """The user, 12-23: "the sidebar of the properties menu doesn't get covered up smoothly. It
    stays there, and then after a little bit of time, it pops back behind it"."""
    _drawer_covers_smoothly(b, ("Properties",), mouse=False)


def test_a_drawer_raised_by_a_mouse_never_has_the_dock_over_it(b):
    _drawer_covers_smoothly(b, ("Properties",), mouse=True)


def test_a_drawer_dragged_past_its_tallest_never_has_the_dock_over_it(b):
    """Fast drags, up past the height it stops at and down again: the dock's largest steps."""
    _panes(b, ("Properties",))
    try:
        _drawer(b, True)
        x, y = b.one(text="Drawer divider").center
        b.dock_watch()
        for _ in range(5):
            b.drag((x, y), (x, y - 330.0), ms=500, settle=0.3)
            top = b.one(text="Drawer divider").center[1]
            b.drag((x, top), (x, y), ms=500, settle=0.3)
            y = b.one(text="Drawer divider").center[1]
        seen = b.dock_seen()
    finally:
        _drawer(b, False)
        for name in PANES:
            b.py(SET_PANE % (name, 0))
        dock._close_both(b)
    print("TALLEST", "from", y, "to", top, seen)
    assert y - top > 120.0, "the drags did not raise the drawer: %.0f pt" % (y - top)
    assert seen["moves"] >= 20, "the dock's height changed in only %d frames" % seen["moves"]
    assert seen["below"] == 0, (
        "in %d of %d frames a part of the dock was over the drawer, %d pt at worst (%s)" % (
            seen["below"], seen["frames"], seen["below_worst"], seen["below_name"]))


def test_a_drawer_raised_under_the_n_panel_and_addons_never_has_them_over_it(b):
    _drawer_covers_smoothly(b, ("NPanel", "Addons"), mouse=False)


def _tabs(b):
    """Properties' tabs (the rail left of the pane), top to bottom: (name, y, height, the part
    showing)."""
    rail = [r for r in b.find(cls="SKTabRail") if r.frame[3] > r.frame[2]][0]
    return rail, sorted(((t.text, t.frame[1], t.frame[3], t.visible[3])
                         for t in b.find(cls="SKTabButton", inside=rail, shown=False)),
                        key=lambda t: t[1])


def test_with_a_short_pane_propertys_tabs_scroll_and_the_tab_in_use_is_in_view(b):
    _panes(b, ("Properties",))
    try:
        rail, tabs = _tabs(b)
        last = tabs[-1][0]
        b.tap(b.one(text=last, cls="SKTabButton", inside=rail), settle=0.8)
        _drawer(b, True)
        x, y = b.one(text="Drawer divider").center
        b.drag((x, y), (x, y - 420.0), ms=900, settle=0.8)
        rail, tabs = _tabs(b)
        room, need = rail.frame[3], sum(t[2] for t in tabs)
        in_use = [t for t in tabs if t[0] == last][0]
        assert need > room + 20.0, "the tabs (%.0f pt) fit the short pane (%.0f pt)" % (need, room)
        assert in_use[3] >= in_use[2] - 2.0, "the tab in use, %r, shows %.0f of its %.0f pt" % (
            last, in_use[3], in_use[2])
        first = tabs[0]
        cx, top = rail.center[0], rail.frame[1]
        b.dock_watch()
        b.drag((cx, top + 30.0), (cx, top + 30.0 + min(room - 50.0, 160.0)), ms=500, settle=0.8)
        seen = b.dock_seen()
        after = [t for t in _tabs(b)[1] if t[0] == first[0]][0]
    finally:
        _drawer(b, False)
        dock._close_both(b)
    assert after[1] > first[1] + 20.0, "a finger's drag did not scroll the tabs: %r -> %r" % (
        first, after)
    assert seen["glow_upright"] >= 90, "the scrolled tabs have no light: %r" % seen
