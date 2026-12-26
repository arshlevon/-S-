# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-24, rule 41 of notes/ux-1221-toolbar) The asset library is chosen in the
drawer's catalog list: one row on top, above the catalogs, that opens a menu. (Until then only the
dock's Asset Library pane had the choice; Blender's selector lies under the list.) The editor's
Library menu has the choice too, also with the list hidden.

Blender's manual, Asset Browser > Asset Library Region: the Asset Library is "All Libraries",
"Current File", "Essentials" or one of those added in the preferences."""

import time

import test_asset_catalogs as apc
import test_catalogs_shown_and_hidden as shown
import test_drawer_any_editor as any_editor
import test_drawer_headers_anim as anim
import test_drawer_name_picks as picks

LIBRARY = anim.SPACE % "ASSETS" + "result = _s.params.asset_library_reference"
NAMES = {"ALL": "All Libraries", "LOCAL": "Current File", "ESSENTIALS": "Essentials"}
OWN = "Bench Library"
# The person's own library: a folder with one file and one asset in it.
MAKE = """import bpy, os, tempfile
_dir = os.path.join(tempfile.gettempdir(), 'sharit_bench_library')
os.makedirs(_dir, exist_ok=True)
_ob = bpy.data.objects.new('Own Asset', None)
_ob.asset_mark()
bpy.data.libraries.write(os.path.join(_dir, 'own.blend'), {_ob}, fake_user=True)
bpy.data.objects.remove(_ob)
_libs = bpy.context.preferences.filepaths.asset_libraries
if %r not in [l.name for l in _libs]:
    _libs.new(name=%r, directory=_dir)
result = [l.name for l in _libs]
""" % (OWN, OWN)
TAKE_AWAY = """import bpy, os, shutil, tempfile
_libs = bpy.context.preferences.filepaths.asset_libraries
for _l in [l for l in _libs if l.name == %r]:
    _libs.remove(_l)
