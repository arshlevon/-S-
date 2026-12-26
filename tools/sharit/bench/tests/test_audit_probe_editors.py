# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-14; for the ledger, stage 3 of the 12-14 plan) The audit probe's rows for the
menus and header popovers outside the 3D view that it could not open because their context was
missing (`test_audit_probe.py`: "not measured" in the ledger: Sequencer 10, File Browser 9, Clip 7,
Image 7, Geometry 3, Shader 2, Text 1).

Each context below gives them what their `poll` asks (Blender's `space_*.py`): a strip and the
Sequencer's view types; a clip with a track, and its Mask mode with a mask; the Image Editor in
Mask mode, as the UV Editor in Edit Mode, in Paint mode with an image, and with the compositor's
viewer image; a node group with an interface item; a text; the Asset Browser.

Bench only, and it runs only when asked: with `SHARIT_AUDIT_OUT` set to a file it appends one JSON
line per thing opened, in the probe's own row format (`test_audit_probe._look`); without it the
test returns at once."""

import os
import time

import test_audit_probe as probe

# Only the contexts whose label holds this text (a second look at a few), or all.
ONLY = os.environ.get("SHARIT_AUDIT_ONLY", "")

# The largest area becomes the editor; `a` and `s` (its space) are there for each setup.
AREA = """
import bpy
w = bpy.context.window_manager.windows[0]
a = max(w.screen.areas, key=lambda a: a.width * a.height)
if a.type != %(type)r:
    a.type = %(type)r
if %(ui)r and a.ui_type != %(ui)r:
    a.ui_type = %(ui)r
s = a.spaces.active
r = [r for r in a.regions if r.type == 'WINDOW'][0]
ob = bpy.data.objects.get('Cube')
"""

STRIP = """
sc = bpy.context.scene
# (The Sequencer's menus and panels ask for the workspace's sequencer scene.)
w.workspace.sequencer_scene = sc
ed = sc.sequence_editor_create()
if not ed.strips:
    st = ed.strips.new_effect(name='A', type='COLOR', channel=1, frame_start=1, length=40)
    st.select = True
    ed.active_strip = st
s.view_type = %r
"""

CLIP = """
import os
clip = bpy.data.movieclips.get('audit.png')
if clip is None:
    img = bpy.data.images.new('audit', 64, 64)
    path = os.path.join(bpy.app.tempdir, 'audit.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    clip = bpy.data.movieclips.load(path)
s.clip = clip
if not clip.tracking.tracks:
    clip.tracking.tracks.new(name='T', frame=1)
s.mode = %r
if %r == 'MASK':
    s.mask = bpy.data.masks.get('M') or bpy.data.masks.new('M')
"""

IMAGE_MASK = """
s.mode = 'MASK'
s.mask = bpy.data.masks.get('M') or bpy.data.masks.new('M')
"""

IMAGE_UV = """
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
v = [x for x in w.screen.areas if x.type == 'VIEW_3D']
with bpy.context.temp_override(window=w, area=(v or [a])[0]):
    if ob.mode != 'EDIT':
        bpy.ops.object.mode_set(mode='EDIT')
"""

IMAGE_PAINT = """
s.image = bpy.data.images.get('audit paint') or bpy.data.images.new('audit paint', 64, 64)
s.mode = 'PAINT'
"""

IMAGE_VIEWER = """
sc = bpy.context.scene
viewer = bpy.data.images.get('Viewer Node')
if viewer is not None:
    s.mode = 'VIEW'
    s.image = viewer
"""

NODE_GROUP = """
tree = bpy.data.node_groups.get('audit group') or bpy.data.node_groups.new('audit group', %r)
if not tree.interface.items_tree:
    tree.interface.new_socket('Value', in_out='INPUT', socket_type='NodeSocketFloat')
tree.interface.active_index = 0
if hasattr(s, 'pin'):
    s.node_tree = tree
"""

TEXT = """
s.text = bpy.data.texts.get('audit.py') or bpy.data.texts.new('audit.py')
"""

ASSETS = """
if s.browse_mode != 'ASSETS':
    a.ui_type = 'ASSETS'
    s = a.spaces.active
"""

# (label, area type, ui_type or None, setup, menus, header popovers)
NODE_LINKED = """
import os
if not any(g.library for g in bpy.data.node_groups if g.bl_idname == %(tree)r):
    path = os.path.join(bpy.app.tempdir, 'audit_lib_%(tree)s.blend')
    made = bpy.data.node_groups.new('audit linked', %(tree)r)
    bpy.data.libraries.write(path, {made})
    bpy.data.node_groups.remove(made)
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.node_groups = list(src.node_groups)
    # (The menu leaves out a group linked only indirectly: a local tree uses it, so it is direct.)
    linked = next(g for g in bpy.data.node_groups if g.library and g.bl_idname == %(tree)r)
    holder = bpy.data.node_groups.new('audit holder', %(tree)r)
    holder.use_fake_user = True
    holder.nodes.new(%(node)r).node_tree = linked
"""

SEQ_DATA = """
import os
if not bpy.data.movieclips:
    img = bpy.data.images.new('audit', 64, 64)
    path = os.path.join(bpy.app.tempdir, 'audit.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.movieclips.load(path)
if not bpy.data.masks:
    bpy.data.masks.new('M')
"""

CONTEXTS = [
    ("Sequencer (timeline, a strip)", "SEQUENCE_EDITOR", None, STRIP % "SEQUENCER",
     ("SEQUENCER_MT_add_clip", "SEQUENCER_MT_add_empty", "SEQUENCER_MT_add_mask",
      "SEQUENCER_MT_context_menu", "SEQUENCER_MT_modifier_add"),
     ("SEQUENCER_PT_edit_mode", "SEQUENCER_PT_sequencer_snapping")),
    # (12-15: Add > Clip and Add > Mask list the file's clips and masks; with none the menu is
    # empty and nothing opens, the ledger's three "not measured". Here with one of each.)
    ("Sequencer (timeline, a clip and a mask in the file)", "SEQUENCE_EDITOR", None,
     STRIP % "SEQUENCER" + SEQ_DATA,
     ("SEQUENCER_MT_add_clip", "SEQUENCER_MT_add_mask", "SEQUENCER_MT_add_empty"), ()),
    ("Sequencer (preview, a strip)", "SEQUENCE_EDITOR", None, STRIP % "PREVIEW",
     ("SEQUENCER_MT_pivot_pie", "SEQUENCER_MT_context_menu"),
     ("SEQUENCER_PT_preview_overlay", "SEQUENCER_PT_preview_snapping")),
    ("Clip (tracking, a clip and a track)", "CLIP_EDITOR", None, CLIP % ("TRACKING", "TRACKING"),
     ("CLIP_MT_marker_pie", "CLIP_MT_reconstruction_pie", "CLIP_MT_solving_pie", "CLIP_MT_track",
      "CLIP_MT_tracking_context_menu", "CLIP_MT_tracking_pie"), ()),
    ("Clip (mask)", "CLIP_EDITOR", None, CLIP % ("MASK", "MASK"), (), ("CLIP_PT_overlay_mask",)),
    ("Image (mask)", "IMAGE_EDITOR", "IMAGE_EDITOR", IMAGE_MASK,
     ("IMAGE_MT_mask_context_menu",), ("IMAGE_PT_overlay_mask",)),
    ("UV (Edit Mode)", "IMAGE_EDITOR", "UV", IMAGE_UV, ("IMAGE_MT_uvs_context_menu",),
     ("IMAGE_PT_overlay_uv_edit_geometry", "IMAGE_PT_overlay_uv_stretch")),
    ("Image (paint)", "IMAGE_EDITOR", "IMAGE_EDITOR", IMAGE_PAINT, (),
     ("IMAGE_PT_overlay_uv_display",)),
    ("Image (the compositor's viewer)", "IMAGE_EDITOR", "IMAGE_EDITOR", IMAGE_VIEWER, (),
     ("IMAGE_PT_overlay_render_guides",)),
    ("Geometry (a node group)", "NODE_EDITOR", "GeometryNodeTree", NODE_GROUP % "GeometryNodeTree",
     ("NODE_MT_linked_group_add", "NODE_MT_linked_group_swap",
      "NODE_MT_node_tree_interface_context_menu"), ()),
    ("Shader (a node group)", "NODE_EDITOR", "ShaderNodeTree", NODE_GROUP % "ShaderNodeTree",
     ("NODE_MT_linked_group_add", "NODE_MT_linked_group_swap"), ()),
    # (12-15: Add / Swap > Group > Linked list the node groups linked from a library; with none
    # the menu is empty and nothing opens. Here with one linked from a library written first.)
    ("Shader (a linked node group in the file)", "NODE_EDITOR", "ShaderNodeTree",
     NODE_GROUP % "ShaderNodeTree" + NODE_LINKED % {"tree": "ShaderNodeTree", "node": "ShaderNodeGroup"},
     ("NODE_MT_linked_group_add", "NODE_MT_linked_group_swap"), ()),
    ("Geometry (a linked node group in the file)", "NODE_EDITOR", "GeometryNodeTree",
     NODE_GROUP % "GeometryNodeTree" + NODE_LINKED % {"tree": "GeometryNodeTree", "node": "GeometryNodeGroup"},
     ("NODE_MT_linked_group_add", "NODE_MT_linked_group_swap"), ()),
    ("Text (a text)", "TEXT_EDITOR", None, TEXT, ("TEXT_MT_edit",), ()),
    ("Asset Browser", "FILE_BROWSER", "ASSETS", ASSETS,
     ("ASSETBROWSER_MT_catalog", "ASSETBROWSER_MT_context_menu", "ASSETBROWSER_MT_editor_menus",
      "ASSETBROWSER_MT_library", "ASSETBROWSER_MT_select", "ASSETBROWSER_MT_view"),
     ("ASSETBROWSER_PT_display", "ASSETBROWSER_PT_filter", "ASSETBROWSER_PT_import_settings")),
]

BACK = """
import bpy
ob = bpy.data.objects.get('Cube')
w = bpy.context.window_manager.windows[0]
v = [x for x in w.screen.areas if x.type == 'VIEW_3D']
if ob and ob.mode != 'OBJECT' and v:
    with bpy.context.temp_override(window=w, area=v[0]):
        bpy.ops.object.mode_set(mode='OBJECT')
result = 1
"""


def test_audit_editors_with_their_context(b):
    if not probe.OUT:
        return
    b.reset()
    for label, area, ui, setup, menus, panels in CONTEXTS:
        if ONLY and ONLY not in label:
            continue
        error = None
        try:
            b.py(AREA % {"type": area, "ui": ui} + setup + "\nresult = 1\n", timeout=30.0)
        except Exception as e:  # noqa: BLE001 (a probe: a setup that fails is a row)
            error = str(e).splitlines()[-1][:160] if str(e) else type(e).__name__
        time.sleep(1.0)
        if error:
            probe._write({"editor": label, "what": "(the context's setup)", "kind": "setup",
                          "native": [], "sheets": [], "blender_drawn": [], "trace": [],
                          "error": error})
        for name in menus:
            probe._look(b, label, name, "menu", "bpy.ops.wm.call_menu(name=%r)" % name)
        for name in panels:
            probe._look(b, label, name, "header popover", "bpy.ops.wm.call_panel(name=%r)" % name)
        b.py(BACK, timeout=30.0)
        b.reset()


# -=S=- (editors, 12-15) The NLA sidebar's Strip and Modifiers panels: their poll wants an active
# strip, which a probe's taps did not make (the ledger's four "not measured"). Pushing the
# object's action down makes its strip the active one (`BKE_nla_action_pushdown`). Then the
# sidebar as Touch offers it for the main editor (the Editors list), and what shows.
NLA = """
o = bpy.data.objects['Cube']
bpy.context.view_layer.objects.active = o
o.keyframe_insert('location', frame=1)
o.location.x = 2.0
o.keyframe_insert('location', frame=20)
tr = o.animation_data.nla_tracks.new()
act = o.animation_data.action
o.animation_data.action = None
st = tr.strips.new('S', 1, act)
s.show_region_ui = True
a.tag_redraw()
result = 1
"""
NLA_PLACE = """
w = bpy.context.window_manager.windows[0]
a = next(a for a in w.screen.areas if a.type == 'NLA_EDITOR')
r = next(r for r in a.regions if r.type == 'WINDOW')
x, _y = r.view2d.view_to_region(10.0, 0.0, clip=False)
scale = w.width / %d.0
result = [(r.x + x) / scale, (w.height - (r.y + r.height)) / scale]
"""
NLA_ACTIVE = ("o = bpy.data.objects['Cube']\n"
              "result = [s.name for t in o.animation_data.nla_tracks for s in t.strips if s.active]")
NLA_PANELS = ("NLA_PT_stripname", "NLA_PT_properties", "NLA_PT_actionclip", "NLA_PT_modifiers")


def test_audit_nla_strip_panels(b):
    if not probe.OUT:
        return
    from layout_check import ledger_name
    from workspace_steps import MENU_ROW
    b.reset()
    global NLA_PLACE
    window = max(b.views(), key=lambda v: v.frame[2] * v.frame[3])
    NLA_PLACE = NLA_PLACE % int(window.frame[2])
    b.py(AREA % {"type": "NLA_EDITOR", "ui": None} + NLA, timeout=30.0)
    time.sleep(1.5)
    # A tap on the strip: down the column of frame 10, until Blender has an active strip.
    place = b.py(NLA_PLACE, window=False)
    setup = None
    for k in range(1, 14):
        if place is None:
            break
        b.tap((place[0], place[1] + 14.0 * k), settle=0.5)
        setup = b.py(NLA_ACTIVE, window=False)
        if setup:
            break
    time.sleep(0.8)
    opened = None
    # (12-22, UX rule 17: Touch has no way to the Editors list now; the bench opens it.)
    if not b.find(cls=MENU_ROW):
        b.editors_list_open()
        time.sleep(0.8)
        rows = [r.text for r in b.find(cls=MENU_ROW) if r.text]
        side = [r for r in b.find(cls=MENU_ROW) if r.text in ("Blender's Sidebar", "Sidebar")]
        if side:
            opened = side[-1].text
            b.tap(side[-1])
            time.sleep(1.5)
        for _ in range(4):
            if not b.find(cls=MENU_ROW):
                break
            b.tap((500, 620), settle=0.4)
    drawn = sorted({ledger_name(r) for r in b.blender_drawn()})
    blocks = [blk for blk in b.blender_ui() if blk.get("area") == "NLA_EDITOR"]
    shown = sorted({blk.get("panel") for blk in blocks if blk.get("panel") and blk.get("buttons")})
    native = sorted({v.text for v in b.find(cls="SKSectionHeader") if v.text})
    for panel in NLA_PANELS:
        probe._write({"editor": "NLA_EDITOR (a strip active)", "what": panel, "kind": "panel",
                      "native": [t for t in native], "sheets": [],
                      "blender_drawn": drawn if panel in shown else [],
                      "trace": ["setup %r" % (setup,), "Editors list row: %r" % (opened,),
                                "Blender's panels with buttons: %r" % (shown,)],
                      "error": None if panel in shown or native else "the panel did not show"})
    b.py(BACK, timeout=30.0)
    b.reset()
