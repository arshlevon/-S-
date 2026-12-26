# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, the testers' T3) One list of add-ons for Touch and Desktop.

A tester: an add-on enabled in one interface was off in the other, since each keeps preferences of
its own (`userpref_touch.blend`, `userpref_classic.blend`). The enabled add-ons with their own
preferences, and the extension repositories, are now those of the interface being left
(`preferences_share_addons`, wm_ios_native_ui.cc). The first switch after the update joins two
lists that differ, so nothing is switched off; the interface being left wins for an add-on in
both; `addons_one_list.txt` in the config directory says it was done.

The add-ons are the bench's own: a legacy one with a preference, and test_extensions' extension in
a second repository."""

import os
import time

import test_extensions as ext

NAMES = ("sharit_bench_addon_a", "sharit_bench_addon_b")
CODE = '''bl_info = {"name": "%s", "blender": (5, 0, 0), "category": "Object"}
import bpy
class Prefs(bpy.types.AddonPreferences):
    bl_idname = __name__
    number: bpy.props.IntProperty(default=1)
def register():
    bpy.utils.register_class(Prefs)
def unregister():
    bpy.utils.unregister_class(Prefs)
'''
ADDONS = "bpy.context.preferences.addons"
CONFIG = "import os\n_c = bpy.utils.user_resource('CONFIG')\n"
REPO_MODULE = "bl_ext.%s.%s" % (ext.TWO, ext.EXT_TWO)


def _switch(b, style):
    """The other interface, as a script sets it: its preferences are loaded at once."""
    b.py("bpy.context.preferences.view.interface_style = %r\nresult = None" % style)
    time.sleep(2.0)
    b.wait_until(lambda: b.py("result = bpy.context.preferences.view.interface_style") == style,
                 timeout=10.0, what="the %s interface" % style)


def _on(b, name):
    """In the list, and running."""
    return b.py("import sys\n_m = sys.modules.get(%r)\n"
                "result = [%r in %s, bool(getattr(_m, '__addon_enabled__', False))]\n"
                % (name, name, ADDONS))


def _enable(b, name, on=True):
    b.py("bpy.ops.preferences.addon_%s(module=%r)\nresult = None"
         % ("enable" if on else "disable", name))
    assert _on(b, name) == [on, on], "%s was not turned %s" % (name, "on" if on else "off")


def _number(b, name, value=None):
    if value is not None:
        b.py("%s[%r].preferences.number = %d\nresult = None" % (ADDONS, name, value))
    return b.py("result = %s[%r].preferences.number" % (ADDONS, name))


def _marker(b, there):
    b.py(CONFIG + "_f = os.path.join(_c, 'addons_one_list.txt')\n"
         + ("open(_f, 'w').write('1')\n" if there else "os.path.exists(_f) and os.remove(_f)\n")
         + "result = None")


def _setup(b):
    b.reset()
    for name in NAMES:
        b.py("import os\n_d = bpy.utils.user_resource('SCRIPTS', path='addons', create=True)\n"
             "open(os.path.join(_d, %r + '.py'), 'w').write(%r)\nresult = None"
             % (name, CODE % name))
    b.py("import addon_utils\naddon_utils.modules_refresh()\nresult = None")
    _marker(b, True)


def _save(b):
    """-=S=- (usd, 12-24) The clean-up saved: each switch above saved the preferences with the
    test's add-ons or repository in them, and the bench ends the app without its quit."""
    b.py("bpy.ops.wm.save_userpref()\nresult = None")


def _clean_up(b):
    b.py("result = bpy.context.preferences.view.interface_style")
    if b.py("result = bpy.context.preferences.view.interface_style") != "TOUCH":
        _switch(b, "TOUCH")
    for name in NAMES:
        b.py("import os\nif %r in %s:\n    bpy.ops.preferences.addon_disable(module=%r)\n"
             "_f = os.path.join(bpy.utils.user_resource('SCRIPTS', path='addons'), %r + '.py')\n"
             "os.path.exists(_f) and os.remove(_f)\nresult = None" % (name, ADDONS, name, name))
    _marker(b, True)
    _save(b)
    b.reset()


def _both_ways(b, first, second):
    """Enabled in `first`, with its preference: so in `second`. Disabled there: so in `first`."""
    one = NAMES[0]
    if first != "TOUCH":
        _switch(b, first)
    _enable(b, one)
    _number(b, one, 7)
    _switch(b, second)
    assert _on(b, one) == [True, True], "enabled in %s, in %s: %r" % (first, second, _on(b, one))
    assert _number(b, one) == 7, "its preference in %s: %r" % (second, _number(b, one))
    _enable(b, one, False)
    _switch(b, first)
    assert _on(b, one) == [False, False], "disabled in %s, in %s: %r" % (
        second, first, _on(b, one))


def test_enabled_or_disabled_in_touch_is_so_in_desktop(b):
    _setup(b)
    try:
        _both_ways(b, "TOUCH", "CLASSIC")
    finally:
        _clean_up(b)


def test_enabled_or_disabled_in_desktop_is_so_in_touch(b):
    _setup(b)
    try:
        _both_ways(b, "CLASSIC", "TOUCH")
    finally:
        _clean_up(b)


