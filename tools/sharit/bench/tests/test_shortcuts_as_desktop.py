# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-25, rule 47) A shortcut and the mouse work as in desktop Blender.

The user, with a mouse and a keyboard: "when I press G to move, in Desktop Blender, it just starts
moving. In mine, it gives me a bunch of options ... When I use the shortcut and the mouse, it should
behave exactly like desktop, not in a new way."

Blender's manual (`scene_layout/object/editing/transform/move.rst` and `control/`): G, R or S, move
the mouse, a left click or Return confirms, a right click or Esc cancels; X, Y, Z lock an axis, a
typed number is the amount, Shift is precise, Ctrl snaps, the wheel sizes proportional editing.

A tool begun by a key or with a mouse gets no bar. Until a finger lands: then the bar comes. A tool
begun by a finger or the Pencil from a menu is `test_running_tools`' own.

The hover goes as UIKit's does (`bench.mouse_hover`), the clicks as UIKit's pointer touches."""

import threading
import time

import test_mouse_checklist as mc
import test_mouse_in_canvases as canvases
import test_running_tools as tools

OBJECT = ("_o = bpy.data.objects['Cube']\n"
          "result = [round(v, 4) for v in list(_o.location) + list(_o.rotation_euler) + list(_o.scale)]")
# Read from a BMesh of the test's own, never from the one a tool works on: for a loop's Python object
# Blender adds a layer to the BMesh and frees it again, which moves every block of loop data, and a
# transform of UVs keeps pointers into them (`transform_convert_mesh_uv.cc`). It then moved the old
# memory and the UVs stood still, now and then (LAND74, 12-25).
OWN_BMESH = ("import bmesh\n_o = bpy.context.object\n_o.update_from_editmode()\n"
             "_bm = bmesh.new()\n_bm.from_mesh(_o.data)\n")
VERTS = OWN_BMESH + "result = [round(c, 4) for v in _bm.verts for c in v.co]\n_bm.free()"
UVS = (OWN_BMESH + "_l = _bm.loops.layers.uv.active\n"
       "result = [round(c, 4) for f in _bm.faces for l in f.loops for c in l[_l].uv]\n_bm.free()")
CURVES = ("from bpy_extras import anim_utils\n_d = bpy.data.objects['Cube'].animation_data\n"
          "_b = anim_utils.action_get_channelbag_for_slot(_d.action, _d.action_slot)\n"
          "result = [round(c, 3) for f in _b.fcurves for k in f.keyframe_points for c in k.co]")
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"
PLACE = ("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchToolPlace\n"
         "_f.restype = ctypes.c_char_p\nresult = _f().decode('utf-8')")
TOOLS = {"g": "TRANSFORM_OT_translate", "r": "TRANSFORM_OT_rotate", "s": "TRANSFORM_OT_resize"}


def _hover_to(b, start, end, steps=8):
    """The pointer goes there with no button held."""
    for i in range(1, steps + 1):
        f = i / float(steps)
        b.mouse_hover((start[0] + (end[0] - start[0]) * f, start[1] + (end[1] - start[1]) * f),
                      settle=0.03)
    time.sleep(0.25)


def _press(b, name, tool, start):
    """The pointer rests at `start`, then the key: the tool runs, with no bar."""
    # (Taken: a menu still closing over the editor keeps the pointer from it, and the key would go
    # to the editor the pointer was over before.)
    AT_THE_KEY.update(state=b.py(STATE), place=None)  # (Before the hover: nothing between it and the key.)
    b.wait_until(lambda: b.mouse_hover(start, settle=0.2), what="the pointer over the editor")
    b.key(name, settle=0.5)
    AT_THE_KEY["place"] = b.py(PLACE)
    assert b.py(tools.MODAL) == [tool], "%s runs %r" % (name, b.py(tools.MODAL))
    assert not b.find(ident="tool.bar"), "%s brought the bar of a touch" % name


STATE = ("_o = bpy.context.view_layer.objects.active\n"
         "result = {'object': _o and _o.name, 'mode': _o and _o.mode}\n"
         "if _o and _o.mode == 'EDIT' and _o.type == 'MESH':\n"
         "    _o.update_from_editmode()\n"
         "    result.update(mesh=_o.data.name, uv_map=getattr(_o.data.uv_layers.active, 'name', None),\n"
         "                  faces_selected=_o.data.total_face_sel,\n"
         "                  sync=bpy.context.tool_settings.use_uv_select_sync,\n"
         "                  corner=[round(c, 4) for c in _o.data.vertices[0].co])\n"
         "elif _o:\n"
         "    result['at'] = [round(v, 4) for v in _o.location]")
AT_THE_KEY = {}


def _where(b):
    """For a failure's text. What was selected at the key and what is now (`corner`: moved, the tool
    ran in the 3D view); the area and region the tool was begun in (`eSpace_Type`: 1 the 3D view, 2
    the Graph Editor, 6 the UV Editor) and Blender's cursor, just after the key and now."""
    return "at the key %s, %s; now %s, %s" % (AT_THE_KEY.get("state"), AT_THE_KEY.get("place"),
                                              b.py(STATE), b.py(PLACE))


