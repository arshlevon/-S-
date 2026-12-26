# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-24, UX rule 46) A held Outliner row opens its menu; once it is dragged,
the menu closes without a pick and the row's drag goes on, with the rows to drop on in view. The
user: "It does move, but it also brings up the right click menu [...] while i am moving".

UIKit's own drag takes a made touch over at its lift and cannot be led on by one, so from there the
bench calls the app's own drag and drop delegates as UIKit does (`dev_drag_begin`)."""

import time

ROW = "SHOutlinerRowView"
MENU = "SKMenuPopover"
HOLD = 1200
SETUP = ("c = bpy.data.collections.new('Target')\n"
         "bpy.context.scene.collection.children.link(c)\n"
         "bpy.ops.ed.undo_push(message='set up')\n")
HOLDS = "result = sorted(c.name for c in bpy.data.objects['Cube'].users_collection)"
OBJECTS = "result = sorted(o.name for o in bpy.data.objects)"


def _open(b):
    b.reset()
    b.work_with("FINGERS")
    b.py(SETUP)
    b.tap(b.one(text="Outliner", cls="SKToggleButton"))
    b.wait_for(text="Target", cls=ROW)
    time.sleep(0.5)
    assert b.py(HOLDS) == ["Collection"], b.py(HOLDS)


def _row(b, name):
    return b.one(text=name, cls=ROW).center


def _end(b):
    if b.find(cls=MENU):
        b.key("ESC")
        time.sleep(0.5)
    b.reset()


def test_a_held_row_that_moves_closes_its_menu_and_drops_on_the_collection(b):
    """The menu is up before the finger moves, and gone while the finger is still down."""
    try:
        _open(b)
        start, end = _row(b, "Cube"), _row(b, "Target")
        b.drag(start, end, ms=500, hold_ms=HOLD, end_hold_ms=1500, settle=0.0)
        assert b.last_lifted, "the held row was not picked up"
        up, gone = b.last_popover
        assert 0 <= up < HOLD, "the hold opened no menu before the finger moved: %r" % (up,)
        # (The finger is 10 pt away some 150 ms after it starts; the menu then takes its fade.)
        assert HOLD <= gone <= HOLD + 700, "the menu was up from %d ms, gone at %d" % (up, gone)
        b.wait_until(lambda: b.py(HOLDS) == ["Target"], timeout=5.0,
                     what="Cube moved to the collection it was dropped on")
        assert not b.find(cls=MENU), "a menu is open after the drop"
        assert b.py(OBJECTS) == ["Cube"], "something was picked: %r" % b.py(OBJECTS)
    finally:
        _end(b)


def test_a_held_row_let_go_without_moving_keeps_its_menu_and_a_tap_picks(b):
    try:
        _open(b)
        x, y = _row(b, "Cube")
        samples = [(t, 1, "m" if t else "b", x, y) for t in range(0, HOLD, 16)]
        b.touch(samples + [(HOLD, 1, "e", x, y)])
        assert b.last_lifted, "the held row was not picked up"
        time.sleep(1.0)
        assert b.find(cls=MENU), "the menu did not stay open after the lift"
        assert b.py(HOLDS) == ["Collection"], "the hold moved the row"
        b.tap(b.one(text="Delete", cls="SKOverlayRowCell"), settle=0.8)
        b.wait_until(lambda: b.py(OBJECTS) == [], timeout=5.0, what="Cube deleted by the menu")
    finally:
        _end(b)
