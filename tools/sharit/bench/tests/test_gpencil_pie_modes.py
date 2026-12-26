# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Grease Pencil's pies in Sculpt Mode, Weight Paint, Vertex Paint and Edit Mode (the user, 12-09:
"a pie menu for grease pencil ... in like 2d animation or other layouts that use grease pencil";
Draw Mode's is `test_gpencil_pie.py`'s). Each mode has its own pie, with what Blender ships for
it: the mode's brushes (`assets/brushes/essentials_brushes-gp_sculpt.blend`, `-gp_weight`,
`-gp_vertex`) and, in Edit Mode, the toolbar's tools (`space_toolsystem_toolbar.py`,
`'EDIT_GREASE_PENCIL'`). The doors and the rules are the sculpt pie's.

A test draws its lines with the Pencil in the 2D Animation template, goes to the mode (set up,
by Blender's own operator) and judges by the drawing. What a brush does is the manual's:
- `grease_pencil/modes/sculpting/brushes.rst`: Smooth "Eliminates irregularities ... by smoothing
  the positions of the points"; Thickness "Increase or decrease the points thickness in the area
  of the drawing within the brush's influence".
- `grease_pencil/modes/weight_paint/brushes.rst`: Paint "Paints a specified weight over the
  strokes"; `tool_settings/brush.rst`: Weight, "The weight ... to be used by the brush".
- `grease_pencil/modes/vertex_paint/brushes.rst`: Paint "Paints a specified color over the
  object"; Replace "Change the color only to the stroke points that already have a color
  applied".
In Edit Mode decision 41 holds as in a mesh's: with a tool that is not a selection tool the
squeeze goes back to the selection tool, and the pie opens with a selection tool active.
"""

import time

import test_gpencil_pie as dp
import test_gpencil_strokes as g
import test_pie as pie

MODE = "result = bpy.context.mode\n"

# Per stroke of the drawing: its points' largest radius, its length along its points, how many
# of its points carry a vertex colour, and the weights of the vertex group "Group" on it.
DRAWN = r'''
_o = bpy.context.object
# The weights of the vertex group "Group" per layer, read by Geometry Nodes' Named Attribute,
# which sees vertex groups by name (Python's `drawing.attributes` does not list them), stored as
# a plain attribute on the evaluated object; the modifier is taken off again.
_weights_of = {}
if 'Group' in _o.vertex_groups:
    _ng = bpy.data.node_groups.get('_sharit_read_w')
    if _ng is None:
        _ng = bpy.data.node_groups.new('_sharit_read_w', 'GeometryNodeTree')
        _ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        _ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        _gi = _ng.nodes.new('NodeGroupInput')
        _go = _ng.nodes.new('NodeGroupOutput')
        _na = _ng.nodes.new('GeometryNodeInputNamedAttribute')
        _na.data_type = 'FLOAT'
        _na.inputs['Name'].default_value = 'Group'
        _st = _ng.nodes.new('GeometryNodeStoreNamedAttribute')
        _st.data_type = 'FLOAT'
        _st.domain = 'POINT'
        _st.inputs['Name'].default_value = 'w_read'
        _ng.links.new(_gi.outputs[0], _st.inputs['Geometry'])
        _ng.links.new(_na.outputs['Attribute'], _st.inputs['Value'])
        _ng.links.new(_st.outputs['Geometry'], _go.inputs[0])
    _m = _o.modifiers.new('_sharit_read_w', 'NODES')
    _m.node_group = _ng
    try:
        _dg = bpy.context.evaluated_depsgraph_get()
        _dg.update()
        for _el in _o.evaluated_get(_dg).data.layers:
            _ef = _el.current_frame()
            _ea = _ef.drawing.attributes.get('w_read') if _ef else None
            if _ea is not None:
                _weights_of[_el.name] = [v.value for v in _ea.data]
    finally:
        _o.modifiers.remove(_m)
_out = []
for _layer in _o.data.layers:
    _frame = _layer.current_frame()
    if _frame is None:
        continue
    _d = _frame.drawing
    _w = _weights_of.get(_layer.name)
    _at = 0
    for _st in _d.strokes:
        _pts = list(_st.points)
        _n = len(_pts)
        _len = sum((_pts[i + 1].position - _pts[i].position).length for i in range(_n - 1))
        # How far its points sit from the straight chord between its ends, on average.
        _c0, _c1 = _pts[0].position, _pts[-1].position
        _ax = (_c1 - _c0).normalized() if (_c1 - _c0).length > 0 else None
        _wig = (sum(((_p.position - _c0) - _ax * (_p.position - _c0).dot(_ax)).length
                    for _p in _pts) / _n) if _ax is not None else 0.0
        _out.append({'points': _n, 'radius': max(p.radius for p in _pts), 'length': _len,
                     'off_chord': _wig,
                     'coloured': sum(1 for p in _pts if p.vertex_color[3] > 0.01),
                     'weights': ([round(_w[_at + i], 3) for i in range(_n)]
                                 if _w is not None else None),
                     'selected': sum(1 for p in _pts if p.select)})
        _at += _n
result = _out
'''

SCULPT = ("Smooth", "Thickness", "Strength", "Randomize", "Grab", "Twist", "Clone")
WEIGHT = ("Paint", "Blur", "Average", "Smear")
VERTEX = ("Paint", "Blur", "Average", "Smear", "Replace")
EDIT = (("Tweak", "Select Box", "Select Lasso", "Select Circle"),
        ("Move", "Rotate", "Scale", "Radius", "Bend", "Shear"),
        ("Pen", "Interpolate", "Gradient"),
        # -=S=- (sculpt, 12-14) Stroke Actions, the Stroke menu's common operations (the user, 12-13:
        # "A: common ones"; `test_gpencil_pie_stroke_actions.py` tests each one).
        ("Subdivide", "Simplify Fixed", "Join Strokes", "Close", "Caps Rounded", "Outline"))
EVERY = set(SCULPT) | set(WEIGHT) | set(VERTEX) | set(n for names in EDIT for n in names) | \
    set(dp.DRAW_SLOTS)

def _both(fn):
    """One test in each interface style: `test_<name>_touch` and `test_<name>_sharit`."""
    for style, tag in dp.s.STYLES:
        def test(b, _style=style):
            fn(b, _style)
        test.style = style
        test.__doc__ = fn.__doc__
        test.__name__ = "test_%s_%s" % (fn.__name__.lstrip("_"), tag)
        globals()[test.__name__] = test
    return fn


def _names(b):
    """The pie's entries (a palette with fewer entries than slots shows its empty slots too)."""
    return sorted(n for n in pie._names(b) if n in EVERY)


def _zigzag(b, fy):
    """A Pencil zigzag across the view at height `fy`, its points within a size-50 brush's
    reach of the straight line `_along` follows."""
    points = [b.view3d_point(0.3 + 0.04 * i, fy + (0.015 if i % 2 else -0.015)) for i in range(11)]
    b.pencil_path(points, ms=1100, pressure=1.0)
    time.sleep(0.5)


def _run(b, mode, context, first, body, lines=(0.4,), zigzag=False):
    """The 2D Animation template with a Pencil line at each height of `lines` (a zigzag one with
    `zigzag`), then `mode` (Blender's own operator; set up, not under test) with its pie as it
    ships (`first`: an entry of its first palette); `body(b, where)`."""
    g._open(b)
    where = b.view3d_point(0.5, 0.5)
    try:
        for fy in lines:
            if zigzag:
                _zigzag(b, fy)
            else:
                dp._line(b, fy)
        assert len(b.py(DRAWN)) == len(lines), b.py(DRAWN)
        b.py(g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                      "    bpy.ops.object.mode_set(mode=%r)\n" % mode)
        b.wait_until(lambda: b.py(MODE) == context, what="%s (it is %r)" % (context, b.py(MODE)))
        time.sleep(0.6)
        pie._open_by_squeeze(b, where)
        b.held_menu(pie._centre(b), pick="Reset to Defaults")
        b.wait_until(lambda: first in pie._names(b), what="the pie as it ships (%r)" % (pie._names(b),))
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_gone(cls=pie.PIE)
        body(b, where)
        assert b.py(MODE) == context, b.py(MODE)
    finally:
        b.gamepad_off()
        try:
            if pie._pie(b) is not None:
                b.pencil_squeeze(where, phases=(0, 2))
                time.sleep(0.4)
        finally:
            g._close(b)


def _along(b, fy, times=1):
    """The Pencil along the line `dp._line(b, fy)` made."""
    for _ in range(times):
        b.pencil_path([b.view3d_point(0.33, fy), b.view3d_point(0.67, fy)], ms=600, pressure=1.0)
        time.sleep(0.4)


def _meter_titles(b, hold):
    """The meter titles shown while `hold` is held on the controller."""
    b.gamepad()
    b.gamepad(release=False, **hold)
    time.sleep(0.6)
    shown = [t for t in ("Size", "Strength", "Falloff", "Weight") if b.find(text=t, cls="UILabel")]
    b.gamepad()
    b.gamepad_off()
    time.sleep(0.3)
    return shown


# ------------------------------------------------------------------------------ Sculpt Mode

@_both
def _a_squeeze_opens_sculpt_modes_pie(b, style):
    """In Grease Pencil's Sculpt Mode the squeeze opens that mode's pie: one palette, a slot each
    for Smooth, Thickness, Strength and Randomize, Grab (Pull behind it), Twist (Pinch behind
    it) and Clone; none of Draw Mode's brushes. The controller's stick click opens the same."""
    def body(b, where):
        pie._open_by_squeeze(b, where)
        assert _names(b) == sorted(SCULPT), pie._names(b)
        # A slot's other entries are not there until a finger is held on it (Draw Mode's way).
        dp._behind(b, "Grab", "Pull")
        dp._behind(b, "Twist", "Pinch")
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_gone(cls=pie.PIE)
        b.gamepad()
        b.gamepad(buttons=("stick",))
        b.wait_for(cls=pie.PIE)
        assert _names(b) == sorted(SCULPT), pie._names(b)
    _run(b, "SCULPT_GREASE_PENCIL", "SCULPT_GREASE_PENCIL", "Smooth", body)


@_both
def _thickness_picked_changes_the_thickness_under_the_pencil_only(b, style):
    """Thickness picked in the pie: the Pencil along one of two lines changes that line's points'
    thickness ("Increase or decrease the points thickness in the area ... within the brush's
    influence") and leaves the other line, out of the brush's reach, as it was."""
    def body(b, where):
        before = b.py(DRAWN)
        dp._pick(b, where, "Thickness")
        _along(b, 0.4, times=2)
        after = b.py(DRAWN)
        assert len(after) == 2, after
        assert abs(after[0]["radius"] - before[0]["radius"]) > 0.05 * before[0]["radius"], (before, after)
        assert abs(after[1]["radius"] - before[1]["radius"]) < 1e-6, (before, after)
        assert abs(after[0]["length"] - before[0]["length"]) < 0.02 * before[0]["length"], (before, after)
    _run(b, "SCULPT_GREASE_PENCIL", "SCULPT_GREASE_PENCIL", "Smooth", body, lines=(0.4, 0.75))


# Blender's own way to make a brush active (the Brushes asset shelf, `brush.asset_activate`): the
# Smooth test's reference, set up, not under test.
SMOOTH_BY_BLENDER = (g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                     "    bpy.ops.brush.asset_activate(asset_library_type='ESSENTIALS',\n"
                     "        asset_library_identifier='',\n"
                     "        relative_asset_identifier='brushes/essentials_brushes-gp_sculpt.blend/Brush/Smooth')\n"
                     "result = bpy.context.tool_settings.gpencil_sculpt_paint.brush.name\n")


def _shorter(before, after):
    return 1.0 - after["length"] / before["length"]


@_both
def _smooth_picked_evens_a_zigzag_as_blenders_smooth_and_the_double_tap_goes_back(b, style):
    """Smooth picked in the pie does what Blender's own Smooth does ("Eliminates irregularities
    ... by smoothing the positions of the points"). Two zigzags: Blender's Smooth, made active
    its own way, goes along the first five times; then Thickness and Smooth picked in the pie, and
    the same five passes along the second. The second shortens by at least 0.8 of what the first
    did, in the same style and view (the two agree to a few parts in ten thousand on the bench;
    0.8 leaves room for a busy Mac's Pencil timing, and still fails a pick that did not take),
    its points come nearer the straight line through its ends, its thickness stays. The Pencil's
    double tap then brings Thickness back, and again Smooth."""
    def body(b, where):
        assert b.py(SMOOTH_BY_BLENDER) == "Smooth"
        start = b.py(DRAWN)
        _along(b, 0.3, times=5)
        ref = b.py(DRAWN)
        assert ref[1] == start[1], "Blender's Smooth along the first reached the second: %r" % (ref,)
        dp._pick(b, where, "Thickness")
        dp._pick(b, where, "Smooth")
        _along(b, 0.6, times=5)
        after = b.py(DRAWN)
        blender, pie = _shorter(start[0], ref[0]), _shorter(ref[1], after[1])
        print("SMOOTH %s: Blender's %.4f shorter, the pie's %.4f" % (style, blender, pie))
        assert blender > 0.01, "Blender's own Smooth did not shorten the zigzag: %r" % ((start, ref),)
        assert pie >= 0.8 * blender, (blender, pie, ref[1], after[1])
        assert after[1]["off_chord"] < ref[1]["off_chord"], (ref[1], after[1])
        assert abs(after[1]["radius"] - ref[1]["radius"]) < 0.02 * ref[1]["radius"], (ref[1], after[1])
        assert b.pencil_double_tap(), "the pie system did not take the double tap"
        b.wait_until(lambda: b.py(dp.BRUSH) == "Thickness", what="the double tap to bring Thickness back")
        assert b.pencil_double_tap()
        b.wait_until(lambda: b.py(dp.BRUSH) == "Smooth", what="the second double tap to bring Smooth back")
    _run(b, "SCULPT_GREASE_PENCIL", "SCULPT_GREASE_PENCIL", "Smooth", body, lines=(0.3, 0.6),
         zigzag=True)


def test_sculpt_modes_meters_are_size_and_strength(b):
    """Sculpt Mode's meters: L1 Size (the stick to the right makes the brush larger), L1 with L2
    Strength (to the left, weaker); L2 alone none."""
    def body(b, where):
        dp._pick(b, where, "Thickness")
        before, after = dp._meter(b, {"buttons": ("l1",)}, "Size", True, 0.15)
        assert after["size"] > before["size"], (before, after)
        before, after = dp._meter(b, {"buttons": ("l1",), "l2": 1.0}, "Strength", False, 0.2)
        assert 0.0 < after["strength"] < before["strength"], (before, after)
        assert _meter_titles(b, {"l2": 1.0}) == []
    _run(b, "SCULPT_GREASE_PENCIL", "SCULPT_GREASE_PENCIL", "Smooth", body)


# ----------------------------------------------------------------------------- Weight Paint

GROUP = ("_o = bpy.context.object\n"
         "if 'Group' not in _o.vertex_groups:\n"
         "    _o.vertex_groups.new(name='Group')\n"
         "_o.vertex_groups.active = _o.vertex_groups['Group']\n")


@_both
def _weight_paints_pie_and_its_three_meters(b, style):
    """In Weight Paint the squeeze opens that mode's pie: Paint, Blur, Average, Smear. Its meters
    are three: L1 Size, L1 with L2 Strength, and L2 alone Weight, the mode's own value ("The
    weight ... to be used by the brush"); the stick to the left lowers it."""
    def body(b, where):
        pie._open_by_squeeze(b, where)
        assert _names(b) == sorted(WEIGHT), pie._names(b)
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_gone(cls=pie.PIE)
        dp._pick(b, where, "Paint")
        assert _meter_titles(b, {"buttons": ("l1",)}) == ["Size"]
        assert _meter_titles(b, {"buttons": ("l1",), "l2": 1.0}) == ["Strength"]
        before, after = dp._meter(b, {"l2": 1.0}, "Weight", False, 0.3)
        assert 0.0 < after["weight"] < before["weight"], (before, after)
        assert after["size"] == before["size"] and after["strength"] == before["strength"], (before, after)
    _run(b, "WEIGHT_GREASE_PENCIL", "WEIGHT_GREASE_PENCIL", "Paint", body)


@_both
def _paint_picked_paints_the_weight_the_meter_set(b, style):
    """Paint picked in the pie, the Weight meter set lower: the Pencil along one of two lines
    gives its points that weight and no more ("Paints a specified weight over the strokes"); the
    other line gets none."""
    def body(b, where):
        b.py(GROUP)
        dp._pick(b, where, "Paint")
        before, after = dp._meter(b, {"l2": 1.0}, "Weight", False, 0.3)
        weight = after["weight"]
        assert 0.05 < weight < before["weight"], (before, after)
        _along(b, 0.4, times=4)
        drawn = b.py(DRAWN)
        assert drawn[0]["weights"] is not None, "the drawing has no weights of the group: %r" % (drawn,)
        assert max(drawn[0]["weights"]) > 0.5 * weight, (weight, drawn[0]["weights"])
        assert max(drawn[0]["weights"]) <= weight + 0.01, (weight, drawn[0]["weights"])
        assert max(drawn[1]["weights"]) < 0.01, drawn[1]["weights"]
    _run(b, "WEIGHT_GREASE_PENCIL", "WEIGHT_GREASE_PENCIL", "Paint", body, lines=(0.4, 0.75))


# ----------------------------------------------------------------------------- Vertex Paint

@_both
def _vertex_paints_pie_paint_and_replace(b, style):
    """In Vertex Paint the squeeze opens that mode's pie: Paint, Blur, Average, Smear, Replace.
    Paint picked: the Pencil along a line colours its points ("Paints a specified color over the
    object"). Replace picked: the Pencil along the other line, never painted, leaves it without
    colour, and the painted line keeps its own ("Change the color only to the stroke points that
    already have a color applied"). L2 alone shows no meter."""
    def body(b, where):
        pie._open_by_squeeze(b, where)
        assert _names(b) == sorted(VERTEX), pie._names(b)
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_gone(cls=pie.PIE)
        before = b.py(DRAWN)
        assert [d["coloured"] for d in before] == [0, 0], before
        dp._pick(b, where, "Paint")
        _along(b, 0.4, times=2)
        painted = b.py(DRAWN)
        assert painted[0]["coloured"] > 0.5 * painted[0]["points"], painted
        assert painted[1]["coloured"] == 0, painted
        dp._pick(b, where, "Replace")
        _along(b, 0.75, times=2)
        _along(b, 0.4, times=1)
        replaced = b.py(DRAWN)
        assert replaced[1]["coloured"] == 0, "Replace coloured points that had no colour: %r" % (replaced,)
        assert replaced[0]["coloured"] >= painted[0]["coloured"], (painted, replaced)
        assert _meter_titles(b, {"l2": 1.0}) == []
        assert _meter_titles(b, {"buttons": ("l1",)}) == ["Size"]
    _run(b, "VERTEX_GREASE_PENCIL", "VERTEX_GREASE_PENCIL", "Paint", body, lines=(0.4, 0.75))


# -------------------------------------------------------------------------------- Edit Mode

TOOL = dp.TOOL
SELECT_BOX = (g.AREA + "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
                       "    bpy.ops.wm.tool_set_by_id(name='builtin.select_box')\n")
SELECTION_TOOLS = ("builtin.select", "builtin.select_box", "builtin.select_lasso", "builtin.select_circle")


@_both
def _edit_modes_pie_has_the_toolbars_tools_and_the_stroke_actions(b, style):
    """In Grease Pencil's Edit Mode, with a selection tool active, the squeeze opens that mode's
    pie: Select (the four selects), then by L1 Transform (Move, Rotate, Scale, Radius, Bend,
    Shear in front), Stroke (Pen, Interpolate, Gradient) and Stroke Actions (the Stroke menu's
    common operations), then Select again. No brush is in it, and no meter shows on L1."""
    def body(b, where):
        b.py(SELECT_BOX)
        b.gamepad()
        b.gamepad(buttons=("stick",))
        b.wait_for(cls=pie.PIE)
        seen = []
        for i in range(len(EDIT) + 1):
            if i:
                b.gamepad(buttons=("l1",))
                time.sleep(0.5)
            seen.append(_names(b))
        assert seen == [sorted(names) for names in EDIT] + [sorted(EDIT[0])], seen
        b.gamepad(buttons=("b",))
        b.gamepad(buttons=("b",))
        b.gamepad(buttons=("b",))
        b.wait_gone(cls=pie.PIE)
        assert _meter_titles(b, {"buttons": ("l1",)}) == []
    _run(b, "EDIT", "EDIT_GREASE_PENCIL", "Tweak", body)


@_both
def _a_tool_picked_in_edit_modes_pie_is_the_tool_and_the_squeeze_goes_back(b, style):
    """Move picked in the Transform palette is Blender's Move tool. It is not a selection tool,
    so the next squeeze goes back to the selection tool and opens no pie (decision 41); the one
    after that opens the pie, on the palette it was left on."""
    def body(b, where):
        b.py(SELECT_BOX)
        b.gamepad()
        b.gamepad(buttons=("stick",))
        b.wait_for(cls=pie.PIE)
        b.gamepad(buttons=("l1",))
        b.wait_until(lambda: "Move" in pie._names(b), what="the Transform palette")
        b.gamepad_off()
        pie._tap(b, "Move")
        b.wait_gone(cls=pie.PIE)
        b.wait_until(lambda: b.py(TOOL) == "builtin.move", what="the Move tool (it is %r)" % (b.py(TOOL),))
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_until(lambda: b.py(TOOL) in SELECTION_TOOLS,
                     what="the selection tool back (it is %r)" % (b.py(TOOL),))
        assert pie._pie(b) is None, "the squeeze that left the Move tool opened the pie too"
        pie._open_by_squeeze(b, where)
        assert "Move" in pie._names(b), pie._names(b)
    _run(b, "EDIT", "EDIT_GREASE_PENCIL", "Tweak", body)
