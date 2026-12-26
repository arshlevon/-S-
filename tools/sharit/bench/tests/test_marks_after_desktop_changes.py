# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24) The drawer's tabs and the main editor after a person arranged the workspace on
the desktop side in the same session: editors joined and split, two swapped, a quarter split off.
(Interface's review of the main editor's marks, findings 7 to 9.)"""

import time

import test_drawer_tabs_add as tabs
import test_main_editor_stays as stays
import workspace_steps as steps

STYLE = "bpy.context.preferences.view.interface_style = %r\nresult = None"
FIND = r"""
_win = bpy.context.window_manager.windows[0]
def _of(ui_type):
    _all = [a.ui_type for a in _win.screen.areas]
    assert ui_type in _all, "no %s in %r" % (ui_type, _all)
    return _win.screen.areas[_all.index(ui_type)]
def _mid(a):
    return (a.x + a.width // 2, a.y + a.height // 2)
def _join_two_but(*keep):
    # Any two neighbours joined, none of the types in `keep`.
    _all = [a for a in _win.screen.areas if a.ui_type not in keep]
    for _one in _all:
        for _two in _all:
            if _one != _two:
                with bpy.context.temp_override(window=_win, screen=_win.screen):
                    if bpy.ops.screen.area_join(source_xy=_mid(_one),
                                                target_xy=_mid(_two)) == {'FINISHED'}:
                        return
    assert False, "nothing to join in %r" % [a.ui_type for a in _win.screen.areas]
"""


def _style(b, style):
    b.py(STYLE % style)
    b.wait_until(lambda: b.py("result = bpy.context.preferences.view.interface_style") == style,
                 timeout=6.0, what=style)
    time.sleep(1.5)


def _on_the_desktop(b, change):
    """`change` made in the desktop's style, in the same session; then Touch again."""
    _style(b, "CLASSIC")
    before = b.py(tabs.AREAS)
    b.py(FIND + change + "\nresult = None")
    time.sleep(0.8)
    after = b.py(tabs.AREAS)
    _style(b, "TOUCH")
    return before, after


JOIN_AND_SPLIT = r"""
with bpy.context.temp_override(window=_win, screen=_win.screen):
    _r = bpy.ops.screen.area_join(source_xy=_mid(_of('OUTLINER')),
                                  target_xy=_mid(_of('PROPERTIES')))
assert _r == {'FINISHED'}, _r
_a = _of('TIMELINE')
with bpy.context.temp_override(window=_win, area=_a, region=_a.regions[-1]):
    _r = bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
assert _r == {'FINISHED'}, _r
"""


def test_a_join_and_a_split_leave_the_tabs_their_editors(b):
    try:
        first = tabs._two(b, "Python Console")
        names, showing = tabs._tabs(b)
        before, after = _on_the_desktop(b, JOIN_AND_SPLIT)
        assert len(before) == len(after) and before != after, (before, after)
        assert tabs._tabs(b) == (names, showing), "%r, were %r (%s first)" % (
            tabs._tabs(b), (names, showing), first)
        assert stays._main(b) == "VIEW_3D", stays._main(b)
    finally:
        _style(b, "TOUCH")
        b.reset()


def test_a_join_and_a_split_leave_the_main_editor(b):
    """Saved after it and opened again too."""
    main, _ = stays._workspace(b, "Compositing")
    try:
        stays._more_tabs(b, stays.MORE[:1])
        assert stays._main(b) == main, stays._main(b)
        before, after = _on_the_desktop(b, r"""
_a = _of('CONSOLE')
with bpy.context.temp_override(window=_win, area=_a, region=_a.regions[-1]):
    _r = bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
assert _r == {'FINISHED'}, _r
_join_two_but('CONSOLE', %r)
""" % main)
        assert len(before) == len(after) and before != after, (before, after)
        assert stays._main(b) == main, "%s, was %s" % (stays._main(b), main)
        stays._save(b)
        stays._open(b)
        assert stays._main(b) == main, "opened again: %s, was %s" % (stays._main(b), main)
    finally:
        _style(b, "TOUCH")
        tabs._clean(b)


def test_two_tabs_swapped_on_the_desktop_stay_the_same_tabs(b):
    try:
        tabs._two(b, "Python Console")
        names, _ = tabs._tabs(b)
        before, after = _on_the_desktop(b, r"""
_a, _b = _of('CONSOLE'), _of('TIMELINE')
_low = min(_a, _b, key=lambda a: a.y)
with bpy.context.temp_override(window=_win, screen=_win.screen):
    _r = bpy.ops.screen.area_swap(cursor=(_low.x + _low.width // 2, _low.y + _low.height))
assert _r == {'FINISHED'}, _r
""")
        assert sorted(before) == sorted(after) and before != after, (before, after)
        # (The drawer shows the area it showed, so the other of the two.)
        now, showing = tabs._tabs(b)
        assert now == names and showing in names, "%r (%s), were %r" % (now, showing, names)
    finally:
        _style(b, "TOUCH")
        b.reset()


def test_a_tabs_editor_turned_into_another_on_the_desktop_stays_the_tab(b):
    try:
        tabs._two(b, "Python Console")
        names, _ = tabs._tabs(b)
        _on_the_desktop(b, "_of('CONSOLE').ui_type = 'INFO'")
        now, _ = tabs._tabs(b)
        assert now == [n if n != "Python Console" else "Info" for n in names], (names, now)
    finally:
        _style(b, "TOUCH")
        b.reset()


def test_a_persons_own_quarter_split_is_the_drawers_by_its_size(b):
    """A workspace without any of the frame's marks: the largest editor beside the main one."""
    b.reset()
    try:
        _on_the_desktop(b, r"""
_a = _of('VIEW_3D')
with bpy.context.temp_override(window=_win, area=_a, region=_a.regions[-1]):
    _r = bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.25)
assert _r == {'FINISHED'}, _r
_win.screen.areas[-1].ui_type = 'TEXT_EDITOR'
_t, _l = _of('TEXT_EDITOR'), _of('TIMELINE')
assert _t.width * _t.height > _l.width * _l.height, "the split is not the larger one"
assert not [k for k in _win.screen.keys() if k.startswith('sharit_')], list(_win.screen.keys())
""")
        steps.toggle(b, "Drawer")
        b.wait_for(ident=tabs.BAR, timeout=8.0)
        time.sleep(0.5)
        assert tabs._tabs(b)[1] == "Text Editor", tabs._tabs(b)
        assert stays._main(b) == "VIEW_3D", stays._main(b)
    finally:
        _style(b, "TOUCH")
        b.reset()
