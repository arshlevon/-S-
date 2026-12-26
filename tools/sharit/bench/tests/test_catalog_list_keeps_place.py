# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, rule 24b of notes/ux-1221-toolbar) Opening or closing a catalog in the
Asset Browser's catalog list keeps its row where it is.

The user, on the iPad: "it doesn't save my place visually in the list. It jumps and moves its
location ... I should open the folder and ... the things underneath should unfold down and
everything should be pushed down, but ... whatever I'm like opening, that shouldn't move".

The drawer's list (the dock's Asset Library pane, whose list this was, is gone: rule 41, 12-24).
Essentials' catalogs, Brushes open, longer than the list. A catalog at the list's start, one in the
middle and the last one are each opened and closed twice by their arrow, the list scrolled by a
finger first. The row's place on screen holds to a point; only a row so low that no child would
show may move up as it opens, just enough for the first ones."""

import test_asset_browser_bar as bar
import test_asset_catalogs as cat

ROW = 44.0  # A row's height.


def _list(b):
    return b.one(text="Catalogs", cls="UITableView")


def _arrows(b, verb):
    """The rows on screen with an arrow that does `verb`, top to bottom: (name, the arrow)."""
    rows = [v for v in b.find(cls="UILabel", inside=_list(b)) if v.text and v.reachable]
    out = []
    for v in b.find(cls="UIButton", inside=_list(b)):
        name = [r.text for r in rows if abs(r.center[1] - v.center[1]) < 10.0]
        if v.text == verb and v.reachable and v.shown_fully and name:
            out.append((name[0], v))
    return sorted(out, key=lambda x: x[1].frame[1])


def _tap(b, name, verb):
    """The arrow of `name` tapped: where its row was and is, down the screen."""
    arrow = dict(_arrows(b, verb)).get(name)
    assert arrow, "%s: no arrow in reach to %s it" % (name, verb.lower())
    before = _row(b, name)
    b.tap(arrow, settle=0.9)
    return before, _row(b, name)


def _row(b, name):
    label = [v for v in b.find(cls="UILabel", inside=_list(b), shown=False) if v.text == name]
    assert label, "%s is gone from the list" % name
    return label[0].center[1]


def _start(b):
    """The drawer's list with Essentials' catalogs, Brushes open."""
    bar._open(b)
    b.py(cat.ASSETS + "_s.params.asset_library_reference = 'ESSENTIALS'")
    b.wait_until(lambda: "Brushes" in dict(_arrows(b, "Expand")) or
                 "Brushes" in dict(_arrows(b, "Collapse")), timeout=10.0, what="Brushes' row")
    if "Brushes" in dict(_arrows(b, "Expand")):
        _tap(b, "Brushes", "Expand")


def _scroll(b, up):
    x, y, w, h = _list(b).frame
    b.drag((x + w * 0.4, y + h * 0.75), (x + w * 0.4, y + h * 0.75 - min(up, h * 0.6)), settle=1.2)


def _foot(b):
    x, y, w, h = _list(b).frame
    return y + h


def _opened_and_closed_twice(b, name):
    """The row's moves of more than a point; its first child in sight each time it is open."""
    wrong = []
    for verb in ("Expand", "Collapse", "Expand", "Collapse"):
        room = _foot(b) - _row(b, name) - ROW / 2.0
        before, after = _tap(b, name, verb)
        print("ROW", name, verb, "room under it %.0f" % room, "from %.1f to %.1f" % (before, after))
        # (No room for a child: up by its first two at the most.)
        up = 2.0 * ROW if verb == "Expand" and room < ROW else 0.0
        if not -1.0 <= before - after <= up + 1.0:
            wrong.append("%s: from %.1f to %.1f" % (verb, before, after))
        if verb == "Expand" and _foot(b) - after - ROW / 2.0 < ROW - 1.0:
            wrong.append("opened, no child of it is in sight")
    assert not wrong, "%s: %s" % (name, "; ".join(wrong))


def test_a_row_stays_put_when_it_opens_and_closes(b):
    """In the middle of the list."""
    try:
        _start(b)
        _scroll(b, 100.0)
        closed = [n for n, v in _arrows(b, "Expand") if v.center[1] < _foot(b) - 1.5 * ROW]
        assert closed, "no closed catalog on screen: %r" % _arrows(b, "Expand")
        _opened_and_closed_twice(b, closed[-1])
    finally:
        b.reset()


def test_a_row_at_the_lists_start_stays_put(b):
    try:
        _start(b)
        _tap(b, "Brushes", "Collapse")
        _opened_and_closed_twice(b, _arrows(b, "Expand")[0][0])
    finally:
        b.reset()


def test_the_last_row_stays_put_or_moves_up_just_enough_for_its_children(b):
    try:
        _start(b)
        for _ in range(8):
            _scroll(b, 400.0)
        _opened_and_closed_twice(b, _arrows(b, "Expand")[-1][0])
    finally:
        b.reset()


def test_the_lowest_row_shows_a_child_wherever_the_list_stands(b):
    """-=S=- (usd, 12-24, A74) At six places of the list, a little scroll between them."""
    wrong, low = [], 0
    try:
        _start(b)
        for _ in range(6):
            closed = _arrows(b, "Expand")
            if closed:
                name = closed[-1][0]
                low += _foot(b) - _row(b, name) - ROW / 2.0 < ROW
                try:
                    _opened_and_closed_twice(b, name)
                except AssertionError as err:
                    wrong.append(str(err))
            _scroll(b, 31.0)
        assert not wrong, "; ".join(wrong)
        assert low, "no row was low enough to try it"
    finally:
        b.reset()


def test_the_room_under_a_closed_catalog_goes_as_the_list_is_scrolled(b):
    """-=S=- (usd, 12-24, A74) The last catalog closed with the list at its end keeps its row's
    place, with empty room under the list; scrolled, the list ends where it did before."""
    def to_the_end():
        for _ in range(6):
            _scroll(b, 400.0)

    try:
        _start(b)
        to_the_end()
        name = _arrows(b, "Expand")[-1][0]
        end = _row(b, name)
        _tap(b, name, "Expand")
        to_the_end()
        before, after = _tap(b, name, "Collapse")
        assert abs(after - before) <= 1.0, "closed: from %.1f to %.1f" % (before, after)
        assert after < end - 20.0, "the list was not past its end: %.1f, %.1f" % (after, end)
        x, y, w, h = _list(b).frame
        b.drag((x + w * 0.4, y + h * 0.3), (x + w * 0.4, y + h * 0.8), settle=1.2)
        to_the_end()
        assert abs(_row(b, name) - end) <= 1.0, "%.1f, was %.1f" % (_row(b, name), end)
    finally:
        b.reset()
