# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A92 (interface, 12-25): with a mouse, a key goes to the editor under the pointer.

The user: "The mouse and keyboard controls need to feel identical." On a desktop X with the
pointer over the Outliner is the Outliner's Delete. Over a native pane Blender did not hear of the
pointer, and the key ran in the editor it was over before: X deleted what was selected in the 3D
view. The pointer comes by `mouse_hover`, through the native views, as UIKit's hover goes."""

import os
import time

import test_panes_open_at_once as pao

OUTLINER = [p for p in pao.PANES if p[0] == "Outliner"][0]
NPANEL = [p for p in pao.PANES if p[0] == "N Panel"][0]
PROPS = [p for p in pao.PANES if p[0] == "Properties"][0]
OBJECTS = "result = sorted(o.name for o in bpy.context.scene.objects)\n"
HIDDEN = "result = bpy.data.objects['Cube'].hide_get()\n"
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)\n"


def _pointer_over(b, pane):
    """The Cube selected, the pointer over the 3D view and then over the pane."""
    b.reset()
    pao._close_all(b)
    b.tap(pao._toggle(b, pane[1]), settle=1.2)
    v = b.wait_for(ident=pane[2].split(":", 1)[1], timeout=6.0).visible
    b.tap(b.world_point((0.0, 0.0, 0.0)), settle=0.4)
    assert b.py(SELECTED) == ["Cube"]
    b.mouse_hover(b.view3d_point(0.4, 0.4), settle=0.2)
    at = (v[0] + v[2] * 0.5, v[1] + v[3] * 0.8)
    b.mouse_hover(at, settle=0.3)
    return at


def _nothing_in_the_view(b, pane, before):
    b.key("x", settle=0.8)
    asked = b.find(text="Delete") + b.find(contains="Delete selected")
    b.key("RETURN", settle=0.8)
    now = b.py(OBJECTS)
    assert now == before, "X over %s deleted in the 3D view: %r" % (pane[0], now)
    assert not asked, "X over %s asked the 3D view's question" % pane[0]


def test_x_over_properties_deletes_nothing_in_the_3d_view(b):
    try:
        _pointer_over(b, PROPS)
        _nothing_in_the_view(b, PROPS, b.py(OBJECTS))
    finally:
        pao._close_all(b)


def test_x_over_the_n_panel_deletes_nothing(b):
    """On a desktop the sidebar has none of the object keys."""
    try:
        _pointer_over(b, NPANEL)
        _nothing_in_the_view(b, NPANEL, b.py(OBJECTS))
    finally:
        pao._close_all(b)


def test_h_over_properties_hides_nothing(b):
    try:
        _pointer_over(b, PROPS)
        b.key("h", settle=0.6)
        assert not b.py(HIDDEN), "H over Properties hid the 3D view's selection"
    finally:
        pao._close_all(b)


def test_x_over_the_outliner_asks_the_3d_view_nothing(b):
    """X there is the Outliner's own Delete (km_outliner, `outliner.delete`)."""
    try:
        _pointer_over(b, OUTLINER)
        b.key("x", settle=0.8)
        assert not b.find(contains="Delete selected"), "X over the Outliner asked the 3D view's"
    finally:
        b.key("ESC", settle=0.6)
        pao._close_all(b)


def test_a_over_the_outliner_is_the_outliners_select_all(b):
    """A is `outliner.select_all` there (km_outliner): the Outliner's rows, the collection with
    them; in the 3D view it would select the objects alone."""
    try:
        _pointer_over(b, OUTLINER)
        b.key("a", settle=0.6)
        area = b.py("w = bpy.context.window_manager.windows[0]\n"
                    "a = [a for a in w.screen.areas if a.type == 'OUTLINER'][0]\n"
                    "r = [r for r in a.regions if r.type == 'WINDOW'][0]\n"
                    "with bpy.context.temp_override(window=w, area=a, region=r):\n"
                    "    result = sorted(i.name for i in bpy.context.selected_ids)\n")
        assert "Collection" in area, "A did not reach the Outliner: %r" % area
    finally:
        pao._close_all(b)


def test_x_over_the_3d_view_still_asks(b):
    try:
        _pointer_over(b, PROPS)
        b.mouse_hover(b.view3d_point(0.4, 0.4), settle=0.3)
        before = b.py(OBJECTS)
        b.key("x", settle=0.8)
        assert b.find(text="Delete"), "X over the 3D view asked nothing"
        b.key("ESC", settle=0.6)
        assert b.py(OBJECTS) == before
    finally:
        pao._close_all(b)


def _dock(b, step):
    """The dock opened or closed by the app itself: no touch, no hover, the pointer rests."""
    answer = os.path.join(b.run, "touch_sidebar.txt")
    b._remove(answer)
    b._write(os.path.join(b.docs, "touch_sidebar_request"), "bench|dock:" + step)
    b._wait_file(answer, 10.0, "the dock " + step)
    time.sleep(0.8)


def test_a_pane_that_closed_under_a_resting_pointer_leaves_the_key_to_the_3d_view(b):
    try:
        _pointer_over(b, OUTLINER)
        _dock(b, "off")
        b.key("x", settle=0.8)
        assert b.find(text="Delete") or b.find(contains="Delete selected"), \
            "X where the Outliner was asked nothing in the 3D view"
        b.key("ESC", settle=0.6)
    finally:
        pao._close_all(b)


def test_a_pane_that_opened_under_a_resting_pointer_has_the_key(b):
    b.reset()
    pao._close_all(b)
    try:
        b.tap(b.world_point((0.0, 0.0, 0.0)), settle=0.4)
        b.mouse_hover((1120.0, 600.0), settle=0.3)
        _dock(b, "on")
        b.wait_for(ident="SHARiTOutlinerIcon", timeout=6.0)
        b.key("x", settle=0.8)
        assert not b.find(contains="Delete selected"), \
            "X over the pane that opened asked the 3D view's question"
        b.key("ESC", settle=0.6)
    finally:
        pao._close_all(b)