def _far(p, q):
    assert p and q, "nothing to compare: %d and %d values" % (len(p), len(q))
    return max(abs(x - y) for x, y in zip(p, q))


def _follows_and_ends(b, name, read, start, by=(90.0, -50.0), tool=None):
    """The key; no jump; it follows the pointer; a right click and Esc put it back; a left click
    keeps it."""
    tool = tool or TOOLS[name]
    end = (start[0] + by[0], start[1] + by[1])
    before = b.py(read)
    for way in ("right click", "Esc", "left click"):
        _press(b, name, tool, start)
        assert _far(b.py(read), before) < 1e-3, "%s: it moved before the pointer did" % name
        _hover_to(b, start, (start[0] + 1.0, start[1]), steps=1)
        first = _far(b.py(read), before)
        _hover_to(b, start, end)
        moved = b.py(read)
        whole = _far(moved, before)
        # (Late, or lost: no hover more, so a move that was lost never comes. LAND74, 12-25: G and
        # then R stood still once each in the UV Editor, and nothing said which.)
        since = time.time()
        while whole <= 0.02 and time.time() - since < 3.0:
            time.sleep(0.1)
            moved = b.py(read)
            whole = _far(moved, before)
            if whole > 0.02:
                late = time.time() - since + 0.25
                print("LATE", name, way, "by", round(late, 2), "s")
        print("FOLLOWS", name, way, "first", round(first, 4), "whole", round(whole, 4))
        assert whole > 0.02, "%s does not follow the pointer (%s): %s" % (name, way, _where(b))
        assert first < 0.2 * whole, "%s jumped at the first move: %r of %r" % (name, first, whole)
        if way == "Esc":
            b.key("ESC", settle=0.5)
        else:
            b.mouse_click(end, button="RIGHT" if way == "right click" else "LEFT", settle=0.5)
        assert not b.py(tools.MODAL), "a %s does not end %s" % (way, name)
        now = b.py(read)
        if way == "left click":
            assert _far(now, moved) < 0.1 * whole, "the click changed %s: %r, %r" % (name, moved, now)
        else:
            assert _far(now, before) < 1e-3, "a %s does not put %s back" % (way, name)
    assert not mc._a_menu_is_open(b), "a menu opened"


def _in_object_mode(b, name):
    at = mc._cube(b)
    try:
        _follows_and_ends(b, name, OBJECT, (at[0] + 150.0, at[1] + 60.0))
        assert b.py(SELECTED) == ["Cube"], "the click selected %r" % b.py(SELECTED)
    finally:
        mc._stop_modal(b)


def test_g_in_object_mode(b):
    _in_object_mode(b, "g")


def test_r_in_object_mode(b):
    _in_object_mode(b, "r")


def test_s_in_object_mode(b):
    _in_object_mode(b, "s")


def test_g_r_s_in_edit_mode(b):
    at = mc._cube(b)
    try:
        b.py("bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')")
        time.sleep(0.6)
        for name in "grs":
            _follows_and_ends(b, name, VERTS, (at[0] + 150.0, at[1] + 60.0))
        assert b.py("result = bpy.context.object.data.total_vert_sel") == 8, "the click selected"
    finally:
        mc._stop_modal(b)


def test_g_follows_the_pointer_point_for_point(b):
    """The Cube goes as far on screen as the pointer does."""
    at = mc._cube(b)
    try:
        start, by = (at[0] + 150.0, at[1] + 60.0), (80.0, -60.0)
        _press(b, "g", TOOLS["g"], start)
        _hover_to(b, start, (start[0] + by[0], start[1] + by[1]))
        now = b.world_point(tuple(b.py(OBJECT)[:3]))
        gone = (now[0] - at[0], now[1] - at[1])
        assert _far(gone, by) < 4.0, "the Cube went %r with the pointer's %r" % (gone, by)
    finally:
        mc._stop_modal(b)


