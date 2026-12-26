# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The right toolbar's strip (UX U6, sculpt 12-21; the user: "a little drawer icon ... And
that little triangle underneath the drawer ... It has any editor and show in drawer").

- Top to bottom: [Sculpt Mode: Symmetry, Subdivision], Outliner, Properties, (editors' data
  editors), (interface's N and +), Drawer, the last. (12-22, UX rule 17; the user: "I want to
  delete the triangle"): no triangle, nothing in Touch named "Editors"; what is in the drawer is
  picked from the drawer bar's name button.
- The Drawer's icon is fixed (a cabinet), not the icon of what the drawer shows. It always opens
  a drawer, never dimmed (editors' `touch_drawer_open`; its tests: test_drawer_always_opens.py).
- Every icon takes a touch on at least 44 x 44 pt (the user's rule of 12-20), however small it is
  drawn: shown here by touches just outside the drawn icons.
- The fit: with all its icons the strip stays inside the smallest iPad's window in landscape
  (iPad mini, 744 pt tall; a half-width window is as tall)."""

import time


SCULPT = ("import bpy\n"
          "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
          "bpy.ops.object.mode_set(mode='SCULPT')\n")
OBJECT = "import bpy\nif bpy.context.object and bpy.context.object.mode != 'OBJECT':\n" \
         "    bpy.ops.object.mode_set(mode='OBJECT')\n"

# The smallest iPad's window in landscape (iPad mini: 1133 x 744 pt; Split View's half is as
# tall), less the home indicator's safe area at its bottom.
SMALLEST_HEIGHT = 744.0 - 20.0
# (sculpt's line, agreed 12-22) Icons the others add, by label, each a 44 pt cell: those not yet
# in the strip are added to its measured bottom; whatever is in it is measured (12-22: the File
# Browser leaves, rule 18; an icon not listed here is still measured when it is there).
OTHERS = ("N Panel", "Add-ons")


def _strip(b):
    b.views(refresh=True)
    drawer = b.one(ident="strip.drawer")
    out = b.one(text="Outliner", cls="SKToggleButton")
    props = b.one(text="Properties", cls="SKToggleButton")
    return drawer, out, props


def test_the_strip_reads_top_to_bottom_in_sculpt_mode(b):
    b.reset("TOUCH")
    b.py(SCULPT)
    time.sleep(1.0)
    try:
        drawer, out, props = _strip(b)
        x = out.center[0]
        column = [v for v in b.find(text="Symmetry") + b.find(text="Subdivision")
                  if v.cls.endswith("Button") and abs(v.center[0] - x) < 2]
        order = sorted(column + [out, props, drawer], key=lambda v: v.frame[1])
        names = [v.text for v in order]
        below = [v for v in b.find(cls="SK*") if abs(v.center[0] - x) < 2 and v.reachable
                 and v.frame[1] >= drawer.frame[1] + drawer.frame[3] - 1 and v.frame[3] >= 8]
        triangle = b.find(ident="strip.editors")
        editors = [v for v in b.find(text="Editors") if v.reachable]
    finally:
        b.py(OBJECT)
    assert names == ["Symmetry", "Subdivision", "Outliner", "Properties", "Drawer"], (
        "the strip reads %r" % names)
    assert all(abs(v.center[0] - x) < 2 for v in order), "the strip is not one column: %r" % order
    assert not triangle and not below, "the strip goes on under the Drawer: %r" % (triangle + below)
    assert not editors, "something is still named Editors: %r" % editors


def _drawer_open(b):
    """The drawer shows (the default layout's: the Timeline, its Playback menu in the bar)."""
    return any(v.reachable for v in b.find(text="Playback"))


def test_each_strip_icon_takes_a_touch_on_44_pt(b):
    b.reset("TOUCH")
    drawer, out, props = _strip(b)
    # The Outliner, 2.5 pt left of where it is drawn (its cell is 44 pt wide, the icon 38).
    x, y, w, h = out.frame
    b.tap((x - 2.5, y + h / 2), settle=0.8)
    opened = bool(b.find(text="Cube", cls="SHOutlinerRowView"))
    if opened:
        b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=0.6)
    # The Drawer, 1.5 pt into the 6 pt gap over it (its cell's half of the gap).
    was = _drawer_open(b)
    # (-=S=- editors, 12-21: just over the Drawer itself; the data panes' icons stand between it
    # and Properties.)
    dx, dy, dw, dh = drawer.frame
    b.tap((dx + dw / 2, dy - 1.5), settle=0.8)
    now = _drawer_open(b)
    # The Drawer, 2 pt under where it is drawn (the last cell: 44 pt around its middle).
    b.tap((dx + dw / 2, dy + dh + 2.0), settle=0.8)
    back = _drawer_open(b)
    b.reset("TOUCH")
    assert opened, "a touch 2.5 pt left of the Outliner icon did not open the Outliner"
    assert now != was, "a touch in the gap just over the Drawer icon did not toggle the Drawer"
    assert back == was, "a touch 2 pt under the Drawer icon did not toggle the Drawer"


def test_the_strip_fits_all_its_icons_on_the_smallest_ipad(b):
    b.reset("TOUCH")
    b.py(SCULPT)
    time.sleep(1.0)
    try:
        drawer, out, props = _strip(b)
        glass = [v for v in b.find(cls="SKGlassView")
                 if v.frame[0] <= out.frame[0] and v.frame[0] + v.frame[2] >= out.frame[0] + 38
                 and v.frame[1] <= out.frame[1]
                 and v.frame[1] + v.frame[3] >= drawer.frame[1] + drawer.frame[3]]
        # (sculpt's line, agreed 12-22) The icons already in the strip, between Properties and
        # the Drawer (counted once: they are inside the measured bottom).
        present = {v.text for c in ("SKToggleButton", "SKButton") for v in b.find(cls=c)
                   if abs(v.frame[0] - drawer.frame[0]) <= 2
                   and v.frame[1] >= props.frame[1] + props.frame[3] - 1
                   and v.frame[1] + v.frame[3] <= drawer.frame[1] + 1}
    finally:
        b.py(OBJECT)
    assert glass, "the strip's glass was not found"
    g = min(glass, key=lambda v: v.frame[3])
    # The Drawer's cell (44 pt around its middle) may reach under the glass: the strip's touch
    # bottom. (12-22, UX rule 17: the triangle and its cell are gone.)
    bottom = max(g.frame[1] + g.frame[3], drawer.center[1] + 22.0)
    missing = [n for n in OTHERS if n not in present]  # (sculpt's line, agreed 12-22)
    with_all = bottom + len(missing) * 44
    assert with_all <= SMALLEST_HEIGHT, (
        "with all its icons the strip would end at %.0f pt, past %.0f (in it: %s; added: %s)" % (
            with_all, SMALLEST_HEIGHT, sorted(present), missing))

