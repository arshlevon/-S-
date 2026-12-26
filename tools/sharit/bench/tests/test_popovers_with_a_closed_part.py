# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Every popover with a part closed at first: opened, a value changed in it, still open
(-=S=- interface, 12-24).

Such a popover crashed the app at the first value changed in it (LAND43; see
`test_popover_refresh_has_its_window`). Which popovers have such a part is not listed by hand: it
is read from Blender's own scripts (`_candidates`): the panels opened as popovers (`popover(`,
`popover_group(`, `wm.call_panel`) with a child panel closed at first (`DEFAULT_CLOSED`) or a part
drawn closed (`layout.panel(..., default_closed=True)`, also through a helper).

One test per mode of the 3D view and per editor: each of them whose poll passes there is opened as
Blender's buttons open it (`wm.call_panel`), its first switch is tapped twice, and each time
Blender has the value, the popover shows it and is still open. The 3D view's own icons (Shading,
Overlays) open theirs another way: two tests by touch. A popover with nothing to switch in one mode
needs a switch in another. The last test counts them, and fails when what was never opened or never
changed is not what `NOT_REACHED` and `NO_SWITCH` say."""

import ast
import glob
import os
import re
import time

import test_audit_probe as probe
import test_audit_probe_editors as editors
import test_header_hold as hh

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "..", "..", "..", "..", "scripts"))
NAME = re.compile(r"[A-Z0-9]+_PT_\w+")
# Never opened by this module, and why.
NOT_REACHED = {
    # Our Preferences show it as a section of Get Extensions, not as a popover: a value is
    # changed there by `test_preferences_native.get_extensions_repository_switch_enables_it`.
    "USERPREF_PT_extensions_repos",
}
# Opened, with nothing in it to switch.
NO_SWITCH = set()
# Drawn by Blender, not by us: its closed part has a button of Blender's own that the reader does
# not take. (Touch's row has no button for it; the header of the Classic style has.)
BLENDERS = {("VIEW3D_PT_tools_brush_shape", "Texture Paint")}
_opened, _ran = {}, set()


def _sources():
    for part in ("startup", "addons_core"):
        for path in sorted(glob.glob(os.path.join(SCRIPTS, part, "**", "*.py"), recursive=True)):
            with open(path, encoding="utf-8") as f:
                yield f.read()


def _candidates():
    """The panels opened as popovers that have a part closed at first."""
    classes, helpers, opened, groups = {}, {}, set(), set()
    for text in _sources():
        if "_PT_" not in text and "default_closed" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ClassDef):
                values = {s.targets[0].id: ast.unparse(s.value).strip("'\"") for s in node.body
                          if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)}
                draws = [ast.unparse(s) for s in node.body if isinstance(s, ast.FunctionDef) and
                         s.name.startswith("draw")]
                bases = [ast.unparse(x).split(".")[-1] for x in node.bases]
                classes[node.name] = ([x for x in bases if x != node.name], values,
                                      "\n".join(draws))
            elif isinstance(node, ast.FunctionDef):
                helpers.setdefault(node.name, []).append(ast.unparse(node))
            elif isinstance(node, ast.Call):
                called = ast.unparse(node.func).split(".")[-1]
                if called == "popover_group":
                    groups |= {k.value.value for k in node.keywords if k.arg == "context" and
                               isinstance(k.value, ast.Constant)}
                elif "popover" in called or called == "call_panel":
                    for given in node.args + [k.value for k in node.keywords]:
                        opened |= set(NAME.findall(ast.unparse(given)))
        for call in re.finditer(r"wm\.call_panel.{0,160}", text, re.S):
            opened |= set(NAME.findall(call.group(0)))

    def value(name, key):
        if name not in classes:
            return None
        bases, values, _ = classes[name]
        return values.get(key) or next((v for v in (value(x, key) for x in bases) if v), None)

    def drawn(name):
        if name not in classes:
            return ""
        bases, _, draws = classes[name]
        return draws or "\n".join(drawn(x) for x in bases)

    # The helpers that draw a closed part, and those that call one of them, at any depth. (Only
    # names defined once: a call does not say which of several `draw_settings` it means.)
    calls = {n: set(re.findall(r"\b(\w+)\(", texts[0])) for n, texts in helpers.items()
             if len(texts) == 1}
    closing = {n for n in calls if "default_closed=True" in helpers[n][0]}
    more = closing
    while more:
        more = {n for n in calls if n not in closing and calls[n] & closing}
        closing |= more
    children = {}
    for name in classes:
        children.setdefault(value(name, "bl_parent_id"), []).append(name)

    def has_closed(name):
        text = drawn(name)
        return ("default_closed=True" in text or
                bool(closing & set(re.findall(r"\b(\w+)\(", text))) or
                any("DEFAULT_CLOSED" in (value(c, "bl_options") or "") or has_closed(c)
                    for c in children.get(name, [])))

    opened |= {n for n in classes if value(n, "bl_context") in groups and
               not value(n, "bl_parent_id") and "_PT_" in n}
    return sorted(n for n in opened if n in classes and has_closed(n))


AREA = ("import bpy\nw = bpy.context.window_manager.windows[0]\n"
        "a = max(w.screen.areas, key=lambda x: x.width * x.height)\n"
        "r = [x for x in a.regions if x.type == 'WINDOW'][0]\n")
POLL = AREA + """
result = []
with bpy.context.temp_override(window=w, area=a, region=r):
    for n in %r:
        c = getattr(bpy.types, n, None)
        try:
            if c and c.bl_space_type == a.type and (not hasattr(c, 'poll') or c.poll(bpy.context)):
                result.append(n)
        except Exception:
            pass
