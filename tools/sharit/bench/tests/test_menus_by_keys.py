# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A92 (interface, 12-25): what a shortcut opens behaves as in desktop Blender.

The user: "The mouse and keyboard controls need to feel identical." Blender's popup menu
(`block_func_POPUP`, `interface_region_menu_popup.cc`) opens with its last used row under the
pointer, else with its first row lit just under it; a letter runs the row that has it underlined,
the arrows light rows, Return runs the lit one, Right and Left go into a submenu and back, and
typing in the Add menu searches it. The native menu does the same: Blender's own handler has the
keys, the menu shows what it lit (`menu_tick`, sharit_popups.mm). A menu a finger opened is as it
was (test_menu_submenus, test_menu_invoke)."""

import os
import sys
import time

import test_core as core
import test_menu_submenus as subs

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pixels  # noqa: E402

ROW = "SKOverlayRowCell"
OBJECTS = "result = len(bpy.context.scene.objects)\n"
VERTS = ("import bmesh\nresult = len(bmesh.from_edit_mesh("
         "bpy.context.view_layer.objects.active.data).verts)\n")


def _pointer(b, x=0.45, y=0.45):
    """The Cube selected and active, the mouse's pointer resting on the 3D view at a point."""
    b.reset()
    b.tap(b.world_point((0.0, 0.0, 0.0)), settle=0.4)
    at = b.view3d_point(x, y)
    b.mouse_move(at, settle=0.3)
    return at


def _edit(b):
    at = _pointer(b)
    b.key("TAB", settle=0.6)
    b.key("a", settle=0.4)
    assert b.py(VERTS) == 8
    return at


def _rows(b):
    return [v for v in b.find(cls=ROW) if v.visible[2] > 0 and v.visible[3] > 0]


def _lit(b):
    """The names of the rows under a highlight, top menu first."""
    out = []
    for h in b.find(ident="menu.highlight"):
        if h.visible[2] <= 0 or h.visible[3] <= 0:
            continue
        mid = h.visible[1] + h.visible[3] / 2.0
        for r in _rows(b):
            v = r.visible
            if v[1] <= mid <= v[1] + v[3] and abs(v[0] - h.visible[0]) < 30:
                out.append(r.text)
    return out


def _wait_lit(b, name):
    b.wait_until(lambda: name in _lit(b), timeout=4.0,
                 what="%s lit (lit: %r)" % (name, _lit(b)))


def _inside(rect, at, slack=0.0):
    x, y = at[0], at[1]
    return (rect[0] - slack <= x <= rect[0] + rect[2] + slack and
            rect[1] - slack <= y <= rect[1] + rect[3] + slack)


def _gone(b):
    b.wait_until(lambda: not _rows(b), timeout=4.0, what="the menu closed")


def test_a_menu_opens_at_the_pointer_and_the_row_used_last_is_under_it_the_next_time(b):
    at = _edit(b)
    b.key("m", settle=0.8)
    b.wait_for(text="At Center", cls=ROW)
    _wait_lit(b, "At Center")
    first = b.one(text="At Center", cls=ROW).visible
    assert _inside(first, (at[0], at[1] + 20.0), slack=16.0), (first, at)
    b.key("DOWN", settle=0.3)
    b.key("DOWN", settle=0.3)
    third = _lit(b)
    assert third and third != ["At Center"], "the arrows lit nothing new: %r" % third
    b.key("RETURN", settle=0.8)
    _gone(b)
    assert b.py(VERTS) == 1, "Return did not run the lit row %r" % third
    b.key("z", ctrl=True, settle=0.8)
    assert b.py(VERTS) == 8
    b.mouse_move(at, settle=0.3)
    b.key("m", settle=0.8)
    _wait_lit(b, third[0])
    row = b.one(text=third[0], cls=ROW).visible
    assert _inside(row, at), "the row used last is at %r, the pointer at %r" % (row, at)
    b.key("RETURN", settle=0.8)
    _gone(b)
    assert b.py(VERTS) == 1, "Return did not repeat the row used last"


