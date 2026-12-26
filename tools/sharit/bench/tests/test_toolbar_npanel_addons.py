# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The toolbar's N Panel and Add-ons (-=S=- interface, 12-21, the user's U6): "I want these things
to be icons ... in the toolbar ... When you click that, that's where you get the side panel. It
doesn't go on the other side of the menu. It goes on this side with the same as the outliner".

- N Panel: the main editor's sidebar natively, in a pane left of the toolbar (the toolbar never
  moves for it). In the 3D view it is Blender's own sidebar switch (View > Sidebar, N on a
  keyboard, Blender's manual: "Sidebar ... N"): the key and the icon agree.
- Add-ons: the Add-ons list, in a pane; with the N Panel open the two stack, N above.
- Both are always in the toolbar; dimmed and inert while the main editor has nothing for it."""

import time

import test_addon_sidebar as sidebar
import test_channel_search as search
import test_drawer_regions as dr
import test_sidebar_addons_list as al
import workspace_steps as steps

N_OPEN = ("result = [a.spaces.active.show_region_ui for a in bpy.context.window.screen.areas"
          " if a.type == 'VIEW_3D']")


def _lit(b, which):
    return steps.pane_lit(b, which)


def _toolbar_x(b):
    return steps.pane_icon(b, steps.NPANEL).frame[0]


def test_the_n_panel_opens_the_3d_sidebar_beside_the_toolbar_and_agrees_with_the_n_key(b):
    """The N Panel tapped: the 3D view's sidebar (its tabs, Item first) in a pane left of the
    toolbar, the toolbar where it was, the icon lit, Blender's own switch on. N on the keyboard
    closes it (the icon goes off); N again opens it (lit again)."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        x = _toolbar_x(b)
        assert not _lit(b, steps.NPANEL)
        pane = steps.open_pane(b, steps.NPANEL)
        b.wait_for(ident="view3d-sidebar.tabs", timeout=5.0)
        assert pane.frame[0] + pane.frame[2] <= x + 0.5, (pane.frame, x)
        assert abs(_toolbar_x(b) - x) < 0.5, "the toolbar moved for the N Panel"
        assert any(b.py(N_OPEN)), "Blender's sidebar switch is off"
        b.wait_until(lambda: _lit(b, steps.NPANEL), timeout=4.0, what="the N Panel lit")
        b.tap(b.view3d_point(0.3, 0.6), settle=0.4)  # (The keyboard's keys to the 3D view.)
        b.key("n", settle=0.8)
        b.wait_until(lambda: not steps.pane_shown(b, steps.NPANEL), timeout=5.0,
                     what="N on the keyboard closed the pane")
        b.wait_until(lambda: not _lit(b, steps.NPANEL), timeout=4.0, what="the icon off")
        b.key("n", settle=0.8)
        b.wait_until(lambda: steps.pane_shown(b, steps.NPANEL), timeout=5.0,
                     what="N on the keyboard opened the pane")
        b.wait_until(lambda: _lit(b, steps.NPANEL), timeout=4.0, what="the icon lit again")
    finally:
        b.py(sidebar.HIDE)


