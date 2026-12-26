# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Asset Browser's catalogs in Touch (-=S=-, editors, 12-14: "Fix them first", A3; the user,
12-12: no Blender-looking sidebar in Touch).

Blender's Asset Browser (manual: Editors > Asset Browser, "Source List" and "Asset Catalogs"): the
tool region's tree lists the library's catalogs under "All"; a click on one shows only that
catalog's assets (`params.catalog_id`, the active catalog's UUID). Touch shows that tree as a
native list ("Catalogs"), Blender's own region closed under it. Asset Details (the `TOOL_PROPS`
region) is left out of Touch for 1.05: closed, and no button for it in the bar."""

import time

import test_drawer_headers_anim as anim

SPACE = anim.SPACE
CATALOG = SPACE % "ASSETS" + "result = str(_s.params.catalog_id)"
NONE = "00000000-0000-0000-0000-000000000000"
# (From the pane's test module, 12-24: rule 41, the dock's Asset Library pane is gone.)
ASSETS = SPACE % "ASSETS"
# The assets listed, by what a Select All selects: each name with its catalog's UUID.
LISTED = ASSETS + """_r = [r for r in _a.regions if r.type == 'WINDOW'][0]
with bpy.context.temp_override(area=_a, region=_r, space_data=_s):
    bpy.ops.file.select_all(action='SELECT')
    result = [[x.name, str(x.metadata.catalog_id)] for x in (bpy.context.selected_assets or [])]
    bpy.ops.file.select_all(action='DESELECT')
"""
# The library, and which of its assets are listed (all, one catalog's or the unassigned), and that
# catalog.
STATE = ASSETS + """_p = _s.params
result = [_p.asset_library_reference, _p.asset_catalog_visibility, str(_p.catalog_id)]"""
# Essentials' catalog paths by UUID, from its own catalog definition file ("UUID:path:simple name";
# manual: Asset Catalogs, "Catalog Definition Files").
ESSENTIALS_PATHS = """import os
_f = os.path.join(bpy.utils.system_resource('DATAFILES'), 'assets', 'blender_assets.cats.txt')
result = {}
for _line in open(_f, encoding='utf-8'):
    _line = _line.strip()
    if _line and not _line.startswith(('#', 'VERSION')) and _line.count(':') >= 2:
        _id, _path, _simple = _line.split(':', 2)
        result[_id] = _path
"""


def _file_regions_drawn(b):
    return sorted(r.get("region") for r in b.blender_drawn()
                  if r.get("area") == "FILE_BROWSER" and r.get("region") != "WINDOW")


def _rows(b, table):
    """The list's rows, top to bottom (not its section title, "Catalog", nor the row above it with
    the library: -=S=- interface, 12-24, rule 41)."""
    library = [v.frame[1] + v.frame[3] for v in b.find(ident="catalogs.library")]
    rows = [v for v in b.find(cls="UILabel", inside=table)
            if v.text and v.text != "Catalog" and v.reachable and
            (not library or v.center[1] > library[0])]
    return sorted(rows, key=lambda v: v.frame[1])


def test_the_asset_browsers_catalogs_are_a_native_list_and_a_tap_filters(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.py(SPACE % "ASSETS" + "_s.params.asset_library_reference = 'ALL'")
    table = b.wait_for(text="Catalogs", cls="UITableView", timeout=8.0)
    b.wait_until(lambda: len(_rows(b, b.one(text="Catalogs", cls="UITableView"))) >= 3, timeout=8.0,
                 what="the catalogs of All libraries in the list")
    assert _file_regions_drawn(b) == [], "Blender draws %r of the Asset Browser" % _file_regions_drawn(b)
    names = [v.text for v in _rows(b, table)]
    assert names[0] == "All", names
    assert b.py(CATALOG) == NONE, b.py(CATALOG)
    def tap(name):
        b.tap(next(v for v in _rows(b, b.one(text="Catalogs", cls="UITableView")) if v.text == name))

    first, second = [n for n in names if n not in ("All", "Unassigned")][:2]
    tap(first)
    b.wait_until(lambda: b.py(CATALOG) != NONE, timeout=5.0,
                 what="the tap on %r choosing that catalog" % first)
    one = b.py(CATALOG)
    tap(second)
    b.wait_until(lambda: b.py(CATALOG) not in (NONE, one), timeout=5.0,
                 what="the tap on %r choosing that catalog" % second)
    # "All" shows every catalog again; Blender keeps the last catalog's id with it and has no
    # property for which of the three is shown, so the list is read as it stands: taps go on
    # choosing after it.
    tap("All")
    tap(first)
    b.wait_until(lambda: b.py(CATALOG) == one, timeout=5.0,
                 what="the tap on %r choosing it again after All" % first)


def test_asset_details_is_left_out_of_touch(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.py(SPACE % "ASSETS" + "_s.show_region_tool_props = True")
    b.wait_for(text="Catalogs", cls="UITableView", timeout=8.0)
    assert _file_regions_drawn(b) == [], "Blender draws %r of the Asset Browser" % _file_regions_drawn(b)
    assert not b.find(text="Asset Details", cls="SKToggleButton"), "the bar offers Asset Details"


def _tap_row(b, name):
    b.tap(next(v for v in _rows(b, b.one(text="Catalogs", cls="UITableView")) if v.text == name))


def test_a_catalog_lists_only_its_own_assets_and_its_childrens(b):
    """Essentials' Brushes: its assets are in its child catalogs ("only the assets in that catalog
    and its child catalogs will be listed", the manual). All lists everything again."""
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.py(ASSETS + "_s.params.asset_library_reference = 'ESSENTIALS'")
    b.wait_until(lambda: "Brushes" in [v.text for v in _rows(
        b, b.one(text="Catalogs", cls="UITableView"))], timeout=10.0, what="Essentials' catalogs")
    b.wait_until(lambda: len(b.py(LISTED)) > 100, timeout=10.0, what="Essentials' assets")
    everything = len(b.py(LISTED))
    _tap_row(b, "Brushes")
    b.wait_until(lambda: 0 < len(b.py(LISTED)) < everything, timeout=8.0, what="fewer assets")
    time.sleep(1.0)  # (The list filtered again in full.)
    paths = b.py(ESSENTIALS_PATHS)
    listed = {paths.get(cid, "?" + cid) for _name, cid in b.py(LISTED)}
    outside = sorted(p for p in listed if p != "Brushes" and not p.startswith("Brushes/"))
    assert not outside, "assets of other catalogs listed: %r" % outside
    assert [p for p in listed if p.startswith("Brushes/")], sorted(listed)
    _tap_row(b, "All")
    b.wait_until(lambda: len(b.py(LISTED)) == everything, timeout=8.0, what="everything again")


