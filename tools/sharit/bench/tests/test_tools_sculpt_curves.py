# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The Curves Sculpt tools in Touch, one test per tool, made from Blender's tool system and
keymaps (`tool_tests.py`; the list: `tool_lists/sculpt_curves.json`).

The scene: the default cube made larger so it fills the middle of the view, with Blender's Empty
Hair bound to it (Add > Curves > Empty Hair) and a grid of short curves made by script standing out
of its front, toward the view (set up, not under test), in Curves Sculpt. A tap lands on the
curves; a drag is a bent path across them, so a brush combs, cuts, grows or adds to them."""

import time

import tool_tests
import test_audit_probe as probe

HAIR = ("bpy.ops.object.select_all(action='DESELECT')\n"
        "ob.select_set(True)\nbpy.context.view_layer.objects.active = ob\n"
        "bpy.ops.object.curves_empty_hair_add()\n"
        "_h = bpy.context.object\n_c = _h.data\n"
        "_c.add_curves([4] * 144)\n"
        "for _i in range(144):\n"
        "    _x = -0.8 + 1.6 * (_i % 12) / 11.0\n"
        "    _z = -0.8 + 1.6 * (_i // 12) / 11.0\n"
        "    for _j in range(4):\n"
        "        _c.points[_i * 4 + _j].position = (_x, -1.0 - 0.12 * _j, _z)\n"
        "_c.update_tag()\n")

MAKE = "ob.scale = (2.4, 2.4, 2.4)\n" + HAIR

FINGERPRINT = r'''
import bpy
_o = bpy.context.object
_c = _o.data
_pos = 0.0
for _p in _c.points:
    _v = _p.position
    _pos += abs(_v[0]) + 2.0 * abs(_v[1]) + 3.0 * abs(_v[2])
_sel = _c.attributes.get(".selection")
_s = None
if _sel is not None:
    _s = round(sum(float(d.value) for d in _sel.data), 3)
_rad = _c.attributes.get("radius")
result = {"positions": round(_pos, 3), "counts": [len(_c.curves), len(_c.points)],
          "selection": [_c.selection_domain, _s],
          "radius": round(sum(d.value for d in _rad.data), 4) if _rad else None,
          "object": [round(v, 4) for v in list(_o.location) + list(_o.rotation_euler) + list(_o.scale)],
          "cursor": [round(v, 4) for v in bpy.context.scene.cursor.location]}
_an = bpy.context.scene.annotation
result["annotations"] = 0 if _an is None else sum(
    len(_f.strokes) for _l in _an.layers for _f in _l.frames)
'''


# Where the curves are in the view, as a fraction of it (y down from the top): the default view
# looks at the cube from the front right, so its front face, where the curves are, is left of and
# below the view's middle.
WHERE_HAIR = r'''
import bpy
from bpy_extras import view3d_utils
_o = bpy.context.object
_a = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
_r = next(r for r in _a.regions if r.type == 'WINDOW')
_m = sum((_o.matrix_world @ _p.position for _p in _o.data.points), start=_o.matrix_world.translation * 0) / len(_o.data.points)
_s = view3d_utils.location_3d_to_region_2d(_r, _a.spaces[0].region_3d, _m)
result = [_s.x / _r.width, 1.0 - _s.y / _r.height]
'''


def _at_hair(b):
    """A drag's start so that its bent path crosses the curves' middle."""
    x, y = b.py(WHERE_HAIR)
    return (x - 0.05, y - 0.04)


def _open(b):
    b.py(probe.SETUP_3D % {"make": probe._indent(MAKE), "mode": "SCULPT_CURVES", "after": probe._indent("pass\n")})
    time.sleep(1.0)
    b.views()


def _close(b):
    b.key("ESC")
    b.py(probe.SETUP_3D % {"make": probe._indent("pass\n"), "mode": "", "after": probe._indent("pass\n")})


MODE = tool_tests.Mode(
    key="sculpt_curves", context_mode="SCULPT_CURVES", open=_open, close=_close,
    brush_keymaps=("Sculpt Curves",), fingerprint=FINGERPRINT,
    tap=(0.50, 0.50), drag=((0.44, 0.46), (0.56, 0.50), (0.45, 0.55)),
    # Comb and Delete work the curves under the drag (Add and Density work the surface).
    start={t: _at_hair for t in ("builtin.brush", "builtin_brush.delete")},
    # An undo step alone does not prove a brush worked (the master's rule 3).
    changes={"builtin.brush": ("positions",), "builtin_brush.add": ("counts",),
             "builtin_brush.delete": ("counts",), "builtin_brush.density": ("counts",),
             "builtin_brush.selection_paint": ("selection",),
             "builtin.annotate": ("annotations",), "builtin.annotate_line": ("annotations",)})

tool_tests.make(MODE, globals())


# -=S=- (usd, 12-23, A35) Annotate Line was expected to fail until 12-23: its keymap item is a
# CLICK_DRAG, so the press went to `sculpt_curves.brush_stroke`, which had no tool poll, and the
# brush took the drag. Blender 5.3 on the Mac still does that; ours now checks, as Grease Pencil's
# strokes do (`sculpt_curves_brush_stroke_poll`).

def _by_mouse(b, ident):
    """The tool's own test (same scene, same judging) with a mouse's straight left drag."""
    data = MODE.listed()
    tool = next(t for t in data["tools"] if t["id"] == ident)
    b.reset("TOUCH")
    MODE.open(b)
    try:
        b.pencil_path = lambda points, ms=600, settle=0.3, **kw: b.mouse_drag(
            points[0], points[1], ms=ms, settle=settle)
        try:
            print("MOUSE", tool_tests.run_tool(b, MODE, tool, data))
        finally:
            del b.pencil_path
    finally:
        MODE.close(b)


def test_annotate_line_draws_with_a_mouse_and_combs_nothing(b):
    before = []
    pick = tool_tests.pick

    def pick_then_look(b, tool, tools):
        how = pick(b, tool, tools)
        before.append(b.py(FINGERPRINT)["positions"])
        return how

    tool_tests.pick = pick_then_look
    close = MODE.close
    after = []
    MODE.close = lambda b: (after.append(b.py(FINGERPRINT)["positions"]), close(b))
    try:
        _by_mouse(b, "builtin.annotate_line")
    finally:
        tool_tests.pick, MODE.close = pick, close
    assert before == after, "the drag moved the curves: %r -> %r" % (before, after)
