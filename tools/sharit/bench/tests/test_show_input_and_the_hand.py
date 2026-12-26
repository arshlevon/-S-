# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rules 49 and 50 together (render, 12-25): Show Input beside the hand that the Pencil
turns away. (All of `pencil_turns_the_hand_away` with Show Input on: the same tests in a run with
`SHARIT_BENCH_SHOW_INPUT=1`.)"""

import test_input_table as table
import test_pencil_turns_the_hand_away as hand
import test_show_input as shown


@shown._shown
def test_the_hands_mark_goes_as_the_pencil_lands_and_none_is_left(b):
    """Touch mode, a finger dragging as the Pencil lands: from then on only the Pencil's mark; after
    both have lifted none stands."""
    table._sculpt(b)
    shown._on(b)
    b.work_with("FINGERS")
    p, q = b.view3d_point(0.5, 0.5), b.view3d_point(0.6, 0.7)
    script = sorted(hand._line(hand.PENCIL, p, (p[0] + 80.0, p[1]), 400, 1600, pressure=0.6) +
                    hand._line(hand.HAND, q, (q[0] + 60.0, q[1]), 0, 2300), key=lambda x: x[0])
    s = [(v["pencil"], v["fingers"]) for v in shown.seen(b, script)]
    assert (1, 0) in s and (1, 1) not in s, s
    assert b.py(hand.MODE) == "PENCIL"
    b.wait_until(lambda: (b.show_input()["pencil"], b.show_input()["fingers"]) == (0, 0),
                 timeout=3.0, what="no mark left standing")
