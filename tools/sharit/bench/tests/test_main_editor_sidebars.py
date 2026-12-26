# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") A main editor's sidebar,
full screen, is native: the toolbar's N Panel (since 12-21, the user's U6; until then the Editors
list's Blender's Own > Sidebar) opens, in its pane, the set the drawer
bar's Sidebar button opens (interface, 12-16: every category of the editor's own sidebar, the
panels the layout reader reads whole; the others are left out of Touch, as the user's rule of
12-14 says). Blender's own sidebar region is never drawn, and nothing offers it. An editor whose
sidebar holds nothing has the N Panel dimmed.

By touch: the drawer made that editor, the bar's Fill Screen, the toolbar's N Panel.
Each test writes what shows and what is left out to the run folder
(`main_editor_sidebars.txt`): Blender's Python panels its sidebar would show now (by their own
`poll`), against the section titles of the native pane. (Panels written in C are not in that
list; for them the pane's titles are the record.)"""

import json
import os
import time

import test_canvas_touches_clip as tcc
import test_canvas_touches_seq as tcs
import test_channel_search as search
import test_drawer_regions as dr
import test_editors_native_chrome as chrome
import workspace_steps as steps

FILL, MAIN_BAR, MAIN_EXIT = search.FILL, search.MAIN_BAR, search.MAIN_EXIT
NOTE = "main_editor_sidebars.txt"

# Blender's Python panels of the main editor's sidebar that would show now (their poll), with
# their categories, top-level only.
PANELS = """
w = bpy.context.window_manager.windows[0]
a = max([a for a in w.screen.areas if a.ui_type == %r], key=lambda a: a.width * a.height)
r = next(r for r in a.regions if r.type == 'UI')
def subs(c):
    for s in c.__subclasses__():
        yield s
        yield from subs(s)
out = []
with bpy.context.temp_override(window=w, area=a, region=r):
    for cls in sorted(set(subs(bpy.types.Panel)), key=lambda c: c.__name__):
        if getattr(cls, 'bl_space_type', None) != a.type or \\
           getattr(cls, 'bl_region_type', None) != 'UI' or getattr(cls, 'bl_parent_id', ''):
            continue
        try:
            ok = cls.poll(bpy.context) if hasattr(cls, 'poll') else True
        except Exception:
            ok = False
        if ok:
            out.append([getattr(cls, 'bl_category', ''), cls.__name__, cls.bl_label])
result = out
"""

SETUP = {
    "DOPESHEET": search.KEYS,
    "CLIP_EDITOR": tcc.CLIP + "\n_a = [a for a in bpy.context.screen.areas if a.ui_type == "
                   "'CLIP_EDITOR'][0]\n_a.spaces.active.clip = bpy.data.movieclips[0]\n",
    "IMAGE_EDITOR": "img = bpy.data.images.new('bench_image', 64, 64)\n"
                    "_a = [a for a in bpy.context.screen.areas if a.ui_type == 'IMAGE_EDITOR'][0]\n"
                    "_a.spaces.active.image = img\nresult = 1\n",
    # (The strip active, in the Layout workspace the drawer is in: its Strip panels show.)
    "SEQUENCE_EDITOR": tcs.STRIPS + "bpy.context.workspace.sequencer_scene = sc\n"
                       "ed.active_strip = s\ns.select = True\nresult = 1\n",
    # (A node active in each node editor: its Node panels show.)
    "ShaderNodeTree": "o = bpy.data.objects['Cube']\nbpy.context.view_layer.objects.active = o\n"
                      "t = o.active_material.node_tree\n"
                      "t.nodes.active = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')\n"
                      "result = 1\n",
    "GeometryNodeTree": "o = bpy.data.objects['Cube']\nbpy.context.view_layer.objects.active = o\n"
                        "g = bpy.data.node_groups.new('bench_gn', 'GeometryNodeTree')\n"
                        "g.interface.new_socket('Geometry', in_out='INPUT', "
                        "socket_type='NodeSocketGeometry')\n"
                        "g.interface.new_socket('Geometry', in_out='OUTPUT', "
                        "socket_type='NodeSocketGeometry')\n"
                        "g.nodes.new('NodeGroupInput')\ng.nodes.new('NodeGroupOutput')\n"
                        "g.nodes.active = g.nodes.new('GeometryNodeSetPosition')\n"
                        "o.modifiers.new('GN', 'NODES').node_group = g\nresult = 1\n",
    "CompositorNodeTree": "sc = bpy.context.scene\n"
                          "g = bpy.data.node_groups.new('bench_comp', 'CompositorNodeTree')\n"
                          "sc.compositing_node_group = g\n"
                          "g.nodes.active = g.nodes.new('CompositorNodeBlur')\nresult = 1\n",
    "TEXT_EDITOR": "t = bpy.data.texts.new('bench_text')\nt.write('print(1)\\n')\n"
                   "_a = [a for a in bpy.context.screen.areas if a.ui_type == 'TEXT_EDITOR'][0]\n"
                   "_a.spaces.active.text = t\nresult = 1\n",
}


def _record(b, line):
    path = os.path.join(b.docs, "run", NOTE)
    with open(path, "a") as f:
        f.write(json.dumps(line) + "\n")


def _blenders_sidebar(b, space):
    return [d for d in b.blender_drawn() if d["area"] == space and d["region"] == "UI"]


def _main_sidebar(b, ui_type):
    """The editor `ui_type` full screen: no row of Blender's sidebar; its Sidebar row, when there
    is one, opens the native set. Writes the record; returns it."""
    b.reset()
    dr._drawer(b, ui_type)
    if ui_type in SETUP:
        b.py(SETUP[ui_type])
        time.sleep(1.0)
    b.tap(b.wait_for(ident=FILL))
    b.wait_for(ident=MAIN_BAR)
    space = b.py("w = bpy.context.window_manager.windows[0]\n"
                 "result = max([a for a in w.screen.areas if a.ui_type == %r],"
                 " key=lambda a: a.width * a.height).type" % ui_type)
    line = {"editor": ui_type}
    try:
        assert not chrome._region_shown(b, space, "UI"), "Blender's sidebar is open full screen"
        assert not _blenders_sidebar(b, space), "Blender's sidebar is drawn full screen"
        panels = b.py(PANELS % ui_type)
        own = [r.text for r in steps.editors_list(b).get("Blender's Own", [])]
        steps.close_list(b)
        assert not own, "the Editors list has Blender's Own rows: %r" % own
        # (-=S=- interface, 12-21, the user's U6: the toolbar's N Panel opens the sidebar in its
        # pane in the dock's column; dimmed while the sidebar holds nothing.)
        live = steps.pane_live(b, steps.NPANEL)
        line["rows"] = ["N Panel"] if live else []
        titles = []
        if live:
            chrome._blenders_own(b, "Sidebar")
            # (Rows, or a button: the Spreadsheet's Filters holds only Add Row Filter.)
            b.wait_until(lambda: steps.pane_contents(b, steps.NPANEL)[1], timeout=6.0,
                         what="the sidebar natively in its pane, not empty (it shows %r)" % (
                             steps.pane_contents(b, steps.NPANEL),))
            titles, texts = steps.pane_contents(b, steps.NPANEL)
            assert not chrome._region_shown(b, space, "UI"), "Blender's own sidebar opened too"
            assert not _blenders_sidebar(b, space), "Blender's own sidebar is drawn"
            steps.close_pane(b, steps.NPANEL)
        else:
            texts = []
        line["shows"] = titles
        line["python_panels"] = [[c, n, l] for c, n, l in panels]
        line["left_out"] = [[c, n, l] for c, n, l in panels if l and l not in texts]
        assert not _blenders_sidebar(b, space), "Blender's own sidebar is drawn after"
        return line
    finally:
        _record(b, line)
        b.tap(b.wait_for(ident=MAIN_EXIT))
        b.wait_for(ident=search.headers.BAR)


def test_the_dope_sheets_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "DOPESHEET")


def test_the_movie_clip_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "CLIP_EDITOR")


def test_the_file_browsers_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "FILES")


def test_the_asset_browsers_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "ASSETS")


def test_the_image_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "IMAGE_EDITOR")


def test_the_uv_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "UV")


def test_the_shader_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "ShaderNodeTree")


def test_the_geometry_node_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "GeometryNodeTree")


def test_the_compositors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "CompositorNodeTree")


def test_the_texture_node_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "TextureNodeTree")


def test_the_sequencers_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "SEQUENCE_EDITOR")


def test_the_spreadsheets_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "SPREADSHEET")


def test_the_text_editors_sidebar_full_screen_is_native_or_absent(b):
    _main_sidebar(b, "TEXT_EDITOR")
