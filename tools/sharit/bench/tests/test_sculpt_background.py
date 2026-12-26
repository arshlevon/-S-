# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Sculpt Mode has its own viewport background (rule 48, the user, 12-25: "I want that to be the
background in S when I enter sculpt mode. So sculpt mode only should have that background.
Everything else should be regular Blender"): a dark radial gradient, wherever the theme's background
would show. It looks as Blender draws a theme whose 3D Viewport background is Radial, 0.15 and 0.05:
that drawing is the reference here, not the two numbers.

From Blender's sources: a view's own Background (`View3DShading.background_type`) is Theme, World
or Viewport; the theme's kind is Single Color, Linear or Radial (`overlay_background_frag.glsl`:
radial is the distance from the view's middle, 1 at its corners).

Read from the app's own picture of its window. Which pixels show the background is found, not
guessed: the same view with its Background set to Viewport and a green nothing else has. The view's
overlays and gizmos are off and the mesh is out of its middle. Blocks of 8 x 8 pixels are averaged
(the gradient is dithered); 1 of 255 is the limit against that theme and between the renderers."""

import json
import math
import os
import time

import prefs_steps as prefs
import sculpt_steps as s

BLOCK = 8
EDGE = 4
GREEN = (0.0, 1.0, 0.0)
NOTE = os.path.expanduser("~/Developer/sharit_parallel/notes/render-1225-sculpt-background.txt")

AREA = ("_w = bpy.context.window\n"
        "_a = max((a for a in _w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)\n"
        "_sp = _a.spaces.active\n"
        "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n")
PLAIN = AREA + ("_sp.shading.type = 'SOLID'\n"
                "_sp.shading.background_type = 'THEME'\n"
                "_sp.overlay.show_overlays = False\n"
                "_sp.show_gizmo = False\n"
                "_sp.region_3d.view_location = (1.5, 0.0, 0.9)\n"
                "bpy.context.tool_settings.sculpt.show_brush = False\n")
THEME = ("_g = bpy.context.preferences.themes[0].view_3d.space.gradients\n"
         "result = [_g.background_type, list(_g.high_gradient), list(_g.gradient)]")
SET_THEME = ("_g = bpy.context.preferences.themes[0].view_3d.space.gradients\n"
             "_g.background_type, _g.high_gradient, _g.gradient = %r\n")
VIEW = "bpy.context.preferences.view"
OWN = VIEW + ".use_sculpt_background = %r\n"
DEFAULTS = ("_v = " + VIEW + "\n"
            "if hasattr(_v, 'use_sculpt_background'):\n"
            "    _v.use_sculpt_background = True\n"
            "    _v.sculpt_background_type = 'RADIAL'\n"
            "    _v.sculpt_background_color = (0.15,) * 3\n"
            "    _v.sculpt_background_gradient = (0.05,) * 3\n")


def _settle(b):
    """The view drawn as it is now, by whichever path draws it: that path."""
    last = None
    for _ in range(10):
        b.py(AREA + "_a.tag_redraw()\n")
        time.sleep(0.3)
        now = b.py("import _sharit_frame\nresult = _sharit_frame.finish()\n").get("path")
        if now == last:
            return now
        last = now
    return last


def _blocks(b, name, green=None):
    """{(u, v): (r, g, b)} of the 3D view's blocks, 0..255: u to the right and v up, 0..1 at the
    middle of each block; and the path that drew it. `green`: a set that takes the blocks where
    every pixel, and the EDGE around, is GREEN: an object's edge is smoothed over a pixel or two, by
    each renderer in its own way."""
    path = _settle(b)
    w, h, rows, bpp, bpc = b.picture("sculpt_background_" + name)
    x0, y0, rw, rh, ww, wh = b.py(AREA + "result = [_r.x, _r.y, _r.width, _r.height, _w.width, _w.height]")
    k = w / float(b.py(AREA + "result = max(a.x + a.width for a in _w.screen.areas)"))
    x0, y0, rw, rh = x0 * k, y0 * k, rw * k, rh * k
    top = h - (y0 + rh)
    out = {}
    for by in range(int(max(top, 0)) + BLOCK, int(min(top + rh, h)) - BLOCK, BLOCK * 3):
        for bx in range(int(max(x0, 0)) + BLOCK, int(min(x0 + rw, w)) - BLOCK, BLOCK * 3):
            total = [0, 0, 0]
            for y in range(by, by + BLOCK):
                row = rows[y]
                for c in range(3):
                    total[c] += sum(row[x * bpp + c * bpc] for x in range(bx, bx + BLOCK))
            u = (bx + BLOCK / 2.0 - x0) / rw
            v = 1.0 - (by + BLOCK / 2.0 - top) / rh
            if green is not None and all(
                    rows[y][x * bpp] < 24 and rows[y][x * bpp + bpc] > 249 and
                    rows[y][x * bpp + 2 * bpc] < 24
                    for y in range(by - EDGE, by + BLOCK + EDGE)
                    for x in range(bx - EDGE, bx + BLOCK + EDGE)):
                green.add((round(u, 4), round(v, 4)))
            out[(round(u, 4), round(v, 4))] = tuple(t / float(BLOCK * BLOCK) for t in total)
    return out, path


def _open_blocks(b, name):
    """The blocks where only the view's background shows, in the mode it is in."""
    b.py(AREA + "_sp.shading.background_type = 'VIEWPORT'\n"
         "_sp.shading.background_color = %r\n" % (GREEN,))
    places = set()
    try:
        got, _ = _blocks(b, name + "_mask", places)
    finally:
        b.py(AREA + "_sp.shading.background_type = 'THEME'\n")
    assert len(places) > 200, "%s: a view's own green shows in only %d of %d blocks" % (
        name, len(places), len(got))
    return places