def test_the_n_panel_and_add_ons_stack_in_the_dock_column(b):
    """Both open: the N Panel above Add-ons, one column left of the toolbar, not overlapping;
    closing the N Panel leaves Add-ons open."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        x = _toolbar_x(b)
        n = steps.open_pane(b, steps.NPANEL)
        a = steps.open_pane(b, steps.ADDONS)
        n = [v for v in b.find(ident=steps.NPANEL_PANE) if v.visible[2] > 0][0]
        assert n.frame[1] + n.frame[3] <= a.frame[1] + 0.5, ("overlap", n.frame, a.frame)
        assert abs(n.frame[0] - a.frame[0]) < 0.5, ("not one column", n.frame, a.frame)
        assert a.frame[0] + a.frame[2] <= x + 0.5 and abs(_toolbar_x(b) - x) < 0.5
        steps.close_pane(b, steps.NPANEL)
        assert steps.pane_shown(b, steps.ADDONS), "Add-ons closed with the N Panel"
        steps.close_pane(b, steps.ADDONS)
    finally:
        b.py(sidebar.HIDE)


def test_both_icons_are_dimmed_and_inert_where_the_main_editor_has_nothing_for_them(b):
    """The Timeline full screen (no native sidebar of its own, no add-on panel that shows there):
    the N Panel and Add-ons still stand in the toolbar, dimmed; a tap opens nothing."""
    b.reset()
    dr._drawer(b, "TIMELINE")
    time.sleep(1.0)
    b.tap(b.wait_for(ident=search.FILL))
    b.wait_for(ident=search.MAIN_BAR)
    try:
        for which in (steps.NPANEL, steps.ADDONS):
            b.wait_until(lambda: not steps.pane_live(b, which), timeout=5.0,
                         what="%s dimmed in the Timeline" % which)
            x, y, w, h = steps.pane_icon(b, which).frame
            b.tap((x + w / 2.0, y + h / 2.0), settle=0.6)  # (A finger on it, dimmed as it is.)
            assert not steps.pane_shown(b, which), "%s opened a pane in the Timeline" % which
    finally:
        b.tap(b.wait_for(ident=search.MAIN_EXIT))
        b.wait_for(ident=search.headers.BAR)


def test_the_n_panel_and_add_ons_stack_with_the_outliner(b):
    """The Outliner, the N Panel and Add-ons open: one column left of the toolbar, in the
    toolbar's order top to bottom (Outliner, N Panel, Add-ons), none overlapping, each at least
    240 pt tall (editors' dock stack, 12-21)."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        x = _toolbar_x(b)
        b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=0.8)
        steps.open_pane(b, steps.NPANEL)
        steps.open_pane(b, steps.ADDONS)
        time.sleep(0.8)
        outliner = b.py("result = [[a.x, a.y, a.width, a.height] for a in "
                        "bpy.context.window.screen.areas\n"
                        "          if a.type == 'OUTLINER' and a.width > 60]")
        assert outliner, "the Outliner pane is not open"
        n = [v for v in b.find(ident=steps.NPANEL_PANE) if v.visible[2] > 0][0]
        a = [v for v in b.find(ident=steps.ADDONS_PANE) if v.visible[2] > 0][0]
        # (The Outliner is a Blender area: its top in points, from the window's own record.)
        top_pt = b.py("import bpy\nw = bpy.context.window\n"
                      "a = [a for a in w.screen.areas\n"
                      "     if a.type == 'OUTLINER' and a.width > 60][0]\n"
                      "result = (w.height - (a.y + a.height))")
        assert top_pt / b.scale <= n.frame[1] + 0.5, ("the N Panel above the Outliner", top_pt, n)
        assert n.frame[1] + n.frame[3] <= a.frame[1] + 0.5, ("overlap", n.frame, a.frame)
        for v in (n, a):
            assert v.frame[3] >= 240.0 - 0.5, ("a pane under 240 pt", v.frame)
            assert v.frame[0] + v.frame[2] <= x + 0.5, ("right of the toolbar's edge", v.frame)
        assert abs(_toolbar_x(b) - x) < 0.5, "the toolbar moved"
    finally:
        for which in (steps.ADDONS, steps.NPANEL):
            if steps.pane_shown(b, which):
                steps.close_pane(b, which)
        if b.find(text="Outliner", cls="SKToggleButton"):
            if (b.one(text="Outliner", cls="SKToggleButton").get("v") or "") == "1":
                b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=0.6)
        b.py(sidebar.HIDE)


def _card(b, cls=None, ident=None):
    """A pane's card as shown: its frame and its glass's corner radius, measured as editors' rule
    16 test measured the data panes' (gone, rule 41): the card's own glass when the card is
    one, else the first glass inside it (the Outliner's host carries its glass inside)."""
    found = [v for v in (b.find(cls=cls) if cls else b.find(ident=ident)) if v.visible[2] > 60]
    assert found, "no %s shown" % (cls or ident)
    v = found[0]
    if v.cls == "SKGlassView":
        return v.frame, v.get("cr")
    glass = [g for g in b.find(inside=v, cls="SKGlassView", shown=False)]
    assert glass, "no glass in %r" % (v,)
    return v.frame, glass[0].get("cr")


