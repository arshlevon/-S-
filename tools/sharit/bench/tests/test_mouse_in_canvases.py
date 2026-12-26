# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, 1.06 M6 / A21) A mouse's middle and right buttons in Touch's 2D editors,
as in Blender on a Mac.

These editors' main region is a native canvas, which took the left button and the wheel only.
Blender's manual (Preferences > Keymap, "Select with Mouse Button"): with the left button
selecting, "RMB opens the context menu". Its keymap (`blender_default.py`): a middle drag is
`view2d.pan` (`image.view_pan` in the Image and UV Editors), with Ctrl `view2d.zoom`
(`image.view_zoom`); the right button's press calls the editor's context menu, which Touch shows
as its native menu; while a move runs it cancels the move.

Each editor is picked in the drawer by its name's menu, as a finger does; the mouse's presses go
through UIKit's own pointer touches (`bench.mouse_click`, `mouse_drag`)."""

import time

import test_canvas_touches as touches
import test_drawer_headers_anim as anim
import test_drawer_name_picks as names
import test_mouse_checklist as mc
import test_mouse_middle_and_menus as mm

# The label in the drawer's menu: its ui_type, a row of its context menu (None: not asked).
EDITORS = {
    "Dope Sheet": ("DOPESHEET", "Copy"),
    "Timeline": ("TIMELINE", None),
    "Graph Editor": ("FCURVES", "Copy"),
    "Nonlinear Animation": ("NLA_EDITOR", "Rename..."),
    "Video Sequencer": ("SEQUENCE_EDITOR", "Paste"),
    "Shader Editor": ("ShaderNodeTree", "Paste"),
    "UV Editor": ("UV", "Unwrap"),
    "Image Editor": ("IMAGE_EDITOR", None),
}
READ = ("_s = %r\n"
        "_w = bpy.context.window\n"
        "_a = [a for a in _w.screen.areas if a.ui_type == %r and a.width > 100 and a.height > 40\n"
        "      and 0 <= a.x < _w.width and a.y >= 0]\n"
        "_r = [r for r in _a[0].regions if r.type == 'WINDOW'][0] if _a else None\n"
        "result = None if _r is None else {\n"
        "    'rect': [_r.x / _s, (_w.height - _r.y - _r.height) / _s, _r.width / _s, _r.height / _s],\n"
        "    'low': list(_r.view2d.region_to_view(0, 0)),\n"
        "    'high': list(_r.view2d.region_to_view(_r.width, _r.height))}")
PREPARE = ("_o = bpy.data.objects['Cube']\n"
           "bpy.context.view_layer.objects.active = _o\n"
           "_o.select_set(True)\n"
           "_sc = bpy.context.scene\n"
           "_sc.sequence_editor_create()\n"
           "bpy.context.workspace.sequencer_scene = _sc\n"
           "for _f in (1, 40):\n"
           "    _o.location.x = _f / 40.0\n"
           "    _o.keyframe_insert('location', frame=_f)")


def _open(b, label):
    names._drawer_open(b, "Layout")
    b.py(PREPARE)
    if label == "UV Editor":
        b.py("bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')")
    if b.one(ident=names.NAME).text != label:
        names._pick(b, b.one(ident=names.NAME), label)
    return _read(b, label)


def _read(b, label):
    got = b.py(READ % (b.scale, EDITORS[label][0]))
    assert got, "no %s on screen" % label
    return got


def _at(view, fx, fy):
    x, y, w, h = view["rect"]
    return (x + w * fx, y + h * fy)


def _span(view):
    return view["high"][0] - view["low"][0]


def _end(b):
    mc._close_menus(b)
    b.py("if bpy.context.mode != 'OBJECT':\n    bpy.ops.object.mode_set(mode='OBJECT')")


def _middle_test(label):
    def test(b):
        try:
            before = _open(b, label)
            start, end = _at(before, 0.6, 0.6), _at(before, 0.45, 0.5)
            b.mouse_drag(start, end, button="MIDDLE", ms=500, settle=0.6)
            panned = _read(b, label)
            assert abs(panned["low"][0] - before["low"][0]) > 0.02 * _span(before), \
                "the middle drag did not pan: %r -> %r" % (before["low"], panned["low"])
            assert abs(_span(panned) - _span(before)) < 0.02 * _span(before), \
                "the middle drag zoomed: %r -> %r" % (before, panned)
            mm._hold(b, mm.CTRL, lambda: b.mouse_drag(start, _at(before, 0.8, 0.3), button="MIDDLE",
                                                      ms=500, settle=0.6))
            zoomed = _read(b, label)
            assert abs(_span(zoomed) - _span(panned)) > 0.05 * _span(panned), \
                "Ctrl and the middle drag did not zoom: %r -> %r" % (panned, zoomed)
        finally:
            _end(b)
    test.__name__ = "test_the_middle_button_pans_and_with_ctrl_zooms_the_%s" % (
        label.lower().replace(" ", "_"))
    return test


