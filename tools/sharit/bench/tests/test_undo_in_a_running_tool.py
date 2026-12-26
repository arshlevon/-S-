# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Undo and redo while a tool begun by touch runs (interface, 12-25).

In Blender Ctrl Z does nothing in the middle of a move: the event ends at the running tool. Touch's
Undo and Redo buttons, and Edit > Undo in the native menu, called the operator with no event, past
that guard: the undo replaced the mesh under the tool. Now Undo cancels the tool, as the two-finger
tap does, and leaves the steps alone; Redo does nothing. Nor does any other control that changes
data or the workspace until the tool ends.
"""

import time

import test_input_table as table
import test_knife_squeeze as knife
import test_list_row_toggles as lists
import test_property_rows as rows
import test_outliner_drag_closes_the_menu as od
import test_running_tools as rt
import test_tool_numbers as numbers
import test_two_fingers_in_tools as tf
import test_usd as usd

ROW = "SKOverlayRowCell"
MOVE = "TRANSFORM_OT_translate"
TO_REDO = "import _sharit_frame\nn, i = _sharit_frame.undo_steps()\nresult = len(n) - 1 - i"


def _move(b):
    tf._transform(b, "Move", MOVE)


def _inset(b):
    rt.inset(b)


def _drag(b):
    """The tool's value moves: there is something to lose."""
    c = b.view3d_point(0.5, 0.5)
    b.drag((c[0] - 60.0, c[1] + 140.0), (c[0] + 60.0, c[1] + 100.0), ms=300)
    time.sleep(0.4)


def _button(b, name):
    b.tap(b.one(text=name, cls="SKButton"))


def _menu(b, name):
    b.tap(usd._top_button(b, "Menus"))
    b.tap(b.wait_for(text="Edit", cls=ROW, timeout=5.0))
    time.sleep(0.6)
    b.tap(b.wait_for(text=name, cls=ROW, timeout=5.0))


def _undo_cancels(b, undo):
    for start in (_move, _inset):
        b.reset()
        start(b)
        steps = b.py(tf.UNDO_STEPS)
        _drag(b)
        undo(b)
        rt._ended(b)
        assert b.py("result = bpy.context.mode") == "EDIT_MESH", "it left Edit Mode"
        assert b.py(tf.UNDO_STEPS) == steps, "a step was undone or added: %r, %r" % (
            steps[-3:], b.py(tf.UNDO_STEPS)[-3:])
        centre, counts = b.py(tf.CENTRE), b.py(rt.COUNTS)
        assert max(abs(c) for c in centre) < 1e-3 and counts == [8, 6], \
            "the mesh is not as before the tool: %r, %r" % (centre, counts)


def _again(b, menu, rows, op):
    """The tool confirmed and undone, so there is a step to redo, then begun again as it is."""
    _drag(b)
    b.tap(b.one(ident="tool.confirm"))
    rt._ended(b)
    _button(b, "Undo")
    b.wait_until(lambda: b.py(TO_REDO) > 0, what="a step to redo")
    time.sleep(0.6)
    b.tap(b.one(text="View, Select, Add, Object", cls="SKButton"))
    for name in (menu,) + rows:
        b.tap(b.wait_for(text=name, cls=ROW, timeout=5.0))
        time.sleep(0.6)
    b.wait_until(lambda: b.py(rt.MODAL) == [op], what="%s running again" % op)
    b.wait_for(ident="tool.confirm")
    assert b.py(TO_REDO) > 0, "beginning the tool took the step to redo away"


def _redo_does_nothing(b, redo):
    for start, menu, rows, op in ((_move, "Mesh", ("Transform", "Move"), MOVE),
                                  (_inset, "Face", ("Inset Faces",), "MESH_OT_inset")):
        b.reset()
        start(b)
        _again(b, menu, rows, op)
        steps = b.py(tf.UNDO_STEPS)
        _drag(b)
        redo(b)
        time.sleep(0.8)
        _goes_on(b, op, steps)


def _goes_on(b, op, steps):
    """What was tapped did nothing: the tool runs on, in Edit Mode, no step came or went, and
    Cancel leaves the cube as it was."""
    assert b.py(rt.MODAL) == [op], "it ended the tool: %r" % b.py(rt.MODAL)
    assert b.py("result = bpy.context.mode") == "EDIT_MESH", "it left Edit Mode"
    assert b.py(tf.UNDO_STEPS) == steps, "a step came or went: %r" % b.py(tf.UNDO_STEPS)[-3:]
    _drag(b)
    b.tap(b.one(ident="tool.cancel"))
    rt._ended(b)
    centre, counts = b.py(tf.CENTRE), b.py(rt.COUNTS)
    assert max(abs(c) for c in centre) < 1e-3 and counts == [8, 6], \
        "the mesh is not as before the tool: %r, %r" % (centre, counts)


