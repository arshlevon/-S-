# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Grease Pencil Edit Mode pie's Stroke Actions (the user, 12-13: "A: common ones"): the common
operations of Blender's Stroke menu (`VIEW3D_MT_edit_greasepencil_stroke`) in a palette of the
Edit Mode pie, as the modeling pie has the Mesh menu's in its Mesh palette. Where the menu opens a
sub-menu (Simplify, Join, Set Caps) its items are the slot's entries, fanned out behind it.

Each test draws two lines with the Pencil in the 2D Animation template, goes to Edit Mode (Blender's
own operator; set up, not under test) with its pie as it ships, selects (set up), and then for each
entry of one slot: picks it in the pie as a person does, with a finger, and judges by the drawing.
The drawing changes, and it is what Blender's own operator (the menu's entry: its idname and the
same values) makes of the same strokes, read whole: every attribute of every stroke and point and
the strokes' extents. One undo takes it back. The manual: `grease_pencil/modes/edit/stroke_menu.rst`.
"""

import time

import test_gpencil_pie as dp
import test_gpencil_pie_modes as pm
import test_pie as pie

PALETTE = "Stroke Actions"

# The slots of Stroke Actions as they ship: (the slot's own entry, [(entry, idname, props), ...]),
# each entry the Stroke menu's own (`space_view3d.py`, `VIEW3D_MT_edit_greasepencil_stroke`; Simplify's
# items from `GREASE_PENCIL_MT_stroke_simplify`, Join's and Set Caps' from their operators' enums).
SLOTS = (
    ("Subdivide", [("Subdivide", "grease_pencil.stroke_subdivide", {})]),
    ("Simplify Fixed", [("Simplify Fixed", "grease_pencil.stroke_simplify", {"mode": "FIXED"}),
                        ("Simplify Adaptive", "grease_pencil.stroke_simplify", {"mode": "ADAPTIVE"}),
                        ("Simplify Sample", "grease_pencil.stroke_simplify", {"mode": "SAMPLE"}),
                        ("Simplify Merge", "grease_pencil.stroke_simplify", {"mode": "MERGE"})]),
    ("Join Strokes", [("Join Strokes", "grease_pencil.join_selection", {"type": "JOINSTROKES"}),
                      ("Split and Copy", "grease_pencil.join_selection", {"type": "SPLITCOPY"}),
                      ("Split", "grease_pencil.join_selection", {"type": "SPLIT"})]),
    ("Close", [("Close", "grease_pencil.cyclical_set", {"type": "CLOSE"}),
               ("Switch Direction", "grease_pencil.stroke_switch_direction", {})]),
    ("Caps Rounded", [("Caps Flat", "grease_pencil.caps_set", {"type": "FLAT"}),
                      ("Caps Rounded", "grease_pencil.caps_set", {"type": "ROUND"}),
                      ("Toggle Start Cap", "grease_pencil.caps_set", {"type": "START"}),
                      ("Toggle End Cap", "grease_pencil.caps_set", {"type": "END"})]),
    ("Outline", [("Outline", "grease_pencil.outline", {}),
                 ("Set Uniform Thickness", "grease_pencil.set_uniform_thickness", {})]),
)
SHOWN = [slot for slot, _ in SLOTS]

# The drawing, whole: per layer with a frame here, the strokes' extents and every attribute's
# values (rounded), sorted by name.
SNAP = r'''
_o = bpy.context.object
def _v(x):
    for _k in ('value', 'vector', 'color'):
        if hasattr(x, _k):
            _y = getattr(x, _k)
            return [round(float(c), 5) for c in _y] if hasattr(_y, '__len__') else round(float(_y), 5)
    return None
_out = {}
for _l in _o.data.layers:
    _f = _l.current_frame()
    if _f is None:
        continue
    _d = _f.drawing
    _out[_l.name] = {'offsets': [o.value for o in _d.curve_offsets],
                     'attributes': {a.name: (a.domain, [_v(x) for x in a.data])
                                    for a in sorted(_d.attributes, key=lambda a: a.name)}}
result = _out
'''

# (Set up, not under test.) Everything selected; for Split, the first half of each stroke (Join's
# operator acts only on two or more selected runs of points, `grease_pencil_join_selection_exec`);
# for Simplify Merge, the strokes first subdivided densely (Merge joins points closer than its
# distance, 0.01, which a drawn line's points are not).
SELECT_ALL = (pm.g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                          "    bpy.ops.grease_pencil.select_all('EXEC_DEFAULT', True, action='SELECT')\n")
SELECT_HALF = (pm.g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                           "    bpy.ops.grease_pencil.select_all('EXEC_DEFAULT', True, action='DESELECT')\n"
                           "_d = bpy.context.object.data.layers.active.current_frame().drawing\n"
                           "for _st in _d.strokes:\n"
                           "    _pts = list(_st.points)\n"
                           "    for _p in _pts[:len(_pts) // 2]:\n"
                           "        _p.select = True\n"
                           "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                           "    bpy.ops.ed.undo_push(message='select half')\n")
DENSE = (SELECT_ALL + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                      "    bpy.ops.grease_pencil.stroke_subdivide('EXEC_DEFAULT', True, number_cuts=12)\n")
UNDO = (pm.g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                    "    bpy.ops.ed.undo()\n")


def _blender(b, idname, props):
    """Blender's own operator on the drawing, as the Stroke menu's entry runs it (in the 3D view,
    its values set, with its undo step as a menu's click has: `bpy.ops`' second argument); then
    undone again."""
    group, name = idname.split(".")
    b.py(pm.g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                     "    bpy.ops.%s.%s('EXEC_DEFAULT', True%s)\n" % (
                         group, name, "".join(", %s=%r" % kv for kv in sorted(props.items()))))
    time.sleep(0.3)
    made = b.py(SNAP)
    b.py(UNDO)
    time.sleep(0.3)
    return made


def _same(a, c, tol=1e-4):
    """The two drawings are the same (values within `tol`)."""
    if isinstance(a, dict) and isinstance(c, dict):
        return a.keys() == c.keys() and all(_same(a[k], c[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(c, (list, tuple)):
        return len(a) == len(c) and all(_same(x, y, tol) for x, y in zip(a, c))
    if isinstance(a, float) or isinstance(c, float):
        return abs(float(a) - float(c)) <= tol
    return a == c


def _to_palette(b, where):
    """The pie open (the squeeze) on Stroke Actions (L1, palette by palette, as a person does)."""
    pie._open_by_squeeze(b, where)
    b.gamepad()
    for _ in range(6):
        if "Subdivide" in pie._names(b):
            break
        b.gamepad(buttons=("l1",))
        time.sleep(0.5)
    b.gamepad_off()
    assert "Subdivide" in pie._names(b), "no Stroke Actions palette: %r" % (pie._names(b),)


def _pick(b, where, under, name):
    """`name` picked in Stroke Actions with a finger: a tap on the slot's own entry, or for an
    entry behind it, a finger down on the slot sliding onto it (`dp._behind` reads its place)."""
    _to_palette(b, where)
    if name == under:
        pie._tap(b, name)
    else:
        to = dp._behind(b, under, name)
        slot = pie._entry(b, under).center
        samples = [(0, 1, "b", slot[0], slot[1]), (120, 1, "m", slot[0], slot[1])]
        for i in range(1, 11):
            t = i / 10.0
            samples.append((120 + int(200 * t), 1, "m",
                            slot[0] + (to[0] - slot[0]) * t, slot[1] + (to[1] - slot[1]) * t))
        samples += [(400, 1, "m", to[0], to[1]), (450, 1, "e", to[0], to[1])]
        b.touch(samples)
    b.wait_gone(cls=pie.PIE)
    time.sleep(0.5)


def _slot(slot):
    """A test (both styles) of every entry of one slot of Stroke Actions."""
    under, entries = next(s for s in SLOTS if s[0] == slot)

    def check(b, style):
        def body(b, where):
            for name, idname, props in entries:
                b.py(SELECT_HALF if name == "Split" else DENSE if name == "Simplify Merge" else SELECT_ALL)
                time.sleep(0.3)
                before = b.py(SNAP)
                made_by_blender = _blender(b, idname, props)
                assert _same(b.py(SNAP), before), "%s: Blender's own run did not undo" % name
                assert not _same(made_by_blender, before), "%s: Blender's own changes nothing here" % name
                _pick(b, where, under, name)
                after = b.py(SNAP)
                assert not _same(after, before), "%s picked in the pie changed nothing" % name
                assert _same(after, made_by_blender), (
                    "%s picked in the pie is not what Blender's %s makes" % (name, idname))
                b.py(UNDO)
                time.sleep(0.4)
                assert _same(b.py(SNAP), before), "%s: one undo did not take it back" % name
        pm._run(b, "EDIT", "EDIT_GREASE_PENCIL", "Tweak", body, lines=(0.35, 0.55))
    check.__doc__ = ("%s in Stroke Actions, picked with a finger, does what Blender's Stroke menu "
                     "entry does to the same strokes (%s), and one undo takes it back." % (
                         slot, ", ".join(n for n, _, _ in entries)))
    check.__name__ = "_" + slot.lower().replace(" ", "_") + "_slot_is_blenders_stroke_menu"
    pm._both(check)
    for tag in ("touch", "sharit"):
        name = "test_%s_%s" % (check.__name__.lstrip("_"), tag)
        globals()[name] = pm.__dict__.pop(name)


for _slot_name in SHOWN:
    _slot(_slot_name)


@pm._both
def _stroke_actions_is_the_fourth_palette_with_six_slots(b, style):
    """Stroke Actions is the Edit Mode pie's fourth palette (after Select, Transform, Stroke): six
    slots, Subdivide, Simplify, Join, Close, Set Caps, Outline in front."""
    def body(b, where):
        _to_palette(b, where)
        shown = [n for n in pie._names(b) if n]
        assert sorted(shown) == sorted(SHOWN), shown
    pm._run(b, "EDIT", "EDIT_GREASE_PENCIL", "Tweak", body)


for _name in [n for n in pm.__dict__ if n.startswith("test_stroke_actions_is_the_fourth")]:
    globals()[_name] = pm.__dict__.pop(_name)
