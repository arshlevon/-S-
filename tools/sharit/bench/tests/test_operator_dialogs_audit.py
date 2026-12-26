# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-25; the user's rule that nothing in Touch looks like Blender) The other dialogs
operators ask in, from a list made out of the source.

Every operator whose invoke opens a dialog or popup with contents of its own was listed from the
source (`notes/release-1.06/BLENDER_DRAWN_AUDIT.md`). `test_operator_dialogs_native.py` (interface)
has those of the 3D view's and the File menu; here are the rest, by the mode or editor they belong
to: each is called as its menu row calls it, in a scene where its poll allows it. Then Blender draws
no popup, and what is up is native; it is cancelled, so its operator does not run.

The operators of `WM_operator_props_popup` are among them: Blender shows their settings in a popup
that redoes the operator at each change; in Touch they open the native settings sheet, and OK runs
the operator once (`test_set_attribute_runs_once_on_ok`).

A set-up the scene did not allow ("did not open") fails too: such a dialog was not looked at."""

import time

import test_core as core
import test_frame_strip_markers as strip
import test_redo_panel as redo
import test_reports as reports

CALL = """
_w = bpy.context.window_manager.windows[0]
_a = max((a for a in _w.screen.areas if a.ui_type == %r), key=lambda a: a.width * a.height)
_r = next(r for r in _a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a, region=_r):
    bpy.ops.%s('INVOKE_DEFAULT'%s)
result = 1
"""

NEW = """
for _o in bpy.context.selected_objects:
    _o.select_set(False)
def _add(name, data):
    _o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(_o)
    bpy.context.view_layer.objects.active = _o
    _o.select_set(True)
    return _o
"""

CUBE = """
_o = bpy.data.objects['Cube']
bpy.context.view_layer.objects.active = _o
_o.select_set(True)
result = 1
"""

IMAGE_EMPTY = NEW + """
import os, tempfile
_p = os.path.join(tempfile.gettempdir(), 'bench_audit.png')
_i = bpy.data.images.new('Audit', 16, 16)
_i.filepath_raw = _p
_i.file_format = 'PNG'
_i.save()
_i = bpy.data.images.load(_p)
_e = _add('Picture', None)
_e.empty_display_type = 'IMAGE'
_e.data = _i
result = _e.type
"""

RIGID = CUBE + "bpy.ops.rigidbody.object_add()\nresult = 1\n"

TEXT = NEW + """
_c = bpy.data.curves.new('Words', 'FONT')
_c.body = 'abc'
_add('Words', _c)
bpy.ops.object.mode_set(mode='EDIT')
result = 1
"""

CURVE = NEW + """
_c = bpy.data.curves.new('Line', 'CURVE')
_c.dimensions = '3D'
_s = _c.splines.new('POLY')
_s.points.add(3)
for _n, _p in enumerate(_s.points):
    _p.co = (_n, 0, 0, 1)
    _p.select = True
_add('Line', _c)
bpy.ops.object.mode_set(mode='EDIT')
result = 1
"""

PARTICLES = CUBE + """
bpy.ops.object.particle_system_add()
_p = _o.particle_systems[0].settings
_p.type = 'HAIR'
_p.count = 8
bpy.context.view_layer.update()
bpy.ops.particle.particle_edit_toggle()
bpy.ops.particle.select_all(action='SELECT')
result = _o.mode
"""

POINTS = """
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.pointcloud_random_add()
_c = bpy.context.object.data
_c.attributes.new('Bench', 'FLOAT', 'POINT')
_c.attributes.active = _c.attributes['Bench']
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.pointcloud.select_all(action='SELECT')
result = 1
"""

CURVES = NEW + """
_c = bpy.data.hair_curves.new('Hair')
_c.add_curves([4, 4])
_add('Hair', _c)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.curves.select_all(action='SELECT')
_c.attributes.new('Bench', 'FLOAT', 'POINT')
_c.attributes.active = _c.attributes['Bench']
result = 1
"""

MESH = CUBE + """
_m = _o.data
_m.attributes.new('Bench', 'FLOAT', 'POINT')
_m.attributes.active = _m.attributes['Bench']
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
result = 1
"""

PENCIL = """
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.grease_pencil_add(type='STROKE')
result = bpy.context.object.type
"""

PENCIL_EDIT = PENCIL + """
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.grease_pencil.select_all(action='SELECT')
result = 1
"""

ARMATURE = """
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_add()
"""
ARMATURE_EDIT = ARMATURE + """
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.armature.select_all(action='SELECT')
result = 1
"""
ARMATURE_POSE = ARMATURE + """
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.select_all(action='SELECT')
result = 1
"""

SCULPT = CUBE + "bpy.ops.object.mode_set(mode='SCULPT')\nresult = 1\n"
TEXTURE_PAINT = CUBE + "bpy.ops.object.mode_set(mode='TEXTURE_PAINT')\nresult = 1\n"

STRIPS = """
_s = bpy.context.scene
_e = _s.sequence_editor or _s.sequence_editor_create()
for _t in list(_e.strips):
    _e.strips.remove(_t)
