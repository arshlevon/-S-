# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Image Editor as the main editor: its tools in the tool column, natively (editors, 12-11;
decision 40, the master's "A": one look in every editor). Blender's own toolbar there
(`IMAGE_PT_tools_active`, `space_toolsystem_toolbar.py`) is closed; the column lists the same
tools for the editor's mode (UV, Paint), and a tap sets the tool as Blender's toolbar button does
(`wm.tool_set_by_id` in the Image Editor: `workspace.tools.from_space_image_mode`).

Checked by touch on the column's buttons, and Blender's own regions by the bench's ledger
(`Bench.blender_drawn`)."""

import time

import workspace_steps

import test_canvas_touches as tc
import test_channel_search as search

TOOL = "result = bpy.context.workspace.tools.from_space_image_mode(%r).idname"
MODE = ("_a = max((a for a in bpy.context.window.screen.areas if a.type == 'IMAGE_EDITOR'),\n"
        "         key=lambda a: a.width * a.height)\n")


def _ledger(b):
    return sorted({r.get("region") for r in b.blender_drawn() if r.get("area") == "IMAGE_EDITOR"})


def _column_ids(b):
    return {v.get("id") for v in b.find(cls="SKButton") if (v.get("id") or "").startswith("builtin")}


def _main(b):
    """UV Editing's drawer (the UV Editor) full screen: the Image Editor is the main editor."""
    _back(b)
    # (A known start: the dock closed, else UV Editing's side drawer gives it its room.)
    if b.dock_tabs():
        b.tap(b.one(text="Properties", cls="SKToggleButton"))
        time.sleep(0.6)
    tc._uv_editor(b)
    b.tap(b.one(ident=search.FILL))
    b.wait_for(ident=search.MAIN_BAR)
    time.sleep(0.8)


def _back(b):
    # (The full-screen editor's exit button can be out of the view list for a moment, while the
    # dock closes: looked for a little while, editors 12-12.)
    try:
        exit_button = b.wait_for(ident=search.MAIN_EXIT, timeout=1.5)
    except Exception:
        return
    for attempt in range(2):
        b.tap(exit_button)
        try:
            b.wait_for(ident=search.headers.BAR, timeout=3.0)
            return
        except AssertionError:
            if attempt or not b.find(ident=search.MAIN_EXIT):
                raise
            exit_button = b.one(ident=search.MAIN_EXIT)


def _tap_tool(b, idname, mode):
    button = b.wait_for(ident=idname, cls="SKButton", timeout=5.0)
    assert button.reachable, button
    b.tap(button)
    b.wait_until(lambda: b.py(TOOL % mode) == idname, timeout=5.0,
                 what="%s set from the column (%r)" % (idname, b.py(TOOL % mode)))


def test_the_uv_editors_tools_are_in_the_tool_column(b):
    """UV Editing, Edit Mode: no toolbar of Blender's in the main Image Editor; the column has
    its tools (Cursor, Move, Rip Region...) and a tap on Cursor, then Move, sets them."""
    _main(b)
    try:
        assert "TOOLS" not in _ledger(b), _ledger(b)
        # (The UV tools: Rip Region and the UV sculpt brushes are the Image Editor's own.)
        b.wait_until(lambda: {"builtin.cursor", "builtin.rip_region"} <= _column_ids(b),
                     timeout=5.0, what="the UV tools in the column (%r)" % sorted(_column_ids(b)))
        _tap_tool(b, "builtin.cursor", "UV")
        _tap_tool(b, "builtin.move", "UV")
    finally:
        _back(b)


def test_the_image_editors_paint_tools_and_brushes_are_in_the_tool_column(b):
    """The main Image Editor in Paint mode: the column holds its paint tools and a Brushes
    button (Blender's brush shelf of the Image Editor, `IMAGE_AST_brush_paint`)."""
    _main(b)
    try:
        b.py("bpy.ops.object.mode_set(mode='OBJECT')\n" + MODE +
             "_a.spaces.active.ui_mode = 'PAINT'\n_a.tag_redraw()\nresult = 1\n")
        time.sleep(1.0)
        assert "TOOLS" not in _ledger(b), _ledger(b)
        b.wait_for(ident="brushes", cls="SKButton", timeout=5.0)
        ids = _column_ids(b)
        assert ids, "no paint tools in the column"
        want = sorted(ids)[0]
        _tap_tool(b, want, "PAINT")
    finally:
        _back(b)


