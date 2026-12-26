# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""What renders in Cycles and in EEVEE as on a computer (1.06, R0).

Testers said some things render in one engine and not in the other. Rendered side by side with
Blender 5.3 on a Mac, one small scene per feature, only volumes differed: in Cycles a volume
scattered no light at all (a black cube with a right shadow), on the CPU and on the GPU, while
EEVEE drew it. Blender's manual (Render > Shader Nodes > Shader > Principled Volume): "Color" is
the color of the light the volume scatters, so a lit orange volume looks orange.

By touch: Touch's Render menu, Render Animation (one frame, written where the test can read it)."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_render_save as render_save  # noqa: E402  (Touch's Render menu, tapped)
import test_usd as usd  # noqa: E402

# The first GPU render after Cycles' kernels change compiles them for Metal: minutes on the Mac,
# once (they are cached). A render is waited for that long rather than failed at a minute.
RENDER_WAIT = 900.0


def _render(b, row):
    menu = usd._menu_rows(b, "Render")
    rows = [r for r in menu if r.text == row]
    assert rows, [r.text for r in menu]
    b.tap(rows[0])
    b.wait_until(lambda: not b.py(render_save.RUNNING, window=False, timeout=60.0),
                 timeout=RENDER_WAIT, what="%s done" % row)

VOLUME_SCENE = (
    "import math\n"
    "_s = bpy.context.scene\n"
    "for _o in list(_s.objects):\n    bpy.data.objects.remove(_o)\n"
    "_cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))\n"
    "_s.collection.objects.link(_cam); _s.camera = _cam\n"
    "_cam.location = (0, -6, 2.2); _cam.rotation_euler = (math.radians(75), 0, 0)\n"
    "_sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))\n"
    "_sun.data.energy = 4; _sun.rotation_euler = (0.6, 0.2, 0.4); _s.collection.objects.link(_sun)\n"
    "_me = bpy.data.meshes.new('Smoke')\n"
    "_v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (0, 2)]\n"
    "_f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]\n"
    "_me.from_pydata(_v, [], _f)\n"
    "_cube = bpy.data.objects.new('Smoke', _me); _s.collection.objects.link(_cube)\n"
    "_m = bpy.data.materials.new('Smoke'); _m.use_nodes = True; _nt = _m.node_tree\n"
    "for _n in list(_nt.nodes):\n"
    "    if _n.type == 'BSDF_PRINCIPLED':\n        _nt.nodes.remove(_n)\n"
    "_vol = _nt.nodes.new('ShaderNodeVolumePrincipled')\n"
    "_vol.inputs['Density'].default_value = 2.0\n"
    "_vol.inputs['Color'].default_value = (0.9, 0.3, 0.1, 1)\n"
    "_out = next(_n for _n in _nt.nodes if _n.type == 'OUTPUT_MATERIAL')\n"
    "_nt.links.new(_vol.outputs[0], _out.inputs['Volume'])\n"
    "_me.materials.append(_m)\n"
    "_s.render.engine = 'CYCLES'; _s.cycles.samples = 16; _s.cycles.use_denoising = False\n"
    "_s.render.resolution_x = 64; _s.render.resolution_y = 48; _s.render.resolution_percentage = 100\n"
    "_s.frame_start = 1; _s.frame_end = 1\n"
    "_s.render.image_settings.file_format = 'PNG'\n"
    "result = 0")

GPU = (
    "_p = bpy.context.preferences.addons['cycles'].preferences\n"
    "_p.compute_device_type = 'METAL'; _p.refresh_devices()\n"
    "for _d in _p.devices:\n    _d.use = _d.type == 'METAL'\n"
    "result = [_d.name for _d in _p.devices if _d.use]")

# Cycles' device choice in the Preferences, read and put back (a test leaves them as it found them).
PREFS_READ = (
    "_p = bpy.context.preferences.addons['cycles'].preferences\n"
    "result = [_p.compute_device_type, [[_d.id, _d.use] for _d in _p.devices]]")
PREFS_PUT = (
    "_p = bpy.context.preferences.addons['cycles'].preferences\n"
    "_kind, _uses = %r\n"
    "_p.compute_device_type = _kind\n"
    "for _d in _p.devices:\n"
    "    for _id, _use in _uses:\n"
    "        if _d.id == _id:\n            _d.use = _use\n"
    "result = 0")

CENTER = (
    "_im = bpy.data.images.load(%r)\n"
    "_w, _h = _im.size\n"
    "_px = _im.pixels[:]\n"
    "_sum = [0.0, 0.0, 0.0]; _n = 0\n"
    "for _y in range(_h // 2 - 4, _h // 2 + 4):\n"
    "    for _x in range(_w // 2 - 4, _w // 2 + 4):\n"
    "        _i = (_y * _w + _x) * 4\n"
    "        for _c in range(3):\n            _sum[_c] += _px[_i + _c]\n"
    "        _n += 1\n"
    "bpy.data.images.remove(_im)\n"
    "result = [round(_v / _n, 3) for _v in _sum]")


def _volume_color(b, device):
    folder = os.path.join(b.docs, "render_bench", "volume_" + device.lower())
    shutil.rmtree(folder, ignore_errors=True)
    b.py(VOLUME_SCENE)
    if device == "GPU":
        assert b.py(GPU), "no Metal device for Cycles"
    b.py("bpy.context.scene.cycles.device = %r\n"
         "bpy.context.scene.render.filepath = %r\nresult = 0" % (device, folder + "/v_"))
    _render(b, "Render Animation")
    path = os.path.join(folder, "v_0001.png")
    assert os.path.exists(path), "the frame was not written: %r" % path
    return b.py(CENTER % path, window=False)


def _check(b, device):
    b.reset()
    prefs = b.py(PREFS_READ, window=False)
    try:
        r, g, bl = _volume_color(b, device)
        # Blender 5.3 on a Mac draws this cube's center at about (0.34, 0.18, 0.07): orange.
        assert r > 0.2 and r > 2 * bl, (
            "Cycles on the %s drew the lit orange volume as %r: the volume scatters no light"
            % (device, [r, g, bl]))
    finally:
        b.py(PREFS_PUT % (prefs,), window=False)
        shutil.rmtree(os.path.join(b.docs, "render_bench"), ignore_errors=True)
        b.reset()


def test_cycles_volume_scatters_light_on_the_cpu(b):
    _check(b, "CPU")


def test_cycles_volume_scatters_light_on_the_gpu(b):
    _check(b, "GPU")
