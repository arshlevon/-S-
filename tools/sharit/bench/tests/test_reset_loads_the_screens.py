# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24) Every test begins on the factory file's own screens.

A file opened with `load_ui=False` sets Blender's G_FILE_NO_UI, and reading the factory's startup
file does not clear it (`wm_homefile_read_exec`, wm_files.cc: only the branches for a person's own
startup file and for Load Factory Settings set it). So one such test left every later reset on the
screens as they were: test_properties_reopens_at_once opened one, test_properties_tabs ended on
Material, and from there on every test that opens Properties for the Object tab failed (the landing
of 12-24 00:51). `Bench.reset` now puts Load UI back.

The three tests' order, in one: a file without its screens, a reset, Properties left on Material
and another editor on the screen, a reset, the next test."""

import os

import test_row_actions as ra

SCREEN = ("result = [bpy.context.window.workspace.name,\n"
          "          sorted(a.ui_type for a in bpy.context.screen.areas),\n"
          "          [a.spaces.active.context for a in bpy.context.screen.areas"
          " if a.type == 'PROPERTIES']]\n")
PATH = "os.path.join(os.path.expanduser('~/Documents'), 'bench_no_screens.blend')"


def test_after_a_file_without_its_screens_a_reset_brings_the_factorys(b):
    b.quit()
    b.launch()  # (Load UI as the preferences have it: nothing left from the tests before.)
    b.reset()
    factory = b.py(SCREEN)
    assert factory[2] == ["OBJECT"], factory
    try:
        # The first test: a file opened without its screens.
        b.py("import os\nbpy.ops.wm.save_as_mainfile(filepath=%s, copy=True)\nresult = None" % PATH)
        b.py("import os\nbpy.ops.wm.open_mainfile(filepath=%s, load_ui=False)\n" % PATH,
             timeout=60.0, window=False)
        b.wait_until(lambda: b.py("result = bpy.data.filepath").endswith("bench_no_screens.blend"),
                     timeout=20.0, what="the file opened")
        # The second: Properties left on Material, the Timeline's area another editor.
        b.reset()
        b.py("for _a in bpy.context.screen.areas:\n"
             "    if _a.type == 'PROPERTIES':\n"
             "        _a.spaces.active.context = 'MATERIAL'\n"
             "    elif _a.type == 'DOPESHEET_EDITOR':\n"
             "        _a.ui_type = 'INFO'\n"
             "result = None")
        assert b.py(SCREEN) != factory, "nothing was changed on the screen"
        # The third: it opens Properties and expects the Object tab.
        b.reset()
        assert b.py(SCREEN) == factory, "after the reset %r, the factory's %r" % (
            b.py(SCREEN), factory)
        ra._object_tab(b)
    finally:
        # (Without the reset's step this would reach the tests after it: back here too.)
        b.py("import os\nbpy.context.preferences.filepaths.use_load_ui = True\n"
             "if os.path.exists(%s):\n    os.remove(%s)\nresult = None" % (PATH, PATH))
        b.reset()
