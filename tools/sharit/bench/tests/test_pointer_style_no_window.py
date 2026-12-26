"""-=S=- (interface, 12-22) A pointer hovering a control that is in no window ends the app no more.

A pointer's hover (a mouse or trackpad on the iPad, the Mac's own mouse over the bench) asks the
control under it for its style, and a drag's lift asks for its preview. Each builds a
`UITargetedPreview` of a view, and UIKit raises at UITargetedPreview.m:47 when that view is in no
window (a control just taken out of its pane, the puck's glass while the puck is away), which
ends the app. The kit now answers nil for a view in no window, so UIKit draws its plain pointer.

The bench cannot make a pointer's hover (there is no `UITouch` in one), so the app's
`sharit_pointer_style_request` asks the kit's own methods directly, as UIKit does: a control, the
puck, a color swatch and a preview tile, each in no window; and a control in the key window,
which must still have its style. That a real pointer reaches these methods is the hand test's.
"""

REQUEST = "sharit_pointer_style_request"
ANSWER = "sharit_pointer_style.txt"


def _styles(b):
    words = b._answered(REQUEST, ANSWER, [], "the pointer styles")
    return dict(w.split("=", 1) for w in words if "=" in w)


def test_a_pointer_over_a_control_in_no_window_gets_no_style_and_the_app_lives(b):
    """The control's, the puck's, the swatch's and the tile's answers in no window: nil, not
    UIKit's raise; the app still answers after."""
    got = _styles(b)
    for name in ("control", "puck", "swatch", "tile"):
        assert got.get(name) == "nil", "%s in no window: %r (all: %r)" % (name, got.get(name), got)
    assert _styles(b) == got, "a second ask answers differently"


def test_a_pointer_over_a_control_in_a_window_still_gets_its_style(b):
    """A control in the key window keeps its highlight: the guard only stops the windowless."""
    got = _styles(b)
    assert got.get("windowed") == "style", "a control in the key window: %r" % got
