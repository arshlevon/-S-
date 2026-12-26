# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-25, A90) A text field that was only tapped writes nothing when it closes.

A field of one line shows line breaks as spaces. Until now it wrote what it showed whenever its
typing ended, changed or not: a tap in it and a tap elsewhere made one line of three (a Comment
node's text in the Sidebar, measured 12-25), and any name got an undo step for nothing.

Typing in such a field would still join the lines, so a field whose stored text holds a line break
is closed: dimmed, no keyboard on a tap, and VoiceOver says why (the master's decision, 12-25; a
row with a box of several lines comes after 1.06). With a text of one line it works as before: the
text strip (Strip tab) and the String node (Sidebar), where Blender has a box of several lines."""

import time

import test_comment_node_text as comment
import test_drawer_sidebars_anim as sidebar
import test_keys_after_a_click_off as keys
import test_modifiers as tm
import test_node_row_tap as row
import test_node_walk as walk
import test_property_fields as fields
import test_text_fields as text
import test_typing_gives_the_keyboard_back as native
import workspace_steps as steps

STEPS = "import _sharit_frame\nn, i = _sharit_frame.undo_steps()\nresult = n[:i + 1]"
NAME = "result = bpy.context.object.modifiers[0].name"
NAMED = ("bpy.context.object.modifiers.new('', 'BEVEL').name = %r\n"
         "bpy.ops.ed.undo_push(message='A modifier')\nresult = None")
STRING = "sharit_str"


THREE = "One\nTwo\nThree"
HINT = """
_h = _msg(ctypes.c_void_p(%s), b'accessibilityHint')
result = _msg(_h, b'UTF8String', restype=ctypes.c_char_p).decode() if _h else None
"""
STRIP = """
sc = bpy.context.scene
for w in bpy.data.workspaces:
    w.sequencer_scene = sc
ed = sc.sequence_editor_create()
s = ed.strips.new_effect(name='T', type='TEXT', channel=2, frame_start=1, length=100)
s.text = %r
ed.active_strip = s
s.select = True
bpy.ops.ed.undo_push(message='A text strip')
result = None
"""
STRIP_TEXT = "result = bpy.context.scene.sequence_editor.strips['T'].text"
NODE = comment.AREA + """
_t = _a.spaces.active.edit_tree
_n = _t.nodes.new('FunctionNodeInputString')
_n.string = %r
_n.location = (200.0, 120.0)
for _o in _t.nodes:
    _o.select = False
bpy.ops.ed.undo_push(message='A String node')
_a.tag_redraw()
result = None
"""
NODE_TEXT = comment.AREA + ("result = [n.string for n in _a.spaces.active.edit_tree.nodes "
                            "if n.bl_idname == 'FunctionNodeInputString'][0]")


def _modifier(b, name):
    b.reset()
    b.py(NAMED % name)
    tm.open_modifiers_tab(b)
    return tm.need(b, text="Modifier Name", cls="SKTextField")


def _string(b, value):
    panel = fields._custom_properties(b)
    b.py("bpy.context.object[%r] = %r\nbpy.context.object.update_tag()\n"
         "bpy.ops.ed.undo_push(message='A string')\n"
         "for _a in bpy.context.screen.areas: _a.tag_redraw()\nresult = None" % (STRING, value))
    time.sleep(0.8)
    return b.scroll_to(panel, text=STRING, cls="SKTextField")


def _tap_and_leave(b, field, read, value):
    before = b.py(STEPS)
    b.tap(field, settle=0.6)
    assert text._entry(b) is not None, "the tap did not open the field for typing"
    b.tap(b.view3d_point(0.3, 0.75), settle=0.8)
    b.wait_until(lambda: text._entry(b) is None, timeout=4.0, what="the end of the typing")
    time.sleep(0.6)
    assert b.py(read) == value, "a mere tap made %r of %r" % (b.py(read), value)
    # (The tap elsewhere is on the 3D view: it may select or deselect, a step of its own.)
    made = [s for s in b.py(STEPS)[len(before):] if "elect" not in s]
    assert not made, "undo steps for nothing changed: %r" % (made,)


def test_a_modifiers_name_only_tapped(b):
    _tap_and_leave(b, _modifier(b, "Bevel"), NAME, "Bevel")


def _closed(b, field, read, value):
    """The field shows its text, dimmed; a tap opens no keyboard and writes nothing."""
    before = b.py(STEPS)
    inner = b.one(cls="SKKitTextField", inside=field)
    assert inner.get("t") == value.replace("\n", " "), "the field shows %r" % (inner.get("t"),)
    assert field.get("en") == 0, "the field of a text of several lines is open"
    hint = b.py(b._OBJC + HINT % inner.get("a"))
    assert "cannot be edited here" in (hint or ""), "VoiceOver's hint is %r" % (hint,)
    b.tap(field, settle=0.8)
    assert text._entry(b) is None, "the tap opened the field for typing"
    assert keys._holder(b) == native.BLENDERS, "the keyboard went to %r" % (keys._holder(b),)
    assert b.py(read) == value, "a tap made %r of %r" % (b.py(read), value)
    assert b.py(STEPS) == before, "undo steps for a tap: %r" % (b.py(STEPS)[len(before):],)


def _typed(b, field, read):
    """With one line the field is open: a word typed in it is written."""
    assert field.get("en") is None, "the field of a text of one line is closed"
    b.tap(field, settle=0.6)
    b.key("A", cmd=True)
    assert not any(b.type_keys("abc")), "Blender took letters meant for the field"
    b.key("RETURN", settle=0.8)
    b.wait_until(lambda: b.py(read) == "abc", timeout=4.0, what="the text abc")


def test_a_modifiers_name_with_a_line_break_is_closed(b):
    _closed(b, _modifier(b, "One\nTwo"), NAME, "One\nTwo")


def test_a_string_with_line_breaks_is_closed_and_opens_again_with_one_line(b):
    _closed(b, _string(b, THREE), fields.VALUE % STRING, THREE)
    b.py("bpy.context.object[%r] = 'hello'\nbpy.context.object.update_tag()\n"
         "for _a in bpy.context.screen.areas: _a.tag_redraw()\nresult = None" % STRING)
    time.sleep(0.8)
    _typed(b, tm.need(b, text=STRING, cls="SKTextField"), fields.VALUE % STRING)


def test_a_string_that_gets_line_breaks_while_its_field_is_open_keeps_them(b):
    field = _string(b, "hello")
    b.tap(field, settle=0.6)
    b.key("A", cmd=True)
    b.type_keys("abc")
    b.py("bpy.context.object[%r] = %r\nbpy.context.object.update_tag()\n"
         "for _a in bpy.context.screen.areas: _a.tag_redraw()\nresult = None" % (STRING, THREE))
    b.key("RETURN", settle=0.8)
    b.wait_until(lambda: text._entry(b) is None, timeout=4.0, what="the end of the typing")
    time.sleep(0.6)
    got = b.py(fields.VALUE % STRING)
    assert got == THREE, "the word typed in one line was written over three: %r" % (got,)


def _strip(b, value):
    b.reset()
    b.py(STRIP % value)
    steps.switch_workspace(b, "Layout")
    if not b.dock_tabs():
        b.tap(b.one(text="Properties", cls="SKToggleButton"))
    b.tap(b.wait_for(text="Strip", cls="SKTabButton"), settle=1.0)
    return [v for v in b.find(cls="SKTextField") if (v.get("id") or "").endswith("].text")][0]


def _node(b, value):
    walk._open(b, row.WITH_MATH)
    b.py(NODE % value)
    time.sleep(1.0)
    b.tap(walk._item(b, "Node String")["center"], settle=0.8)
    popover = sidebar._open(b, "NODE_EDITOR")
    return b.scroll_to(popover, text="String", cls="SKTextField", inside=popover)


def test_a_text_strip_of_three_lines_is_closed(b):
    try:
        _closed(b, _strip(b, THREE), STRIP_TEXT, THREE)
    finally:
        b.reset()


def test_a_text_strip_of_one_line_is_typed_in(b):
    try:
        _typed(b, _strip(b, "One"), STRIP_TEXT)
    finally:
        b.reset()


def test_a_string_node_of_three_lines_is_closed(b):
    try:
        _closed(b, _node(b, THREE), NODE_TEXT, THREE)
    finally:
        b.reset()


def test_a_string_node_of_one_line_is_typed_in(b):
    try:
        _typed(b, _node(b, "One"), NODE_TEXT)
    finally:
        b.reset()


def test_a_string_typed_is_still_written_in_one_step(b):
    field = _string(b, "hello")
    before = b.py(STEPS)
    b.tap(field, settle=0.6)
    b.key("A", cmd=True)
    b.type_keys("abc")
    b.key("RETURN", settle=0.8)
    b.wait_until(lambda: b.py(fields.VALUE % STRING) == "abc", timeout=4.0, what="the string abc")
    made = b.py(STEPS)[len(before):]
    assert len(made) == 1, "undo steps for one typed text: %r" % (made,)


def test_a_modifiers_name_typed_then_a_tap_elsewhere_is_written(b):
    field = _modifier(b, "Bevel")
    b.tap(field, settle=0.6)
    b.key("A", cmd=True)
    b.type_keys("Edge")
    b.tap(b.view3d_point(0.3, 0.75), settle=0.8)
    b.wait_until(lambda: b.py(NAME) == "Edge", timeout=4.0, what="the modifier named Edge")


def test_a_modifiers_name_emptied_with_its_clear_button_is_written(b):
    """Blender gives a modifier with no name one of its own; "Edge" must be gone."""
    field = _modifier(b, "Edge")
    b.tap(field, settle=0.6)
    box = tm.need(b, text="Modifier Name", cls="SKTextField")
    b.tap(b.one(cls="_UITextFieldClearButton", inside=box), settle=0.5)
    assert not b.one(cls="SKKitTextField", inside=box).get("t"), "the clear button left the name"
    b.key("RETURN", settle=0.8)
    b.wait_until(lambda: b.py(NAME) != "Edge", timeout=4.0, what="the emptied name written")
