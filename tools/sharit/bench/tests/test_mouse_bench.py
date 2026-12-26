# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The mouse's test bed (1.06 M0, sculpt 12-20): the bench's mouse reaches the app as UIKit
hands a real mouse's buttons over.

On an iPad a mouse's (or a trackpad's) click is a touch of type `UITouchTypeIndirectPointer`
whose event carries the buttons held (`UIEvent.buttonMask`: primary, secondary, the third). The
bench makes that touch the way it makes a finger's (`sharit_dev_bench.mm`'s touch scripts, a
sixth value `p<buttons>`; `bench.mouse_click`, `bench.mouse_drag`) and sends it through
`UIApplication`, so the views and recognizers take it as they would take a real one. These tests
check the bed itself, not what Blender does with a click: that is M1's (editors).

What a mouse does without a button held (hover moves), its wheel, and a trackpad's scroll and
pinch are not touches; they come in a later piece."""

TYPE_INDIRECT_POINTER = 3  # UITouchTypeIndirectPointer


def _middle(b):
    b.reset("TOUCH")
    return b.view3d_point(0.5, 0.5)


def test_mouse_click_is_a_pointer_touch_with_the_left_button(b):
    hit = b.mouse_click(_middle(b))
    assert b.last_mouse is not None, "the app's answer says nothing of a mouse"
    assert b.last_mouse == {"mask": 1, "type": TYPE_INDIRECT_POINTER}, (
        "UIKit made %r of a left click (hit %s)" % (b.last_mouse, hit))


def test_mouse_right_click_holds_the_secondary_button(b):
    """The secondary button set (2 or 3: on the bench UIKit adds the primary to a made-up pointer
    touch, 12-22, its source unknown; a real iPad's mask is read on the first hands run with M1).
    The rule for M1 (the master, 12-22): a touch with the secondary bit set is a right click, and
    never also a left one."""
    b.mouse_click(_middle(b), button="RIGHT")
    seen = b.last_mouse or {}
    assert seen.get("type") == TYPE_INDIRECT_POINTER and seen.get("mask", 0) & 2, (
        "UIKit made %r of a right click" % (b.last_mouse,))


def test_mouse_drag_is_one_pointer_touch_holding_its_button(b):
    at = _middle(b)
    b.mouse_drag(at, (at[0] + 120, at[1] + 60), button="LEFT")
    assert b.last_mouse == {"mask": 1, "type": TYPE_INDIRECT_POINTER}, (
        "UIKit made %r of a left drag" % (b.last_mouse,))
