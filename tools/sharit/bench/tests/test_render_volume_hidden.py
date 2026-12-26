# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Cycles on the GPU after the volume around the camera is gone.

Blender's #166666 (fixed upstream by e67883b4): Cycles kept "the camera is inside a volume" after
that volume was hidden or its shader taken out, while the memory for volumes was given back; the
next render of the same session then ran the volume kernel without it (`init_from_camera.h`,
`Camera::device_update_volume`). The session lives on between renders with Persistent Data (manual:
Render > Cycles > Render Settings > Performance > Final Render: "Keep render data in memory after
rendering for faster re-renders"). The volume is hidden with Disable in Renders (manual: Editors >
Outliner > Interface: "Toggles the visibility of the object or collection in (only) the render").

Each picture without the volume must be the one that a new session draws: a crash, a failed render
and a wrong picture all fail the test."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_render_features as features  # noqa: E402  (the scene's frame, the GPU, the menu)
import test_render_volume_stack as stack  # noqa: E402  (a frame rendered, its mean color)

# The cube of smoke becomes a thin mist that holds the camera (at y -6), with a solid ball in it.
# Its surface is Transparent: with the volume unlinked the camera sees through it.
AROUND_CAMERA = (
    "_cube = bpy.data.objects['Smoke']; _cube.scale = (12, 12, 12); _cube.location = (0, 0, -12)\n"
    "_nt = _cube.data.materials[0].node_tree\n"
    "_vol = next(n for n in _nt.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled')\n"
    "_vol.inputs['Density'].default_value = 0.15\n"
    "_out = next(n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL')\n"
    "_nt.links.new(_nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], _out.inputs['Surface'])\n"
    "_me = bpy.data.meshes.new('Solid')\n"
    "import bmesh\n"
    "_bm = bmesh.new(); bmesh.ops.create_uvsphere(_bm, u_segments=24, v_segments=12, radius=1.2)\n"
    "_bm.to_mesh(_me); _bm.free()\n"
    "_ball = bpy.data.objects.new('Solid', _me); _ball.location = (0, 0, 1)\n"
    "bpy.context.scene.collection.objects.link(_ball)\n"
    "_m = bpy.data.materials.new('Solid'); _m.use_nodes = True; _me.materials.append(_m)\n"
    "result = 0")
PERSISTENT = "bpy.context.scene.render.use_persistent_data = %r\nresult = 0"
HIDE = "bpy.data.objects['Smoke'].hide_render = %r\nresult = 0"
UNLINK = (
    "_nt = bpy.data.objects['Smoke'].data.materials[0].node_tree\n"
    "_in = next(n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Volume']\n"
    "_vol = next(n for n in _nt.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled')\n"
    "if %r:\n    _nt.links.remove(_in.links[0])\n"
    "else:\n    _nt.links.new(_vol.outputs[0], _in)\nresult = len(_in.links)")


def _far(x, y):
    return max(abs(i - j) for i, j in zip(x, y))


def _volume_comes_and_goes(b, name, gone):
    """`gone % True` takes the volume away, `gone % False` brings it back."""
    b.reset()
    prefs = b.py(features.PREFS_READ, window=False)
    folder = os.path.join(b.docs, "render_volume_" + name)
    shutil.rmtree(folder, ignore_errors=True)
    try:
        b.py(features.VOLUME_SCENE)
        b.py(AROUND_CAMERA)
        assert b.py(features.GPU), "no Metal device for Cycles"
        b.py("bpy.context.scene.cycles.device = 'GPU'\nresult = 0")
        # What each scene looks like, every render a session of its own.
        b.py(PERSISTENT % False)
        mist = stack._color(b, folder, "mist")
        b.py(gone % True)
        clear = stack._color(b, folder, "clear")
        assert max(clear) > 0.02, ("the solid ball does not show without the volume", clear)
        assert _far(mist, clear) > 0.01, ("the camera is not inside the volume", mist, clear)
        # The same two in one session.
        b.py(PERSISTENT % True)
        for turn in range(3):
            b.py(gone % False)
            again = stack._color(b, folder, "mist%d" % turn)
            assert _far(again, mist) < 0.003, (turn, again, mist)
            b.py(gone % True)
            after = stack._color(b, folder, "clear%d" % turn)
            assert _far(after, clear) < 0.003, (turn, after, clear)
    finally:
        b.py(features.PREFS_PUT % (prefs,), window=False)
        b.py(PERSISTENT % False)
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()


def test_the_gpu_renders_on_after_the_volume_around_the_camera_is_hidden(b):
    _volume_comes_and_goes(b, "hidden", HIDE)


def test_the_gpu_renders_on_after_the_volume_around_the_camera_is_unlinked(b):
    _volume_comes_and_goes(b, "unlinked", UNLINK)
