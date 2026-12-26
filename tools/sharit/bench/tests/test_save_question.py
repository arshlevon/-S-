# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25; the master's spec) Blender's questions that have check boxes, natively.

"Save changes before closing?" (File > New, Open) has a box for painted images ("Save 1 modified
image(s)") and one for asset catalogs not saved; "Images are not automatically saved with the
file" (Save) has the images' box. Blender drew all of them itself in Touch.

- One box: an alert whose buttons say what they save ("Save File and Images", "Save File Only",
  "Don't Save", "Cancel"; "Save File and Catalogs" for the catalogs).
- Two boxes: a sheet with a switch for each, Save and Cancel in its bar, "Don't Save" under them.

The question guards a person's work, so each answer is checked on the disk: the .blend's objects,
the PNG's pixels and the catalogs' file, not only the dialog."""

import time

import test_core as core
import test_file_new as fn
import test_file_new_choices as choices
import test_frame_strip_markers as strip

FOLDER = "import os, shutil\n_d = os.path.expanduser('~/Documents/bench_ask')\n"

# A saved .blend with a red PNG beside it, in the file as an image.
SAVED = FOLDER + """
shutil.rmtree(_d, ignore_errors=True)
os.makedirs(_d)
_i = bpy.data.images.new('Painted', 8, 8)
_i.pixels[:] = [1.0, 0.0, 0.0, 1.0] * 64
_i.filepath_raw = os.path.join(_d, 'painted.png')
_i.file_format = 'PNG'
_i.save()
bpy.data.images.remove(_i)
_i = bpy.data.images.load(os.path.join(_d, 'painted.png'))
_i.name = 'Painted'
_i.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(_d, 'ask.blend'), check_existing=False)
result = 1
"""
PAINT = """
_i = bpy.data.images['Painted']
_i.pixels[:] = [0.0, 1.0, 0.0, 1.0] * 64
_i.update()
result = _i.is_dirty
"""
CATALOGS = """
_w = bpy.context.window_manager.windows[0]
_a = next(a for a in _w.screen.areas if a.ui_type == 'ASSETS')
_r = next(r for r in _a.regions if r.type == 'WINDOW')
_p = _a.spaces.active.params
if _p and _p.asset_library_reference != 'LOCAL':
    _p.asset_library_reference = 'LOCAL'
with bpy.context.temp_override(window=_w, screen=_w.screen, area=_a, region=_r):
    result = bpy.ops.asset.catalog_new.poll() and 'FINISHED' in bpy.ops.asset.catalog_new()
"""
# What is on the disk: is the PNG green, are there catalogs, how many objects in the .blend.
DISK = FOLDER + """
_i = bpy.data.images.load(os.path.join(_d, 'painted.png'))
_green = _i.pixels[1] > 0.5 and _i.pixels[0] < 0.5
bpy.data.images.remove(_i)
_c = os.path.join(_d, 'blender_assets.cats.txt')
_cats = os.path.exists(_c) and ':Catalog' in open(_c).read()
# (Blender lists no file that is the open one: a copy of it.)
_f = os.path.join(_d, 'copy.blend')
shutil.copyfile(os.path.join(_d, 'ask.blend'), _f)
with bpy.data.libraries.load(_f) as (_src, _dst):
    _n = len(_src.objects)
