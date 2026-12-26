# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25; the user's rule that nothing in Touch looks like Blender) The dialogs
operators ask in, one by one.

The checks opened one dialog of each kind; this opens each of Blender's own that a person reaches
from a menu, in the editor it belongs to, and checks that Blender draws nothing and that the
native sheet or alert is up; then Cancel. The dialogs Blender builds with parts of its own had no
native form until 12-25, and each has a test of what it does here too:

- the questions with a check box (`wm_files.cc`), in `test_save_question.py`;
- Replace Action... (`anim_ops.cc`), the Outliner's Remap Users (`outliner_edit.cc`), New Project
  (`project_ops.cc`), Set Stereo 3D (`wm_stereo.cc`), Batch Rename (`test_rename_everywhere.py`);
- a dialog whose rows follow a setting: `test_sheet_rows_follow.py`.

The operators are called as their menu row calls them (`INVOKE_DEFAULT`, in the editor's canvas).
The sheet is read and answered through the app's own steps, as in `test_addon_dialog_sheet.py`."""

import time

import test_core as core
import test_frame_strip_markers as strip

CALL = """
_w = bpy.context.window_manager.windows[0]
_a = max((a for a in _w.screen.areas if a.ui_type == %r), key=lambda a: a.width * a.height)
_r = next(r for r in _a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a, region=_r):
    bpy.ops.%s('INVOKE_DEFAULT'%s)
result = 1
"""

CUBE = """
_o = bpy.data.objects['Cube']
bpy.context.view_layer.objects.active = _o
_o.select_set(True)
_o['bench'] = 1.0
if not _o.data.attributes.get('Bench'):
    _o.data.attributes.new('Bench', 'FLOAT', 'POINT')
_o.data.attributes.active = _o.data.attributes['Bench']
if not _o.data.color_attributes:
    _o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
if not bpy.data.actions.get('Walk'):
    _o.location[0] = 0.0
    _o.keyframe_insert('location', frame=1)
    _o.animation_data.action.name = 'Walk'
    bpy.data.actions.new('Run').use_fake_user = True
_s = bpy.context.scene
_s.timeline_markers.clear()
_m = _s.timeline_markers.new('M', frame=5)
_m.select = True
_i = bpy.data.images.get('Tiles') or bpy.data.images.new('Tiles', 32, 32, tiled=True)
result = 1
"""

VIEW_3D = (
    ("wm.batch_rename", ""),
    ("object.select_pattern", ""),
    ("object.paths_calculate", ""),
    ("object.quadriflow_remesh", ""),
    ("nla.bake", ""),
    ("geometry.attribute_add", ""),
    ("geometry.attribute_convert", ""),
    ("geometry.color_attribute_add", ""),
    ("geometry.color_attribute_convert", ""),
    ("anim.replace_action", ""),
    ("image.new", ""),
    ("outliner.orphans_purge", ""),
    ("wm.properties_edit", ", data_path='object', property_name='bench'"),
    ("wm.properties_edit_value", ", data_path='object', property_name='bench'"),
    ("wm.set_stereo_3d", ""),
    ("wm.clear_recent_files", ""),
    ("project.new", ""),
    ("preferences.asset_library_add", ", type='REMOTE'"),
    ("preferences.extension_repo_add", ", type='REMOTE'"),
)
EDIT_MODE = (
    ("uv.pack_islands", ""),
    ("uv.smart_project", ""),
    ("uv.lightmap_pack", ""),
    ("uv.follow_active_quads", ""),
)
POSE_MODE = (
    ("pose.paths_calculate", ""),
)
IMAGE_EDITOR = (
    ("image.new", ""),
    ("image.resize", ""),
    ("image.tile_add", ""),
    ("image.tile_fill", ""),
)


def _sheet(b):
    return core._header_step(b, "settings:read")


def _alert(b):
    return core._header_step(b, "dialog:read")


def _alert_up(b):
    return "|" in _alert(b)


def _sheet_up(b):
    return _sheet(b).startswith("settings sheet '")


def _call(b, ui_type, op, args=""):
    b.py(CALL % (ui_type, op, args))


def _cancel(b):
    if _sheet_up(b):
        core._header_step(b, "settings:cancel")
    if _alert_up(b):
        core._header_step(b, "dialog:cancel")
    time.sleep(0.6)


def _set(b, prop, value):
    answer = core._header_step(b, "settings:set:%s:%s" % (prop, value))
    assert answer == "set", "%s: %r; the sheet: %r" % (prop, answer, _sheet(b))


def _sheet_opens(b, what):
    b.wait_until(lambda: _sheet_up(b) and "rows shown" in _sheet(b), timeout=6.0,
                 what="%s's native sheet (Blender draws %r)" % (what, strip._blender_popups(b)))


def _walk(b, ui_type, dialogs, again=None):
    """Each dialog opened and cancelled; all the wrong ones named together. `again`: makes the
    place afresh after one Blender drew, which would stay up over the next ones."""
    wrong = []
    for op, args in dialogs:
        try:
            _call(b, ui_type, op, args)
        except Exception as ex:  # (Its poll refused, or it has no such setting.)
            wrong.append("%s: did not open: %s" % (op, str(ex).strip().splitlines()[-1][:120]))
            continue
        time.sleep(1.0)
        drawn = strip._blender_popups(b)
        sheet, alert = _sheet(b), _alert(b)
        if drawn:
            wrong.append("%s: Blender draws %r" % (op, drawn))
        elif _sheet_up(b):
            if "rows shown" not in sheet or "NO ROWS" in sheet or "FAIL" in sheet:
                wrong.append("%s: its sheet: %s" % (op, sheet))
        elif "|" not in alert and not [v for v in b.views() if v.cls in b.POPUP_CLASSES]:
            wrong.append("%s: nothing native is up: %r, %r" % (op, sheet, alert))
        _cancel(b)
        if strip._blender_popups(b) or b.blender_ui():
            b.key("ESC", settle=0.6)
            if again is not None:
                again()
        for popup in [v for v in b.views() if v.cls in b.POPUP_CLASSES][:1]:
            b.tap(b.view3d_point(0.05, 0.5), settle=0.5)
    assert not wrong, "%d of %d dialogs: %s" % (len(wrong), len(dialogs), "; ".join(wrong))


def test_the_3d_views_and_the_files_dialogs_are_native(b):
    def cube():
        b.reset()
        b.py(CUBE)
    cube()
    _walk(b, "VIEW_3D", VIEW_3D, cube)


def test_edit_modes_uv_dialogs_are_native(b):
    b.reset()
    b.py(CUBE + "bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')")
    _walk(b, "VIEW_3D", EDIT_MODE)


def test_pose_modes_dialogs_are_native(b):
    b.reset()
    b.py("bpy.ops.object.armature_add()\nbpy.ops.object.mode_set(mode='POSE')\nresult = 1")
    _walk(b, "VIEW_3D", POSE_MODE)


def _drawer_as(b, ui_type):
    b.reset()
    strip._editor(b, "TIMELINE")
    b.py(strip.TURN % ui_type)
    time.sleep(1.0)


def test_the_image_and_text_editors_dialogs_are_native(b):
    _drawer_as(b, "IMAGE_EDITOR")
    b.py(CUBE)
    b.py("for _a in bpy.context.window_manager.windows[0].screen.areas:\n"
         "    if _a.ui_type == 'IMAGE_EDITOR':\n"
         "        _a.spaces.active.image = bpy.data.images['Tiles']\nresult = 1")
    _walk(b, "IMAGE_EDITOR", IMAGE_EDITOR)
    _drawer_as(b, "TEXT_EDITOR")
    b.py("_t = bpy.data.texts.new('Bench')\n"
         "for _a in bpy.context.window_manager.windows[0].screen.areas:\n"
         "    if _a.ui_type == 'TEXT_EDITOR':\n"
         "        _a.spaces.active.text = _t\nresult = 1")
    _walk(b, "TEXT_EDITOR", (("text.jump", ""),))


def test_replace_action_picks_the_new_action(b):
    b.reset()
    b.py(CUBE)
    _call(b, "VIEW_3D", "anim.replace_action")
    _sheet_opens(b, "Replace Action")
    _set(b, "new_action", "Run")
    assert core._header_step(b, "settings:ok") == "pressed"
    b.wait_until(lambda: b.py("result = bpy.data.objects['Cube'].animation_data.action.name")
                 == "Run", timeout=5.0, what="the Cube's action replaced by Run")


def test_remap_users_gives_the_cube_the_other_material(b):
    b.reset()
    _drawer_as(b, "OUTLINER")
    b.py("_old = bpy.data.materials.new('Old')\nbpy.data.materials.new('New')\n"
         "_d = bpy.data.objects['Cube'].data\n_d.materials.clear()\n_d.materials.append(_old)\n"
         "result = 1")
    uid = b.py("result = bpy.data.materials['Old'].session_uid")
    _call(b, "OUTLINER", "outliner.id_remap",
          ", id_type='MATERIAL', old_id=%d, new_id=%d" % (uid, uid))
    _sheet_opens(b, "Remap Users")
    _set(b, "new_choice", "New")
    assert core._header_step(b, "settings:ok") == "pressed"
    b.wait_until(lambda: b.py("result = bpy.data.objects['Cube'].data.materials[0].name")
                 == "New", timeout=5.0, what="the Cube's material remapped to New")


def test_new_project_makes_the_project(b):
    b.reset()
    folder = b.py("import os, shutil\n_d = os.path.expanduser('~/Documents/bench_project')\n"
                  "shutil.rmtree(_d, ignore_errors=True)\nresult = _d")
    try:
        _call(b, "VIEW_3D", "project.new")
        _sheet_opens(b, "New Project")
        _set(b, "name", "Bench Project")
        prop = "existing_directory" if "existing_directory" in _sheet(b) else "directory"
        _set(b, prop, folder)
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: b.py("import os\nresult = [f for _p, _d, _f in os.walk(%r)\n"
                                  "          for f in _d + _f]" % folder, window=False),
                     timeout=8.0, what="the project's files in its folder")
        assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
    finally:
        # (The project open in the app would refuse the next test's New Project.)
        b.py("if bpy.ops.project.close.poll():\n    bpy.ops.project.close()\nresult = 1",
             window=False)
        b.py("import shutil\nshutil.rmtree(%r, ignore_errors=True)\nresult = 1" % folder,
             window=False)
        b.reset()


