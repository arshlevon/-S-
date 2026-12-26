# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, issue 46) Viewport Gizmos > Navigate, as the person last set it, is how a new
file and a launch start in Touch.

The issue: "I've turned on Navigate under Viewport Gizmos but whenever I create a new file or open S
it's gone and I have to re-enable it." Touch turns it off in the factory startup's 3D views (the
user, 11-22: off by default, "the user can turn them on if they want"; test_default_startup.py):
that stays the default until a person turns it on, here with a finger in the Gizmos popover, and
again once they turn it off. A script's change of a view is that view's only."""

import test_default_startup as ds
import test_header_hold as h
import test_puck_option as po

VIEW = "[a for a in bpy.context.screen.areas if a.type == 'VIEW_3D'][0].spaces.active"
SHOWN = "result = %s.show_gizmo_navigate\n" % VIEW


def _set_by_finger(b, on):
    """The Gizmos popover's Navigate, tapped if it is not `on`."""
    b.long_press(po._gizmo_button(b), ms=800, settle=0.6)
    b.wait_for(text="Navigate", timeout=6.0)
    rows = [v for v in b.find(text="Navigate") if v.get("ctl") and v.reachable]
    assert rows, "the Navigate row can't be touched: %r" % b.find(text="Navigate")
    if b.py(SHOWN) != on:
        b.tap(rows[0], settle=0.4)
    b.wait_until(lambda: b.py(SHOWN) == on, timeout=4.0, what="Navigate %s by a tap" % on)
    h._close(b)


def _all_views(b, on, when):
    """Every 3D view: Navigate as `on`; Text Info, 3D Cursor and Origins off as ever."""
    want = [on, False, False, False]
    b.wait_until(lambda: all(v == want for vs in b.py(ds.VIEWS).values() for v in vs), timeout=6.0,
                 what="%s: Navigate %s in every 3D view (%r)" % (when, on, b.py(ds.VIEWS)))


def _start(b):
    """No choice kept (a new install), then the factory file: Navigate off."""
    b.py("import os\n_f = os.path.join(bpy.utils.user_resource('CONFIG'), "
         "'touch_navigate_gizmo.txt')\nos.path.exists(_f) and os.remove(_f)\nresult = None")
    b.reset()


def _new_file(b):
    b.py("bpy.ops.wm.read_homefile()\nresult = None")


def test_navigate_turned_on_stays_on_in_new_files_and_after_a_launch(b):
    _start(b)
    _all_views(b, False, "at first")
    try:
        _set_by_finger(b, True)
        _new_file(b)
        _all_views(b, True, "a new file")
        b.quit()
        b.launch()
        _all_views(b, True, "after a launch")
        b.reset()  # (The welcome screen of the launch is over the controls.)
        _all_views(b, True, "the factory file again")
        _set_by_finger(b, False)
        _new_file(b)
        _all_views(b, False, "turned off, a new file")
    finally:
        _start(b)  # (Nothing kept for the tests after this one.)


def test_a_scripts_change_is_its_views_only(b):
    _start(b)
    _all_views(b, False, "at first")
    b.py("%s.show_gizmo_navigate = True\nresult = None" % VIEW)
    _new_file(b)
    _all_views(b, False, "a new file after a script's change")