import os, tempfile
_i = bpy.data.images.new('Audit', 16, 16)
_i.file_format = 'PNG'
for _n in range(1, 6):
    _i.filepath_raw = os.path.join(tempfile.gettempdir(), 'bench_audit_%04d.png' % _n)
    _i.save()
_t = _e.strips.new_image(name='Audit', filepath=os.path.join(
    tempfile.gettempdir(), 'bench_audit_0001.png'), channel=1, frame_start=1)
for _n in range(2, 6):
    _t.elements.append('bench_audit_%04d.png' % _n)
_t.select = True
_e.active_strip = _t
bpy.context.workspace.sequencer_scene = _s
result = 1
"""

MASK = """
_m = bpy.data.masks.new('Audit')
_l = _m.layers.new(name='Layer')
_p = _l.splines.new()
_p.points.add(3)
for _q in _p.points:
    _q.select = True
for _a in bpy.context.window_manager.windows[0].screen.areas:
    if _a.ui_type == 'IMAGE_EDITOR':
        _a.spaces.active.image = bpy.data.images.new('Audit', 16, 16)
        _a.spaces.active.mode = 'MASK'
        _a.spaces.active.mask = _m
result = 1
"""

KEYS = CUBE + """
_o.keyframe_insert('location', frame=1)
_o.keyframe_insert('location', frame=20)
result = 1
"""

SCRIPT = """
_t = bpy.data.texts.new('Audit')
for _a in bpy.context.window_manager.windows[0].screen.areas:
    if _a.ui_type == 'TEXT_EDITOR':
        _a.spaces.active.text = _t
