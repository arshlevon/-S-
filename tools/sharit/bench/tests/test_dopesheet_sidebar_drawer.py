# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Dope Sheet's sidebar from the drawer's bar, natively (editors, 12-11; decision 40; the
Grease Pencil keyframing audit `notes/editors-gp-keyframing-audit-1209.md`, item 2: the 2D
Animation template saves its Dope Sheet's sidebar open, and only Blender's tab strip showed).

Blender's sidebar of the Dope Sheet (`space_dopesheet.py`): the Action tab (`DOPESHEET_PT_action`:
the action's name, Manual Frame Range, Start/End, Cyclic Animation; `_action_slot`;
`_custom_props_action`, polled on `context.active_action`), the View tab's Grease Pencil `Layer`
panel (Blend, Opacity, Lights and five sub-panels, in Grease Pencil mode with an active layer) and
the Shape Key tab. In the drawer Blender's own stays closed; the bar's Sidebar button shows the same
panels in a popover, as the Movie Clip editor's (`test_drawer_regions`). The Timeline has none.

Checked by touch on the native rows, and Blender's own regions by the bench's ledger
(`Bench.blender_drawn`)."""

import time

import test_channel_long_press as lp
import test_drawer_headers as headers
import workspace_steps as steps
import workspace_steps

SIDEBAR = headers.BAR + ".sidebar"
HEADER = "SKSectionHeader"
SWITCH = "SKSwitch"
SPACE = ("_a = next(a for a in bpy.context.window.screen.areas if a.type == 'DOPESHEET_EDITOR'"
         " and a.width > 64)\n_s = _a.spaces.active\n")
KEYS = ("_o = bpy.data.objects['Cube']\n"
        "_o.keyframe_insert('location', frame=1)\n_o.location.x += 1.0\n"
        "_o.keyframe_insert('location', frame=20)\n"
        # (A new action has no active slot, and Blender's Slot panel polls on one: made active
        # as a click on the slot in Blender's slot list does.)
        "_a = _o.animation_data.action\n_a.slots.active = _a.slots[0]\n"
        "_o.select_set(True)\nbpy.context.view_layer.objects.active = _o\nresult = 1\n")
RANGE = "result = bpy.data.objects['Cube'].animation_data.action.use_frame_range"
LIGHTS = "result = bpy.context.object.data.layers.active.use_lights"


def _ui_drawn(b):
    return [r for r in b.blender_drawn() if r.get("area") == "DOPESHEET_EDITOR"]


def _open_sidebar(b):
    button = b.wait_for(ident=SIDEBAR, timeout=5.0)
    assert button.reachable and button.frame[2] >= 43.5 and button.frame[3] >= 43.5, button
    b.tap(button)


def _close(b):
    """A touch outside the popover closes it (on the Drawer icon's place)."""
    b.tap(workspace_steps.outside_point(b))
    time.sleep(0.6)


def _flip(b, label, read):
    """Taps the switch `label` and waits for Blender's value to change."""
    was = b.py(read)
    sw = b.wait_for(text=label, cls=SWITCH, timeout=5.0)
    b.tap(sw)
    b.wait_until(lambda: b.py(read) == (not was), timeout=5.0,
                 what="%s set by its switch (%r)" % (label, b.py(read)))
    return was


def test_the_dope_sheets_action_panels_show_from_the_drawers_bar(b):
    """Animation's drawer, the Dope Sheet in Action mode with the keyed cube: no sidebar of
    Blender's; the bar's Sidebar button shows Action and Slot natively, and Manual Frame Range
    sets the action's."""
    b.py(KEYS)
    steps.switch_workspace(b, "Animation")
    headers._pick_for_drawer(b, "Dope Sheet")
    b.py(SPACE + "_s.ui_mode = 'ACTION'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(1.0)
    assert not [r for r in _ui_drawn(b) if r.get("region") == "UI"], _ui_drawn(b)
    _open_sidebar(b)
    b.wait_for(text="Action", cls=HEADER, timeout=5.0)
    b.wait_for(text="Slot", cls=HEADER, timeout=5.0)
    try:
        _flip(b, "Manual Frame Range", RANGE)
    finally:
        _close(b)
        b.py("bpy.data.objects['Cube'].animation_data.action.use_frame_range = False\nresult = 1")


def test_the_dope_sheets_layer_panel_shows_from_the_drawers_bar_in_grease_pencil_mode(b):
    """The 2D Animation template (its drawer's Dope Sheet in Grease Pencil mode, its sidebar
    saved open): no tab strip of Blender's; the Sidebar button shows the Layer panel with its
    sub-panels, and Lights sets the active layer's."""
    try:
        lp._template(b)
        assert not [r for r in _ui_drawn(b) if r.get("region") == "UI"], _ui_drawn(b)
        _open_sidebar(b)
        b.wait_for(text="Layer", cls=HEADER, timeout=5.0)
        for sub in ("Masks", "Transform", "Adjustments", "Relations", "Display"):
            b.wait_for(text=sub, cls=HEADER, timeout=5.0)
        assert b.find(text="Opacity"), "no Opacity row in the Layer panel"
        was = _flip(b, "Lights", LIGHTS)
        _close(b)
        b.py("bpy.context.object.data.layers.active.use_lights = %r\nresult = 1" % was)
    finally:
        lp._close_template(b)


def test_the_timeline_in_the_drawer_has_no_sidebar_button(b):
    """The Timeline (a Dope Sheet mode with no sidebar panels): no Sidebar button in its bar."""
    steps.switch_workspace(b, "Animation")
    headers._pick_for_drawer(b, "Dope Sheet")
    b.py(SPACE + "_a.ui_type = 'TIMELINE'\n_a.tag_redraw()\nresult = 1\n")
    b.wait_until(lambda: not [v for v in b.find(ident=SIDEBAR) if v.visible[2] > 0],
                 timeout=5.0, what="no Sidebar button for the Timeline")


def test_the_sidebar_popover_keeps_clear_of_the_floating_row(b):
    """(The master, 12-11) The Sidebar popover is as tall as its panels and stays under the main
    editor's floating row (the 3D view's overlays and shading buttons): its top below the tool
    column's top, which is under that row (`touch_right_column_top`)."""
    b.py(KEYS)
    steps.switch_workspace(b, "Animation")
    headers._pick_for_drawer(b, "Dope Sheet")
    b.py(SPACE + "_s.ui_mode = 'ACTION'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(1.0)
    # (The tool column's Tools button sits just under the floating row.)
    column_top = b.one(text="Tools", cls="SHToolsButton").frame[1]
    _open_sidebar(b)
    b.wait_for(text="Action", cls=HEADER, timeout=5.0)
    time.sleep(0.6)
    card = b.one(cls="SKPopoverContainer")
    try:
        assert card.frame[1] >= column_top - 1.0, (
            "the popover's top %.0f is above the floating row's bottom (%.0f)" % (card.frame[1], column_top))
    finally:
        _close(b)


def test_in_a_side_drawer_the_sidebar_popover_opens_below_at_its_full_height(b):
    """UV Editing's drawer is at the window's side, its bar at its top: the Sidebar popover opens
    below the button, as tall as its panels (the room down to the window's bottom), not cut to
    the room above (editors, 12-12: it was 160 pt there)."""
    b.py(KEYS)
    steps.switch_workspace(b, "UV Editing")
    # (Its side drawer's editor, the UV Editor, turned into a Dope Sheet as its editor-type menu
    # does; UV Editing's Editors list offers only the workspace's editors.)
    b.py("_a = next(a for a in bpy.context.window.screen.areas if a.type == 'IMAGE_EDITOR')\n"
         "_a.ui_type = 'DOPESHEET'\nresult = 1\n")
    time.sleep(1.0)
    b.py(SPACE + "_s.ui_mode = 'ACTION'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(1.0)
    _open_sidebar(b)
    b.wait_for(text="Action", cls=HEADER, timeout=5.0)
    time.sleep(0.6)
    try:
        custom = b.one(text="Custom Properties", cls=HEADER, shown=False)
        assert custom.visible[3] > 0, "the popover cuts its last panel: %r in %r" % (
            custom.frame, b.one(cls="SKPopoverContainer").frame)
    finally:
        _close(b)
