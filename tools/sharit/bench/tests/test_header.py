# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Every button of the window's bar and the 3D view's floating row that opens a menu or a popup:
a tap opens it, natively, with what it should hold; a tap on the empty 3D view closes it, and
that tap does nothing else (the selection, the mode and the scene's objects stay)."""

import time

# The button's name: something its menu or popup must show.
POPUPS = {
    "SHARiT": "About SHARiT",
    "New": "General",
    "Import": "Wavefront OBJ (.obj)",
    "Export": "Wavefront OBJ (.obj)",
    "Menus": "Statistics...",
    "Layout": "Geometry Nodes",
    "Scene": "Scene",
    "Render": "Render Image",
    "Help": "Blender Manual",
    "View, Select, Add, Object": "Select",
    "Transform Orientation": "Gimbal",
    "Transform Orientations": "Create Orientation",
    "Pivot Point": "Median Point",
    "Snapping": "Snap Target",
    "Proportional Editing Falloff": "Inverse Square",
    "Proportional Editing options": "Proportional Size",
    "Selectability & Visibility": "Mesh",
    "Gizmos": "Viewport Gizmos",
    "Overlays": "Viewport Overlays",
    # The shading types button is named by `View3DShading.type` ("Viewport Shading"), the popover
    # by `VIEW3D_PT_shading`'s label ("Shading"); the popover is known by its Lighting subpanel
    # (`VIEW3D_PT_shading_lighting`), since its own "Viewport Shading" line is also the button's name.
    "Viewport Shading": "Material Preview",
    "Shading": "Lighting",
    "Editors": "Timeline",
}

STATE = ("result = [bpy.context.mode, sorted(o.name for o in bpy.data.objects), "
         "sorted(o.name for o in bpy.context.selected_objects), "
         "bpy.context.window.workspace.name, bpy.data.filepath]")


def _popups(b):
    return [v for v in b.views() if v.cls in b.POPUP_CLASSES]


def _make(name, holds):
    def test(b):
        before = b.py(STATE)
        b.tap(b.one(text=name, cls="SKButton"))
        b.wait_for(text=holds)
        assert _popups(b), "%s opened something that is not a native popup" % name
        drawn = [blk for blk in b.blender_ui() if blk.get("buttons") and blk.get("region") != "TEMPORARY"]
        assert not drawn, "Blender-drawn buttons show with %s open: %r" % (name, drawn[:2])
        b.tap(b.view3d_point(0.4, 0.85))
        b.wait_until(lambda: not _popups(b), what="%s closing on a tap outside" % name)
        time.sleep(0.5)  # (Blender's next turns: what the tap did besides, if anything.)
        assert b.py(STATE) == before, "the tap that closed %s also changed: %r, was %r" % (
            name, b.py(STATE), before)
        # And the interface is there again: another popup opens.
        b.tap(b.one(text="Mode", cls="SKButton"))
        b.wait_for(cls="SKMenuPopover")
        b.tap(b.view3d_point(0.4, 0.85))
        b.wait_until(lambda: not _popups(b), what="the mode list closing")
    test.__name__ = "test_%s_opens_and_closes" % (
        name.lower().replace(", ", "_").replace(" & ", "_").replace(" ", "_"))
    test.__doc__ = "%s: opens natively with %r, a tap outside closes it and does nothing else." % (name, holds)
    return test


for _name, _holds in POPUPS.items():
    _t = _make(_name, _holds)
    globals()[_t.__name__] = _t
