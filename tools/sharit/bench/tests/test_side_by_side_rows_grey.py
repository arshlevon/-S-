# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, found with rule 25's Puck Style) A row whose choices stand side by side
greys as every other row does.

Blender greys a row by `active = False`: dimmed, still editable. The native row's holder
(`SHEnumAdaptive`) is no control, so the state never reached its segments and none of these rows
greyed, in the whole app. One of them, away from the puck's popover: the Decimate modifier's
Symmetry axis (`MOD_decimate.cc`: `sub->active_set(use_symmetry)`, then `symmetry_axis` with
`ITEM_R_EXPAND`)."""

import test_modifiers as tm
import test_visibility_rows as vr

ADD = ("_o = bpy.data.objects['Cube']\n"
       "bpy.context.view_layer.objects.active = _o\n"
       "_o.select_set(True)\n"
       "_m = _o.modifiers.new('Decimate', 'DECIMATE')\n"
       "_m.use_symmetry = False\n"
       "_m.symmetry_axis = 'X'")
MOD = "bpy.data.objects['Cube'].modifiers['Decimate']."


def _axis(b):
    card = tm.card_of(b, "Decimate")
    found = [v for v in b.find(cls="SKSegmentedControl", inside=card)
             if v.text in ("Axis", "Symmetry Axis", "Symmetry") and v.reachable]
    assert found, "no axis choices side by side in Decimate's card: %r" % [
        (v.cls, v.text) for v in b.find(inside=card) if v.get("ctl")]
    return found[0]


def test_decimates_symmetry_axis_greys_until_symmetry_is_on_and_still_takes_a_tap(b):
    b.reset()
    b.py(ADD)
    try:
        tm.open_modifiers_tab(b)
        b.wait_until(lambda: vr._dimmed(_axis(b)), timeout=6.0,
                     what="the axis greyed with Symmetry off")
        x, y, w, h = _axis(b).frame
        b.tap((x + w * 5.0 / 6.0, y + h / 2.0), settle=0.6)
        b.wait_until(lambda: b.py("result = " + MOD + "symmetry_axis") == "Z", timeout=5.0,
                     what="Z picked on the greyed row")
        b.py(MOD + "use_symmetry = True")
        b.wait_until(lambda: not vr._dimmed(_axis(b)), timeout=6.0,
                     what="the axis bright with Symmetry on")
    finally:
        b.py("_o = bpy.data.objects['Cube']\n_o.modifiers.clear()")
