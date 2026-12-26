# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-25, A90) A Comment node's text in Touch: the second tap on the node, a double
tap and F2 (Blender's `node.comment_edit`) open the node's native settings with the text ready to
type. Before, Blender's own text box opened unseen in the node: the first letter typed replaced the
whole text and ended the typing, and the letters after it ran as shortcuts (X deletes).

Return confirms and Shift Return makes a new line, as in Blender's text box (the status bar's own
words for it); Esc gives the text back; a tap elsewhere keeps what was typed. One undo step."""

import time

import test_drawer_sidebars_anim as sidebar
import test_keys_after_a_click_off as keys
import test_main_editor_stays as main
import test_node_keys_lifetime as shader
import test_node_row_tap as row
import test_node_walk as walk
import test_rename_native as rename
import test_typing_gives_the_keyboard_back as native

FIELD = "node.comment.text"
AREA = "_a = next(a for a in bpy.context.screen.areas if a.type == 'NODE_EDITOR')\n"
COMMENT = AREA + """
_t = _a.spaces.active.edit_tree
_n = _t.nodes.new('NodeComment')
_n.text = %r
_n.location = (200.0, 120.0)
for _o in _t.nodes:
    _o.select = False
bpy.ops.ed.undo_push(message='A comment')
_a.tag_redraw()
result = None
"""
# A comment alone in the tree, in the middle of what the editor shows (`location` is in units of
# the interface's scale).
ALONE = AREA + """
_t = _a.spaces.active.edit_tree
_t.nodes.clear()
_r = next(r for r in _a.regions if r.type == 'WINDOW')
_x, _y = _r.view2d.region_to_view(_r.width * 0.5, _r.height * 0.5)
_s = bpy.context.preferences.system.ui_scale
_n = _t.nodes.new('NodeComment')
_n.text = 'Hello'
_n.location = (_x / _s, _y / _s)
_n.select = False
bpy.ops.ed.undo_push(message='A comment')
_a.tag_redraw()
result = None
"""
COMPOSITOR = ("_g = bpy.data.node_groups.new('Compositor', 'CompositorNodeTree')\n"
              "bpy.context.scene.compositing_node_group = _g\n"
              "for _a in bpy.context.screen.areas: _a.tag_redraw()\nresult = None\n")
# What holds the keyboard (`_f`), and a string for it.
_FIRST = r"""
_set = _msg(_msg(_app, b'connectedScenes'), b'allObjects')
_f = None
for _i in range(_msg(_set, b'count', restype=ctypes.c_ulong)):
    _ws = _msg(_msg(_set, b'objectAtIndex:', _i, argtypes=(ctypes.c_ulong,)), b'windows')
    for _j in range(_msg(_ws, b'count', restype=ctypes.c_ulong)):
        _w = _msg(_ws, b'objectAtIndex:', _j, argtypes=(ctypes.c_ulong,))
        if _msg(_w, b'isKeyWindow', restype=ctypes.c_bool):
            _f = _msg(_w, b'firstResponder')
_str = lambda s: _msg(_objc.objc_getClass(b'NSString'), b'stringWithUTF8String:', s.encode(),
                      argtypes=(ctypes.c_char_p,))
_post = lambda name, info: _msg(
    _msg(_objc.objc_getClass(b'NSNotificationCenter'), b'defaultCenter'),
    b'postNotificationName:object:userInfo:', _str(name), None, info, restype=None,
    argtypes=(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p))
"""
# Text put in at once, as a paste does it in the end. (Not by Paste itself: on the Mac the app's
# clipboard is the person's own.)
INSERT = _FIRST + """
_msg(_f, b'insertText:', _str(%r), restype=None, argtypes=(ctypes.c_void_p,))
result = None
"""
# How far the box's text is scrolled.
SCROLLED = _FIRST + """
class _Point(ctypes.Structure):
    _fields_ = [('x', ctypes.c_double), ('y', ctypes.c_double)]
result = _msg(_f, b'contentOffset', restype=_Point).y
"""
# The on-screen keyboard's own note of its frame, with the given height (the bench has no such
# keyboard); 0: it hides.
KEYBOARD = _FIRST + """
_w, _h = _sizes()[2:]
_k = %r
if _k:
    _v = _msg(_objc.objc_getClass(b'NSValue'), b'valueWithCGRect:', _Rect(0.0, _h - _k, _w, _k),
              argtypes=(_Rect,))
    _post('UIKeyboardWillChangeFrameNotification',
          _msg(_objc.objc_getClass(b'NSDictionary'), b'dictionaryWithObject:forKey:', _v,
               _str('UIKeyboardFrameEndUserInfoKey'),
               argtypes=(ctypes.c_void_p, ctypes.c_void_p)))
else:
    _post('UIKeyboardWillHideNotification', None)
