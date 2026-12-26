# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rule 35 (sculpt, 12-24). The user, of the bar iPadOS shows at a pane's edge while it
scrolls: "I still see white bars when i scroll in a menu, i wanted them gone." In their place (rules
35b and 35c): "use a faint glowing light not a white bar to show the same things".

No scroll view of ours shows a scroll indicator, vertical or horizontal, at rest or moving. Three
ways: the code (`tools/sharit/checks/check_scroll_indicators.py`: each scroll view made there turns
both off, so one added later fails here), every scroll view on screen in the panes, sheets,
popovers and drawer editors (`bars` in the view list), and what is drawn while a pane scrolls.

Not seen here: the system's own menus (`UIMenu`), which the Mac shows outside the app's views, and
the system's sheets, which are not ours."""

import pathlib
import sys
import time

import prefs_steps as prefs
import test_brushes as brushes
import test_dock_stack as ds
import test_dock_width_follows as follows
import test_drawer_any_editor as any_editor
import test_header_hold as hh
import test_popovers_open_fast as pop
import test_scroll_glow as glow
import test_sculpt_brush_panel as brush
import workspace_steps as steps

CHECKS = pathlib.Path(__file__).resolve().parents[2] / "checks"
HOSTS = {"Outliner": "SHOutlinerHost", "Properties": "SHPanelHost"}
ROOMS = {"Outliner": dict(cls="SHOutlinerHost"), "Properties": dict(cls="SHPanelHost"),
         "NPanel": dict(ident="view3d-sidebar"), "Addons": dict(ident="addons-pane")}
DRAWER = ("Graph Editor", "Spreadsheet", "Python Console", "Text Editor", "Info", "Image Editor",
          "Asset Browser")


def _look(b, seen, place):
    """Adds the scroll views on screen now to `seen`: place -> [(class, name, bars)]."""
    found = [(v.cls, v.get("id") or v.text or "", tuple(v["bars"])) for v in b.views()
             if v.get("bars") is not None]
    print("SCROLLS", place, len(found), sorted({f[0] for f in found}))
    seen[place] = found


def _none(seen):
    empty = [p for p, found in seen.items() if not found]
    assert not empty, "no scroll view on screen in %r: the walk looked at nothing" % empty
    wrong = {p: [f for f in found if any(f[2])] for p, found in seen.items()}
    wrong = {p: w for p, w in wrong.items() if w}
    assert not wrong, "these show iPadOS's scroll indicator while they scroll: %r" % wrong


def _rows(b):
    """60 objects, a long Outliner (after the panes: opening them loads the file again)."""
    b.py("import bpy\nfor i in range(60):\n"
         "    o = bpy.data.objects.new('Row %02d' % i, None)\n"
         "    bpy.context.scene.collection.objects.link(o)\n"
         "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n")
    time.sleep(1.0)


def drag_and_look(b, pane, bar=None):
    """A finger scrolls a dock pane: (the indicators drawn in it meanwhile, how far it moved)."""
    follows._panes(b, (pane,))
    try:
        _rows(b)
        if pane == "Properties":
            b.tap(b.one(text="Object", cls="SKTabButton"), settle=0.8)
            for _ in range(12):
                shut = [h for h in b.find(cls="SKSectionHeader")
                        if h.get("v") in ("collapsed", "Collapsed", "0")]
                if not shut:
                    break
                b.tap(shut[0], settle=0.4)
        host = b.one(cls=HOSTS[pane])

        def offset():
            return max((v["scroll"] for v in b.find(cls="SKScrollView", inside=b.one(cls=HOSTS[pane]))),
                       key=lambda c: c[3])[1]
        x, y, w, h = host.frame
        before = offset()
        b.record_start(["~" + k for k in glow.BARS], ms=2500, bar=bar)
        # (On the margin beside the rows: a finger that goes down on a field is the field's.)
        at = x + (5.0 if pane == "Properties" else w * 0.4)
        b.drag((at, y + h * 0.8), (at, y + h * 0.3), ms=900, settle=0.0)
        bars = glow._bars(b.record_result(), (x, y, w, h))
        return bars, abs(offset() - before)
    finally:
        ds._close_all(b)
        b.reset()


def _long(b, pane):
    """The pane's list as on screen now: its longest scroll view that goes up and down."""
    found = [v for v in b.find(inside=b.one(**ROOMS[pane])) if v.get("light") and
             v["scroll"][3] > v.frame[3] + 0.5]
    assert found, "no list longer than its room in %s" % pane
    return max(found, key=lambda v: v["scroll"][3])


def _light(b, pane):
    """The light at the list's top and foot, at its top, a little down, further down and at its
    end: [(hidden above, hidden below, light above, light below)]."""
    b.reset()
    if pane in ("NPanel", "Addons"):  # (Short lists: the 3D view's in half the height.)
        follows._panes(b, (pane, "Outliner"))
    else:
        follows._panes(b, (pane,))
    try:
        _rows(b)
        if pane != "Outliner":
            for _ in range(12):
                shut = [h for h in b.find(cls="SKSectionHeader", inside=b.one(**ROOMS[pane]))
                        if h.get("v") in ("collapsed", "Collapsed", "0")]
                if not shut:
                    break
                b.tap(shut[0], settle=0.4)
        out = []

        def note():
            v = _long(b, pane)
            out.append((v["hidden"][0], v["hidden"][2], v["light"][0], v["light"][2]))
            return v
        for _ in range(12):
            v = _long(b, pane)
            if v["hidden"][0] < 1.0:
                break
            _swipe(b, v, 0.4)
        note()
        _swipe(b, note(), -0.12)
        note()
        b.picture("edge_light_%s" % pane)
        for _ in range(30):
            v = _long(b, pane)
            if v["hidden"][2] < 1.0:
                break
            _swipe(b, v, -0.4)
        note()
        print("LIGHT", pane, [tuple(round(x, 3) for x in o) for o in out])
        return out
    finally:
        ds._close_all(b)
        b.reset()


