# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-23, tester report T1) Keyboard shortcuts go on working after a click off (a
tester: "with a mesh selected Z works; after a click off, Z does nothing until the mesh is
selected again; X the same").

Each round presses a key on a hardware keyboard (Z, the shading pie; X, Delete), closes what it
opened by a tap or a mouse click outside it, and presses the next one. Also the other reading of
the report: a click on empty space that deselects the mesh, with nothing open.

Two things are asked after each click off:
- the next key opens its pie or menu again;
- the keyboard is Blender's: the key window is one of Blender's and its first responder is
  Blender's view. The bench needs this said apart. Its keys (`GHOST_iosBenchKey`) go to Blender's
  active window even when no view holds the keyboard, which UIKit's own presses need not do, so a
  keyboard nobody holds would not show in the first check."""

import time

import sculpt_steps as s
import test_core as core
import test_mouse_buttons as mb
import workspace_steps as ws

# (key window's class, its first responder's class or None, Blender's own word on the keys)
HOLDER = r"""
_objc.object_getClassName.restype = ctypes.c_char_p
_objc.object_getClassName.argtypes = [ctypes.c_void_p]
_name = lambda o: _objc.object_getClassName(o).decode() if o else None
_set = _msg(_msg(_app, b'connectedScenes'), b'allObjects')
result = [None, None]
for _i in range(_msg(_set, b'count', restype=ctypes.c_ulong)):
    _ws = _msg(_msg(_set, b'objectAtIndex:', _i, argtypes=(ctypes.c_ulong,)), b'windows')
    for _j in range(_msg(_ws, b'count', restype=ctypes.c_ulong)):
        _w = _msg(_ws, b'objectAtIndex:', _j, argtypes=(ctypes.c_ulong,))
        if _msg(_w, b'isKeyWindow', restype=ctypes.c_bool):
            result = [_name(_w), _name(_msg(_w, b'firstResponder'))]
"""
ALERT = "UIAlertController"
MODAL = "result = [o.bl_idname for o in bpy.context.window.modal_operators]"


def _holder(b):
    return b.py(b._OBJC + HOLDER)


def _open(b):
    """What a key opened: a system alert (X's question in Touch), the kit's pie, rows or popover
    (Touch), or Blender's own popup."""
    if _holder(b)[1] == "UIAlertController":
        return ALERT
    for cls in ("SKPieMenu", ws.MENU_ROW, "SKPopoverContainer"):
        if b.find(cls=cls):
            return cls
    if any(not blk.get("area") for blk in b.blender_ui()):
        return "Blender's popup"
    return None


def _click(b, at, mouse):
    if mouse:
        b.mouse_click(at, settle=0.8)
    else:
        b.tap(at, settle=0.8)


def _rounds(b, style, mouse):
    view = mb._setup(b, style)
    x0, y0, x1, y1 = view["cube"]
    b.tap(((x0 + x1) / 2.0, (y0 + y1) / 2.0), settle=0.5)
    outside, _ = mb._corner_outside(view, margin=140.0)
    first = _holder(b)
    said = ["start: %r" % (first,)]
    bad = []
    for n, key in enumerate(("z", "z", "x", "z", "x")):
        b.key(key, settle=0.8)
        opened = _open(b)
        during = _holder(b)
        if opened is None:
            bad.append("press %d, %s, opened nothing" % (n + 1, key.upper()))
            said.append("%s: nothing opened, %r" % (key, during))
            continue
        _click(b, outside, mouse)
        after = _holder(b)
        left = _open(b)
        said.append("%s: %s, holder %r; after the click off %r, open %r, modal %r" % (
            key, opened, during, after, left, b.py(MODAL)))
        if left == ALERT:
            # (On the Mac UIKit shows the sheet outside the app's views, out of a bench tap's
            # reach. `dialog:cancel` is the app's own answer to a tap outside it, the one its
            # popover's dismissal gives, `answer_from_uikit(false)`.)
            assert core._header_step(b, "dialog:cancel") == "pressed"
            time.sleep(1.0)
            after, left = _holder(b), _open(b)
            said.append("   the sheet dismissed: holder %r, open %r" % (after, left))
        if left:
            bad.append("press %d, %s: a click off left %s open" % (n + 1, key.upper(), left))
            b.key("ESC", settle=0.4)
        if after != first:
            bad.append("press %d, %s: after the click off the keyboard is %r, not %r" % (
                n + 1, key.upper(), after, first))
    for line in said:
        print("KEYS", line)
    assert first[1], "no view holds the keyboard before any key: %r" % (first,)
    assert not bad, "; ".join(bad)


def test_keys_work_after_a_finger_taps_off_in_touch(b):
    _rounds(b, s.TOUCH, mouse=False)


def test_keys_work_after_a_mouse_clicks_off_in_touch(b):
    _rounds(b, s.TOUCH, mouse=True)


def test_keys_work_after_a_finger_taps_off_in_desktop(b):
    _rounds(b, "CLASSIC", mouse=False)


def test_keys_work_after_a_mouse_clicks_off_in_desktop(b):
    _rounds(b, "CLASSIC", mouse=True)


def _after_deselecting(b, style):
    view = mb._setup(b, style)
    empty, _ = mb._corner_outside(view, margin=140.0)
    for mouse in (False, True):
        b.py(mb.SELECT_CUBE)
        first = _holder(b)
        _click(b, empty, mouse)
        after = _holder(b)
        b.key("z", settle=0.8)
        opened = _open(b)
        b.key("ESC", settle=0.6)
        who = "a mouse click" if mouse else "a finger's tap"
        print("KEYS deselect by", who, "before", first, "after", after, "Z opened", opened)
        assert after[1], "after %s on empty space no view holds the keyboard: %r" % (who, after)
        assert opened, "after %s on empty space Z opened nothing" % who


def test_z_works_after_a_click_on_empty_space_in_touch(b):
    _after_deselecting(b, s.TOUCH)


def test_z_works_after_a_click_on_empty_space_in_desktop(b):
    _after_deselecting(b, "CLASSIC")
