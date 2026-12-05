# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The "Recover Unsaved Work?" prompt after SHARiT closed with unsaved changes.

On the Mac the prompt itself is drawn by macOS (as pull-down menus are), so no touch can press
its buttons here: Recover, Not Now and Delete Copy are for the hand pass on the iPad. What the
bench can hold: nothing under the prompt acts while it waits, and everything does once it is
answered.
"""

import os
import time

SELECTED = "result = sorted(o.name for o in bpy.context.view_layer.objects if o.select_get())"


def _prompt_state(b):
    """'dialog showing', 'window without its dialog' or 'no dialog' (the app's own report)."""
    report = os.path.join(b.run, "recovery_not_now.txt")
    b._remove(report)
    b._write(os.path.join(b.docs, "recovery_not_now_request"), "state")
    b._wait_file(report, 10.0, "the recovery prompt's state")
    time.sleep(0.1)
    with open(report) as f:
        return f.read().strip()


ACTIVE_TOOL = (
    "_a = [a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'][0]\n"
    "with bpy.context.temp_override(area=_a):\n"
    "    result = bpy.context.workspace.tools.from_space_view3d_mode(bpy.context.mode).idname\n"
)


def test_nothing_under_the_prompt_takes_a_touch_until_it_is_answered(b):
    """11-29: the prompt's window was below the native controls' window, so with the prompt up
    (and the 3D view rightly dead under it) the native buttons stayed live."""
    folder = b.recovery_dir()
    os.makedirs(folder, exist_ok=True)
    b.py("bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True, check_existing=False)"
         % os.path.join(folder, "recovery.blend"))
    with open(os.path.join(folder, "recovery.txt"), "w") as f:
        f.write("SHARiT recovery test\n%d\n" % time.time())
    b.quit()
    try:
        b.launch(keep_recovery=True)
        b.wait_until(lambda: _prompt_state(b) == "dialog showing", timeout=20.0,
                     what="the recovery prompt")
        b.reset()
        assert _prompt_state(b) == "dialog showing", "the prompt went without an answer"
        # Under the prompt: neither the 3D view nor a native button acts.
        b.py("bpy.ops.object.select_all(action='DESELECT')")
        b.touch([(0, 1, "b") + b.world_point((0, 0, 0)), (70, 1, "e") + b.world_point((0, 0, 0))])
        assert b.py(SELECTED) == [], "the 3D view took a touch under the prompt"
        move = [v for v in b.views() if v.get("id") == "builtin.move"][0]
        x, y = move.center
        b.touch([(0, 1, "b", x, y), (70, 1, "e", x, y)])
        time.sleep(0.3)
        assert b.py(ACTIVE_TOOL) == "builtin.select_box", "a native button acted under the prompt"
        # Answered (the app's own "Not Now", as the button's: macOS draws the button itself on
        # the Mac, out of a touch's reach): everything takes touches again.
        report = os.path.join(b.run, "recovery_not_now.txt")
        b._remove(report)
        b._write(os.path.join(b.docs, "recovery_not_now_request"), "not now")
        b._wait_file(report, 10.0, "the answer to the prompt")   # (before asking for its state:
        time.sleep(0.2)                                           # both use the one request file)
        assert _prompt_state(b) == "no dialog"
        b.tap(b.world_point((0, 0, 0)))
        assert b.py(SELECTED) == ["Cube"]
        b.tap(b.one(ident="builtin.move"))
        assert b.py(ACTIVE_TOOL) == "builtin.move"
    finally:
        for name in ("recovery.blend", "recovery.txt", "earlier.blend", "earlier.txt", "later.txt"):
            b._remove(os.path.join(folder, name))
