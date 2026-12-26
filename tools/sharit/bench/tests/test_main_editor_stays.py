# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24) The workspace's main editor stays the main one, however many editors Touch
adds to the workspace.

Every editor Touch makes (a drawer tab's; until rule 41 the Assets pane's) is split off the main
editor in Blender's layout, a quarter of it each time, and the main editor was picked by size: in
Compositing and Geometry Nodes one split made another editor the main one. The frame's marks on the
screen are kept with each editor's type, and dropped where a file was arranged anew elsewhere.
"""

import time

import test_drawer_tabs_add as tabs
import workspace_steps as steps
from workspace_steps import READ_SCREEN

# (None is in a workspace of Blender's below.)
MORE = ("Python Console", "Nonlinear Animation", "Asset Browser")
COUNT = "result = len(bpy.context.window_manager.windows[0].screen.areas)"


def _main(b):
    """The `ui_type` of the editor that fills the window (the widest at the window's top)."""
    state = b.py(READ_SCREEN)
    win_w, win_h = state["window"]
    on = [a for a in state["areas"]
          if a["type"] not in ("TOPBAR", "STATUSBAR") and a["rect"][0] >= 0 and
          a["rect"][1] >= 0 and a["rect"][0] + a["rect"][2] <= win_w + 1 and
          a["rect"][1] + a["rect"][3] <= win_h + 1]
    return max(on, key=lambda a: a["rect"][2] * a["rect"][3])["ui_type"]


def _shut(b):
    if b.one(text="Drawer", cls="SKToggleButton").get("v") == "1":
        steps.toggle(b, "Drawer")
    time.sleep(0.6)


def _workspace(b, workspace):
    b.reset()
    steps.switch_workspace(b, workspace)
    _shut(b)
    return _main(b), b.py(COUNT)


def _more_tabs(b, names):
    """Each of `names` as one more tab, a tab closed first where there are three."""
    steps.toggle(b, "Drawer")
    b.wait_for(ident=tabs.BAR, timeout=8.0)
    time.sleep(0.6)
    for name in names:
        if not b.find(ident=tabs.ADD):
            tabs._close_tab(b)
        tabs._add(b, name)
    _shut(b)


def _stays_after_one(b, workspace):
    main, count = _workspace(b, workspace)
    try:
        _more_tabs(b, MORE[:1])
        assert b.py(COUNT) == count + 1, "the tab made no editor"
        assert _main(b) == main, "%s: the main editor was %s, is %s" % (workspace, main, _main(b))
    finally:
        b.reset()


def test_one_more_tab_leaves_compositings_main_editor(b):
    _stays_after_one(b, "Compositing")


def _stays_after_three(b, workspace):
    main, count = _workspace(b, workspace)
    try:
        for nth, name in enumerate(MORE, 1):
            _more_tabs(b, (name,))
            assert _main(b) == main, "%s after %d: %s, was %s" % (workspace, nth, _main(b), main)
        # (A closed tab's editor is used again: fewer than three are made. Geometry Nodes and
        # Shading start with three tabs, where none is; theirs are the files below.)
        assert b.py(COUNT) > count, "%s: no editor made" % workspace
    finally:
        b.reset()


def test_compositings_main_editor_stays_after_three(b):
    _stays_after_three(b, "Compositing")


def test_animations_main_editor_stays_after_three(b):
    _stays_after_three(b, "Animation")


SCREEN = "_s = bpy.context.window_manager.windows[0].screen\n"
MARK = "sharit_main_editor"


def _save(b):
    b.py(tabs.FILE + "bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)\nresult = 1")


def _open(b):
    b.py(tabs.FILE + "bpy.ops.wm.open_mainfile(filepath=_p, load_ui=True)\nresult = 1",
         timeout=30.0)
    time.sleep(2.0)
    _shut(b)


def test_a_file_saved_and_opened_again_keeps_the_main_editor(b):
    main, _ = _workspace(b, "Compositing")
    try:
        _more_tabs(b, MORE[:1])
        _save(b)
        _open(b)
        assert b.py(SCREEN + "result = %r in _s" % MARK), "no mark in the file"
        assert _main(b) == main, "opened again: %s, was %s" % (_main(b), main)
    finally:
        tabs._clean(b)


def test_a_file_split_by_a_build_without_the_mark_has_its_main_editor_back(b):
    main, _ = _workspace(b, "Compositing")
    try:
        _more_tabs(b, MORE[:1])
        b.py(SCREEN + "if %r in _s:\n    del _s[%r]\nresult = 1" % (MARK, MARK))
        _save(b)
        _open(b)
        assert _main(b) == main, "without a mark: %s, was %s" % (_main(b), main)
    finally:
        tabs._clean(b)


# A file as the builds before this mark saved it: each split of the largest editor, as they picked
# the main one; the first new editor is the Assets pane's, by its mark.
OLD_FILE = tabs.FILE + r"""
import ctypes
_win = bpy.context.window
_places = []
for _type in %r:
    _main = max((a for a in _win.screen.areas if a.type != 'TOPBAR'),
                key=lambda a: a.width * a.height)
    _region = next(r for r in _main.regions if r.type == 'WINDOW')
    _before = set(a.as_pointer() for a in _win.screen.areas)
    ctypes.CDLL(None).SHARIT_benchTouchLeftOut(1)  # (Touch's own split.)
    try:
        with bpy.context.temp_override(window=_win, area=_main, region=_region):
            bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.25)
    finally:
        ctypes.CDLL(None).SHARIT_benchTouchLeftOut(0)
    _all = list(_win.screen.areas)
    _made = [i for i, a in enumerate(_all) if a.as_pointer() not in _before]
    assert len(_made) == 1, 'the split made %%d areas' %% len(_made)
    _all[_made[0]].ui_type = _type
    _places.append(_made[0])
_win.screen['sharit_assets_pane'] = [len(_all), _places[0]]
# (usd, 12-25) Nor the drawer's tabs, which those builds did not keep: a change of an editor's type
# keeps them now when the drawer shows it (Scripting: the split's new editor is its largest).
for _mark in ('sharit_main_editor', 'sharit_drawer_tabs'):
    if _mark in _win.screen:
        del _win.screen[_mark]
bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)
result = [a.ui_type for a in _all]
"""


def open_old_file(b, workspace, types=("ASSETS",)):
    """`workspace` as those builds left it, saved and opened again here."""
    b.reset()
    steps.switch_workspace(b, workspace)
    made = b.py(OLD_FILE % (list(types),))
    assert all(t in made for t in types), made
    b.py(tabs.FILE + "bpy.ops.wm.open_mainfile(filepath=_p, load_ui=True)\nresult = 1",
         timeout=30.0)
    time.sleep(2.0)
    now = b.py(tabs.AREAS)
    assert all(t in now for t in types), "the file has not the editors made: %r" % now


def _back_in_a_file(b, workspace, types):
    """Those builds showed another editor as the main one by then, and split that one next."""
    main, _ = _workspace(b, workspace)
    try:
        open_old_file(b, workspace, types)
        _shut(b)
        assert _main(b) == main, "%s after %d splits, opened: %s, was %s" % (
            workspace, len(types), _main(b), main)
    finally:
        tabs._clean(b)


def test_a_file_saved_after_the_swap_has_its_main_editor_back(b):
    _back_in_a_file(b, "Compositing", ("ASSETS",))
    _back_in_a_file(b, "Geometry Nodes", ("ASSETS",))


def test_a_file_split_on_after_the_swap_has_its_main_editor_back(b):
    _back_in_a_file(b, "Compositing", ("ASSETS", "CONSOLE", "NLA_EDITOR"))
    _back_in_a_file(b, "Geometry Nodes", ("ASSETS", "CONSOLE", "NLA_EDITOR"))


def test_a_file_of_a_workspace_that_swapped_later_has_its_main_editor_back(b):
    """Animation's main editor was swapped by the second split, Shading's by the third."""
    _back_in_a_file(b, "Animation", ("ASSETS", "CONSOLE"))
    _back_in_a_file(b, "Shading", ("ASSETS", "CONSOLE", "NLA_EDITOR"))


def _tabs_after(b, change):
    """Layout with a second tab, the marks changed by `change` in the file, opened again."""
    first = tabs._two(b, "Python Console")
    # (Changed and saved in one go: the marks follow the editors while the file is open.)
    b.py(tabs.FILE + SCREEN + "_m = list(_s['sharit_drawer_tabs'])\n" + change +
         "\n_s['sharit_drawer_tabs'] = _m\n"
         "bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)\nresult = 1")
    tabs._open_file(b)
    return first


def test_marks_whose_editors_moved_are_dropped(b):
    """As after a join and a split on the desktop: as many editors, others at the places."""
    try:
        first = _tabs_after(b, "_m[3:] = [(v & 0xffff) | (((v >> 16) + 1) << 16) for v in _m[3:]]")
        names, _ = tabs._tabs(b)
        assert first in names, names  # (The workspace's own editors.)
        assert tabs._tabs(b)[1] == first, "the dropped marks' tab shows: %r" % (tabs._tabs(b),)
    finally:
        tabs._clean(b)


def test_a_showing_tab_out_of_range_is_the_last_one(b):
    try:
        _tabs_after(b, "_m[1] = 3\n_m[2] = 1\n_m = _m[:4] + [_m[4]] * 3")
        names, showing = tabs._tabs(b)
        assert showing in names and _main(b) == "VIEW_3D", (names, showing)
    finally:
        tabs._clean(b)


def test_plus_beside_a_tab_put_full_screen_adds(b):
    """Three tabs, one full screen: the bar has two and a "+", which took the showing one's
    place."""
    tabs._start(b, "Shading")
    try:
        names = tabs._tabs(b)[0]
        assert len(names) == 3, names
        b.tap(tabs._segment(b, 0), settle=1.0)
        # (Tabs of the person's own, in the file's marks, before one goes full screen.)
        tabs._wait_tabs(b, names, names[0])
        steps.full_screen(b, names[2])
        time.sleep(1.0)
        if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
            steps.toggle(b, "Drawer")
        b.wait_until(lambda: len(tabs._tabs(b)[0]) == 2, timeout=6.0, what="two tabs in the bar")
        before = tabs._tabs(b)[0]
        tabs._add(b, "Python Console")
        tabs._wait_tabs(b, before + ["Python Console"], "Python Console")
    finally:
        b.reset()
