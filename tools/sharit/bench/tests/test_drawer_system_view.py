# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, the user's rule 19, the frame's part) A system view over an editor (usd's
iPadOS document browser over the drawer's File Browser) has the whole editor: nothing else of the
editor's shows, and the drawer's bar over it shows none of the editor's header groups (only its
name or tabs and full screen).

Rule 19 (notes/ux-1221-toolbar/PLAN.md, the user: "can we just use the default iPad OS browser
instead of a custom one"). usd's browser registers the File Browser's WINDOW region
(`frame_region_system_view_set`, `ED_sharit_frame.hh`); here the bench registers it as usd's
will (`SHARIT_benchSystemView`, `sharit_screen_frame.cc`), so this is the frame's alone. Shading's
own File Browser, in the drawer by its tab."""

import time

import test_modifier_reach as picker
import workspace_steps as steps
from workspace_steps import READ_SCREEN

SYSTEM = ("import ctypes\n"
          "_f = ctypes.CDLL(None).SHARIT_benchSystemView\n"
          "_f.argtypes = [ctypes.c_int]\n"
          "result = _f(%d)")
SPACE_FILE = 5  # (DNA_space_enums.h)


def _groups(b):
    """The editor's header groups in the drawer's bar."""
    bar = b.one(ident="drawer.bar")
    return sorted(v.get("id") for v in b.find(cls="SKGlassView", inside=bar)
                  if (v.get("id") or "").startswith("header:"))


def _file_browser_regions(b):
    """The drawer's File Browser's area and regions (window pixels)."""
    state = b.py(READ_SCREEN)
    areas = [a for a in state["areas"] if a["ui_type"] == "FILES"]
    assert len(areas) == 1, [a["ui_type"] for a in state["areas"]]
    return areas[0]["rect"], {r["type"]: r["rect"] for r in areas[0]["regions"]}


def _browser(b, on):
    """usd's system browser off (so the bench's SHARIT_benchSystemView is the only registrar and
    this tests the frame alone) or back on (it stays as set across resets)."""
    assert picker.files(b, "browser:" + ("on" if on else "off")).startswith("system browser")


def _drawer_file_browser(b):
    b.reset()
    _browser(b, False)
    steps.switch_workspace(b, "Shading")
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident="drawer.bar.tabs", timeout=8.0)
    tabs = b.one(ident="drawer.bar.tabs")
    segments = {v.text: v for v in b.find(cls="SKSegmentView", inside=tabs)}
    b.tap(segments["File Browser"])
    b.wait_until(lambda: _groups(b), timeout=8.0, what="the File Browser's groups in the bar")
    time.sleep(0.8)


def test_a_system_view_over_the_drawers_file_browser_has_the_whole_editor_and_no_header_groups(b):
    _drawer_file_browser(b)
    try:
        assert _groups(b), "no header groups before"
        assert b.py(SYSTEM % 1) == SPACE_FILE, "the drawer's editor is no File Browser"
        b.wait_until(lambda: not _groups(b), timeout=5.0,
                     what="the bar has no File Browser groups")
        time.sleep(0.8)
        rect, regions = _file_browser_regions(b)
        others = {t: r for t, r in regions.items() if t != "WINDOW" and r[2] > 1 and r[3] > 1}
        assert not others, "regions shown beside the system view: %r" % others
        assert regions["WINDOW"] == rect, "the WINDOW region %r is not the editor's %r" % (
            regions["WINDOW"], rect)
        # The drawer's own bar stays: its tabs and full screen.
        assert b.find(ident="drawer.bar.tabs") and b.find(ident="drawer.bar.fill")
        # Off: the groups come back.
        b.py(SYSTEM % 0)
        b.wait_until(lambda: _groups(b), timeout=5.0, what="the groups come back")
    finally:
        b.py(SYSTEM % 0)
        _browser(b, True)
        b.reset()


def test_the_system_view_ends_with_its_editor(b):
    """A system view registered on a region that goes (a new file) is not kept: the next File
    Browser has its groups."""
    _drawer_file_browser(b)
    b.py(SYSTEM % 1)
    b.wait_until(lambda: not _groups(b), timeout=5.0, what="the bar has no File Browser groups")
    _drawer_file_browser(b)  # (A reset: a new file, new regions.)
    try:
        assert _groups(b), "the File Browser's groups are gone in a new file"
    finally:
        _browser(b, True)
        b.reset()
