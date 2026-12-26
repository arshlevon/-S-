# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- Grease Pencil Vertex Paint's tools in Touch, one test per tool, made from Blender's tool
system and keymaps (`tool_tests.py`; the list: `tool_lists/vertex_grease_pencil.json`).

The scene: the 2D Animation template (Blender's own) with a closed square and a line drawn by the
Pencil in Draw Mode, as Draw Mode's tool tests draw them, cut into more points with striped colors
and weights (`test_tools_sculpt_grease_pencil.SCENE`; set up, not under test), then Vertex Paint.
A tap lands on the square's left side; a drag is a bent path that starts inside the square,
crosses its right side and comes back, so a brush works the strokes and a lasso encloses one."""

import copy
import os

import tool_tests
import test_gpencil_strokes as g
import test_tools_gpencil_draw as draw
import test_tools_sculpt_grease_pencil as sgp

# What a Vertex Paint tool can change: the strokes (their points' places, radii, strengths and
# colors), what is selected, the vertex groups, the 3D cursor.
FINGERPRINT = r'''
import bpy
_o = bpy.context.object
_strokes, _selected = [], 0
_pos = _rad = _str = _col = _col2 = 0.0
for _layer in _o.data.layers:
    _frame = _layer.current_frame()
    if _frame is None:
        continue
    _d = _frame.drawing
    for _st in _d.strokes:
        _strokes.append([len(_st.points), _st.material_index])
        for _p in _st.points:
            _pos += abs(_p.position[0]) + 2.0 * abs(_p.position[1]) + 3.0 * abs(_p.position[2])
            _rad += _p.radius
            _str += _p.opacity
            _col += sum(_p.vertex_color)
            _col2 += sum(c * c for c in _p.vertex_color)
    _sel = _d.attributes.get(".selection")
    if _sel is not None:
        _selected += sum(1 for v in _sel.data if v.value)
result = {"strokes": _strokes, "selected": _selected,
          "points": [round(_pos, 3), round(_rad, 4), round(_str, 4)], "colors": [round(_col, 4), round(_col2, 4)],
          "groups": [g.name for g in _o.vertex_groups],
          "cursor": [round(v, 4) for v in bpy.context.scene.cursor.location]}
'''

def _open(b):
    sgp.open_in(b, "VERTEX_GREASE_PENCIL")


MODE = tool_tests.Mode(
    key="vertex_grease_pencil", context_mode="VERTEX_GREASE_PENCIL", open=_open, close=g._close,
    brush_keymaps=('Grease Pencil Vertex Paint',), fingerprint=FINGERPRINT,
    tap=draw.MODE.tap, drag=draw.MODE.drag,
    # An undo step alone does not prove a brush worked (the master's rule 3).
    changes={t: ("colors",) for t in ("builtin.brush", "builtin_brush.blur", "builtin_brush.average", "builtin_brush.smear", "builtin_brush.replace")})

tool_tests.make(MODE, globals())


# -=S=- (usd, 12-23, A35) Smear was expected to fail until 12-23, from its test's drag. It pulls
# colors along a stroke, near where the drag starts; across a stroke there is no color beside it to
# pull, and nothing changes. The same line and drags in Blender 5.3 on the Mac and here (a 50 px
# brush, a line of 200 points): along it 10 and 12 points change, across it none in either. So
# its drag is straight along the square's bottom side and back.
SMEAR = copy.copy(MODE)
SMEAR.drag = ((0.36, 0.62), (0.44, 0.62), (0.36, 0.62))


def _smear(b, mouse=False):
    data = MODE.listed()
    tool = next(t for t in data["tools"] if t["id"] == "builtin_brush.smear")
    b.reset("TOUCH")
    MODE.open(b)
    try:
        if mouse:  # (After the set-up, which draws its strokes with the Pencil.)
            b.pencil_path = lambda points, ms=600, settle=0.3, **kw: b.mouse_drag(
                points[0], points[1], ms=ms, settle=settle)
        return tool_tests.run_tool(b, SMEAR, tool, data)
    finally:
        b.__dict__.pop("pencil_path", None)
        MODE.close(b)


def test_tools_vertex_grease_pencil_builtin_brush_smear(b):
    """Smear (builtin_brush.smear): a Pencil's drag along a stroke changes its colors."""
    line = _smear(b)
    record = os.environ.get("SHARIT_TOOLS_OUT")
    if record:
        with open(record, "a") as f:
            f.write(line + "\n")


def test_smear_changes_colors_with_a_mouse(b):
    print("MOUSE", _smear(b, mouse=True))
