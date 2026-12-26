# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The Apple Pencil's battery on the top row's mode button (1.06 C6, sculpt 12-20; the
user: the pencil icon green, shorter along its length as the battery goes, yellow, red near 25 %,
then black, with a warning before it dies).

The level comes from Bluetooth on the iPad (`GHOST_PencilBatteryIOS.mm`). The Mac has no Pencil,
so the tests give a made-up level (`bench.pencil_battery`) and read what the gauge shows
(`sharit_pencil_gauge.mm`):
- Pencil mode: the glyph is the gauge (the button's own glyph goes); Touch mode: a small pencil
  at the hand's lower right, the hand stays.
- The fill is the level's share of the pencil's length: green above 50 %, yellow 50 to 25, red
  below 25; at 10 % and under no fill, the outline in the label color.
- Unknown: nothing shown, the button as before.
- The VoiceOver value adds "Apple Pencil battery N percent".
- A warning once at 10 % and once at 5 %, not again until charged above."""

import time


def _start(b, how):
    """Touch style, no level known, the mode `how` ("PENCIL" or "FINGERS")."""
    b.reset("TOUCH")
    b.pencil_battery("unknown")
    b.work_with(how)
    time.sleep(1.2)  # (The top row follows the setting on its next refresh.)


def _end(b):
    b.pencil_battery("off")
    b.work_with("FINGERS")


def _gauge_test(level, color):
    def test(b):
        _start(b, "PENCIL")
        try:
            g = b.pencil_battery(level)
        finally:
            _end(b)
        assert g["shown"] == 1 and g["small"] == 0, "in Pencil mode the glyph is the gauge: %r" % g
        assert g["symbol"] == "-", "the button's own glyph still shows under the gauge: %r" % g
        assert g["color"] == color, "at %d%% the gauge is %s, not %s" % (level, g["color"], color)
        want = 0.0 if color == "outline" else level / 100.0
        assert abs(g["fraction"] - want) < 0.011, "at %d%% the fill is %.2f of the pencil" % (
            level, g["fraction"])
        assert g["value"] == "Apple Pencil, Apple Pencil battery %d percent" % level, g["value"]
    test.__doc__ = "At %d%%, Pencil mode: the glyph's fill is %s." % (level, color)
    return test


for _level, _color in ((100, "green"), (60, "green"), (40, "yellow"), (20, "red"),
                       (8, "outline")):
    globals()["test_pencil_battery_gauge_at_%d" % _level] = _gauge_test(_level, _color)


def test_pencil_battery_unknown_shows_nothing(b):
    _start(b, "PENCIL")
    try:
        b.pencil_battery(60)
        g = b.pencil_battery("unknown")
    finally:
        _end(b)
    assert g["shown"] == 0, "no level known, but a gauge shows: %r" % g
    assert g["symbol"] == "applepencil", "the button's glyph is not back: %r" % g
    assert g["value"] == "Apple Pencil", g["value"]


def test_pencil_battery_touch_mode_small_gauge_beside_the_hand(b):
    _start(b, "FINGERS")
    try:
        g = b.pencil_battery(40)
    finally:
        _end(b)
    assert g["shown"] == 1 and g["small"] == 1, "Touch mode shows no small gauge: %r" % g
    assert g["symbol"] == "hand.point.down", "the hand went: %r" % g
    assert g["color"] == "yellow" and abs(g["fraction"] - 0.40) < 0.011, g
    assert g["value"] == "Fingers, Apple Pencil battery 40 percent", g["value"]


def test_pencil_battery_warns_once_at_10_and_once_at_5(b):
    _start(b, "FINGERS")
    try:
        n = b.pencil_battery(30)["banners"]
        given = []
        for level in (12, 10, 9, 7, 5, 4, 3):
            g = b.pencil_battery(level)
            if g["banners"] != n:
                given.append((level, g["banners"] - n, g["last"]))
                n = g["banners"]
        # Charged above both, then down again: the 10 % one comes once more.
        b.pencil_battery(40)
        before = b.pencil_battery(11)["banners"]
        again = b.pencil_battery(10)["banners"] - before
    finally:
        _end(b)
    assert given == [(10, 1, "Apple Pencil battery 10%"), (5, 1, "Apple Pencil battery 5%")], (
        "the warnings came at %r" % (given,))
    assert again == 1, "after a charge, %d warnings at 10%%" % again