def _modifier(b, name, down):
    usage, bit = b.MODIFIERS[name]
    b._keyboard(["%s %d %d - -" % ("down" if down else "up", usage, bit if down else 0)])
    time.sleep(0.2)


def test_axis_number_precision_and_snap(b):
    at = mc._cube(b)
    start = (at[0] + 150.0, at[1] + 60.0)
    try:
        for i, name in enumerate("xyz"):
            _press(b, "g", TOOLS["g"], start)
            b.key(name)
            _hover_to(b, start, (start[0] + 90.0, start[1] - 50.0))
            place = b.py(OBJECT)[:3]
            assert abs(place[i]) > 0.02 and sum(abs(v) > 1e-3 for v in place) == 1, \
                "G %s: %r" % (name.upper(), place)
            b.key("ESC", settle=0.4)
        _press(b, "g", TOOLS["g"], start)
        b.key("x")
        b.key("2")
        b.key("RETURN", settle=0.5)
        assert b.py(OBJECT)[:3] == [2.0, 0.0, 0.0], "G X 2 Return: %r" % b.py(OBJECT)[:3]
        b.key("z", ctrl=True, settle=0.6)
        assert b.py(OBJECT)[:3] == [0.0, 0.0, 0.0], "undo: %r" % b.py(OBJECT)[:3]

        _press(b, "g", TOOLS["g"], start)
        b.key("x")
        middle, end = (start[0] + 80.0, start[1]), (start[0] + 160.0, start[1])
        _hover_to(b, start, middle)
        plain = b.py(OBJECT)[0]
        _modifier(b, "shift", True)
        _hover_to(b, middle, end)
        fine = b.py(OBJECT)[0] - plain
        _modifier(b, "shift", False)
        b.key("ESC", settle=0.4)
        assert 0.03 < fine / plain < 0.25, "Shift: %r after %r" % (fine, plain)

        _press(b, "g", TOOLS["g"], start)
        b.key("x")
        _modifier(b, "ctrl", True)
        seen = []
        for x in (37.0, 53.0, 71.0, 97.0):
            _hover_to(b, start, (start[0] + x, start[1]), steps=2)
            seen.append(b.py(OBJECT)[0])
        _modifier(b, "ctrl", False)
        assert all(abs(v * 10.0 - round(v * 10.0)) < 1e-3 for v in seen) and any(seen), \
            "Ctrl does not snap: %r" % seen
    finally:
        for name in ("shift", "ctrl"):
            _modifier(b, name, False)
        mc._stop_modal(b)


def test_the_wheel_sizes_proportional_editing(b):
    at = mc._cube(b)
    size = ("_t = bpy.context.scene.tool_settings\n"
            "result = getattr(_t, 'proportional_distance', None) or _t.proportional_size")
    try:
        b.py("bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')\n"
             "bpy.context.scene.tool_settings.use_proportional_edit = True")
        time.sleep(0.6)
        start = (at[0] + 150.0, at[1] + 60.0)
        _press(b, "g", TOOLS["g"], start)
        _hover_to(b, start, (start[0] + 20.0, start[1]))
        before = b.py(size)
        end = (start[0] + 20.0, start[1])
        b.wheel(end, steps=2, settle=0.4)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "the wheel ended the move"
        b.mouse_click(end, settle=0.5)  # (Blender keeps the size when the tool ends.)
        assert b.py(size) != before, "the wheel left the proportional size at %r" % before
    finally:
        mc._stop_modal(b)
        b.py("bpy.context.scene.tool_settings.use_proportional_edit = False\nresult = None")