result = 1
"""

# (Name, set-up, editor, the dialogs: operator, its settings, kind.)
VIEW_3D = "VIEW_3D"
SCENES = {
    "object": (CUBE, VIEW_3D, (
        ("object.make_single_user", "", "dialog"),
        ("object.move_to_collection",
         ", collection_uid=bpy.context.scene.collection.session_uid, is_new=True", "dialog"),
        ("object.link_to_collection",
         ", collection_uid=bpy.context.scene.collection.session_uid, is_new=True", "dialog"),
        ("wm.set_working_color_space", ", working_space='ACEScg'", "dialog"),
        ("wm.clear_recent_projects", "", "dialog"),
        ("geometry.geometry_randomization", "", "dialog"),
        ("wm.splash_about", "", "dialog"),
        ("preferences.extension_repo_add", ", type='LOCAL'", "dialog"),
        ("object.delete", "", "dialog"),
        ("wm.read_factory_settings", "", "dialog"),
        ("wm.save_homefile", "", "dialog"),
        # (By a key or a developer's menu.)
        ("wm.search_menu", "", "dialog"),
        ("wm.search_operator", "", "dialog"),
        ("wm.debug_menu", "", "dialog"),
    )),
    "image_empty": (IMAGE_EMPTY, VIEW_3D, (
        ("grease_pencil.trace_image", "", "dialog"),
        ("image.convert_to_mesh_plane", "", "dialog"),
    )),
    "rigid_body": (RIGID, VIEW_3D, (
        ("rigidbody.bake_to_keyframes", "", "dialog"),
        ("rigidbody.mass_calculate", "", "dialog"),
    )),
    "curve": (CURVE, VIEW_3D, (
        ("curve.radius_set", "", "dialog"),
        ("curve.spline_weight_set", "", "dialog"),
    )),
    "curves": (CURVES, VIEW_3D, (("curves.attribute_set", "", "dialog"),)),
    "mesh": (MESH, VIEW_3D, (("mesh.attribute_set", "", "dialog"),)),
    "select_pattern": (CUBE, VIEW_3D, (("object.select_pattern", "", "dialog"),)),
    "particles": (PARTICLES, VIEW_3D, (("particle.rekey", "", "dialog"),)),
    "point_cloud": (POINTS, VIEW_3D, (("pointcloud.attribute_set", "", "dialog"),)),
    "grease_pencil": (PENCIL, VIEW_3D, (
        ("grease_pencil.bake_grease_pencil_animation", "", "dialog"),
        ("grease_pencil.layer_add", "", "dialog"),
    )),
    "grease_pencil_edit": (PENCIL_EDIT, VIEW_3D, (
        ("grease_pencil.clean_loose", "", "dialog"),
        ("grease_pencil.move_to_layer", ", add_new_layer=True", "dialog"),
    )),
    "armature_edit": (ARMATURE_EDIT, VIEW_3D, (
        ("armature.duplicate_rename", "", "dialog"),
        ("armature.move_to_collection", ", collection_index=-1", "dialog"),
        ("armature.assign_to_collection", ", collection_index=-1", "dialog"),
    )),
    "armature_pose": (ARMATURE_POSE, VIEW_3D, (
        ("armature.move_to_collection", ", collection_index=-1", "dialog"),
        ("poselib.create_pose_asset", "", "dialog"),
    )),
    "sculpt": (SCULPT, VIEW_3D, (
        ("sculpt.paint_mask_extract", "", "dialog"),
        ("brush.asset_save_as", "", "dialog"),
    )),
    "texture_paint": (TEXTURE_PAINT, VIEW_3D, (
        ("paint.add_texture_paint_slot", "", "dialog"),
    )),
    "sequencer": (STRIPS, "SEQUENCE_EDITOR", (
        ("sequencer.enable_proxies", "", "dialog"),
        ("sequencer.images_separate", "", "dialog"),
        ("sequencer.retiming_segment_speed_set", "", "dialog"),
    )),
    "mask": (MASK, "IMAGE_EDITOR", (
        ("mask.move_to_layer", ", add_new_layer=True", "dialog"),
    )),
    "dope_sheet": (KEYS, "DOPESHEET", (("anim.channels_group", "", "dialog"),)),
    "text_editor": (SCRIPT, "TEXT_EDITOR", (("text.unlink", "", "dialog"),)),
    "node_editor": (CUBE, "ShaderNodeTree", (
        ("node.find_node", "", "dialog"),
    )),
}


def _sheet(b):
    return core._header_step(b, "settings:read")


def _alert(b):
    return core._header_step(b, "dialog:read")


def _native_up(b):
    return (_sheet(b).startswith("settings sheet '") or "|" in _alert(b) or
            any(v.cls in b.POPUP_CLASSES for v in b.views()) or
            bool(b.find(ident="SHARiTInfoMark")))  # (The last: About's sheet.)


def _cancel(b):
    if _sheet(b).startswith("settings sheet '"):
        core._header_step(b, "settings:cancel")
    if "|" in _alert(b):
        core._header_step(b, "dialog:cancel")
    time.sleep(0.5)
    b.key("ESC", settle=0.5)


def _walk(b, scene):
    """The scene's dialogs one by one, each in the scene made anew; all the wrong ones together."""
    setup, editor, dialogs = SCENES[scene]
    wrong = []
    for op, args, kind in dialogs:
        b.reset()
        if editor != VIEW_3D:
            strip._editor(b, "TIMELINE")
            b.py(strip.TURN % editor)
            time.sleep(1.0)
        b.py(setup)
        time.sleep(0.4)
        try:
            b.py(CALL % (editor, op, args))
        except Exception as ex:  # (Its poll refused, or it has no such setting.)
            wrong.append("%s: did not open: %s" % (op, str(ex).strip().splitlines()[-1][:160]))
            continue
        time.sleep(1.0)
        drawn = strip._blender_popups(b)
        if drawn:
            wrong.append("%s: BLENDER DRAWS %r" % (op, drawn))
        elif kind == "dialog" and not _native_up(b):
            wrong.append("%s: nothing is up: %r, %r" % (op, _sheet(b), _alert(b)))
        _cancel(b)
    b.reset()
    assert not wrong, "%d of %d dialogs: %s" % (len(wrong), len(dialogs), "; ".join(wrong))


def test_objects_and_the_files_other_dialogs(b):
    _walk(b, "object")


def test_an_image_empties_dialogs(b):
    _walk(b, "image_empty")


def test_a_rigid_bodys_dialogs(b):
    _walk(b, "rigid_body")


def test_curve_edit_modes_dialogs(b):
    _walk(b, "curve")


def test_hair_curves_edit_modes_dialogs(b):
    _walk(b, "curves")


def test_mesh_edit_modes_set_attribute(b):
    _walk(b, "mesh")


def test_select_pattern(b):
    _walk(b, "select_pattern")


def test_a_particle_systems_rekey(b):
    _walk(b, "particles")


def test_a_point_clouds_set_attribute(b):
    _walk(b, "point_cloud")


