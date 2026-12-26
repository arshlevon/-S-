# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, A25) Properties' first open builds what shows; a closed section when it opens.

The user, of the toolbar's panes: "I want them all to be pretty snappy." A reopen is quick
(test_properties_reopens_at_once); the first open still built every row of every section, closed
ones too: 152 rows for the Object tab, about 40 of which show. "All Properties (automatic
layout)", closed by default, has one for every property of the object. Now a closed section is its
header until it opens (`sk_buildsWhenOpened`, sharit_panels.mm). These tests hold what that must
not change: a section opened late has its rows, they edit, they follow Blender, and they stay
right through a close, an undo and another object."""

import re
import time

import prefs_steps as prefs
import test_section_states as ss

ALL = "All Properties (automatic layout)"
ROW = 'prop:bpy.data.objects["%s"].pass_index'


def _panel(b):
    """Properties' list (found while its top shows; it stays the same view as it scrolls)."""
    return [v for v in b.find(cls="SKScrollView")
            if b.find(text="Transform", cls="SKSectionHeader", inside=v)][0]


def _rows(b, name="Cube"):
    """The controls of the object's Pass Index in open sections, scrolled out of sight too (it is
    in Relations and in All Properties, both closed at first)."""
    return b.find(ident=ROW % name, shown=False)


def _built(b, mark):
    """The rows of each build of a host since `mark`, from the app's trace."""
    with open(b.run + "/sharit_trace.log", "rb") as f:
        f.seek(mark)
        return [int(n) for n in re.findall(rb"panels refresh: build end, (\d+) rows", f.read())]


def _tap_header(b, panel, name, want):
    b.tap(b.scroll_to(panel, text=name, cls="SKSectionHeader"), settle=0.6)
    b.wait_until(lambda: ss._state(b, name) == want, timeout=4.0, what="%s %s" % (name, want))


def _says(b, value, name="Cube"):
    b.wait_until(lambda: any(str(value) in ((v.get("v") or ""), (v.text or "")) for v in _rows(b, name)),
                 timeout=4.0, what="Pass Index showing %d (%r)" % (
                     value, [(v.get("v"), v.text) for v in _rows(b, name)]))


def test_a_closed_sections_rows_are_made_when_it_opens(b):
    b.quit()
    b.launch()
    b.reset()
    mark = prefs.trace_mark(b)
    ss._object_tab(b)
    built = _built(b, mark)
    print("rows built at the first open: %r" % built)
    assert built and max(built) < 100, "the first open built %r rows (152 with every closed section's)" % built
    panel = _panel(b)
    _tap_header(b, panel, "Relations", "Expanded")
    b.wait_until(lambda: len(_rows(b)) == 1, timeout=4.0,
                 what="Relations' Pass Index (%d)" % len(_rows(b)))
    _tap_header(b, panel, ALL, "Expanded")
    b.wait_until(lambda: len(_rows(b)) == 2, timeout=4.0,
                 what="All Properties' Pass Index too (%d)" % len(_rows(b)))
    # Closed and opened again: the same rows, not made twice.
    _tap_header(b, panel, ALL, "Collapsed")
    _tap_header(b, panel, ALL, "Expanded")
    time.sleep(0.8)
    assert len(_rows(b)) == 2, "%d Pass Index rows after a close and an open" % len(_rows(b))


def test_a_section_opened_late_follows_blender_undo_and_another_object(b):
    b.reset()
    b.py("import bpy\n_o = bpy.data.objects.new('Bench Empty', None)\n"
         "bpy.context.scene.collection.objects.link(_o)\n_o.pass_index = 5\n"
         "bpy.data.objects['Cube'].pass_index = 3\nbpy.ops.ed.undo_push(message='three')")
    ss._object_tab(b)
    _tap_header(b, _panel(b), "Relations", "Expanded")
    _says(b, 3)
    b.py("import bpy\nbpy.data.objects['Cube'].pass_index = 7\nbpy.ops.ed.undo_push(message='seven')")
    _says(b, 7)
    b.tap(b.one(text="Undo", cls="SKButton"), settle=0.8)
    _says(b, 3)
    b.py("import bpy\n_o = bpy.data.objects['Bench Empty']\n"
         "for _s in bpy.context.view_layer.objects:\n    _s.select_set(False)\n"
         "_o.select_set(True)\nbpy.context.view_layer.objects.active = _o")
    b.wait_until(lambda: _rows(b, "Bench Empty"), timeout=5.0,
                 what="the empty's row, the section still open")
    _says(b, 5, "Bench Empty")
    assert not _rows(b), "the cube's row is still there"
