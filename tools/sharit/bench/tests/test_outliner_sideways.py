# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-15, GitHub issue 11 "Resizing Outliner Window") A long name in Touch's
Outliner can be read: the list scrolls sideways.

A tester's long names were cut in the Outliner dock (340 pt wide; a name three levels deep had
72 pt) and nothing widened or scrolled it. Blender's Outliner scrolls sideways when a row is wider
than the editor (the manual, Editors > Outliner > Interface: the list region scrolls; its
restriction columns stay at the right edge). So does Touch's: the content is as wide as its
widest row needs, a sideways swipe moves the tree part of every row (disclosure, icon, name), and
the right-hand columns stay where they are. Up and down, a row's tap, its long press and its drag
are as before; another display mode's list starts at its left edge again.

Names of about 20 characters at three depths: wider than what the row has left for them at the
left edge, narrower than the row's room for a name, so some sideways position shows each whole
(a deeper row needs the list further over than a shallow one)."""

import time

DEEP = "Window_Frame_North_01"
MID = "Props_Background_A"
INNER = "Props_Inner_Group_B"
TOP = "Rig_LeftArm_Sleeve"
SETUP = """
import bpy
bpy.data.objects['Cube'].name = %r
col = bpy.data.collections.new(%r)
bpy.context.scene.collection.children.link(col)
inner = bpy.data.collections.new(%r)
col.children.link(inner)
deep = bpy.data.objects.new(%r, bpy.data.meshes.new('m'))
inner.objects.link(deep)
other = bpy.data.objects.new('Short', bpy.data.meshes.new('m2'))
bpy.context.scene.collection.objects.link(other)
result = 1
""" % (TOP, MID, INNER, DEEP)
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"
MODE = ("result = [a.spaces[0].display_mode for a in bpy.context.window_manager.windows[0]"
        ".screen.areas if a.type == 'OUTLINER'][0]")
SET_MODE = ("for a in bpy.context.window_manager.windows[0].screen.areas:\n"
            "    if a.type == 'OUTLINER':\n"
            "        a.spaces[0].display_mode = %r\n"
            "        a.tag_redraw()\n")


def _rows(b):
    return b.find(cls="SHOutlinerRowView")


def _row(b, name):
    return b.one(text=name, cls="SHOutlinerRowView")


def _name(b, name):
    return b.one(text=name, cls="UILabel", inside=_row(b, name))


def _open(b):
    b.reset()
    b.py(SETUP)
    b.tap(b.one(text="Outliner", cls="SKToggleButton"))
    b.wait_for(text=MID, cls="SHOutlinerRowView", timeout=8.0)
    # The two collections opened (their disclosure, at the row's left end).
    for name, child in ((MID, INNER), (INNER, DEEP)):
        if not b.find(text=child, cls="SHOutlinerRowView"):
            label = _name(b, name)
            b.tap((label.frame[0] - 50.0, label.center[1]), settle=0.5)
        b.wait_for(text=child, cls="SHOutlinerRowView", timeout=6.0)
    time.sleep(0.4)


def _swipe(b, dx, on=DEEP):
    """A sideways swipe that starts on a row's name."""
    row = _row(b, on)
    x = row.frame[0] + (row.frame[2] * 0.55 if dx < 0 else 60.0)
    b.drag((x, row.center[1]), (x + dx, row.center[1]), ms=500, settle=0.9)


def _eyes(b):
    return {r.text: [round(v.frame[0]) for v in b.find(cls="SKToggleButton", inside=r)]
            for r in _rows(b)}


def _whole(b, name):
    """The row's name whole and in sight: not cut, and inside its row."""
    row, label = _row(b, name), _name(b, name)
    return (not label.get("cut") and label.frame[0] >= row.frame[0] - 0.5 and
            label.frame[0] + label.frame[2] <= row.frame[0] + row.frame[2] + 0.5), (row, label)


