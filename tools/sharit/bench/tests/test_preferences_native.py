# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Touch's Preferences, native (-=S=- 12-06, the user: "the preference window still looks like
blender in touch mode"; decision 40).

From Blender's sources (`space_userpref.py`): the sections are `Preferences.active_section`'s
items; Interface's panels are `USERPREF_PT_interface_*` (Display's `show_splash` is "Splash
Screen"), Viewport's `USERPREF_PT_viewport_*` (Display's `show_object_info` is "Object Info");
`USERPREF_HT_header` shows Save Preferences while `use_preferences_save` is off;
`USERPREF_MT_save_load` holds Auto-Save Preferences."""

import time

import prefs_steps as prefs

SECTIONS = ("p = bpy.context.preferences\n"
            "items = p.bl_rna.properties['active_section'].enum_items\n"
            "result = [i.name for i in items if i.identifier != 'KEYMAP' and\n"
            "          (i.identifier != 'EXPERIMENTAL' or p.view.show_developer_ui)]")
VIEW = "bpy.context.preferences.view"


def _flip_switch(b, text, prop):
    before = b.py("result = " + prop)
    switch = b.scroll_to(b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL)),
                         text=text, cls="SKSwitch")
    b.tap(switch, settle=0.6)
    b.wait_until(lambda: b.py("result = " + prop) != before, what="%s switched by a tap" % text)
    return before


def test_preferences_is_a_native_sheet_with_blenders_sections(b):
    """The Preferences button opens the native sheet: a sidebar of Blender's sections in its
    order, Interface's panels as native rows (Resolution Scale), and Done closes it. No Blender
    window opens."""
    b.py("bpy.context.preferences.active_section = 'INTERFACE'")
    prefs.open_native(b)
    try:
        names = b.py(SECTIONS)
        shown = [v.text for v in b.find(cls="UILabel", inside=b.one(ident=prefs.SIDEBAR))]
        for name in names[:6]:
            assert name in shown, "%r is not in the sidebar: %r" % (name, shown)
        # (The Keymap waits for the keyboard and shortcut work, a later release: the user, 12-06.)
        assert "Keymap" not in shown, "the sidebar shows Keymap"
        b.wait_for(text="Resolution Scale", timeout=5.0)
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
    finally:
        prefs.close_native(b)


def test_a_switch_in_interface_sets_the_preference(b):
    """Interface > Display > Splash Screen: a tap sets `view.show_splash`, as Blender's own
    checkbox does; a second tap puts it back."""
    b.py("bpy.context.preferences.active_section = 'INTERFACE'")
    prefs.open_native(b)
    try:
        before = _flip_switch(b, "Splash Screen", VIEW + ".show_splash")
        _flip_switch(b, "Splash Screen", VIEW + ".show_splash")
        assert b.py("result = " + VIEW + ".show_splash") == before
    finally:
        prefs.close_native(b)


def test_viewport_is_native_too(b):
    """The sidebar's Viewport: its panels as native rows; Display > Object Info sets
    `view.show_object_info`."""
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Viewport")
        b.wait_for(text="Limit Size", shown=False, timeout=5.0)  # (Further down: Textures.)
        before = _flip_switch(b, "Object Info", VIEW + ".show_object_info")
        _flip_switch(b, "Object Info", VIEW + ".show_object_info")
        assert b.py("result = " + VIEW + ".show_object_info") == before
        assert b.py("result = bpy.context.preferences.active_section") == "VIEWPORT"
    finally:
        prefs.close_native(b)


def test_a_section_not_native_yet_opens_blenders_own(b):
    """Add-ons (not native yet; Themes and Lights are since 12-07): its sidebar row opens
    Blender's own Preferences at Add-ons, so no setting is out of reach. That window shows that
    section only (the user, 12-07: from Blender's own list "even if I go back up to interface
    or viewport ... it never goes back to liquid glass"): its sections' list, Blender's
    navigation bar, is not drawn; Done closes it and the native sheet is back."""
    prefs.open_blender(b, "Add-ons")
    try:
        assert b.py("result = bpy.context.preferences.active_section") == "ADDONS"
        time.sleep(0.8)
        nav = [blk for blk in b.blender_ui()
               if blk.get("area") == "PREFERENCES" and blk.get("region") == "NAVIGATION_BAR" and
               any(but.get("shown") for but in blk.get("buttons", []))]
        regions = b.py("result = [r.width for w in bpy.context.window_manager.windows[1:]\n"
                       "          for a in w.screen.areas if a.type == 'PREFERENCES'\n"
                       "          for r in a.regions if r.type == 'NAVIGATION_BAR']")
        assert not nav or all(w <= 1 for w in regions), \
            "Blender's window shows its sections' list (%r)" % regions
        b.tap(b.wait_for(text="Done", cls="UIButton"))
        b.wait_gone(text="Done", cls="UIButton")
        # The sheet again.
        b.wait_for(ident=prefs.SIDEBAR, timeout=6.0)
        b.wait_still(b.one(ident=prefs.SIDEBAR))
        time.sleep(0.4)
    finally:
        if b.find(text="Done", cls="UIButton"):
            b.tap(b.one(text="Done", cls="UIButton"))
            b.wait_gone(text="Done", cls="UIButton")
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        b.py("bpy.context.preferences.active_section = 'INTERFACE'")


def test_save_preferences_shows_while_auto_save_is_off(b):
    """Blender's header: Save Preferences shows while the preferences don't save themselves.
    Auto-save off (set by a script here: the menu is UIKit's own), the sheet shows Save
    Preferences; auto-save back on, it goes."""
    b.py("bpy.context.preferences.use_preferences_save = False")
    try:
        prefs.open_native(b)
        b.wait_until(lambda: [v for v in b.find(text="Save Preferences") if v.visible[2] > 0] or
                     [v for v in b.find(text="* Save Preferences") if v.visible[2] > 0],
                     timeout=4.0, what="Save Preferences in the bar")
        b.py("bpy.context.preferences.use_preferences_save = True")
        time.sleep(1.2)  # (The bar follows within half a second.)
        assert not [v for v in b.find(text="Save Preferences") if v.visible[2] > 0]
    finally:
        b.py("bpy.context.preferences.use_preferences_save = True")
        prefs.close_native(b)


# Piece 2 (-=S=- 12-06): a switch of each further native section, by Blender's name for it
# (`space_userpref.py`'s panels): the sidebar's section, its row, the preference it sets.
SWITCHES = (
    ("Editing", "Enter Edit Mode", "bpy.context.preferences.edit.use_enter_edit_mode"),
    ("Animation", "Show Warning", "bpy.context.preferences.edit.use_auto_keying_warning"),
    ("Input", "Continuous Grab", "bpy.context.preferences.inputs.use_mouse_continuous"),
    ("System", "Global Undo", "bpy.context.preferences.edit.use_global_undo"),
    ("Save & Load", "Save Prompt", "bpy.context.preferences.view.use_save_prompt"),
)


def test_each_further_section_is_native_and_its_switch_sets_the_preference(b):
    """Editing, Animation, Input, System and Save & Load: native rows (no Blender window opens);
    a switch of each, tapped, sets its preference; a second tap puts it back."""
    prefs.open_native(b)
    faults = []
    try:
        for section, text, prop in SWITCHES:
            prefs.show_section(b, section)
            if b.find(text="Done", cls="UIButton"):
                faults.append("%s opened Blender's Preferences" % section)
                break
            try:
                before = _flip_switch(b, text, prop)
                _flip_switch(b, text, prop)
                if b.py("result = " + prop) != before:
                    faults.append("%s > %s did not go back" % (section, text))
            except Exception as e:  # (Each section's own fault, then the next.)
                faults.append("%s > %s: %s" % (section, text, str(e).splitlines()[-1][:160]))
    finally:
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
    assert not faults, "; ".join(faults)


DIRS = "bpy.context.preferences.filepaths.script_directories"
CLEAR_DIRS = ("while len(%s):\n    bpy.ops.preferences.script_directory_remove(index=0)\n"
              "result = 1" % DIRS)
FONTS = "bpy.context.preferences.filepaths.font_directory"


def _in_detail(b, **how):
    detail = b.one(ident=prefs.DETAIL)
    return sorted([v for v in b.find(inside=detail, **how) if v.visible[2] > 0],
                  key=lambda v: v.frame[1])


def _picked(b, folder):
    """The system's folder picker (out of the bench's sight) answered with `folder`, through the
    app's own step, as `test_modifier_reach.py` does."""
    import test_modifier_reach as picker
    picker.wait_selector(b, "folder")
    assert picker.files(b, "pick:" + folder).startswith("picked"), "the picker's answer refused"


def test_file_paths_is_native_with_path_rows_and_script_directories(b):
    """File Paths (`USERPREF_PT_file_paths_*`): native rows, each path with its folder button.
    Fonts' button opens the system's folder picker and the folder picked is the path.
    Script Directories: Add opens the picker too (`preferences.script_directory_add` is a folder
    selector; the directory is named after its folder), and each one's Remove removes that one
    (`script_directory_remove(index=i)`): of two, the second's Remove leaves the first."""
    import os
    for name in ("bench_fonts", "bench_scripts_a", "bench_scripts_b"):
        os.makedirs(os.path.join(b.docs, name), exist_ok=True)
    fonts_before = b.py("result = " + FONTS)
    b.py(CLEAR_DIRS)
    prefs.open_native(b)
    try:
        prefs.show_section(b, "File Paths")
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
        b.wait_for(text="Fonts", timeout=5.0)
        assert b.py("result = bpy.context.preferences.active_section") == "FILE_PATHS"

        # Fonts' folder button (the first path row's).
        browse = _in_detail(b, ident="op:buttons.directory_browse")
        assert browse, "no folder button by a path"
        b.tap(browse[0], settle=0.5)
        _picked(b, "bench_fonts")
        b.wait_until(lambda: "bench_fonts" in b.py("result = " + FONTS), timeout=4.0,
                     what="Fonts set to the folder picked")

        scroller = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
        for folder in ("bench_scripts_a", "bench_scripts_b"):
            b.tap(b.scroll_to(scroller, text="Add", cls="SKButton"), settle=0.5)
            _picked(b, folder)
            b.wait_until(lambda: folder in b.py("result = [d.name for d in %s]" % DIRS),
                         timeout=4.0, what="%s added as a script directory" % folder)
        # (Both items in sight: scrolled to the section after them.)
        b.scroll_to(scroller, text="Applications")
        b.wait_until(lambda: len(_in_detail(b, text="Remove", cls="SKButton")) == 2,
                     timeout=5.0, what="a Remove for each script directory")
        removes = _in_detail(b, text="Remove", cls="SKButton")
        b.tap(removes[-1], settle=0.6)
        time.sleep(1.0)
        left = b.py("result = [d.name for d in %s]" % DIRS)
        assert left == ["bench_scripts_a"], "after the second's Remove: %r (Removes at %r)" % (
            left, [r.frame for r in removes])
    finally:
        import test_modifier_reach as picker
        if not picker.files(b, "read").startswith("none"):
            picker.files(b, "cancel")
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        b.py(CLEAR_DIRS)
        b.py("%s = %r\nresult = 1" % (FONTS, fonts_before))


THEME_WIRE = "bpy.context.preferences.themes[0].view_3d.wire"


def test_themes_is_native_with_its_areas_and_reset(b):
    """Themes (`space_userpref.py`: `USERPREF_PT_theme` and the panels
    `ThemeGenericClassGenerator` makes, one per theme area): native, a section per area by its
    name (3D Viewport...), each with its struct's settings (`_theme_generic`: 3D Viewport's
    "Wire" color among them) and its pointers as sub-sections; Reset is Blender's
    `preferences.reset_default_theme`, tapped: a changed color comes back."""
    default = b.py("result = list(%s)" % THEME_WIRE)
    b.py("%s = (1.0, 0.0, 1.0)\nresult = 1" % THEME_WIRE)
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Themes")
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
        assert b.py("result = bpy.context.preferences.active_section") == "THEMES"
        scroller = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
        b.wait_for(text="Reset", cls="SKButton", timeout=6.0)
        # (The sections, scrolled out of sight or not: `scroll_to` only goes down.)
        headers = [v.text for v in b.find(cls="SKSectionHeader",
                                          inside=b.one(ident=prefs.DETAIL), shown=False)]
        for area in ("User Interface", "3D Viewport", "Outliner", "Text Style", "Strip Colors"):
            assert area in headers, "no %s section: %r" % (area, headers)
        # 3D Viewport opened: Blender's own settings of it, Wire among them.
        b.tap(b.scroll_to(scroller, text="3D Viewport", cls="SKSectionHeader"), settle=0.8)
        assert b.scroll_to(scroller, text="Wire"), "3D Viewport shows no Wire"
        # Reset, by touch: the theme back to Blender's default.
        # (Reset is at the top: back up there by the sidebar's row, as a person might.)
        prefs.show_section(b, "Themes")
        b.tap(b.wait_for(text="Reset", cls="SKButton"), settle=1.0)
        b.wait_until(lambda: [round(v, 3) for v in b.py("result = list(%s)" % THEME_WIRE)] ==
                     [round(v, 3) for v in default], timeout=5.0,
                     what="Reset giving the Wire color back")
    finally:
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        b.py("%s = %r\nresult = 1" % (THEME_WIRE, tuple(default)))


USER_MATCAPS = ("result = [l.name for l in bpy.context.preferences.studio_lights\n"
                "          if l.is_user_defined and l.type == 'MATCAP']")
INSTALL_MATCAP = """
import os
d = bpy.utils.system_resource('DATAFILES', path="studiolights/matcap")
names = sorted(f for f in os.listdir(d) if f.endswith(('.exr', '.png')))
bpy.ops.preferences.studiolight_install(directory=d, files=[{"name": names[0]}], type='MATCAP')
result = names[0]
"""


def test_lights_is_native_and_a_matcap_is_removed_by_its_row(b):
    """Lights (`StudioLightPanelMixin`): MatCaps, HDRIs and Studio Lights with Install..., and
    the user's own lights of each kind, each by its name with Blender's Remove
    (`preferences.studiolight_uninstall`, `index` = the light's own index). A MatCap installed
    (Blender's own, by script: the system picker is the user's), removed by a tap on its row's
    Remove; the Editor's Edit Studio Light switch sets `system.use_studio_light_edit`."""
    for name in b.py(USER_MATCAPS):
        b.py("l = [l for l in bpy.context.preferences.studio_lights if l.name == %r][0]\n"
             "bpy.ops.preferences.studiolight_uninstall(index=l.index)\nresult = 1" % name)
    installed = b.py(INSTALL_MATCAP)
    assert b.py(USER_MATCAPS), "the MatCap did not install"
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Lights")
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
        assert b.py("result = bpy.context.preferences.active_section") == "LIGHTS"
        headers = [v.text for v in b.find(cls="SKSectionHeader",
                                          inside=b.one(ident=prefs.DETAIL), shown=False)]
        for title in ("MatCaps", "HDRIs", "Studio Lights", "Editor"):
            assert title in headers, (title, headers)
        b.wait_for(text=installed, shown=False, timeout=5.0)
        scroller = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
        removes = [v for v in b.find(text="Remove", cls="SKButton",
                                     inside=b.one(ident=prefs.DETAIL)) if v.visible[2] > 0]
        assert removes, "no Remove for the MatCap"
        b.tap(sorted(removes, key=lambda v: v.frame[1])[0], settle=0.8)
        b.wait_until(lambda: not b.py(USER_MATCAPS), timeout=5.0,
                     what="the MatCap removed by its row's Remove")
        # The Editor (closed): its Edit Studio Light switch.
        b.tap(b.scroll_to(scroller, text="Editor", cls="SKSectionHeader"), settle=0.8)
        before = _flip_switch(b, "Edit Studio Light", "bpy.context.preferences.system.use_studio_light_edit")
        _flip_switch(b, "Edit Studio Light", "bpy.context.preferences.system.use_studio_light_edit")
        assert b.py("result = bpy.context.preferences.system.use_studio_light_edit") == before
    finally:
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        for name in b.py(USER_MATCAPS):
            b.py("l = [l for l in bpy.context.preferences.studio_lights if l.name == %r][0]\n"
                 "bpy.ops.preferences.studiolight_uninstall(index=l.index)\nresult = 1" % name)


SUPPORT_URL = "import bl_operators.wm as w\nresult = w.SHARIT_DONATE_URL"


def test_buy_me_coffee_is_native_and_its_button_opens_the_link(b):
    """Buy Me Coffee (`USERPREF_PT_donate`; the words: `BLI_sharit_support.hh`): native, its
    sentence and its button (`wm.sharit_support_open`, by `wm.url_open`): a tap hands the shipped
    link to UIApplication's openURL (the app's own record of it, `test_donate.py`'s hook)."""
    import test_donate as donate
    shipped = b.py(SUPPORT_URL)
    b.py(donate.HOOK_ON)
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Buy Me Coffee")
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
        assert b.py("result = bpy.context.preferences.active_section") == "DONATE"
        b.wait_for(text="-=S=- is free and open source. If it helps your work, you can support "
                   "its development.", timeout=5.0)
        button = b.wait_for(text="Buy Me Coffee", cls="SKButton", timeout=5.0)
        b.tap(button, settle=0.8)
        b.wait_until(lambda: b.py(donate.OPENED), timeout=4.0, what="openURL called")
        assert b.py(donate.OPENED) == [shipped], b.py(donate.OPENED)
    finally:
        b.py(donate.HOOK_OFF)
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)


