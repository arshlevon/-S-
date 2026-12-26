# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Cycles on the GPU after volumes are taken out of the scene.

Blender's #166544 (fixed upstream by a4a1c4bb, `path_trace_work_gpu.cpp`): Cycles sizes its memory
for the volumes a ray can be inside of at once; when that number shrank between two renders of one
session, Metal went on with pointers to freed memory and crashed. The session lives on between
renders with Persistent Data (manual: Render > Cycles > Render Settings > Performance > Final Render:
"Keep render data around for faster re-renders ... at the cost of increased memory usage")."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_render_features as features  # noqa: E402  (the lit orange cube of smoke)

# Five more cubes of smoke, each inside the one before: a ray is inside six volumes at once.
NESTED = (
    "_cube = bpy.data.objects['Smoke']\n"
    "for _i in range(5):\n"
    "    _o = bpy.data.objects.new('Nested%d' % _i, _cube.data)\n"
    "    _o.scale = [1.15 + 0.15 * _i] * 3; bpy.context.scene.collection.objects.link(_o)\n"
    "bpy.context.scene.render.use_persistent_data = True\nresult = len(bpy.data.objects)")
ALONE = (
    "for _o in [o for o in bpy.data.objects if o.name.startswith('Nested')]:\n"
    "    bpy.data.objects.remove(_o)\nresult = len(bpy.data.objects)")


# The whole picture's mean.
MEAN = (
    "import numpy as np\n"
    "_im = bpy.data.images.load(%r); _x = np.empty(len(_im.pixels), dtype=np.float32)\n"
    "_im.pixels.foreach_get(_x); bpy.data.images.remove(_im)\n"
    "result = [round(float(_c), 4) for _c in _x.reshape(-1, 4)[:, :3].mean(axis=0)]")


def _color(b, folder, name):
    b.py("bpy.context.scene.render.filepath = %r\nresult = 0" % os.path.join(folder, name + "_"))
    features._render(b, "Render Animation")
    path = os.path.join(folder, name + "_0001.png")
    assert os.path.exists(path), "the frame was not written: %r" % path
    return b.py(MEAN % path, window=False)


def test_the_gpu_renders_on_after_volumes_are_taken_out(b):
    """One volume, then six in one another, then one again, three times over in one session: the
    single volume keeps its picture."""
    b.reset()
    prefs = b.py(features.PREFS_READ, window=False)
    folder = os.path.join(b.docs, "render_volume_stack")
    shutil.rmtree(folder, ignore_errors=True)
    try:
        b.py(features.VOLUME_SCENE)
        assert b.py(features.GPU), "no Metal device for Cycles"
        b.py("bpy.context.scene.cycles.device = 'GPU'\nresult = 0")
        first = _color(b, folder, "first")
        for turn in range(3):
            b.py(NESTED)
            many = _color(b, folder, "many%d" % turn)
            assert max(abs(x - y) for x, y in zip(many, first)) > 0.01, (many, first)
            b.py(ALONE)
            again = _color(b, folder, "again%d" % turn)
            assert max(abs(x - y) for x, y in zip(again, first)) < 0.003, (turn, again, first)
    finally:
        b.py(features.PREFS_PUT % (prefs,), window=False)
        b.py("bpy.context.scene.render.use_persistent_data = False\nresult = 0")
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()