def _in_drawer(b, library, name):
    """The drawer's Asset Browser with every asset of `library` listed, its row `name` in reach."""
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.py(ASSETS + "_s.params.asset_catalog_visibility = 'ALL'\n"
         "_s.params.asset_library_reference = %r" % library)
    b.wait_until(lambda: name in [v.text for v in _rows(
        b, b.one(text="Catalogs", cls="UITableView"))], timeout=10.0, what="%s's row" % name)


def test_a_child_catalog_lists_only_its_own_assets(b):
    """Brushes unfolded by its arrow, the first catalog in it tapped."""
    _in_drawer(b, "ESSENTIALS", "Brushes")
    try:
        paths = b.py(ESSENTIALS_PATHS)
        everything = len(b.py(LISTED))
        table = b.one(text="Catalogs", cls="UITableView")
        row = next(v for v in _rows(b, table) if v.text == "Brushes")
        for arrow in b.find(text="Expand", cls="UIButton", inside=table):
            if abs(arrow.center[1] - row.center[1]) < 10.0:
                b.tap(arrow, settle=0.9)
        kids = {p.split("/")[1] for p in paths.values() if p.startswith("Brushes/")}
        shown = [v.text for v in _rows(b, b.one(text="Catalogs", cls="UITableView"))]
        child = next((n for n in shown if n in kids), None)
        assert child, "no catalog of Brushes' in the list: %r" % shown
        _tap_row(b, child)
        b.wait_until(lambda: paths.get(b.py(STATE)[2]) == "Brushes/" + child, timeout=5.0,
                     what="%s chosen (%r)" % (child, paths.get(b.py(STATE)[2])))
        assert b.py(STATE)[1] == "CATALOG", b.py(STATE)
        b.wait_until(lambda: 0 < len(b.py(LISTED)) < everything, timeout=8.0, what="fewer assets")
        time.sleep(1.0)  # (The list filtered again in full.)
        listed = {paths.get(cid, "?" + cid) for _name, cid in b.py(LISTED)}
        want = "Brushes/" + child
        outside = sorted(p for p in listed if p != want and not p.startswith(want + "/"))
        assert listed and not outside, "%s lists assets of %r" % (child, outside)
    finally:
        b.reset()


# A library of the person's own: one asset in a catalog, one in none.
SHELF = "11111111-2222-4333-8444-555555555555"
OWN_LIBRARY = """import os, shutil, tempfile
_d = os.path.join(tempfile.gettempdir(), 'sharit_bench_unassigned')
_libs = bpy.context.preferences.filepaths.asset_libraries
for _l in [l for l in _libs if l.name == 'Bench Unassigned']:
    _libs.remove(_l)
shutil.rmtree(_d, ignore_errors=True)
if %r:
    os.makedirs(_d)
    with open(os.path.join(_d, 'blender_assets.cats.txt'), 'w') as _f:
        _f.write('VERSION 1\\n\\n%s:Shelf:Shelf\\n')
    for _name, _id in (('In Shelf', '%s'), ('In None', '')):
        _ob = bpy.data.objects.new(_name, None)
        _ob.asset_mark()
        if _id:
            _ob.asset_data.catalog_id = _id
        bpy.data.libraries.write(os.path.join(_d, _name + '.blend'), {_ob}, fake_user=True)
        bpy.data.objects.remove(_ob)
    _libs.new(name='Bench Unassigned', directory=_d)
result = 1
"""


def test_unassigned_lists_the_assets_in_no_catalog_and_all_lists_both_again(b):
    b.reset()
    b.py(OWN_LIBRARY % (True, SHELF, SHELF))
    try:
        _in_drawer(b, "Bench Unassigned", "Unassigned")

        def lists(what, names):
            b.wait_until(lambda: sorted(n for n, _id in b.py(LISTED)) == names, timeout=10.0,
                         what="%s: %r (%r)" % (what, names, b.py(LISTED)))
        lists("All", ["In None", "In Shelf"])
        _tap_row(b, "Unassigned")
        b.wait_until(lambda: b.py(STATE)[1] == "UNASSIGNED", timeout=5.0, what="Unassigned chosen")
        lists("Unassigned", ["In None"])
        _tap_row(b, "Shelf")
        lists("Shelf", ["In Shelf"])
        _tap_row(b, "All")
        lists("All again", ["In None", "In Shelf"])
    finally:
        b.py(OWN_LIBRARY % (False, SHELF, SHELF))
        b.reset()
