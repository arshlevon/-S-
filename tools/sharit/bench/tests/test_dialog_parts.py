# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25) Dialogs Blender drew in Touch for one part no native row shows: Convert
to Mesh Plane for its row of presets, Add Local Repository for the browse button of its folder."""

from test_operator_dialogs_native import _call, _sheet_opens
from test_rename_everywhere import _no_popup
import test_core as core


def test_convert_to_mesh_plane_is_the_native_sheet_and_converts(b):
    b.reset()
    try:
        b.py("im = bpy.data.images.new('bench', 8, 8)\n"
             "ob = bpy.data.objects.new('ref', None)\nob.empty_display_type = 'IMAGE'\n"
             "ob.data = im\nbpy.context.scene.collection.objects.link(ob)\n"
             "for o in bpy.data.objects:\n    o.select_set(o is ob)\n"
             "bpy.context.view_layer.objects.active = ob\nresult = 1")
        _call(b, "VIEW_3D", "image.convert_to_mesh_plane")
        _sheet_opens(b, "Mesh Plane")
        _no_popup(b, "with the sheet up")
        b.shot("mesh_plane")
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: b.py("result = [o.type for o in bpy.context.scene.objects "
                                  "if o.name.startswith('ref')]") == ["MESH"],
                     timeout=5.0, what="the empty made a mesh plane")
    finally:
        core._header_step(b, "settings:cancel")
        b.reset()


REPOS = ("result = [(r.name, r.use_custom_directory, r.custom_directory) "
         "for r in bpy.context.preferences.extensions.repos if r.name.startswith('Bench')]")


def test_add_local_repository_takes_its_folder(b):
    """The switch is tapped as a person does; the repository made has the name and the folder."""
    b.reset()
    folder = b.py("import tempfile\nresult = tempfile.mkdtemp(prefix='sharit_repo_')")
    try:
        _call(b, "VIEW_3D", "preferences.extension_repo_add", ", type='LOCAL'")
        _sheet_opens(b, "Add Local Repository")
        _no_popup(b, "with the sheet up")
        assert core._header_step(b, "settings:set:name:Bench Repo") == "set"
        b.wait_at_rest(cls="SKSwitch")
        switches = b.find(cls="SKSwitch")
        assert len(switches) == 1, [(v.cls, v.text) for v in switches]
        x, y, w, h = switches[0].visible
        b.tap((x + w - 30.0, y + h / 2.0), settle=1.0)
        b.shot("repo_folder_on")
        print("switch", [(v.text, v.get("v")) for v in b.find(cls="SKSwitch")])
        assert core._header_step(b, "settings:set:custom_directory:" + folder) == "set"
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: len(b.py(REPOS)) == 1, timeout=5.0, what="the repository made")
        name, custom, made = b.py(REPOS)[0]
        assert (name, custom) == ("Bench Repo", True), b.py(REPOS)
        assert made.rstrip("/") == folder.rstrip("/"), b.py(REPOS)
    finally:
        core._header_step(b, "settings:cancel")
        b.py("repos = bpy.context.preferences.extensions.repos\n"
             "for r in [r for r in repos if r.name.startswith('Bench')]:\n"
             "    repos.remove(r)\n"
             "import shutil\nshutil.rmtree(%r, ignore_errors=True)\nresult = 1" % folder)
        b.reset()
