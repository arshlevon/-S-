# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The editors' own Blender-drawn regions in Touch, each hidden and its controls reachable
natively (decision 40, 12-06: "touch mode should not have any blender looking windows"; the
master's split of 12-07: editors takes the editors' own regions, one patch per editor, nothing
left unreachable; `notes/editors-blender-drawn-plan-1207.md`).

- Movie Clip editor in the drawer: its tool region and sidebar (`CLIP_PT_*`: Track, Solve,
  Stabilization, Footage, View) hidden; the drawer's bar has a Sidebar button that shows the same
  panels natively (the set the dock's Tool tab shows for it as the main editor,
  `tooltab_clip_editor`), about the drawer's clip and run there.
- Video Sequencer: its toolbar (Select, Blade, Slip: the canvas's own tool control holds them)
  hidden in the drawer, and its playback footer (`SEQUENCER_HT_playback_controls`: Blender's
  `TIME_PT_playback`, auto keying, the transport, the frame) hidden where its native header shows:
  the header has those groups.
- Text Editor: its footer (`TEXT_HT_footer`: "File: path", "Text: Internal") hidden; the pane's
  bar says the same line.

Each region is checked by the bench's ledger of Blender's own drawing on screen
(`Bench.blender_drawn`)."""

import time

import test_canvas_touches_clip as tcc
import test_canvas_touches_seq as tcs
import test_pane_bar as pb
import workspace_steps as steps

TURN = ("_a = [a for a in bpy.context.screen.areas if a.ui_type == 'TIMELINE'][0]\n"
        "_a.ui_type = %r\nresult = 1\n")


def _ledger(b, area):
    """Blender's own regions of this editor that show on screen, by region type."""
    return sorted({r.get("region") for r in b.blender_drawn() if r.get("area") == area})


def _drawer(b, ui_type):
    steps.switch_workspace(b, "Layout")
    pb._open_drawer(b)
    b.wait_for(ident=pb.BAR)
    b.py(TURN % ui_type)
    time.sleep(1.2)


def test_the_clip_editors_panels_show_from_the_drawers_bar(b):
    """The drawer's Movie Clip editor with a clip: no tool region or sidebar of Blender's; the
    bar's Sidebar button opens their panels natively (Track, Solve ... as Blender's tabs), about
    the drawer's clip: Detect Features is enabled there (its poll wants a Clip editor with a clip
    in tracking mode) and a tap runs it in that editor."""
    _drawer(b, "CLIP_EDITOR")
    b.py(tcc.CLIP + "\n_a = [a for a in bpy.context.screen.areas if a.ui_type == 'CLIP_EDITOR'][0]\n"
         "_a.spaces.active.clip = bpy.data.movieclips[0]\n_a.tag_redraw()\n")
    time.sleep(1.0)
    left = [r for r in _ledger(b, "CLIP_EDITOR") if r in ("TOOLS", "UI")]
    assert not left, "Blender's own Clip regions in the drawer: %r" % left
    button = b.wait_for(ident=pb.BAR + ".sidebar")
    assert button.reachable and button.frame[2] >= 43.5 and button.frame[3] >= 43.5, button
    b.tap(button)
    # (Blender's tabs as the set's categories: a pull-down at a popover's width, Track first.)
    b.wait_for(text="Marker", cls="SKSectionHeader")
    detect = b.wait_for(text="Detect Features")
    assert detect.get("en", 1) != 0, "Detect Features is greyed: polled outside the drawer's clip"
    undo = "result = len(bpy.context.window_manager.operators)"
    before = b.py(undo)
    b.tap(detect)
    b.wait_until(lambda: b.py("ops = bpy.context.window_manager.operators\n"
                              "result = ops[-1].bl_idname if len(ops) else ''")
                 == "CLIP_OT_detect_features", timeout=5.0,
                 what="Detect Features run (%r)" % b.py(undo))
    del before


def test_the_sequencers_tools_and_playback_are_native(b):
    """Layout's drawer as the Video Sequencer: no toolbar of Blender's. Full screen, where its
    header is native: no playback footer either, and Play in the header plays the sequencer
    scene. (In the drawer its header is still Blender's, and so its footer, until interface's
    native drawer headers come.)"""
    b.py(tcs.STRIPS.replace("bpy.data.workspaces['Animation']", "bpy.data.workspaces['Layout']"))
    _drawer(b, "SEQUENCE_EDITOR")
    time.sleep(0.8)
    assert "TOOLS" not in _ledger(b, "SEQUENCE_EDITOR"), _ledger(b, "SEQUENCE_EDITOR")
    # Full screen (its header native): the footer's playback in the header.
    b.tap(b.one(ident=pb.FILL))
    b.wait_for(ident=pb.MAIN_BAR)
    time.sleep(0.8)
    left = [r for r in _ledger(b, "SEQUENCE_EDITOR") if r in ("TOOLS", "FOOTER")]
    assert not left, "Blender's own Sequencer regions full screen: %r" % left
    play = b.wait_for(text="Play")
    assert play.reachable, play
    frame = "result = bpy.data.workspaces['Layout'].sequencer_scene.frame_current"
    start = b.py(frame)
    b.tap(play)
    try:
        b.wait_until(lambda: b.py(frame) != start, timeout=5.0, what="playback from the bar")
    finally:
        b.py("bpy.ops.screen.animation_cancel(restore_frame=True)\nresult = 1")


def test_the_text_editors_file_line_is_in_its_bar(b):
    """Layout's drawer as the Text Editor with a new text: no footer of Blender's; the drawer's
    bar says "Text: Internal" as Blender's footer does. Full screen, the same in its bar. (A
    workspace's own main editor, Scripting's, has no bar: there Blender's header shows, and its
    footer with it.)"""
    _drawer(b, "TEXT_EDITOR")
    b.py("_a = [a for a in bpy.context.screen.areas if a.type == 'TEXT_EDITOR'][0]\n"
         "_a.spaces.active.text = bpy.data.texts.new('bench.py')\n_a.tag_redraw()\nresult = 1")
    for bar in (pb.BAR, pb.MAIN_BAR):
        if bar == pb.MAIN_BAR:
            b.tap(b.one(ident=pb.FILL))
            b.wait_for(ident=pb.MAIN_BAR)
        ident = bar + ".detail"
        b.wait_until(lambda: b.find(ident=ident) and b.one(ident=ident).text == "Text: Internal",
                     timeout=5.0, what="%s's line (%r)" % (bar, [v.text for v in b.find(ident=ident)]))
        time.sleep(0.5)
        assert "FOOTER" not in _ledger(b, "TEXT_EDITOR"), (bar, _ledger(b, "TEXT_EDITOR"))
