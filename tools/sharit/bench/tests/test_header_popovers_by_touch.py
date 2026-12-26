# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Header popovers the audit listed as Blender-drawn, opened as a person opens them (interface,
12-15, brief item 12).

The audit opened each by `wm.call_panel`, a route no touch takes, and there Blender's own popover
came. A person opens them from Touch's buttons: the 3D view's Viewport Shading (Blender's
shading popover and its sub-panels, `VIEW3D_PT_shading*`, Cycles' Render Pass and Debug), the
node editors' Slot, Gizmos, and a tool node tree's Types, Modes and Options (`space_node.py`),
the Sequencer's snapping (`SEQUENCER_PT_snapping`, `space_sequencer.py`). One test per popover:
the native form opens with what Blender's panel holds, and nothing of Blender's is drawn."""

import time

import test_drawer_regions as dr
import test_header_hold as hh

SHADING = "def _v3d():\n    return " + hh.V3D + "\n_v3d().shading.type = %r\nresult = 1"
AREA = "_a = [a for a in bpy.context.screen.areas if a.ui_type == %r][0]\nsp = _a.spaces.active\n"
REDRAW = "for a in bpy.context.screen.areas: a.tag_redraw()\nresult = 1"
TOOL_TREE = (AREA % "GeometryNodeTree" +
             "sp.node_tree_sub_type = 'TOOL'\n"
             "g = bpy.data.node_groups.new('Bench Tool', 'GeometryNodeTree')\ng.is_tool = True\n"
             "sp.selected_node_group = g\n" + REDRAW)


def _native(b, what, texts):
    """A native popover is open, it shows `texts`, and Blender draws no popup of its own."""
    time.sleep(0.8)
    holds = b.native_popup_contents()
    assert holds, "%s: no native popover opened" % what
    assert not holds[-1]["empty"] and holds[-1]["rows"] > 0, \
        "%s: the native popover opened empty (%r)" % (what, holds[-1])
    # (What it shows is looked for inside the popover, also below its fold: it scrolls.)
    popover = [v for v in b.views(refresh=False) if v.cls in b.POPUP_CLASSES][-1]
    missing = [t for t in texts if not b.find(text=t, inside=popover, shown=False, refresh=False)]
    assert not missing, "%s: the popover does not hold %r (it shows %r)" % (
        what, missing, holds[-1]["texts"])
    drawn = [(e.get("blocks"), e.get("buttons")) for e in b.blender_drawn() if e.get("popup")]
    assert drawn == [], "%s: Blender draws a popup of its own: %r" % (what, drawn)
    # (The ledger asked with a popover open: a touch on the 3D view puts the bench right.)
    b.tap(b.view3d_point(0.3, 0.85), settle=0.6)


def _drawer_button(b, name):
    """A button of the drawer editor's header (the lower row: the 3D view's row has its own)."""
    found = [v for v in b.views() if v.cls == "SKButton" and v.text == name and v.frame[1] > 300]
    assert found, "the drawer's header has no %r button" % name
    return max(found, key=lambda v: v.frame[1])


def _shading(b, mode, what, texts, before=""):
    b.reset()
    try:
        b.py(before + SHADING % mode)
        time.sleep(1.5)
        hh.open_options(b, "Shading")
        _native(b, what, texts)
    finally:
        b.py("p = bpy.context.preferences\np.view.show_developer_ui = False\n"
             "p.experimental.use_cycles_debug = False\n" + SHADING % "SOLID")


CYCLES = "bpy.context.scene.render.engine = 'CYCLES'\n"
DEBUG = ("p = bpy.context.preferences\np.view.show_developer_ui = True\n"
         "p.experimental.use_cycles_debug = True\n")


def test_shading_lighting_is_native_by_touch(b):
    _shading(b, "SOLID", "VIEW3D_PT_shading_lighting", ["Lighting"])


def test_shading_options_is_native_by_touch(b):
    _shading(b, "SOLID", "VIEW3D_PT_shading_options", ["Options"])


def test_shading_shadow_settings_are_native_by_touch(b):
    _shading(b, "SOLID", "VIEW3D_PT_shading_options_shadow", ["Shadow Settings"])


def test_shading_cavity_settings_are_native_by_touch(b):
    _shading(b, "SOLID", "VIEW3D_PT_shading_options_ssao", ["Cavity"])


def test_cycles_render_pass_is_native_by_touch(b):
    _shading(b, "RENDERED", "CYCLES_VIEW3D_PT_shading_render_pass", ["Render Pass", "Combined"],
             before=CYCLES)


def test_cycles_debug_is_native_by_touch(b):
    _shading(b, "RENDERED", "CYCLES_VIEW3D_PT_shading_debug", ["Debug", "Show Active Pixels"],
             before=CYCLES + DEBUG)


def test_the_shader_editors_slot_is_native_by_touch(b):
    b.reset()
    dr._drawer(b, "ShaderNodeTree")
    b.tap(_drawer_button(b, "Slot"), settle=0.5)
    _native(b, "NODE_PT_material_slots", ["Material"])


def test_the_compositors_gizmos_are_native_by_touch(b):
    b.reset()
    dr._drawer(b, "CompositorNodeTree")
    b.tap(_drawer_button(b, "Gizmos"), settle=0.5)
    _native(b, "NODE_PT_gizmo_display", ["Viewport Gizmos", "Active Node"])


def _tool(b, button, what, texts):
    b.reset()
    dr._drawer(b, "GeometryNodeTree")
    b.py(TOOL_TREE)
    time.sleep(1.5)
    b.tap(_drawer_button(b, button), settle=0.5)
    _native(b, what, texts)


def test_a_node_tools_types_are_native_by_touch(b):
    _tool(b, "Types", "NODE_PT_geometry_node_tool_object_types", ["Mesh", "Hair Curves"])


def test_a_node_tools_modes_are_native_by_touch(b):
    _tool(b, "Modes", "NODE_PT_geometry_node_tool_mode", ["Object Mode", "Edit Mode"])


def test_a_node_tools_options_are_native_by_touch(b):
    _tool(b, "Options", "NODE_PT_geometry_node_tool_options", ["Identifier"])


def test_the_sequencers_snapping_is_native_by_touch(b):
    b.reset()
    dr._drawer(b, "SEQUENCE_EDITOR")
    b.py("bpy.context.window.workspace.sequencer_scene = bpy.context.scene\n" + REDRAW)
    time.sleep(1.5)
    use = [v for v in b.views() if v.cls == "SKToggleButton" and v.text == "Use Snapping"]
    assert use, "the Sequencer's header has no Use Snapping switch"
    # The arrow beside the switch opens the switch's options; Blender's panel has no label of
    # its own, so the arrow is named after the switch.
    b.tap(_drawer_button(b, "Use Snapping Options"), settle=0.5)
    _native(b, "SEQUENCER_PT_snapping", ["Sequencer Snapping", "Snap to"])


# -=S=- (interface, 12-25) By name, as a script, an add-on or a person's own shortcut opens them.
BY_NAME = """
_w = bpy.context.window_manager.windows[0]
_a = max((a for a in _w.screen.areas if a.ui_type == %r), key=lambda a: a.width * a.height)
_r = next(r for r in _a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a, region=_r):
    result = list(bpy.ops.wm.call_panel('INVOKE_DEFAULT', name=%r))"""


def test_shading_parts_by_name_are_native(b):
    b.reset()
    b.py(SHADING % "SOLID")
    for name, texts in (("VIEW3D_PT_shading_lighting", ["Lighting", "Studio"]),
                        ("VIEW3D_PT_shading_options", ["Options", "Shadow"])):
        b.py(BY_NAME % ("VIEW_3D", name))
        time.sleep(1.0)
        _native(b, name, texts)


def test_the_shader_editors_slots_by_name_are_native(b):
    b.reset()
    dr._drawer(b, "ShaderNodeTree")
    b.py(BY_NAME % ("ShaderNodeTree", "NODE_PT_material_slots"))
    time.sleep(1.0)
    _native(b, "NODE_PT_material_slots", ["Material"])