def test_navigation_is_native_with_the_gamepads_live_lines(b):
    """Navigation (`USERPREF_PT_navigation_*`): native; Orbit & Pan's Orbit Around Selection
    switch sets `inputs.use_rotate_around_active`; Gamepad's lines follow the controller as
    Blender's do: none, then the bench's stand-in by name (it reports no battery)."""
    b.gamepad_off()
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Navigation")
        assert not b.find(text="Done", cls="UIButton"), "Blender's Preferences window opened"
        assert b.py("result = bpy.context.preferences.active_section") == "NAVIGATION"
        headers = [v.text for v in b.find(cls="SKSectionHeader",
                                          inside=b.one(ident=prefs.DETAIL), shown=False)]
        for title in ("Orbit & Pan", "Zoom", "Fly & Walk", "Gamepad"):
            assert title in headers, (title, headers)
        before = _flip_switch(b, "Orbit Around Selection",
                              "bpy.context.preferences.inputs.use_rotate_around_active")
        _flip_switch(b, "Orbit Around Selection",
                     "bpy.context.preferences.inputs.use_rotate_around_active")
        assert b.py("result = bpy.context.preferences.inputs.use_rotate_around_active") == before
        line = lambda ident: next((v.text for v in b.find(ident=ident, shown=False) if v.text), "")
        b.wait_until(lambda: line("prefs.gamepad.connection") == "No controller connected",
                     timeout=4.0, what="no controller")
        b.gamepad()
        b.wait_until(lambda: line("prefs.gamepad.connection") ==
                     "Connected: SHARiT bench controller", timeout=4.0, what="the stand-in named")
        b.wait_until(lambda: line("prefs.gamepad.battery") == "Battery level not supported",
                     timeout=4.0, what="no battery reported")
    finally:
        b.gamepad_off()
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
