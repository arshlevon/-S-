# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, A68's open point) An editor or mode changed by a key of an attached
keyboard, before any tab was touched, changes the drawer's showing tab and no other: Shift F12
over a Mask goes to the Timeline and back, Shift F3 goes through the node editors, the one of
another tab too, Shift F6 makes an editor a Graph Editor. (12-25, A83) So does Ctrl Tab, which
switches a Sequencer between Sequencer and Preview: the manual's "Switch the editor mode between
Sequencer and Preview", for the showing tab alone, whatever another tab shows."""

import time

import test_drawer_headers_anim as anim
import test_drawer_mode_keeps_the_bar as mode
import test_drawer_tabs_add as add
import test_touch_left_out as left_out


WINDOW = "_s = bpy.context.window_manager.windows[0].screen\n"
SAVED = WINDOW + "result = 'sharit_drawer_tabs' in _s"
TITLES = {"SEQUENCER": "Sequencer", "PREVIEW": "Preview"}


def _over_the_drawer(b):
    """The mouse over the drawer's editor, under its bar: a key goes to the editor there."""
    x, y, w, h = b.one(ident="drawer.bar").frame
    at = (x + w / 2.0, y + h + 60.0)
    took = [b.mouse_move((at[0] - 3.0, at[1])), b.mouse_move(at, settle=0.5)]
    took.append(b.mouse_click(at, settle=0.5))
    print("MOUSE", at, took)


def test_a_key_that_changes_the_drawers_editor_leaves_the_other_tabs(b):
    try:
        mode._masking(b)
        names, showing = add._tabs(b)
        nth = names.index(showing)
        assert showing == "Mask" and "Dope Sheet" in names, (names, showing)
        _over_the_drawer(b)
        seen, wrong = [], []
        for key in ("F12", "F12", "F3", "F3", "F3", "F3", "F3", "F6"):
            took = b.key(key, shift=True, settle=1.2)
            print("KEY", key, took, b.py(mode.AREAS))
            now, title = add._tabs(b)
            seen.append((key, now, title))
            if now[:nth] + now[nth + 1:] != names[:nth] + names[nth + 1:]:
                wrong.append((key, now))
        print("KEYS", names, seen)
        titles = [t for _k, _n, t in seen]
        assert titles[0] == "Timeline" and titles[-1] == "Graph Editor", \
            "the keys did not reach the drawer's editor: %r" % (seen,)
        assert not wrong, "from %r a key moved another tab: %r" % (names, wrong)
    finally:
        mode._startup(b)


def _two_sequencers(b, other):
    """Masking's Mask and Dope Sheet as two Sequencers, the showing one in the Sequencer's view,
    the other in the view `other`, and no tab saved yet, as before the first tap.
    (Python that changes the drawer's editor saves the tabs: they are taken out again.)"""
    mode._masking(b)
    showing, others = b.py(
        WINDOW + "_d = [(i, a.spaces.active.ui_mode) for i, a in enumerate(_s.areas) "
        "if a.ui_type == 'DOPESHEET']\n"
        "result = [[i for i, m in _d if m == 'MASK'], [i for i, m in _d if m == 'DOPESHEET']]")
    assert len(showing) == 1 and len(others) == 1, (showing, others)
    for nth in others + showing:
        b.py(WINDOW + "_s.areas[%d].ui_type = 'SEQUENCE_EDITOR'\nresult = 1" % nth)
        time.sleep(1.0)
    b.py(WINDOW + "_s.areas[%d].spaces.active.view_type = %r\n"
         "_s.areas[%d].spaces.active.view_type = 'SEQUENCER'\n"
         "if 'sharit_drawer_tabs' in _s:\n    del _s['sharit_drawer_tabs']\n"
         "result = 1" % (others[0], other, showing[0]))
    time.sleep(1.0)
    b.mouse_move((400.0, 300.0), settle=0.8)
    assert b.py(SAVED) is False, "the tabs are saved before the key"
    return others[0], showing[0]


def _key(b, _place, _view):
    _over_the_drawer(b)
    print("CTRL TAB", b.key("TAB", ctrl=True, settle=1.2))


def _view_menu(b, _place, _view):
    b.tap(anim._in_bar(b, text="Menus", cls="SKButton"))
    time.sleep(0.7)
    for name in ("View", "Toggle Sequencer/Preview"):
        b.tap(left_out._row(b, name))
        time.sleep(0.7)
    left_out._close_menus(b)
    time.sleep(0.8)


def _script(b, place, view):
    b.py(WINDOW + "_s.areas[%d].spaces.active.view_type = %r\nresult = 1" % (place, view))
    time.sleep(1.2)


def _to_preview_and_back(b, way, other, tabs):
    """`way` changes the showing Sequencer's view, twice, the first time with no tab saved: its own
    tab takes the view's name, no other goes, comes or changes, nor does the other's view."""
    try:
        places = _two_sequencers(b, other)
        names, showing = add._tabs(b)
        print("BEFORE", names, showing)
        assert showing == "Sequencer" and names.count(TITLES[other]) == 1 and len(names) == tabs, (
            names, showing)
        nth = names.index(showing)
        for want in ("PREVIEW", "SEQUENCER"):
            way(b, places[1], want)
            now, showing = add._tabs(b)
            views = b.py(WINDOW + "result = [_s.areas[i].spaces.active.view_type for i in "
                         "(%d, %d)]" % places)
            print("AFTER", want, now, showing, views)
            assert views == [other, want], "the views are %r, not %r" % (views, [other, want])
            assert showing == TITLES[want], "the showing tab reads %r" % showing
            assert now == names[:nth] + [showing] + names[nth + 1:], \
                "to %s: the tabs are %r, were %r" % (showing, now, names)
    finally:
        mode._startup(b)


def test_ctrl_tab_in_a_sequencer_leaves_the_preview_tab(b):
    """Two tabs may read "Preview" then, until the key is pressed again (as A68 and A78)."""
    _to_preview_and_back(b, _key, "PREVIEW", 3)


def test_ctrl_tab_in_a_sequencer_brings_no_second_sequencer(b):
    """Two that read the same start as one tab (rule 42); the key does not bring the other."""
    _to_preview_and_back(b, _key, "SEQUENCER", 2)


def test_the_view_menus_toggle_leaves_the_preview_tab(b):
    _to_preview_and_back(b, _view_menu, "PREVIEW", 3)


def test_a_script_that_sets_the_view_leaves_the_preview_tab(b):
    _to_preview_and_back(b, _script, "PREVIEW", 3)
