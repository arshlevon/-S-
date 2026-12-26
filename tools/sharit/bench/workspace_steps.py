# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Steps a person takes in Touch to get around the workspaces and their editors, shared by the
tests: choosing a workspace from the top row, the dock's and the drawer's buttons, the Editors
list. Each is done by touch; what Blender holds is read back with `READ_SCREEN`.
"""

import time

# The window's screen as Blender holds it now: every editor with its sub-type, where it is
# (window pixels; an editor Touch keeps off screen is far outside the window) and its regions.
READ_SCREEN = r"""
import _sharit_frame
def _sub(area):
    s = area.spaces.active
    t = area.type
    if t == 'VIEW_3D':
        r = s.region_3d
        return 'view %s, shading %s' % (r.view_perspective if r else '?', s.shading.type)
    if t == 'IMAGE_EDITOR':
        return 'mode %s' % s.mode
    if t == 'NODE_EDITOR':
        return 'tree %s' % s.tree_type
    if t in {'DOPESHEET_EDITOR', 'GRAPH_EDITOR'}:
        return 'mode %s' % s.mode
    if t == 'PROPERTIES':
        return 'tab %s' % s.context
    if t == 'OUTLINER':
        return 'display %s' % s.display_mode
    if t == 'FILE_BROWSER':
        return 'browse %s' % s.browse_mode
    if t == 'SEQUENCE_EDITOR':
        return 'view %s' % s.view_type
    if t == 'CLIP_EDITOR':
        return 'mode %s, view %s' % (s.mode, s.view)
    return ''
_win = bpy.context.window
_areas = []
for _i, _a in enumerate(_win.screen.areas):
    _regions = []
    for _r in _a.regions:
        _regions.append({'type': _r.type, 'rect': [_r.x, _r.y, _r.width, _r.height],
                         'canvas': _sharit_frame.canvas_state(_r.as_pointer())})
    _areas.append({'i': _i, 'type': _a.type, 'ui_type': _a.ui_type, 'sub': _sub(_a),
                   'rect': [_a.x, _a.y, _a.width, _a.height], 'regions': _regions})
_ob = bpy.context.view_layer.objects.active
result = {'workspace': _win.workspace.name, 'window': [_win.width, _win.height],
          'mode': bpy.context.mode, 'object_mode': _ob.mode if _ob else None,
          'style': bpy.context.preferences.view.interface_style, 'areas': _areas}
"""


def workspace_now(b):
    return b.py("result = bpy.context.window.workspace.name")


MENU_ROW = "SKOverlayRowCell"
EDITORS_HEADINGS = ("Drawer", "Blender's Own", "Full Screen")


def switch_workspace(b, name):
    """Chooses a workspace as a person does: the top row's workspace button, then its row."""
    b.tap(b.one(ident="workspace", cls="SKButton"))
    b.tap(b.wait_at_rest(text=name, cls=MENU_ROW))
    b.wait_until(lambda: workspace_now(b) == name, what="the workspace is " + name)
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.6)  # (The frame lays the new screen out over the next redraws.)


def open_editors(b, settle=0.8):
    """Opens the Editors list. (12-22, UX rule 17: Touch has no way to it now, the triangle is
    gone; the bench opens it, from the Drawer icon, so the tests that set editors up through it
    keep running.)"""
    b.wait_gone(cls=MENU_ROW, timeout=5.0)
    b.editors_list_open()
    b.wait_at_rest(cls=MENU_ROW)
    time.sleep(max(0.0, settle - 0.5))


def drawer_made_on_tap(b):
    """The workspace has nothing for a drawer, so a tap on the Drawer icon makes one (12-22, UX
    rule 17: the icon was dimmed there before; tests that skip such workspaces ask this)."""
    return b.editors_list_open(show=False)


def outside_point(b):
    """A place for a touch outside an open popover or list, which only closes it (UIKit's
    popovers are modal): the Drawer icon's middle (where the Editors list hangs from)."""
    return b.one(ident="strip.drawer").center


def editors_list(b):
    """Opens the Editors list and returns its rows by heading, top to bottom."""
    open_editors(b, settle=0.5)
    sections, heading = {}, None
    for row in sorted(b.find(cls=MENU_ROW, refresh=False), key=lambda v: v.frame[1]):
        # (12-07: "Any Editor: General", "Any Editor: Animation"...: Blender's editor types for
        # the drawer, under Blender's own groups' names.)
        if row.text in EDITORS_HEADINGS or (row.text or "").startswith("Any Editor"):
            heading = row.text
            sections[heading] = []
        elif heading is not None:
            sections[heading].append(row)
    return sections


