# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A value changed in an open popover that has a part closed at first (-=S=- interface, 12-24).

After a change the popover's block is made again and read again (editors' rule 23). A block with a
closed part does not hold that part's rows, so its panel is read from a block of the reader's
own, which needs Blender's window. The main loop's tick has none: the app crashed at the first
switch tapped in Timeline > Playback (its Editors part is closed at first).

Here: Playback (`TIME_PT_playback_editors`) and the Outliner's Filter (its Object Contents,
`OUTLINER_PT_options_object_data`). Blender has more such panels: Shading's Cavity and Overlays'
Motion Tracking (the 3D View's icons open those as popovers of our own, not by this path), and
texture paint's Mask.
"""
import time

import test_parts_that_open as parts
import test_sound as sound


def _switched(b, popover, text, value):
    """`text`'s switch tapped twice: Blender's value and the switch in the popover, still open,
    follow each time."""
    first = b.py(value, window=False)
    for want in (not first, first):
        b.tap(b.scroll_to(popover, text=text, cls="SKSwitch"), settle=0.3)
        b.wait_until(lambda: b.py(value, window=False) == want, timeout=4.0,
                     what="%s %s in Blender" % (text, "on" if want else "off"))
        time.sleep(0.7)  # (The popover's block made again and read again, some ticks later.)
        b.wait_until(lambda: b.one(text=text, cls="SKSwitch").get("v") == ("1" if want else "0"),
                     timeout=4.0, what="%s shown %s" % (text, "on" if want else "off"))
        assert b.find(cls="SKPopoverContainer"), "the popover closed at %s's change" % text


def test_playback_shows_a_value_changed_in_it(b):
    """Timeline > Playback, its Editors part closed: Play Audio off and on again."""
    b.reset()
    popover = sound._playback_popover(b)
    try:
        assert not b.find(cls="SKSwitch", inside=popover, text="Animation Editors"), \
            "the Editors part is open: this test needs it closed"
        _switched(b, popover, "Play Audio", "result = bpy.context.scene.use_audio")
    finally:
        b.tap((40, 200))
        b.reset()


def test_the_outliners_filter_shows_a_value_changed_in_it(b):
    """The Outliner's Filter, its Object Contents part closed: Children off and on again."""
    b.reset()
    b.tap(b.one(text="Outliner", cls="SKToggleButton"))
    b.wait_for(text="Cube", cls="SHOutlinerRowView")
    b.tap(b.one(ident="SHARiTOutlinerFilter"), settle=0.9)
    popover = b.wait_for(cls="SKPopoverContainer")
    try:
        _switched(b, popover, "Object Children", parts.SPACE % "use_filter_children")
    finally:
        b.tap((40, 200))
        b.reset()
