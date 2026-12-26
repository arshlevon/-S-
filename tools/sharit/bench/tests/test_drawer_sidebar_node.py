# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-18, the master's word for Build 9) The node editors' sidebar from the
drawer bar, natively, as the animation editors' (`test_drawer_sidebars_anim.py`) and as the main
node editor's (editors' run 152).

The user's rule (12-14): every category of the editor's own sidebar in Blender's tab order, the
panels the layout reader reads whole; a panel not read whole is left out (Node > Node, its name,
label and color, until it is) and Blender's own sidebar region is not drawn. What the panels
hold is Blender's (`space_node/node_buttons.cc` and `space_node.py`: the Node tab's Properties,
the active node's inputs; the View tab's Backdrop; Blender's manual, "Editors > Node Editor >
Sidebar"). The Compositor is put in Layout's drawer as a person does: the Editors list's Any
Editor > Show in the Drawer > its row.
"""

import time

import test_drawer_any_editor as da
import test_drawer_sidebars_anim as an
import workspace_steps as steps

BLUR = ("s = bpy.context.scene\n"
        "g = bpy.data.node_groups.new('Compositor', 'CompositorNodeTree')\n"
        "s.compositing_node_group = g\n"
        "n = g.nodes.new('CompositorNodeBlur')\n"
        "g.nodes.active = n\nn.select = True\n"
        "for a in bpy.context.screen.areas: a.tag_redraw()\nresult = n.name\n")
SIZE_X = ("result = list(bpy.context.scene.compositing_node_group.nodes['Blur']"
          ".inputs['Size'].default_value)[0]")


def _compositor(b, code=""):
    b.reset()
    steps.switch_workspace(b, "Layout")
    da._pick(b, "Compositor")
    if code:
        b.py(code)
        time.sleep(1.0)


def test_the_drawers_compositor_shows_its_sidebar_natively_with_no_node_tree(b):
    """No node tree yet: the Tool tab's Active Tool and the View tab's Backdrop, natively; no
    asset shelf, header or sidebar of Blender's in the drawer."""
    _compositor(b)
    popover = an._open(b, "NODE_EDITOR")
    texts = an._texts(b, popover)
    for want in ("Active Tool", "Backdrop", "Zoom"):
        assert want in texts, "the Compositor's sidebar lacks %r: %r" % (want, texts)
    drawn = sorted({d["region"] for d in b.blender_drawn()
                    if d["area"] == "NODE_EDITOR" and d["region"] != "WINDOW"})
    assert not drawn, "Blender's own regions of the drawer's Compositor: %r" % drawn


def test_the_drawers_compositor_sidebar_shows_the_active_node_and_takes_its_size(b):
    """A Blur node active: the Node tab's Properties hold its inputs (Size, Type, Extend Bounds,
    Separable), and Size X typed there is the node's. Node > Node (name, label) is left out, not
    named."""
    _compositor(b, BLUR)
    popover = an._open(b, "NODE_EDITOR")
    texts = an._texts(b, popover)
    for want in ("Properties", "Size", "Type", "Extend Bounds", "Separable", "Backdrop"):
        assert want in texts, "the Compositor's sidebar lacks %r: %r" % (want, texts)
    for left_out in ("Label", "Not shown here yet"):
        assert left_out not in texts, "%r is in the sidebar: %r" % (left_out, texts)
    # Size is a 2-component vector: one grouped row, fields "Size X", "Size Y" (vector rows).
    b.type_number(an._field(b, popover, "Size X"), "12")
    b.wait_until(lambda: round(b.py(SIZE_X)) == 12, timeout=5.0,
                 what="the Blur's Size X 12 (it is %r)" % b.py(SIZE_X))