def test_each_pane_is_the_outliners_card_when_stacked_with_it(b):
    """-=S=- (interface, 12-21, the user's rule 16: "the exact same rules as these ... the same
    formatting and colors and the corners, edges, roundness") The Outliner, Properties and the N
    Panel stacked, then the Outliner and Add-ons: each pane's card has the Outliner's left and
    right edges and its corner radius, and the gap between stacked cards is the one between the
    Outliner and Properties."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=0.8)
        b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
        steps.open_pane(b, steps.NPANEL)
        time.sleep(1.0)
        (ox, oy, ow, oh), orad = _card(b, cls="SHOutlinerHost")
        hosts = sorted([v for v in b.find(cls="SHPanelHost") if v.visible[2] > 60 and
                        v.frame[1] > oy + oh - 1.0], key=lambda v: v.frame[1])
        assert hosts, "no Properties card under the Outliner"
        px, py, pw, ph = hosts[0].frame
        gap = py - (oy + oh)
        (nx, ny, nw, nh), nrad = _card(b, ident=steps.NPANEL_PANE)
        assert abs(nx - ox) < 0.5 and abs((nx + nw) - (ox + ow)) < 0.5, \
            ("the N Panel's edges", (nx, nw), (ox, ow))
        assert orad is not None and nrad is not None and abs(nrad - orad) < 0.5, \
            ("the N Panel's corner radius", nrad, orad)
        # (Within a point: the dock's slots and Blender's areas each round to pixels; editors'
        # data panes' test allowed a point and a half.)
        assert abs((ny - (py + ph)) - gap) <= 1.0, \
            ("the gap above the N Panel", ny - (py + ph), gap)
        steps.close_pane(b, steps.NPANEL)
        b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
        steps.open_pane(b, steps.ADDONS)
        time.sleep(1.0)
        (ox, oy, ow, oh), orad = _card(b, cls="SHOutlinerHost")
        (ax, ay, aw, ah), arad = _card(b, ident=steps.ADDONS_PANE)
        assert abs(ax - ox) < 0.5 and abs((ax + aw) - (ox + ow)) < 0.5, \
            ("the Add-ons pane's edges", (ax, aw), (ox, ow))
        assert arad is not None and abs(arad - orad) < 0.5, ("Add-ons' corner radius", arad, orad)
        assert abs((ay - (oy + oh)) - gap) <= 1.0, ("the gap above Add-ons", ay - (oy + oh), gap)
    finally:
        for which in (steps.ADDONS, steps.NPANEL):
            if steps.pane_shown(b, which):
                steps.close_pane(b, which)
        for name in ("Outliner", "Properties"):
            button = b.find(text=name, cls="SKToggleButton")
            if button and (button[0].get("v") or "") == "1":
                b.tap(button[0], settle=0.6)
        b.py(sidebar.HIDE)


def test_the_n_panel_and_add_ons_take_the_column_as_narrow_as_280_pt_and_as_wide_as_it_goes(b):
    """-=S=- (interface, 12-21, the user's rule 14: the dock's column is dragged from 280 pt to as
    wide as leaves the viewport 400 pt) Each pane takes its slot's width as it comes: the card,
    its panels and its top row, at both ends, as editors' data panes did."""
    import test_dock_stack as dp
    b.reset()
    b.py(sidebar.HIDE)
    try:
        for which, pane, inner in ((steps.NPANEL, steps.NPANEL_PANE, "view3d-sidebar.panels"),
                                   (steps.ADDONS, steps.ADDONS_PANE, "addons-pane.panels")):
            steps.open_pane(b, which)
            for asked in (280.0, 4000.0):
                laid = dp._width(b, asked)
                if asked == 280.0:
                    assert abs(laid - 280.0) < 1.0, "the column is %.1f pt, asked 280" % laid
                else:
                    assert laid > 400.0, "the widest column is only %.1f pt" % laid
                b.wait_until(lambda: abs(_card(b, ident=pane)[0][2] - laid) < 1.5, timeout=5.0,
                             what="the %s card %.0f pt wide" % (pane, laid))
                (cx, cy, cw, ch), _ = _card(b, ident=pane)
                panels = [v for v in b.find(ident=inner) if v.visible[2] > 60]
                assert panels and abs(panels[0].frame[2] - cw) < 1.0, \
                    ("the %s panels at %.0f pt" % (pane, laid), panels and panels[0].frame, cw)
                # (What shows, clipped as drawn: the tabs' row scrolls sideways when it is long.)
                for v in b.find(inside=b.one(ident=pane)):
                    if v.visible[2] > 0:
                        x, w = v.visible[0], v.visible[2]
                        assert x >= cx - 0.5 and x + w <= cx + cw + 0.5, \
                            ("past the %s card at %.0f pt" % (pane, laid), v, (cx, cw))
            dp._width(b, 340.0)
            steps.close_pane(b, which)
    finally:
        for which in (steps.ADDONS, steps.NPANEL):
            if steps.pane_shown(b, which):
                steps.close_pane(b, which)
        b.py(sidebar.HIDE)


def _mean_rgb(rows, rect):
    """The mean color of a rectangle in points (2 pixels a point) of the app's picture."""
    x, y, w, h = rect
    px = [rows[j][i] for j in range(int(y * 2), int((y + h) * 2), 2)
          for i in range(int(x * 2), int((x + w) * 2), 2)]
    return tuple(sum(p[c] for p in px) / float(len(px)) for c in range(3))


