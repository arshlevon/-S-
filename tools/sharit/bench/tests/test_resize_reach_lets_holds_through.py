# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-24, UX rule 39) Within the 22 pt where the dock's width edge and the height
handles take a drag, a finger that rests belongs to what is under it: its hold opens the menu, picks
up the row or the asset, or marks the number field, and the drag that follows is that hold's, not a
resize. A second finger set down during a resize does not move the edge. A text field being edited,
and the Pencil writing in one, keep their own drags.

Until then every hold in the reach waited for the resize drag to fail, which it does at the lift."""

import time

import test_dock_pane_heights as heights
import test_modifiers as modifiers

IN = 10.0  # (Points in from the width edge, or off the gap's middle.)
ROW = "SHOutlinerRowView"
MENU = "SKMenuPopover"
PLACE = "import bpy\nresult = list(bpy.data.objects['Cube'].location)"


def _hold(b, x, y, ms=1500, settle=0.8):
    samples = [(t, 1, "m" if t else "b", x, y) for t in range(0, ms, 16)]
    b.touch(samples + [(ms, 1, "e", x, y)])
    time.sleep(settle)


def _row(b, name):
    return b.wait_for(text=name, cls=ROW, timeout=6.0)


def _outliner(b):
    """The Outliner over Properties; the width edge's x."""
    b.reset()
    heights._open(b)
    b.work_with("FINGERS")
    b.dock_edge(default=True)
    time.sleep(0.5)
    return b.dock_edge()


def _end(b):
    if b.find(cls=MENU):
        b.key("ESC")
        time.sleep(0.5)
    heights._close(b)
    b.reset()


def test_a_hold_on_a_row_beside_the_width_edge_opens_its_menu(b):
    try:
        e = _outliner(b)
        row = _row(b, "Cube")
        assert not b.find(cls=MENU)
        _hold(b, e["x"] + IN, row.center[1])
        assert b.find(cls=MENU), "a hold %.0f pt in from the edge opened no menu" % IN
        assert b.dock_edge()["width"] == e["width"], "the hold moved the edge"
    finally:
        _end(b)


def test_a_hold_on_a_row_over_the_gap_opens_its_menu(b):
    try:
        _outliner(b)
        gap = heights._handles(b)[0]
        _hold(b, heights._middle(b), gap.y - 15.0)
        assert b.find(cls=MENU), "a hold 15 pt over the gap's middle opened no menu"
        assert heights._handles(b)[0].above == gap.above, "the hold moved the gap"
    finally:
        _end(b)


def test_a_row_held_beside_the_width_edge_and_dragged_is_picked_up(b):
    """The row's drag has the finger, not the resize: the system takes the touch over at its lift
    (the bench says so). What follows is the system's own drag, which the bench cannot make."""
    try:
        e = _outliner(b)
        x, y = e["x"] + IN, _row(b, "Cube").center[1]
        b.drag((x, y), (x + 60.0, y + 44.0), ms=900, hold_ms=1000, settle=1.0)
        assert b.dock_edge()["width"] == e["width"], "the row's drag moved the edge"
        assert b.last_lifted, "the held row was not picked up"
    finally:
        _end(b)


def _to_the_gap(b, gap, find):
    """Properties scrolled until the middle of `find`'s view is 17 pt under the gap's middle."""
    x = heights._slot(b, "Properties")[0] + 5.0
    for _ in range(8):
        view = find()
        away = view.frame[1] + view.frame[3] / 2.0 - gap.y - 17.0
        if abs(away) <= 4.0:
            return view
        go = max(-250.0, min(250.0, away))
        start = gap.y + 330.0
        b.drag((x, start), (x, start - go - (10.0 if away > 0 else -10.0)), ms=700,
               end_hold_ms=400, settle=0.8)
    raise AssertionError("could not be scrolled to the gap, still %.0f pt off: %r" % (away, view))


