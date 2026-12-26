# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25; the user's rule that nothing in Touch looks like Blender) Renaming,
by the ways and in the places no test looked at.

- A marker is renamed by a double tap (`test_frame_strip_markers.py`), by the Marker menu's Rename
  Marker (`marker_menu_generic`, `space_time.py`) and by F2 (`km_markers`, `blender_default.py`):
  each opens `TOPBAR_PT_name_marker`, the native rename in Touch.
- The same popover with no marker selected or Lock Markers on, and Rename Active Item
  (`TOPBAR_PT_name`) with no active object, held only text: Blender's popover was drawn. Now the
  report capsule says that text.
- Edit > Batch Rename... (`WM_OT_batch_rename`, `bl_operators/wm.py`) was Blender's dialog: its
  settings are in a list of actions. Now the native sheet, each action a section.

F2 is called as the key calls it, in the editor's canvas: the bench has no way to put a hardware
keyboard's pointer over a canvas. The sheet's rows are read and set through the app's own steps,
as `test_addon_dialog_sheet.py` does: its window is outside the views the bench lists."""

import time

import test_core as core
import test_drawer_headers_anim as anim
import test_frame_strip_markers as strip
import test_node_label_rename as node_label
import test_node_row_tap as node
import test_node_walk as walk
import test_search

FIELD = strip.RENAME_FIELD
ROW = "SKOverlayRowCell"
CALL = """
_w = bpy.context.window_manager.windows[0]
_a = max((a for a in _w.screen.areas if a.ui_type == %r), key=lambda a: a.width * a.height)
_r = next(r for r in _a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a, region=_r):
    bpy.ops.wm.call_panel('INVOKE_DEFAULT', name=%r, keep_open=False)
result = 1
"""
SELECT = """
for _m in bpy.context.scene.timeline_markers:
    _m.select = _m.name == %r
