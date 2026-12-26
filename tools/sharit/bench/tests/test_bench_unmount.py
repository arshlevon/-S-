# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The bench's clearing of a leftover translocation mount (sculpt, 12-22): what it decides
(`bench.Bench._clear_plan`), without the app or a real mount.

12-22 01:00-02:45: copies 1 and 4 each kept a leftover mount that a plain `diskutil unmount`
refused three times while `diskutil unmount force` cleared it at once. So on the last try a
leftover is forced, and only a leftover: never while the copy runs, a process runs from the
mount, or anything has a file open on it."""

import bench

PLAN = bench.Bench._clear_plan
POINT = "/private/var/folders/xx/X/0000-TEST"


def test_bench_unmount_no_mount_launches(b):
    assert PLAN([], "", "") == ("launch", [])
    assert PLAN([], "", "", last_try=True) == ("launch", [])


def test_bench_unmount_a_leftover_is_cleared_plainly_before_the_last_try(b):
    assert PLAN([POINT], "", "") == ("clear", [POINT])
    assert PLAN([POINT], "", "", last_try=False) == ("clear", [POINT])


def test_bench_unmount_a_leftover_is_forced_on_the_last_try(b):
    assert PLAN([POINT], "", "", last_try=True) == ("force", [POINT])


def test_bench_unmount_never_forces_a_mount_in_use(b):
    for last in (False, True):
        action, why = PLAN([POINT], "4242 4243", "", last_try=last)
        assert action == "stop" and "running" in why, (last, action, why)
        action, why = PLAN([POINT], "", "Blender 4242 someone txt %s/d/x" % POINT, last_try=last)
        assert action == "stop" and "open" in why, (last, action, why)