def close_list(b):
    """Closes the open Editors list without a pick: a touch outside it (the list is modal: the
    touch only closes it, as on any iPad; here on its own button's place)."""
    b.tap(outside_point(b))
    b.wait_gone(cls=MENU_ROW)


# -=S=- (interface, 12-21, the user's U6) The toolbar's N Panel and Add-ons: icons whose panes
# open in the dock's column (the main editor's sidebar natively; the Add-ons list).
NPANEL, ADDONS = "toolbar.npanel", "toolbar.addons"
NPANEL_PANE, ADDONS_PANE = "view3d-sidebar", "addons-pane"


def pane_icon(b, which):
    """The N Panel's (`NPANEL`) or Add-ons' (`ADDONS`) icon in the toolbar."""
    return b.wait_for(ident=which, timeout=6.0)


def pane_live(b, which):
    """The icon does something here (dimmed and inert while the main editor has nothing for
    it)."""
    return pane_icon(b, which).get("en", 1) != 0


def pane_lit(b, which):
    """The icon on (the toggle's value, as VoiceOver hears it: "1")."""
    return (pane_icon(b, which).get("v") or "") == "1"


def pane_views(b, which, **how):
    """Views inside the pane while it shows (none while it is closed)."""
    pane = NPANEL_PANE if which == NPANEL else ADDONS_PANE
    found = [v for v in b.find(ident=pane) if v.visible[2] > 0]
    return b.find(inside=found[0], shown=False, **how) if found else []


def pane_shown(b, which):
    pane = NPANEL_PANE if which == NPANEL else ADDONS_PANE
    return any(v.visible[2] > 0 for v in b.find(ident=pane))


def open_pane(b, which):
    """The icon tapped unless its pane shows; the pane, at rest."""
    pane = NPANEL_PANE if which == NPANEL else ADDONS_PANE
    if not pane_shown(b, which):
        b.tap(pane_icon(b, which), settle=0.6)
    found = b.wait_until(lambda: [v for v in b.find(ident=pane) if v.visible[2] > 0],
                         timeout=6.0, what="the %s pane shown" % which)
    return found[0]


def pane_contents(b, which):
    """What the pane shows: its section titles and its texts (scrolled out of sight too)."""
    pane = NPANEL_PANE if which == NPANEL else ADDONS_PANE
    found = [v for v in b.find(ident=pane) if v.visible[2] > 0]
    if not found:
        return [], []
    titles = [v.text for v in b.find(cls="SKSectionHeader", inside=found[0], shown=False)
              if v.text]
    texts = [v.text for v in b.find(inside=found[0], shown=False) if v.text]
    return titles, texts


def close_pane(b, which):
    if pane_shown(b, which):
        b.tap(pane_icon(b, which), settle=0.6)
    b.wait_until(lambda: not pane_shown(b, which), timeout=6.0,
                 what="the %s pane closed" % which)


def toggle(b, text):
    """One of the dock's buttons: "Outliner", "Properties", "Drawer"."""
    b.tap(b.one(text=text, cls="SKToggleButton"))
    time.sleep(0.5)


def full_screen(b, label):
    """Puts one of the workspace's editors full screen from the Editors list (by its name
    there)."""
    rows = [r for r in editors_list(b).get("Full Screen", []) if r.text == label]
    assert rows, "the Editors list has no Full Screen row %r" % label
    b.tap(rows[0])
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.6)


def full_screen_back(b):
    """The workspace's own main editor again: the Full Screen heading's checked row."""
    rows = editors_list(b).get("Full Screen", [])
    checked = [r for r in rows if "checked" in (r.get("v") or "")]
    assert checked, "the Editors list has no checked Full Screen row"
    b.tap(checked[0])
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.6)


_blender = {}  # What Blender puts in each workspace (read once in Desktop style).


def blender_layouts(b):
    """Every workspace as Blender lays it out (Desktop style), read once a session."""
    if _blender:
        return _blender
    b.reset("CLASSIC")
    names = b.py("result = [w.name for w in bpy.data.workspaces]")
    for name in names:
        b.py("bpy.context.window.workspace = bpy.data.workspaces[%r]" % name)
        b.wait_until(lambda: workspace_now(b) == name, what="Desktop shows " + name)
        time.sleep(0.4)
        _blender[name] = b.py(READ_SCREEN)
    b.reset("TOUCH")
    return _blender