"""
OPEN = AREA + ("with bpy.context.temp_override(window=w, area=a, region=r):\n"
               "    bpy.ops.wm.call_panel('INVOKE_DEFAULT', name=%r, keep_open=True)\nresult = 1\n")


def _change_a_value(b, popover, what):
    """The popover's first switch tapped twice; its name, or None with no switch."""
    switches = [v for v in b.find(cls="SKSwitch", inside=popover, shown=False)
                if (v.get("id") or "").startswith("prop:") and v.get("en", 1)]
    if not switches:
        return None
    ident, text = switches[0].get("id"), switches[0].text
    value = "import bpy\nresult = bool(%s)" % ident[len("prop:"):]
    first = b.py(value, window=False)
    for want in (not first, first):
        b.tap(b.scroll_to(popover, ident=ident, cls="SKSwitch"), settle=0.3)
        b.wait_until(lambda: b.py(value, window=False) == want, timeout=4.0,
                     what="%s: %s %s in Blender" % (what, text, want))
        time.sleep(0.6)  # (The block made and read again, some ticks later: the crash was there.)
        assert b.find(cls="SKPopoverContainer"), "%s closed at %s's change" % (what, text)
        shown = b.find(ident=ident, cls="SKSwitch", shown=False)
        assert shown and shown[0].get("v") == ("1" if want else "0"), (
            "%s: %s is %s in Blender, the popover shows %r" % (
                what, text, want, shown and shown[0].get("v")))
    return text


def _close(b, what):
    """By Esc: such a popover is as tall as the screen, so a tap at a fixed place is often in it."""
    b.key("ESC", settle=0.3)
    b.wait_until(lambda: not b.find(cls="SKPopoverContainer") and not b.find(cls="SKMenuPopover"),
                 timeout=4.0, what="%s closed by Esc" % what)


def _walk(b, label):
    wrong = []
    for name in b.py(POLL % (_candidates(),)):
        what = "%s in %s" % (name, label)
        b.py(OPEN % name)
        time.sleep(0.8)
        popovers = b.find(cls="SKPopoverContainer")
        if popovers:
            switched = _change_a_value(b, popovers[-1], what)
            _opened.setdefault(name, []).append((label, switched))
        elif any("popover_create_block" in (r.get("blocks") or []) for r in b.blender_drawn()
                 if r.get("popup")):
            if (name, label) not in BLENDERS:
                wrong.append("%s: Blender draws it" % what)
        print("timing popover", what, _opened[name][-1][1] if popovers else "(not opened)",
              flush=True)
        _close(b, what)
    _ran.add(label)
    assert not wrong, wrong


def _in_mode(b, label, make, mode):
    b.reset()
    try:
        b.py(probe.SETUP_3D % {"make": probe._indent(make or "pass"), "mode": mode,
                               "after": probe._indent("pass")}, timeout=30.0)
        time.sleep(1.0)
        _walk(b, label)
    finally:
        b.py(editors.BACK, timeout=30.0)
        b.reset()