result = 1
"""


def _no_popup(b, when):
    drawn = strip._blender_popups(b)
    assert not drawn, "%s: Blender's popup: %r" % (when, drawn)


def _names(b):
    return [m[0] for m in strip._markers(b)]


def _call(b, ui_type, panel="TOPBAR_PT_name_marker"):
    b.py(CALL % (ui_type, panel))


def _type_and_return(b, name):
    b.key("A", cmd=True)
    test_search.keys(b, name + "{RETURN}")
    b.wait_gone(ident=FIELD, timeout=6.0)


def _said(b, text):
    b.wait_until(lambda: [v for v in b.views() if v.text and text in v.text], timeout=6.0,
                 what="the report capsule saying %r" % text)


def test_the_marker_menus_rename_is_the_native_rename(b):
    strip._editor(b, "DOPESHEET")
    b.py(SELECT % "M_20")
    b.long_press(strip._mark(b, "DOPESHEET", 20))
    b.tap(b.wait_for(text="Rename Marker", cls=ROW, timeout=6.0), settle=0.8)
    assert b.wait_for(ident=FIELD, timeout=6.0).text == "M_20"
    _no_popup(b, "the menu's Rename Marker")
    _type_and_return(b, "Beat")
    b.wait_until(lambda: _names(b) == ["Beat", "M_60"], timeout=5.0, what="M_20 renamed Beat")
    _no_popup(b, "after the rename")


def test_f2_on_a_marker_is_the_native_rename_in_every_time_editor(b):
    for ui_type in ("TIMELINE", "DOPESHEET", "FCURVES", "NLA_EDITOR"):
        strip._editor(b, ui_type)
        b.py(SELECT % "M_60")
        _call(b, ui_type)
        assert b.wait_for(ident=FIELD, timeout=6.0).text == "M_60", ui_type
        _no_popup(b, ui_type)
        _type_and_return(b, "Beat")
        b.wait_until(lambda: _names(b) == ["Beat", "M_20"], timeout=5.0,
                     what="%s: M_60 renamed Beat" % ui_type)


def test_f2_on_a_marker_in_the_sequencer_and_esc_keeps_the_name(b):
    anim._layout_with(b, "Video Sequencer", "SEQUENCE_EDITOR")
    b.py(strip.SETUP + "bpy.context.window_manager.windows[0].workspace.sequencer_scene = _s\n")
    b.py(SELECT % "M_60")
    _call(b, "SEQUENCE_EDITOR")
    assert b.wait_for(ident=FIELD, timeout=6.0).text == "M_60"
    _no_popup(b, "the Sequencer")
    test_search.keys(b, "xyz")
    # (The alert's Cancel, which Esc presses: the bench's keys do not reach UIKit's alert.)
    assert core._header_step(b, "dialog:cancel") == "pressed"
    b.wait_gone(ident=FIELD, timeout=6.0)
    assert _names(b) == ["M_20", "M_60"], _names(b)
    _call(b, "SEQUENCE_EDITOR")
    b.wait_for(ident=FIELD, timeout=6.0)
    _type_and_return(b, "Beat")
    b.wait_until(lambda: _names(b) == ["Beat", "M_20"], timeout=5.0, what="M_60 renamed Beat")
    _no_popup(b, "after the Sequencer's rename")


def test_a_rename_with_no_marker_to_rename_is_a_report(b):
    strip._editor(b, "DOPESHEET")
    _call(b, "DOPESHEET")
    _said(b, "No active marker")
    _no_popup(b, "no marker selected")
    assert not b.blender_ui(), "Blender's popover was left open: %r" % (b.blender_ui(),)
    b.reset()
    strip._editor(b, "DOPESHEET")
    b.py(SELECT % "M_60" + "bpy.context.scene.tool_settings.lock_markers = True\n")
    try:
        _call(b, "DOPESHEET")
        _said(b, "Markers are locked")
        _no_popup(b, "Lock Markers on")
    finally:
        b.py("bpy.context.scene.tool_settings.lock_markers = False")


def test_f2_with_no_active_object_is_a_report(b):
    b.reset()
    b.py("bpy.context.view_layer.objects.active = None\nresult = 1")
    _call(b, "VIEW_3D", "TOPBAR_PT_name")
    _said(b, "No active item")
    _no_popup(b, "no active object")
    # The next tap is the view's: nothing unseen was left open to take it.
    b.tap(b.view3d_point(0.5, 0.5), settle=0.8)
    assert not b.find(ident=FIELD)
    _no_popup(b, "after a tap")


def test_rename_with_no_strip_and_no_node_is_a_report(b):
    """F2 (and the menus' Rename) in the Sequencer and the NLA with no strip, and over a node tree
    with no active node."""
    for name, ui_type in (("Video Sequencer", "SEQUENCE_EDITOR"),
                          ("Nonlinear Animation", "NLA_EDITOR")):
        anim._layout_with(b, name, ui_type)
        _call(b, ui_type, "TOPBAR_PT_name")
        _said(b, "No active item")
        _no_popup(b, name)
    walk._open(b, node.WITH_MATH)
    b.py("%s.nodes.active = None\nresult = 1" % node.GROUP)
    b.py(node_label.CALL)
    _said(b, "No active item")
    _no_popup(b, "the node editor")


CUBES = """
for _o in bpy.context.view_layer.objects:
    _o.select_set(_o.name == 'Cube')
bpy.context.view_layer.objects.active = bpy.data.objects['Cube']
result = 1
"""
OBJECTS = "result = sorted(o.name for o in bpy.data.objects)"


def _sheet(b):
    return core._header_step(b, "settings:read")


def _set(b, prop, value):
    answer = core._header_step(b, "settings:set:%s:%s" % (prop, value))
    assert answer == "set", "%s: %r; the sheet: %r" % (prop, answer, _sheet(b))


def _holds(b, text, held=True):
    b.wait_until(lambda: (text in _sheet(b)) == held and "rows shown" in _sheet(b), timeout=6.0,
                 what="the sheet %s %s (%r)" % ("holding" if held else "without", text, _sheet(b)))


def _open_batch_rename(b):
    """Menus > Edit > Batch Rename..., as a person opens it, with the Cube selected."""
    b.reset()
    b.py(CUBES)
    b.tap(b.one(text="Menus", cls="SKButton"), settle=0.8)
    b.tap(b.one(text="Edit", cls=ROW), settle=0.8)
    row = [v for v in b.find(cls=ROW) if (v.text or "").startswith("Batch Rename")]
    assert row, "no Batch Rename in Edit: %r" % [v.text for v in b.find(cls=ROW)]
    b.tap(row[0], settle=1.0)
    b.wait_until(lambda: "Batch Rename" in _sheet(b), timeout=6.0,
                 what="the native sheet (Blender draws %r)" % (strip._blender_popups(b),))
    _holds(b, "actions[0].type")
    _no_popup(b, "Batch Rename")


def _close(b):
    if "settings sheet '" in _sheet(b):
        core._header_step(b, "settings:cancel")


def test_batch_rename_is_the_native_sheet_and_renames(b):
    _open_batch_rename(b)
    try:
        _set(b, "actions[0].type", "REPLACE")
        _holds(b, "actions[0].replace_src")
        b.shot("batch_rename_find")
        _set(b, "actions[0].replace_src", "Cube")
        _set(b, "actions[0].replace_dst", "Rock")
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: "Rock" in b.py(OBJECTS), timeout=5.0, what="the Cube renamed Rock")
        assert "Cube" not in b.py(OBJECTS), b.py(OBJECTS)
        _no_popup(b, "after OK")
    finally:
        _close(b)
        b.reset()


def _action_button(b, name, index):
    """A real tap on an action's Add or Remove (one row of two buttons per action)."""
    def found():
        return sorted((v for v in b.find(text=name) if v.cls.startswith("SK")),
                      key=lambda v: v.center[1])
    b.wait_until(lambda: len(found()) > index, timeout=5.0, what="action %d's %s (%r)" % (
        index + 1, name, [(v.cls, v.text) for v in b.find(contains=name)]))
    b.wait_at_rest(cls=found()[index].cls)
    b.tap(found()[index], settle=0.6)


def test_batch_renames_rows_follow_the_type_and_add_and_remove(b):
    """Set Name shows Method and Name in place of Find and Replace; Add gives a second action,
    Remove takes it; two actions both work; Cancel renames nothing."""
    _open_batch_rename(b)
    try:
        _set(b, "actions[0].type", "SET")
        _holds(b, "actions[0].set_name")
        _holds(b, "actions[0].replace_src", held=False)
        _set(b, "actions[0].set_name", "_a")
        _action_button(b, "Add", 0)
        _holds(b, "actions[1].type")
        # (A short second action: both its buttons are in reach without a scroll.)
        _set(b, "actions[1].type", "CASE")
        _holds(b, "actions[1].case_method")
        b.shot("batch_rename_two")
        # The data's type and each action's are named "Type", on their own lines.
        named = b.find(text="Type", cls="UILabel")
        assert len(named) == 3, "%d lines named Type" % len(named)
        _action_button(b, "Remove", 1)
        _holds(b, "actions[1].type", held=False)
        _action_button(b, "Add", 0)
        _holds(b, "actions[1].type")
        _set(b, "actions[1].type", "CASE")
        _holds(b, "actions[1].case_method")
        _no_popup(b, "after the changes")
        core._header_step(b, "settings:cancel")
        time.sleep(0.8)
        assert "Cube" in b.py(OBJECTS), "Cancel renamed: %r" % b.py(OBJECTS)
        _open_batch_rename(b)
        _set(b, "actions[0].type", "SET")
        _holds(b, "actions[0].set_name")
        _set(b, "actions[0].set_name", "_a")
        _action_button(b, "Add", 0)
        _holds(b, "actions[1].type")
        _set(b, "actions[1].type", "CASE")
        _holds(b, "actions[1].case_method")
        _set(b, "actions[1].case_method", "UPPER")
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: "CUBE_A" in b.py(OBJECTS), timeout=5.0,
                     what="both actions run (%r)" % b.py(OBJECTS))
    finally:
        _close(b)
        b.reset()
