# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A82: the small icon buttons at the right end of a list's row (Mute and Lock on a shape key,
Link on a material slot) answer a finger over 44 x 44 pt, also where a row has more than one.

The button is drawn narrower than that. The window must give it the touches beside it, asked half a
point at a time, and it must do its work there: a control that a touch reaches does nothing where
its own `pointInside` says no (so it was, 7 pt on either side, until A82).

The Outliner's search field, drawn 36 pt tall, answers over its header's 44 pt too."""

import test_outliner as outliner
import test_search
import test_swipe_over_search as swipe

MIN = 43.5  # (44 pt, less the half point the walk stops at.)

REACH = """
class _P(ctypes.Structure): _fields_ = [('x', ctypes.c_double), ('y', ctypes.c_double)]
_from = b'convertPoint:fromCoordinateSpace:'
_space = _msg(_scene, b'coordinateSpace')
def _hit(win, x, y):
    p = _msg(win, _from, _P(x, y), _space, restype=_P, argtypes=(_P, ctypes.c_void_p))
    return _msg(win, b'hitTest:withEvent:', p, None, argtypes=(_P, ctypes.c_void_p))
result = []
for _want, _x, _y in %r:
    _win = _msg(_want, b'window')
    _sizes = []
    for _dx, _dy in ((0.5, 0.0), (0.0, 0.5)):
        _n = 0
        for _s in (-1, 1):
            _k = 1
            while _k < 200 and _hit(_win, _x + _s * _k * _dx, _y + _s * _k * _dy) == _want:
                _k += 1
            _n += _k - 1
        _sizes.append(_n * 0.5)
    result.append(_sizes)
"""


def _reach(b, buttons):
    """[across, down] in points for each button: how far from its middle a touch still gets it."""
    return b.py(b._OBJC + REACH % [(int(v["a"], 16),) + tuple(v.center) for v in buttons])


def _tab(b, name):
    if b.one(text="Properties", cls="SKToggleButton").get("v") != "1":
        b.tap(b.one(text="Properties", cls="SKToggleButton"))
    b.wait_for(cls="SKTabRail")
    tab = b.find(text=name, cls="SKTabButton")
    if not tab or not tab[0].reachable:
        b.scroll_to(b.first(cls="UIScrollView", inside=b.one(cls="SKTabRail")), text=name,
                    cls="SKTabButton")
    b.tap(b.one(text=name, cls="SKTabButton"))


def _toggles(b, label):
    """The rows' buttons of the list named `label`, in rows of one height, by row."""
    lists = b.wait_for(text=label, cls="SKListView")
    b.wait_still(lists)
    groups = b.find(cls="SKListTogglesView", inside=lists)
    rows = [b.find(cls="SKListToggleButton", inside=g) for g in groups]
    # (From the top: a table keeps its rows' views in no order.)
    rows = sorted((r for r in rows if r), key=lambda r: r[0].frame[1])
    return [sorted(r, key=lambda v: v.frame[0]) for r in rows]


def _check(b, label, per_row):
    rows = _toggles(b, label)
    assert rows, "no row with buttons in %s" % label
    for row in rows:
        assert len(row) == per_row, "%s: %d buttons in a row" % (label, len(row))
        sizes = _reach(b, row)
        print("REACH %s %s" % (label, sizes), flush=True)
        for across, down in sizes:
            assert across >= MIN and down >= MIN, \
                "%s: a finger reaches a row's button over %.1f x %.1f pt" % (label, across, down)
    return rows


def test_a_material_slots_link_button_answers_44_pt(b):
    b.py("o = bpy.context.object\no.data.materials.clear()\n"
         "o.data.materials.append(bpy.data.materials.new('A82'))")
    _tab(b, "Material")
    row = _check(b, "Material Slots", 1)[0]
    slot = "result = bpy.context.object.material_slots[0].link"
    for off, link in ((-18, "OBJECT"), (18, "DATA")):
        x, y = row[0].center
        b.tap((x + off, y))
        b.wait_until(lambda: b.py(slot) == link, what="%d pt beside the middle: %s" % (off, link))