def test_set_stereo_3d_sets_the_windows_display(b):
    """Its rows follow the display mode; Set gives the window what the sheet shows, Cancel
    leaves it."""
    b.reset()
    mode = ("_s = bpy.context.window_manager.windows[0].stereo_3d_display\n"
            "result = [_s.display_mode, _s.interlace_type]")
    before = b.py(mode)
    try:
        for button in ("cancel", "ok"):
            _call(b, "VIEW_3D", "wm.set_stereo_3d")
            _sheet_opens(b, "Set Stereo 3D")
            _set(b, "display_mode", "INTERLACE")
            b.wait_until(lambda: "interlace_type" in _sheet(b) and "rows shown" in _sheet(b),
                         timeout=5.0, what="Interlace's own settings (%r)" % _sheet(b))
            _set(b, "interlace_type", "COLUMN_INTERLEAVED")
            time.sleep(0.8)
            assert core._header_step(b, "settings:" + button)
            time.sleep(1.0)
            wanted = before if button == "cancel" else ["INTERLACE", "COLUMN_INTERLEAVED"]
            assert b.py(mode) == wanted, "after %s: %r" % (button, b.py(mode))
    finally:
        b.py("bpy.ops.wm.set_stereo_3d(display_mode=%r, interlace_type=%r)\nresult = 1" % (
            before[0], before[1]))