def _does_nothing(b, act, start=_move, op=MOVE):
    b.reset()
    start(b)
    steps = b.py(tf.UNDO_STEPS)
    _drag(b)
    act(b)
    time.sleep(1.0)
    _goes_on(b, op, steps)


def test_the_undo_button_cancels_the_running_tool(b):
    _undo_cancels(b, lambda b: _button(b, "Undo"))


def test_undo_in_the_edit_menu_cancels_the_running_tool(b):
    _undo_cancels(b, lambda b: _menu(b, "Undo"))


def test_a_two_finger_tap_cancels_the_running_tool(b):
    _undo_cancels(b, lambda b: table._finger_taps(b, 2, b.view3d_point(0.5, 0.75)))


def test_the_redo_button_does_nothing_in_a_running_tool(b):
    _redo_does_nothing(b, lambda b: _button(b, "Redo"))


def test_a_three_finger_tap_does_nothing_in_a_running_tool(b):
    _redo_does_nothing(b, lambda b: table._finger_taps(b, 3, b.view3d_point(0.5, 0.75)))


def test_the_bar_works_on_and_undo_then_takes_the_move_back(b):
    """Redo held back in mid-tool, then the bar: X Axis, a drag, Confirm: one step, along X only.
    With no tool running the Undo button takes it back and Redo brings it again."""
    b.reset()
    _move(b)
    steps = b.py(tf.UNDO_STEPS)
    _button(b, "Redo")
    b.tap(rt.key(b, "X Axis"))
    time.sleep(0.4)
    _drag(b)
    b.tap(b.one(ident="tool.confirm"))
    rt._ended(b)
    new = [n for n in b.py(tf.UNDO_STEPS)[len(steps):] if n != "MemFile Internal (pre)"]
    assert new == ["Move"], "the steps after Confirm: %r" % new
    moved = b.py(tf.CENTRE)
    assert abs(moved[0]) > 0.01 and max(abs(moved[1]), abs(moved[2])) < 1e-3, moved
    _button(b, "Undo")
    b.wait_until(lambda: abs(b.py(tf.CENTRE)[0]) < 1e-3, what="Undo taking the move back")
    _button(b, "Redo")
    b.wait_until(lambda: abs(b.py(tf.CENTRE)[0] - moved[0]) < 1e-3, what="Redo bringing it again")


def test_a_workspace_picked_does_nothing_in_a_running_tool(b):
    name = "result = bpy.context.window.workspace.name"

    def sculpting(b):
        before = b.py(name)
        b.tap(b.one(ident="workspace", cls="SKButton"))
        b.tap(b.wait_at_rest(text="Sculpting", cls=ROW))
        time.sleep(1.0)
        assert b.py(name) == before, "the workspace changed under the tool"
    _does_nothing(b, sculpting)


def test_delete_in_the_outliner_does_nothing_in_a_running_tool(b):
    """It took the mesh away under the tool: a crash at the next drag (12-25)."""
    def delete(b):
        b.tap(b.one(text="Outliner", cls="SKToggleButton"))
        b.wait_for(text="Cube", cls=od.ROW, timeout=5.0)
        time.sleep(0.6)
        x, y = od._row(b, "Cube")
        held = [(t, 1, "m" if t else "b", x, y) for t in range(0, od.HOLD, 16)]
        b.touch(held + [(od.HOLD, 1, "e", x, y)])
        time.sleep(1.0)
        b.tap(b.wait_for(text="Delete", cls=ROW, timeout=5.0))
        time.sleep(1.0)
        assert b.py(od.OBJECTS) == ["Cube"], "the object went under the tool"
    for _ in range(3):
        _does_nothing(b, delete)
    _does_nothing(b, delete, _inset, "MESH_OT_inset")


def test_menu_search_does_not_open_in_a_running_tool(b):
    def search(b):
        _menu(b, "Menu Search...")
        time.sleep(1.0)
        assert not b.find(cls="SHSearchListView"), "the search is open: it runs any operator"
    _does_nothing(b, search)