def test_a_letter_runs_its_row_in_a_long_menu(b):
    _edit(b)
    b.key("x", settle=0.8)
    b.wait_for(text="Vertices", cls=ROW)
    b.key("v", settle=0.8)
    _gone(b)
    assert b.py(VERTS) == 0, "X, V left %d vertices" % b.py(VERTS)


def test_the_row_the_pointer_lit_is_the_one_return_runs(b):
    _edit(b)
    b.key("x", settle=0.8)
    row = b.wait_for(text="Only Faces", cls=ROW)
    v = row.visible
    b.hover((v[0] + 30.0, v[1] + 8.0), settle=0.2)
    b.hover((v[0] + 60.0, v[1] + v[3] / 2.0), settle=0.4)
    _wait_lit(b, "Only Faces")
    b.key("RETURN", settle=0.8)
    b.hover_end()
    _gone(b)
    faces = b.py(VERTS.replace(".verts", ".faces"))
    assert (faces, b.py(VERTS)) == (0, 8), "Return ran another row"


def test_right_and_left_go_into_a_submenu_and_back(b):
    _pointer(b)
    before = b.py(OBJECTS)
    b.key("A", settle=0.8)
    b.wait_for(text="Mesh", cls=ROW)
    for _ in range(20):
        if "Mesh" in _lit(b):
            break
        b.key("DOWN", settle=0.2)
    _wait_lit(b, "Mesh")
    b.key("RIGHT", settle=0.8)
    b.wait_for(text="Plane", cls=ROW)
    assert b.find(text="Mesh", cls=ROW), "the menu went when its submenu opened"
    b.key("LEFT", settle=0.8)
    b.wait_gone(text="Plane", cls=ROW)
    assert b.find(text="Mesh", cls=ROW), "Left closed the whole menu"
    b.key("RIGHT", settle=0.8)
    b.wait_for(text="Plane", cls=ROW)
    for _ in range(20):
        if "Plane" in _lit(b):
            break
        b.key("DOWN", settle=0.2)
    _wait_lit(b, "Plane")
    b.key("RETURN", settle=1.0)
    _gone(b)
    assert b.py(OBJECTS) == before + 1, "Return on Plane added nothing"


def test_typing_in_the_add_menu_searches_it(b):
    _pointer(b)
    before = b.py(OBJECTS)
    b.key("A", settle=0.8)
    b.wait_for(text="Mesh", cls=ROW)
    b.key("c", settle=0.8)
    b.wait_for(cls="SHSearchListView", timeout=5.0)
    b.type_keys("one", settle=0.8)
    b.key("RETURN", settle=1.0)
    b.wait_gone(cls="SHSearchListView")
    assert b.py(OBJECTS) == before + 1, "Shift A, cone, Return added nothing"
    name = b.py("result = bpy.context.view_layer.objects.active.name\n")
    assert name.startswith("Cone"), name


def test_x_asks_at_the_pointer_and_a_click_there_deletes(b):
    at = _pointer(b)
    before = b.py(OBJECTS)
    b.key("x", settle=0.8)
    row = b.wait_for(text="Delete", cls=ROW)
    assert _inside(row.visible, at), "Delete is at %r, the pointer at %r" % (row.visible, at)
    assert b.py(OBJECTS) == before
    b.mouse_click(at, settle=0.8)
    _gone(b)
    assert b.py(OBJECTS) == before - 1, "a click where the pointer was did not delete"


def test_x_then_return_deletes_and_x_then_esc_does_not(b):
    _pointer(b)
    before = b.py(OBJECTS)
    b.key("x", settle=0.8)
    b.wait_for(text="Delete", cls=ROW)
    b.key("ESC", settle=0.8)
    _gone(b)
    assert b.py(OBJECTS) == before, "Esc deleted"
    b.key("x", settle=0.8)
    b.wait_for(text="Delete", cls=ROW)
    b.key("RETURN", settle=0.8)
    _gone(b)
    assert b.py(OBJECTS) == before - 1, "Return did not delete"