def test_insert_unicode_is_native_and_inserts(b):
    """A text object in Edit Mode, Text > Insert Unicode: a sheet with the code; a code that is
    none inserts nothing."""
    b.reset()
    b.py("bpy.ops.object.text_add()\nbpy.ops.object.mode_set(mode='EDIT')\nresult = 1")
    # (Leaving Edit Mode writes the text to the object.)
    body = ("bpy.ops.object.mode_set(mode='OBJECT')\n_t = bpy.context.object.data.body\n"
            "bpy.ops.object.mode_set(mode='EDIT')\nresult = _t")
    before = b.py(body)
    for code, more in (("zz", ""), ("e9", "\u00e9")):
        _call(b, "VIEW_3D", "font.text_insert_unicode")
        _sheet_opens(b, "Insert Unicode")
        assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
        _set(b, "codepoint", code)
        assert core._header_step(b, "settings:ok") == "pressed"
        time.sleep(1.0)
        assert b.py(body) == before + more, "%s: %r" % (code, b.py(body))
    b.reset()


BOX = """
class BENCH_OT_box(bpy.types.Operator):
    bl_idname = 'bench.box'
    bl_label = 'A Boxed Text'
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)
    def draw(self, context):
        self.layout.box().label(text='Only text in a box')
    def execute(self, context):
        bpy.context.scene['bench_box'] = 1
        return {'FINISHED'}
bpy.utils.register_class(BENCH_OT_box)
result = 1
"""


