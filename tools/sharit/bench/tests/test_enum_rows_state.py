"""-=S=- (interface, 12-23) A side-by-side enum row shows its state as every other control does.

A row with `expand` (the Screw modifier's Axis: X, Y, Z) sits in a holder that is no control, so the
panel's refresh never gave its segments, nor the pull-down it becomes where they don't fit, what
Blender's colors say of a setting: keyed (yellow), animated (green), driven (purple); nor the
disabled look of a linked data-block's. Editors found it, and gave it the greyed one (12-23, rule
25). Here the row is held to a number field of the same modifier (Angle), given the same.
"""
import time

import test_panes_open_at_once as pao

PROPS = [p for p in pao.PANES if p[0] == "Properties"][0]
MODS = ("for _a in bpy.context.screen.areas:\n"
        "    if _a.type == 'PROPERTIES':\n"
        "        _a.spaces.active.context = 'MODIFIER'\n"
        "result = 1\n")
ROWS = ("axis", "angle")
MOD = "bpy.context.object.modifiers['Screw']"


def _state(b, prop):
    """(state bits, takes a touch) of the row's control shown, by its setting's path."""
    found = [v for v in b.find(shown=False)
             if (v.get("id") or "").endswith('modifiers["Screw"].' + prop)]
    boxes = [v for v in found if v.cls in ("SKSegmentedControl", "SKPullDownButton",
                                           "SKNumberField")]
    if not boxes:  # (The enum's holder has the path: its forms are inside it.)
        boxes = [v for f in found for c in ("SKSegmentedControl", "SKPullDownButton")
                 for v in b.find(cls=c, inside=f, shown=False)]
    assert boxes, "no control for %s: %r" % (prop, [(v.cls, v.get("id")) for v in found])
    states = {(v.get("ps", 0), v.get("en", 1)) for v in boxes}
    assert len(states) == 1, "%s: its two forms differ: %r" % (prop, states)
    return states.pop()


def _alike(b, what, want=None):
    """Both rows in the same state, and that one is `want` (a test of the number field's)."""
    end = time.time() + 5.0
    while True:
        got = {p: _state(b, p) for p in ROWS}
        if got["axis"] == got["angle"] and (want is None or want(got["angle"])):
            return got["axis"]
        assert time.time() < end, "%s: %r" % (what, got)
        time.sleep(0.3)


def _open(b):
    if not pao._lit(b, PROPS[1]):
        b.tap(pao._toggle(b, PROPS[1]), settle=1.0)
    b.py(MODS)
    time.sleep(1.0)


def test_keyed_animated_and_driven_show_on_the_row(b):
    b.reset()
    try:
        b.py("bpy.context.object.modifiers.new('Screw', 'SCREW')\nresult = 1")
        _open(b)
        plain = _alike(b, "plain", lambda s: s == (0, 1))
        b.py("bpy.context.scene.frame_set(1)\n_m = %s\n"
             "[_m.keyframe_insert(p, frame=1) for p in %r]\nresult = 1" % (MOD, ROWS))
        keyed = _alike(b, "keyed at this frame", lambda s: s[0] != 0)
        b.py("bpy.context.scene.frame_set(9)\nresult = 1")
        animated = _alike(b, "animated, no key here", lambda s: s[0] not in (0, keyed[0]))
        b.py("bpy.context.object.animation_data_clear()\n_m = %s\n"
             "[_m.driver_add(p) for p in %r]\n"
             "[_a.tag_redraw() for _a in bpy.context.screen.areas]\n"  # (A script's: none is told.)
             "result = 1" % (MOD, ROWS))
        driven = _alike(b, "driven", lambda s: s[0] not in (0, keyed[0], animated[0]))
        assert len({plain[0], keyed[0], animated[0], driven[0]}) == 4
    finally:
        pao._close_all(b)
        b.reset()


def test_a_linked_objects_row_is_disabled(b):
    b.reset()
    path = b.py("import os\nresult = os.path.expanduser('~/Documents/run/sharit_linked.blend')")
    try:
        b.py("_o = bpy.context.object\n_o.modifiers.new('Screw', 'SCREW')\n_o.name = 'Linked'\n"
             "bpy.data.libraries.write(%r, {_o})\n_o.name = 'Cube'\nresult = 1" % path)
        b.py("with bpy.data.libraries.load(%r, link=True) as (_f, _t):\n"
             "    _t.objects = ['Linked']\n"
             "_o = bpy.data.objects['Linked']\nbpy.context.scene.collection.objects.link(_o)\n"
             "bpy.context.view_layer.objects.active = _o\nresult = bool(_o.library)" % path)
        _open(b)
        _alike(b, "a linked object's", lambda s: s[1] == 0)
    finally:
        pao._close_all(b)
        b.py("import os\nif os.path.exists(%r): os.remove(%r)\nresult = 1" % (path, path))
        b.reset()