def _right_test(label):
    row = EDITORS[label][1]

    def test(b):
        try:
            before = _open(b, label)
            rows, popups = mm._right_click_menu(b, _at(before, 0.7, 0.7))
            assert not popups, "Blender drew the menu: %r" % popups
            assert row in rows, "not the %s's context menu (no %r): %r" % (label, row, rows[:14])
        finally:
            _end(b)
    test.__name__ = "test_a_right_click_opens_the_%ss_own_menu_natively" % (
        label.lower().replace(" ", "_"))
    return test


for _label in EDITORS:
    _t = _middle_test(_label)
    globals()[_t.__name__] = _t
    if EDITORS[_label][1]:
        _t = _right_test(_label)
        globals()[_t.__name__] = _t
del _label, _t


def test_a_right_click_cancels_a_move_started_with_g_in_the_shader_editor(b):
    where = ("_n = bpy.data.materials['Material'].node_tree.nodes['Principled BSDF']\n"
             "result = list(_n.location)")
    try:
        view = _open(b, "Shader Editor")
        b.py("_t = bpy.data.materials['Material'].node_tree\n"
             "for _n in _t.nodes:\n    _n.select = _n.name == 'Principled BSDF'")
        was = b.py(where)
        at = _at(view, 0.7, 0.7)
        b.mouse_move(at)
        b.key("g")
        b.wait_until(lambda: b.py(mc.MODAL), timeout=5.0, what="the move running")
        b.mouse_move(_at(view, 0.5, 0.5))
        b.mouse_click(_at(view, 0.5, 0.5), button="RIGHT", settle=0.6)
        assert not b.py(mc.MODAL), "the move still runs after the right click"
        assert b.py(where) == was, "the move was not cancelled: %r -> %r" % (was, b.py(where))
    finally:
        mc._stop_modal(b)
        _end(b)


def test_a_right_or_middle_press_in_the_image_editors_paint_mode_paints_nothing(b):
    """With the primary set too (masks 3 and 5) and alone (2 and 4: a real right click is 2, the
    user's log of build L); a left drag at the same place does paint."""
    try:
        x, y = touches._paint_canvas(b)
        clean = b.py(touches.PIXELS)
        for mask in (3, 2, 5, 4):
            b.touch([(0, 1, "b", x, y, "p%d" % mask), (70, 1, "e", x, y, "p%d" % mask)])
            time.sleep(0.8)
            mc._close_menus(b)
            assert b.py(touches.PIXELS) == clean, "a press with mask %d painted" % mask
        b.mouse_drag((x, y), (x + 40, y), settle=0.8)
        assert b.py(touches.PIXELS) != clean, "the left button paints nothing: this proves nothing"
    finally:
        _end(b)


def _assets(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.py(anim.SPACE % "ASSETS" + "_s.params.asset_library_reference = 'ESSENTIALS'")
    time.sleep(3.0)
    got = b.py(READ % (b.scale, "ASSETS"))
    x, y, w, h = got["rect"]
    return (x + 60.0, y + 60.0)


def test_a_right_click_and_a_hold_on_an_asset_open_the_asset_browsers_menu(b):
    """Blender draws the assets itself: this worked before M6 and must go on."""
    want = "Refresh Asset Library"
    try:
        at = _assets(b)
        rows, popups = mm._right_click_menu(b, at)
        assert not popups, "Blender drew the menu: %r" % popups
        assert want in rows, "a right click: %r" % rows[:14]
        # (The app takes a hold after 0.6 s; the menu comes as the finger lifts. No menu came in
        # long runs of 12-23: a name left open for typing kept the keyboard, the right click's menu
        # did not close on Esc, and this touch only closed that. `test_rename_lets_go_of_the_keys`.)
        b.long_press(at, ms=2000, settle=0.0)
        b.wait_until(lambda: want in mm._menu_rows(b), timeout=5.0,
                     what="the menu after a hold (%r)" % mm._menu_rows(b)[:14])
    finally:
        _end(b)
