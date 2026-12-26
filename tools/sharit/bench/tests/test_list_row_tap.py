# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A plain tap on a row of a native list picks the row and opens no menu, by finger and by Pencil
(found by usd, 12-25: the row's Rename and Delete menu opened too, and in a popover it took the
popover's place). The menu comes by a hold and by the pointer's right click; a pointer's plain
click picks as a finger does, and a double tap renames.

In Properties (Vertex Groups, Material Slots) and in Grease Pencil's Materials popover."""

import time

import test_gpencil_header_popovers as popovers
from test_list_row_toggles import _tab

GROUPS = ("o = bpy.context.object\no.vertex_groups.clear()\n"
          "for n in ('TapOne', 'TapTwo', 'TapThree'): o.vertex_groups.new(name=n)\n"
          "o.vertex_groups.active_index = 0")
GROUP = "result = bpy.context.object.vertex_groups.active_index"
MATERIALS = ("o = bpy.context.object\no.data.materials.clear()\n"
             "for n in ('TapOne', 'TapTwo', 'TapThree'):\n"
             "    o.data.materials.append(bpy.data.materials.new(n))\n"
             "o.active_material_index = 0")
SLOT = "result = bpy.context.object.active_material_index"


def _menu(b):
    b.views(refresh=True)
    return [v.text for v in b.find(cls="SKOverlayRowCell") if v.text]


def _row(b, name):
    """A point on the row's name, clear of its buttons at the right."""
    x, y, _w, h = b.wait_at_rest(text=name, cls="SKListRowCell").frame
    return (x + 45.0, y + h * 0.5)


def _picks(b, how, name, query, index):
    """`how` on the row makes it the active one, and its menu stays away."""
    how(_row(b, name))
    b.wait_until(lambda: b.py(query) == index, what="%s picked" % name)
    time.sleep(0.8)
    assert not _menu(b), "picking %s opened a menu: %r" % (name, _menu(b))
    assert b.find(text=name, cls="SKListRowCell"), "picking %s closed the list" % name


def _opens(b, how, name, query, index):
    """`how` on the row picks it and opens its menu; a tap outside closes that."""
    how(_row(b, name))
    b.wait_until(lambda: "Rename" in _menu(b), what="the menu of %s" % name)
    assert b.py(query) == index, "%s was not picked with its menu" % name


def _close_menu(b):
    """A tap in the view clear of the menu (a popover opens at the pointer, so it can be anywhere)."""
    rows = [v.frame for v in b.find(cls="SKOverlayRowCell")]
    cx = sum(x + w * 0.5 for x, _y, w, _h in rows) / len(rows)
    cy = sum(y + h * 0.5 for _x, y, _w, h in rows) / len(rows)
    points = [b.view3d_point(x, y) for x in (0.2, 0.5, 0.8) for y in (0.25, 0.5, 0.75)]
    point = max(points, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    print("MENU rows %s, the view's middle %s, tapped %s" % (rows, points[4], point), flush=True)
    b.tap(point)
    b.wait_until(lambda: not _menu(b), what="the menu closed")


def _in_properties(b, query):
    right = lambda p: b.mouse_click(p, button="RIGHT")
    _picks(b, b.tap, "TapTwo", query, 1)
    _picks(b, b.pencil_tap, "TapThree", query, 2)
    _picks(b, b.mouse_click, "TapOne", query, 0)
    for how, name, index in ((b.long_press, "TapTwo", 1), (right, "TapThree", 2)):
        _opens(b, how, name, query, index)
        _close_menu(b)
    # (The active row: on a material slot that is not, a double tap starts no renaming.)
    b.double_tap(_row(b, "TapThree"))
    b.wait_for(cls="SKListRenameField")
    assert not _menu(b), "a double tap opened a menu: %r" % _menu(b)
    b.key("ESC")


def test_a_tap_on_a_vertex_group_only_picks_it(b):
    b.reset("TOUCH")
    b.py(GROUPS)
    _tab(b, "Data")
    b.scroll_to(b.first(cls="SKScrollView"), text="TapThree", cls="SKListRowCell")
    _in_properties(b, GROUP)


def test_a_tap_on_a_material_slot_only_picks_it(b):
    b.reset("TOUCH")
    b.py(MATERIALS)
    _tab(b, "Material")
    _in_properties(b, SLOT)


def test_a_tap_on_a_row_in_a_popover_only_picks_it(b):
    def body(b):
        slots = b.py(popovers.SLOTS)
        assert len(slots["names"]) >= 3, "the template has material slots %r" % (slots["names"],)

        def name(index):
            return slots["names"][index]

        b.py("bpy.context.object.active_material_index = 0")
        b.py(popovers.CALL % "TOPBAR_PT_grease_pencil_materials")
        popovers._native_popover(b, "Materials")
        _picks(b, b.tap, name(1), SLOT, 1)
        _picks(b, b.pencil_tap, name(2), SLOT, 2)
        _picks(b, b.mouse_click, name(0), SLOT, 0)
        _opens(b, b.long_press, name(1), SLOT, 1)
        _close_menu(b)
        if not b.find(cls="SKListRowCell"):
            b.py(popovers.CALL % "TOPBAR_PT_grease_pencil_materials")
            popovers._native_popover(b, "Materials")
        _opens(b, lambda p: b.mouse_click(p, button="RIGHT"), name(2), SLOT, 2)
        _close_menu(b)
    popovers._run(b, body)
