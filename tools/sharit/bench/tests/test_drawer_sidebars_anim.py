# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-16) The animation editors' sidebars from the drawer bar, natively.

The user's rule (12-14): in Touch an editor's sidebar shows natively, every category in Blender's
tab order; a panel the layout reader does not read whole is left out (not shown, not named) and
listed in the ledger; Blender's own sidebar region is not drawn. Desktop style keeps Blender's
sidebar. The 3D view's sidebar is not under this rule.

Here the Graph Editor, the Drivers editor and the NLA in the drawer, by real touches on the bar's
Sidebar button. What each panel holds is Blender's own (`space_graph/graph_buttons.cc`:
`graph_panel_cursor`, `graph_panel_drivers`; `space_nla/nla_buttons.cc`: `nla_panel_stripname`,
`nla_panel_properties`; Blender's manual, "Editors > Graph Editor > Sidebar", "Drivers > Drivers
Panel", "Nonlinear Animation > Sidebar")."""

import time

import test_drawer_regions as dr

SIDEBAR = "drawer.bar.sidebar"
KEYS = ("o = bpy.context.object\no.keyframe_insert('location', frame=1)\no.location.x = 2\n"
        "o.keyframe_insert('location', frame=20)\n")
REGION = ("result = None\n"
          "for a in bpy.context.screen.areas:\n"
          "    if a.type == %r:\n"
          "        for r in a.regions:\n"
          "            if r.type == %r and r.width > 1:\n"
          "                result = [r.x, r.y, r.width, r.height]")
STRIPS = ("result = [(s.name, s.active) for t in bpy.context.object.animation_data.nla_tracks"
          " for s in t.strips]")


def _setup(b, ui_type, code, ops):
    b.reset()
    dr._drawer(b, ui_type)
    b.py("_a = [a for a in bpy.context.screen.areas if a.ui_type == %r][0]\n%s"
         "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
         "with bpy.context.temp_override(area=_a, region=_r):\n"
         "    bpy.ops.%s.view_all()\n"
         "for a in bpy.context.screen.areas: a.tag_redraw()\nresult = 1\n" % (ui_type, code, ops))
    time.sleep(1.2)


def _taps_down(b, area, region, done, what, start=8):
    """Real taps down the middle of a region, 11 pt apart, until `done()`: how far down the last
    one was. (A caller going on from there starts a strip's height lower: two taps on one strip
    are a double tap, which starts tweaking it.)"""
    x, y, w, h = b.py(REGION % (area, region))
    for down in range(start, int(h / b.scale), 11):
        px, py = b.region_point(x + w / 2.0, y + h)
        b.tap((px, py + down), settle=0.7)
        if done():
            return down
    raise AssertionError(what)


def _field(b, popover, name):
    """A number field of the popover, scrolled to when it is below the fold."""
    return b.scroll_to(popover, text=name, cls="SKNumberField", inside=popover)


def _blenders_sidebar(b, area):
    return [d for d in b.blender_drawn() if d["area"] == area and d["region"] == "UI"]


def _open(b, area):
    """The bar's Sidebar button, tapped: the native popover, with rows, nothing of Blender's. When
    the drawer's editor has add-ons' panels too (Node Wrangler's in a node editor, on in some
    preferences), the button offers Sidebar and Add-ons first (-=S=- interface, 12-20, r2):
    Sidebar picked."""
    assert not _blenders_sidebar(b, area), "Blender's own sidebar is drawn before"
    b.tap(b.wait_for(ident=SIDEBAR, timeout=5.0))
    time.sleep(0.6)
    menu = [v for v in b.find(cls="SKOverlayRowCell") if v.visible[2] > 0 and v.text == "Sidebar"]
    if menu:
        # (The lowest "Sidebar": the menu's row, under its title of the same name.)
        b.tap(max(menu, key=lambda v: v.frame[1]), settle=0.8)
    b.wait_until(lambda: [p for p in b.native_popup_contents() if p["rows"]], timeout=5.0,
                 what="the native sidebar with rows (it shows %r)" % (b.native_popup_contents(),))
    assert not b.native_popup_contents()[-1]["empty"]
    assert not _blenders_sidebar(b, area), "Blender's own sidebar is drawn beside the native one"
    return [v for v in b.views(refresh=False) if v.cls in b.POPUP_CLASSES][-1]


def _texts(b, popover):
    return [v.text for v in b.find(inside=popover, shown=False) if v.text]


def _close(b, area):
    b.tap((40, 200))
    b.wait_until(lambda: not b.native_popup_contents(), timeout=5.0, what="the sidebar closed")
    assert not _blenders_sidebar(b, area), "Blender's own sidebar is drawn after"


def test_the_graph_editors_sidebar_is_native_and_its_cursor_reaches_blender(b):
    _setup(b, "FCURVES", KEYS, "graph")
    popover = _open(b, "GRAPH_EDITOR")
    texts = _texts(b, popover)
    for want in ("Active F-Curve", "Active Keyframe", "Interpolation", "Cursor X"):
        assert want in texts, "the Graph Editor's sidebar lacks %r: %r" % (want, texts)
    # (The Modifiers category holds nothing the reader reads whole yet: left out, not named.)
    assert "Not shown here yet" not in texts and "Modifiers" not in texts, texts
    # (Blender's Cursor X in the Graph Editor is the scene's frame, `graph_panel_cursor`.)
    cursor = "result = bpy.context.scene.frame_current"
    target = 7 if round(b.py(cursor)) != 7 else 9
    b.type_number(_field(b, popover, "Cursor X"), str(target))
    b.wait_until(lambda: round(b.py(cursor)) == target, timeout=5.0,
                 what="the Graph Editor's cursor at frame %d (it is %r)" % (target, b.py(cursor)))
    _close(b, "GRAPH_EDITOR")


