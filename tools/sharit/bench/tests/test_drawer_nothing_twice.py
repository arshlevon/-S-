# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, UX rule 42) Nothing in the drawer shows twice (the user: "the animation
workspace has 2 dope sheets, seems redundant one is enough"; "Do this for all workspaces"). An
editor's own mode switch is in the tab's menu, not a second button beside the tab; no control in
the bar repeats a tab's title, and no workspace of the startup file or a template starts with two
tabs of the same title."""

import time

import test_drawer_any_editor as drawer
import test_drawer_name_picks as picks
import test_drawer_tabs_add as add
import workspace_steps as steps
from workspace_steps import MENU_ROW

BAR = "drawer.bar"
TEMPLATES = ("", "2D_Animation", "Sculpting", "Storyboarding", "VFX", "Video_Editing")
READ = ("bpy.ops.wm.read_homefile(app_template=%r, use_factory_startup=True)\nresult = 1")
WORKSPACES = "result = [w.name for w in bpy.data.workspaces]"
SHOW = ("bpy.context.window_manager.windows[0].workspace = bpy.data.workspaces[%r]\nresult = 1")
SPACE = ("_w = bpy.context.window_manager.windows[0]\n"
         "_s = [a for a in _w.screen.areas if a.ui_type == %r][0].spaces.active\n")
CONTROLS = ("SKButton", "SKPullDownButton", "SKSegmentView", "SKToggleButton")
# The Dope Sheet's modes: Blender's value and name.
DOPE = (("ACTION", "Action Editor"), ("SHAPEKEY", "Shape Key Editor"),
        ("GPENCIL", "Grease Pencil"), ("DOPESHEET", "Dope Sheet"))


def _titles(b):
    """The titles that show in the bar, left to right."""
    bar = b.one(ident=BAR)
    found = [v for v in b.find(inside=bar, refresh=False) if v.cls in CONTROLS and v.text and
             v.frame[2] > 0]
    return [v.text for v in sorted(found, key=lambda v: v.frame[0])]


def _open_drawer(b):
    button = b.find(text="Drawer", cls="SKToggleButton")
    if button and button[0].get("v") != "1":
        b.tap(button[0], settle=1.0)
    return bool(b.find(ident=BAR))


def _twice(b):
    """The titles that show more than once in the bar, and the tabs."""
    tabs = add._tabs(b)[0]
    titles = _titles(b)
    return sorted(set(t for t in titles if titles.count(t) > 1) |
                  set(t for t in tabs if tabs.count(t) > 1)), tabs


def _every_workspace(b, template):
    b.reset()
    wrong, seen = [], []
    try:
        b.py(READ % template, timeout=60.0)
        time.sleep(1.5)
        for name in b.py(WORKSPACES):
            b.py(SHOW % name)
            time.sleep(1.2)
            if not _open_drawer(b):
                continue
            twice, tabs = _twice(b)
            seen.append((name, tabs))
            if twice:
                wrong.append((name, twice, tabs))
    finally:
        b.py(READ % "", timeout=60.0)
        time.sleep(1.0)
        b.reset()
    print("STARTS", template or "startup", seen)
    assert seen, "no workspace with a drawer"
    assert not wrong, "(workspace, twice in the bar, its tabs): %r" % wrong


def test_no_title_twice_in_the_startup_files_workspaces(b):
    _every_workspace(b, "")


def test_no_title_twice_in_the_2d_animation_template(b):
    _every_workspace(b, "2D_Animation")


def test_no_title_twice_in_the_sculpting_template(b):
    _every_workspace(b, "Sculpting")


def test_no_title_twice_in_the_storyboarding_template(b):
    _every_workspace(b, "Storyboarding")


def test_no_title_twice_in_the_vfx_template(b):
    _every_workspace(b, "VFX")


def test_no_title_twice_in_the_video_editing_template(b):
    _every_workspace(b, "Video_Editing")


def test_no_editor_the_drawer_shows_has_its_title_twice(b):
    """Every editor of the types menu, picked for Layout's one tab."""
    picks._drawer_open(b, "Layout")
    names = []
    for group in picks.GROUPS:
        g = [r for r in picks._menu(b, b.one(ident=picks.NAME)) if r.text == group][0]
        names += [r.text for r in drawer._open_submenu(b, g)]
        steps.close_list(b)
    wrong = []
    for name in names:
        add._from_menu(b, b.one(ident=picks.NAME), name)
        twice, tabs = _twice(b)
        if twice:
            wrong.append((name, twice))
    assert len(names) >= 15, "the menu's editors: %r" % names
    assert not wrong, "(editor, twice in the bar): %r" % wrong


