# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-25) The Gizmos button of the 2D editors' headers holds no dead switch. Touch
shows no navigation circles there (`test_no_navigation_circles`), so Gizmos > Navigate is gone:

- UV and Image Editor: a plain switch for the transform gizmos; its popover only for the
  compositor's image, which has a row of its own (Active Node).
- Movie Clip Editor: no button (the circles were its only gizmos).
- Sequencer's Preview: the popover without Navigate."""

import time

import test_canvas_touches_clip as clip
import test_drawer_regions as drawers
import test_header_popovers_by_touch as pop

AREA = "_a = [a for a in bpy.context.screen.areas if a.ui_type == %r][0]\n_s = _a.spaces.active\n"
ON = AREA + "result = _s.show_gizmo"


def _header(b):
    """What the drawer editor's header shows (the lower row; the 3D view's is above)."""
    return sorted({v.text for v in b.views() if v.text and v.frame[1] > 300 and
                   v.cls in ("SKButton", "SKToggleButton")})


def _button(b, name):
    found = [v for v in b.views() if v.text == name and v.frame[1] > 300 and
             v.cls in ("SKButton", "SKToggleButton")]
    assert found, "the drawer's header has no %r button: %r" % (name, _header(b))
    return max(found, key=lambda v: v.frame[1])


def _end_of_the_header(b, names):
    """The header's last buttons are `names`, in this order, each 44 pt to a touch and in reach, with
    no hole: buttons of one group touch, groups stand 16 pt apart."""
    row = sorted((v for v in b.views() if v.text and v.frame[1] > 300 and abs(v.frame[3] - 38) < 1 and
                  v.cls in ("SKButton", "SKToggleButton")), key=lambda v: v.frame[0])[-len(names):]
    print("END", [(v.text, [round(f, 1) for f in v.frame], v.get("hs"), v.get("v")) for v in row])
    assert [v.text for v in row] == names, "the header ends with %r" % [v.text for v in row]
    for v in row:
        assert v.reachable and min(v.get("hs") or v.frame[2:]) >= 43.5, "under 44 pt: %r" % v
    gaps = [q.frame[0] - (p.frame[0] + p.frame[2]) for p, q in zip(row, row[1:])]
    assert all(-0.5 <= g <= 17.0 for g in gaps), "a hole in the header: %r" % gaps
    return row


def _looks(b, name):
    """The pixels of a header button as it is drawn."""
    x, y, w, h = _button(b, name).frame
    pw, _, rows, bpp, _ = b.picture("gizmo_switch")
    k = pw / b.first(cls="GHOSTUIWindow").frame[2]
    return [px[int(x * k) * bpp:int((x + w) * k) * bpp] for px in rows[int(y * k):int((y + h) * k)]]


def _changed(p, q):
    return sum(1 for a, c in zip(p, q) for i in range(len(a)) if abs(a[i] - c[i]) > 24)


def test_the_uv_editors_gizmo_button_is_a_plain_switch(b):
    b.reset("TOUCH")
    drawers._drawer(b, "UV")
    names = _header(b)
    print("HEADER uv", names)
    assert "Gizmos" not in names, "the UV Editor's Gizmos popover is still there: %r" % names
    _end_of_the_header(b, ["Show Gizmo", "Show Overlays", "Overlays"])
    seen = []
    for on in (True, False, True):
        # What a person sees, and what VoiceOver says ("1" on, "0" off, as UIKit's switches).
        assert b.py(ON % "UV") is on, "a tap did not change Show Gizmo to %r" % on
        said = _button(b, "Show Gizmo").get("v")
        assert said == ("1" if on else "0"), "VoiceOver says %r with Show Gizmo %r" % (said, on)
        seen.append(_looks(b, "Show Gizmo"))
        b.tap(_button(b, "Show Gizmo"), settle=1.2)
    off, back = _changed(seen[0], seen[1]), _changed(seen[0], seen[2])
    print("LOOKS on to off:", off, "on to on:", back)
    assert off > 100 and back < off / 4, "on and off look the same (%d, %d)" % (off, back)


def test_the_clip_editor_has_no_gizmo_button(b):
    b.reset("TOUCH")
    drawers._drawer(b, "CLIP_EDITOR")
    b.py(clip.CLIP + "\n" + AREA % "CLIP_EDITOR" +
         "_s.clip = bpy.data.movieclips[0]\n_a.tag_redraw()\nresult = None")
    time.sleep(1.0)
    names = _header(b)
    print("HEADER clip", names)
    assert "Overlays" in names, "the Clip Editor's header is not up: %r" % names
    assert not {"Gizmos", "Show Gizmo"} & set(names), "a dead gizmo button: %r" % names
    _end_of_the_header(b, ["Lock Selection", "Clip Display", "Show Overlays", "Overlays"])


def test_the_previews_gizmos_popover_has_no_navigate(b):
    b.reset("TOUCH")
    drawers._drawer(b, "SEQUENCE_EDITOR")
    b.py(AREA % "SEQUENCE_EDITOR" + "_s.view_type = 'PREVIEW'\n_a.tag_redraw()\nresult = None")
    time.sleep(1.5)
    print("HEADER preview", _header(b))
    b.tap(_button(b, "Gizmos"), settle=0.8)
    popover = [v for v in b.views() if v.cls in b.POPUP_CLASSES]
    assert popover, "no popover opened"
    dead = b.find(text="Navigate", inside=popover[-1], shown=False, refresh=False)
    assert not dead, "the popover still has Navigate"
    pop._native(b, "SEQUENCER_PT_gizmo_display", ["Viewport Gizmos", "Active Tools"])


VIEWER = ("_sc = bpy.context.scene\n"
          "_t = bpy.data.node_groups.new('Bench Comp', 'CompositorNodeTree')\n"
          "_sc.compositing_node_group = _t\n"
          "_v = _t.nodes.new('CompositorNodeViewer')\n_c = _t.nodes.new('CompositorNodeRGB')\n"
          "_t.links.new(_c.outputs[0], _v.inputs[0])\n_t.nodes.active = _v\n"
          "_sc.render.resolution_x = _sc.render.resolution_y = 64\n"
          "bpy.ops.render.render()\n"
          "result = [(i.name, i.type) for i in bpy.data.images]")


def test_the_compositors_image_keeps_its_gizmos_popover(b):
    b.reset("TOUCH")
    images = b.py(VIEWER)
    print("IMAGES", images)
    assert ["Viewer Node", "COMPOSITING"] in [list(i) for i in images], "no viewer image: %r" % images
    drawers._drawer(b, "IMAGE_EDITOR")
    b.py(AREA % "IMAGE_EDITOR" + "_s.mode = 'VIEW'\n_s.image = bpy.data.images['Viewer Node']\n"
         "_a.tag_redraw()\nresult = None")
    time.sleep(1.5)
    print("HEADER viewer", _header(b))
    b.tap(_button(b, "Gizmos"), settle=0.8)
    popover = [v for v in b.views() if v.cls in b.POPUP_CLASSES]
    assert popover, "no popover opened"
    dead = b.find(text="Navigate", inside=popover[-1], shown=False, refresh=False)
    pop._native(b, "IMAGE_PT_gizmo_display", ["Viewport Gizmos", "Active Node"])
    assert not dead, "the popover still has Navigate"