DRAWER_COLUMN = "image.tools"


def test_the_drawers_uv_editor_has_its_tools_over_its_canvas(b):
    """UV Editing's drawer (the UV Editor beside the main 3D view): no toolbar of Blender's; its
    canvas's own tool column (`sharit_image_tools.mm`) holds the UV tools, and a tap there sets the
    Image Editor's tool (not the 3D view's)."""
    tc._uv_editor(b)
    time.sleep(0.8)
    # (Piece 2: and no tool header of Blender's either; its settings are in the bar's popover.)
    assert not [r for r in _ledger(b) if r in ("TOOLS", "TOOL_HEADER")], _ledger(b)
    column = b.wait_for(ident=DRAWER_COLUMN, timeout=5.0)
    # (Rip Region lies low in the list: the column scrolls when the drawer is short, so it is
    # looked for among all its views, not only those on screen.)
    b.wait_until(lambda: b.find(ident="builtin.rip_region", inside=b.one(ident=DRAWER_COLUMN),
                                shown=False),
                 timeout=5.0, what="the UV tools in the drawer's column (%r)" % sorted(
                     {v.get("id") for v in b.find(cls="SKButton", inside=b.one(ident=DRAWER_COLUMN),
                                                  shown=False)}))
    view3d = b.py("result = bpy.context.workspace.tools.from_space_view3d_mode('EDIT_MESH').idname")
    for tool in ("builtin.cursor", "builtin.move"):
        button = b.one(ident=tool, cls="SKButton", inside=b.one(ident=DRAWER_COLUMN))
        assert button.reachable and button.frame[2] >= 43.5 and button.frame[3] >= 43.5, button
        b.tap(button)
        b.wait_until(lambda: b.py(TOOL % "UV") == tool, timeout=5.0,
                     what="%s set from the drawer's column (%r)" % (tool, b.py(TOOL % "UV")))
    assert b.py("result = bpy.context.workspace.tools.from_space_view3d_mode('EDIT_MESH').idname") \
        == view3d, "the 3D view's tool changed"
    del column


