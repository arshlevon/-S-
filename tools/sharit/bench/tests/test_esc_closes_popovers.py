# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Esc and Command-period close the popovers opened by their icons (-=S=- interface, 12-24).

Such a popover holds the keyboard in its own window only, and Blender's window stays the key
window: the key went to Blender and the popover stayed. Now the topmost popover takes the key, its
press and its release, and Blender gets neither. With no popover it is Blender's as before, and a
tool that runs beside an open popover takes it first."""

import time

import test_audit_probe as probe
import test_audit_probe_editors as editors
import test_drawer_any_editor as drawer
import test_drawer_name_picks as picks
import test_header_hold as hh
import test_keyboard as kb
import test_popovers_with_a_closed_part as parts
from workspace_steps import MENU_ROW

POPOVER = "SKPopoverContainer"
PENCIL = "bpy.ops.object.grease_pencil_add(type='STROKE')\n"
CURVES = "bpy.ops.object.curves_random_add()\n"
HAIR = ("bpy.ops.object.particle_system_add()\n"
        "ob.particle_systems[0].settings.type = 'HAIR'\n")
# What of a key reaches Blender's window: a modal operator that notes it and passes it on.
LISTEN = """
import bpy
class SHARIT_OT_bench_keys(bpy.types.Operator):
    bl_idname = "wm.sharit_bench_keys"
    bl_label = "Bench Keys"
    def modal(self, context, event):
        d = bpy.app.driver_namespace
        if d.get('bench_keys_stop'):
            return {'CANCELLED'}
        if event.type in {'ESC', 'PERIOD'}:
            d['bench_keys'].append([event.type, event.value])
        return {'PASS_THROUGH'}
    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}
d = bpy.app.driver_namespace
d['bench_keys'] = []
d['bench_keys_stop'] = False
bpy.utils.register_class(SHARIT_OT_bench_keys)
with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
    bpy.ops.wm.sharit_bench_keys('INVOKE_DEFAULT')
result = 1
"""
STOP = "import bpy\nbpy.app.driver_namespace['bench_keys_stop'] = True\nresult = 1"
SEEN = ("import bpy\nd = bpy.app.driver_namespace\nresult = list(d['bench_keys'])\n"
        "d['bench_keys'].clear()")
KEYS = {"Esc": ("ESC", {}), "Command-period": (".", {"cmd": True})}


def _press(b, key):
    name, modifiers = KEYS[key]
    b.key(name, settle=0.6, **modifiers)


def _open(b, icon):
    hh.open_options(b, icon)
    b.wait_for(cls=POPOVER)
    time.sleep(0.6)


def _gone(b, what):
    b.wait_until(lambda: not b.find(cls=POPOVER), timeout=3.0, what="%s closed" % what)


def _in_mode(b, make, mode):
    """Each icon's popover, closed by Esc and by Command-period."""
    b.reset()
    try:
        b.py(probe.SETUP_3D % {"make": probe._indent(make or "pass"), "mode": mode,
                               "after": probe._indent("pass")}, timeout=30.0)
        time.sleep(1.0)
        for icon in ("Overlays", "Shading"):
            for key in KEYS:
                _open(b, icon)
                _press(b, key)
                _gone(b, "%s by %s in %s" % (icon, key, mode or "Object Mode"))
    finally:
        b.py(editors.BACK, timeout=30.0)
        b.reset()


def test_in_object_mode(b):
    _in_mode(b, "", None)


def test_in_mesh_edit_mode(b):
    _in_mode(b, "", "EDIT")


def test_in_sculpt_mode(b):
    _in_mode(b, "", "SCULPT")


def test_in_vertex_paint(b):
    _in_mode(b, "", "VERTEX_PAINT")


def test_in_weight_paint(b):
    _in_mode(b, "", "WEIGHT_PAINT")


def test_in_texture_paint(b):
    _in_mode(b, "", "TEXTURE_PAINT")


def test_in_pose_mode(b):
    _in_mode(b, "bpy.ops.object.armature_add()\n", "POSE")


def test_in_curves_sculpt(b):
    _in_mode(b, CURVES, "SCULPT_CURVES")


def test_in_grease_pencil_draw(b):
    _in_mode(b, PENCIL, "PAINT_GREASE_PENCIL")


def test_in_grease_pencil_sculpt(b):
    _in_mode(b, PENCIL, "SCULPT_GREASE_PENCIL")


def test_in_grease_pencil_weight_paint(b):
    _in_mode(b, PENCIL, "WEIGHT_GREASE_PENCIL")


def test_in_grease_pencil_vertex_paint(b):
    _in_mode(b, PENCIL, "VERTEX_GREASE_PENCIL")


def test_in_particle_edit(b):
    _in_mode(b, HAIR, "PARTICLE_EDIT")


