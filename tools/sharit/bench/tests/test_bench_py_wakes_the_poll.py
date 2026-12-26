# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- A test's script marks the bench as in use (usd, 12-23, the master's word).

Before, after a fresh launch the app looked for a dropped script only every two seconds until a
touch or a views request came, so every `b.py` of a launch and a reset took about two seconds:
a fresh launch plus reset took 41-43 s on 12-23, 21-23 s with the fix (`usd_u6/py_wake`)."""

import time


def test_scripts_after_a_fresh_launch_answer_within_a_second(b):
    b.quit()
    b.launch()
    took = []
    for _ in range(5):
        start = time.time()
        assert b.py("result = 1") == 1
        took.append(time.time() - start)
    # The first may still wait out the two-second look set before it; the ones after it may not.
    later = sorted(took[1:])
    median = (later[1] + later[2]) / 2.0
    assert median < 1.0, "scripts after a fresh launch took %s s (median after the first %.2f s)" % (
        ", ".join("%.2f" % t for t in took), median)


test_scripts_after_a_fresh_launch_answer_within_a_second.keep_state = True
