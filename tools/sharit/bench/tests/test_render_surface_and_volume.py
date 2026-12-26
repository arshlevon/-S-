# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""One surface shader linked to both Surface and Volume of the Material Output, in Cycles.

Blender's #166043 (fixed upstream by dbdad68c, `ShaderGraph::optimize_volume_output`): a surface
shader means nothing as a volume, so Cycles takes the link to Volume away; it took away every link
of that shader, the one to Surface too, and the object lost its surface. Manual (Render > Shader
Nodes > Output > Material Output): Surface is "Shading for the surface of the object", Volume
"Shading for the volume inside the object": the link to Volume must not change the surface."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_render_features as features  # noqa: E402  (the scene's frame, the GPU, the menu)
import test_render_volume_stack as stack  # noqa: E402  (a frame rendered, its mean color)

# The cube in front of the camera gets one orange surface shader, linked to Surface.
SURFACE = (
    "_nt = bpy.data.objects['Smoke'].data.materials[0].node_tree\n"
    "for _n in [n for n in _nt.nodes if n.type != 'OUTPUT_MATERIAL']:\n    _nt.nodes.remove(_n)\n"
    "_out = next(n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL')\n"
    "_n = _nt.nodes.new(%r); _n.inputs[%r].default_value = (0.9, 0.3, 0.1, 1)\n"
    "_nt.links.new(_n.outputs[0], _out.inputs['Surface'])\nresult = len(_nt.links)")
ALSO_VOLUME = (
    "_nt = bpy.data.objects['Smoke'].data.materials[0].node_tree\n"
    "_out = next(n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL')\n"
    "_nt.links.new(_out.inputs['Surface'].links[0].from_socket, _out.inputs['Volume'])\n"
    "result = len(_nt.links)")


def _keeps_its_surface(b, node, color):
    b.reset()
    prefs = b.py(features.PREFS_READ, window=False)
    folder = os.path.join(b.docs, "render_surface_and_volume")
    shutil.rmtree(folder, ignore_errors=True)
    try:
        b.py(features.VOLUME_SCENE)
        assert b.py(features.GPU), "no Metal device for Cycles"
        b.py("bpy.context.scene.cycles.device = 'GPU'\nresult = 0")
        assert b.py(SURFACE % (node, color)) == 1
        surface = stack._color(b, folder, "surface")
        assert surface[0] > 1.2 * surface[2], ("the orange surface does not show", surface)
        assert b.py(ALSO_VOLUME) == 2
        both = stack._color(b, folder, "both")
        assert max(abs(x - y) for x, y in zip(both, surface)) < 0.003, (
            "linked to Volume too, the surface is drawn otherwise", both, surface)
    finally:
        b.py(features.PREFS_PUT % (prefs,), window=False)
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()


def test_a_diffuse_linked_to_surface_and_volume_keeps_its_surface(b):
    _keeps_its_surface(b, "ShaderNodeBsdfDiffuse", "Color")


def test_a_principled_linked_to_surface_and_volume_keeps_its_surface(b):
    _keeps_its_surface(b, "ShaderNodeBsdfPrincipled", "Base Color")
