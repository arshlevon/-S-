# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, UX rule 17) The drawer bar's name is a button that opens the menu of
editor types (the user, 12-22: "The green circled thing should be a button and a menu to select
drawer type should pop up to select a different type"; "I don't need the triangle or the options
in that menu for now").

A tap on the name (no arrow after it, 12-23, rule 30) opens our own menu under it: Blender's groups
(General, Animation, Scripting, Data), each its editors by icon and name, the one showing checked,
nothing else. Picked, the drawer shows that editor and the name follows. While the drawer shows
tabs (two, rule 37), a tap on the one showing opens the same menu (`test_drawer_tabs.py`). Picking
the File Browser shows iPadOS's own browser there (usd's, through the frame's system view)."""

import time

import test_drawer_any_editor as drawer
import test_drawer_system_view as system_view
import test_modifier_reach as picker
import workspace_steps as steps
from workspace_steps import MENU_ROW

GROUPS = ["General", "Animation", "Scripting", "Data"]
NAME = "drawer.bar.name"


def _drawer_open(b, workspace):
    b.reset()
    steps.switch_workspace(b, workspace)
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident="drawer.bar", timeout=8.0)
    time.sleep(0.5)


def _menu(b, button):
    """Taps `button` and returns the menu's rows, top to bottom (not its title)."""
    b.tap(button)
    b.wait_until(lambda: [r for r in b.find(cls=MENU_ROW) if r.frame[3] >= 40], timeout=5.0,
                 what="a menu from %r" % (button.get("id"),))
    time.sleep(0.5)
    return sorted([r for r in b.find(cls=MENU_ROW) if r.frame[3] >= 40], key=lambda v: v.frame[1])


def _checked(row):
    return "checked" in (row.get("v") or "")


def _pick(b, button, name):
    """From `button`'s menu, `name` in whichever group has it."""
    ident = button.get("id")
    for text in GROUPS:
        groups = _menu(b, b.one(ident=ident))
        g = [x for x in groups if x.text == text]
        assert g, "no %r in the menu: %r" % (text, [x.text for x in groups])
        rows = drawer._open_submenu(b, g[0])
        mine = [r for r in rows if r.text == name]
        if mine:
            b.tap(mine[0])
            b.wait_gone(cls=MENU_ROW)
            time.sleep(0.8)
            return
        steps.close_list(b)
    raise AssertionError("no %r in the drawer's menu" % name)


def _checked_editors(b, ident):
    """The editors the menu from `ident` checks, every group opened in turn."""
    out = []
    groups = _menu(b, b.one(ident=ident))
    assert [g.text for g in groups] == GROUPS, "the menu's rows: %r" % [g.text for g in groups]
    for i, text in enumerate(GROUPS):
        if i:
            groups = _menu(b, b.one(ident=ident))
        g = [x for x in groups if x.text == text][0]
        out += [r.text for r in drawer._open_submenu(b, g) if _checked(r)]
        steps.close_list(b)
    return out


def _showing(b):
    return drawer._drawer_types(b)


def test_the_drawers_name_is_a_button(b):
    _drawer_open(b, "Layout")
    name = b.wait_for(ident=NAME, timeout=6.0)
    assert name.get("ui") != 0, "the drawer's name takes no touch"
    assert name.text == "Timeline" and name.get("v") == "editor", \
        "VoiceOver hears %r, %r" % (name.text, name.get("v"))


def test_the_drawers_bar_keeps_its_fill_screen_button(b):
    _drawer_open(b, "Animation")
    assert [v for v in b.find(ident="drawer.bar.fill", shown=False) if v.visible], \
        "the drawer's bar lost its Fill Screen button"


def test_a_tap_on_the_name_shows_blenders_four_groups_the_showing_one_checked(b):
    _drawer_open(b, "Layout")
    groups = _menu(b, b.one(ident=NAME))
    assert [g.text for g in groups] == GROUPS, [g.text for g in groups]
    assert [g.text for g in groups if _checked(g)] == ["Animation"], \
        "the Timeline's group is not the one checked: %r" % [(g.text, g.get("v")) for g in groups]
    steps.close_list(b)


def test_picking_timeline_file_browser_and_python_console_changes_the_drawer_and_its_name(b):
    _drawer_open(b, "Layout")
    system_view._browser(b, True)
    for name, ui_type in (("Timeline", "TIMELINE"), ("File Browser", "FILES"),
                          ("Python Console", "CONSOLE")):
        before = b.one(ident=NAME).text
        checked = _checked_editors(b, NAME)
        assert checked == [before], "the menu checks %r, the drawer shows %r" % (checked, before)
        _pick(b, b.one(ident=NAME), name)
        b.wait_until(lambda: ui_type in _showing(b), timeout=6.0,
                     what="the drawer showing the %s (%r)" % (name, _showing(b)))
        b.wait_until(lambda: b.one(ident=NAME).text == name, timeout=5.0,
                     what="the name %r (%r)" % (name, b.one(ident=NAME).text))
        if ui_type == "FILES":
            # iPadOS's own browser over it (usd's, the frame's system view).
            b.wait_until(lambda: picker.files(b, "browser:read").startswith(
                "system browser shown"), timeout=10.0, what="iPadOS's browser in the drawer")
    assert _checked_editors(b, NAME) == ["Python Console"]
