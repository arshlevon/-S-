/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 */

#pragma once

#include "GHOST_Event.hh"

/** -=S=- (render, 12-25, UX rule 49) #GHOST_kEventHand: its data is one `int32_t`. */
class GHOST_EventHand : public GHOST_Event {
 public:
  GHOST_EventHand(uint64_t msec, GHOST_IWindow *window, const int32_t value)
      : GHOST_Event(msec, GHOST_kEventHand, window), value_(value)
  {
    data_ = &value_;
  }

 protected:
  int32_t value_;
};
