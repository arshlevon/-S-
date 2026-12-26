# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, the user's rule 25 of notes/ux-1221-toolbar) The puck's two styles.

- Controller, the default: the puck with the on-screen stick, L1 and L2 over it.
- Slim: the puck alone (Shift, Ctrl, Alt, the Quick Menu, its handle). No stick, L1 or L2, and no
  room kept for them: the puck's group is its circle.
- While a move, rotate or scale runs, Slim shows the axis puck (X, Y, Z, Frame) over the puck,
  and only then.

The choice is `preferences.view.touch_puck_style`, a row "Puck Style" (Controller | Slim) right
under "Puck" in the 3D view's Gizmos popover, greyed while the puck is off. Kept with the
preferences: their save on going to the background keeps it, as the Puck option's
(`test_puck_option`: not by saving and relaunching here, the bench's copies are shared)."""

import time

import test_puck_option as po
import test_puck_stick as ps
import test_visibility_rows as vr

STYLE = "result = bpy.context.preferences.view.touch_puck_style"


def _set(b, style):
    b.py("bpy.context.preferences.view.touch_puck_style = %r" % style)
    b.wait_until(lambda: b.py(STYLE) == style, what="the style %s" % style)
    time.sleep(0.8)


def _labels(b):
    return {v.text for v in b.find(cls="UILabel") if v.text in ("L1", "L2")
            and v.get("vis", [0, 0, 0, 0])[2] > 0}


def _circle(r):
    return abs(r[2] - r[3]) < 1.0


def _back(b):
    b.py("bpy.context.preferences.view.touch_puck_style = 'CONTROLLER'\n"
         "bpy.context.preferences.view.show_touch_puck = True\n"
         "bpy.context.preferences.is_dirty = False")
    ps._done(b)


def test_the_default_is_the_controller_puck(b):
    try:
        b.reset()
        assert b.py(STYLE) == "CONTROLLER", b.py(STYLE)
        c = ps._shown(b)
        assert c["shown"] and "stick" in c and "l1" in c and "l2" in c, c
        assert _labels(b) == {"L1", "L2"}, _labels(b)
        assert not _circle(c["group"]), ("the Controller's group is only its circle", c["group"])
    finally:
        _back(b)


def test_slim_is_the_puck_alone_and_controller_brings_the_stick_back(b):
    try:
        b.reset()
        controller = ps._shown(b)
        _set(b, "SLIM")
        c = ps._controls(b)
        assert not c["shown"] and "stick" not in c and "l1" not in c, \
            ("the stick, L1 or L2 still over the Slim puck", c)
        assert not _labels(b), "L1 / L2 in the window: %r" % _labels(b)
        assert _circle(c["group"]), ("the Slim puck's group is not its circle", c["group"])
        assert c["group"][3] < controller["group"][3] - 40.0, \
            ("room is kept where the stick was", c["group"], controller["group"])
        assert not ps._overlap(c['group'], c['undo']), ('over Undo', c['group'], c['undo'])
        # Where it was: its circle didn't move.
        assert abs(c["puck"][0] - controller["puck"][0]) < 1.0 and \
            abs(c["puck"][1] - controller["puck"][1]) < 1.0, (c["puck"], controller["puck"])
        _set(b, "CONTROLLER")
        c = ps._controls(b)
        assert c["shown"] and "stick" in c, c
        assert _labels(b) == {"L1", "L2"}, _labels(b)
    finally:
        _back(b)


def _style_control(b):
    """The open popover's Puck Style control (the two choices side by side)."""
    found = [v for v in b.find(text="Puck Style", cls="SKSegmentedControl") if v.reachable]
    assert found, "the two choices aren't side by side: %r" % b.find(text="Puck Style")
    return found[0]


def test_the_puck_style_row_is_under_puck_greyed_while_it_is_off_and_kept(b):
    try:
        b.reset()
        b.py("bpy.context.preferences.is_dirty = False")
        puck = po._puck_row(b)
        style = _style_control(b)
        undo = [v for v in b.find(text="Undo and Redo") if v.get("ctl") and v.reachable][0]
        assert puck.frame[1] < style.frame[1] < undo.frame[1], \
            ("Puck Style is not right under Puck", puck, style, undo)
        assert style.frame[3] >= 44.0, ("under 44 pt", style)
        assert not vr._dimmed(style), ("greyed with the puck on", style)
        # Slim is the right one of the two.
        x, y, w, h = style.frame
        b.tap((x + w * 0.75, y + h / 2.0), settle=0.6)
        b.wait_until(lambda: b.py(STYLE) == "SLIM", timeout=5.0, what="Slim picked by its row")
        assert b.py("result = bpy.context.preferences.is_dirty"), \
            "the choice is not marked for the preferences' save"
        # Puck off, in the same popover: the row greys at once.
        b.tap(_open_puck_row(b), settle=0.6)
        b.wait_until(lambda: b.py(po.PREF) is False, timeout=5.0, what="the puck off")
        b.wait_until(lambda: vr._dimmed(_style_control(b)), timeout=5.0,
                     what="Puck Style greyed with the puck off")
        # Greyed, not dead: as Blender's `active = False`, a tap still chooses.
        x, y, w, h = _style_control(b).frame
        b.tap((x + w * 0.25, y + h / 2.0), settle=0.6)
        b.wait_until(lambda: b.py(STYLE) == "CONTROLLER", timeout=5.0,
                     what="Controller picked on the greyed row")
        po._close(b)
    finally:
        _back(b)


def _open_puck_row(b):
    """The Puck switch in the popover that is open now."""
    return [v for v in b.find(text="Puck") if v.get("ctl") and v.reachable][0]


def test_slim_shows_the_axis_puck_while_a_move_runs_and_only_then(b):
    try:
        b.reset()
        ps._shown(b)
        _set(b, "SLIM")
        b.pointer("move", b.view3d_point(0.5, 0.5))
        b.key("g")
        b.wait_until(lambda: ps._controls(b).get("axis"), timeout=5.0,
                     what="the axis puck over the Slim puck during G")
        c = ps._controls(b)
        for k in ("X", "Y", "Z", "Frame"):
            assert k in c, ("no %s on the axis puck" % k, c)
        assert not _labels(b), "L1 / L2 show with the axis puck: %r" % _labels(b)
        b.key("ESC")
        b.wait_until(lambda: not ps._controls(b).get("shown"), timeout=5.0,
                     what="nothing over the Slim puck after the move")
        assert _circle(ps._controls(b)["group"]), ps._controls(b)["group"]
    finally:
        _back(b)


def test_a_hardware_controller_lights_the_slim_pucks_keys(b):
    """As in the Controller style (`test_puck_mirror`): the D-pad up is the puck's Shift."""
    try:
        b.reset()
        ps._shown(b)
        _set(b, "SLIM")
        b.gamepad()
        b.wait_until(lambda: not ps._controls(b)["lit"], timeout=5.0, what="nothing lit at first")
        b.gamepad(buttons=("up",), release=False)
        b.wait_until(lambda: ps._controls(b)["lit"] == {"Shift"}, timeout=5.0,
                     what="Shift lit on the Slim puck")
        b.gamepad(release=False)
        b.wait_until(lambda: not ps._controls(b)["lit"], timeout=5.0, what="Shift out")
    finally:
        b.gamepad_off()
        _back(b)


def test_near_the_top_the_slim_puck_comes_back_after_a_move(b):
    """The axis puck needs room above: near the screen's top the puck gives way while the move
    runs, and is back where it was when it ends."""
    try:
        b.reset()
        ps._shown(b)
        _set(b, "SLIM")
        ps._controls(b, "at:700 230")
        time.sleep(0.8)
        before = ps._controls(b)["puck"]
        b.pointer("move", b.view3d_point(0.3, 0.6))
        b.key("g")
        b.wait_until(lambda: ps._controls(b).get("axis"), timeout=5.0, what="the axis puck")
        during = ps._controls(b)["puck"]
        assert during[1] > before[1] + 5.0, ("the test's place leaves room: it proves nothing",
                                             before, during)
        b.key("ESC")
        b.wait_until(lambda: not ps._controls(b).get("shown"), timeout=5.0, what="the move over")
        after = ps._controls(b)["puck"]
        assert abs(after[0] - before[0]) < 1.0 and abs(after[1] - before[1]) < 1.0, \
            ("the puck didn't come back", before, after)
    finally:
        ps._request(b, "restore")
        _back(b)
