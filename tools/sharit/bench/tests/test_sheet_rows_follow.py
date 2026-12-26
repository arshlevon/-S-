# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25) An operator's settings sheet shows the rows its settings call for.

Blender draws a dialog again after every change, so Edit Property shows the settings of the Type
just chosen and New Image hides Color for a grid. The native sheet kept the rows it opened with.
It now makes them again when they differ (`settings_tick`, sharit_popups.mm); a sheet whose rows
depend on nothing must stay as it was: eleven of those are here."""

import time

import test_operator_dialogs_native as dialogs
from test_operator_dialogs_native import CUBE, _call, _cancel, _set, _sheet, _sheet_opens
import test_core as core


def test_a_dialogs_rows_follow_its_setting(b):
    """New Image: Color goes when the image is a grid, and comes back. Edit Property: another
    Type has other settings."""
    b.reset()
    b.py(CUBE)
    _call(b, "VIEW_3D", "image.new")
    _sheet_opens(b, "New Image")
    assert "color" in _sheet(b).lower(), _sheet(b)
    _set(b, "generated_type", "UV_GRID")
    b.wait_until(lambda: ", color," not in _sheet(b) and "rows shown" in _sheet(b), timeout=5.0,
                 what="Color gone (%r)" % _sheet(b))
    _set(b, "generated_type", "BLANK")
    b.wait_until(lambda: ", color," in _sheet(b), timeout=5.0, what="Color back")
    _cancel(b)
    _call(b, "VIEW_3D", "wm.properties_edit", ", data_path='object', property_name='bench'")
    _sheet_opens(b, "Edit Property")
    assert "min_float" in _sheet(b), _sheet(b)
    _set(b, "property_type", "INT")
    b.wait_until(lambda: "min_int" in _sheet(b) and "min_float" not in _sheet(b), timeout=5.0,
                 what="the whole number's settings (%r)" % _sheet(b))
    assert core._header_step(b, "settings:ok") == "pressed"
    b.wait_until(lambda: b.py("result = type(bpy.data.objects['Cube']['bench']).__name__")
                 == "int", timeout=5.0, what="the property an int")


# Operator, arguments, the setting changed, its value.
OBJECT = (
    ("geometry.attribute_add", "", "name", "Bench A"),
    ("geometry.color_attribute_add", "", "name", "Bench B"),
    ("geometry.attribute_convert", "", "domain", "FACE"),
    ("outliner.orphans_purge", "", "do_linked_ids", "0"),
    ("object.select_pattern", "", "pattern", "Cam*"),
    ("nla.bake", "", "step", "3"),
)
EDIT = (
    ("uv.smart_project", "", "island_margin", "0.1"),
    ("uv.lightmap_pack", "", "PREF_BOX_DIV", "20"),
    ("uv.follow_active_quads", "", "mode", "EVEN"),
)
IMAGE = (
    ("image.resize", "", "all_udims", "1"),
    ("image.tile_add", "", "count", "2"),
)


def _stay(b, ui_type, sheets):
    """Each sheet's rows after a change: the same rows, still shown."""
    wrong = []
    for op, args, prop, value in sheets:
        _call(b, ui_type, op, args)
        _sheet_opens(b, op)
        time.sleep(0.6)
        before = _sheet(b)
        if prop not in before:
            wrong.append("%s: no %s in %s" % (op, prop, before))
        else:
            _set(b, prop, value)
            time.sleep(1.2)
            if _sheet(b) != before:
                wrong.append("%s: %s, was %s" % (op, _sheet(b), before))
        _cancel(b)
    assert not wrong, "; ".join(wrong)


def test_object_modes_sheets_that_depend_on_nothing_stay(b):
    b.reset()
    b.py(CUBE)
    _stay(b, "VIEW_3D", OBJECT)


def test_edit_modes_sheets_that_depend_on_nothing_stay(b):
    b.reset()
    b.py(CUBE + "bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')")
    _stay(b, "VIEW_3D", EDIT)


def test_the_image_editors_sheets_that_depend_on_nothing_stay(b):
    dialogs._drawer_as(b, "IMAGE_EDITOR")
    b.py(CUBE)
    b.py("for _a in bpy.context.window_manager.windows[0].screen.areas:\n"
         "    if _a.ui_type == 'IMAGE_EDITOR':\n"
         "        _a.spaces.active.image = bpy.data.images['Tiles']\nresult = 1")
    _stay(b, "IMAGE_EDITOR", IMAGE)