VALUES = """
import bmesh
_b = bmesh.from_edit_mesh(bpy.data.objects['Cube'].data)
_l = _b.verts.layers.float['Bench']
result = [round(_v[_l], 3) for _v in _b.verts]
"""

STEP = """
_w = bpy.context.window_manager.windows[0]
with bpy.context.temp_override(window=_w, screen=_w.screen):
    bpy.ops.ed.%s()
result = 1
"""


def test_set_attribute_runs_once_on_ok(b):
    """Set Attribute through its sheet: nothing is changed while the sheet is up, OK gives what
    the operator itself gives, and that is one undo step."""
    b.reset()
    b.py(MESH)
    b.py("bpy.ops.mesh.attribute_set('EXEC_DEFAULT', value_float=2.5)\nresult = 1\n")
    expected = b.py(VALUES)
    assert expected == [2.5] * 8, expected
    b.reset()
    b.py(MESH)
    before = b.py(VALUES)
    b.py(STEP % "undo_push")  # (A script's operators make no step: the one to come back to.)
    b.py(CALL % (VIEW_3D, "mesh.attribute_set", ""))
    time.sleep(1.0)
    assert _sheet(b).startswith("settings sheet '"), _sheet(b)
    core._header_step(b, "settings:set:value_float:2.5")
    time.sleep(0.5)
    assert b.py(VALUES) == before, "changed before OK: %r" % b.py(VALUES)
    core._header_step(b, "settings:ok")
    time.sleep(1.0)
    assert b.py(VALUES) == expected, "after OK: %r" % b.py(VALUES)
    b.py(STEP % "undo")
    time.sleep(0.5)
    assert b.py(VALUES) == before, "after one undo: %r" % b.py(VALUES)
    b.py(STEP % "redo")
    time.sleep(0.5)
    assert b.py(VALUES) == expected, "after the redo: %r" % b.py(VALUES)
    b.reset()


ADD_ON = """
import bpy
class BENCH_OT_asks(bpy.types.Operator):
    bl_idname = 'object.bench_asks'
    bl_label = 'Bench Asks'
    bl_options = {'REGISTER', 'UNDO'}
    size: bpy.props.FloatProperty(name='Size', default=1.0)
    def execute(self, context):
        context.object['bench_asks'] = self.size
        return {'FINISHED'}
    def invoke(self, context, event):
        return context.window_manager.invoke_props_popup(self, event)
bpy.utils.register_class(BENCH_OT_asks)
result = 1
"""


def test_an_add_ons_props_popup(b):
    """An add-on's operator that asks with `invoke_props_popup`: the native sheet; OK runs it."""
    b.reset()
    b.py(CUBE)
    b.py(ADD_ON)
    try:
        b.py(CALL % (VIEW_3D, "object.bench_asks", ""))
        time.sleep(1.0)
        drawn = strip._blender_popups(b)
        assert not drawn, "BLENDER DRAWS %r" % drawn
        assert _sheet(b).startswith("settings sheet '"), _sheet(b)
        ran = "result = bpy.data.objects['Cube'].get('bench_asks')"
        assert b.py(ran) is None, "it ran before OK"
        core._header_step(b, "settings:set:size:3")
        core._header_step(b, "settings:ok")
        time.sleep(1.0)
        assert b.py(ran) == 3.0, b.py(ran)
    finally:
        _cancel(b)
        b.py("bpy.utils.unregister_class(bpy.types.OBJECT_OT_bench_asks)\nresult = 1\n")
        b.reset()


def test_adjust_last_operation_from_the_menu(b):
    """Edit > Adjust Last Operation (F9; `screen.redo_last`) after a Move opens the settings Touch's
    own capsule opens, and Blender draws no popup."""
    redo._moved(b)  # (It opens them by the capsule, once.)
    b.key("ESC", settle=0.6)
    b.wait_until(lambda: not b.find(text="Move X", cls="SKNumberField"), what="the settings closed")
    b.py(CALL % (VIEW_3D, "screen.redo_last", ""))
    b.wait_for(text="Move X", cls="SKNumberField")
    drawn = strip._blender_popups(b)
    assert not drawn, "BLENDER DRAWS %r" % drawn
    b.key("ESC", settle=0.6)
    b.reset()


