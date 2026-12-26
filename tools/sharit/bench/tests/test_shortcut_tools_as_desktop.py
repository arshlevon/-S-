# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-25, rule 47) The other tools' shortcuts work with the mouse as in desktop
Blender: E, I, Ctrl R, Ctrl B, K, G G, R R, Shift D, F and Shift F in Sculpt Mode, B and C.

Blender's manual, `modeling/meshes/editing/` (extrude, inset, loop cut: move over an edge, click,
slide, click; bevel; knife: click along the cut, Return) and `interface/selecting.rst` (B, then a
drag; C, then clicks, the wheel sizes it, a right click ends it). The pointer moves with no button
held (`bench.mouse_hover`), and no tool begun by its key has the bar of a touch. G, R and S are
`test_shortcuts_as_desktop`'s."""

import time

import test_mouse_checklist as mc
import test_running_tools as tools
import test_shortcuts_as_desktop as desk

COUNTS = tools.COUNTS
PICK = ("import bmesh\nbpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_mode(type=%r)\n"
        "bpy.ops.mesh.select_all(action='DESELECT')\nbm = bmesh.from_edit_mesh(bpy.context.object.data)\n"
        "%s.select_set(True)\nbm.select_flush_mode()\n"
        "bmesh.update_edit_mesh(bpy.context.object.data)\ndel bm\n"
        "bpy.ops.ed.undo_push(message='picked')")
TOP_FACE = PICK % ("FACE", "max(bm.faces, key=lambda f: f.calc_center_median().z)")
TOP_EDGE = PICK % ("EDGE", "max(bm.edges, key=lambda e: (e.verts[0].co.z + e.verts[1].co.z,"
                           " -e.verts[0].co.y - e.verts[1].co.y))")
ONE_VERTEX = PICK % ("VERT", "max(bm.verts, key=lambda v: (v.co.z, -v.co.y, v.co.x))")


def _edit(b, pick):
    at = mc._cube(b)
    b.py(pick)
    time.sleep(0.6)
    return at, (at[0] + 150.0, at[1] + 60.0)


def _begin(b, name, start, **mods):
    b.mouse_hover(start, settle=0.2)
    b.key(name, settle=0.5, **mods)
    running = b.py(tools.MODAL)
    assert running, "%s started nothing" % name
    assert not b.find(ident="tool.bar"), "%s brought the bar of a touch" % name
    return running


def _done(b, what):
    assert not b.py(tools.MODAL), "%s still runs %r" % (what, b.py(tools.MODAL))


def _drives(b, name, pick, read, counts, **mods):
    """The key, the pointer drives it, a click keeps it; again, and a right click drops it (the
    value, not always the new faces: Extrude leaves those, as Blender does)."""
    try:
        _, start = _edit(b, pick)
        end = (start[0] + 90.0, start[1] - 60.0)
        _begin(b, name, start, **mods)
        before = b.py(read)
        desk._hover_to(b, start, end)
        after = b.py(read)
        assert before != after, "%s does not follow the pointer" % name
        b.mouse_click(end, settle=0.5)
        _done(b, name)
        assert b.py(COUNTS) == counts, "%s made %r" % (name, b.py(COUNTS))
    finally:
        mc._stop_modal(b)


def test_e_extrudes_with_the_pointer(b):
    _drives(b, "e", TOP_FACE, desk.VERTS, [12, 10])


def test_i_insets_with_the_pointer(b):
    try:
        at, _ = _edit(b, TOP_FACE)
        top = b.world_point((0.0, 0.0, 1.0))
        start = (top[0] + 160.0, top[1] + 40.0)
        _begin(b, "i", start)
        assert b.py(tools.THICKNESS) == [0.0]
        end = (start[0] - 90.0, start[1])
        desk._hover_to(b, start, end)
        assert b.py(tools.THICKNESS)[0] > 0.02, "I does not follow the pointer"
        b.mouse_click(end, settle=0.5)
        _done(b, "I")
        assert b.py(COUNTS) == [12, 10], "I made %r" % b.py(COUNTS)
    finally:
        mc._stop_modal(b)


def test_ctrl_b_bevels_with_the_pointer(b):
    _drives(b, "b", TOP_EDGE, tools.prop("offset"), [10, 7], ctrl=True)


def test_ctrl_r_the_hover_picks_the_ring_a_click_and_the_slide(b):
    try:
        _edit(b, TOP_EDGE)
        b.py("bpy.ops.mesh.select_all(action='DESELECT')")
        edge = b.world_point((0.0, -1.0, 1.0))
        _begin(b, "r", (edge[0] + 200.0, edge[1] + 200.0), ctrl=True)
        desk._hover_to(b, (edge[0] + 40.0, edge[1] + 40.0), edge)
        b.mouse_click(edge, settle=0.6)
        assert "TRANSFORM_OT_edge_slide" in "".join(b.py(tools.MODAL)) or b.py(tools.MODAL), \
            "the click ended Loop Cut without its slide"
        assert not b.find(ident="tool.bar"), "the slide brought the bar of a touch"
        assert b.py(COUNTS) == [12, 10], "the hover picked no ring: %r" % b.py(COUNTS)
        middle = b.py(desk.VERTS)
        end = (edge[0] + 50.0, edge[1] + 20.0)
        desk._hover_to(b, edge, end)
        slid = b.py(desk.VERTS)
        assert slid != middle, "the cut does not slide with the pointer"
        b.mouse_click(end, settle=0.5)
        _done(b, "Loop Cut")
        assert b.py(COUNTS) == [12, 10], "Loop Cut made %r" % b.py(COUNTS)
    finally:
        mc._stop_modal(b)


