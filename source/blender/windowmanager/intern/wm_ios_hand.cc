/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 *
 * -=S=- (render, 12-25, UX rule 49) Blender's side of the hand beside the Apple Pencil
 * (`GHOST_HandIOS.h`): the switch from Touch mode to Pencil mode as the Pencil draws, and taking
 * back what the hand did just before.
 *
 * A finger that lands on content leaves a mark in the event queue, handled in order with the rest:
 * where the undo stack stood and what ran. Taking back ends what fingers began since the mark and
 * still runs, then undoes the steps made since; only as many as there were touches, else something
 * else made them and nothing is undone.
 */

#include <array>

#include "DNA_userdef_types.h"
#include "DNA_windowmanager_types.h"

#include "BLI_listbase.hh"
#include "BLI_vector.hh"

#include "BKE_context.hh"
#include "BKE_screen.hh"
#include "BKE_undo_system.hh"
#include "BKE_wm_runtime.hh"

#include "ED_sharit_running_tool.hh"
#include "ED_undo.hh"

#include "WM_api.hh"
#include "WM_ios_input_table.hh"
#include "WM_types.hh"

#include "wm.hh"
#include "wm_event_system.hh"
#include "wm_event_types.hh"
#include "wm_ios_hand.hh"

extern "C" bool GHOST_iosHandPencilHovers();

namespace blender {

struct HandMark {
  int serial = 0;
  const UndoStep *step = nullptr;
  Vector<const wmOperator *> running;
};

static std::array<HandMark, 16> g_marks;
static int g_last_serial = 0;

static bool switches()
{
  return U.interface_style.style == USER_INTERFACE_STYLE_TOUCH &&
         U.interface_style.work_with != USER_WORK_WITH_PENCIL &&
         !U.interface_style.pencil_keeps_touch_mode;
}

int wm_ios_hand_mode(const bool pencil_lands)
{
  if (U.interface_style.style != USER_INTERFACE_STYLE_TOUCH) {
    return 0;
  }
  if (U.interface_style.work_with == USER_WORK_WITH_PENCIL) {
    return 1;
  }
  if (!switches()) {
    return 0;
  }
  if (pencil_lands) {
    /* Now, not through the door: this very touch is Pencil mode's. */
    U.interface_style.work_with = USER_WORK_WITH_PENCIL;
    U.runtime.is_dirty = true;
    WM_main_add_notifier(NC_WINDOW, nullptr);
    ED_sharit_pencil_mode_began();
  }
  return 2;
}

bool WM_ios_hand_begins_nothing()
{
  return switches() && GHOST_iosHandPencilHovers();
}

static Vector<const wmOperator *> running_operators(const wmWindow *win)
{
  Vector<const wmOperator *> running;
  for (const wmEventHandler &handler : win->runtime->modalhandlers) {
    if (handler.type == WM_HANDLER_TYPE_OP) {
      if (const wmOperator *op = reinterpret_cast<const wmEventHandler_Op &>(handler).op) {
        running.append(op);
      }
    }
  }
  return running;
}

/** \a type goes before all that waits. */
static void event_to_head(wmWindow *win, const wmEventType type, const short val)
{
  wmEvent event = *win->runtime->eventstate;
  event.type = type;
  event.val = val;
  event.flag = eWM_EventFlag(0);
  event.modifier = wmEventModifierFlag(0);
  event.utf8_buf[0] = '\0';
  wmEvent *added = WM_event_add(win, &event);
  BLI_remlink(&win->runtime->event_queue, added);
  BLI_addhead(&win->runtime->event_queue, added);
}

/**
 * How many steps to take back: those \a touches fingers made since \a mark, all of them, or none
 * (0) when what is there does not fit. The user's own work must never go with a hand's dot: rather
 * the dot stays.
 *
 * Every other input since the first finger landed (a key, a mouse, a button) has forbidden the
 * take-back before it comes here (`g_barrier`, `GHOST_HandIOS.mm`). Here the steps themselves are
 * counted: one a touch, and before it a "Select" at most (a drag of a node or a strip selects it,
 * then moves it). One more, from a script's timer say, and nothing is taken back.
 */
static int steps_to_take_back(const UndoStack *ustack, const UndoStep *mark, const int touches)
{
  int changes = 0;
  int selects = 0;
  for (const UndoStep *step = ustack->step_active; step; step = step->prev) {
    if (step == mark) {
      return (changes <= touches && selects <= touches) ? changes + selects : 0;
    }
    if (step->skip) {
      continue;
    }
    (STREQ(step->name, "Select") ? selects : changes)++;
  }
  return 0; /* Something was undone since, or the mark fell off the stack's end. */
}

/** A menu, popup or dialog of Blender's is open. */
static bool popup_open(const wmWindow *win)
{
  const bScreen *screen = WM_window_get_active_screen(win);
  return screen && BKE_screen_find_region_type(screen, RGN_TYPE_TEMPORARY) != nullptr;
}

void wm_ios_hand_event(bContext *C, wmWindow *win, const int value)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  const UndoStack *ustack = wm->runtime->undo_stack;
  if (ustack == nullptr) {
    return;
  }
  const int serial = std::abs(value);
  HandMark &mark = g_marks[serial % g_marks.size()];
  if (value > 0) {
    mark = {serial, ustack->step_active, running_operators(win)};
    g_last_serial = serial;
    return;
  }
  if (mark.serial != serial) {
    return;
  }
  bool ours_runs = false;
  const Vector<const wmOperator *> running = running_operators(win);
  for (const wmOperator *op : running) {
    ours_runs = ours_runs || !mark.running.contains(op);
  }
  static int escaped = 0;
  if (ours_runs && escaped != serial) {
    /* A tool that goes on after the finger's release (a move waits for its click): cancelled, then
     * this again. */
    escaped = serial;
    event_to_head(win, EVT_IOS_HAND, short(value));
    event_to_head(win, EVT_ESCKEY, KM_RELEASE);
    event_to_head(win, EVT_ESCKEY, KM_PRESS);
    return;
  }
  const int touches = g_last_serial - serial + 1;
  const int steps = steps_to_take_back(ustack, mark.step, touches);
  mark = {};
  if (!running.is_empty() || popup_open(win)) {
    return;
  }
  for (int i = 0; i < steps; i++) {
    ED_undo_pop(C);
  }
}

}  // namespace blender