def _empty_part(b, pane, inner):
    """The pane's empty part, under what its panels show: a band 30 pt in from the card's sides
    and its foot, or None when the panels fill the card."""
    (cx, cy, cw, ch), _ = _card(b, ident=pane)
    panels = [v for v in b.find(ident=inner) if v.visible[2] > 60][0]
    scroll = [v for v in b.find(inside=panels, cls="SKScrollView") if v.get("scroll")][0]
    content_bottom = scroll.frame[1] + scroll.get("scroll")[3]
    top, bottom = content_bottom + 20.0, cy + ch - 30.0
    if bottom - top < 40.0:
        return None
    return (cx, top, cw, bottom - top)


def _properties_tone(b, rows):
    """The tone Properties shows around its panel cards: its side margins (the cards stand 8 pt in
    from its card's sides), 4 pt wide, along the card's middle."""
    host = [v for v in b.find(cls="SHPanelHost") if v.visible[2] > 60 and
            (v.get("id") or v.get("ident") or "") not in ("addons-pane.panels",
                                                          "view3d-sidebar.panels")][0]
    x, y, w, h = host.frame
    left = _mean_rgb(rows, (x + 2.0, y + h * 0.25, 4.0, h * 0.5))
    right = _mean_rgb(rows, (x + w - 6.0, y + h * 0.25, 4.0, h * 0.5))
    return tuple((left[c] + right[c]) / 2.0 for c in range(3))


def test_each_panes_empty_part_is_properties_tone(b):
    """-=S=- (interface, 12-22, the user's rule 16: "so it looks cohesive ... the same formatting
    and colors") Where a pane has no content (an add-on's row closed; a short sidebar tab), its
    card is the tone Properties shows around its panel cards, evenly (no lighter glass, no seam
    near its sides), so a panel card stands on the pane as it does in Properties: at the column's
    width and at 280 pt."""
    import test_dock_stack as dp
    import test_rename_visible as rv
    b.reset()
    b.py(sidebar.HIDE)
    assert b.py(al.ENABLE) is True
    sampled, closed = set(), []
    try:
        b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
        for which, pane, inner in ((steps.ADDONS, steps.ADDONS_PANE, "addons-pane.panels"),
                                   (steps.NPANEL, steps.NPANEL_PANE, "view3d-sidebar.panels")):
            steps.open_pane(b, which)
            if which == steps.NPANEL:
                # (An empty part: the Item tab with its Transform card closed, opened again
                # after.)
                b.tap(b.find(text="Item", cls="SKTabButton", inside=b.one(ident=pane))[0],
                      settle=1.0)
                b.tap(b.find(text="Transform", inside=b.one(ident=pane))[0], settle=1.0)
                closed.append(pane)
            for width in (None, 280.0):
                if width:
                    dp._width(b, width)
                time.sleep(1.2)
                empty = _empty_part(b, pane, inner)
                if empty is None:
                    continue
                sampled.add(pane)
                ex, ey, ew, eh = empty
                _, _, rows = rv._png_rgb(b.shot("pane_empty_" + which.split(".")[-1]))
                props = _properties_tone(b, rows)
                middle = _mean_rgb(rows, (ex + 30.0, ey, ew - 60.0, eh))
                side = _mean_rgb(rows, (ex + 6.0, ey, 24.0, eh))
                for name, got in (("its empty part", middle), ("its side", side)):
                    assert all(abs(got[c] - props[c]) <= 10.0 for c in range(3)), \
                        ("the %s card's tone (%s, %s pt) is not Properties'"
                         % (pane, name, width or "default"),
                         [round(v) for v in got], [round(v) for v in props])
                assert all(abs(middle[c] - side[c]) <= 6.0 for c in range(3)), \
                    ("the %s card is not even (%s pt)" % (pane, width or "default"),
                     [round(v) for v in middle], [round(v) for v in side])
            dp._width(b, 340.0)
            if closed:
                b.tap(b.find(text="Transform", inside=b.one(ident=pane))[0], settle=1.0)
                closed.clear()
            steps.close_pane(b, which)
        assert sampled == {steps.ADDONS_PANE, steps.NPANEL_PANE}, \
            ("panes with no empty part", sampled)
    finally:
        if closed and steps.pane_shown(b, steps.NPANEL):
            b.tap(b.find(text="Transform", inside=b.one(ident=steps.NPANEL_PANE))[0], settle=1.0)
        for which in (steps.ADDONS, steps.NPANEL):
            if steps.pane_shown(b, which):
                steps.close_pane(b, which)
        if (b.one(text="Properties", cls="SKToggleButton").get("v") or "") == "1":
            b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
        b.py(sidebar.HIDE)
