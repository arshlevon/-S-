# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, rule 23 of notes/ux-1221-toolbar) The Asset Browser's Display Settings
follow the Display Mode while they are open.

The user, on build H: with the Asset Library's settings open, a change from a horizontal list to
thumbnails (or back) left the old mode's size controls; the new ones came only after closing and
opening the settings again.

Blender's panel (`ASSETBROWSER_PT_display`, `space_filebrowser.py`):
- Thumbnails: Size (`params.display_size`).
- Horizontal List: Preview Size (`list_display_size`) and Column Size (`list_column_size`).
(The panel has a Vertical List branch too, but the Asset Browser's Display Mode offers only
these two.)
Blender's own popover is drawn again after each change, so its rows follow the mode at once.

Each test opens the settings, changes the mode in them, and with them still open finds that mode's
rows and sets one, and the assets' size changes."""

import time

import test_asset_browser_bar as bar

SPACE = bar.SPACE % "ASSETS"
PARAM = SPACE + "result = _s.params.%s"

ROWS = {
    "Thumbnails": ("Size",),
    "Horizontal List": ("Preview Size", "Column Size"),
}
GONE = {
    "Thumbnails": ("Preview Size", "Column Size"),
    "Horizontal List": (),
}


def _pop(b):
    return b.one(cls="SKPopoverContainer")


def _row_names(b):
    return [v.text for v in b.find(inside=_pop(b), cls="SKNumberField") if v.reachable]


def _pick_mode(b, mode):
    pull = [v for v in b.find(inside=_pop(b), cls="SKPullDownButton") if v.text == "Display Mode"]
    assert pull, "no Display Mode in the settings: %r" % _row_names(b)
    b.system_menu(pull[0], pick=mode)


def _field(b, name):
    found = [v for v in b.find(inside=_pop(b), cls="SKNumberField") if v.text == name and v.reachable]
    assert found, "no %s in the open settings: %r" % (name, _row_names(b))
    return found[0]


def _follow(b, open_settings):
    b.py(SPACE + "_s.params.display_type = 'THUMBNAIL'")
    open_settings()
    b.wait_for(cls="SKPopoverContainer", timeout=5.0)
    time.sleep(0.6)
    assert "Size" in _row_names(b), _row_names(b)
    for mode, prop, param in (("Horizontal List", "Column Size", "list_column_size"),
                              ("Thumbnails", "Size", "display_size"),
                              ("Horizontal List", "Preview Size", "list_display_size")):
        _pick_mode(b, mode)
        b.wait_until(lambda: all(n in _row_names(b) for n in ROWS[mode]) and
                     not any(n in _row_names(b) for n in GONE[mode]), timeout=4.0,
                     what="the open settings showing %s's rows %r (they show %r)" % (
                         mode, ROWS[mode], _row_names(b)))
        assert b.find(cls="SKPopoverContainer"), "the settings closed on a pick of %s" % mode
        # The new row works: a number typed in it changes the assets' size.
        was = b.py(PARAM % param)
        field = _field(b, prop)
        b.type_number(field, "%d" % (was + 8))
        b.wait_until(lambda: b.py(PARAM % param) != was, timeout=4.0,
                     what="%s (%s) changed from %r by its row" % (prop, param, was))


def test_in_the_drawer_the_display_settings_follow_the_mode(b):
    bar._open(b)
    _follow(b, lambda: b.tap(bar._bar(b)["Display Settings"]))