def test_adjust_last_operation_does_not_open_in_a_running_tool(b):
    """It undoes the last operator to repeat it: the mesh went away from under the tool."""
    def adjust(b):
        _menu(b, "Adjust Last Operation...")
        time.sleep(1.0)
        assert not b.find(ident="SHARIT_PT_last_operator"), "the last operator's settings opened"

    def start(b):
        _move(b)
        _drag(b)
        b.tap(b.one(ident="tool.confirm"))
        rt._ended(b)
        _from_the_menu(b, "Mesh", ("Transform", "Rotate"), "TRANSFORM_OT_rotate")
    b.reset()
    start(b)
    steps = b.py(tf.UNDO_STEPS)
    _drag(b)
    adjust(b)
    assert b.py(rt.MODAL) == ["TRANSFORM_OT_rotate"], b.py(rt.MODAL)
    assert b.py(tf.UNDO_STEPS) == steps, "a step came or went: %r" % b.py(tf.UNDO_STEPS)[-3:]
    _drag(b)
    b.tap(b.one(ident="tool.cancel"))
    rt._ended(b)
    # With no tool running it opens as ever.
    _menu(b, "Adjust Last Operation...")
    b.wait_for(ident="SHARIT_PT_last_operator", timeout=5.0)


def _from_the_menu(b, menu, rows, op):
    b.tap(b.one(text="View, Select, Add, Object", cls="SKButton"))
    for name in (menu,) + rows:
        b.tap(b.wait_for(text=name, cls=ROW, timeout=5.0))
        time.sleep(0.6)
    b.wait_until(lambda: b.py(rt.MODAL) == [op], what="%s running" % op)
    b.wait_for(ident="tool.confirm")


def test_repeat_last_does_nothing_in_a_running_tool(b):
    """The operator repeated is Delete: it would take the vertices the tool moves."""
    pick = ("import bmesh\nbm = bmesh.from_edit_mesh(bpy.context.object.data)\n"
            "z = %s(v.co.z for v in bm.verts)\n"
            "for v in bm.verts:\n    v.select_set(abs(v.co.z - z) < 1e-4)\n"
            "bm.select_flush_mode()\nbmesh.update_edit_mesh(bpy.context.object.data)\n"
            "del v, bm\nbpy.ops.ed.undo_push(message='picked')")
    left = "import bmesh\nresult = len(bmesh.from_edit_mesh(bpy.context.object.data).verts)"
    b.reset()
    b.py("bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_mode(type='VERT')")
    b.py(pick % "max")
    b.py("bpy.ops.mesh.delete('EXEC_DEFAULT', True, type='VERT')")
    assert b.py(left) == 4, b.py(left)
    b.py(pick % "min")
    b.wait_for(ident="builtin.extrude_region")
    _from_the_menu(b, "Mesh", ("Transform", "Move"), MOVE)
    _drag(b)
    _menu(b, "Repeat Last")
    time.sleep(1.0)
    assert b.py(rt.MODAL) == [MOVE] and b.py(left) == 4, (b.py(rt.MODAL), b.py(left))
    _drag(b)
    b.tap(b.one(ident="tool.cancel"))
    rt._ended(b)
    # With no tool running it repeats the Delete.
    _menu(b, "Repeat Last")
    b.wait_until(lambda: b.py(left) == 0, what="Repeat Last deleting the vertices picked")


def test_another_shape_key_is_not_picked_in_a_running_tool(b):
    """Blender makes the edit mesh again for it."""
    index = "result = bpy.context.object.active_shape_key_index"

    def start(b):
        b.py("o = bpy.context.object\no.shape_key_add(name='Basis')\n"
             "o.shape_key_add(name='Key A')\no.active_shape_key_index = 1")
        _move(b)

    def tap(b):
        b.tap(b.wait_for(text="Basis", cls="SKListRowCell"))
        time.sleep(1.0)

    def basis(b):
        lists._tab(b, "Data")
        b.scroll_to(b.first(cls="SKScrollView"), text="Shape Keys", cls="SKListView")
        tap(b)
        assert b.py(index) == 1, "the shape key changed under the tool"
    _does_nothing(b, basis, start)
    tap(b)
    assert b.py(index) == 0, "with no tool running the tap picked nothing"