def test_a_hold_on_a_number_field_beside_the_gap_marks_the_fields(b):
    """Location X held within the gap's reach, then down to Y and sideways: both change (the hold
    marks several fields, and a drag changes them together); the gap stays. (The hold marks after
    0.3 s; from 0.5 s on, the system's menu for one field has the finger.)"""
    try:
        _outliner(b)
        gap = heights._handles(b)[0]
        x_field = _to_the_gap(b, gap, lambda: min(
            b.find(text="Location X", cls="SKNumberField", shown=False),
            key=lambda v: v.frame[1]))
        at = gap.y + 17.0
        y_field = min(b.find(text="Location Y", cls="SKNumberField", shown=False),
                      key=lambda v: v.frame[1])
        x = x_field.center[0]
        before = b.py(PLACE)
        s = [(t, 1, "m" if t else "b", x, at) for t in range(0, 400, 16)]
        down = y_field.center[1]
        s += [(400 + i * 16, 1, "m", x, at + (down - at) * i / 20.0) for i in range(1, 21)]
        s += [(730 + i * 16, 1, "m", x + 2.0 * i, down) for i in range(1, 31)]
        b.touch(s + [(1300, 1, "e", x + 60.0, down)])
        time.sleep(0.8)
        after = b.py(PLACE)
        assert heights._handles(b)[0].above == gap.above, "the field's hold moved the gap"
        assert after[0] != before[0] and after[1] != before[1] and after[2] == before[2], (
            "X and Y held and dragged: %r, then %r" % (before, after))
    finally:
        _end(b)


def _resize_with_a_second_finger(b, start, move, second):
    """One finger goes 40 pt by `move` from `start`; near the end another lands at `second`."""
    s = [(0, 1, "b") + start]
    at = start
    for i in range(1, 80):
        at = (start[0] + move[0] * min(i, 40), start[1] + move[1] * min(i, 40))
        s.append((i * 16, 1, "m") + at)
        if 45 <= i < 60:
            s.append((i * 16 + 4, 2, "b" if i == 45 else "m") + second)
    s.append((60 * 16 + 4, 2, "e") + second)
    s.append((80 * 16, 1, "e") + at)
    b.touch(sorted(s, key=lambda v: v[0]))
    time.sleep(0.8)


def test_a_second_finger_during_a_resize_does_not_move_the_edge(b):
    try:
        e = _outliner(b)
        y = e["top"] + (e["bottom"] - e["top"]) * 0.7
        _resize_with_a_second_finger(b, (e["x"] - 4.0, y), (-1.0, 0.0), (e["x"] - 58.0, y + 90.0))
        grew = b.dock_edge()["width"] - e["width"]
        assert abs(grew - 40.0) <= 3.0, "a 40 pt drag widened the panes by %.0f pt" % grew
    finally:
        _end(b)


def test_a_second_finger_during_a_resize_does_not_move_the_gap(b):
    try:
        _outliner(b)
        gap = heights._handles(b)[0]
        x = heights._middle(b)
        _resize_with_a_second_finger(b, (x, gap.y), (0.0, 1.0), (x - 90.0, gap.y + 40.0 + 18.0))
        moved = heights._handles(b)[0].above - gap.above
        assert abs(moved - 40.0) <= 3.0, "a 40 pt drag moved the gap by %.0f pt" % moved
    finally:
        _end(b)


def _name_field(b):
    """The second modifier's name in Properties, its middle 17 pt under the gap's; "abcdefgh"."""
    b.reset()
    gap = heights._open(b)[0]
    b.py("import bpy\nfor n in ('One', 'abcdefgh'):\n"
         "    bpy.context.object.modifiers.new(n, 'BEVEL')\nresult = None")
    modifiers.open_modifiers_tab(b)
    b.wait_until(lambda: len(_names(b)) == 2, timeout=8.0, what="two modifiers' names")
    field = _to_the_gap(b, gap, lambda: _names(b)[-1])
    return gap, field, (field.center[0], gap.y + 17.0)


def _names(b):
    return sorted(b.find(text="Modifier Name", cls="SKTextField", shown=False),
                  key=lambda v: v.frame[1])