def _in_a_canvas(b, label, read, by):
    b.reset("TOUCH")
    try:
        view = canvases._open(b, label)
        if label == "Graph Editor":
            b.py("bpy.context.view_layer.objects.active.select_set(True)\n"
                 "from bpy_extras import anim_utils\n_d = bpy.data.objects['Cube'].animation_data\n"
                 "_b = anim_utils.action_get_channelbag_for_slot(_d.action, _d.action_slot)\n"
                 "for _f in _b.fcurves:\n    _f.select = True\n    for _k in _f.keyframe_points:\n"
                 "        _k.select_control_point = _k.select_left_handle = "
                 "_k.select_right_handle = True\nresult = None")
        time.sleep(0.6)
        # (Where it stands once the drawer has come to rest: read twice the same.)
        last = [view]

        def _rests():
            was, last[0] = last[0], canvases._read(b, label)
            time.sleep(0.3)
            return was["rect"] == last[0]["rect"]

        b.wait_until(_rests, what="the drawer at rest")
        view = last[0]
        for name in "grs":
            _follows_and_ends(b, name, read, canvases._at(view, 0.65, 0.6), by=by)
    finally:
        mc._stop_modal(b)


def test_g_r_s_in_the_uv_editor(b):
    _in_a_canvas(b, "UV Editor", UVS, (60.0, -30.0))


def test_g_r_s_in_the_graph_editor(b):
    _in_a_canvas(b, "Graph Editor", CURVES, (60.0, -30.0))


def _again_and_again(b, one, times):
    """Every round runs, whatever the one before it did; the failures are counted at the end. (The
    UV Editor's test failed twice in LAND74's build, and never in a clone's.)"""
    failed = []
    for n in range(1, times + 1):
        try:
            one(b)
        except AssertionError as error:
            failed.append("round %d: %s" % (n, error))
            print("ROUND", failed[-1], flush=True)
    assert not failed, "%d of %d rounds failed; %s" % (len(failed), times, failed[0])


def test_the_uv_editor_ten_times(b):
    _again_and_again(b, test_g_r_s_in_the_uv_editor, 10)


def test_the_graph_editor_five_times(b):
    _again_and_again(b, test_g_r_s_in_the_graph_editor, 5)


test_the_uv_editor_ten_times.only_named = True
test_the_graph_editor_five_times.only_named = True


def test_over_a_native_control_it_goes_on(b):
    """The pointer over the tool column and a click there are the running tool's, as in Blender."""
    at = mc._cube(b)
    try:
        start = (at[0] + 150.0, at[1] + 60.0)
        cursor = b.one(ident="builtin.cursor").center
        tool = ("result = bpy.context.workspace.tools.from_space_view3d_mode('OBJECT').idname")
        was = b.py(tool)
        _press(b, "g", TOOLS["g"], start)
        _hover_to(b, start, cursor)
        moved = b.py(OBJECT)
        assert _far(moved, [0.0] * 6 + [1.0] * 3) > 0.5, "it stopped at the tool column: %r" % moved
        b.mouse_click(cursor, settle=0.5)
        assert not b.py(tools.MODAL), "the click over the tool column did not confirm"
        assert b.py(tool) == was, "the click picked a tool"
    finally:
        mc._stop_modal(b)


def test_begun_with_the_mouse_from_the_menu_it_has_no_bar_and_no_jump(b):
    """The menu's rows by mouse clicks, Scale: as desktop, from where the pointer stands."""
    mc._cube(b)
    try:
        b.mouse_click(b.one(text="View, Select, Add, Object", cls="SKButton"))
        b.mouse_click(b.wait_for(text="Object", cls="SKOverlayRowCell"))
        time.sleep(0.6)
        b.mouse_click(b.wait_for(text="Transform", cls="SKOverlayRowCell"))
        time.sleep(0.6)
        row = b.wait_for(text="Move", cls="SKOverlayRowCell").center
        b.mouse_click(row, settle=0.6)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "Move runs %r" % b.py(tools.MODAL)
        assert not b.find(ident="tool.bar"), "a mouse's pick brought the bar"
        b.mouse_hover((row[0] + 2.0, row[1]), settle=0.3)
        first = _far(b.py(OBJECT)[:3], [0.0] * 3)
        _hover_to(b, row, (row[0] + 100.0, row[1] + 60.0))
        whole = _far(b.py(OBJECT)[:3], [0.0] * 3)
        assert whole > 0.1 and first < 0.2 * whole, "it jumped: %r of %r" % (first, whole)
    finally:
        mc._stop_modal(b)


