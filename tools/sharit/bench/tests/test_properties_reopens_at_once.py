"""-=S=- (interface, 12-23, the master's decision 12-23 10:55) Properties reopens at once.

The user, on the iPad: the dock's panes "all show up pretty quickly"; "I want them all to be
pretty snappy". Properties was the slow one: a close from the toolbar removed its native host
(`SHPanelHost`) and every open built it again, 13 sections and 152 rows, about 275 ms of work
before it showed (370 ms from the tap; the Outliner about 125 ms).

Now a close keeps the host, hidden and off Blender's message bus (`sync_hosts` in
`sharit_panels.mm`), and a reopen shows it and updates its values. It rebuilds only what no
longer fits: the set of sections is compared (the host's signature), not assumed, so another
object, another type or another tab picked while it was closed shows on the reopen. A file
loaded while it is closed removes it (`drop_kept_hosts`), so no row of the old file shows.

Tests: a reopen within the Outliner's time (plus the margin of test_panes_open_at_once, 50 ms);
another object and a light picked while closed; a file loaded while closed (with its screens, and
without them, where the Properties editor stays and only the drop removes the kept host); and
the same in the drawer, where another editor takes Properties' place meanwhile. The quick-taps
test (test_panes_open_at_once) covers taps in a row on Properties' icon.
"""
import time

import test_drawer_any_editor as dae
import test_drawer_regions as dr
import test_panes_open_at_once as pao

PROPS = [p for p in pao.PANES if p[0] == "Properties"][0]
OUTLINER = [p for p in pao.PANES if p[0] == "Outliner"][0]
CONTEXT = ("for _a in bpy.context.screen.areas:\n"
           "    if _a.type == 'PROPERTIES':\n"
           "        _a.spaces.active.context = %r\n"
           "result = 1\n")
ACTIVE = ("_o = bpy.data.objects[%r]\n"
          "for _s in bpy.context.view_layer.objects:\n"
          "    _s.select_set(False)\n"
          "_o.select_set(True)\n"
          "bpy.context.view_layer.objects.active = _o\n"
          "result = _o.type\n")


def _active_object(b):
    """The Object tab's Active Object field and what it says (OBJECT_PT_context_object)."""
    section = b.find(ident="OBJECT_PT_context_object")
    if not section:
        return None
    found = b.find(text="Active Object", cls="SKSearchField", inside=section[0])
    return found[0].get("v") if found else None


def _open(b):
    if not pao._lit(b, PROPS[1]):
        b.tap(pao._toggle(b, PROPS[1]), settle=0.8)


def _close(b):
    if pao._lit(b, PROPS[1]):
        b.tap(pao._toggle(b, PROPS[1]), settle=0.8)


def _shows_object(b, name, others=()):
    """Properties shows `name`'s Object tab: its Active Object field says `name` (no row of
    another object's: the field is the tab's first row, built from the object it shows)."""
    b.wait_until(lambda: _active_object(b) == name, timeout=6.0,
                 what="Properties showing %s (it shows %r)" % (name, _active_object(b)))
    assert _active_object(b) not in others


def _start(b):
    b.reset()
    b.py(CONTEXT % "OBJECT")
    pao._close_all(b)
    b.py(ACTIVE % "Cube")
    _open(b)
    _shows_object(b, "Cube")
    _close(b)
    time.sleep(0.6)


def test_a_reopen_is_within_the_outliners_time(b):
    """After a first open, Properties opens again whole no later than the Outliner does (each
    timed twice, the slower of the Outliner's held), with no fade."""
    _start(b)
    try:
        times = {"Outliner": [], "Properties": []}
        for _ in range(2):
            for name, how, what in (OUTLINER, PROPS):
                times[name].append(pao._timed(b, name, how, what))
                time.sleep(0.5)
        pao._record(b, "properties reopens", {"%s %d" % (n, i): t for n, ts in times.items()
                                              for i, t in enumerate(ts)})
        bar = max(t["full_after_tap"] for t in times["Outliner"])
        for t in times["Properties"]:
            assert t["full_after_tap"] <= bar + pao.MARGIN_MS, (
                "Properties whole %.0f ms after the tap, the Outliner by %.0f ms (all: %r)"
                % (t["full_after_tap"], bar, times))
            assert t["full"] - t["first"] <= pao.MARGIN_MS, ("a fade", t)
    finally:
        pao._close_all(b)


def test_another_object_and_a_light_picked_while_closed_show_on_the_reopen(b):
    """Properties closed on the Cube's Object tab; an Empty (Other) made active, then reopened:
    its rows. Closed again; the Light made active and the Data tab picked: a light's
    panels on the reopen, and its values (its energy)."""
    _start(b)
    try:
        b.py("_e = bpy.data.objects.new('Other', None)\n"
             "bpy.context.scene.collection.objects.link(_e)\nresult = 1")
        assert b.py(ACTIVE % "Other") == "EMPTY"
        _open(b)
        _shows_object(b, "Other", others=("Cube",))
        _close(b)
        b.py("_l = bpy.data.objects.new('Light', bpy.data.lights.new('Light', 'POINT'))\n"
             "bpy.context.scene.collection.objects.link(_l)\nresult = 1")
        assert b.py(ACTIVE % "Light") == "LIGHT"
        b.py(CONTEXT % "DATA")
        b.py("bpy.data.objects['Light'].data.energy = 777.0\nresult = 1")
        _open(b)
        b.wait_for(ident="DATA_PT_context_light", timeout=6.0)
        energy = b.wait_for(text="Power", cls="SKNumberField", timeout=6.0)
        assert "777" in (energy.get("v") or ""), ("the light's power", energy.get("v"))
        assert not b.find(ident="OBJECT_PT_context_object", shown=True), \
            "the Object tab's panels shown on the Data tab"
    finally:
        b.py(CONTEXT % "OBJECT")
        pao._close_all(b)