def _two_cubes(b, lock):
    b.py("bpy.context.scene.tool_settings.lock_object_mode = %r\n"
         "o = bpy.context.object\nn = bpy.data.objects.new('Other', o.data.copy())\n"
         "n.location.x = 4.0\nbpy.context.collection.objects.link(n)" % lock)
    _move(b)


def test_another_objects_row_does_nothing_in_a_running_tool(b):
    """With Lock Object Modes off the tap ends Edit Mode: a crash at the next drag (12-25)."""
    active = "result = bpy.context.view_layer.objects.active.name"

    def row(b):
        b.tap(b.one(text="Outliner", cls="SKToggleButton"))
        b.wait_for(text="Other", cls=od.ROW, timeout=5.0)
        time.sleep(0.6)
        b.tap(od._row(b, "Other"))
        time.sleep(1.0)
        assert b.py(active) == "Cube", "another object is active under the tool"
    try:
        for _ in range(3):
            _does_nothing(b, row, lambda b: _two_cubes(b, False))
        b.tap(od._row(b, "Other"))
        b.wait_until(lambda: b.py(active) == "Other", what="the row picked with no tool running")
    finally:
        b.py("bpy.context.scene.tool_settings.lock_object_mode = True")
        b.reset()


def test_the_outliners_mode_column_does_nothing_in_a_running_knife(b):
    """Blender refuses the switch in its transforms, not in the knife."""
    b.reset()
    knife._setup(b)
    knife._line_across(b)
    assert knife._knife(b), "the knife does not run"
    b.tap(b.one(text="Outliner", cls="SKToggleButton"))
    b.wait_for(text="Cube", cls=od.ROW, timeout=5.0)
    time.sleep(0.6)
    x, y, w, h = b.one(text="Cube", cls=od.ROW).frame
    mode = [v for v in b.find(cls="SKToggleButton") if v.reachable and
            x - 1 <= v.center[0] <= x + 30 and y <= v.center[1] <= y + h]
    assert mode, "no mode button on the row"
    b.tap(mode[0])
    time.sleep(1.0)
    assert b.py("result = bpy.context.mode") == "EDIT_MESH", "it left Edit Mode"
    assert knife._knife(b), "it ended the knife"
    # (The knife's bar has no Cancel.)
    _button(b, "Undo")
    b.wait_until(lambda: not knife._knife(b), what="the knife ended by Undo")
    assert b.py("result = bpy.context.mode") == "EDIT_MESH", "Undo left Edit Mode"
    # With no tool running the button leaves Edit Mode.
    b.tap(mode[0])
    b.wait_until(lambda: b.py("result = bpy.context.mode") == "OBJECT", what="Edit Mode left")


# What must go on under a running tool. (Its bar and two fingers in the view, tool by tool:
# `test_running_tools.py`, `test_two_fingers_in_tools.py`; numbers: `test_tool_numbers.py`.)

def test_view_panes_bar_and_numbers_work_on_in_a_running_tool(b):
    b.reset()
    _move(b)
    tf._navigates_and_keeps_the_tool(b, "Move", MOVE, tf._two_finger_drag, 0)
    tf._navigates_and_keeps_the_tool(b, "Move", MOVE, tf._pinch, 1)
    _button_of_a_pane(b, "Properties")
    pane = max((v for v in b.find(cls="SKScrollView") if v.reachable),
               key=lambda v: v.visible[2] * v.visible[3])
    x, y, w, h = pane.visible
    b.drag((x + w * 0.08, y + h * 0.8), (x + w * 0.08, y + h * 0.4), settle=0.6)
    now = [v for v in b.views() if v["a"] == pane["a"]]
    assert now and now[0].get("scroll") != pane.get("scroll"), "Properties did not scroll"
    _button_of_a_pane(b, "Properties")
    _button_of_a_pane(b, "N Panel")
    _button_of_a_pane(b, "N Panel")
    assert b.py(rt.MODAL) == [MOVE], "a pane ended the tool: %r" % b.py(rt.MODAL)
    b.tap(rt.key(b, "Y Axis"))
    time.sleep(0.3)
    numbers._type(b, ["2", "Done"])
    b.tap(b.one(ident="tool.confirm"))
    rt._ended(b)
    assert numbers._near(b.py(tf.CENTRE), [0.0, 2.0, 0.0]), b.py(tf.CENTRE)


def _button_of_a_pane(b, name):
    """The pane opens, or closes: what shows changes."""
    before = len(b.views())
    b.tap(b.one(text=name, cls="SKToggleButton"))
    b.wait_until(lambda: abs(len(b.views()) - before) > 3, what="%s opening or closing" % name)
    time.sleep(0.8)


