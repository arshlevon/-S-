/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 */

#pragma once

namespace blender {

struct bContext;
struct wmWindow;

/** #GHOST_HandModeFn. */
int wm_ios_hand_mode(bool pencil_lands);
/** #EVT_IOS_HAND: \a value is a finger's number as it lands on content (a mark), or as a negative
 * number the first of the touches to take back. */
void wm_ios_hand_event(bContext *C, wmWindow *win, int value);

}  // namespace blender