def test_the_pencil_with_a_key_hovers_and_taps(b):
    at = mc._cube(b)
    try:
        start = (at[0] + 150.0, at[1] + 60.0)
        b.mouse_hover(start, height=0.5, settle=0.2)
        b.key("g", settle=0.5)
        assert not b.find(ident="tool.bar"), "a key and the Pencil brought the bar"
        end = (start[0] + 80.0, start[1] - 40.0)
        b.mouse_hover(end, height=0.5, settle=0.4)
        moved = b.py(OBJECT)
        assert _far(moved[:3], [0.0] * 3) > 0.1, "the Pencil's hover does not drive it"
        b.pencil_tap(end, settle=0.5)
        assert not b.py(tools.MODAL), "the Pencil's tap does not confirm"
        assert _far(b.py(OBJECT), moved) < 0.05, "the tap moved it"
    finally:
        mc._stop_modal(b)


def test_a_finger_that_lands_brings_the_bar(b):
    """In Touch mode (in Pencil mode it is the hand that rests: the test further down)."""
    at = mc._cube(b)
    try:
        b.work_with("FINGERS")
        start = (at[0] + 150.0, at[1] + 60.0)
        _press(b, "g", TOOLS["g"], start)
        _hover_to(b, start, (start[0] + 40.0, start[1]))
        held = b.py(OBJECT)
        b.tap((at[0] - 150.0, at[1] + 120.0), settle=0.6)
        b.wait_for(ident="tool.bar")
        assert b.py(tools.MODAL) == [TOOLS["g"]], "the finger ended the move"
        landed = b.py(OBJECT)
        assert _far(landed, held) < 1e-3, "the finger's landing moved it: %r, %r" % (held, landed)
        b.drag((at[0] - 150.0, at[1] + 120.0), (at[0] - 50.0, at[1] + 120.0), settle=0.4)
        assert _far(b.py(OBJECT), held) > 0.1, "the finger's drag does not move it"
        b.tap(b.one(ident="tool.confirm"), settle=0.5)
        assert not b.py(tools.MODAL), "Confirm did not end it"
    finally:
        mc._stop_modal(b)
        b.work_with(b.WORK_WITH)


def _slides_and_rests(at, until, finger=1):
    """A finger that lands, slides 30 points and lies still. (One that never moves is a hold after
    half a second: the menu opens, and the keys are the menu's.)"""
    return ([(0, finger, "b", at[0], at[1])] +
            [(20 * i, finger, "m", at[0] + 5.0 * i, at[1]) for i in range(1, 7)] +
            [(until, finger, "e", at[0] + 30.0, at[1])])


def _key_beside(b, usage, name):
    """A key while a touch script plays (`bench.key` waits for the script's end)."""
    b.py("import ctypes\n_f = ctypes.CDLL(None).GHOST_iosBenchKey\n_f.restype = ctypes.c_bool\n"
         "_f.argtypes = [ctypes.c_long, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]\n"
         "for _down in (True, False):\n    _f(%d, %r, %r, 0, _down)" % (usage, name, name))


def _hover_beside(b, where):
    """The pointer's hover while a touch script plays."""
    return b.py("import ctypes\n_f = ctypes.CDLL(None).GHOST_iosBenchPointer\n"
                "_f.restype = ctypes.c_int\n"
                "_f.argtypes = [ctypes.c_char_p, ctypes.c_float, ctypes.c_float, ctypes.c_int,"
                " ctypes.c_float, ctypes.c_float, ctypes.c_uint32]\n"
                "result = _f(b'hover', %r, %r, 0, 0.0, 0.0, 0)" % (float(where[0]), float(where[1])))


def test_a_finger_that_rests_before_the_key_does_nothing_to_the_tool(b):
    """A hand on the glass before G: no bar, the mouse moves the Cube, and the finger's lift neither
    moves it nor ends the tool. (One that lands during the tool: the test above.)"""
    at = mc._cube(b)
    start = (at[0] + 150.0, at[1] + 60.0)
    finger = threading.Thread(target=b.touch,
                              args=(_slides_and_rests((at[0] - 180.0, at[1] + 150.0), 9000),))
    try:
        finger.start()
        time.sleep(1.5)
        assert _hover_beside(b, start) == 1, "the hover is not taken beside the finger"
        time.sleep(0.2)
        _key_beside(b, 10, b"g")
        time.sleep(0.6)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "G runs %r" % b.py(tools.MODAL)
        assert _far(b.py(OBJECT)[:3], [0.0] * 3) < 1e-3, "it moved before the pointer did"
        for i in range(1, 9):
            _hover_beside(b, (start[0] + 10.0 * i, start[1]))
            time.sleep(0.03)
        time.sleep(0.25)
        moved = b.py(OBJECT)
        assert _far(moved[:3], [0.0] * 3) > 0.1, "it does not follow the pointer: %s" % b.py(PLACE)
        assert finger.is_alive(), "the finger had lifted before the end"
        finger.join()
        time.sleep(0.5)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "the finger's lift ended the move"
        assert _far(b.py(OBJECT), moved) < 1e-3, "the finger's lift moved it: %r" % b.py(OBJECT)[:3]
        assert not b.find(ident="tool.bar"), "the resting finger brought the bar"
        b.key("ESC", settle=0.4)
        assert _far(b.py(OBJECT)[:3], [0.0] * 3) < 1e-3, "Esc does not put it back"
    finally:
        finger.join()
        mc._stop_modal(b)


