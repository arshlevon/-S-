# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Decision 40 in four editors the drawer shows (the master, 12-10): Blender's own footer, sidebar
and dataset tree no longer show in Touch, and each is reached natively.

- The Dope Sheet's playback footer: its header's playback groups in every mode (Play plays).
- The Spreadsheet's footer: its rows and columns in the pane's bar; its dataset tree: the header's
  pickers (Domain sets Blender's domain), and since 12-14 the native list its bar's "Data Sets"
  opens (`test_spreadsheet_datasets.py`).
- The File Browser's Directory Path bar: its header's path group (Parent Folder goes up).
- The Dope Sheet's sidebar in the drawer: full screen, Editors > Sidebar shows it natively (12-18).

The editor's own document (the table, the console, the text, the file list) is content, as the
node canvas is (`layout_check.CONTENT`), and not counted here."""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_drawer_headers as dh  # noqa: E402
import workspace_steps as steps  # noqa: E402
from layout_check import CONTENT, ledger_name  # noqa: E402
from workspace_steps import MENU_ROW  # noqa: E402

DETAIL = dh.BAR + ".detail"


def _drawn(b):
    """Decision 40's ledger now, the editors' documents left out."""
    return sorted(n for n in (ledger_name(r) for r in b.blender_drawn())
                  if not n.startswith(CONTENT))


def _in_drawer(b, workspace, label):
    steps.switch_workspace(b, workspace)
    dh._pick_for_drawer(b, label)


def _bar_button(b, text, cls="SK*"):
    """A control of the drawer bar's header by its label, scrolled to if it lies off."""
    for _ in range(10):
        bar = b.one(ident=dh.BAR)
        found = [v for v in b.find(cls=cls, inside=bar, shown=False)
                 if (v.get("l") or v.get("t")) == text and
                 v.cls in ("SKButton", "SKToggleButton", "SKPullDownButton")]
        assert found, "no %r in the drawer's bar" % text
        v = found[0]
        if v.reachable and v.shown_fully:
            return v
        # The bar's groups scroll sideways: a finger drags them toward it, as a person does.
        lanes = [s for s in b.find(cls="SHPaneBarScrollView", inside=bar, refresh=False)
                 if b._is_inside(v, s, b.views(refresh=False))]
        assert lanes, "%r lies off the bar with nothing to scroll it" % text
        x, y, w, h = lanes[0].visible
        cy = y + h / 2.0
        if v.frame[0] > x + w / 2.0:
            b.drag((x + w * 0.8, cy), (x + w * 0.3, cy), ms=350, end_hold_ms=250, settle=0.2)
        else:
            b.drag((x + w * 0.2, cy), (x + w * 0.7, cy), ms=350, end_hold_ms=250, settle=0.2)
        b.wait_still(lanes[0])
    raise AssertionError("%r never came into the bar" % text)


def _blenders_own(b, text):
    """The main editor's "Sidebar" or "Add-ons": since 12-21 (the user's U6) the toolbar's N
    Panel and Add-ons icons, each opening its pane in the dock's column (until then Editors >
    Blender's Own). Returns the pane."""
    which = steps.NPANEL if text == "Sidebar" else steps.ADDONS
    assert steps.pane_live(b, which), "the toolbar's %s is dimmed here" % text
    pane = steps.open_pane(b, which)
    time.sleep(0.6)
    return pane


def _region_shown(b, space, region):
    return b.py("""
area = next(a for a in bpy.context.screen.areas if a.type == %r and a.width > 64)
r = next((r for r in area.regions if r.type == %r), None)
result = bool(r and r.width > 1 and r.height > 1)""" % (space, region))


def test_dope_sheet_in_the_drawer_shows_no_blender_footer_or_sidebar_and_plays(b):
    _in_drawer(b, "Animation", "Dope Sheet")
    drawn = _drawn(b)
    assert not [n for n in drawn if n.startswith("DOPESHEET_EDITOR/")], drawn
    b.tap(_bar_button(b, "Play"))
    try:
        b.wait_until(lambda: b.py("result = bpy.context.screen.is_animation_playing"),
                     what="the animation playing")
    finally:
        b.tap(_bar_button(b, "Pause"))
    b.wait_until(lambda: not b.py("result = bpy.context.screen.is_animation_playing"),
                 what="the animation paused")


def test_dope_sheet_full_screen_shows_its_sidebar_natively_or_not_at_all(b):
    """-=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") Full screen, nothing
    offers Blender's Sidebar: the toolbar's N Panel (interface, 12-21, U6; until then the Editors
    list's Sidebar row), when the Dope Sheet's sidebar has a panel to show, opens it natively in
    its pane (`test_main_editor_sidebars.py`); dimmed when it has none."""
    steps.switch_workspace(b, "Animation")
    steps.full_screen(b, "Dope Sheet")
    try:
        own = [r.text for r in steps.editors_list(b).get("Blender's Own", [])]
        steps.close_list(b)
        assert not own, "the Editors list has Blender's Own rows: %r" % own
        if steps.pane_live(b, steps.NPANEL):
            _blenders_own(b, "Sidebar")
            b.wait_until(lambda: steps.pane_contents(b, steps.NPANEL)[1], timeout=6.0,
                         what="the Dope Sheet's sidebar natively in its pane")
            steps.close_pane(b, steps.NPANEL)
        assert not _region_shown(b, "DOPESHEET_EDITOR", "UI"), "Blender's own sidebar is open"
    finally:
        steps.full_screen_back(b)


def test_spreadsheet_in_the_drawer_says_its_rows_and_picks_its_domain(b):
    _in_drawer(b, "Geometry Nodes", "Spreadsheet")
    drawn = _drawn(b)
    assert not [n for n in drawn if n.startswith("SPREADSHEET/")], drawn
    b.wait_until(lambda: (b.one(ident=DETAIL).get("t") or "").startswith("Rows: "),
                 what="the bar's line of rows and columns")
    assert "Columns: " in b.one(ident=DETAIL).get("t"), b.one(ident=DETAIL)
    space = """
area = next(a for a in bpy.context.screen.areas if a.type == 'SPREADSHEET')
result = area.spaces.active.attribute_domain"""
    was = b.py(space)
    want = "FACE" if was != "FACE" else "POINT"
    b.tap(_bar_button(b, "Domain"))
    b.tap(b.wait_at_rest(text={"FACE": "Face", "POINT": "Point"}[want], cls=MENU_ROW))
    b.wait_until(lambda: b.py(space) == want, what="the Spreadsheet's domain is " + want)
    # (Back as it was; the mesh's point domain is listed by Blender as "Vertex".)
    b.py(space.replace("result = area.spaces.active.attribute_domain",
                       "area.spaces.active.attribute_domain = %r\nresult = 0" % was))


# (-=S=- editors, 12-14: the Spreadsheet's dataset tree is the native list, opened by its bar's
# "Data Sets", in the drawer and full screen: `test_spreadsheet_datasets.py`.)