def test_the_drawers_image_paint_has_its_brushes_in_its_column(b):
    """The drawer's Image Editor in Paint mode: no brush shelf or toolbar of Blender's; its
    column has a Brushes button above its paint tools."""
    tc._uv_editor(b)
    b.py("bpy.ops.object.mode_set(mode='OBJECT')\n" + MODE +
         "_a.spaces.active.ui_mode = 'PAINT'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(1.0)
    b.wait_until(lambda: b.find(ident="brushes", inside=b.one(ident=DRAWER_COLUMN)), timeout=5.0,
                 what="the Brushes button in the drawer's column")
    left = [r for r in _ledger(b) if r in ("TOOLS", "ASSET_SHELF", "ASSET_SHELF_HEADER")]
    assert not left, _ledger(b)


SIDEBAR = "drawer.bar.sidebar"


def _settings(b, header):
    """The drawer bar's Sidebar button: the Image Editor sidebar's Tool tab, natively, with
    `header` among its sections; no popup of Blender's."""
    button = b.wait_for(ident=SIDEBAR, timeout=5.0)
    assert button.reachable and button.frame[2] >= 43.5 and button.frame[3] >= 43.5, button
    b.tap(button)
    # (The popover scrolls when its sections are taller than its room: looked for among all.)
    b.wait_until(lambda: b.find(text=header, cls="SKSectionHeader", shown=False), timeout=5.0,
                 what="%s in the popover (%r)" % (header, [v.text for v in b.find(
                     cls="SKSectionHeader", shown=False)]))
    assert not [r for r in b.blender_drawn() if r.get("popup")], b.blender_drawn()
    b.tap(workspace_steps.outside_point(b))
    time.sleep(0.6)


def test_the_drawers_uv_tool_settings_are_in_its_bars_popover(b):
    """Blender's tool header of the drawer's UV Editor (the active tool's settings) is closed; the
    bar's Sidebar button shows them: the Tool tab's Active Tool, natively."""
    tc._uv_editor(b)
    time.sleep(0.8)
    assert "TOOL_HEADER" not in _ledger(b), _ledger(b)
    _settings(b, "Active Tool")


def test_the_drawers_paint_brush_settings_are_in_its_bars_popover(b):
    """In Paint mode the same popover holds the brush's settings (Brush Settings)."""
    tc._uv_editor(b)
    b.py("bpy.ops.object.mode_set(mode='OBJECT')\n" + MODE +
         "_a.spaces.active.ui_mode = 'PAINT'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(1.0)
    assert "TOOL_HEADER" not in _ledger(b), _ledger(b)
    _settings(b, "Brush Settings")


# -=S=- (editors, 12-12: Image piece 2b) The main Image Editor: its tool settings in the dock.

def _dock_settings(b, *headers):
    """The dock's Tool tab with a main Image Editor: its sidebar's tabs, natively, the Tool tab's
    sections (`headers[0]`) first; no popup of Blender's."""
    opened = not b.dock_tabs()
    if opened:
        b.tap(b.one(text="Properties", cls="SKToggleButton"))
    try:
        b.tap(b.wait_for(text="Tool", cls="SKTabButton"))
        names = lambda: [v.text for v in b.find(cls="SKSectionHeader", shown=False)]
        b.wait_until(lambda: all(h in names() for h in headers), timeout=5.0,
                     what="%r in the dock's Tool tab (%r)" % (headers, names()))
        assert all(names().index(headers[0]) < names().index(h) for h in headers[1:]), names()
        assert not [r for r in b.blender_drawn() if r.get("popup")], b.blender_drawn()
    finally:
        if opened and b.dock_tabs():
            b.tap(b.one(text="Properties", cls="SKToggleButton"))
            time.sleep(0.6)


SHOW_HEADER = "_a.spaces.active.show_region_tool_header = True\n_a.tag_redraw()\nresult = 1\n"


def test_the_main_uv_editors_tool_settings_are_in_the_docks_tool_tab(b):
    """The main Image Editor (UV): Blender's tool header is closed, even with View > Tool Settings
    on; the dock's Tool tab holds the active tool's settings, then the sidebar's View tab."""
    _main(b)
    try:
        b.py(MODE + SHOW_HEADER)
        time.sleep(0.8)
        assert "TOOL_HEADER" not in _ledger(b), _ledger(b)
        _dock_settings(b, "Active Tool", "Display")
    finally:
        _back(b)


def test_the_main_paint_brush_settings_are_in_the_docks_tool_tab(b):
    """In Paint mode the dock's Tool tab holds the brush's settings (Brush Settings)."""
    _main(b)
    try:
        b.py("bpy.ops.object.mode_set(mode='OBJECT')\n" + MODE +
             "_a.spaces.active.ui_mode = 'PAINT'\n" + SHOW_HEADER)
        time.sleep(1.0)
        assert "TOOL_HEADER" not in _ledger(b), _ledger(b)
        _dock_settings(b, "Brush Settings")
    finally:
        _back(b)


def test_the_docks_tool_tab_follows_the_main_image_editors_mode(b):
    """The dock's Tool tab stays open while the main Image Editor goes from UV to Paint: its
    sections follow (Brush Settings comes; the host is the dock's Properties editor, whose own
    context does not change, interface's review 12-12)."""
    _main(b)
    opened = not b.dock_tabs()
    try:
        if opened:
            b.tap(b.one(text="Properties", cls="SKToggleButton"))
        b.tap(b.wait_for(text="Tool", cls="SKTabButton"))
        names = lambda: [v.text for v in b.find(cls="SKSectionHeader", shown=False)]
        b.wait_until(lambda: "Active Tool" in names(), timeout=5.0,
                     what="Active Tool in the dock (%r)" % names())
        assert "Brush Settings" not in names(), names()
        b.py("bpy.ops.object.mode_set(mode='OBJECT')\n" + MODE +
             "_a.spaces.active.ui_mode = 'PAINT'\n_a.tag_redraw()\nresult = 1\n")
        b.wait_until(lambda: "Brush Settings" in names(), timeout=5.0,
                     what="Brush Settings in the dock after Paint (%r)" % names())
    finally:
        if opened and b.dock_tabs():
            b.tap(b.one(text="Properties", cls="SKToggleButton"))
            time.sleep(0.6)
        _back(b)
