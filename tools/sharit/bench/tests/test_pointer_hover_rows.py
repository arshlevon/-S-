"""-=S=- (interface, 12-23, H1) The Outliner's rows answer a pointer's hover.

The user, with a mouse on build L, the pointer moved over the Outliner's object names: "It stays
open, but the hover ... it doesn't highlight anything ... It doesn't highlight when I move." The
Outliner's rows (`SHOutlinerRowView`, sharit_outliner.mm) never had a pointer interaction. Now
each row has one, with UIKit's hover effect (a tint over the row's rounded rect; no lift, shadow
or scale), as a list's cell has; nil while the row is in no window (the 12-22 guard).

The bench cannot make a pointer's hover, so `sharit_pointer_style_request` asks the row's own
method directly, as UIKit does: a row in no window, and the first row shown in the Outliner pane.
It also asks a control in Properties' native panels (SKControl's highlight). That a real pointer
reaches them is the hand test's.
"""
import test_panes_open_at_once as pao
import test_pointer_style_no_window as ps

OUTLINER = [p for p in pao.PANES if p[0] == "Outliner"][0]
PROPS = [p for p in pao.PANES if p[0] == "Properties"][0]


def _opened(b, pane):
    pao._close_all(b)
    b.tap(pao._toggle(b, pane[1]), settle=1.0)
    b.wait_for(ident=pane[2].split(":", 1)[1], timeout=6.0)


def test_an_outliner_row_in_the_pane_has_the_hover_and_one_in_no_window_none(b):
    b.reset()
    try:
        _opened(b, OUTLINER)
        got = ps._styles(b)
        assert got.get("row") == "style", "a row in the Outliner pane: %r (all: %r)" % (
            got.get("row"), got)
        assert got.get("row_interactions") == "1", ("the row's pointer interactions", got)
        assert got.get("row_alone") == "nil", "a row in no window: %r" % got.get("row_alone")
    finally:
        pao._close_all(b)


def test_a_properties_control_has_its_highlight(b):
    b.reset()
    try:
        _opened(b, PROPS)
        got = ps._styles(b)
        assert got.get("properties") == "style", "a control in Properties: %r (all: %r)" % (
            got.get("properties"), got)
    finally:
        pao._close_all(b)