def _theme_reference(b, name):
    """The view in the mode it is in with Blender's theme set to the gradient (then put back)."""
    was = b.py(THEME)
    b.py(SET_THEME % (["RADIAL", [0.15] * 3, [0.05] * 3],))
    try:
        got, path = _blocks(b, name)
        assert path != "sharit", "the reference is not Blender's own drawing"
    finally:
        b.py(SET_THEME % (was,))
    assert b.py(THEME) == was, "the test did not put the theme back"
    return got


def _far(p):
    return math.hypot(p[0] - 0.5, p[1] - 0.5)


def _start(b):
    s.ball(b, level=4)
    b.py(DEFAULTS + PLAIN)


def _back(b):
    b.py("if bpy.context.mode != 'OBJECT':\n    bpy.ops.object.mode_set(mode='OBJECT')\n" + AREA +
         "_sp.shading.background_type = 'THEME'\n"
         "_sp.overlay.show_overlays = True\n_sp.show_gizmo = True\n_sp.use_render_border = False\n"
         "_sp.region_3d.view_location = (0.0, 0.0, 0.0)\n"
         "bpy.context.tool_settings.sculpt.show_brush = True\n" + DEFAULTS)


def _same(got, was, places, what, limit=0.01):
    worst = max((max(abs(x - y) for x, y in zip(got[p], was[p])), p) for p in places)
    assert worst[0] <= limit, "%s: off by %.2f of 255 at %r" % (what, worst[0], worst[1])


def test_sculpt_mode_looks_as_that_theme_and_leaving_gives_the_themes_back(b):
    try:
        _start(b)
        theme = b.py(THEME)
        object_places = _open_blocks(b, "object")
        before, _ = _blocks(b, "object")
        want = _theme_reference(b, "reference")
        s.sculpt_mode(b)
        places = object_places & _open_blocks(b, "sculpt")
        inner, outer = min(places, key=_far), max(places, key=_far)
        assert _far(inner) < 0.1 and _far(outer) > 0.55, "no middle or no corner is free: %r" % ((inner, outer),)
        assert want[inner][0] > want[outer][0] + 10.0, "the reference is no gradient: %r" % (
            (want[inner], want[outer]),)
        for border in (False, True):  # Sculpt Mode's own frame, then Blender's path.
            b.py(AREA + "_sp.use_render_border = %r\n" % border)
            got, path = _blocks(b, "sculpt_border_%s" % border)
            assert (path == "sharit") is not border, "drawn by %r" % path
            far = max(max(abs(x - y) for x, y in zip(got[p], want[p])) for p in places)
            with open(NOTE, "a") as f:
                f.write("%s %s: middle %r corner %r; the theme's %r %r; worst %.2f of 255\n" % (
                    time.strftime("%m-%d %H:%M"), path, got[inner], got[outer], want[inner],
                    want[outer], far))
            _same(got, want, places, "%s against the theme's gradient" % path, limit=1.0)
        b.py(AREA + "_sp.use_render_border = False\n")
        b.py("bpy.ops.object.mode_set(mode='OBJECT')")
        after, _ = _blocks(b, "object_again")
        _same(after, before, object_places, "Object Mode after Sculpt Mode")
        assert b.py(THEME) == theme, "the theme was changed"
    finally:
        _back(b)


