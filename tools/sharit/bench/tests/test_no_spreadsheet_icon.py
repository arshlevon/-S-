# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, the user's rule 26 of notes/ux-1221-toolbar) No Spreadsheet in the side
toolbar: its icon and its dock pane are gone; Blender's Spreadsheet is the drawer's.

The user: "I delete that off of that bar. Just have the N panel be under library and then add-ons
and then the drawer ... If somebody wants them, they can get it through the drawer. I don't need
an icon for it there." The toolbar's icons, top to bottom: Outliner, Properties, N Panel, Add-ons,
Drawer (rule 41, 12-24: no Asset Browser either). The frame has no such pane."""

import test_dock_stack as ds
import test_drawer_name_picks as names
import workspace_steps as steps

TOOLBAR = ("Outliner", "Properties", "N Panel", "Add-ons", "Drawer")
DETAIL = "drawer.bar.detail"


def _toolbar(b):
    """The side toolbar's toggles, top to bottom, by name."""
    toggles = [v for v in b.find(cls="SKToggleButton") if v.text in TOOLBAR + ("Spreadsheet",)
               and v.reachable]
    return [v.text for v in sorted(toggles, key=lambda v: v.frame[1])]


def test_the_toolbar_has_no_spreadsheet_icon(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    shown = _toolbar(b)
    assert "Spreadsheet" not in shown, "the toolbar still has the Spreadsheet: %r" % shown
    assert not b.find(ident="dock.spreadsheet", shown=False), "a Spreadsheet pane bar is there"
    assert [n for n in shown if n in TOOLBAR] == list(TOOLBAR), shown
    known = b.py(ds.SET % ("Spreadsheet", -1))
    assert known == -1, "the frame still has a Spreadsheet pane (%r)" % known


def test_the_spreadsheet_opens_from_the_drawers_name_and_says_its_rows(b):
    names._drawer_open(b, "Layout")
    names._pick(b, b.one(ident=names.NAME), "Spreadsheet")
    b.wait_until(lambda: "SPREADSHEET" in names._showing(b), timeout=6.0,
                 what="the drawer showing the Spreadsheet (%r)" % (names._showing(b),))
    b.wait_until(lambda: b.one(ident=names.NAME).text == "Spreadsheet", timeout=5.0,
                 what="the drawer's name Spreadsheet")
    b.wait_until(lambda: (b.one(ident=DETAIL).get("t") or "").startswith("Rows: "), timeout=6.0,
                 what="the bar's line of rows and columns")