result = _h - _k
"""
TEXT = AREA + ("result = [n.text for n in _a.spaces.active.edit_tree.nodes "
               "if n.bl_idname == 'NodeComment']")
NODES = AREA + "result = len(_a.spaces.active.edit_tree.nodes)"
STEPS = "import _sharit_frame\nn, i = _sharit_frame.undo_steps()\nresult = n[:i + 1]"


def _comment(b, text="Hello"):
    b.py(COMMENT % text)
    time.sleep(1.0)
    return walk._item(b, "Node Comment")["center"]


def _ready(b, text):
    """The field is up with the keyboard and shows the text, which is as it was in Blender."""
    b.wait_for(ident=FIELD, timeout=6.0)
    b.wait_until(lambda: keys._holder(b)[1] not in (None, native.BLENDERS[1]), timeout=4.0,
                 what="the keyboard in the comment's field")
    shown = b.one(ident=FIELD).get("t")
    assert shown == text, "the field shows %r, not %r" % (shown, text)
    assert b.py(TEXT) == [text], b.py(TEXT)


def _type(b, text, shown):
    took = b.type_keys(text, settle=0.5)
    assert not any(took), "Blender took letters meant for the comment: %r" % (took,)
    got = b.one(ident=FIELD).get("t")
    assert got == shown, "typed %r: the field shows %r, not %r" % (text, got, shown)


def _kept(b, text, nodes, before):
    b.wait_gone(ident=FIELD, timeout=5.0)
    b.wait_until(lambda: b.py(TEXT) == [text], timeout=4.0, what="the comment %r" % text)
    assert b.py(NODES) == nodes, "a node was deleted"
    assert not keys._open(b), "a key opened %r" % (keys._open(b),)
    after = b.py(STEPS)
    assert len(after) - len(before) == 1, "undo steps made: %r" % (after[len(before):],)


def _a_word(b, nodes, end):
    """"abcx" typed after what is there: all of it goes into the comment."""
    before = b.py(STEPS)
    _ready(b, "Hello")
    _type(b, "abcx", "Helloabcx")
    end(b)
    _kept(b, "Helloabcx", nodes, before)


def _return(b):
    b.key("RETURN", settle=0.8)


def _elsewhere(b):
    b.tap(b.view3d_point(0.3, 0.75), settle=0.8)


def test_a_double_tap_then_a_word(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b)
        nodes = b.py(NODES)
        b.tap(spot, settle=0.8)  # (Its selection is an undo step of its own.)
        b.double_tap(spot)
        _a_word(b, nodes, _return)
        b.tap(b.one(text="Undo", cls="SKButton"), settle=0.8)
        b.wait_until(lambda: b.py(TEXT) == ["Hello"], timeout=5.0, what="Undo giving Hello back")
    finally:
        b.reset()


def test_a_double_tap_on_a_comment_not_yet_selected(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b)
        b.double_tap(spot)
        _ready(b, "Hello")
        _type(b, "abcx", "Helloabcx")
        _elsewhere(b)
        b.wait_until(lambda: b.py(TEXT) == ["Helloabcx"], timeout=4.0, what="the word kept")
    finally:
        b.reset()


def test_f2_then_a_word(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b)
        nodes = b.py(NODES)
        b.tap(spot, settle=0.8)
        b.key("F2", settle=0.8)
        _a_word(b, nodes, _elsewhere)
    finally:
        b.reset()


def test_the_second_tap_opens_it_and_nothing_typed_changes_nothing(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b)
        b.tap(spot, settle=1.0)
        assert not b.find(ident=FIELD), "the first tap opened the settings"
        before = b.py(STEPS)
        b.tap(spot, settle=0.8)
        _ready(b, "Hello")
        _return(b)
        b.wait_gone(ident=FIELD, timeout=5.0)
        time.sleep(0.6)
        assert b.py(TEXT) == ["Hello"] and b.py(STEPS) == before, (b.py(TEXT), b.py(STEPS))
    finally:
        b.reset()


def test_esc_gives_the_text_back(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b)
        b.tap(spot, settle=0.8)
        b.tap(spot, settle=0.8)
        _ready(b, "Hello")
        _type(b, "abc", "Helloabc")
        b.key("ESC", settle=0.8)
        assert b.one(ident=FIELD).get("t") == "Hello", b.one(ident=FIELD).get("t")
        assert b.py(TEXT) == ["Hello"], b.py(TEXT)
    finally:
        b.reset()


def test_a_comment_keeps_its_lines(b):
    walk._open(b, row.WITH_MATH)
    try:
        spot = _comment(b, "One\nTwo")
        nodes = b.py(NODES)
        b.tap(spot, settle=0.8)
        before = b.py(STEPS)
        b.tap(spot, settle=0.8)
        _ready(b, "One\nTwo")
        b.key("RETURN", shift=True, settle=0.4)
        _type(b, "abc", "One\nTwo\nabc")
        _return(b)
        _kept(b, "One\nTwo\nabc", nodes, before)
    finally:
        b.reset()


def _alone(b, key):
    """The comment alone in its tree, opened by `key` or a second tap, takes a word."""
    b.py(ALONE)
    time.sleep(1.0)
    spot = walk._item(b, "Node Comment")["center"]
    b.tap(spot, settle=0.8)
    if key:
        b.key(key, settle=0.8)
    else:
        b.tap(spot, settle=0.8)
    _a_word(b, 1, _return)


def test_in_the_drawers_shader_editor(b):
    b.reset()
    try:
        shader._shading(b)
        _alone(b, "F2")
    finally:
        b.reset()


def test_in_compositings_main_area(b):
    try:
        editor, _ = main._workspace(b, "Compositing")
        assert editor == "CompositorNodeTree", editor
        b.py(COMPOSITOR)
        time.sleep(1.0)
        _alone(b, None)
    finally:
        b.reset()


def test_f2_on_another_node_still_renames_it(b):
    walk._open(b, row.WITH_MATH)
    try:
        _comment(b)
        row._active(b, "Vector Math")
        b.key("F2", settle=0.8)
        b.wait_for(ident=rename.FIELD, timeout=6.0)
        assert not b.find(ident=FIELD), "the comment's settings opened for another node"
    finally:
        b.reset()


def _opened(b, text="Hello"):
    spot = _comment(b, text)
    b.tap(spot, settle=0.8)
    b.tap(spot, settle=0.8)
    _ready(b, text)


def test_several_lines_put_in_at_once_and_undo_after_closing(b):
    walk._open(b, row.WITH_MATH)
    try:
        _opened(b)
        nodes, before = b.py(NODES), b.py(STEPS)
        b.py(b._OBJC + INSERT % "\nTwo\n\nFour")
        _return(b)
        _kept(b, "Hello\nTwo\n\nFour", nodes, before)
        b.tap(b.one(text="Undo", cls="SKButton"), settle=0.8)
        b.wait_until(lambda: b.py(TEXT) == ["Hello"], timeout=5.0, what="one Undo giving Hello")
    finally:
        b.reset()


def test_a_long_text_scrolls_inside_the_box(b):
    """Forty lines: the box keeps its size, shows the end where the typing is, and keeps all."""
    text = "\n".join("Line %d" % i for i in range(1, 41))
    walk._open(b, row.WITH_MATH)
    try:
        _opened(b, text)
        nodes, before = b.py(NODES), b.py(STEPS)
        height = b.one(ident=FIELD).frame[3]
        assert height < 200.0, "the box grew to %r points" % height
        assert b.py(b._OBJC + SCROLLED) > height, "the end of the text is not in sight"
        _type(b, "abc", text + "abc")
        _return(b)
        _kept(b, text + "abc", nodes, before)
    finally:
        b.reset()


def test_a_tap_on_another_node_closes_it_and_keeps_the_text(b):
    walk._open(b, row.WITH_MATH)
    try:
        _opened(b)
        nodes, before = b.py(NODES), b.py(STEPS)
        _type(b, "abc", "Helloabc")
        box = b.one(cls="SKPopoverContainer").frame
        spots = [i["center"] for i in b.canvas_items("NODE_EDITOR")
                 if i["label"].startswith("Node ") and i["label"] != "Node Comment"]
        clear = [(x, y) for x, y in spots
                 if not (box[0] <= x <= box[0] + box[2] and box[1] <= y <= box[1] + box[3])]
        assert clear, "the popover covers every other node"
        b.tap(clear[0], settle=0.8)
        _kept(b, "Helloabc", nodes, before)
    finally:
        b.reset()


def test_the_box_is_whole_above_the_on_screen_keyboard(b):
    """The keyboard's note as iPadOS sends it, 400 points high: over the drawer and the node."""
    walk._open(b, row.WITH_MATH)
    try:
        _opened(b)
        top = b.py(b._OBJC + KEYBOARD % 400.0)
        time.sleep(1.0)
        x, y, w, h = b.one(ident=FIELD).frame
        assert y + h <= top, "the box ends at %r, the keyboard starts at %r" % (y + h, top)
        assert b.one(ident=FIELD).visible[3] >= h - 1.0, "part of the box is cut off"
        _type(b, "abc", "Helloabc")
    finally:
        b.py(b._OBJC + KEYBOARD % 0.0)
        b.reset()


def test_the_sidebar_has_no_one_line_field_for_it(b):
    """Its field of one line made one line of a comment of several, by a mere tap in it."""
    three = "One\nTwo\nThree"
    walk._open(b, row.WITH_MATH)
    try:
        b.tap(_comment(b, three), settle=0.8)
        before = b.py(STEPS)
        popover = sidebar._open(b, "NODE_EDITOR")
        mine = [v.get("id") for v in b.find(cls="SKTextField", inside=popover, shown=False)
                if (v.get("id") or "").endswith("[\"Comment\"].text")]
        assert not mine, "the Sidebar still has the comment's text on one line: %r" % (mine,)
        shown = sidebar._texts(b, popover)
        assert not any("One Two Three" in t for t in shown), shown
        assert "Not shown here yet" not in shown, shown
        sidebar._close(b, "NODE_EDITOR")
        time.sleep(0.6)
        assert b.py(TEXT) == [three] and b.py(STEPS) == before, (b.py(TEXT), b.py(STEPS))
    finally:
        b.reset()