def test_both_renderers_show_the_same_gradient(b):
    """Sculpt Mode's own frame and Blender's path (a render border hands the view to it)."""
    try:
        _start(b)
        s.sculpt_mode(b)
        places = _open_blocks(b, "both")
        for kind in ("RADIAL", "LINEAR", "SINGLE_COLOR"):
            b.py(VIEW + ".sculpt_background_type = %r" % kind)
            b.py(AREA + "_sp.use_render_border = False\n")
            ours, path = _blocks(b, "frame_" + kind)
            assert path == "sharit", "the frame did not draw the view: %r" % path
            b.py(AREA + "_sp.use_render_border = True\n")
            blenders, path = _blocks(b, "blender_" + kind)
            assert path != "sharit", "the control did not give Blender's path"
            _same(ours, blenders, places, "%s, the two renderers" % kind, limit=1.0)
    finally:
        _back(b)


def test_no_other_mode_changes(b):
    """The picture with the setting on is the picture with it off, in each other mode."""
    modes = ["OBJECT", "EDIT", "VERTEX_PAINT", "WEIGHT_PAINT", "TEXTURE_PAINT"]
    try:
        _start(b)
        for mode in modes + ["PAINT_GREASE_PENCIL"]:
            if mode == "PAINT_GREASE_PENCIL":
                b.py("bpy.ops.object.mode_set(mode='OBJECT')\n"
                     "bpy.ops.object.grease_pencil_add(type='EMPTY')\n")
            b.py("bpy.ops.object.mode_set(mode=%r)\n" % mode + PLAIN)
            time.sleep(0.4)
            places = _open_blocks(b, mode)
            b.py(OWN % True)
            on, _ = _blocks(b, mode + "_on")
            b.py(OWN % False)
            off, _ = _blocks(b, mode + "_off")
            _same(on, off, places, mode)
            middle = on[min(places, key=_far)]
            assert middle[0] > 50.0, "%s: dark, not the theme's: %r" % (mode, middle)
    finally:
        _back(b)


def test_a_views_own_background_and_the_switch(b):
    """World and Viewport stay the view's own in Sculpt Mode; the switch off gives the theme's."""
    try:
        _start(b)
        places = _open_blocks(b, "own_object")
        plain, _ = _blocks(b, "own_object")
        s.sculpt_mode(b)
        places &= _open_blocks(b, "own")  # (The view's own green: Viewport is kept.)
        b.py("_wo = bpy.context.scene.world or bpy.data.worlds.new('World')\n"
             "bpy.context.scene.world = _wo\n"
             "bpy.app.driver_namespace['world_color'] = tuple(_wo.color)\n"
             "_wo.color = (0.0, 0.0, 1.0)\n" + AREA + "_sp.shading.background_type = 'WORLD'\n")
        got, _ = _blocks(b, "world")
        b.py("bpy.context.scene.world.color = bpy.app.driver_namespace.pop('world_color')\n" + AREA +
             "_sp.shading.background_type = 'THEME'\n")
        bad = [p for p in places if not (got[p][0] < 6 and got[p][2] > 249)]
        assert not bad, "the World's blue is gone at %r: %r" % (bad[0], got[bad[0]])
        b.py(OWN % False)
        off, _ = _blocks(b, "switch_off")
        # (Two renderers: Object Mode is drawn by Blender's path.)
        _same(off, plain, places, "the switch off against Object Mode", limit=1.0)
    finally:
        _back(b)


def test_the_settings_survive_a_restart(b):
    get = ("_v = " + VIEW + "\n"
           "result = [_v.use_sculpt_background, _v.sculpt_background_type,\n"
           "          [round(c, 3) for c in _v.sculpt_background_color],\n"
           "          [round(c, 3) for c in _v.sculpt_background_gradient]]")
    want = [False, "LINEAR", [0.2, 0.1, 0.3], [0.0, 0.05, 0.1]]
    try:
        b.py("_v = " + VIEW + "\n_v.use_sculpt_background = False\n"
             "_v.sculpt_background_type = 'LINEAR'\n_v.sculpt_background_color = (0.2, 0.1, 0.3)\n"
             "_v.sculpt_background_gradient = (0.0, 0.05, 0.1)\nbpy.ops.wm.save_userpref()\n")
        b.quit()
        b.launch()
        assert b.py(get) == want, b.py(get)
    finally:
        b.py(DEFAULTS + "bpy.ops.wm.save_userpref()\n")
    assert b.py(get) == [True, "RADIAL", [0.15] * 3, [0.05] * 3], b.py(get)