def test_f3_opens_its_search_at_the_pointer(b):
    at = _pointer(b, 0.45, 0.6)
    b.key("F3", settle=0.8)
    v = b.wait_for(cls="SHSearchListView", timeout=5.0).visible
    try:
        assert _inside(v, at), "the search is at %r, the pointer at %r" % (v, at)
        assert at[1] - v[1] < 60.0, "its field is not at the pointer: %r, %r" % (v, at)
    finally:
        b.key("ESC", settle=0.8)
    b.wait_gone(cls="SHSearchListView")


def test_a_menu_begun_by_a_key_still_takes_a_finger(b):
    _edit(b)
    b.key("x", settle=0.8)
    b.tap(b.wait_for(text="Vertices", cls=ROW), settle=0.8)
    _gone(b)
    assert b.py(VERTS) == 0
    time.sleep(0.2)


def test_a_key_held_half_a_second_opens_the_same_menu(b):
    """A slow press: the key's release comes long after the menu is open."""
    _edit(b)
    b.key("x", hold=0.5, settle=0.6)
    row = b.wait_for(text="Vertices", cls=ROW)
    assert row, "the held key's release closed the menu"
    assert _lit(b), "no row is lit"
    b.key("v", settle=0.8)
    _gone(b)
    assert b.py(VERTS) == 0


def test_a_tap_on_the_header_with_a_mouse_resting_opens_the_finger_menu(b):
    """The pointer rests over the 3D view, a key was pressed before: the tap's menu still hangs
    from its button, with no row lit, and a row takes a finger."""
    at = _pointer(b)
    b.key("n", settle=0.5)
    b.key("n", settle=0.5)
    b.mouse_move(at, settle=0.2)
    button = b.one(text="View, Select, Add, Object", cls="SKButton")
    b.tap(button, settle=0.8)
    box = b.wait_for(cls="SKMenuPopover").visible
    assert not _lit(b), "a row is lit in a finger's menu: %r" % _lit(b)
    v = button.visible
    apart = max(box[1] - (v[1] + v[3]), v[1] - (box[1] + box[3]))
    assert apart < 40.0 and box[0] - 40.0 <= v[0] + v[2] / 2.0 <= box[0] + box[2] + 40.0, \
        "the menu %r does not hang from its button %r" % (box, v)
    b.tap(core._menu_row(b, "Add"), settle=0.8)
    b.wait_for(contains="Mesh", cls=ROW)
    b.key("ESC", settle=0.6)
    _gone(b)


def _reads(b, name):
    """The lit row's name reads on the glass: test_menu_submenus' rule, in the app's picture."""
    _wait_lit(b, name)
    time.sleep(0.4)
    v = b.one(text=name, cls=ROW)
    picture = b.shot("lit_" + name.replace(" ", "_"))
    _ground, _label, ratio = pixels.label_contrast(picture, v.frame, subs.ORANGE, scale=b.scale)
    assert ratio >= subs.CONTRAST - subs.MARGIN, "%s reads at %.2f to 1" % (name, ratio)


def test_the_lit_rows_name_reads_before_return_can_run_it(b):
    """The row a key's menu opens with, the ones the arrows go to, and one far down."""
    _edit(b)
    b.key("x", settle=0.8)
    _reads(b, "Vertices")
    b.key("DOWN", settle=0.3)
    _reads(b, "Edges")
    b.key("UP", settle=0.3)
    b.key("UP", settle=0.3)
    _reads(b, _lit(b)[0])
    b.key("ESC", settle=0.6)


def test_x_shows_its_delete_plainly(b):
    _pointer(b)
    b.key("x", settle=0.8)
    _reads(b, "Delete")
    b.key("ESC", settle=0.6)
