/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * Development: the test bench's real touches and view list (`sharit_dev_bench.mm`). iOS only.
 */

#pragma once

namespace blender::ui {
struct Block;
}

namespace blender::ed::sharit {

/**
 * Called from the main loop. The first call starts the watcher for the bench's request files
 * (`Documents/sharit_touch_request`, `Documents/sharit_views_request`). True while the bench is
 * in use (a request in the last minute): the script runner then looks for scripts more often.
 */
bool dev_bench_tick();

/**
 * -=S=- (editors, 12-16) Bench builds only (no-ops in the iPad app): when the on-screen stick
 * was let go as the app handles it, and each turn whether the controller's orbit stepped. When
 * an orbit that the on-screen stick's lift ended stops, one trace line says the three times
 * (the touch script's end sample, the lift handled, the last orbit step): a test that finds the
 * view turning after the lift reads from it whether the lift came late or the orbit ran on.
 */
void dev_bench_stick_lift();
void dev_bench_orbit(bool stepped);

/**
 * -=S=- (usd, 12-25; the user's rule that nothing in Touch looks like Blender) Bench builds only:
 * a popup that #popup_block_native left to Blender in Touch is named in
 * `Documents/run/sharit_popups_refused.txt`, one line each: the block, the operator or title, and
 * what it holds that the native views may not take. `run_tests.py` prints the lines after the
 * test that opened it.
 */
void dev_bench_popup_refused(const ui::Block &block);

}  // namespace blender::ed::sharit