shutil.rmtree(os.path.join(tempfile.gettempdir(), 'sharit_bench_library'), ignore_errors=True)
result = [l.name for l in _libs]
""" % OWN


def _table(b):
    return b.wait_for(text="Catalogs", cls="UITableView", timeout=6.0)


def _button(b):
    """The row above the catalogs."""
    return b.wait_for(ident="catalogs.library", cls="SKPullDownButton", timeout=6.0)


def _choices(b):
    """The menu the row opens: [(name, checked)]."""
    return [(i["title"], bool(i.get("on"))) for i in b.system_menu(_button(b))]


def _catalogs(b):
    """The catalogs' rows on screen, top to bottom (not the list's title)."""
    return sorted([v for v in b.find(cls="UILabel", inside=_table(b))
                   if v.text and v.reachable and v.text not in ("Catalog", "Catalogs") and
                   v.frame[1] > _button(b).frame[1] + 44.0], key=lambda v: v.frame[1])


def _start(b, library="ALL"):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    # (After the reset above: the Cube is this file's one asset.)
    b.py("import bpy\nbpy.data.objects['Cube'].asset_mark()")
    b.py(anim.SPACE % "ASSETS" + "_s.params.asset_catalog_visibility = 'ALL'\n"
         "_s.params.asset_library_reference = %r" % library)
    shown._list_shown(b, "Layout")
    time.sleep(1.0)


def _is(b, library, name):
    b.wait_until(lambda: b.py(LIBRARY) == library, timeout=5.0,
                 what="the editor's library %s (%r)" % (library, b.py(LIBRARY)))
    b.wait_until(lambda: _button(b).get("v") == name, timeout=5.0,
                 what="the row naming %s (%r)" % (name, _button(b).get("v")))
    checked = [n for n, on in _choices(b) if on]
    assert checked == [name], "the menu checks %r" % checked


def _pick(b, library, name):
    b.system_menu(_button(b), pick=name)
    _is(b, library, name)


def _assets(b):
    return sorted(name for name, _ in b.py(apc.LISTED))


def _shows(b, what, names):
    b.wait_until(lambda: _assets(b) == names, timeout=12.0,
                 what="%s: the assets %r (%r)" % (what, names, _assets(b)))


def test_each_library_is_chosen_from_the_list(b):
    """The library, the mark and the assets follow each pick."""
    try:
        b.reset()
        assert OWN in b.py(MAKE)
        _start(b)
        names = [n for n, _ in _choices(b)]
        want = [NAMES["ALL"], NAMES["LOCAL"], NAMES["ESSENTIALS"], OWN]
        assert [n for n in names if n in want] == want, names
        _is(b, "ALL", NAMES["ALL"])
        _pick(b, "LOCAL", NAMES["LOCAL"])
        _shows(b, "Current File", ["Cube"])
        _pick(b, OWN, OWN)
        _shows(b, "the person's own library", ["Own Asset"])
        _pick(b, "ESSENTIALS", NAMES["ESSENTIALS"])
        b.wait_until(lambda: len(_assets(b)) > 1 and not {"Cube", "Own Asset"} & set(_assets(b)),
                     timeout=12.0, what="the assets of Essentials")
        _pick(b, "ALL", NAMES["ALL"])
        b.wait_until(lambda: {"Cube", "Own Asset"} <= set(_assets(b)), timeout=12.0,
                     what="every library's assets")
    finally:
        b.py(TAKE_AWAY)
        b.reset()


def test_the_row_takes_44_points_and_the_catalogs_begin_under_it(b):
    b.reset()
    b.py(TAKE_AWAY)  # (With no library of one's own the row is there too.)
    _start(b, "ESSENTIALS")
    table, button = _table(b).frame, _button(b)
    print("the list", table, "the row", button.frame, "the rows",
          [(r.text, r.frame[1]) for r in _catalogs(b)])
    b.shot("libraries_list")
    assert 44.0 <= button.frame[3] <= 46.0, "the row is %r" % (button.frame,)
    assert button.frame[1] - table[1] < 24.0, "the row begins at %r in %r" % (button.frame, table)
    assert table[0] <= button.frame[0] and \
        button.frame[0] + button.frame[2] <= table[0] + table[2], (button.frame, table)
    assert _catalogs(b) and _catalogs(b)[0].text == "All", [r.text for r in _catalogs(b)]
    names = [n for n, _ in _choices(b)]
    assert names[:3] == [NAMES["ALL"], NAMES["LOCAL"], NAMES["ESSENTIALS"]], names


def test_a_catalog_is_kept_where_the_library_has_it_and_else_all_shows(b):
    """Brushes is a catalog of Essentials, so of All Libraries too; this file has none."""
    try:
        b.reset()
        b.py(MAKE)
        _start(b, "ESSENTIALS")
        b.tap([r for r in _catalogs(b) if r.text == "Brushes"][0])
        b.wait_until(lambda: b.py(apc.STATE)[1] == "CATALOG", timeout=5.0, what="Brushes chosen")
        brushes = b.py(apc.STATE)[2]
        _pick(b, "ALL", NAMES["ALL"])
        assert b.py(apc.STATE)[1:] == ["CATALOG", brushes], b.py(apc.STATE)
        b.wait_until(lambda: len(_assets(b)) > 0 and "Cube" not in _assets(b), timeout=12.0,
                     what="the brushes of All Libraries")
        _pick(b, "LOCAL", NAMES["LOCAL"])
        assert b.py(apc.STATE)[1] == "ALL", b.py(apc.STATE)
        _shows(b, "Current File after Brushes", ["Cube"])
        b.wait_until(lambda: "Brushes" not in [r.text for r in _catalogs(b)], timeout=8.0,
                     what="no Essentials catalog with Current File")
    finally:
        b.py(TAKE_AWAY)
        b.reset()


def test_a_scripts_set_keeps_the_catalog_as_blender_does(b):
    """An add-on's script gets Blender's own behavior: the catalog stays chosen, nothing listed."""
    try:
        b.reset()
        b.py(MAKE)
        _start(b, "ESSENTIALS")
        b.tap([r for r in _catalogs(b) if r.text == "Brushes"][0])
        b.wait_until(lambda: b.py(apc.STATE)[1] == "CATALOG", timeout=5.0, what="Brushes chosen")
        brushes = b.py(apc.STATE)[2]
        b.py(anim.SPACE % "ASSETS" + "_s.params.asset_library_reference = 'LOCAL'")
        _is(b, "LOCAL", NAMES["LOCAL"])
        time.sleep(2.0)
        assert b.py(apc.STATE)[1:] == ["CATALOG", brushes], b.py(apc.STATE)
        assert _assets(b) == [], _assets(b)
        b.py(anim.SPACE % "ASSETS" + "_s.params.asset_catalog_visibility = 'ALL'")
        _shows(b, "the same library with All chosen", ["Cube"])
    finally:
        b.py(TAKE_AWAY)
        b.reset()


def test_the_library_menus_pick_goes_to_all_too(b):
    try:
        b.reset()
        b.py(MAKE)
        _start(b, "ESSENTIALS")
        b.tap([r for r in _catalogs(b) if r.text == "Brushes"][0])
        b.wait_until(lambda: b.py(apc.STATE)[1] == "CATALOG", timeout=5.0, what="Brushes chosen")
        b.tap([r for r in _library_menu(b) if r.text == NAMES["LOCAL"]][0])
        b.wait_until(lambda: b.py(LIBRARY) == "LOCAL", timeout=5.0, what="Current File picked")
        b.wait_until(lambda: b.py(apc.STATE)[1] == "ALL", timeout=5.0,
                     what="all assets (%r)" % (b.py(apc.STATE),))
        if b.find(cls=picks.MENU_ROW):
            picks.steps.close_list(b)
        _shows(b, "Current File from the menu, after Brushes", ["Cube"])
    finally:
        b.py(TAKE_AWAY)
        b.reset()


def _library_menu(b):
    b.tap(anim._in_bar(b, text="Menus", cls="SKButton"))
    b.wait_until(lambda: b.find(text="Library", cls=picks.MENU_ROW), timeout=5.0,
                 what="the bar's menus")
    time.sleep(0.5)
    return any_editor._open_submenu(b, b.find(text="Library", cls=picks.MENU_ROW)[0])


def test_with_the_list_hidden_the_library_menu_has_the_choice(b):
    try:
        _start(b)
        b.tap(shown._button(b))
        b.wait_until(lambda: not b.find(text="Catalogs", cls="UITableView"), timeout=6.0,
                     what="the list hidden")
        rows = _library_menu(b)
        names = [r.text for r in rows]
        assert names[:3] == [NAMES["ALL"], NAMES["LOCAL"], NAMES["ESSENTIALS"]], names
        assert "Refresh" in names, names
        b.shot("libraries_menu")
        assert [r.text for r in rows if picks._checked(r)] == [NAMES["ALL"]], \
            [(r.text, r.get("v")) for r in rows]
        b.tap([r for r in rows if r.text == NAMES["ESSENTIALS"]][0])
        b.wait_until(lambda: b.py(LIBRARY) == "ESSENTIALS", timeout=5.0,
                     what="Essentials from the menu (%r)" % b.py(LIBRARY))
        if b.find(cls=picks.MENU_ROW):
            picks.steps.close_list(b)
        b.tap(shown._button(b))
        shown._list_shown(b, "restored")
        _is(b, "ESSENTIALS", NAMES["ESSENTIALS"])
    finally:
        b.reset()


def test_the_file_keeps_the_library(b):
    path = b.py("import tempfile, os\n"
                "result = os.path.join(tempfile.gettempdir(), 'library.blend')")
    try:
        _start(b)
        _pick(b, "ESSENTIALS", NAMES["ESSENTIALS"])
        b.py("bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)" % path)
        b.py("bpy.ops.wm.read_homefile()")
        time.sleep(2.0)
        b.py("bpy.ops.wm.open_mainfile(filepath=%r, load_ui=True)" % path)
        time.sleep(2.0)
        if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
            picks.steps.toggle(b, "Drawer")
        b.wait_for(ident="drawer.bar.catalogs", timeout=8.0)
        shown._list_shown(b, "the file opened again")
        _is(b, "ESSENTIALS", NAMES["ESSENTIALS"])
    finally:
        b.py("import os\nos.path.exists(%r) and os.remove(%r)\nresult = None" % (path, path))
        b.py("bpy.ops.wm.read_homefile()")
        time.sleep(2.0)