os.remove(_f)
result = [bool(_green), _cats, _n]
"""


def _disk(b):
    return b.py(DISK, window=False)


def _asked(b, painted, catalogs):
    """A saved file with a change, the PNG painted and/or a catalog made, none of it saved; then
    File > New > General by touch. Returns the objects in the file on disk."""
    b.reset()
    if catalogs:
        strip._editor(b, "TIMELINE")
        b.py(strip.TURN % "ASSETS")
        time.sleep(1.0)
    b.py(SAVED)
    before = _disk(b)
    assert before[:2] == [False, False], before
    if painted:
        assert b.py(PAINT), "the image is not marked as painted"
    if catalogs:
        b.wait_until(lambda: b.py(CATALOGS), timeout=15.0, what="a new catalog in the file")
    choices._a_change(b)
    fn._file_new(b, "General")
    return before[2]


def _question(b, word):
    b.wait_until(lambda: word in core._header_step(b, "dialog:read"), timeout=6.0,
                 what="the alert with %r (%s; Blender draws %r)" % (
                     word, core._header_step(b, "dialog:read"), strip._blender_popups(b)))
    assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)
    said = core._header_step(b, "dialog:read")
    for button in (word, "Save File Only", "Don't Save", "Cancel"):
        assert button in said, "no %r: %s" % (button, said)


def _sheet(b):
    b.wait_until(lambda: "rows shown" in core._header_step(b, "settings:read"), timeout=6.0,
                 what="the sheet with two switches (%s; Blender draws %r)" % (
                     core._header_step(b, "dialog:read"), strip._blender_popups(b)))
    b.wait_at_rest(cls="SKSwitch")
    assert not strip._blender_popups(b), "Blender draws %r" % (strip._blender_popups(b),)


def _switch(b, part):
    found = b.find(cls="SKSwitch", contains=part)
    assert len(found) == 1, "%d switches with %r" % (len(found), part)
    return found[0]


def _new_file(b, what):
    b.wait_until(lambda: b.py("result = bpy.data.filepath", window=False) == "", timeout=20.0,
                 what="the new file after %s (%s)" % (what, core._header_step(b, "dialog:read")))


def _still_open(b, painted, objects):
    """Cancel: the file as it was, still changed, and nothing written."""
    time.sleep(1.0)
    state = b.py("result = ["
                 "bpy.data.filepath[-9:], bpy.data.is_dirty, "
                 "bpy.data.images['Painted'].is_dirty, len(bpy.data.objects)]", window=False)
    assert state == ["ask.blend", True, painted, objects + 1], state
    assert _disk(b) == [False, False, objects], _disk(b)


def _clean(b):
    b.py(FOLDER + "shutil.rmtree(_d, ignore_errors=True)\nresult = 1", window=False)
    b.reset()


def _one_box(b, painted, word):
    """Every answer to a question with one box, each on a file made afresh."""
    both = [painted, not painted]
    try:
        objects = _asked(b, painted, not painted)
        _question(b, word)
        fn._press(b, "Cancel")
        _still_open(b, painted, objects)
        for button, disk in (("Don't Save", [False, False, 0]),
                             ("Save File Only", [False, False, 1]),
                             (word, both + [1])):
            objects = _asked(b, painted, not painted)
            _question(b, word)
            fn._press(b, button)
            _new_file(b, button)
            wanted = disk[:2] + [objects + disk[2]]
            assert _disk(b) == wanted, "%s: on disk %r, not %r" % (button, _disk(b), wanted)
    finally:
        _clean(b)


def test_a_painted_images_question_and_each_answer(b):
    _one_box(b, True, "Save File and Images")


def test_the_catalogs_question_and_each_answer(b):
    _one_box(b, False, "Save File and Catalogs")


def test_images_and_catalogs_are_a_sheet_and_each_answer(b):
    """Cancel, Don't Save, and Save with each switch off in turn, then with both on."""
    try:
        objects = _asked(b, True, True)
        _sheet(b)
        b.shot("save_question_two_switches")
        assert core._header_step(b, "settings:cancel")
        _still_open(b, True, objects)

        objects = _asked(b, True, True)
        _sheet(b)
        b.tap(b.one(text="Don't Save", cls="SKButton"))
        _new_file(b, "Don't Save")
        assert _disk(b) == [False, False, objects], _disk(b)

        for off, disk in ((("image",), [False, True]), (("catalogs",), [True, False]),
                          ((), [True, True])):
            objects = _asked(b, True, True)
            _sheet(b)
            # (Blender keeps a box as it was left: each switch set, whatever it opened as.)
            for part in ("image", "catalogs"):
                wanted = "0" if part in off else "1"
                if str(_switch(b, part).get("v")) != wanted:
                    b.tap(_switch(b, part), settle=0.5)
                assert str(_switch(b, part).get("v")) == wanted, (part, _switch(b, part).get("v"))
            assert core._header_step(b, "settings:ok") == "pressed"
            _new_file(b, "Save with %r off" % (off,))
            wanted = disk + [objects + 1]
            assert _disk(b) == wanted, "%r off: on disk %r, not %r" % (off, _disk(b), wanted)
    finally:
        _clean(b)


def test_saving_a_file_with_a_painted_image_asks_natively(b):
    """File > Save: "Images are not automatically saved with the file"."""
    try:
        for button, green, written in (("Cancel", False, 0), ("Save File Only", False, 1),
                                       ("Save File and Images", True, 1)):
            b.reset()
            b.py(SAVED)
            objects = _disk(b)[2]
            assert b.py(PAINT)
            choices._a_change(b)
            # (As the menu's Save calls it, space_topbar.py.)
            b.py("bpy.ops.wm.save_mainfile('INVOKE_DEFAULT', "
                 "show_save_modified_images_dialog=True)\nresult = 1")
            b.wait_until(lambda: "Save File and Images" in core._header_step(b, "dialog:read"),
                         timeout=6.0, what="the alert (Blender draws %r)" % (
                             strip._blender_popups(b),))
            assert not strip._blender_popups(b)
            fn._press(b, button)
            wanted = [green, False, objects + written]
            b.wait_until(lambda: _disk(b) == wanted, timeout=10.0,
                         what="%s: on disk %r, not %r" % (button, _disk(b), wanted))
            time.sleep(0.5)
            assert _disk(b) == wanted, "%s: %r" % (button, _disk(b))
    finally:
        _clean(b)
