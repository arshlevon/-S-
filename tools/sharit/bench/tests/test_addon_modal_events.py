# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-23, tester report T2) An add-on's modal operator that draws by dragging in
the 3D view (a tester: a boolean draw tool "works only with the Pencil; with a finger or a mouse
the mesh just spins").

A bench add-on of our own stands in for it. Its modal operator is started by a key of the
add-on keyconfig (Ctrl Alt Shift Y in the 3D View), and records every event it gets (type,
value, position). It keeps LEFTMOUSE and MOUSEMOVE (what a draw tool reads) and passes the rest
on (`PASS_THROUGH`), as such tools do. It draws nothing.

What each hand gives a running modal operator:
- A mouse (M1), and the Apple Pencil in both ways to work: LEFTMOUSE PRESS, MOUSEMOVEs and
  LEFTMOUSE RELEASE, and the view keeps still.
- One finger, working with fingers (decision 44): the same, on empty space and on the mesh. The
  input table's `finger_drag_view3d_*_fingers` rows give it whatever runs.
- One finger, working with the Pencil: it navigates. The operator gets TRACKPADPAN, passes it
  on, and the view orbits.
- Two fingers navigate, whatever runs.

Each test sets the way to work after the reset (which puts the bench's own back) and asserts it
before it measures: set before, every "fingers" test ran working with the Pencil (12-23)."""

import time

import sculpt_steps as s
import test_mouse_buttons as mb

RECORDER = r'''
import bpy
_ns = bpy.app.driver_namespace
if "sharit_recorder_km" not in _ns:
    def _operator(idname, label, keeps):
        def invoke(self, context, event):
            bpy.app.driver_namespace["sharit_events"] = []
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}

        def modal(self, context, event):
            bpy.app.driver_namespace["sharit_events"].append(
                [event.type, event.value, event.mouse_x, event.mouse_y])
            if event.type == 'ESC':
                return {'CANCELLED'}
            if event.type in keeps:
                return {'RUNNING_MODAL'}
            return {'PASS_THROUGH'}

        return type(idname.replace(".", "_OT_").upper(), (bpy.types.Operator,), {
            "bl_idname": idname, "bl_label": label, "invoke": invoke, "modal": modal})

    # Records every event while it runs, keeping what a draw tool reads (a bench add-on's).
    SHARIT_OT_bench_event_recorder = _operator(
        "sharit.bench_event_recorder", "Bench Event Recorder", {'LEFTMOUSE', 'MOUSEMOVE'})

    bpy.utils.register_class(SHARIT_OT_bench_event_recorder)
    _km = bpy.context.window_manager.keyconfigs.addon.keymaps.new(name="3D View", space_type='VIEW_3D')
    _km.keymap_items.new("sharit.bench_event_recorder", 'Y', 'PRESS', ctrl=True, alt=True, shift=True)
    _ns["sharit_recorder_km"] = _km
result = 1
'''
EVENTS = "result = bpy.app.driver_namespace.get('sharit_events')"
CLEAR = "bpy.app.driver_namespace['sharit_events'] = []\nresult = 1"
RUNNING = ("result = [o.bl_idname for o in bpy.context.window.modal_operators"
           " if o.bl_idname.startswith('SHARIT_OT_bench_event_')]")
VIEW3D = ("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],"
          " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n"
          "result = [round(v, 4) for v in list(_v.view_rotation) + list(_v.view_location)]")
LOCATION = "result = [round(v, 4) for v in bpy.data.objects['Cube'].location]"
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"


def _work_with(b, how):
    """The way to work, set after the reset (which puts the bench's own back) and read back."""
    b.work_with(how)
    got = b.py("result = bpy.context.preferences.inputs.work_with", window=False)
    assert got == how, "working with %r, not %r: the test would measure the wrong mode" % (got, how)


def _start(b, style=s.TOUCH, work_with="FINGERS"):
    """The style's startup scene, the bench add-on registered and one of its operators started
    by its key. Returns the view (`test_mouse_buttons`), two points of the 3D view's empty space
    (screen points) and the cube's middle."""
    view = mb._setup(b, style) if style != s.SHARIT else _sharit(b)
    _work_with(b, work_with)
    b.py(RECORDER)
    start, end = mb._corner_outside(view)
    b.mouse_move(((start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0))
    b.key("y", ctrl=True, alt=True, shift=True, settle=0.5)
    assert b.py(RUNNING), "the bench add-on's operator did not start from its key"
    b.py(CLEAR)
    x0, y0, x1, y1 = view["cube"]
    return view, start, end, ((x0 + x1) / 2.0, (y0 + y1) / 2.0)


def _sharit(b):
    b.reset(s.SHARIT)
    # (SHARiT's style has no workspace tool object to name: the view without it.)
    view = mb.VIEW.replace(
        "_tool = bpy.context.workspace.tools.from_space_view3d_mode('OBJECT').idname",
        "_t = bpy.context.workspace.tools.from_space_view3d_mode('OBJECT')\n    _tool = _t and _t.idname")
    return b.py(view % (b.scale,))


def _stop(b):
    if b.py(RUNNING):
        b.key("ESC", settle=0.4)
    b.work_with("PENCIL")


def _sequence(events):
    """The events' types and values, a run of MOUSEMOVEs as one ("MOUSEMOVE*n")."""
    out = []
    for kind, value, _, _ in events or []:
        if kind == "MOUSEMOVE" and out and out[-1].startswith("MOUSEMOVE"):
            n = int(out[-1].split("*")[1]) + 1 if "*" in out[-1] else 2
            out[-1] = "MOUSEMOVE*%d" % n
        else:
            out.append(kind if kind == "MOUSEMOVE" else "%s %s" % (kind, value))
    return out


def _press_release(events):
    seq = [(e[0], e[1]) for e in events or []]
    if ("LEFTMOUSE", "PRESS") not in seq or ("LEFTMOUSE", "RELEASE") not in seq:
        return None
    i, j = seq.index(("LEFTMOUSE", "PRESS")), seq.index(("LEFTMOUSE", "RELEASE"))
    return seq[i:j + 1] if i < j else None


def _got_a_left_drag(events):
    run = _press_release(events)
    return bool(run) and sum(1 for k in run if k[0] == "MOUSEMOVE") >= 3


def _gesture(b, fn):
    """Runs a gesture; returns what the operator got and whether the view moved."""
    b.py(CLEAR)
    before = b.py(VIEW3D)
    fn()
    time.sleep(0.5)
    return b.py(EVENTS), b.py(VIEW3D) != before


# ---------------------------------------------------------------------------- a mouse (M1)


def _mouse_drag_reaches_the_operator(b, style):
    _, start, end, _ = _start(b, style, "PENCIL")
    try:
        events, moved = _gesture(b, lambda: b.mouse_drag(start, end, ms=500, settle=0.1))
    finally:
        _stop(b)
    assert _got_a_left_drag(events), "a mouse drag reached the operator as %r" % _sequence(events)
    assert not moved, "the view moved under the mouse drag (%r)" % _sequence(events)


def test_a_mouse_drag_reaches_an_addons_modal_operator_in_touch(b):
    _mouse_drag_reaches_the_operator(b, s.TOUCH)


def test_a_mouse_drag_reaches_an_addons_modal_operator_in_sharit(b):
    _mouse_drag_reaches_the_operator(b, s.SHARIT)


# ---------------------------------------------------------------------------- one finger, Fingers


def _finger_drag_reaches_the_operator(b, on_the_mesh):
    _, start, end, cube = _start(b)
    if on_the_mesh:
        start = cube
    try:
        events, moved = _gesture(b, lambda: b.drag(start, end, ms=500))
    finally:
        _stop(b)
    assert _got_a_left_drag(events), "a finger drag reached the operator as %r (the view %s)" % (
        _sequence(events), "moved" if moved else "kept still")
    assert not moved, "the view moved under the finger (%r)" % _sequence(events)


def test_a_finger_drag_from_empty_space_reaches_an_addons_modal_operator(b):
    """Working with fingers, a finger drag from empty space reaches the operator."""
    _finger_drag_reaches_the_operator(b, on_the_mesh=False)


def test_a_finger_drag_from_the_mesh_reaches_an_addons_modal_operator(b):
    _finger_drag_reaches_the_operator(b, on_the_mesh=True)


def test_a_fingers_tap_reaches_an_addons_modal_operator(b):
    """Working with fingers, a finger's tap on empty space and on the mesh is a left click the
    operator gets."""
    _, start, _, cube = _start(b)
    try:
        got = [_gesture(b, lambda at=at: b.tap(at, settle=0.2)) for at in (start, cube)]
    finally:
        _stop(b)
    for (events, moved), where in zip(got, ("empty space", "the mesh")):
        assert _press_release(events), "a tap on %s reached the operator as %r" % (
            where, _sequence(events))
        assert not moved, "a tap on %s moved the view" % where


def test_two_fingers_still_navigate_while_an_addons_modal_operator_runs(b):
    view, start, end, _ = _start(b)
    x = (start[0] + end[0]) / 2.0
    y = (start[1] + end[1]) / 2.0
    try:
        events, moved = _gesture(b, lambda: b.two_finger_drag((x, y), (x + 120.0, y)))
        running = b.py(RUNNING)
    finally:
        _stop(b)
    assert moved, "two fingers did not move the view (the operator got %r)" % _sequence(events)
    assert running, "two fingers ended the operator"
    assert not _press_release(events), "two fingers pressed the left button: %r" % (
        _sequence(events),)


# ---------------------------------------------------------------------------- working with the Pencil


def test_working_with_the_pencil_a_finger_still_navigates_while_it_runs(b):
    _, start, end, _ = _start(b, work_with="PENCIL")
    try:
        events, moved = _gesture(b, lambda: b.drag(start, end, ms=500))
    finally:
        _stop(b)
    assert moved, "working with the Pencil a finger no longer navigates (%r)" % _sequence(events)
    assert not _press_release(events), "the finger pressed the left button: %r" % (
        _sequence(events),)


def _pencil_drag_reaches_the_operator(b, work_with):
    _, start, end, _ = _start(b, work_with=work_with)
    try:
        events, moved = _gesture(b, lambda: b.pencil_path([start, end], ms=500))
    finally:
        _stop(b)
    assert _got_a_left_drag(events), "a Pencil drag reached the operator as %r" % _sequence(events)
    assert not moved, "the view moved under the Pencil drag"


def test_a_pencil_drag_reaches_an_addons_modal_operator_working_with_the_pencil(b):
    _pencil_drag_reaches_the_operator(b, "PENCIL")


def test_a_pencil_drag_reaches_an_addons_modal_operator_working_with_fingers(b):
    _pencil_drag_reaches_the_operator(b, "FINGERS")


# ---------------------------------------------------------------------------- Blender's own tools


def test_with_fingers_g_and_a_finger_drag_still_move_the_cube(b):
    try:
        view = mb._setup(b, s.TOUCH)
        _work_with(b, "FINGERS")
        start, end = mb._corner_outside(view)
        b.mouse_move(start)
        location = b.py(LOCATION)
        b.key("g", settle=0.5)
        b.drag(start, end, ms=500)
        time.sleep(0.4)
        moved = b.py(LOCATION) != location
        b.key("ESC", settle=0.3)
    finally:
        b.work_with("PENCIL")
    assert moved, "G and a finger drag did not move the cube"


def test_with_fingers_b_and_a_finger_drag_box_select(b):
    """B's box select (Blender's, not an add-on's): a finger's drag around the cube selects it."""
    try:
        view = mb._setup(b, s.TOUCH)
        _work_with(b, "FINGERS")
        b.py(mb.DESELECT)
        start, end = mb._corner_outside(view)
        b.mouse_move(start)
        rotation = b.py(VIEW3D)
        b.key("b", settle=0.5)
        b.drag(start, end, ms=500)
        time.sleep(0.5)
        selected, moved = b.py(SELECTED), b.py(VIEW3D) != rotation
        b.key("ESC", settle=0.3)
    finally:
        b.work_with("PENCIL")
    assert not moved, "B and a finger drag moved the view (selected %r)" % selected
    assert selected == ["Cube"], "B and a finger drag around the cube selected %r" % selected


KNIFE = ("_o = bpy.data.objects['Cube']\n_o.update_from_editmode()\n"
         "result = [len(_o.data.vertices), [o.bl_idname for o in bpy.context.window.modal_operators]]")


def test_with_fingers_the_knife_cuts_under_a_finger_drag(b):
    """K (`mesh.knife_tool`): Blender's left drag cuts from where it was pressed to where it was
    let go, Return keeps the cut. A finger is that left button, working with fingers."""
    try:
        view = mb._setup(b, s.TOUCH)
        _work_with(b, "FINGERS")
        b.py("bpy.ops.object.mode_set(mode='EDIT')\nresult = 1")
        time.sleep(0.5)
        x0, y0, x1, y1 = view["cube"]
        y = (y0 + y1) / 2.0
        b.mouse_move((x0 - 40.0, y))
        before, rotation = b.py(KNIFE), b.py(VIEW3D)
        b.key("k", settle=0.5)
        assert "MESH_OT_knife_tool" in b.py(KNIFE)[1], "K started no knife: %r" % b.py(KNIFE)
        b.drag((x0 - 40.0, y), (x1 + 40.0, y), ms=700)
        time.sleep(0.4)
        moved = b.py(VIEW3D) != rotation
        b.key("RETURN", settle=0.6)
        after = b.py(KNIFE)
    finally:
        b.work_with("PENCIL")
    assert not moved, "the view moved under the knife's finger drag"
    assert after[0] > before[0], "the finger's drag cut nothing: %r -> %r" % (before, after)