def _in_editor(b, label, area, ui, setup=""):
    b.reset()
    try:
        b.py(editors.AREA % {"type": area, "ui": ui} + setup + "\nresult = 1\n", timeout=30.0)
        time.sleep(1.0)
        _walk(b, label)
    finally:
        b.py(editors.BACK, timeout=30.0)
        b.reset()


PENCIL = "bpy.ops.object.grease_pencil_add(type='STROKE')\n"


def test_in_object_mode(b):
    _in_mode(b, "Object Mode", "", None)


def test_in_mesh_edit_mode(b):
    _in_mode(b, "Edit Mode", "", "EDIT")


def test_in_sculpt_mode(b):
    _in_mode(b, "Sculpt Mode", "", "SCULPT")


def test_in_vertex_paint(b):
    _in_mode(b, "Vertex Paint", "", "VERTEX_PAINT")


def test_in_weight_paint(b):
    _in_mode(b, "Weight Paint", "", "WEIGHT_PAINT")


def test_in_texture_paint(b):
    _in_mode(b, "Texture Paint", "", "TEXTURE_PAINT")


def test_in_pose_mode(b):
    _in_mode(b, "Pose Mode", "bpy.ops.object.armature_add()\n", "POSE")


def test_in_curves_sculpt(b):
    _in_mode(b, "curves' Sculpt Mode", "bpy.ops.object.curves_random_add()\n", "SCULPT_CURVES")


def test_in_grease_pencil_draw(b):
    _in_mode(b, "Grease Pencil Draw", PENCIL, "PAINT_GREASE_PENCIL")


def test_in_grease_pencil_sculpt(b):
    _in_mode(b, "Grease Pencil Sculpt", PENCIL, "SCULPT_GREASE_PENCIL")


def test_in_grease_pencil_weight_paint(b):
    _in_mode(b, "Grease Pencil Weight Paint", PENCIL, "WEIGHT_GREASE_PENCIL")


def test_in_grease_pencil_vertex_paint(b):
    _in_mode(b, "Grease Pencil Vertex Paint", PENCIL, "VERTEX_GREASE_PENCIL")


def test_in_particle_edit(b):
    _in_mode(b, "Particle Edit", "bpy.ops.object.particle_system_add()\n"
             "ob.particle_systems[0].settings.type = 'HAIR'\n", "PARTICLE_EDIT")


def test_in_the_image_editors_paint_mode(b):
    _in_editor(b, "Image Editor, Paint", "IMAGE_EDITOR", "IMAGE_EDITOR", editors.IMAGE_PAINT)


def test_in_the_timeline(b):
    _in_editor(b, "Timeline", "DOPESHEET_EDITOR", "TIMELINE")


def test_in_the_outliner(b):
    _in_editor(b, "Outliner", "OUTLINER", None)


def _by_icon(b, icon):
    b.reset()
    try:
        hh.open_options(b, icon)
        time.sleep(0.8)
        popover = b.find(cls="SKPopoverContainer")
        assert popover, "%s's options opened no popover" % icon
        assert _change_a_value(b, popover[-1], icon), "%s has no switch to change" % icon
        # (By a tap in the view, clear of it: Esc does not close these two, found 12-24.)
        b.tap(b.view3d_point(0.1, 0.9), settle=0.5)
        assert not b.find(cls="SKPopoverContainer"), "a tap in the view left %s's open" % icon
    finally:
        b.reset()


def test_shading_by_its_icon(b):
    _by_icon(b, "Shading")


def test_overlays_by_its_icon(b):
    _by_icon(b, "Overlays")


def test_zz_every_one_was_opened(b):
    """(Last by its name: it reads what the others did, so it judges only a whole run.)"""
    found = _candidates()
    never = [n for n in found if n not in _opened]
    print("timing popovers: %d with a part closed at first, %d opened, not opened: %r" % (
        len(found), len(found) - len(never), never), flush=True)
    assert len(found) >= 10, "the scan finds only %r" % found
    if len(_ran) >= 16:
        assert set(never) == set(NOT_REACHED), "not opened: %r, expected %r" % (
            never, sorted(NOT_REACHED))
        still = [n for n in _opened if not any(switched for _, switched in _opened[n])]
        assert set(still) == set(NO_SWITCH), "no value changed in %r, expected %r" % (
            still, sorted(NO_SWITCH))