def test_blender_gets_the_key_only_with_no_popover(b):
    b.reset()
    b.py(LISTEN)
    try:
        for key, event in (("Esc", "ESC"), ("Command-period", "PERIOD")):
            _open(b, "Overlays")
            b.py(SEEN)
            _press(b, key)
            _gone(b, "Overlays by %s" % key)
            seen = b.py(SEEN)
            assert not seen, "%s closed the popover and Blender got %r" % (key, seen)
            _press(b, key)
            seen = b.py(SEEN)
            assert [event, "PRESS"] in seen and [event, "RELEASE"] in seen, (
                "with no popover Blender got %r of %s" % (seen, key))
    finally:
        b.py(STOP)
        b.key("ESC", settle=0.3)
        b.reset()


def test_a_number_pad_in_the_popover_closes_first(b):
    b.reset()
    try:
        for key in KEYS:
            _open(b, "Overlays")
            popover = b.find(cls=POPOVER)[-1]
            fields = b.find(cls="SKNumberField", inside=popover)
            assert fields, "Overlays shows no number field"
            b.tap(fields[0], settle=0.6)
            b.wait_for(cls="SKNumberPad")
            _press(b, key)
            b.wait_gone(cls="SKNumberPad")
            assert b.find(cls=POPOVER), "%s closed the popover with its number pad" % key
            _press(b, key)
            _gone(b, "Overlays by a second %s" % key)
    finally:
        b.reset()


def test_a_submenu_closes_before_its_menu(b):
    """The drawer's editor menu, one of its groups opened."""
    picks._drawer_open(b, "Layout")
    try:
        group = picks._menu(b, b.one(ident="drawer.bar.name"))[0]
        rows = len(b.find(cls=MENU_ROW))
        drawer._open_submenu(b, group)
        assert len(b.find(cls=MENU_ROW)) > rows, "no submenu opened"
        _press(b, "Esc")
        b.wait_until(lambda: len(b.find(cls=MENU_ROW)) == rows, timeout=3.0,
                     what="the submenu alone closed (%d rows, %d before it)" % (
                         len(b.find(cls=MENU_ROW)), rows))
        _press(b, "Esc")
        b.wait_gone(cls=MENU_ROW)
    finally:
        b.reset()


def test_a_running_move_is_cancelled_first(b):
    """G with the popover open; the first Esc puts the Cube back, the next closes the popover."""
    b.reset()
    try:
        kb._touch_the_view(b)
        _open(b, "Overlays")
        before = b.py(kb.LOCATION)
        b.key("g")
        b.key("x")
        b.key("2", settle=0.5)
        assert b.py(kb.LOCATION) != before, "no move runs beside the popover"
        assert b.find(cls=POPOVER), "G closed the popover"
        _press(b, "Esc")
        assert b.py(kb.LOCATION) == before, "Esc left the Cube at %r" % (b.py(kb.LOCATION),)
        assert b.find(cls=POPOVER), "one Esc cancelled the move and closed the popover"
        _press(b, "Esc")
        _gone(b, "Overlays by the second Esc")
    finally:
        b.key("ESC", settle=0.3)
        b.reset()


def test_a_held_esc_closes_one_thing_only(b):
    """Held for 1.5 s with a submenu open: the submenu closes, its menu stays."""
    picks._drawer_open(b, "Layout")
    try:
        group = picks._menu(b, b.one(ident="drawer.bar.name"))[0]
        rows = len(b.find(cls=MENU_ROW))
        drawer._open_submenu(b, group)
        b.key("ESC", hold=1.5, settle=0.6)
        now = len(b.find(cls=MENU_ROW))
        assert now == rows, "%d rows after a held Esc, the menu alone has %d" % (now, rows)
        _press(b, "Esc")
        b.wait_gone(cls=MENU_ROW)
    finally:
        b.reset()


def test_an_eyedropper_started_in_the_popover_is_cancelled_first(b):
    """The eyedropper beside Parent, in a popover of Object's Relations: the first Esc ends it and
    picks nothing, the popover stays; the next Esc closes the popover."""
    running = ("import bpy\nresult = [m.bl_idname for w in bpy.context.window_manager.windows "
               "for m in w.modal_operators]")
    b.reset()
    try:
        b.py(parts.OPEN % "OBJECT_PT_relations")
        popover = b.wait_for(cls=POPOVER)
        time.sleep(0.8)
        b.tap(b.one(text="Eyedropper", cls="SKButton", inside=popover))
        b.wait_until(lambda: b.py(running) == ["UI_OT_eyedropper_id"],
                     what="the eyedropper running")
        assert b.find(cls=POPOVER), "the eyedropper closed its popover"
        _press(b, "Esc")
        assert b.py(running) == [], "Esc left %r running" % b.py(running)
        assert b.find(cls=POPOVER), "one Esc ended the eyedropper and closed the popover"
        assert b.py("import bpy\nresult = bpy.data.objects['Cube'].parent is None"), \
            "a parent was picked"
        _press(b, "Esc")
        _gone(b, "Relations by the second Esc")
    finally:
        b.key("ESC", settle=0.3)
        b.reset()
