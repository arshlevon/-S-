# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-16) The wait while EEVEE renders.

Blender's manual (Render > Render Image, Render Animation): the render runs as a job and the
interface stays alive. With Cycles it does. With EEVEE (and Workbench), which render on the GPU,
the render holds Blender's draw lock for the whole of a frame and the window can't be drawn
meanwhile, on the desktop as here (measured 12-16: one 11.4 s gap of the main thread in an
11.5 s EEVEE still; none over 0.08 s in a 27 s Cycles still). On an iPad that is a still screen
with nothing on it to say why.

For a render on the GPU the card of `test_import_wait.py` goes up where the render starts, before
the render's thread exists, and comes down when the render job has ended, however it ended:
"Rendering", and for an animation "Rendering frame 3 of 10", set between frames. It has no
Cancel (EEVEE can't be stopped inside a frame). An animation's wait lets touches through, so the
running job's own stop button still stops it between frames. Cycles gets no card: it has its
progress and its stop already.

Started by touch from the top row's Render menu. While a frame renders the app answers nothing:
what is read is the wait's own record (`workwait:read`) before and after."""

import os
import re
import shutil
import time

import test_import_wait as iw
import test_usd as usd

picker = usd.picker
OUT = "render_wait_bench"

SCENE = ("import os\n"
         "bpy.ops.object.camera_add(location=(0, -8, 2), rotation=(1.35, 0, 0))\n"
         "_s = bpy.context.scene\n_s.camera = bpy.context.object\n"
         "bpy.ops.object.light_add(type='SUN')\n"
         "bpy.ops.mesh.primitive_monkey_add()\n"
         "_s.render.engine = %(engine)r\n"
         "_s.render.resolution_x = %(res)d\n_s.render.resolution_y = %(res)d\n"
         "_s.render.resolution_percentage = 100\n"
         "_s.frame_start = 1\n_s.frame_end = %(frames)d\n_s.frame_current = 1\n"
         "_s.render.image_settings.media_type = 'IMAGE'\n"
         "_s.render.image_settings.file_format = 'PNG'\n"
         "_s.render.filepath = os.path.expanduser('~/Documents/" + OUT + "/f_')\n"
         "if _s.render.engine == 'CYCLES':\n"
         "    _s.cycles.samples = %(samples)d\n    _s.cycles.use_denoising = False\n"
         "else:\n"
         "    _s.eevee.taa_render_samples = %(samples)d\n"
         "result = _s.render.engine")
RUNNING = "result = bpy.app.is_job_running('RENDER')"


def _folder(b):
    return os.path.join(b.docs, OUT)


def _frames(b):
    folder = _folder(b)
    return sorted(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n))) \
        if os.path.isdir(folder) else []


def _setup(b, engine="BLENDER_EEVEE", res=512, samples=400, frames=1):
    b.reset()
    shutil.rmtree(_folder(b), ignore_errors=True)
    os.makedirs(_folder(b))
    assert b.py(SCENE % dict(engine=engine, res=res, samples=samples, frames=frames),
                timeout=60.0) == engine
    return iw._read(b)


def _start(b, row):
    menu = usd._menu_rows(b, "Render")
    rows = [r for r in menu if r.text == row]
    assert rows, [r.text for r in menu]
    b.tap(rows[0], settle=0.0)


def _ended(b):
    """The render job over, and the wait down: no card left on the screen."""
    time.sleep(1.0)
    b.wait_until(lambda: not b.py(RUNNING, window=False, timeout=60.0), timeout=240.0,
                 what="the render job over")
    b.wait_until(lambda: iw._read(b)[0] == "none", timeout=10.0, what="the wait taken down")
    assert not b.find(ident="SHARiTWorkWait", shown=False), "the wait's card stays"
    return iw._read(b)


def _clean(b):
    shutil.rmtree(_folder(b), ignore_errors=True)
    b.reset()


def test_an_eevee_still_shows_rendering_and_the_card_goes_when_it_is_done(b):
    was = _setup(b)
    try:
        _start(b, "Render Image")
        now = _ended(b)
        assert now[1] == was[1] + 1, "no wait began: %r" % (now,)
        assert now[3] == "Rendering", now
        assert now[4] >= 0.6 and now[2] == was[2] + 1, (
            "the render took %.2f s and the wait did not show: %r" % (now[4], now))
        assert not now[5], now
    finally:
        _clean(b)


def test_an_eevee_animation_names_its_frame_and_writes_every_frame(b):
    was = _setup(b, frames=3)
    try:
        _start(b, "Render Animation")
        now = _ended(b)
        assert now[1] == was[1] + 1 and now[2] == was[2] + 1, (was, now)
        m = re.match(r"Rendering frame (\d) of 3$", now[3])
        assert m and 1 <= int(m.group(1)) <= 3, now
        assert not now[5], now
        assert _frames(b) == ["f_0001.png", "f_0002.png", "f_0003.png"], _frames(b)
    finally:
        _clean(b)


def test_an_animation_stopped_from_its_running_job_takes_the_card_down(b):
    """The running job's own stop button, tapped while a frame renders: the touch is taken when
    the frame is done (the wait lets it through), the render stops, and the card goes.

    (120 samples: the tap is taken only between frames, and the bench waits 10 s for it; a frame of
    400 samples could outlast that on a busy bench, 12-21.)"""
    was = _setup(b, frames=8, samples=120)
    try:
        _start(b, "Render Animation")
        job = b.wait_for(ident="running job", timeout=20.0)
        # (The stop is the last thing in the pill, at its right end.)
        x, y, w, h = job.frame
        b.tap((x + w - 0.5 * h, y + 0.5 * h), settle=0.0)
        now = _ended(b)
        assert now[1] == was[1] + 1, (was, now)
        assert len(_frames(b)) < 8, "the render was not stopped: %r" % _frames(b)
    finally:
        _clean(b)


def test_a_render_that_fails_takes_the_card_down(b):
    """The second frame can't be written (a folder has its name): Blender stops the render with
    its report, and the card goes."""
    was = _setup(b, frames=6)
    try:
        os.makedirs(os.path.join(_folder(b), "f_0002.png"))
        _start(b, "Render Animation")
        now = _ended(b)
        assert now[1] == was[1] + 1, (was, now)
        assert "f_0006.png" not in _frames(b), "the render did not fail: %r" % _frames(b)
        # Failed, so VoiceOver is not told "Render finished".
        assert now[5], "the wait did not take the render as failed: %r" % (now,)
    finally:
        _clean(b)


def test_cycles_gets_no_card(b):
    was = _setup(b, engine="CYCLES", res=128, samples=8)
    try:
        _start(b, "Render Image")
        now = _ended(b)
        assert now[1] == was[1], "a wait began for Cycles: %r" % (now,)
    finally:
        _clean(b)
