# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""In Touch, the drawer's File Browser is iPadOS's own file browser (the user, 12-22: "can we
just use the default iPad OS browser instead of a custom one? It starts in a weird place and none
of the things like my iCloud or my Google Drive show up"; "When it is in the drawer").

Apple's document browser (`UIDocumentBrowserViewController`) is shown over the drawer's File
Browser: the Files app's own view, its side list and every place the iPad has (iCloud Drive, On My
iPad, Google Drive and other providers), starting where iPadOS starts it, with the app's accent in
place of Apple's blue. It stays after a choice, as an editor does. A file chosen there goes the
way a file iPadOS hands the app goes (`wm_sharit_open_document.cc`): a .blend opens; an add-on
asks, then installs; a format an importer reads is imported; anything else is refused by name.

What the Mac bench cannot do: iPadOS draws the browser in its own process, and on the Mac it shows
an empty pane; a tap in it can't be made from the bench. A choice is answered here as the
browser's own delegate is answered (the bench step "browser:pick:"), as the file picker's tests
answer the system's picker. Only the iPad shows the browser itself, its side list and providers,
a tap on a file, and dragging a file out of it."""

import os
import shutil
import time

import struct
import wave

import test_core
import test_drawer_any_editor as drawer
import test_drawer_system_view as system_view
import test_modifier_reach as picker
import test_reports as reports
import test_usd as usd

FOLDER = "browser_bench"


def _folder(b):
    path = os.path.join(b.docs, FOLDER)
    os.makedirs(path, exist_ok=True)
    return path


def _browser(b):
    return picker.files(b, "browser:read")


def _sizes(state):
    """The browser's region view and the browser's own view, (w, h) each, from the read."""
    import re
    view = re.search(r"; size (\d+) x (\d+);", state)
    inner = re.search(r"; browser view (\d+) x (\d+);", state)
    assert view and inner, state
    return tuple(map(int, view.groups())), tuple(map(int, inner.groups()))


def _show(b):
    """The drawer's File Browser, picked by touch from the Editors list's Show in the Drawer."""
    b.reset()
    drawer._pick(b, "File Browser")
    b.wait_until(lambda: _browser(b).startswith("system browser shown"), timeout=10.0,
                 what="iPadOS's browser in the drawer (%r)" % _browser(b))


def test_the_drawers_file_browser_is_ipados_own_with_the_apps_accent(b):
    try:
        _show(b)
        state = _browser(b)
        assert "; accent ours" in state, "the browser keeps Apple's blue: %r" % state
        # iPadOS's browser takes only its window's tint (the Simulator, 12-22): the window's is
        # ours, and the browser's comes from it (nothing set on the browser itself).
        assert "; window tint ours;" in state, "the window has no accent: %r" % state
        assert "; files mode" in state, state
        # It covers the editor (the user, 12-22, on the iPad: "File browser is black, nothing
        # there"; it was 0 x 0): the view and the browser's own view the editor's size, shown,
        # nothing of the host's over it.
        b.wait_until(lambda: _sizes(_browser(b))[0][0] > 100, timeout=5.0,
                     what="the browser sized to the editor (%r)" % _browser(b))
        state = _browser(b)
        view, inner = _sizes(state)
        assert view[0] > 100 and view[1] > 100 and inner == view, state
        assert "; shown;" in state and "; views above it 0;" in state, state
        # The iPad's proof, kept in Documents where the Files app shows it.
        log = open(os.path.join(b.docs, "sharit_system_browser.log")).read().splitlines()
        assert any(" sized: " in l or " attached: " in l for l in log), log[-3:]
        assert "superview none" not in log[-1] and " 0 x 0 " not in log[-1], log[-1]
        # Nothing of Blender's File Browser around it (the frame's part, editors'): no header
        # groups in the drawer's bar, no other region of the editor, the browser over all of it.
        b.wait_until(lambda: not system_view._groups(b), timeout=5.0,
                     what="the bar has no File Browser groups (%r)" % system_view._groups(b))
        rect, regions = system_view._file_browser_regions(b)
        others = {t: r for t, r in regions.items() if t != "WINDOW" and r[2] > 1 and r[3] > 1}
        assert not others, "Blender's regions shown around the browser: %r" % others
        assert regions["WINDOW"] == rect, (regions["WINDOW"], rect)
    finally:
        b.reset()


def test_a_file_chosen_there_goes_its_way_and_the_browser_stays(b):
    """A file nothing reads is refused by name, and the browser is still there for the next
    choice; a .blend chosen there opens."""
    folder = _folder(b)
    try:
        _show(b)
        with open(os.path.join(folder, "notes.xyz"), "w") as f:
            f.write("not a file -=S=- reads")
        assert picker.files(b, "browser:pick:%s/notes.xyz" % FOLDER).startswith("picked")
        b.wait_until(lambda: "\u201cnotes.xyz\u201d can't be opened" in reports._session_reports(b),
                     timeout=10.0, what="the refusal that names the file")
        state = _browser(b)
        assert state.startswith("system browser shown") and "; picks 1" in state, (
            "the browser did not stay after a choice: %r" % state)
        path = os.path.join(folder, "chosen.blend")
        b.py("bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)\nresult = 0" % path,
             window=False)
        assert picker.files(b, "browser:pick:%s/chosen.blend" % FOLDER).startswith("picked")
        b.wait_until(lambda: b.py("result = bpy.data.filepath", window=False) == path,
                     timeout=20.0, what="the chosen .blend open")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()


# A unit cube, as `test_one_import.py` writes one.
CUBE_OBJ = ("v -0.5 -0.5 -0.5\nv 0.5 -0.5 -0.5\nv 0.5 0.5 -0.5\nv -0.5 0.5 -0.5\n"
            "v -0.5 -0.5 0.5\nv 0.5 -0.5 0.5\nv 0.5 0.5 0.5\nv -0.5 0.5 0.5\n"
            "f 1 2 3 4\nf 5 8 7 6\nf 1 5 6 2\nf 2 6 7 3\nf 3 7 8 4\nf 5 1 4 8\n")


def test_an_importer_with_options_asks_in_its_import_sheet_then_imports(b):
    """One file, one behaviour (the master, 12-22): an OBJ chosen in the browser shows the OBJ
    importer's Import sheet, as the same file chosen through Import does; its Import brings the
    cube in. (The same route serves the Files app's "open in" and a drop.)"""
    folder = _folder(b)
    try:
        _show(b)
        with open(os.path.join(folder, "cube.obj"), "w") as f:
            f.write(CUBE_OBJ)
        before = b.py("result = len(bpy.data.objects)", window=False)
        assert picker.files(b, "browser:pick:%s/cube.obj" % FOLDER).startswith("picked")
        b.wait_until(lambda: "file import for WM_OT_obj_import" in
                     test_core._header_step(b, "settings:read"), timeout=10.0,
                     what="the OBJ importer's Import sheet (%r)" % test_core._header_step(b, "settings:read"))
        assert b.py("result = len(bpy.data.objects)", window=False) == before, (
            "imported before the sheet's Import")
        b.tap(usd._sheet_button(b, "Import"))
        b.wait_until(lambda: b.py("result = len(bpy.data.objects)", window=False) == before + 1,
                     timeout=20.0, what="the cube imported")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()


def _png(path):
    """A 4 x 4 grey PNG, written by hand (no image library on the Mac's Python)."""
    import zlib
    raw = b"".join(b"\x00" + b"\x80\x80\x80" * 4 for _ in range(4))
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _wav(path):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 800)