def _swipe(b, v, part):
    """A finger on the margin beside the rows, `part` of the list's height (down: positive)."""
    x, y, w, h = v.frame
    a = y + h * (0.25 if part > 0 else 0.75)
    b.drag((x + 5.0, a), (x + 5.0, a + h * part), ms=400, end_hold_ms=250)
    b.wait_still(v)


def _says_how_much(out):
    top, _, down, end = out
    assert top[2] == 0.0 and top[3] > 0.0, "at the top: %r" % (top,)
    assert down[0] > 1.0 and down[2] > 0.0 and down[3] > 0.0, "a little down: %r" % (down,)
    assert end[2] > 0.0 and end[3] == 0.0, "at the end: %r" % (end,)
    for i in (0, 1):  # More hidden, more light, and never more than faint.
        by = sorted((o[i], o[i + 2]) for o in out)
        assert all(p[1] <= q[1] for p, q in zip(by, by[1:])), "not by what is hidden: %r" % by
        assert by[-1][1] <= 0.6, "not faint: %r" % by


def test_the_properties_light_says_how_much_more_there_is(b):
    _says_how_much(_light(b, "Properties"))


def test_the_outliners_light_says_how_much_more_there_is(b):
    _says_how_much(_light(b, "Outliner"))


def test_the_n_panels_light_says_how_much_more_there_is(b):
    _says_how_much(_light(b, "NPanel"))


def test_a_list_that_fits_shows_no_light(b):
    b.reset()
    follows._panes(b, ("Outliner",))
    try:
        v = [v for v in b.find(cls="SKScrollView", inside=b.one(cls=HOSTS["Outliner"]))][0]
        assert v["scroll"][3] <= v.frame[3] and not any(v["light"]), "%r in %r: %r" % (
            v["scroll"], v.frame, v["light"])
    finally:
        ds._close_all(b)
        b.reset()


def test_the_code_makes_no_scroll_view_that_shows_one(b):
    sys.path.insert(0, str(CHECKS))
    try:
        import check_scroll_indicators as check
    finally:
        sys.path.pop(0)
    found = check.findings(check.tree())
    assert not found, "\n".join(found)
    # The check sees one: a scroll view that says nothing, and one turned on.
    made = "_a = [[UIScrollView alloc] init];\n_a.showsVerticalScrollIndicator = NO;\n"
    assert check.findings({"a.mm": made}), "a view with one of the two left on passes"
    made += "_a.showsHorizontalScrollIndicator = NO;\n"
    assert not check.findings({"a.mm": made}), check.findings({"a.mm": made})
    assert check.findings({"a.mm": made + "_a.showsVerticalScrollIndicator = YES;\n"})


def test_the_dock_panes_show_none(b):
    seen = {}
    try:
        for pane in follows.PANES:
            follows._panes(b, (pane,))
            _look(b, seen, pane)
    finally:
        ds._close_all(b)
        b.reset()
    _none(seen)


def test_the_drawers_editors_show_none(b):
    b.reset()
    seen = {}
    steps.switch_workspace(b, "Layout")
    try:
        for name in DRAWER:
            any_editor._pick(b, name)
            time.sleep(0.8)
            _look(b, seen, name)
    finally:
        b.reset()
    _none(seen)


def test_the_preferences_sheet_shows_none(b):
    b.reset()
    seen = {}
    prefs.open_native(b)
    try:
        for name in ("Interface", "Input", "File Paths"):
            prefs.show_section(b, name)
            _look(b, seen, name)
    finally:
        prefs.close_native(b)
    _none(seen)


def test_the_menus_and_popovers_show_none(b):
    b.reset()
    seen = {}
    menus = min(b.find(text="Menus", cls="SKButton"), key=lambda v: v.frame[1])
    for name, view in (("Menus", menus), ("Mode", b.one(text="Mode", cls="SKButton")),
                       ("Add", b.one(text="View, Select, Add, Object", cls="SKButton")),
                       ("Visibility", b.one(text="Selectability & Visibility", cls="SKButton"))):
        b.tap(view, settle=1.0)
        _look(b, seen, name)
        pop._gone(b)
    for name, button, _ in pop.HOLDS:
        b.long_press(hh._button(b, button), ms=800, settle=1.0)
        _look(b, seen, name)
        pop._gone(b)
    _none(seen)


def test_the_brush_shelf_and_sculpts_panels_show_none(b):
    """Touch's brush shelf, and the Brush and Objects panels of the -=S=- style, which share its
    code."""
    b.reset()
    seen = {}
    try:
        brushes._shelf(b)
        _look(b, seen, "Shelf")
        b.reset("NATIVE_IOS")
        brush._open(b)
        _look(b, seen, "Brush")
        b.tap(b.one(ident="sculpt.rail.objects"), settle=1.0)
        _look(b, seen, "Objects")
    finally:
        b.reset()
    _none(seen)


def test_properties_shows_none_while_it_scrolls(b):
    bars, moved = drag_and_look(b, "Properties")
    assert moved > 100, "Properties did not scroll: %r" % moved
    assert not bars, "an indicator shows while Properties scrolls: %r" % bars[:3]


def test_the_outliner_shows_none_while_it_scrolls(b):
    bars, moved = drag_and_look(b, "Outliner")
    assert moved > 100, "the Outliner did not scroll: %r" % moved
    assert not bars, "an indicator shows while the Outliner scrolls: %r" % bars[:3]
