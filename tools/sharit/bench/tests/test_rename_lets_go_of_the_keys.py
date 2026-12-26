# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, A40) A name open for typing in the Outliner lets go of the keyboard when
the user goes on elsewhere. It kept it after a tap or a click in the 3D view: Blender's shortcuts
did nothing, and Esc did not close a menu, whose next touch then only closed the menu (seen as "a
hold on an asset is swallowed", two tests later).

A touch anywhere else keeps the name typed, Esc cancels it. The bench's Esc runs the field's own Esc
command as UIKit would find it (`GHOST_iosBenchKey`); that a real keyboard's Esc comes by the same
command, only a real keyboard shows."""

import time

import test_keys_after_a_click_off as keys
import test_mouse_in_canvases as canvases
import test_outliner as ol

NAMES = "result = sorted(o.name for o in bpy.data.objects)"
OLD = ["Cube", "Point", "Sphere"]
NEW = ["Box", "Point", "Sphere"]


def _typing(b, mouse=False):
    """The Cube's name open, with "Box" typed over it."""
    b.reset("TOUCH")
    ol._open(b)
    x, y = b._point(b.one(text="Cube", cls="UILabel", inside=ol._row(b, "Cube")))
    m = ("p1",) if mouse else ()
    b.touch([(0, 1, "b", x, y) + m, (60, 1, "e", x, y) + m,
             (180, 1, "b", x, y) + m, (240, 1, "e", x, y) + m])
    b.wait_until(lambda: ol._renaming(b), timeout=5.0, what="the Cube's name open for typing")
    b.type_keys("Box")
    assert b.py(NAMES) == OLD, "the name changed before the typing ended"


def _ended(b, names):
    b.wait_until(lambda: not ol._renaming(b), what="the name's field closed")
    b.wait_until(lambda: b.py(NAMES) == names, what="the names %r" % names)
    assert b.key("F5")[:1] == [True], "the keys do not reach Blender after the rename"


def test_a_fingers_tap_in_the_3d_view_keeps_the_name_and_frees_the_keys(b):
    _typing(b)
    b.tap(b.view3d_point(0.3, 0.75))
    _ended(b, NEW)


def test_a_mouse_click_in_the_3d_view_keeps_the_name_and_frees_the_keys(b):
    _typing(b, mouse=True)
    b.mouse_click(b.view3d_point(0.3, 0.75))
    _ended(b, NEW)


def test_a_fingers_drag_in_the_3d_view_keeps_the_name_and_frees_the_keys(b):
    _typing(b)
    x, y = b._point(b.view3d_point(0.3, 0.75))
    b.touch([(0, 1, "b", x, y)] + [(i * 16, 1, "m", x + i * 6, y) for i in range(1, 12)] +
            [(200, 1, "e", x + 66, y)])
    _ended(b, NEW)


def test_a_tap_on_another_row_keeps_the_name_and_selects_that_row(b):
    _typing(b)
    b.tap(b.one(text="Sphere", cls="UILabel", inside=ol._row(b, "Sphere")))
    _ended(b, NEW)
    b.wait_until(lambda: b.py(ol.SELECTED) == ["Sphere"], what="the sphere selected")


def test_a_tap_in_the_name_goes_on_typing(b):
    _typing(b)
    outliner = b.one(text="Outliner", cls="SKScrollView")
    b.tap(b.one(cls="SKKitTextField", inside=outliner))
    time.sleep(0.5)
    assert ol._renaming(b), "a tap in the name itself ended the typing"
    b.key("RETURN")
    _ended(b, NEW)


def test_esc_cancels_the_name_and_frees_the_keys(b):
    _typing(b)
    b.key("ESC")
    _ended(b, OLD)


def test_g_and_x_act_in_the_3d_view_right_after_the_rename(b):
    _typing(b)
    b.tap(b.view3d_point(0.3, 0.75))
    b.wait_until(lambda: not ol._renaming(b), what="the name's field closed")
    b.py("ob = bpy.data.objects['Sphere']\nob.select_set(True)\n"
         "bpy.context.view_layer.objects.active = ob\n")
    holder = keys._holder(b)
    assert holder[1], "no view holds the keyboard after the rename: %r" % (holder,)
    b.key("g", settle=0.5)
    assert "TRANSFORM_OT_translate" in b.py(keys.MODAL), "G began no move: %r" % b.py(keys.MODAL)
    b.key("ESC", settle=0.5)
    assert b.py(keys.MODAL) == [], "Esc did not end the move: %r" % b.py(keys.MODAL)
    b.key("x", settle=0.8)
    opened = keys._open(b)
    if opened == keys.ALERT:
        keys.core._header_step(b, "dialog:cancel")
    else:
        b.key("ESC", settle=0.5)
    assert opened, "X opened nothing"


def test_a_rename_then_a_right_click_and_a_hold_on_an_asset(b):
    """The order that failed (A40): the name was left open, so Esc did not close the right click's
    menu and the hold only closed that."""
    _typing(b, mouse=True)
    b.mouse_click(b.view3d_point(0.3, 0.75))
    canvases.test_a_right_click_and_a_hold_on_an_asset_open_the_asset_browsers_menu(b)
