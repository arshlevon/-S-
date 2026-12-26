"""-=S=- (interface, 12-23, with A7) The dock's width dragged while Properties is closed.

A closed Properties keeps its native panels, hidden (test_properties_reopens_at_once), and they
are not laid out while hidden. So the dock's edge dragged meanwhile must show on the reopen: the
panels as wide as the column is then, wider and narrower, and inside it.
"""
import time

import test_dock_width_drag as dwd
import test_panes_open_at_once as pao

PROPS = [p for p in pao.PANES if p[0] == "Properties"][0]


def _section(b):
    """The Object tab's Transform section, a panel as wide as Properties' column gives it."""
    return b.wait_for(ident="OBJECT_PT_transform", cls="SKSection", timeout=6.0).frame


def test_the_dock_dragged_while_properties_is_closed_shows_on_the_reopen(b):
    e = dwd._open_both(b)
    try:
        first = _section(b)
        for dx in (-80.0, 60.0):
            b.tap(pao._toggle(b, PROPS[1]), settle=1.0)
            assert not b.find(ident="OBJECT_PT_transform"), "Properties shown after its close"
            before = b.dock_edge()
            e = dwd._drag(b, before, dx)
            assert abs(e["width"] - before["width"] + dx) <= 6.0, ("the drag", before, e)
            b.tap(pao._toggle(b, PROPS[1]), settle=1.0)
            got = _section(b)
            want = first[2] + e["width"] - e["default"]
            assert abs(got[2] - want) <= 8.0, (
                "the column %.0f pt wide, Transform %.0f pt, %.0f wanted" % (
                    e["width"], got[2], want))
            assert got[0] >= e["x"] - 1.0, ("a panel left of the column", got, e)
            time.sleep(0.3)
    finally:
        dwd._close_both(b)