def test_in_pencil_mode_a_hand_that_lands_does_nothing_to_the_tool(b):
    """Working with the Pencil a finger's touch is the hand's: its tap, hold and drag bring no bar,
    move nothing and end nothing, and the mouse goes on."""
    at = mc._cube(b)
    try:
        b.work_with("PENCIL")
        start, hand = (at[0] + 150.0, at[1] + 60.0), (at[0] - 180.0, at[1] + 120.0)
        _press(b, "g", TOOLS["g"], start)
        _hover_to(b, start, (start[0] + 40.0, start[1]))
        held = b.py(OBJECT)
        assert _far(held[:3], [0.0] * 3) > 0.05, "it does not follow the pointer"
        for what, act in (("tap", lambda: b.tap(hand, settle=0.6)),
                          ("hold", lambda: b.touch([(0, 1, "b", hand[0], hand[1]),
                                                    (1200, 1, "e", hand[0], hand[1])])),
                          ("drag", lambda: b.drag(hand, (hand[0] + 100.0, hand[1]), settle=0.6))):
            act()
            time.sleep(0.4)
            assert b.py(tools.MODAL) == [TOOLS["g"]], "the hand's %s ended the move" % what
            assert not b.find(ident="tool.bar"), "the hand's %s brought the bar" % what
            assert _far(b.py(OBJECT), held) < 1e-3, "the hand's %s moved it" % what
        _hover_to(b, (start[0] + 40.0, start[1]), (start[0] + 120.0, start[1]))
        assert _far(b.py(OBJECT), held) > 0.1, "the mouse does not go on: %s" % b.py(PLACE)
        b.mouse_click((start[0] + 120.0, start[1]), settle=0.5)
        assert not b.py(tools.MODAL), "the click does not end it"
    finally:
        mc._stop_modal(b)
        b.work_with(b.WORK_WITH)


DRAWS = ("_n = bpy.app.driver_namespace\n"
         "if _n.get('sharit_draws') is None:\n"
         "    _n['sharit_draws'] = [0]\n"
         "    _n['sharit_draws_h'] = bpy.types.SpaceView3D.draw_handler_add(\n"
         "        lambda c=_n['sharit_draws']: c.__setitem__(0, c[0] + 1), (), 'WINDOW', 'POST_PIXEL')\n"
         "result = _n['sharit_draws'][0]")
DRAWS_END = ("_n = bpy.app.driver_namespace\n"
             "if _n.get('sharit_draws') is not None:\n"
             "    bpy.types.SpaceView3D.draw_handler_remove(_n['sharit_draws_h'], 'WINDOW')\n"
             "    _n['sharit_draws'] = None\nresult = None")


def test_a_hover_over_a_canvas_costs_the_3d_view_no_redraw(b):
    """Resting or crossing, by the mouse and by the Pencil."""
    b.reset("TOUCH")
    try:
        view = canvases._open(b, "UV Editor")
        time.sleep(1.0)
        for height in (0.0, 0.5):
            start, end = canvases._at(view, 0.3, 0.4), canvases._at(view, 0.7, 0.6)
            b.mouse_hover(start, height=height, settle=0.6)
            before = b.py(DRAWS)
            time.sleep(1.0)
            idle = b.py(DRAWS) - before
            before = b.py(DRAWS)
            for i in range(40):
                f = i / 39.0
                b.mouse_hover((start[0] + (end[0] - start[0]) * f,
                               start[1] + (end[1] - start[1]) * f), height=height, settle=0.02)
            crossing = b.py(DRAWS) - before
            before = b.py(DRAWS)
            for _ in range(20):
                b.mouse_hover(end, height=height, settle=0.02)
            resting = b.py(DRAWS) - before
            print("DRAWS height", height, "idle", idle, "crossing", crossing, "resting", resting)
            assert crossing <= idle + 3 and resting <= idle + 3, \
                "the 3D view drew %d and %d times (idle %d)" % (crossing, resting, idle)
    finally:
        b.py(DRAWS_END)