def _pick_mode(b, name):
    """`name` from the "Mode" section of the tab's menu."""
    tabs = b.find(ident=add.TABS)
    if tabs:
        names, showing = add._tabs(b)
        source = add._segment(b, names.index(showing))
    else:
        source = b.one(ident=picks.NAME)
    rows = [r for r in picks._menu(b, source) if r.text == name]
    assert rows, "no %r in the tab's menu" % name
    b.tap(rows[0])
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.8)


def _modes(b, editor, ui_type, prop, choices, titled):
    picks._drawer_open(b, "Layout")
    add._from_menu(b, b.one(ident=picks.NAME), editor)
    for value, name in choices:
        _pick_mode(b, name)
        got = b.py(SPACE % ui_type + "result = _s.%s" % prop)
        assert got == value, "%s picked: %s is %r" % (name, prop, got)
        title = b.one(ident=picks.NAME).text
        assert title == (name if titled else editor), "%s: the tab reads %r" % (name, title)
        assert not _twice(b)[0], "%s twice in the bar: %r" % (name, _titles(b))
        rows = picks._menu(b, b.one(ident=picks.NAME))
        checked = [r.text for r in rows if picks._checked(r) and r.text not in picks.GROUPS]
        steps.close_list(b)
        # (The Movie Clip Editor's view while tracking is a section of its own after the modes.)
        assert checked[:1] == [name] and len(checked) <= 1 + (name == "Tracking"), \
            "the menu checks %r in mode %s" % (checked, name)


def test_the_dope_sheets_modes_are_in_the_tabs_menu_and_its_title(b):
    _modes(b, "Dope Sheet", "DOPESHEET", "ui_mode", DOPE, True)


def test_the_image_editors_modes_are_in_the_tabs_menu_and_its_name_stays(b):
    _modes(b, "Image Editor", "IMAGE_EDITOR", "ui_mode",
           (("PAINT", "Paint"), ("MASK", "Mask"), ("VIEW", "View")), False)


def test_the_clip_editors_modes_are_in_the_tabs_menu_and_its_name_stays(b):
    _modes(b, "Movie Clip Editor", "CLIP_EDITOR", "mode",
           (("MASK", "Mask"), ("TRACKING", "Tracking")), False)


def test_the_clip_editors_views_are_in_the_tabs_menu_while_it_tracks(b):
    picks._drawer_open(b, "Layout")
    add._from_menu(b, b.one(ident=picks.NAME), "Movie Clip Editor")
    for value, name in (("GRAPH", "Graph"), ("DOPESHEET", "Dope Sheet"), ("CLIP", "Clip")):
        _pick_mode(b, name)
        got = b.py(SPACE % "CLIP_EDITOR" + "result = [_s.mode, _s.view]")
        assert got == ["TRACKING", value], "%s picked: %r" % (name, got)
        assert name not in _titles(b), "%s is in the bar too: %r" % (name, _titles(b))
    _pick_mode(b, "Mask")
    rows = [r.text for r in picks._menu(b, b.one(ident=picks.NAME))]
    steps.close_list(b)
    assert "Graph" not in rows, "a mask has no views: %r" % rows


def test_the_sequencers_views_are_in_the_tabs_menu_and_its_title(b):
    _modes(b, "Video Sequencer", "SEQUENCE_EDITOR", "view_type",
           (("PREVIEW", "Preview"), ("SEQUENCER", "Sequencer")), True)


def test_the_mode_is_kept_in_the_file(b):
    path = "import os\n_p = os.path.expanduser('~/Documents/bench_nothing_twice.blend')\n"
    picks._drawer_open(b, "Layout")
    add._from_menu(b, b.one(ident=picks.NAME), "Dope Sheet")
    _pick_mode(b, "Action Editor")
    try:
        b.py(path + "bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)\nresult = 1")
        b.py(READ % "", timeout=60.0)
        time.sleep(1.0)
        b.py(path + "bpy.ops.wm.open_mainfile(filepath=_p)\nresult = 1", timeout=30.0)
        time.sleep(1.5)
        assert _open_drawer(b), "no drawer in the file opened again"
        title = b.one(ident=picks.NAME).text
    finally:
        b.py(path + "os.path.exists(_p) and os.remove(_p)\nresult = 1")
        b.py(READ % "", timeout=60.0)
        time.sleep(1.0)
        b.reset()
    assert title == "Action Editor", "opened again, the tab reads %r" % title
