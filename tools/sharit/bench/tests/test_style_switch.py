# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The interface style set by a script switches at once; a person's choice is asked first.

Seen 11-29 (3 times in about 900 switches on the benches, 1 in 7 after reading Blender's own
panel in Desktop style): set back to Touch by a script, the app stayed in Desktop. The style
check took the change for a person's (any pointer event within 1.5 s counted, and Blender's own
cursor warp makes one), put the style back and asked "Switch to Touch?", and the file load right
after closed the question."""

import os
import time


def test_a_script_switches_the_style_after_the_pointer_moved(b):
    b.reset("CLASSIC")
    # The pointer moves (Blender's own cursor warp, as some of its operators do; a mouse or the
    # Pencil hovering does the same), then a script sets the style at once.
    b.py("bpy.context.window.cursor_warp(400, 400)\n")
    time.sleep(0.3)
    seen = len(_lifecycle(b))
    b.reset("TOUCH")
    assert b.py("result = bpy.context.preferences.view.interface_style") == "TOUCH"
    assert any("set by a script (Touch)" in line for line in _lifecycle(b)[seen:]), \
        _lifecycle(b)[seen:]
    assert b.find(text="Undo", cls="SKButton"), "the Touch frame is not there"


def _style_button(b, name):
    """The Interface Style row's segment `name` in Preferences (Blender draws its content)."""
    for block in b.blender_ui():
        for but in block.get("buttons", []):
            if but.get("prop") == "interface_style" and but.get("text") == name:
                return but
    return None


def _lifecycle(b):
    path = os.path.join(b.docs, "lifecycle.log")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [line.strip() for line in f]


def test_a_persons_style_choice_is_asked_first(b):
    """The other side of the rule: a style chosen by a tap in Preferences is a person's: it is
    put back and asked about before the interface restarts (on the Mac the question is a system
    alert, out of the bench's sight: the app's log says which way it went)."""
    seen = len(_lifecycle(b))
    # (Preferences opens on the section last shown: the Interface Style row is in Interface.)
    b.py("bpy.context.preferences.active_section = 'INTERFACE'\n")
    b.tap(b.one(text="Preferences", cls="SKButton"))
    b.wait_for(text="Done", cls="UIButton")
    b.wait_until(lambda: _style_button(b, "Desktop"), timeout=6.0, what="the Interface Style row")
    x, y, w, h = _style_button(b, "Desktop")["f"]
    b.tap((x + w / 2.0, y + h / 2.0), settle=0.8)
    b.wait_until(lambda: any("chosen by a person (Desktop)" in line for line in _lifecycle(b)[seen:]),
                 timeout=4.0, what="the choice taken as a person's")
    new = _lifecycle(b)[seen:]
    assert not any("set by a script" in line for line in new), new
    assert b.py("result = bpy.context.preferences.view.interface_style") == "TOUCH"