def test_a_resting_hover_shows_nothing_of_blenders(b):
    """The pointer resting over a canvas raises no tooltip and no highlight of Blender's own
    drawing: what shows of Blender is the same as before."""
    b.reset("TOUCH")
    view = canvases._open(b, "UV Editor")
    time.sleep(1.0)
    seen = sorted((r["area"], r["region"]) for r in b.blender_drawn())
    for height in (0.0, 0.5):
        b.mouse_hover(canvases._at(view, 0.4, 0.4), height=height, settle=0.1)
        b.mouse_hover(canvases._at(view, 0.6, 0.6), height=height, settle=1.6)
        now = sorted((r["area"], r["region"]) for r in b.blender_drawn())
        assert now == seen, "Blender's own drawing shows: %r, was %r" % (now, seen)


def test_a_tool_begun_by_touch_with_another_finger_down_has_the_bar(b):
    """The other way round is as before: begun from the menu by a finger while one rests on the
    view, a tool has its bar, and the resting finger's lift ends nothing."""
    at = mc._cube(b)
    rest = (at[0] + 100.0, at[1] + 200.0)
    try:
        # Where the menus' rows stand, then the same taps again beside the resting finger.
        taps = [b.one(text="View, Select, Add, Object", cls="SKButton").center]
        for name in ("Object", "Transform", "Move"):
            b.tap(taps[-1], settle=0.6)
            taps.append(b.wait_for(text=name, cls="SKOverlayRowCell").center)
        mc._close_menus(b)
        b.wait_gone(cls="SKOverlayRowCell")
        script = _slides_and_rests(rest, 8000, finger=2)
        for i, p in enumerate(taps):
            script += [(1200 + 1300 * i, 1, "b", p[0], p[1]), (1270 + 1300 * i, 1, "e", p[0], p[1])]
        b.touch(sorted(script, key=lambda s: s[0]))
        time.sleep(0.5)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "Move runs %r" % b.py(tools.MODAL)
        b.wait_for(ident="tool.bar")
        before = b.py(OBJECT)
        b.drag((at[0] - 150.0, at[1] + 120.0), (at[0] - 50.0, at[1] + 120.0), settle=0.4)
        assert _far(b.py(OBJECT), before) > 0.1, "the finger's drag does not move it"
        b.tap(b.one(ident="tool.confirm"), settle=0.5)
        assert not b.py(tools.MODAL), "Confirm did not end it"
    finally:
        mc._stop_modal(b)


def test_a_resting_finger_does_nothing_to_a_tool_begun_by_the_mouse(b):
    """A finger that lay on the glass before the mouse picked Move brings no bar, and its lift is no
    click."""
    at = mc._cube(b)
    rest = (at[0] + 100.0, at[1] + 200.0)
    try:
        taps = [b.one(text="View, Select, Add, Object", cls="SKButton").center]
        for name in ("Object", "Transform", "Move"):
            b.tap(taps[-1], settle=0.6)
            taps.append(b.wait_for(text=name, cls="SKOverlayRowCell").center)
        mc._close_menus(b)
        b.wait_gone(cls="SKOverlayRowCell")
        script = _slides_and_rests(rest, 8000, finger=2)
        for i, p in enumerate(taps):
            script += [(1200 + 1300 * i, 1, "b", p[0], p[1], "p1"),
                       (1270 + 1300 * i, 1, "e", p[0], p[1], "p1")]
        b.touch(sorted(script, key=lambda s: s[0]))
        time.sleep(0.5)
        assert b.py(tools.MODAL) == [TOOLS["g"]], "Move runs %r" % b.py(tools.MODAL)
        assert not b.find(ident="tool.bar"), "the resting finger brought the bar"
        assert _far(b.py(OBJECT)[:3], [0.0] * 3) < 0.05, "the finger moved it: %r" % b.py(OBJECT)[:3]
        _hover_to(b, taps[-1], (taps[-1][0] + 90.0, taps[-1][1] + 60.0))
        assert _far(b.py(OBJECT)[:3], [0.0] * 3) > 0.1, "it does not follow the pointer"
    finally:
        mc._stop_modal(b)