ADDONS = """
import bpy
class SHARIT_OT_bench_all_day(bpy.types.Operator):
    bl_idname = "sharit.bench_all_day"
    bl_label = "Bench All Day"
    bl_options = {'REGISTER', 'UNDO', 'BLOCKING'}
    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}
    def modal(self, context, event):
        return {'CANCELLED'} if event.type == 'ESC' else {'PASS_THROUGH'}
bpy.utils.register_class(SHARIT_OT_bench_all_day)
bpy.data.objects['Cube'].location.x = 1.0
bpy.ops.ed.undo_push(message='one')
bpy.data.objects['Cube'].location.x = 2.0
bpy.ops.ed.undo_push(message='two')
bpy.ops.sharit.bench_all_day('INVOKE_DEFAULT')
"""


def test_undo_and_redo_go_on_while_an_add_ons_operator_runs(b):
    """An add-on's operator may run all day, and holds nothing."""
    running = ("result = 'SHARIT_OT_bench_all_day' in "
               "[o.bl_idname for o in bpy.context.window.modal_operators]")
    at = "result = round(bpy.data.objects['Cube'].location.x, 3)"
    b.reset()
    b.py(ADDONS)
    try:
        assert b.py(running), "the add-on's operator does not run"
        _button(b, "Undo")
        b.wait_until(lambda: b.py(at) == 1.0, what="Undo")
        _button(b, "Redo")
        b.wait_until(lambda: b.py(at) == 2.0, what="Redo")
        assert b.py(running), "Undo or Redo ended the add-on's operator"
    finally:
        b.key("ESC", settle=0.4)
        b.reset()


# An eyedropper is no tool that changes data: what a person needs to reach the pick goes on.

DROPPER = ("result = [o.bl_idname for w in bpy.context.window_manager.windows "
           "for o in w.modal_operators if 'eyedropper' in o.bl_idname]")


def _parent_eyedropper_runs(b):
    b.reset()
    b.py(rows.TARGET)
    rows.ra._object_tab(b)
    b.tap(rows._parent_eyedropper(b))
    b.wait_for(text="Cancel", cls="SKButton", timeout=5.0)
    b.wait_until(lambda: len(b.py(DROPPER)) == 1, what="the eyedropper running")


def _pick_the_target(b):
    b.tap(b.region_point(*b.py(rows.TARGET_AT)))
    b.wait_until(lambda: b.py(rows.PARENT) == "Bench Target", what="the cube's parent picked")
    b.wait_until(lambda: not b.py(DROPPER), what="the eyedropper ended")


def test_an_outliner_row_and_another_workspace_work_beside_an_eyedropper(b):
    """The row's tap selects its object (it is no pick, and never was in Touch); the workspace
    changes, and the pick in its 3D view goes to the field the eyedropper was asked from."""
    active = "result = bpy.context.view_layer.objects.active.name"
    name = "result = bpy.context.window.workspace.name"
    _parent_eyedropper_runs(b)
    b.tap(b.one(text="Outliner", cls="SKToggleButton"))
    b.wait_for(text="Bench Target", cls=od.ROW, timeout=5.0)
    time.sleep(0.6)
    b.tap(od._row(b, "Bench Target"))
    b.wait_until(lambda: b.py(active) == "Bench Target", what="the row's object active")
    assert len(b.py(DROPPER)) == 1 and b.py(rows.PARENT) is None, "the row's tap ended the pick"
    b.tap(b.one(ident="workspace", cls="SKButton"))
    b.tap(b.wait_at_rest(text="Shading", cls=ROW))
    b.wait_until(lambda: b.py(name) == "Shading", what="the workspace changed")
    time.sleep(1.0)
    assert len(b.py(DROPPER)) == 1, "the change of workspace ended the pick"
    _pick_the_target(b)


def test_undo_beside_an_eyedropper_only_cancels_it(b):
    """The eyedropper points at its field's data, which an undo reads again."""
    _parent_eyedropper_runs(b)
    steps = b.py(tf.UNDO_STEPS)
    b.tap(b.one(text="Undo", cls="SKButton"))
    b.wait_until(lambda: not b.py(DROPPER), what="the eyedropper cancelled")
    time.sleep(0.6)
    assert b.py(rows.PARENT) is None and b.py(tf.UNDO_STEPS) == steps, "a step went"
