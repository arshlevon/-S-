/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 *
 * SHARiT's input table (F4): the one place that says what a gesture of a finger or the Apple
 * Pencil becomes in Blender, per kind of region.
 *
 * A row names an event to send (#GHOST_TIOSInputAction), never an operator: what the event does
 * is decided by Blender's keymap (`scripts/presets/keyconfig/keymap_data/blender_default.py`),
 * so the two cannot disagree. The comment beside a row names the keymap entry it meets.
 *
 * Who asks: the window's gesture handlers (`GHOST_WindowIOS.mm`, through
 * #GHOST_ISystem::setIOSInputActionCallback), and the native editor canvases
 * (`sharit_editor_canvas.mm`, step 3: a canvas at a time, as its client learns to say what is
 * under a touch).
 *
 * The first row that matches wins, so a special row stands above the general one.
 * Each row has a test in `tools/sharit/bench/tests/test_input_table.py`, named by its `id`.
 */

#if (WITH_APPLE_CROSSPLATFORM)

#  include "DNA_windowmanager_types.h"

#  include "DNA_screen_types.h"

#  include "BKE_context.hh"
#  include "BKE_screen.hh"
#  include "BKE_wm_runtime.hh"

#  include "GHOST_Types.hh"

#  include "WM_api.hh"
#  include "WM_types.hh"
#  include "wm.hh"
#  include "wm_event_types.hh"

#  include "WM_ios_input_table.hh"
#  include "WM_sharit_pencil.hh"
#  include "wm_event_system.hh"

namespace blender {

namespace {

enum Style {
  STYLE_ANY = -1,
  /** Desktop and Touch (interface styles 0 and 1). */
  STYLE_BLENDER = 0,
  /** The SHARiT style (interface style 2). Not part of phase B: its rows only keep what it did. */
  STYLE_SHARIT = 1,
};

const int ANY_POINTER = -1;

struct Row {
  /** The row's name in the tests and the notes. */
  const char *id;
  int pointer;
  int gesture;
  eWM_IOSRegionKind kind;
  eWM_IOSInputState state;
  Style style;
  int action;
  /** The Pencil's barrel rows only: the pie system (#PIE_ON), iPadOS's setting for the gesture
   * (#SETTING_IGNORE); -1: the row holds either way. */
  int pie = -1;
  int setting = -1;
  /** Two fingers' rows only: what runs modally (#eWM_IOSRunning); -1: the row holds whatever
   * runs. */
  int running = -1;
  /** A finger's hold where a click paints only: an Apple Pencil is in use (#PENCIL_SEEN); -1: the
   * row holds either way. */
  int pencil = -1;
  /** A finger's rows only (-=S=- decision 44): the way to work in force is Fingers (#FINGERS),
   * where one finger is Blender's left button on content; -1: the row holds either way. */
  int fingers = -1;
  /** The squeeze's rows only (-=S=- 12-16): Shift alone of Shift and Ctrl (#MOD_SHIFT), or
   * Ctrl alone (#MOD_CTRL), is held; -1: the row holds either way. Alt and the others may be
   * held too: they reach Blender with the button (Alt and the middle button centre the view
   * there, `view3d.view_center_pick`). */
  int modifier = -1;
};

const int PIE_ANY = -1;
const int PIE_ON = 1;
const int SETTING_IGNORE = 1;
const int PENCIL_SEEN = 1;
const int FINGERS = 1;
const int MOD_SHIFT = 1;
const int MOD_CTRL = 2;

const eWM_IOSRegionKind K_ANY = WM_IOS_REGION_ANY;
const eWM_IOSInputState S_ANY = WM_IOS_INPUT_STATE_ANY;

/* clang-format off */
const Row table[] = {
    /* ---- While a tool runs that the bar serves (Touch; the user's decision 32). ----
     * Blender's tools read the mouse's travel for their value (Bevel's width, Inset's
     * thickness: MOUSEMOVE in `editmesh_bevel.cc`, `editmesh_inset.cc`), confirm on a left
     * press and cancel on Esc (`km_bevel_modal_map`, blender_default.py 6562). By touch: a drag
     * moves the value and never confirms; a tap does nothing; Confirm and Cancel are the bar's;
     * a two-finger tap cancels. These rows stand first: they hold for finger and Pencil alike. */
    {"tool_drag", ANY_POINTER, GHOST_kIOSGestureDrag, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputRelativeMove},
    {"tool_tap", ANY_POINTER, GHOST_kIOSGestureTap, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_hover", ANY_POINTER, GHOST_kIOSGestureHover, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    /* A tool that asks where the pointer is (Loop Cut's "Select Ring", `loopcut_modal`
     * MOUSEMOVE): a tap or a drag points there; nothing is pressed. */
    {"tool_point_drag", ANY_POINTER, GHOST_kIOSGestureDrag, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputCursorDrag},
    {"tool_point_tap", ANY_POINTER, GHOST_kIOSGestureTap, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputCursorMove},
    /* A finger landing does not move a value tool's cursor (for a pointing tool it may: it
     * points). Both kinds: a second tap and a hold are nothing more, a fast lift scrolls
     * nothing, and a two-finger tap is Esc. */
    {"tool_finger_down", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTouchDown, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_double_tap", ANY_POINTER, GHOST_kIOSGestureDoubleTap, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_point_double_tap", ANY_POINTER, GHOST_kIOSGestureDoubleTap, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_hold", ANY_POINTER, GHOST_kIOSGestureHold, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_point_hold", ANY_POINTER, GHOST_kIOSGestureHold, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_flick", ANY_POINTER, GHOST_kIOSGestureFlick, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_point_flick", ANY_POINTER, GHOST_kIOSGestureFlick, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"tool_two_finger_tap", ANY_POINTER, GHOST_kIOSGestureTwoFingerTap, K_ANY, WM_IOS_INPUT_TOOL_VALUE, STYLE_BLENDER, GHOST_kIOSInputCancelKey},
    {"tool_point_two_finger_tap", ANY_POINTER, GHOST_kIOSGestureTwoFingerTap, K_ANY, WM_IOS_INPUT_TOOL_POINT, STYLE_BLENDER, GHOST_kIOSInputCancelKey},

    /* ---- The Apple Pencil: the mouse everywhere (it sculpts, paints, selects and moves). ---- */
    /* LEFTMOUSE click: the active tool's keymap, else `view3d.select` and the like. */
    /* -=S=- (12-16) While the squeeze holds the middle or right button (rows below), the
     * Pencil's tip on the glass only moves the cursor: the held drag goes on under it (the
     * button's own press was the click), and the left button is never pressed with it. */
    {"pencil_down_squeeze_button", GHOST_kIOSPointerPencil, GHOST_kIOSGestureTouchDown, K_ANY, WM_IOS_INPUT_SQUEEZE_BUTTON, STYLE_ANY, GHOST_kIOSInputNone},
    {"pencil_tap_squeeze_button", GHOST_kIOSPointerPencil, GHOST_kIOSGestureTap, K_ANY, WM_IOS_INPUT_SQUEEZE_BUTTON, STYLE_ANY, GHOST_kIOSInputCursorMove},
    {"pencil_drag_squeeze_button", GHOST_kIOSPointerPencil, GHOST_kIOSGestureDrag, K_ANY, WM_IOS_INPUT_SQUEEZE_BUTTON, STYLE_ANY, GHOST_kIOSInputCursorDrag},
    {"pencil_double_tap_squeeze_button", GHOST_kIOSPointerPencil, GHOST_kIOSGestureDoubleTap, K_ANY, WM_IOS_INPUT_SQUEEZE_BUTTON, STYLE_ANY, GHOST_kIOSInputNone},
    {"pencil_tap", GHOST_kIOSPointerPencil, GHOST_kIOSGestureTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftClick},
    /* -=S=- (gp-input, 12-10) Touching down in Grease Pencil's Draw Mode, where a click paints:
     * LEFTMOUSE PRESS at once, with pressure and tilt, as a tablet's pen presses at contact
     * (`blender_default.py`: `grease_pencil.brush_stroke` on LEFTMOUSE PRESS): the stroke begins
     * where the tip lands, not once UIKit knows a drag (about 10 points on), and its samples
     * follow as they come; the lift is the release. Only Draw Mode asks the Pencil where it
     * touches down (`wm_window.cc`, wm_ios_pencil_down_asks): the other paint and sculpt modes
     * keep the tap and drag rows. Not while a tool runs or a menu is open, nor on the navigation
     * gizmo or an editor's edge (no row there). Switch `gp_touchdown_ink`. */
    {"pencil_down_view3d_paint", GHOST_kIOSPointerPencil, GHOST_kIOSGestureTouchDown, WM_IOS_REGION_VIEW3D_PAINT, WM_IOS_INPUT_IDLE, STYLE_ANY, GHOST_kIOSInputLeftDrag},
    /* LEFTMOUSE drag with pressure and tilt: the active tool (tweak, box select, a stroke). */
    {"pencil_drag", GHOST_kIOSPointerPencil, GHOST_kIOSGestureDrag, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftDrag},
    /* MOUSEMOVE: no keymap entry; modal tools and the brush cursor follow it. */
    {"hover", ANY_POINTER, GHOST_kIOSGestureHover, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},

    /* ---- The Pencil's barrel: its double tap and its squeeze. ----
     * Apple's rule first (UIPencilInteraction.h: "To perform the user's preferred tap action (as
     * set in Settings), consult the preferredTapAction class property", and
     * `preferredSqueezeAction`): at `UIPencilPreferredActionIgnore` the gesture does nothing,
     * with or without a pie. */
    {"pencil_barrel_double_tap_ignored", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelDoubleTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputNone, PIE_ANY, SETTING_IGNORE},
    {"pencil_squeeze_ignored", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelSqueeze, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputNone, PIE_ANY, SETTING_IGNORE},
    /* -=S=- (the user, 12-16: "Shift + squeeze would be middle click and control + squeeze
     * would be right click, this would work with the puck as well as gamepad and keyboard";
     * "hold shift squeeze hover as drag"; "control squeeze is right click and does all
     * blenders right click functions"). In every style, with or without a pie: Shift (a
     * keyboard's, the puck's, a controller's) and the squeeze is MIDDLEMOUSE, Ctrl and the
     * squeeze RIGHTMOUSE, pressed as the squeeze begins where the Pencil hovers, held while it
     * hovers and released as the squeeze ends, with Shift or Ctrl taken off (as Blender's
     * Emulate 3 Button Mouse takes Alt off, `wm_eventemulation`). So the keymap's own entries
     * answer: `view3d.rotate`, `view2d.pan`, `image.view_pan` on the middle drag (1683, 975,
     * 2216), the transform's axis lock (AUTOCONSTRAIN, 6318), Circle and Box Select's deselect
     * (6379, 6407); the context menus, a tool's cancel and every other RIGHTMOUSE entry on the
     * right. Shift and Ctrl together are neither: the squeeze does what it does without them. */
    {"pencil_squeeze_shift_middle", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelSqueeze, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputMiddleButton, PIE_ANY, -1, -1, -1, -1, MOD_SHIFT},
    {"pencil_squeeze_ctrl_right", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelSqueeze, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputRightButton, PIE_ANY, -1, -1, -1, -1, MOD_CTRL},
    /* With the pie system on (the SHARiT style and Touch; the user's choice of 11-30): the
     * squeeze opens the pie, the double tap goes back to the tool picked before. Not Blender
     * events: the pie system's own two actions. */
    {"pencil_barrel_double_tap_pie", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelDoubleTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputPiePrevious, PIE_ON},
    {"pencil_squeeze_pie", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelSqueeze, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputPie, PIE_ON},
    /* Without it (Desktop): RIGHTMOUSE press and release (the context menu; Cancel in a modal
     * tool). A squeeze has no row there: it is nothing. */
    {"pencil_barrel_double_tap", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelDoubleTap, K_ANY, S_ANY, STYLE_BLENDER, GHOST_kIOSInputRightClick},
    {"pencil_barrel_double_tap_sharit", GHOST_kIOSPointerPencil, GHOST_kIOSGestureBarrelDoubleTap, K_ANY, S_ANY, STYLE_SHARIT, GHOST_kIOSInputNone},

    /* ---- A finger touching down: the cursor goes there (what is under it lights up). ---- */
    {"finger_down", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTouchDown, K_ANY, S_ANY, STYLE_BLENDER, GHOST_kIOSInputCursorMove},
    /* -=S=- (editors, 12-09) A 3D View's navigation gizmo (WM_IOS_REGION_VIEW3D_NAVIGATE: a
     * handle's touch area, 44 points across, #WM_ios_navigate_gizmo_near): in both modes and both
     * interfaces a finger does what a click does. The touch-down's cursor move above lights the
     * handle (Blender's highlight pick, with the same touch area), and the press takes it: a tap
     * presses a button (`view3d.view_camera`, `view3d.toggle_persp`, ...) or an axis
     * (`view3d.view_axis`), a drag is the handle's drag (`view3d.zoom`, `view3d.move`,
     * `view3d.rotate` on the ball). A hold is nothing (no menu over the gizmo; the long press does
     * not start, so the finger's lift is the tap's click, as a mouse's long click is). */
    {"finger_tap_view3d_navigate", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, WM_IOS_REGION_VIEW3D_NAVIGATE, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftClick},
    {"finger_drag_view3d_navigate", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_NAVIGATE, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftDrag},
    {"finger_hold_view3d_navigate", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_NAVIGATE, S_ANY, STYLE_BLENDER, GHOST_kIOSInputNone},
    {"finger_down_sharit", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTouchDown, K_ANY, S_ANY, STYLE_SHARIT, GHOST_kIOSInputNone},

    /* ---- A finger tap. ---- */
    /* -=S=- (12-09, decision 44) Working with fingers, where a click paints or sculpts: the tap
     * is Blender's click there, a dab (`sculpt.brush_stroke`, `paint.image_paint`,
     * `paint.vertex_paint`, `paint.weight_paint`, `grease_pencil.brush_stroke` on LEFTMOUSE
     * PRESS). */
    {"finger_tap_view3d_paint_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftClick, PIE_ANY, -1, -1, -1, FINGERS},
    /* Where a click paints or sculpts, and in an Image editor outside UV editing, a tap only
     * moves the cursor. */
    {"finger_tap_view3d_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},
    {"finger_tap_image_view", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, WM_IOS_REGION_IMAGE_VIEW, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},
    /* A native canvas where a click paints: as in the 3D view, a finger's tap paints nothing. */
    {"canvas_finger_tap_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, WM_IOS_REGION_CANVAS_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},
    /* LEFTMOUSE click: the active tool's keymap, else select. */
    {"finger_tap", GHOST_kIOSPointerFinger, GHOST_kIOSGestureTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftClick},

    /* ---- A second finger tap close by in time and place. ---- */
    /* TOUCH_DOUBLE_TAP: `view3d.touch_frame`, `image.touch_frame`. Elsewhere a second tap is a
     * tap (no row: the answer is None and the caller asks for the tap). */
    {"finger_double_tap_view3d_object", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_VIEW3D_OBJECT, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    {"finger_double_tap_view3d_select", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_VIEW3D_SELECT, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    {"finger_double_tap_view3d_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    {"finger_double_tap_image_uv", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_IMAGE_UV, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    {"finger_double_tap_image_view", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_IMAGE_VIEW, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    /* A native canvas (the master's decision 12-03; the Pencil as the finger): on empty content
     * the same TOUCH_DOUBLE_TAP, which each editor's keymap answers with its View All
     * (`action.view_all`, `node.view_all`, `sequencer.view_all`...); nothing native decides what
     * "all" is. Where a
     * click paints the finger frames as on empty content and the Pencil's second tap stays a tap
     * (the Pencil is the tool there, decision 32). */
    {"canvas_double_tap_empty", ANY_POINTER, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_CANVAS_EMPTY, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    {"canvas_finger_double_tap_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_CANVAS_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputDoubleTap},
    /* On an item: Blender's double click there (LEFTMOUSE DOUBLE_CLICK: `node.group_enter_exit`
     * on a group node; nothing where Blender has none), its first tap having been Blender's
     * click (F1 step 2's first part). */
    {"canvas_double_tap_item", ANY_POINTER, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_CANVAS_ITEM, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftClick},
    /* On a list row: Blender's double click there too (`anim.channels_rename` on LEFTMOUSE
     * DOUBLE_CLICK; the row's name opens for typing), its first tap having been Blender's
     * `anim.channels_click`. A second tap on a row's toggle, which the list takes itself, stays a
     * tap. */
    {"canvas_double_tap_list", ANY_POINTER, GHOST_kIOSGestureDoubleTap, WM_IOS_REGION_CANVAS_LIST, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftClick},

    /* ---- A finger held still. ---- */
    /* LEFTMOUSE press at once, its release on lift, then (never moved) a RIGHTMOUSE click:
     * the context menu (`screen.region_context_menu`, the editor's own). */
    /* -=S=- (12-08): where a click paints or sculpts, in Pencil mode (12-09, decision 44: the
     * person's choice, Preferences > Input > Work with; no longer a Pencil seen): no press, the
     * context menu alone. A held finger is then a resting hand: its press drew a dot, and the
     * Pencil drew on from it. Otherwise (the Desktop interface in Touch mode) the hold presses as
     * everywhere (the row below). */
    /* -=S=- (12-09, decision 44) Working with fingers, where a click paints: the hold is the
     * context menu alone (RIGHTMOUSE, `sculpt.context_menu` and the like), with no press: a
     * stroke is the drag, at once. */
    {"finger_hold_view3d_paint_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputRightClick, PIE_ANY, -1, -1, -1, FINGERS},
    {"finger_hold_view3d_paint_pencil", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputRightClick, PIE_ANY, -1, -1, PENCIL_SEEN},
    /* -=S=- (12-09, decision 44) Working with fingers, where a click selects (Object, Edit and
     * Pose Mode; Particle Edit): the hold is the context menu alone (RIGHTMOUSE,
     * `VIEW3D_MT_object_context_menu` and the like), with no press: a drag is the left drag at
     * once, so nothing needs the hold's press. */
    {"finger_hold_view3d_object_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_OBJECT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputRightClick, PIE_ANY, -1, -1, -1, FINGERS},
    {"finger_hold_view3d_select_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_SELECT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputRightClick, PIE_ANY, -1, -1, -1, FINGERS},
    {"finger_hold", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, K_ANY, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftHoldThenRightClick},
    {"finger_hold_view3d_sharit", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_VIEW3D_OBJECT, S_ANY, STYLE_SHARIT, GHOST_kIOSInputRightClick},
    {"finger_hold_image_uv_sharit", GHOST_kIOSPointerFinger, GHOST_kIOSGestureHold, WM_IOS_REGION_IMAGE_UV, S_ANY, STYLE_SHARIT, GHOST_kIOSInputRightClick},

    /* ---- A one-finger drag. ---- */
    /* -=S=- (12-09, decision 44) Working with fingers, where a click paints: the drag is
     * Blender's left drag, a stroke (LEFTMOUSE PRESS and the moves: `sculpt.brush_stroke`,
     * `paint.weight_paint`, `grease_pencil.brush_stroke`), as a mouse's: no pressure. Two fingers
     * pan and zoom as ever; the puck's stick turns the view. */
    {"finger_drag_view3d_paint_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftDrag, PIE_ANY, -1, -1, -1, FINGERS},
    /* -=S=- (12-09, decision 44) Working with fingers, where a click selects: the drag is
     * Blender's left drag from where the finger landed, as a mouse's: the active tool's drag
     * (`view3d.select_box`, `view3d.select_lasso`, `transform.translate` on the tool's
     * tool_maybe_tweak_event, `km_3d_view_tool_*`), or a handle's (`transform.from_gizmo` and the
     * gizmos' own), which a finger takes from 22 points away (`WM_ios_gizmo_finger_reach_px`). */
    {"finger_drag_view3d_object_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_OBJECT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftDrag, PIE_ANY, -1, -1, -1, FINGERS},
    {"finger_drag_view3d_select_fingers", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_SELECT, S_ANY, STYLE_BLENDER, GHOST_kIOSInputLeftDrag, PIE_ANY, -1, -1, -1, FINGERS},
    /* TRACKPADPAN from one finger, kept at the drag's start: `view3d.rotate` (it orbits). */
    {"finger_drag_view3d_object", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_OBJECT, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    {"finger_drag_view3d_select", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_SELECT, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    {"finger_drag_view3d_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_VIEW3D_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    /* An Image editor's main region: only the cursor (two fingers pan it). */
    {"finger_drag_image_uv", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_IMAGE_UV, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},
    {"finger_drag_image_view", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_IMAGE_VIEW, S_ANY, STYLE_ANY, GHOST_kIOSInputCursorMove},
    /* A list in a native canvas (a channel list): the finger scrolls it, as `view2d.pan` and
     * `ui.view_scroll` do on a pan; the canvas moves its own view. Blender's left drag there
     * (`anim.channels_select_box`) is the Pencil's, by its own row. */
    {"canvas_finger_drag_list", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_CANVAS_LIST, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    /* A native canvas's content (decision 32): on empty content the finger moves the view, as
     * `image.view_pan` and `view2d.pan` do on a pan; the canvas moves its own view. Where
     * Blender's left drag takes hold of the item under the finger (the Tweak tool on a UV,
     * `mask.slide_point` on a mask point, a gizmo's handle) the finger's drag is that left drag.
     * Where a click paints, the finger moves the view too and the Pencil paints. */
    {"canvas_finger_drag_empty", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_CANVAS_EMPTY, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    {"canvas_finger_drag_item", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_CANVAS_ITEM, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftDrag},
    {"canvas_finger_drag_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_CANVAS_PAINT, S_ANY, STYLE_ANY, GHOST_kIOSInputPanOneFinger},
    /* -=S=- (sculpt, 12-23, A36) The Asset Browser's grid: the finger scrolls it wherever the drag
     * starts (`view2d.pan`), and nothing is pressed: with the left drag of the row below,
     * `file.select_box` drew its box and the grid stood still. An asset is picked up by a hold and
     * a drag (`finger_hold`, the user's G1); a mouse's and the Pencil's left drag stay as they
     * are. */
    {"finger_drag_asset_grid", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, WM_IOS_REGION_ASSET_GRID, S_ANY, STYLE_BLENDER, GHOST_kIOSInputPanOneFinger},
    /* LEFTMOUSE drag and TRACKPADPAN together: the control or tool under the finger takes the
     * drag, and `view2d.pan`, `ui.view_scroll`, `text.scroll` scroll what is under it. */
    {"finger_drag", GHOST_kIOSPointerFinger, GHOST_kIOSGestureDrag, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputLeftDragAndPan},
    /* Held still for half a second, then dragged (Desktop style: it picks the editor up). */
    /* Lifted fast over a list: TRACKPADPAN goes on, slowing down, as a scroll view does. */
    {"finger_flick_list", GHOST_kIOSPointerFinger, GHOST_kIOSGestureFlick, WM_IOS_REGION_LIST, S_ANY, STYLE_BLENDER, GHOST_kIOSInputPanMomentum},
    {"finger_flick_asset_grid", GHOST_kIOSPointerFinger, GHOST_kIOSGestureFlick, WM_IOS_REGION_ASSET_GRID, S_ANY, STYLE_BLENDER, GHOST_kIOSInputPanMomentum},

    /* ---- Two fingers while an operator runs modally (the master's decisions of 12-04). ----
     * A transform in a 3D view navigates the view (R4), never its value: with the keyconfig's
     * "Transform Navigation with Alt" on (the default), Blender navigates during a transform
     * only with Alt held (`km_transform_modal_map`'s PASSTHROUGH_NAVIGATE; without Alt its
     * TRACKPADPAN is the proportional size, 6305), so the pan and the zoom are read with Alt,
     * that event alone (`GHOST_TEventTrackpadData::holdAlt`). With it off the general rows hold:
     * Blender navigates without Alt. */
    {"tool_transform_two_finger_drag", ANY_POINTER, GHOST_kIOSGestureTwoFingerDrag, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputPanTwoFingersAlt, -1, -1, WM_IOS_RUNNING_TRANSFORM_ALT},
    {"tool_transform_pinch", ANY_POINTER, GHOST_kIOSGesturePinch, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputZoomAlt, -1, -1, WM_IOS_RUNNING_TRANSFORM_ALT},
    /* Fly and Walk: two fingers send nothing (the fly map confirms on any TRACKPADPAN,
     * `km_view3d_fly_modal`); the bar, or a keyboard, ends them. */
    {"tool_navigate_two_finger_drag", ANY_POINTER, GHOST_kIOSGestureTwoFingerDrag, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputNone, -1, -1, WM_IOS_RUNNING_FLY_WALK},
    {"tool_navigate_pinch", ANY_POINTER, GHOST_kIOSGesturePinch, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputNone, -1, -1, WM_IOS_RUNNING_FLY_WALK},

    /* ---- Two fingers and more. ---- */
    /* TRACKPADPAN with the two-finger mark: `view3d.rotate` pans the view on it,
     * `view2d.pan`, `image.view_pan`, `clip.view_pan`. */
    {"two_finger_drag", ANY_POINTER, GHOST_kIOSGestureTwoFingerDrag, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputPanTwoFingers},
    /* -=S=- (sculpt, 12-24, rule 43) Three fingers that land together, working with fingers, over a
     * 3D view and nothing running: TRACKPADPAN from one finger, `view3d.rotate`, as one finger in
     * Pencil mode. No row elsewhere, nor in Pencil mode: nothing. Off by the person's choice in
     * Preferences > Input, and in a camera's view that is not locked to it (`wm_window.cc` asks
     * both first). */
    {"three_finger_drag_view3d_object", GHOST_kIOSPointerFinger, GHOST_kIOSGestureThreeFingerDrag, WM_IOS_REGION_VIEW3D_OBJECT, WM_IOS_INPUT_IDLE, STYLE_BLENDER, GHOST_kIOSInputPanOneFinger, PIE_ANY, -1, -1, -1, FINGERS},
    {"three_finger_drag_view3d_select", GHOST_kIOSPointerFinger, GHOST_kIOSGestureThreeFingerDrag, WM_IOS_REGION_VIEW3D_SELECT, WM_IOS_INPUT_IDLE, STYLE_BLENDER, GHOST_kIOSInputPanOneFinger, PIE_ANY, -1, -1, -1, FINGERS},
    {"three_finger_drag_view3d_paint", GHOST_kIOSPointerFinger, GHOST_kIOSGestureThreeFingerDrag, WM_IOS_REGION_VIEW3D_PAINT, WM_IOS_INPUT_IDLE, STYLE_BLENDER, GHOST_kIOSInputPanOneFinger, PIE_ANY, -1, -1, -1, FINGERS},
    {"three_finger_drag_view3d_navigate", GHOST_kIOSPointerFinger, GHOST_kIOSGestureThreeFingerDrag, WM_IOS_REGION_VIEW3D_NAVIGATE, WM_IOS_INPUT_IDLE, STYLE_BLENDER, GHOST_kIOSInputPanOneFinger, PIE_ANY, -1, -1, -1, FINGERS},
    /* TRACKPADZOOM: `view3d.zoom`, `view2d.zoom`, `image.view_zoom`, `clip.view_zoom`. */
    {"pinch", ANY_POINTER, GHOST_kIOSGesturePinch, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputZoom},
    /* TOUCH_TWO_FINGER_TAP: `ed.undo`. */
    {"two_finger_tap", ANY_POINTER, GHOST_kIOSGestureTwoFingerTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputTwoFingerTap},
    /* TOUCH_THREE_FINGER_TAP: `ed.redo`. */
    {"three_finger_tap", ANY_POINTER, GHOST_kIOSGestureThreeFingerTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputThreeFingerTap},
    /* TOUCH_FOUR_FINGER_TAP: `screen.screen_full_area`. */
    {"four_finger_tap", ANY_POINTER, GHOST_kIOSGestureFourFingerTap, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputFourFingerTap},
    /* TOUCH_EDGE_SWIPE_IN_LEFT / _RIGHT: `screen.edge_swipe`. */
    {"edge_swipe_left", ANY_POINTER, GHOST_kIOSGestureEdgeSwipeLeft, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputEdgeSwipeLeft},
    {"edge_swipe_right", ANY_POINTER, GHOST_kIOSGestureEdgeSwipeRight, K_ANY, S_ANY, STYLE_ANY, GHOST_kIOSInputEdgeSwipeRight},
};
/* clang-format on */

}  // namespace

int WM_ios_input_action(const int pointer,
                        const int gesture,
                        const eWM_IOSRegionKind kind,
                        const eWM_IOSInputState state,
                        const bool native_style,
                        const bool pie_on,
                        const bool setting_ignore,
                        const int running,
                        const bool pencil_seen,
                        const bool fingers,
                        bool *r_fingers_row,
                        const int modifier)
{
  const int shift_ctrl = modifier & (KM_SHIFT | KM_CTRL);
  const int held = (shift_ctrl == KM_SHIFT) ? MOD_SHIFT : (shift_ctrl == KM_CTRL) ? MOD_CTRL : 0;
  if (r_fingers_row) {
    *r_fingers_row = false;
  }
  const Style style = native_style ? STYLE_SHARIT : STYLE_BLENDER;
  for (const Row &row : table) {
    if (row.gesture != gesture) {
      continue;
    }
    if (row.pointer != ANY_POINTER && row.pointer != pointer) {
      continue;
    }
    if (row.kind != K_ANY && row.kind != kind) {
      continue;
    }
    if (row.state != S_ANY && row.state != state) {
      continue;
    }
    if (row.style != STYLE_ANY && row.style != style) {
      continue;
    }
    if (row.pie != PIE_ANY && (row.pie == PIE_ON) != pie_on) {
      continue;
    }
    if (row.setting != -1 && (row.setting == SETTING_IGNORE) != setting_ignore) {
      continue;
    }
    if (row.running != -1 && row.running != running) {
      continue;
    }
    if (row.pencil != -1 && (row.pencil == PENCIL_SEEN) != pencil_seen) {
      continue;
    }
    if (row.fingers != -1 && (row.fingers == FINGERS) != fingers) {
      continue;
    }
    if (row.modifier != -1 && row.modifier != held) {
      continue;
    }
    if (r_fingers_row) {
      *r_fingers_row = row.fingers == FINGERS;
    }
    return row.action;
  }
  return GHOST_kIOSInputNone;
}

bool WM_ios_input_gesture_asks_region(const int gesture)
{
  for (const Row &row : table) {
    if (row.gesture == gesture && (row.kind != K_ANY || row.state != S_ANY)) {
      return true;
    }
  }
  return false;
}

void WM_ios_input_send_key(wmWindow *win,
                           const short type,
                           const bool press,
                           const uint8_t modifier)
{
  if (win == nullptr || win->runtime == nullptr || win->runtime->eventstate == nullptr) {
    return;
  }
  wmEvent *state = win->runtime->eventstate;
  uint8_t own = 0;
  switch (type) {
    case EVT_LEFTSHIFTKEY:
    case EVT_RIGHTSHIFTKEY:
      own = KM_SHIFT;
      break;
    case EVT_LEFTCTRLKEY:
    case EVT_RIGHTCTRLKEY:
      own = KM_CTRL;
      break;
    case EVT_LEFTALTKEY:
    case EVT_RIGHTALTKEY:
      own = KM_ALT;
      break;
    default:
      break;
  }
  /* A modifier key stays down for the events that follow, as a held key does. */
  if (own) {
    state->modifier = wmEventModifierFlag(press ? (uint8_t(state->modifier) | own) :
                                                  (uint8_t(state->modifier) & ~own));
  }
  wmEvent event = *state;
  event.type = wmEventType(type);
  event.val = press ? KM_PRESS : KM_RELEASE;
  event.flag = eWM_EventFlag(0);
  event.modifier = wmEventModifierFlag(uint8_t(state->modifier) | modifier);
  event.utf8_buf[0] = '\0';
  event.customdata = nullptr;
  event.customdata_free = false;
  event.prev_xy[0] = event.xy[0];
  event.prev_xy[1] = event.xy[1];
  WM_event_add(win, &event);
}

const char *WM_ios_gizmo_group_at(bContext *C, const int mval[2], int *r_part)
{
  wmWindow *win = CTX_wm_window(C);
  ARegion *region = CTX_wm_region(C);
  wmGizmoMap *gzmap = region ? region->runtime->gizmo_map : nullptr;
  if (win == nullptr || gzmap == nullptr || win->runtime->eventstate == nullptr) {
    return nullptr;
  }
  wmEvent event = *win->runtime->eventstate;
  event.type = MOUSEMOVE;
  event.val = KM_NOTHING;
  event.modifier = wmEventModifierFlag(0);
  event.customdata = nullptr;
  event.customdata_free = false;
  event.mval[0] = mval[0];
  event.mval[1] = mval[1];
  event.xy[0] = region->winrct.xmin + mval[0];
  event.xy[1] = region->winrct.ymin + mval[1];
  int part = 0;
  const wmGizmo *gz = wm_gizmomap_highlight_find(gzmap, C, &event, &part);
  if (r_part) {
    *r_part = gz ? part : -1;
  }
  return (gz && gz->parent_gzgroup && gz->parent_gzgroup->type) ?
             gz->parent_gzgroup->type->idname :
             nullptr;
}

}  // namespace blender


/* -=S=- (gp-input, 12-11): `WM_sharit_pencil.hh`. Here, in a file the app always links, so the
 * exported reader is in the app (a file of its own that nothing calls is left out by the linker). */
extern "C" int GHOST_iosPencilPredicted(float r_xy[][2],
                                        float *r_pressure,
                                        double *r_time,
                                        int max);

/* Kept and exported: read from a script (ctypes, `CDLL(None)`) as well as from C. */
extern "C" __attribute__((used, visibility("default"))) int WM_sharit_pencil_predicted(
    float r_xy[][2], float *r_pressure, double *r_time, const int max)
{
  constexpr int keep = 16;
  float pressure[keep];
  const int n = GHOST_iosPencilPredicted(r_xy, pressure, r_time, max < keep ? max : keep);
  if (r_pressure) {
    for (int i = 0; i < n; i++) {
      r_pressure[i] = blender::wm_pressure_curve(pressure[i]);
    }
  }
  return n;
}

#endif /* WITH_APPLE_CROSSPLATFORM */
