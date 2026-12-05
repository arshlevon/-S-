# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Blender's searches shown as SHARiT's native list (`SHSearchListView`): a tap on a result runs
that result, a tap outside the list runs nothing.

Seen on the bench 11-29: every touch on the list or beside it first ended Blender's text entry
with Return, which runs the row Blender has active (the first one): a tap outside added an
Armature, and so did a tap on "Bézier"."""

import os
import time

OBJECTS = "result = sorted(o.name for o in bpy.data.objects)"
LAST_OPERATOR = ("ops = bpy.context.window_manager.operators\n"
                 "result = ops[-1].bl_idname if len(ops) else ''")


def keys(b, text, timeout=10.0):
    """Types into the open text entry as a keyboard does (`Documents/sharit_key_request`; the
    tap that opened the entry is the test's own)."""
    report = os.path.join(b.run, "sharit_key.txt")
    b._remove(report)
    b._write(os.path.join(b.docs, "sharit_key_request"), text)
    b._wait_file(report, timeout, "the keys %r" % text)
    time.sleep(0.4)


def rows(b):
    """The list's rows on screen, top to bottom: (the row's view, its name)."""
    found = b.one(cls="SHSearchListView")
    cells = sorted((v for v in b.find(inside=found, refresh=False) if v.cls == "UITableViewCell"),
                   key=lambda v: v.frame[1])
    out = []
    for cell in cells:
        labels = sorted(b.find(cls="UILabel", inside=cell, refresh=False), key=lambda v: v.frame[0])
        if labels:
            out.append((cell, labels[0].text))
    return out


def open_search(b):
    b.tap(b.one(text="Search", cls="SKButton"))
    b.wait_for(cls="SHSearchListView")
    b.wait_until(lambda: len(rows(b)) >= 4, timeout=4.0, what="the search's results")
    return rows(b)


def test_a_tap_on_a_search_result_runs_that_result(b):
    found = open_search(b)
    # A row that is not the first (the one Blender has active; its recent searches come first).
    wanted = [row for row in found[1:] if row[1] in ("Camera", "Armature")]
    assert wanted, [name for _, name in found]
    row, name = wanted[-1]
    b.tap(row)
    b.wait_gone(cls="SHSearchListView")
    time.sleep(1.0)  # (Blender's next turns: what it ran is there by now.)
    assert b.py(OBJECTS) == sorted(["Cube", name]), "a tap on %s (the first row was %s) gave %r (ran %s)" % (
        name, found[0][1], b.py(OBJECTS), b.py(LAST_OPERATOR))


def test_a_tap_on_a_result_of_typed_text_runs_that_result(b):
    open_search(b)
    keys(b, "add c")
    b.wait_until(lambda: rows(b) and all("c" in name.lower() for _, name in rows(b)[:3]),
                 timeout=4.0, what="results for the typed text")
    found = rows(b)
    assert len(found) >= 3, [name for _, name in found]
    row, name = found[2]
    before = b.py(OBJECTS)
    b.tap(row)
    b.wait_gone(cls="SHSearchListView")
    time.sleep(1.0)
    ran = b.py("ops = bpy.context.window_manager.operators\n"
               "result = ops[-1].name if len(ops) else ''")
    assert name in ran or ran in name, "a tap on %r ran %r (objects %r, were %r)" % (
        name, ran, b.py(OBJECTS), before)


def test_a_tap_outside_search_after_typing_runs_nothing(b):
    open_search(b)
    keys(b, "cone")
    b.wait_until(lambda: rows(b) and "Cone" in rows(b)[0][1], timeout=4.0, what="Cone found")
    b.tap(b.view3d_point(0.3, 0.8))
    b.wait_gone(cls="SHSearchListView")
    time.sleep(1.0)
    assert b.py(OBJECTS) == ["Cube"], "a tap outside the search ran a result: %r" % b.py(OBJECTS)
    assert b.py(LAST_OPERATOR) == "", b.py(LAST_OPERATOR)


def test_a_tap_outside_search_runs_nothing(b):
    open_search(b)
    b.tap(b.view3d_point(0.3, 0.8))
    b.wait_gone(cls="SHSearchListView")
    time.sleep(1.0)
    assert b.py(OBJECTS) == ["Cube"], "a tap outside the search ran a result: %r" % b.py(OBJECTS)
    assert b.py("result = bpy.context.object.name") == "Cube"


def test_a_search_result_that_opens_a_menu_shows_the_menu(b):
    """Seen 11-29, a crash: the menu a result opens is made at the search popup's freed address,
    and the search's own tick went on reading it as the search ("Add Constraint (with
    Targets)")."""
    open_search(b)
    keys(b, "add constraint (with")
    b.wait_until(lambda: rows(b) and rows(b)[0][1] == "Add Constraint (with Targets)",
                 timeout=4.0, what="Add Constraint (with Targets) found")
    b.tap(rows(b)[0][0])
    b.wait_gone(cls="SHSearchListView")
    menu = b.wait_for(cls="SKMenuPopover", timeout=4.0)
    time.sleep(2.0)  # (It crashed half a second on.)
    assert b.py("result = len(bpy.context.object.constraints)") == 0
    # The menu's item works: the constraint is added.
    item = b.wait_at_rest(text="Copy Location", cls="SKOverlayRowCell")
    b.tap(item)
    b.wait_gone(cls="SKMenuPopover")
    b.wait_until(lambda: b.py("result = [c.type for c in bpy.context.object.constraints]")
                 == ["COPY_LOCATION"], timeout=4.0, what="the constraint in Blender")


def test_a_tap_outside_a_panels_data_block_list_changes_nothing(b):
    """SHARiT's own list of a data-block field in a panel: a tap outside it picks nothing."""
    import test_modifiers as tm
    b.py(tm.SETUP)
    b.py("bpy.context.object.modifiers.new('Boolean', 'BOOLEAN')\n")
    key = b.py(tm.MODIFIER_KEY % -1)
    tm.open_modifiers_tab(b)
    field = tm.need(b, ident="prop:" + key + ".object")
    fields = b.find(cls="SKSearchField", inside=field, refresh=False)
    b.tap(fields[0] if (field.cls != "SKSearchField" and fields) else field)
    b.wait_for(cls="SKSearchList", timeout=3.0)
    assert [r for r in b.find(cls="SKOverlayRowCell") if r.reachable], "the list offers nothing"
    b.tap(b.view3d_point(0.3, 0.5))
    b.wait_gone(cls="SKSearchList")
    time.sleep(0.6)
    assert b.py("result = bpy.context.object.modifiers[-1].object is None"), b.py(
        "result = bpy.context.object.modifiers[-1].object.name")


def test_a_tap_outside_the_node_editors_add_sheet_adds_nothing(b):
    """The node editor's Add (a sheet with its own search bar, which stays while the canvas is
    used): a tap beside it adds nothing, and neither does its close button."""
    import test_geometry_nodes as gn
    gn.open_node_editor(b)
    before = b.py(gn.NODES)
    b.tap(b.one(text="Add", cls="SKButton", inside=b.one(ident="header:tree")))
    gn._sheet_row(b, "Mesh")
    table = [t for t in b.find(cls="UITableView") if t.visible[3] > 0][0]
    x, y, w, h = table.frame
    sx, sy, sw, sh = b.screen
    # Beside the sheet, on whichever side has more room, at the canvas's middle height.
    outside = (x / 2.0 if x - sx > sx + sw - (x + w) else (x + w + sx + sw) / 2.0, sy + sh * 0.5)
    assert not (x <= outside[0] <= x + w), "the sheet covers the window's width: %r" % (table.frame,)
    b.tap(outside)
    time.sleep(0.8)
    assert b.py(gn.NODES) == before, b.py(gn.NODES)
    if b.find(cls="UITableView"):
        b.tap(sorted(b.find(cls="_UIButtonBarButton"), key=lambda v: v.frame[1])[0])
        b.wait_gone(cls="UITableView")
        time.sleep(0.6)
        assert b.py(gn.NODES) == before, b.py(gn.NODES)
