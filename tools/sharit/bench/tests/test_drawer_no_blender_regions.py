# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-18, the master's sweep for Build 9) No editor in the drawer shows a region
of Blender's own in Touch (decision 40, 12-06: "touch mode should not have any blender looking
windows"). Each workspace's editors for the drawer, picked as a person does (the Editors list's
Drawer rows), one after another, and in Layout every editor Blender has, picked from the
list's Any Editor > Show in the Drawer rows: Blender's ledger of what it draws on screen holds
nothing of the drawer's editor but its canvas where the rule allows one (a node tree, a
spreadsheet, a console, a text, a file list, the Info log: `layout_check.CONTENT`). A sidebar, a
toolbar, an asset shelf or a header of Blender's is a fault. (Blender's sidebar is shown natively
from the drawer bar's Sidebar button instead, or left out; the asset shelf is left out of Touch
for 1.05.)
"""

import time

import layout_check
import test_drawer_any_editor as da
import test_drawer_tabs as dt
import workspace_steps as steps

WORKSPACES = ("Layout", "UV Editing", "Texture Paint", "Shading", "Animation", "Rendering",
              "Compositing", "Geometry Nodes", "Scripting")

AREA_TYPE = ("_t = %r\n"
             "result = [a.type for a in bpy.context.screen.areas if a.ui_type == _t][:1]\n")


def _blenders_regions(b, ui_type):
    """The drawer editor's regions Blender draws on screen, by name, its canvas left out where
    the rule allows it."""
    area = (b.py(AREA_TYPE % ui_type) or [ui_type])[0]
    left = []
    for r in b.blender_drawn():
        if r.get("popup") or r.get("area") != area:
            continue
        name = layout_check.ledger_name(r)
        if not name.startswith(layout_check.CONTENT):
            left.append("%s (%s)" % (name, ", ".join(r.get("blocks") or [])))
    return sorted(set(left))


def _sweep(name):
    def test(b):
        steps.switch_workspace(b, name)
        if steps.drawer_made_on_tap(b):
            return  # (No editor for the drawer.)
        dt._open_drawer(b)
        rows = [r for r, _ in dt._drawer_rows(b)]
        assert rows, "%s has no editor for the drawer" % name
        found = {}
        for i, row in enumerate(rows):
            nth = rows[:i].count(row)
            picks = [r for r in steps.editors_list(b).get("Drawer", []) if r.text == row]
            b.tap(picks[nth])
            b.wait_gone(cls=steps.MENU_ROW)
            time.sleep(1.0)
            ui_type = dt._in_the_drawer(b)[0]
            left = _blenders_regions(b, ui_type)
            if left:
                found["%s (%s)" % (row, ui_type)] = left
        assert not found, "%s: Blender's own regions in the drawer: %r" % (name, found)
    test.__name__ = ("test_%s_drawer_editors_show_nothing_of_blenders"
                     % name.lower().replace(" ", "_"))
    return test


for _name in WORKSPACES:
    _t = _sweep(_name)
    globals()[_t.__name__] = _t
del _name, _t


def test_every_editor_picked_for_layouts_drawer_shows_nothing_of_blenders(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    names = [n for _, n, _ in da._every_editor(b)]
    assert len(names) >= 20, names
    ident = {n: i for i, n in b.py(da.TYPES) if i}
    found = {}
    for name in names:
        # Waits until the last list is gone (still closing).
        b.wait_gone(cls=steps.MENU_ROW, timeout=5.0)
        da._pick(b, name)
        # As a person, looks again once the picked editor is in the drawer (it was tapped on
        # while the drawer still changed: the list then did not open).
        b.wait_until(lambda: dt._in_the_drawer(b)[0] == ident[name], timeout=5.0,
                     what="%s in the drawer" % name)
        time.sleep(0.5)
        ui_type = dt._in_the_drawer(b)[0]
        left = _blenders_regions(b, ui_type)
        if left:
            found["%s (%s)" % (name, ui_type)] = left
    assert not found, "Blender's own regions in Layout's drawer: %r" % found
