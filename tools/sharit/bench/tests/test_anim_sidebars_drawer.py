# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Graph Editor's and the NLA's sidebars in the drawer (editors, 12-11; decision 40, 12-06:
"touch mode should not have any blender looking windows or menus").

A Graph Editor or NLA put in the drawer is a new editor of Blender's, whose sidebar is open
(`space_graph.cc`, `space_nla.cc`: the UI region is made without `RGN_FLAG_HIDDEN`): Blender's
own tab strip ("F-Curve", "Modifiers", "View") stood at the drawer's right edge, and an empty
Blender-drawn column in the NLA (the layout check's `GRAPH_EDITOR/UI (ui)`, `NLA_EDITOR/UI
(region)`; the master's run 60 on main). In the drawer they are closed, as the Dope Sheet's is
(interface, 12-10, `test_editors_native_chrome`); full screen, the Editors list's Sidebar opens
them natively, the drawer bar's set (editors, 12-18).

Checked by the bench's ledger of Blender's own drawing on screen (`Bench.blender_drawn`)."""

import test_channel_search as search
import test_drawer_headers_anim as anim
import test_editors_native_chrome as chrome
import workspace_steps as steps

FILL, MAIN_BAR, MAIN_EXIT = search.FILL, search.MAIN_BAR, search.MAIN_EXIT


def _no_sidebar_in_the_drawer(b, name, ui_type, space):
    anim._layout_with(b, name, ui_type)
    b.py(search.KEYS)
    anim._native(b, name)
    b.wait_until(lambda: not [n for n in chrome._drawn(b) if n.startswith(space + "/UI ")],
                 timeout=5.0, what="no sidebar of Blender's in the drawer (%r)" % chrome._drawn(b))


def _blenders_sidebar(b, space):
    return [d for d in b.blender_drawn() if d["area"] == space and d["region"] == "UI"]


def _full_screen_opens_it(b, name, ui_type, space):
    """-=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") Full screen, the
    toolbar's N Panel (since 12-21; the Editors list's Sidebar before) opens the editor's sidebar
    natively in its pane, the set the drawer
    bar's Sidebar button opens (interface, 12-16: every category, the panels the layout reader
    reads whole); Blender's own sidebar region is never drawn, and no row offers it. An editor
    whose sidebar holds nothing (the NLA with no strip active) has the N Panel dimmed."""
    anim._layout_with(b, name, ui_type)
    b.py(search.KEYS)
    anim._native(b, name)
    b.tap(b.one(ident=FILL))
    b.wait_for(ident=MAIN_BAR)
    try:
        assert not chrome._region_shown(b, space, "UI"), "the sidebar is open before it is asked for"
        own = [r.text for r in steps.editors_list(b).get("Blender's Own", [])]
        steps.close_list(b)
        assert not own, "the Editors list has Blender's Own rows: %r" % own
        # (-=S=- interface, 12-21, U6: the toolbar's N Panel, its pane; dimmed when there is
        # nothing.)
        if not steps.pane_live(b, steps.NPANEL):
            return False
        chrome._blenders_own(b, "Sidebar")
        b.wait_until(lambda: steps.pane_contents(b, steps.NPANEL)[1], timeout=5.0,
                     what="the %s's sidebar natively in its pane (it shows %r)" % (
                         name, steps.pane_contents(b, steps.NPANEL)))
        assert not chrome._region_shown(b, space, "UI"), "Blender's own sidebar opened too"
        assert not _blenders_sidebar(b, space), "Blender's own sidebar is drawn"
        steps.close_pane(b, steps.NPANEL)
        assert not _blenders_sidebar(b, space), "Blender's own sidebar is drawn after"
        return True
    finally:
        b.tap(b.one(ident=MAIN_EXIT))
        b.wait_for(ident=search.headers.BAR)


def test_the_graph_editor_in_the_drawer_shows_no_sidebar_of_blenders(b):
    _no_sidebar_in_the_drawer(b, "Graph Editor", "FCURVES", "GRAPH_EDITOR")


def test_the_nla_in_the_drawer_shows_no_sidebar_of_blenders(b):
    _no_sidebar_in_the_drawer(b, "Nonlinear Animation", "NLA_EDITOR", "NLA_EDITOR")


def test_the_graph_editor_full_screen_opens_its_sidebar_natively_from_the_editors_list(b):
    # (Its View category's Cursor panel always shows: the row is there.)
    assert _full_screen_opens_it(b, "Graph Editor", "FCURVES", "GRAPH_EDITOR"), \
        "the Editors list has no Sidebar row for the Graph Editor"


def test_the_drivers_editor_full_screen_opens_its_sidebar_natively_from_the_editors_list(b):
    assert _full_screen_opens_it(b, "Drivers", "DRIVERS", "GRAPH_EDITOR"), \
        "the Editors list has no Sidebar row for the Drivers editor"


def test_the_nla_full_screen_offers_no_sidebar_of_blenders(b):
    # (No strip active here: its sidebar holds nothing, so either no row or the native one.)
    _full_screen_opens_it(b, "Nonlinear Animation", "NLA_EDITOR", "NLA_EDITOR")
