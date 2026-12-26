# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Denoising works in the app testers get (1.06, R1).

Blender's manual (Render > Cycles > Render Settings > Sampling > Denoise; Compositing > Filter >
Denoise Node): with Denoise on, OpenImageDenoise removes the noise of a render with few samples;
the compositor's Denoise node does the same to any image. On the iPad neither ran: OpenImageDenoise
is built for iOS with only its Metal device, a render on the CPU stopped with "Failed to create
OIDN CPU device", and in the packaged app (TestFlight's form) OIDN found no device at all, so the
Denoise node passed the noisy image through.

A new install has no GPU chosen in Cycles' Preferences: the tests start from that.

By touch: Touch's Render menu, Render Animation (one frame, written where the test can read it).
Run them on a packaged copy too (`usd_u6/r0/packaged_bench.sh`), the form testers get."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_render_features as features  # noqa: E402  (the render wait and Cycles' preferences)

# A noisy scene: a few samples of a sunlit cone and cylinder on a floor.
SCENE = (
    "import math\n"
    "_s = bpy.context.scene\n"
    "for _o in list(_s.objects):\n    bpy.data.objects.remove(_o)\n"
    "_cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))\n"
    "_s.collection.objects.link(_cam); _s.camera = _cam\n"
    "_cam.location = (0, -6, 2.2); _cam.rotation_euler = (math.radians(75), 0, 0)\n"
    "_sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))\n"
    "_sun.data.energy = 4; _sun.data.angle = math.radians(8)\n"
    "_sun.rotation_euler = (0.6, 0.2, 0.4); _s.collection.objects.link(_sun)\n"
    "def _box(name, x, y, z, sx, sy, sz):\n"
    "    _me = bpy.data.meshes.new(name)\n"
    "    _v = [(x + a * sx, y + c * sy, z + d * sz) for a in (-1, 1) for c in (-1, 1) for d in (-1, 1)]\n"
    "    _f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]\n"
    "    _me.from_pydata(_v, [], _f)\n"
    "    _o = bpy.data.objects.new(name, _me); _s.collection.objects.link(_o)\n"
    "_box('Floor', 0, 0, -0.05, 6, 6, 0.05)\n"
    "_box('Box', -0.8, 0, 0.6, 0.6, 0.6, 0.6)\n"
    "_box('Pillar', 1.0, 0.5, 1.0, 0.35, 0.35, 1.0)\n"
    "_s.render.engine = 'CYCLES'; _s.cycles.samples = 4; _s.cycles.use_adaptive_sampling = False\n"
    "_s.cycles.device = 'CPU'\n"
    "_s.render.resolution_x = 160; _s.render.resolution_y = 120; _s.render.resolution_percentage = 100\n"
    "_s.frame_start = 1; _s.frame_end = 1\n"
    "_s.render.image_settings.file_format = 'PNG'\n"
    "_p = bpy.context.preferences.addons['cycles'].preferences\n"
    "_p.compute_device_type = 'NONE'\n"
    "result = 0")

# How much a picture changes from one pixel to the next: noise is most of it in this scene.
GRAIN = (
    "_im = bpy.data.images.load(%r)\n"
    "_w, _h = _im.size\n"
    "_px = _im.pixels[:]\n"
    "_t = 0.0; _n = 0\n"
    "for _y in range(_h):\n"
    "    for _x in range(_w - 1):\n"
    "        _i = (_y * _w + _x) * 4\n"
    "        _t += sum(abs(_px[_i + _c] - _px[_i + 4 + _c]) for _c in range(3)); _n += 3\n"
    "bpy.data.images.remove(_im)\n"
    "result = round(_t / _n, 5)")


def _folder(b):
    return os.path.join(b.docs, "render_bench", "denoise")


def _raw_grain(b):
    """The same render without any denoising (by code: it is only the measure)."""
    path = os.path.join(_folder(b), "raw.png")
    b.py("_s = bpy.context.scene\n_s.cycles.use_denoising = False\n_s.render.use_compositing = False\n"
         "_s.render.filepath = %r\nbpy.ops.render.render(write_still=True)\nresult = 0" % path,
         timeout=120.0)
    assert os.path.exists(path), "the render without denoising was not written"
    return b.py(GRAIN % path, window=False, timeout=60.0)


def _touch_render_grain(b):
    shutil.rmtree(os.path.join(_folder(b), "f"), ignore_errors=True)
    b.py("bpy.context.scene.render.filepath = %r\nresult = 0" % os.path.join(_folder(b), "f", "d_"))
    features._render(b, "Render Animation")
    path = os.path.join(_folder(b), "f", "d_0001.png")
    assert os.path.exists(path), (
        "the denoised render wrote no frame (it stopped: OpenImageDenoise has no device?)")
    return b.py(GRAIN % path, window=False, timeout=60.0)


def _run(b, setup):
    b.reset()
    prefs = b.py(features.PREFS_READ, window=False)
    shutil.rmtree(_folder(b), ignore_errors=True)
    os.makedirs(_folder(b), exist_ok=True)
    try:
        b.py(SCENE)
        raw = _raw_grain(b)
        b.py(setup)
        denoised = _touch_render_grain(b)
        return raw, denoised
    finally:
        b.py(features.PREFS_PUT % (prefs,), window=False)
        shutil.rmtree(os.path.join(b.docs, "render_bench"), ignore_errors=True)
        b.reset()


def test_cycles_denoises_a_render_on_the_cpu(b):
    raw, denoised = _run(b, (
        "_s = bpy.context.scene\n_s.cycles.use_denoising = True\n"
        "_s.cycles.denoiser = 'OPENIMAGEDENOISE'\nresult = 0"))
    # Blender 5.3 on a Mac: 0.031 without, 0.013 with OpenImageDenoise, in a scene like this.
    assert denoised < 0.6 * raw, (
        "Cycles' render with Denoise on is as grainy as without (%s, %s without): "
        "OpenImageDenoise did not run" % (denoised, raw))


def test_compositor_denoise_node_denoises(b):
    raw, denoised = _run(b, (
        "_s = bpy.context.scene\n_s.cycles.use_denoising = False\n"
        "_t = bpy.data.node_groups.new('Denoise', 'CompositorNodeTree')\n"
        "_s.compositing_node_group = _t\n"
        "_rl = _t.nodes.new('CompositorNodeRLayers'); _dn = _t.nodes.new('CompositorNodeDenoise')\n"
        "_out = _t.nodes.new('NodeGroupOutput')\n"
        "_t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')\n"
        "_t.links.new(_rl.outputs['Image'], _dn.inputs['Image'])\n"
        "_t.links.new(_dn.outputs[0], _out.inputs[0])\n"
        "_s.render.use_compositing = True\nresult = 0"))
    assert denoised < 0.6 * raw, (
        "the compositor's Denoise node left the render as grainy as it was (%s, %s without): "
        "OpenImageDenoise did not run" % (denoised, raw))