def test_lists_that_differ_are_joined_once(b):
    """As before the update: Desktop's own file holds the second add-on (and the first with
    another number), Touch the first; no marker. The first switch keeps both, Touch's number
    winning; after it a disable is a disable."""
    one, two = NAMES
    _setup(b)
    try:
        # Desktop's file, as it was kept with a list of its own.
        _switch(b, "CLASSIC")
        _enable(b, two)
        _enable(b, one)
        _number(b, one, 3)
        _switch(b, "TOUCH")
        _enable(b, two, False)
        _number(b, one, 7)
        _marker(b, False)
        _switch(b, "CLASSIC")
        assert [_on(b, n) for n in NAMES] == [[True, True]] * 2, "joined: %r" % [
            _on(b, n) for n in NAMES]
        assert _number(b, one) == 7, "the interface left wins: %r" % _number(b, one)
        assert b.py(CONFIG + "result = os.path.exists(os.path.join(_c, 'addons_one_list.txt'))")
        _switch(b, "TOUCH")
        assert _on(b, two) == [True, True], "joined, back in Touch: %r" % _on(b, two)
        _enable(b, two, False)
        _switch(b, "CLASSIC")
        assert _on(b, two) == [False, False], "joined a second time: %r" % _on(b, two)
    finally:
        _clean_up(b)


def test_an_extension_of_another_repository_loads_in_desktop(b):
    b.reset()
    _marker(b, True)
    ext._second_repo(b, True)
    try:
        name = ext._zip_other(b, ext.EXT_TWO)
        b.py("bpy.ops.extensions.package_install_files(filepath=%r, repo=%r, "
             "enable_on_install=True)\nresult = None"
             % (os.path.join(ext._dir(b), name), ext.TWO))
        assert _on(b, REPO_MODULE) == [True, True]
        _switch(b, "CLASSIC")
        assert b.py("result = any(r.module == %r for r in "
                    "bpy.context.preferences.extensions.repos)" % ext.TWO), "no repository"
        assert _on(b, REPO_MODULE) == [True, True], "in Desktop: %r" % _on(b, REPO_MODULE)
    finally:
        _switch(b, "TOUCH")
        ext._second_repo(b, False)
        _save(b)
        b.reset()


def test_a_launch_straight_into_the_other_interface_has_them_too(b):
    """Enabled in Touch, Startup Interface Desktop, the app closed and opened."""
    one = NAMES[0]
    _setup(b)
    startup = "bpy.context.preferences.view.startup_interface = %r\nresult = None"
    try:
        _enable(b, one)
        _number(b, one, 7)
        b.py("bpy.ops.wm.save_userpref()\nresult = None")
        b.py(startup % "CLASSIC")
        b.quit()
        b.launch()
        b.wait_until(lambda: b.py("result = bpy.context.preferences.view.interface_style")
                     == "CLASSIC", timeout=15.0, what="Desktop at launch")
        assert _on(b, one) == [True, True], "after a launch in Desktop: %r" % _on(b, one)
        assert _number(b, one) == 7
    finally:
        b.py(startup % "TOUCH")
        _clean_up(b)


def test_the_first_time_in_desktop_has_touchs_add_ons(b):
    """No Desktop preferences yet (a new install): Blender's factory ones, with Touch's list."""
    one = NAMES[0]
    _setup(b)
    aside = (CONFIG + "_f = os.path.join(_c, 'userpref_classic.blend')\n_g = _f + '.aside'\n"
             "if os.path.exists(%s):\n    os.replace(%s, %s)\nresult = None")
    try:
        _enable(b, one)
        _number(b, one, 7)
        b.py(aside % ("_f", "_f", "_g"))
        _switch(b, "CLASSIC")
        assert _on(b, one) == [True, True], "the first time in Desktop: %r" % _on(b, one)
        assert _number(b, one) == 7
    finally:
        if b.py("result = bpy.context.preferences.view.interface_style") != "TOUCH":
            _switch(b, "TOUCH")
        b.py(aside % ("_g", "_g", "_f"))
        _clean_up(b)


def test_these_tests_leave_nothing_in_the_saved_preferences(b):
    """-=S=- (usd, 12-24) After two of them, the app closed and opened: none of their add-ons, no
    second repository, in Touch and in Desktop. (Left there, they failed three of test_extensions'
    installs in the whole-set run of 12-23.)"""
    left = ("result = [m for m in %s.keys() if 'sharit_bench' in m]"
            " + [r.name for r in bpy.context.preferences.extensions.repos if r.module == %r]"
            % (ADDONS, ext.TWO))
    ext._leftovers(b)
    test_a_launch_straight_into_the_other_interface_has_them_too(b)
    test_an_extension_of_another_repository_loads_in_desktop(b)
    b.quit()
    b.launch()
    try:
        for style in ("TOUCH", "CLASSIC"):
            if b.py("result = bpy.context.preferences.view.interface_style") != style:
                _switch(b, style)
            assert b.py(left) == [], "saved, in %s: %r" % (style, b.py(left))
    finally:
        _switch(b, "TOUCH")
        ext._leftovers(b)
        b.reset()