# The main editor (the largest area) made the Video Sequencer, the editor a sound or a text is
# dropped on in Blender.
SEQUENCER_MAIN = ("_s = bpy.context.scene\n"
                  "_a = max(bpy.context.window.screen.areas, key=lambda a: a.width * a.height)\n"
                  "_a.ui_type = 'SEQUENCE_EDITOR'\n"
                  "bpy.context.workspace.sequencer_scene = _s\n"
                  "_s.sequence_editor_create()\n"
                  "result = _a.ui_type")


def _kind(b, name, make, setup=None):
    """A file of a kind a Blender file handler takes, chosen in the browser: imported as Blender's
    drop of it onto the main editor imports it, and said so by name ("Imported <name>"), never
    nothing."""
    folder = _folder(b)
    try:
        _show(b)
        if setup:
            assert b.py(setup) == "SEQUENCE_EDITOR"
        make(os.path.join(folder, name))
        assert picker.files(b, "browser:pick:%s/%s" % (FOLDER, name)).startswith("picked")
        said = lambda: [line for line in reports._session_reports(b).split("\n") if name in line]
        b.wait_until(said, timeout=15.0, what="a report naming %s" % name)
        assert "Imported %s" % name in reports._session_reports(b), (
            "%s was not imported: %r" % (name, said()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        b.reset()


def test_an_image_chosen_there_is_imported_by_its_handler(b):
    _kind(b, "grey.png", _png)


def test_a_sound_chosen_there_becomes_a_strip_in_the_video_sequencer(b):
    _kind(b, "tone.wav", _wav, setup=SEQUENCER_MAIN)


def test_a_text_file_chosen_there_becomes_a_strip_in_the_video_sequencer(b):
    _kind(b, "words.txt", lambda p: open(p, "w").write("-=S=- text strip"), setup=SEQUENCER_MAIN)


MOVIE = ("bpy.ops.object.camera_add(location=(0, -8, 0), rotation=(1.5708, 0, 0))\n"
         "_s = bpy.context.scene\n_s.camera = bpy.context.object\n"
         "_s.render.resolution_x = 64\n_s.render.resolution_y = 64\n"
         "_s.render.resolution_percentage = 100\n_s.frame_start = 1\n_s.frame_end = 2\n"
         "_r = _s.render\n_r.image_settings.media_type = 'VIDEO'\n"
         "_r.filepath = %r\nbpy.ops.render.render(animation=True)\nresult = 0")


def test_a_movie_chosen_there_is_imported_by_its_handler(b):
    """A two-frame movie the app renders first (as `test_render_save.py` makes one)."""
    folder = _folder(b)
    b.reset()
    if not b.py("result = bpy.app.build_options.codec_ffmpeg", window=False):
        raise AssertionError("this build writes no movies: nothing to test")
    b.py(MOVIE % os.path.join(folder, "clip_"), timeout=90.0)
    made = [n for n in os.listdir(folder) if n.startswith("clip_")]
    assert made, "no movie was rendered to choose"
    name = made[0]
    _kind(b, name, lambda p: None)
