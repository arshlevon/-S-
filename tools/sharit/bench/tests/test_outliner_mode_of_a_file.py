# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-25, A86) A file saved on a desktop with its Outliner in a mode Touch does not
offer (Scenes, Unused Data, Data API...) opens with the native View Layer list: nothing of
Blender's own is drawn. The two modes Touch offers stay as the file has them."""

import time

import test_outliner_sideways as side

SAVE = """
import os, tempfile
_p = os.path.join(tempfile.gettempdir(), 'outliner_mode.blend')
for _a in bpy.context.window_manager.windows[0].screen.areas:
    if _a.type == 'OUTLINER':
        _a.spaces[0].display_mode = %r
bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)
result = _p
"""
NOT_OFFERED = ("SCENES", "SEQUENCE", "DATA_API", "LIBRARY_OVERRIDES", "ORPHAN_DATA")


def _blenders(b):
    return [r for r in b.blender_drawn() if r.get("area") == "OUTLINER" and r.get("points")]


def _load(b, mode):
    """The file saved in `mode` (in one step, so nothing draws in between), opened."""
    path = b.py(SAVE % mode)
    b.py("bpy.ops.wm.read_homefile()")
    time.sleep(1.5)
    b.py("bpy.ops.wm.open_mainfile(filepath=%r, load_ui=True)" % path)
    time.sleep(2.0)
    if b.one(text="Outliner", cls="SKToggleButton").get("v") != "1":
        b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=1.0)
    return path


def _end(b, path):
    b.py("import os\nos.path.exists(%r) and os.remove(%r)\nresult = None" % (path, path))
    b.py("bpy.ops.wm.read_homefile()")
    time.sleep(1.5)
    b.reset()


def test_a_file_in_a_mode_not_offered_shows_the_view_layer(b):
    side._open(b)
    path = ""
    try:
        for mode in NOT_OFFERED:
            path = _load(b, mode)
            assert not _blenders(b), "%s: Blender's own list: %r" % (mode, _blenders(b))
            b.wait_for(text="Short", cls="SHOutlinerRowView", timeout=8.0)
            assert b.py(side.MODE) == "VIEW_LAYER", (mode, b.py(side.MODE))
    finally:
        _end(b, path)


def test_a_file_in_blender_file_mode_stays_in_it(b):
    side._open(b)
    path = ""
    try:
        path = _load(b, "LIBRARIES")
        assert b.py(side.MODE) == "LIBRARIES"
        assert side._rows(b), "no native rows"
        assert not b.find(text="Short", cls="SHOutlinerRowView"), "the View Layer's rows show"
        assert not _blenders(b), _blenders(b)
    finally:
        _end(b, path)