def test_a_drag_in_a_field_being_edited_does_not_move_the_gap(b):
    try:
        gap, field, at = _name_field(b)
        b.tap(at, settle=0.8)
        for go in (b.drag, b.mouse_drag):
            go(at, (at[0] - 30.0, at[1] + 60.0), ms=500, settle=0.6)
            now = heights._handles(b)[0]
            assert now.above == gap.above, "%s in the field moved the gap: %r, %r" % (
                go.__name__, gap, now)
    finally:
        _end(b)


def test_text_beside_the_gap_is_selected_by_a_mouses_drag(b):
    """The name open for typing, a drag from inside it to over its start, then the letter z."""
    try:
        gap, field, at = _name_field(b)
        b.tap(at, settle=0.8)
        x = field.frame[0]
        b.mouse_drag((x + 45.0, at[1]), (x + 2.0, at[1] - 60.0), ms=600, settle=0.6)
        b.key("z")
        time.sleep(0.4)
        assert heights._handles(b)[0].above == gap.above, "the drag in the text moved the gap"
        b.key("RETURN")
        time.sleep(0.6)
        text = b.py("import bpy\nresult = bpy.context.object.modifiers[1].name")
        assert text[0] == "z" and 1 < len(text) < 9 and "abcdefgh".endswith(text[1:]), (
            "a letter did not replace the text selected from its start: %r" % text)
    finally:
        _end(b)


def test_a_held_finger_in_a_field_being_edited_does_not_move_the_gap(b):
    """The field opens with its text selected: a finger held on it picks the text up, as it does far
    from the gap."""
    try:
        gap, field, at = _name_field(b)
        b.tap(at, settle=0.8)
        x = field.frame[0]
        b.drag((x + 45.0, at[1]), (x + 2.0, at[1] + 60.0), ms=600, hold_ms=900, settle=0.6)
        now = heights._handles(b)[0]
        assert now.above == gap.above, "the held finger moved the gap: %r, %r" % (gap, now)
        assert b.last_lifted, "the selected text was not picked up"
    finally:
        _end(b)


# UIKit's own answer to "is the Pencil writing by hand here?", made YES or given back.
SCRIBBLE = """
_objc.class_getClassMethod.restype = ctypes.c_void_p
_objc.class_getClassMethod.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_objc.method_getImplementation.restype = ctypes.c_void_p
_objc.method_getImplementation.argtypes = [ctypes.c_void_p]
_objc.method_setImplementation.restype = ctypes.c_void_p
_objc.method_setImplementation.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
import builtins
_c = _objc.objc_getClass(b'UIScribbleInteraction')
_m = _objc.class_getClassMethod(_c, _objc.sel_registerName(b'isPencilInputExpected'))
if %r:
    _yes = _objc.method_getImplementation(_objc.class_getClassMethod(
        _objc.objc_getClass(b'NSObject'),
        _objc.sel_registerName(b'accessInstanceVariablesDirectly')))
    builtins._bench_scribble = _objc.method_setImplementation(_m, _yes)
elif getattr(builtins, '_bench_scribble', None):
    _objc.method_setImplementation(_m, builtins._bench_scribble)
    builtins._bench_scribble = None
result = bool(_msg(_c, b'isPencilInputExpected', restype=ctypes.c_bool))
"""


def test_the_pencil_writes_in_a_field_beside_the_gap_and_resizes_beside_it(b):
    """With the Pencil's handwriting on: its stroke in the field is not the gap's, its stroke in the
    gap is, and a finger's in the field (not being edited) is."""
    try:
        gap, field, at = _name_field(b)
        assert b.py(b._OBJC + SCRIBBLE % True) is True
        b.pencil_path([at, (at[0] - 8.0, at[1] + 60.0)], ms=400, settle=0.6)
        now = heights._handles(b)[0]
        assert now.above == gap.above, "the Pencil in the field moved the gap: %r, %r" % (gap, now)
        b.pencil_path([(at[0], gap.y), (at[0], gap.y + 60.0)], ms=400, settle=0.6)
        moved = heights._handles(b)[0].above - gap.above
        assert abs(moved - 60.0) <= 8.0, "the Pencil in the gap moved it by %.0f pt" % moved
    finally:
        b.py(b._OBJC + SCRIBBLE % False)
        _end(b)