def test_the_drivers_editor_shows_the_driver_and_adds_an_input_variable(b):
    """Blender's Driver panel (`graph_panel_drivers`): the driver's type and expression, Add Input
    Variable (a button with a function of its own, `driver_add_var_cb`), each variable with its
    name, type and target."""
    _setup(b, "DRIVERS",
           "o = bpy.context.object\nd = o.driver_add('location', 0)\nd.select = False\n"
           "v = d.driver.variables.new()\nv.name = 'var'\nd.driver.expression = 'var'\n", "graph")
    count = "result = len(bpy.context.object.animation_data.drivers[0].driver.variables)"
    _taps_down(b, "GRAPH_EDITOR", "CHANNELS",
               lambda: b.py("result = bpy.context.object.animation_data.drivers[0].select"),
               "no tap picked the driver's channel")
    popover = _open(b, "GRAPH_EDITOR")
    texts = _texts(b, popover)
    for want in ("Driven Property", "Type", "Expression", "Add Input Variable",
                 "Update Dependencies"):
        assert want in texts, "the Drivers editor's sidebar lacks %r: %r" % (want, texts)
    assert b.py(count) == 1
    b.tap(b.scroll_to(popover, text="Add Input Variable", cls="SKButton", inside=popover))
    b.wait_until(lambda: b.py(count) == 2, timeout=5.0,
                 what="a second input variable (there are %r)" % b.py(count))
    _close(b, "GRAPH_EDITOR")


def test_the_nla_strip_made_active_by_a_tap_shows_and_takes_blend_in(b):
    """No strip active: the NLA's sidebar holds nothing, and the bar has no Sidebar button. A tap
    on the strip makes it the active one (Blender's `nla.click_select`): the Strip category shows
    its name and extents, and Blend In typed there is the strip's."""
    _setup(b, "NLA_EDITOR",
           KEYS + "ad = o.animation_data\ntr = ad.nla_tracks.new()\n"
           "st = tr.strips.new('Walk', 1, ad.action)\nad.action = None\n", "nla")
    assert not b.find(ident=SIDEBAR), "a Sidebar button with nothing to show"
    _taps_down(b, "NLA_EDITOR", "WINDOW", lambda: any(s[1] for s in b.py(STRIPS)),
               "no tap made the strip active: %r" % (b.py(STRIPS),))
    popover = _open(b, "NLA_EDITOR")
    texts = _texts(b, popover)
    for want in ("Active Strip Name", "Walk", "Frame Start", "End", "Blend In"):
        assert want in texts, "the NLA's sidebar lacks %r: %r" % (want, texts)
    assert "Not shown here yet" not in texts, texts
    blend = "result = bpy.context.object.animation_data.nla_tracks[0].strips[0].blend_in"
    b.type_number(_field(b, popover, "Blend In"), "3")
    b.wait_until(lambda: round(b.py(blend)) == 3, timeout=5.0,
                 what="the strip's Blend In 3 (it is %r)" % b.py(blend))
    _close(b, "NLA_EDITOR")


def test_the_nla_sidebar_is_about_the_strip_tapped_last(b):
    """A tap on the canvas closes the popover (as any tap outside one); opened again it is about
    the strip that tap made active."""
    _setup(b, "NLA_EDITOR",
           KEYS + "ad = o.animation_data\n"
           "t1 = ad.nla_tracks.new()\nt1.strips.new('Walk', 1, ad.action)\n"
           "t2 = ad.nla_tracks.new()\nt2.strips.new('Run', 1, ad.action)\nad.action = None\n",
           "nla")
    active = lambda: [s[0] for s in b.py(STRIPS) if s[1]]  # noqa: E731
    down = _taps_down(b, "NLA_EDITOR", "WINDOW", lambda: bool(active()),
                      "no tap made a strip active")
    first = active()[0]
    popover = _open(b, "NLA_EDITOR")
    assert first in _texts(b, popover), (first, _texts(b, popover))
    _close(b, "NLA_EDITOR")
    _taps_down(b, "NLA_EDITOR", "WINDOW", lambda: bool(active()) and active()[0] != first,
               "no tap made the other strip active: %r" % (b.py(STRIPS),), start=down + 33)
    second = active()[0]
    popover = _open(b, "NLA_EDITOR")
    texts = _texts(b, popover)
    assert second in texts and first not in texts, (first, second, texts)
    _close(b, "NLA_EDITOR")


def test_desktop_style_keeps_blenders_own_sidebar(b):
    b.reset(style="CLASSIC")
    try:
        b.py("_a = max(bpy.context.screen.areas, key=lambda a: a.width * a.height)\n"
             "_a.ui_type = 'FCURVES'\n_a.spaces.active.show_region_ui = True\n"
             "_a.tag_redraw()\nresult = 1")
        time.sleep(1.0)
        box = b.py(REGION % ("GRAPH_EDITOR", "UI"))
        assert box and box[2] > 100, "Desktop's Graph Editor has no sidebar: %r" % (box,)
    finally:
        b.reset()