def _loaded_while_closed(b, load_ui):
    """A file saved with its cube named Fresh, loaded while Properties is closed."""
    _start(b)
    path = b.py("import os\nresult = os.path.expanduser('~/Documents/run/sharit_reopen.blend')")
    try:
        b.py("bpy.data.objects['Cube'].name = 'Fresh'\n"
             "bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)\n"
             "bpy.data.objects['Fresh'].name = 'Cube'\nresult = 1" % path)
        b.py("bpy.ops.wm.open_mainfile(filepath=%r, load_ui=%r)\n" % (path, load_ui),
             timeout=60.0, window=False)
        b.wait_until(lambda: "Fresh" in b.py("result = [o.name for o in bpy.data.objects]"),
                     what="the saved file loaded")
        b.py(CONTEXT % "OBJECT")
        b.py(ACTIVE % "Fresh")
        _open(b)
        _shows_object(b, "Fresh", others=("Cube",))
    finally:
        # -=S=- (interface, 12-24) Load UI back on, as test_import_menu.py does: Blender keeps the
        # last load's setting (`G_FILE_NO_UI`) and the bench's reset does not clear it. Left off,
        # every later reset kept the screens, and the Properties tab, of the test before.
        if not load_ui:
            b.py("bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)\n"
                 "bpy.ops.wm.open_mainfile(filepath=%r, load_ui=True)\n" % (path, path),
                 timeout=60.0, window=False)
        pao._close_all(b)
        b.py("import os\nif os.path.exists(%r): os.remove(%r)\nresult = 1" % (path, path))
        b.reset()


def test_a_file_loaded_while_closed_shows_no_stale_rows(b):
    _loaded_while_closed(b, True)


def test_a_file_loaded_without_its_screens_while_closed_shows_no_stale_rows(b):
    _loaded_while_closed(b, False)


DRAWER_BAR_MS = 200.0  # (The master's bar for Touch's openings, 12-23: whole under 200 ms.)


def _pick_timed(b, name, what):
    """An editor picked for the drawer from the Editors list, its last tap timed."""
    for group in dae._groups(b):
        rows = [r for r in dae._open_submenu(b, group) if r.text == name]
        if rows:
            assert pao._ask(b, "arm " + what) == ["armed"]
            b.tap(rows[0], settle=0.0)
            time.sleep(3.2)
            got = dict(w.split("=", 1) for w in pao._ask(b, "result") if "=" in w)
            t = {k: float(v) for k, v in got.items()}
            assert t["full"] >= 0, "%s: never shown whole (%r)" % (name, t)
            t["full_after_tap"] = t["full"] - t["tap"]
            t["first_after_tap"] = t["first"] - t["tap"]
            return t
    raise AssertionError("no %s in the lists" % name)


def test_the_drawers_properties_is_whole_at_once_when_picked_again(b):
    """Properties picked for the drawer, another editor, Properties again (twice): whole within
    the bar. The first pick, which builds the panels, is only recorded."""
    _start(b)
    try:
        times = {"drawer first": _pick_timed(b, "Properties", PROPS[2])}
        for i in range(2):
            dae._pick(b, "Info")
            time.sleep(1.2)
            times["drawer again %d" % i] = _pick_timed(b, "Properties", PROPS[2])
        pao._record(b, "properties in the drawer", times)
        for i in range(2):
            t = times["drawer again %d" % i]
            assert t["full_after_tap"] <= DRAWER_BAR_MS, ("Properties in the drawer", times)
        _shows_object(b, "Cube")
    finally:
        b.reset()


def test_another_object_picked_while_the_drawer_shows_another_editor(b):
    """The drawer's own editor turned to Properties, to Info and back, another object made
    active meanwhile: that object's rows, none of the first's."""
    _start(b)
    try:
        dr._drawer(b, "INFO")
        # (By its index: the dock's Properties is another editor of the type.)
        at = b.py("result = [i for i, a in enumerate(bpy.context.screen.areas)\n"
                  "          if a.ui_type == 'INFO'][0]\n")
        turn = "bpy.context.screen.areas[" + str(at) + "].ui_type = %r\nresult = 1\n"
        b.py(turn % "PROPERTIES")
        b.py(CONTEXT % "OBJECT")
        _shows_object(b, "Cube")
        b.py(turn % "INFO")
        time.sleep(1.2)
        assert _active_object(b) is None, "Properties' panels over another editor"
        b.py("_e = bpy.data.objects.new('Other', None)\n"
             "bpy.context.scene.collection.objects.link(_e)\nresult = 1")
        assert b.py(ACTIVE % "Other") == "EMPTY"
        b.py(turn % "PROPERTIES")
        _shows_object(b, "Other", others=("Cube",))
    finally:
        b.reset()