def test_the_preferences_have_the_switch(b):
    """Preferences > Viewport > Sculpt Mode Background: a tap on the switch, seen in the view."""
    prop = "result = " + VIEW + ".use_sculpt_background"
    b.py(DEFAULTS)
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Viewport")
        for want in (False, True):
            switch = b.scroll_to(b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL)),
                                 text="Own Background", cls="SKSwitch")
            b.shot("sculpt_background_preferences_%s" % want)
            b.tap(switch, settle=0.6)
            b.wait_until(lambda: b.py(prop) is want, what="Own Background %s by a tap" % want)
    finally:
        prefs.close_native(b)
        b.py(DEFAULTS)


# The background changes from one frame to the next, so what else uses the GPU meanwhile (the other
# bench copies) meets each alike: the theme's flat color, the gradient, and the theme's once more, whose
# difference to the first shows how far two equal things lie apart. Every frame of the orbit has moved,
# and each angle is drawn with each of the three; of the still view, the second frame after a change.
PAIRS = s.FRAMES[:s.FRAMES.index("def _frames")] + r'''
_p = bpy.context.preferences.view
_rot0 = _v.view_rotation.copy()
_paths = {}

def _frame(own, angle):
    _p.use_sculpt_background = own
    _v.view_rotation = Euler((0.0, 0.0, math.radians(angle))).to_quaternion() @ _rot0
    with bpy.context.temp_override(**_ov):
        bpy.ops.wm.redraw_timer(type='DRAW', iterations=1)
    f = _sharit_frame.finish()
    _paths[f['path']] = _paths.get(f['path'], 0) + 1
    return f['gpu_ms']

def _median(v):
    v = sorted(v)
    return round((v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2.0, 3)

def _said(sets):
    return {'theme': _median([(x[0] + x[2]) / 2.0 for x in sets]),
            'own_more': _median([x[1] - (x[0] + x[2]) / 2.0 for x in sets]),
            'theme_more': _median([x[2] - x[0] for x in sets]), 'sets': len(sets)}

_sharit_frame.bench(True)
try:
    for i in range(36):  # (The first frames are quicker or slower than all later ones.)
        _frame(i % 3 == 1, 10.0 * i)
    orbit = []
    for turn in range(ROUNDS):
        sets = [[0.0] * 3 for _ in range(36)]
        for part in range(3):
            for i in range(36):
                k = (i + part + turn) % 3
                sets[i][k] = _frame(k == 1, 10.0 * (i + 1))
        orbit += sets
    still = []
    for turn in range(ROUNDS * 6):
        x = [0.0] * 3
        for part in range(3):
            k = (part + turn) % 3
            _frame(k == 1, 0.0)
            x[k] = _frame(k == 1, 0.0)
        still.append(x)
    result = {'orbit': _said(orbit), 'still': _said(still), 'paths': _paths}
finally:
    _v.view_rotation = _rot0
    _p.use_sculpt_background = True
    _sharit_frame.bench(False)
'''


def test_the_gradient_costs_no_time(b):
    """A heavy mesh orbiting and still: the gradient's GPU time against the theme's flat color, at the
    same angle, moments apart (the median over some hundred such sets)."""
    try:
        s.ball(b, level=9)
        b.py(DEFAULTS)
        s.sculpt_mode(b)
        out = b.py(PAIRS.replace("ROUNDS", "6"), timeout=180.0)
    finally:
        _back(b)
    with open(NOTE, "a") as f:
        f.write("%s %s\n" % (time.strftime("%m-%d %H:%M"), json.dumps(out)))
    assert list(out["paths"]) == ["sharit"], out
    for how in ("orbit", "still"):
        x = out[how]
        assert x["own_more"] <= 0.1 * x["theme"] + 0.1 + abs(x["theme_more"]), (
            "%s: %.3f ms more on the GPU than the theme's %.3f (the theme's own second time %+.3f)" %
            (how, x["own_more"], x["theme"], x["theme_more"]))


for _fn in (test_sculpt_mode_looks_as_that_theme_and_leaving_gives_the_themes_back,
            test_both_renderers_show_the_same_gradient, test_no_other_mode_changes,
            test_a_views_own_background_and_the_switch, test_the_settings_survive_a_restart,
            test_the_preferences_have_the_switch, test_the_gradient_costs_no_time):
    _fn.style = s.TOUCH
