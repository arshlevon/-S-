# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23) The bench's pane watch times what has no identifier too: a view by its class
(`class:`, the kit's menus), the drawer's editor (`drawer:any`, `drawer:changed`) and a close
(`gone:`). (`view:` and `area:` are test_panes_open_at_once's.) What it says is checked for sense,
not for speed: shown after the tap, and nothing seen when the thing does not come."""

import time

import test_drawer_name_picks as picks
import test_panes_open_at_once as watch
import workspace_steps as steps


def _watch(b, what, act, wait=1.5):
    assert watch._ask(b, "arm " + what) == ["armed"]
    act()
    time.sleep(wait)
    return {k: float(v) for k, v in (w.split("=", 1) for w in watch._ask(b, "result") if "=" in w)}


def _seen(t, what):
    assert t["tap"] >= 0.0 and t["tap"] <= t["first"] <= t["full"], "%s: %r" % (what, t)


def test_the_watch_times_a_menu_by_its_class_and_its_close(b):
    b.reset()
    mode = b.one(text="Mode", cls="SKButton")
    _seen(_watch(b, "class:SKMenuPopover", lambda: b.tap(mode)), "the Mode list")
    _seen(_watch(b, "gone:class:SKMenuPopover", lambda: b.tap(b.view3d_point(0.5, 0.85))),
          "the Mode list's close")
    t = _watch(b, "class:SKMenuPopover", lambda: b.tap(b.view3d_point(0.5, 0.85)))
    assert t["first"] < 0.0 and t["full"] < 0.0, "a menu seen where none came: %r" % t


def test_the_watch_times_the_drawers_editor(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    drawer = b.one(text="Drawer", cls="SKToggleButton")
    if drawer.get("v") == "1":
        steps.toggle(b, "Drawer")
    _seen(_watch(b, "drawer:any", lambda: steps.toggle(b, "Drawer")), "the drawer's editor")
    # (Armed at the last tap: the watch looks for 3 s.)
    group = [r for r in picks._menu(b, b.wait_for(ident=picks.NAME, timeout=6.0))
             if r.text == "Scripting"][0]
    row = [r for r in picks.drawer._open_submenu(b, group) if r.text == "Python Console"][0]
    _seen(_watch(b, "drawer:changed", lambda: b.tap(row)), "the drawer's new editor")
    b.wait_gone(cls=picks.MENU_ROW)
    _seen(_watch(b, "gone:drawer:any", lambda: steps.toggle(b, "Drawer")), "the drawer's close")