def test_a_sideways_swipe_shows_a_long_name_and_the_columns_stay(b):
    _open(b)
    try:
        for name in (TOP, MID, INNER, DEEP):
            assert _name(b, name).get("cut"), "%s is not cut at the left edge (the test's names)" % name
        eyes = _eyes(b)
        rows_at = {r.text: [round(x) for x in r.frame] for r in _rows(b)}
        short_x = _name(b, "Short").frame[0]
        for name in (TOP, MID, INNER, DEEP):
            # From the left edge, over in short swipes until this name is whole.
            _swipe(b, 400.0)
            for _ in range(14):
                ok, seen = _whole(b, name)
                if ok:
                    break
                _swipe(b, -26.0)
            assert ok, "%s never whole while swiping sideways: %r" % (name, seen)
            assert _eyes(b) == eyes, "the right-hand columns moved: %r, before %r" % (_eyes(b), eyes)
        _swipe(b, -300.0)
        ok, seen = _whole(b, DEEP)
        assert ok, "%s is not whole after a full swipe: %r" % (DEEP, seen)
        assert _name(b, "Short").frame[0] < short_x - 20.0, "the tree part did not move"
        assert _eyes(b) == eyes, "the right-hand columns moved: %r, before %r" % (_eyes(b), eyes)
        assert {r.text: [round(x) for x in r.frame] for r in _rows(b)} == rows_at, "the rows moved"
        # A tap on a row still picks it, and its eye still works, scrolled.
        b.tap(_name(b, DEEP))
        b.wait_until(lambda: b.py(SELECTED) == [DEEP], what="the deep object selected")
        # (A moment, as a person takes: the list is set again for the new selection, and a swipe
        # that begins in that same moment was lost once on the bench. Told with the hand-off.)
        time.sleep(1.2)
        # Back.
        _swipe(b, 300.0)
        assert abs(_name(b, "Short").frame[0] - short_x) < 1.0, (
            "the list did not come back: Short at %r, at the left edge %r" % (
                _name(b, "Short").frame, short_x))
        assert _name(b, DEEP).get("cut")
    finally:
        b.reset()


def test_up_and_down_is_as_before_and_a_long_press_and_a_drag_still_work(b):
    _open(b)
    try:
        short_x = _name(b, "Short").frame[0]
        # A swipe down a row does not move the list sideways (one way at a time).
        row = _row(b, DEEP)
        b.drag((row.center[0], row.center[1]), (row.center[0] - 12.0, row.center[1] - 160.0), ms=400,
               settle=0.9)
        assert abs(_name(b, "Short").frame[0] - short_x) < 1.0, "a swipe up moved the list sideways"
        _swipe(b, -300.0)
        # The long press: the row's menu (Blender's), with the list scrolled.
        before = len([v for v in b.views() if v.cls in b.POPUP_CLASSES])
        b.long_press(_name(b, DEEP), ms=900)
        b.wait_until(lambda: len([v for v in b.views() if v.cls in b.POPUP_CLASSES]) > before,
                     timeout=6.0, what="the row's menu after a long press")
        for _ in range(4):
            if len([v for v in b.views() if v.cls in b.POPUP_CLASSES]) <= before:
                break
            b.tap((500, 620), settle=0.4)
        # The double tap: the name's field, in sight.
        b.double_tap(_name(b, DEEP))
        field = b.wait_for(cls="SKKitTextField", timeout=6.0)
        row = _row(b, DEEP)
        assert field.frame[0] >= row.frame[0] - 0.5 and field.frame[2] > 60.0, (
            "the name's field is not in the row: %r in %r" % (field, row))
    finally:
        b.reset()


def test_another_display_mode_starts_at_the_left_edge(b):
    _open(b)
    try:
        short_x = _name(b, "Short").frame[0]
        _swipe(b, -300.0)
        assert _name(b, "Short").frame[0] < short_x - 20.0
        b.py(SET_MODE % "LIBRARIES")
        b.wait_until(lambda: not b.find(text="Short", cls="SHOutlinerRowView"), timeout=8.0,
                     what="Blender File's list")
        b.py(SET_MODE % "VIEW_LAYER")
        b.wait_for(text="Short", cls="SHOutlinerRowView", timeout=8.0)
        time.sleep(0.5)
        assert abs(_name(b, "Short").frame[0] - short_x) < 1.0, (
            "back in View Layer the list is still scrolled sideways")
    finally:
        b.reset()