def _redo_says(b, setup, says, editor=VIEW_3D):
    """After `setup` Adjust Last Operation opens nothing, and the row of reports says why."""
    b.reset()
    b.py(CUBE)
    b.py("bpy.ops.transform.translate('EXEC_DEFAULT', True, value=(1, 0, 0))\nresult = 1\n")
    b.py(setup)
    time.sleep(1.0)
    b.py(CALL % (editor, "screen.redo_last", ""))
    b.wait_until(lambda: says in reports._row(b), what="%r on the row (%r)" % (
        says, reports._row(b)))
    drawn = strip._blender_popups(b)
    assert not drawn, "BLENDER DRAWS %r" % drawn
    assert not b.find(ident="SHARIT_PT_last_operator"), "the settings opened"


def test_adjust_last_operation_turned_off_says_so(b):
    hud = """
_w = bpy.context.window_manager.windows[0]
_a = max((a for a in _w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a):
    _a.spaces.active.show_region_hud = %s
result = 1
"""
    try:
        _redo_says(b, hud % False, "Adjust Last Operation is off in the View menu")
    finally:
        b.py(hud % True)
        b.reset()


def test_adjust_last_operation_without_a_3d_view_says_so(b):
    turn = """
for _a in bpy.context.window_manager.windows[0].screen.areas:
    if _a.type == 'VIEW_3D':
        _a.ui_type = 'IMAGE_EDITOR'
result = 1
"""
    try:
        _redo_says(b, turn, "Adjust Last Operation needs a 3D Viewport", editor="IMAGE_EDITOR")
    finally:
        b.reset()


def test_adjust_last_operation_with_nothing_to_adjust_says_so(b):
    """The last operation has no settings (Visual Transform to Transform)."""
    last = """
bpy.ops.object.visual_transform_apply('EXEC_DEFAULT', True)
result = bpy.context.window_manager.operators[-1].bl_idname
"""
    try:
        _redo_says(b, last, "Nothing to adjust")
    finally:
        b.reset()


def test_grease_pencils_dialogs(b):
    _walk(b, "grease_pencil")


def test_grease_pencil_edit_modes_dialogs(b):
    _walk(b, "grease_pencil_edit")


def test_armature_edit_modes_dialogs(b):
    _walk(b, "armature_edit")


def test_pose_modes_dialogs(b):
    _walk(b, "armature_pose")


def test_sculpt_modes_dialogs(b):
    _walk(b, "sculpt")


def test_texture_paints_new_slot(b):
    _walk(b, "texture_paint")


def test_the_sequencers_dialogs(b):
    _walk(b, "sequencer")


def test_a_masks_move_to_a_new_layer(b):
    _walk(b, "mask")


def test_the_dope_sheets_group_channels(b):
    _walk(b, "dope_sheet")


def test_the_text_editors_unlink(b):
    _walk(b, "text_editor")


def test_the_node_editors_find(b):
    _walk(b, "node_editor")


def test_insert_unicode_is_native(b):
    """Text > Insert Unicode, a text object in Edit Mode: Blender's own block, a field for the
    character's number with Insert and Cancel (`editfont.cc`)."""
    b.reset()
    b.py(TEXT)
    b.py(CALL % (VIEW_3D, "font.text_insert_unicode", ""))
    time.sleep(1.0)
    drawn, up = strip._blender_popups(b), _native_up(b)
    _cancel(b)
    b.reset()
    assert not drawn, "Blender draws %r" % (drawn,)
    assert up, "nothing native is up"


SCRIPTED = """
import os
_p = os.path.expanduser('~/Documents/bench_audit_scripts.blend')
_t = bpy.data.texts.new('audit.py')
_t.write('pass')
_t.use_module = True
bpy.ops.wm.save_as_mainfile(filepath=_p, check_existing=False)
bpy.data.texts.remove(_t)
result = [_p, bpy.context.preferences.filepaths.use_scripts_auto_execute]
"""


def test_a_file_with_scripts_asks_natively(b):
    """A file that holds a script opened with scripts off (as shipped): the question is an alert,
    and Continue Safely opens the file without it."""
    b.reset()
    path, scripts_on = b.py(SCRIPTED)
    assert not scripts_on, "this copy's preferences run scripts by themselves"
    try:
        b.py("bpy.ops.wm.open_mainfile(filepath=%r, load_ui=False, use_scripts=False)\nresult = 0"
             % path, window=False)
        b.wait_until(lambda: "Continue Safely" in _alert(b), timeout=10.0,
                     what="the question about scripts (Blender draws %r)"
                     % (strip._blender_popups(b),))
        assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
        assert core._header_step(b, "dialog:button:Continue Safely") == "pressed"
        time.sleep(0.8)
        assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
    finally:
        b.py("import os\nif os.path.exists(%r): os.remove(%r)\nresult = 0" % (path, path),
             window=False)
        b.reset()
