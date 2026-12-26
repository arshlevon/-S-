# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, the testers' T4) The image source choice's own buttons open their pickers.

The user, on their iPad (a test build of 12-23), and a tester on public 1.05: an operator that
asks for an image offers "Photos, Files or Cancel"; "Photos doesn't do anything. Files doesn't do
anything. Cancel just cancels." test_photos_source.py never saw it: its steps (`source:photos`,
`source:files`) call the choice's block from their own copy, and never press the alert. Here the
alert's real buttons are pressed as UIKit presses them (`alert:<button>`: the alert dismissed,
then the action's own handler), in Touch and in Desktop, for Open Image and Open Clip."""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_modifier_reach as picker  # noqa: E402  (the file selector's development request)


def _invoke(b, idname):
    b.py("bpy.ops.%s('INVOKE_DEFAULT')\nresult = None" % idname)


def _gone(b):
    b.wait_until(lambda: picker.files(b, "read").startswith("none"), timeout=6.0,
                 what="the selector gone")


SOURCE = "bench_source_choice/choice_4x2.png"


def _make_picture(b):
    b.py("import os\n"
         "_p = os.path.expanduser('~/Documents/%s')\n"
         "os.makedirs(os.path.dirname(_p), exist_ok=True)\n"
         "_i = bpy.data.images.new('choice_src', 4, 2)\n"
         "_i.filepath_raw = _p; _i.file_format = 'PNG'; _i.save()\n"
         "bpy.data.images.remove(_i)\n"
         "result = 0" % SOURCE)


def _clean_up(b):
    b.py("import os, shutil\n"
         "_d = os.path.expanduser('~/Documents')\n"
         "for _data in (bpy.data.images, bpy.data.movieclips):\n"
         "    for _i in [i for i in _data if 'choice_4x2' in i.filepath]:\n"
         "        _data.remove(_i)\n"
         "shutil.rmtree(os.path.join(_d, os.path.dirname('%s')), ignore_errors=True)\n"
         "for _n in os.listdir(os.path.join(_d, 'Photos')) if os.path.isdir(\n"
         "        os.path.join(_d, 'Photos')) else []:\n"
         "    if _n.startswith('choice_4x2'):\n"
         "        os.remove(os.path.join(_d, 'Photos', _n))\n"
         "result = 0" % SOURCE)


def _opened(b, idname):
    """The sizes of what the operator's kind of data holds from a file."""
    data = "images" if idname == "image.open" else "movieclips"
    return b.py("result = [list(i.size) for i in bpy.data.%s if i.filepath]" % data)


def _choice_opens(b, idname, button, wanted):
    """The choice's `button` pressed: its picker shows, and what is picked there opens."""
    before = len(_opened(b, idname))
    _invoke(b, idname)
    try:
        answer = picker.wait_selector(b, "open file")
        assert "source choice shown" in answer, answer
        time.sleep(0.8)  # (The alert's own appearance.)
        # The bench's touches don't reach UIKit's alert (its own window): the alert's button is
        # pressed as UIKit presses it, its action's own handler (`alert:<button>`).
        assert picker.files(b, "alert:" + button) == "pressed", "the alert's %r" % button

        def shown():
            answer = picker.files(b, "read")
            return wanted in answer and "source choice" not in answer
        try:
            b.wait_until(shown, timeout=6.0, what="the picker")
        except AssertionError:
            now = picker.files(b, "read")
            states = [w for w in ("source choice shown", "photos picker shown",
                                  "no system picker", "system picker shown") if w in now]
            raise AssertionError("%s's %r did not open its picker: %s (wanted %s)" % (
                idname, button, ", ".join(states[:1]) or now[:60], wanted))
        # (The system's pickers run out of process: what they hand back comes from the bench.)
        step = "photo:" if button == "Photos" else "pick:"
        answer = picker.files(b, step + SOURCE)
        assert "FAIL" not in answer, answer
        b.wait_until(lambda: len(_opened(b, idname)) > before, timeout=8.0,
                     what="%s: the file picked from %s opened" % (idname, button))
        assert _opened(b, idname)[-1] == [4, 2], _opened(b, idname)
    finally:
        picker.files(b, "cancel")
    _gone(b)


def _both_operators(b, style, button, wanted):
    b.reset(style=style)
    _make_picture(b)
    failed = []
    for idname in ("image.open", "clip.open"):
        try:
            _choice_opens(b, idname, button, wanted)
        except AssertionError as e:
            failed.append(str(e))
    _clean_up(b)
    assert not failed, "; ".join(failed)


def test_the_choices_photos_button_opens_the_photo_picker_in_touch(b):
    _both_operators(b, "TOUCH", "Photos", "photos picker shown")


def test_the_choices_files_button_opens_the_file_picker_in_touch(b):
    _both_operators(b, "TOUCH", "Files", "; system picker shown")


def test_the_choices_photos_button_opens_the_photo_picker_in_desktop(b):
    _both_operators(b, "CLASSIC", "Photos", "photos picker shown")


def test_the_choices_files_button_opens_the_file_picker_in_desktop(b):
    _both_operators(b, "CLASSIC", "Files", "; system picker shown")