def test_a_shape_keys_mute_and_lock_answer_44_pt_each(b):
    b.py("o = bpy.context.object\no.shape_key_add(name='Basis')\no.shape_key_add(name='Key A82')")
    _tab(b, "Data")
    b.scroll_to(b.first(cls="SKScrollView"), text="Shape Keys", cls="SKListView")
    row = _check(b, "Shape Keys", 2)[-1]
    # Each button does its own thing where a finger that misses its middle by 18 pt lands.
    key = "result = bpy.context.object.data.shape_keys.key_blocks[-1].%s"
    for i, prop in enumerate(("mute", "lock_shape")):
        other = ("lock_shape", "mute")[i]
        for off, on in ((-18, True), (18, False)):
            x, y = row[i].center
            b.tap((x + off, y))
            b.wait_until(lambda: b.py(key % prop) is on,
                         what="%s %s, %d pt beside its middle" % (prop, on, off))
            assert b.py(key % other) is False, "%s changed too" % other
            # (The row turns what it shows: a tap before it shows the new state sets it again.)
            says = "%s %s" % (("Mute", "Lock")[i], "on" if on else "off")
            b.wait_until(lambda: says in str(b.one(text="Key A82", cls="SKListRowCell").get("v")),
                         what="the row says %s" % says)


def test_a_grease_pencil_materials_three_buttons_answer_44_pt_each(b):
    b.py("bpy.ops.object.grease_pencil_add(type='STROKE')")
    _tab(b, "Material")
    _check(b, "Material Slots", 3)


def test_a_grease_pencil_masks_two_buttons_answer_44_pt_each(b):
    b.py("bpy.ops.object.grease_pencil_add(type='STROKE')\n"
         "g = bpy.context.object.data\nn = g.layers.new('Mask A82')\n"
         "g.layers.active = g.layers[0]\n"
         "bpy.ops.grease_pencil.layer_mask_add(name='Mask A82')\n"
         "result = len(g.layers.active.mask_layers)")
    _tab(b, "Data")
    panel = b.first(cls="SKScrollView")
    header = b.scroll_to(panel, text="Masks", cls="SKSectionHeader")
    if header.get("v") != "Expanded":
        b.tap(header)
    b.scroll_to(panel, text="Masks", cls="SKListView")
    _check(b, "Masks", 2)


def test_a_bone_collections_two_buttons_answer_44_pt_each(b):
    b.py("bpy.ops.object.armature_add()\n"
         "bpy.context.object.data.collections.new('Bones A82')")
    _tab(b, "Data")
    b.scroll_to(b.first(cls="SKScrollView"), text="Bone Collections", cls="SKListView")
    _check(b, "Bone Collections", 2)


def test_the_outliners_search_field_answers_over_its_headers_44_pt(b):
    """At rest with a word in it, a tap 2 pt under the header's top edge or over its foot (outside
    the field as drawn) types in it."""
    outliner._open(b)
    b.tap(b.one(ident="SHARiTOutlinerSearch"), settle=0.6)
    test_search.keys(b, "Cube")
    for side in (-1, 1):
        b.key("RETURN", settle=0.6)
        if not swipe._keys_reach_blender(b):
            b.tap(b.view3d_point(0.3, 0.85), settle=0.6)
        assert swipe._keys_reach_blender(b), "the field still holds the keyboard"
        field = b.one(ident=swipe.OUTLINER_FIELD)
        across, down = _reach(b, [field])[0]
        print("REACH Outliner's search %.1f x %.1f" % (across, down), flush=True)
        assert down >= MIN, "a finger reaches the search field over %.1f pt" % down
        x, y = field.center
        b.tap((x, y + side * 20.0), settle=0.6)
        assert not swipe._keys_reach_blender(b), \
            "a tap %d pt off its middle types nothing" % (side * 20)
