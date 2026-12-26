# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-20, the master's brief) An add-on that writes the 3D view's region
flags gets one stable answer in Touch, and Touch never opens and shuts by itself.

A sculpting add-on (the user's report, 12-20: "popping open and shutting") turns on
`SpaceView3D.show_region_toolbar` for the T panel it draws over Blender's Tools region and reads
`show_region_ui`, `show_region_header` and `show_region_tool_header` back. Touch keeps Blender's
regions shut and puts its own tool column and sidebar there (`sharit_screen_frame.cc`). The
master's decision: the value an add-on writes reads back as written, while Touch still draws its
own in that place; nothing of Touch's opens and shuts because of it; and a resting app draws
nothing once the add-on stops writing.

The add-on here is a timer of the test's own (`bpy.app.timers`, as an add-on registers one) that
writes the four flags on every tick, as an add-on keeping its regions "alive" does. That add-on itself
is the user's copy and is not in the tests."""

import collections
import os
import re
import time

import workspace_steps as steps

WRITER = ("import bpy\n"
          "def _sharit_flag_writer():\n"
          "    for _w in bpy.context.window_manager.windows:\n"
          "        for _a in _w.screen.areas:\n"
          "            if _a.type == 'VIEW_3D':\n"
          "                _s = _a.spaces.active\n"
          "                _s.show_region_toolbar = True\n"
          "                _s.show_region_ui = %r\n"
          "                _s.show_region_header = True\n"
          "                _s.show_region_tool_header = True\n"
          "    return 0.05\n"
          "bpy.app.driver_namespace['_sharit_flag_writer'] = _sharit_flag_writer\n"
          "bpy.app.timers.register(_sharit_flag_writer, first_interval=0.05)\n"
          "result = 0")
STOP = ("_f = bpy.app.driver_namespace.pop('_sharit_flag_writer', None)\n"
        "if _f is not None and bpy.app.timers.is_registered(_f):\n"
        "    bpy.app.timers.unregister(_f)\n"
        "result = 0")
FLAGS = ("_out = []\n"
         "for _a in bpy.context.window.screen.areas:\n"
         "    if _a.type == 'VIEW_3D':\n"
         "        _s = _a.spaces.active\n"
         "        _out.append([_s.show_region_toolbar, _s.show_region_ui, _s.show_region_header,\n"
         "                     _s.show_region_tool_header])\n"
         "result = _out")
DRAWS = re.compile(r"draws/s=([\d.]+)")


def _layout(b):
    """Touch's native views on screen, by class, name and place (small ones left out)."""
    out = []
    for v in b.views(refresh=True):
        x, y, w, h = v.frame
        if w * h >= 400 and v.visible:
            out.append("%s|%s|%d,%d,%d,%d" % (v.cls, v.get("id") or v.text or "", x, y, w, h))
    return out


def _watch(b, secs):
    """Every native view that came or went during `secs` (looked at every 0.1 s)."""
    frames = []
    end = time.time() + secs
    while time.time() < end:
        frames.append(set(_layout(b)))
        time.sleep(0.1)
    seen = collections.Counter(s for f in frames for s in f)
    return sorted(s for s, n in seen.items() if n != len(frames))


def _draws_after(b, size):
    """The draws per second of the perf log's lines written after byte `size`."""
    with open(os.path.join(b.docs, "perf.log"), errors="replace") as f:
        f.seek(size)
        return [float(m.group(1)) for m in DRAWS.finditer(f.read())]


def _perf_size(b):
    try:
        return os.path.getsize(os.path.join(b.docs, "perf.log"))
    except OSError:
        return 0


def _stable_under_the_writer(b, workspace, sidebar):
    b.reset()
    steps.switch_workspace(b, workspace)
    try:
        b.py(WRITER % (sidebar,))
        time.sleep(1.0)  # (The first writes may open what they ask for: that is no flicker.)
        changed = _watch(b, 3.0)
        assert not changed, "Touch opened and shut under an add-on's region flags: %r" % changed
        flags = b.py(FLAGS)
        assert flags and all(f == [True, sidebar, True, True] for f in flags), \
            "the flags the add-on wrote read back otherwise: %r" % flags
    finally:
        b.py(STOP)
    # A resting app draws nothing once the writer stops (the perf log's line every 5 s).
    size = _perf_size(b)
    time.sleep(11.0)
    draws = _draws_after(b, size)
    assert draws and draws[-1] == 0.0, "the resting app still draws: %r a second" % draws


def test_an_add_ons_region_flags_written_every_tick_leave_layout_stable(b):
    _stable_under_the_writer(b, "Layout", False)


def test_an_add_ons_region_flags_written_every_tick_leave_sculpting_stable(b):
    _stable_under_the_writer(b, "Sculpting", False)


def test_an_add_ons_sidebar_flag_on_every_tick_keeps_touchs_sidebar_still(b):
    _stable_under_the_writer(b, "Sculpting", True)
