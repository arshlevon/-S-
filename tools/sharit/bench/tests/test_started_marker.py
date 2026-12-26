# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, A27) The app says which process Blender really started in.

iPadOS prewarms the app: its process exists, held before the interface starts, for up to hours. The
installer waited 20 minutes for such a process (12-23), taking it for an open app. At Blender's
start the app writes `<pid> <unix time>` to `Library/Application Support/sharit_started.txt` in
its container (`GHOST_iosStartedMark`)."""

import os
import subprocess
import time

import bench


def _mark(b):
    path = os.path.join(os.path.dirname(b.docs.rstrip("/")), "Library", "Application Support",
                        "sharit_started.txt")
    with open(path) as f:
        pid, when = f.read().split()
    return int(pid), int(when)


def _running():
    out = subprocess.run(["pgrep", "-f", bench.PROCESS_MATCH], capture_output=True, text=True).stdout
    return [int(p) for p in out.split()]


def test_each_start_writes_its_pid_and_time(b):
    seen = []
    for _ in range(2):
        b.quit()
        before = int(time.time())
        b.launch()
        pid, when = _mark(b)
        assert pid in _running(), "the mark says %d, running: %r" % (pid, _running())
        assert pid == b.py("import os\nresult = os.getpid()"), "not the app's own pid"
        assert before - 1 <= when <= time.time() + 1, "the mark's time is not this start's"
        seen.append(pid)
    assert seen[0] != seen[1], "the second start left the first one's mark"