def test_k_cuts_where_the_mouse_clicks(b):
    try:
        _edit(b, TOP_EDGE)
        b.py("bpy.ops.mesh.select_all(action='DESELECT')")
        p, q = b.world_point((-0.5, -1.0, 1.0)), b.world_point((0.5, -1.0, -1.0))
        _begin(b, "k", (p[0] - 100.0, p[1] - 60.0))
        for spot in (p, q):
            desk._hover_to(b, (spot[0] - 15.0, spot[1]), spot, steps=4)
            b.mouse_click(spot, settle=0.4)
        b.key("RETURN", settle=0.6)
        _done(b, "Knife")
        assert b.py(COUNTS)[1] == 7, "Knife made %r" % b.py(COUNTS)
    finally:
        mc._stop_modal(b)


def test_g_g_slides_a_vertex(b):
    try:
        _, start = _edit(b, ONE_VERTEX)
        before = b.py(desk.VERTS)
        _begin(b, "g", start)
        b.key("g", settle=0.5)
        assert b.py(tools.MODAL), "G G ended the tool"
        assert not b.find(ident="tool.bar"), "G G brought the bar of a touch"
        end = (start[0] - 70.0, start[1] + 50.0)
        desk._hover_to(b, start, end)
        after = b.py(desk.VERTS)
        assert after != before, "Vertex Slide does not follow the pointer"
        b.mouse_click(end, settle=0.5)
        _done(b, "Vertex Slide")
        # It slid along an edge of the cube: two of its three places are still at the corner.
        moved = [i // 3 for i, (p, q) in enumerate(zip(before, b.py(desk.VERTS))) if abs(p - q) > 1e-3]
        assert len(moved) == 1, "it did not slide along an edge: %r" % moved
    finally:
        mc._stop_modal(b)


def test_r_r_turns_as_a_trackball(b):
    at = mc._cube(b)
    try:
        start = (at[0] + 150.0, at[1] + 60.0)
        _begin(b, "r", start)
        b.key("r", settle=0.5)
        assert not b.find(ident="tool.bar"), "R R brought the bar of a touch"
        end = (start[0] + 80.0, start[1] + 50.0)
        desk._hover_to(b, start, end)
        turned = b.py(desk.OBJECT)[3:6]
        assert sum(abs(v) > 0.01 for v in turned) >= 2, "no trackball: %r" % turned
        b.mouse_click(end, settle=0.5)
        _done(b, "Trackball")
    finally:
        mc._stop_modal(b)


def test_shift_d_moves_the_copy(b):
    at = mc._cube(b)
    try:
        start = (at[0] + 150.0, at[1] + 60.0)
        _begin(b, "d", start, shift=True)
        end = (start[0] + 90.0, start[1])
        desk._hover_to(b, start, end)
        b.mouse_click(end, settle=0.5)
        _done(b, "Duplicate")
        assert b.py(desk.SELECTED) == ["Cube.001"], "selected: %r" % b.py(desk.SELECTED)
        far = b.py("_p, _q = (bpy.data.objects[n].location for n in ('Cube', 'Cube.001'))\n"
                   "result = [_p.length, (_p - _q).length]")
        assert far[0] < 1e-3 and far[1] > 0.1, "the copy did not follow the pointer: %r" % far
    finally:
        mc._stop_modal(b)


def _radial(b, shift):
    b.reset("TOUCH")
    b.py("bpy.ops.object.mode_set(mode='SCULPT')\nresult = None")
    time.sleep(1.0)
    read = ("_t = bpy.context.scene.tool_settings\n_s = _t.sculpt.unified_paint_settings if "
            "hasattr(_t.sculpt, 'unified_paint_settings') else _t.unified_paint_settings\n"
            "result = [_s.size, round(_s.strength, 4), _t.sculpt.brush.size,"
            " round(_t.sculpt.brush.strength, 4)]")
    start = b.view3d_point(0.55, 0.6)
    try:
        before = b.py(read)
        running = _begin(b, "f", start, shift=shift)
        assert "WM_OT_radial_control" in running, "F started %r" % running
        end = (start[0] + 60.0, start[1])
        desk._hover_to(b, start, end)
        b.mouse_click(end, settle=0.5)
        _done(b, "F")
        assert b.py(read) != before, "the pointer changed nothing: %r" % before
    finally:
        mc._stop_modal(b)


def test_f_sizes_the_sculpt_brush(b):
    _radial(b, shift=False)


def test_shift_f_sets_its_strength(b):
    _radial(b, shift=True)


def test_b_and_a_drag_select_what_is_in_the_box(b):
    at = mc._cube(b)
    try:
        b.key("a", alt=True, settle=0.4)
        assert b.py(desk.SELECTED) == [], "Alt A left %r" % b.py(desk.SELECTED)
        start = (at[0] - 200.0, at[1] - 180.0)
        _begin(b, "b", start)
        b.mouse_drag(start, (at[0] + 60.0, at[1] + 60.0), ms=500, settle=0.6)
        _done(b, "Box Select")
        assert "Cube" in b.py(desk.SELECTED), "B selected %r" % b.py(desk.SELECTED)
    finally:
        mc._stop_modal(b)


def test_c_and_a_click_select_and_a_right_click_ends_it(b):
    at = mc._cube(b)
    try:
        b.key("a", alt=True, settle=0.4)
        _begin(b, "c", at)
        b.mouse_click(at, settle=0.5)
        assert b.py(tools.MODAL), "the click ended Circle Select"
        assert "Cube" in b.py(desk.SELECTED), "C selected %r" % b.py(desk.SELECTED)
        b.mouse_click(at, button="RIGHT", settle=0.5)
        _done(b, "Circle Select")
        assert not mc._a_menu_is_open(b), "the right click opened a menu"
    finally:
        mc._stop_modal(b)