def test_an_add_ons_dialog_of_text_in_a_box_is_an_alert(b):
    b.reset()
    b.py(BOX)
    try:
        _call(b, "VIEW_3D", "bench.box")
        b.wait_until(lambda: "A Boxed Text |" in _alert(b), timeout=6.0,
                     what="the alert (Blender draws %r; %s)" % (
                         strip._blender_popups(b), _alert(b)))
        assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
        assert core._header_step(b, "dialog:button:OK") == "pressed", _alert(b)
        b.wait_until(lambda: b.py("result = bpy.context.scene.get('bench_box')") == 1,
                     timeout=5.0, what="the operator run by OK")
    finally:
        b.py("bpy.utils.unregister_class(bpy.types.BENCH_OT_box)\nresult = 1")


RENAME_LIBRARY = """
import os, shutil
_d = os.path.expanduser('~/Documents/bench_rename_asset')
_libs = bpy.context.preferences.filepaths.asset_libraries
for _l in [l for l in _libs if l.name == 'Bench Rename']:
    _libs.remove(_l)
shutil.rmtree(_d, ignore_errors=True)
if %r:
    os.makedirs(_d)
    _m = bpy.data.materials.new('Bench Old')
    _m.asset_mark()
    bpy.data.libraries.write(os.path.join(_d, 'one.asset.blend'), {_m}, fake_user=True)
    bpy.data.materials.remove(_m)
    _libs.new(name='Bench Rename', directory=_d)
result = 1
"""


def test_rename_asset_is_native(b):
    """The Asset Browser's Asset > Rename Asset..., for an asset of a library of one's own."""
    import test_asset_catalogs as assets
    import test_drawer_headers_anim as anim
    b.reset()
    b.py(RENAME_LIBRARY % True)
    try:
        anim._layout_with(b, "Asset Browser", "ASSETS")
        b.py(assets.ASSETS + "_s.params.asset_library_reference = 'Bench Rename'")
        b.wait_until(lambda: b.py(assets.LISTED), timeout=10.0, what="the library's asset")
        b.py(CALL % ("ASSETS", "file.select_all", ", action='SELECT'"))
        time.sleep(0.6)
        _walk(b, "ASSETS", (("asset.external_asset_rename", ""),))
    finally:
        b.py(RENAME_LIBRARY % False)
        b.reset()
