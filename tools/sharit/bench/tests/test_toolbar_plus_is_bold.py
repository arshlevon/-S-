# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24) The toolbar's Add-ons plus is as bold as the N above it. The user: "It's
very thin and hard to see. So I want it thick and bold". Its strokes are measured in the picture
of the screen, beside the N's stem, unlit and lit."""

import workspace_steps as steps


def _runs(b, picture, view):
    """The widths (points) of the glyph's strokes in each row of pixels of `view`, from the top."""
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    x, y, w, h = [int(round(v * scale)) for v in view.frame]
    inset = int(3 * scale)
    ground = b.picture_rgb(picture, x + inset, y + h // 2)

    def far(px, py):
        return max(abs(p - q) for p, q in zip(b.picture_rgb(picture, px, py), ground))

    peak = max(far(px, py) for py in range(y + inset, y + h - inset, 2)
               for px in range(x + inset, x + w - inset, 2))
    assert peak > 40, "no glyph on %r: %d" % (view, peak)
    out = []
    for py in range(y + inset, y + h - inset):
        runs, start = [], None
        for px in range(x + inset, x + w - inset):
            on = far(px, py) > peak / 2.0
            if on and start is None:
                start = px
            elif not on and start is not None:
                runs.append((px - start) / scale)
                start = None
        if runs:
            out.append(runs)
    return out


def _strokes(b, name):
    """(the N's stem, the plus's upright stroke, the N's and the plus's heights), in points."""
    picture = b.picture(name)
    n = _runs(b, picture, steps.pane_icon(b, steps.NPANEL))
    plus = _runs(b, picture, steps.pane_icon(b, steps.ADDONS))
    stem = n[-len(n) // 5][0]  # (Near its foot, where the diagonal is clear of the left stem.)
    upright = plus[len(plus) // 5][0]
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    return stem, upright, len(n) / scale, len(plus) / scale


def test_the_add_ons_plus_is_as_bold_as_the_n(b):
    b.reset()
    stem, upright, tall, height = _strokes(b, "strip_unlit")
    print("N stem %.1f, plus stroke %.1f, plus height %.1f pt" % (stem, upright, height))
    assert upright >= 0.9 * stem, "the plus's stroke is %.1f pt, the N's %.1f" % (upright, stem)
    assert height >= tall, "the plus is %.1f pt tall, the N %.1f" % (height, tall)
    try:
        steps.open_pane(b, steps.ADDONS)
        b.wait_until(lambda: steps.pane_lit(b, steps.ADDONS), timeout=4.0, what="the plus lit")
        picture = b.picture("strip_lit")
        plus = _runs(b, picture, steps.pane_icon(b, steps.ADDONS))
        lit = plus[len(plus) // 5][0]
        assert abs(lit - upright) <= 0.6, "lit, its stroke is %.1f pt, unlit %.1f" % (lit, upright)
    finally:
        steps.close_pane(b, steps.ADDONS)
