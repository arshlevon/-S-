/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * Classic Touch's touch layout over the full-screen 3D view (decision 13): the top
 * row and the 3D view's floating header groups, native controls bound to Blender's own
 * properties and operators. Shown in Classic Touch's frame only (`ED_sharit_frame.hh`).
 *
 * The top row (40 pt, black fading to clear, no glass): the S menu; New, Open, Save, Import,
 * Export; ≡ (File, Edit, Render, Window, Help) · the workspace button and the file name · Scene,
 * Render, Help, Preferences. Below it, floating glass groups: mode and ≡ (View, Select, Add,
 * Object) on the left; orientation, pivot, snapping and proportional editing in the centre;
 * visibility, gizmos, overlays, X-ray and the shading modes on the right.
 *
 * Blender's own menus and popovers open from them as Blender draws them (the native views step
 * aside while one is open) until they are native too.
 */

#import <GameController/GameController.h>
#import <UIKit/UIKit.h>

#import "SKMisc.h" /* -=S=- (sculpt, 12-24) SKScrollCue. */
#import <objc/runtime.h>

#include <map>
#include <set>
#include <algorithm>
#include <array>
#include <functional>
#include <set>
#include <mutex>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>

#include "BKE_context.hh"
#include "BKE_global.hh"
#include "BKE_report.hh"
#include "BKE_icons.hh"
#include "BKE_layer.hh"
#include "BKE_modifier.hh"
#include "BKE_main.hh"
#include "BKE_object.hh"
#include "BKE_paint.hh"
#include "BKE_screen.hh"
#include "ED_info.hh"
#include "ED_screen_types.hh"

#import <UIKit/UIGestureRecognizerSubclass.h>
#include "BKE_wm_runtime.hh"
#include "BKE_workspace.hh"

#include "BLI_listbase.hh"
#include "BLI_listbase_iterator.hh"
#include "BLI_math_vector.hh"
#include "BLI_path_utils.hh"
#include "BLI_rect.hh"
#include "BLI_sharit_dev_switch.hh"

#include "BLT_translation.hh"

#include "DEG_depsgraph.hh"

#include "DNA_action_types.h"
#include "DNA_layer_types.h"
#include "DNA_brush_types.h"
#include "DNA_modifier_types.h"
#include "DNA_object_types.h"
#include "DNA_scene_types.h"
#include "DNA_screen_types.h"
#include "DNA_space_types.h"
/* -=S=- (interface, 12-10) The Spreadsheet's row and column counts (#footer_detail). */
#include "../space_spreadsheet/spreadsheet_intern.hh"
#include "DNA_text_types.h"
#include "DNA_view3d_types.h"
#include "DNA_node_types.h"
#include "DNA_world_types.h"
#include "NOD_shader.h"
#include "BKE_node_legacy_types.hh"
#include "UI_resources.hh"
#include "DNA_windowmanager_types.h"
#include "DNA_workspace_types.h"

#include "ED_screen.hh"
#include "ED_undo.hh"
#include "ED_view3d.hh"
#include "UI_interface.hh"

#include "BPY_extern_run.hh"

#include "IMB_imbuf.hh"
#include "IMB_imbuf_types.hh"
#include "interface_intern.hh"
#include "ED_sharit_dev_bench.hh" /* -=S=- (editors, 12-16) #dev_bench_stick_lift */
#include "ED_sharit_dialogs.hh" /* -=S=- (interface, 12-14) #splash_native */
#include "ED_sharit_file_browser.hh" /* -=S=- (editors, 12-23) */
#include "ED_sharit_frame.hh"
#include "ED_sharit_popups.hh"
#include "ED_sharit_running_tool.hh"
/* SHARiT's shared sculpt actions (decision 33, step 6a; `notes/sculpt-6a-contract.md`). */
#include "ED_sharit_sculpt.hh"

#include "RNA_access.hh"
#include "RNA_enum_types.hh"

#include "ED_object.hh"
#include "RNA_path.hh"
#include "RNA_prototypes.hh"

#include "WM_api.hh"
#include "WM_toolsystem.hh"
#include "gizmo/WM_gizmo_api.hh"
#include "gizmo/WM_gizmo_types.hh"
#include "WM_types.hh"
#include "wm_event_system.hh"

#include "GHOST_ISystem.hh"

#include "sharit_door.hh"
#include "sharit_field_trace.hh"
#include "sharit_internal.hh"
#include "sharit_pencil_gauge.hh"
#include "sharit_dock_edge.hh"
#include "sharit_dock_heights.hh" /* -=S=- (interface, 12-24, UX rule 28) */
#include "sharit_layout_reader.hh" /* -=S=- (interface, 12-23) #read_popover_view */
#include "sharit_asset_shelf.hh"
#include "sharit_header.hh"
#include "sharit_pane_bar.hh"
#include "sharit_panel_bind.hh"
#include "sharit_panel_desc.hh"
#include "ED_sharit_action.hh" /* -=S=- (editors, 12-11) */
#include "sharit_touch_layout_private.hh"
#include "sharit_addon_sidebar.hh" /* (editors, 12-08: add-ons) */

#import "SKButton.h"
#import "SKGlass.h"
#import "SKHaptics.h"
#import "SKItems.h"
#import "SKLabel.h"
#import "SKMenus.h"
#import "SKModifiers.h"
#import "SKNumberField.h"
#import "SKPopover.h"
#import "SKPuck.h"
#import "SKPuckControls.h"
#import "SKTabRail.h"
#import "SKTheme.h"
#import "SKTooltip.h"

/* -=S=- (interface, 12-25, A92) `GHOST_WindowIOS.mm`. */
extern "C" int GHOST_iosPointerAtScreen(float screen_x, float screen_y, long mask);
extern "C" void GHOST_iosPointerOverNative(float screen_x, float screen_y);
extern "C" int GHOST_iosPointerPlace(float *r_x, float *r_y);
#ifndef WITH_SHARIT_IPAD
extern "C" bool GHOST_iosBenchPointerDrives(); /* (-=S=-, sculpt) A test has the pointer. */
#endif
/* -=S=- (usd U4): `io_usd_share_ios.mm`, built with USD only (weak: absent without it). */
extern "C" __attribute__((weak)) void WM_usd_share_anchor_set(void *view);


#if !__has_feature(objc_arc)
#  error "This file must be compiled with ARC."
#endif

/** The on-screen keyboard's bar, for the anchor check (`GHOST_WindowIOS.mm`). */
extern "C" void GHOST_iosKeyboardBarState(double r_state[6]);
extern "C" void GHOST_iosTouchPadSet(int on, float x, float y, int l1, int l2);
extern "C" void GHOST_iosTouchPadHitTest(bool (*contains)(double x, double y));
/** (editors, 12-07) The on-screen controller over the puck, for #touch_pad_contains. */
static __weak SKPuck *g_touch_pad_puck = nil;
/** -=S=- (editors, 12-23, rule 25) The on-screen controller (the layout holds it): over the puck
 * in the Controller style; in the Slim style off it, but for its axis puck while a transform runs
 * (#touch_puck_accessory_sync). */
static __weak SKPuckControls *g_touch_pad_controls = nil;

/** The puck's style now: the Slim puck (#USER_INTERFACE_STYLE_SLIM_PUCK). */
static bool touch_puck_slim()
{
  return (U.interface_style.flag & USER_INTERFACE_STYLE_SLIM_PUCK) != 0;
}

/** -=S=- (editors, 12-23, rule 25 of notes/ux-1221-toolbar) The controller over the puck as its
 * style has it: the Controller's always (the stick, L1, L2); the Slim's only while its axis puck
 * shows (a transform running), without L1 and L2, and else nothing over the puck (no room kept:
 * its visible frame is the circle). Cheap; called at each refresh and transform turn. */
static void touch_puck_accessory_sync()
{
  SKPuck *puck = g_touch_pad_puck;
  SKPuckControls *pad = g_touch_pad_controls;
  if (puck == nil || pad == nil) {
    return;
  }
  const bool slim = touch_puck_slim();
  if (pad.shouldersHidden != slim) {
    pad.shouldersHidden = slim;
  }
  UIView *want = (!slim || pad.axisPuckShown) ? pad : nil;
  if (puck.accessoryView == want) {
    return;
  }
  /* Near the screen's top the axis puck pushes the Slim puck down to stay on screen: back where
   * it was when it goes. Never saved, and not if the person moved it meanwhile. */
  static CGPoint from = CGPointZero, pushed = CGPointZero;
  static bool was_pushed = false;
  const CGRect pf = puck.frame;
  const CGPoint now = CGPointMake(CGRectGetMidX(pf), CGRectGetMidY(pf));
  if (want == nil) {
    [pad releaseAll];
  }
  puck.accessoryView = want;
  if (slim && want != nil) {
    const CGRect af = puck.frame;
    from = now;
    pushed = CGPointMake(CGRectGetMidX(af), CGRectGetMidY(af));
    was_pushed = hypot(pushed.x - from.x, pushed.y - from.y) > 0.5;
  }
  else {
    if (slim && was_pushed && hypot(now.x - pushed.x, now.y - pushed.y) < 0.5) {
      NSString *key = puck.positionDefaultsKey;
      puck.positionDefaultsKey = nil;
      [puck moveToCenter:from animated:NO];
      puck.positionDefaultsKey = key;
    }
    was_pushed = false;
  }
}

/** The puck shown and open (not its dot), whichever its style. */
static bool touch_puck_open(const SKPuck *puck)
{
  return puck != nil && !puck.hidden && !puck.collapsed;
}

/** Whether a screen point is on the on-screen controller (the stick, L1, L2) while it shows: the
 * quick meter's capture, above Touch's controls, leaves those touches to it. */
static bool touch_pad_contains(const double x, const double y)
{
  SKPuck *puck = g_touch_pad_puck;
  UIView *pad = puck.accessoryView;
  if (!puck.accessoryShown || pad == nil || pad.window == nil) {
    return false;
  }
  const CGPoint p = [pad convertPoint:CGPointMake(x, y)
                    fromCoordinateSpace:pad.window.screen.coordinateSpace];
  return [pad pointInside:p withEvent:nil];
}
extern "C" void GHOST_iosKeyboardDev(const char *text);
extern "C" bool GHOST_iosDevKey(const char *text, const char *key);

using namespace blender;
using namespace blender::ed::sharit;
using namespace blender::ed::sharit::touch_layout_private;

/** The layout's refreshes, and whether a stroke holds them back (the bench's "refreshes"). */
static int g_refreshes = 0;
static bool g_stroking = false;
/** -=S=- (interface, 12-23, rule 22: the N Panel and Add-ons panes "fade in slowly"; "I want them
 * all to be pretty snappy") A pane's icon was tapped: the next tick refreshes at once, not at the
 * next of the five a second (#touch_layout_tick), so the pane shows on the next frame, as the
 * dock's do. */
static bool g_refresh_now = false;
/** -=S=- (interface, 12-23, rule 22 r2) Taps on a pane's icon whose edits have not run yet, by
 * icon (#k_tap_npanel, #k_tap_addons, or the dock's editor type). A tap's edit flips Blender's
 * state as it is when the edit runs, not the icon's: a refresh between a tap and its edit set the
 * icon back from the state before the tap, so the next tap flipped the icon the wrong way and
 * open, close, open ended closed (LAND31, the quick-taps test). While an icon has taps waiting,
 * the refresh leaves its lit state alone. */
static std::map<int, int> g_taps_pending;
/** The last tap, by icon: a wait is over after a second, should an edit never run. */
static std::map<int, double> g_taps_last;
static constexpr int k_tap_npanel = -1, k_tap_addons = -2;
/** -=S=- (interface, 12-23, A5) The Drawer's icon. */
static constexpr int k_tap_drawer = -3;
static void tap_noted(const int key)
{
  g_taps_pending[key]++;
  g_taps_last[key] = CACurrentMediaTime();
}
static bool taps_pending(const int key)
{
  const auto it = g_taps_pending.find(key);
  return it != g_taps_pending.end() && it->second > 0 &&
         CACurrentMediaTime() - g_taps_last[key] < 1.0;
}
static double g_refresh_seconds = 0.0;

/* -------------------------------------------------------------------- */
/** \name Blender's side: the main 3D view, its data, operators and menus
 * \{ */

/* (`MainView`: `sharit_touch_layout_private.hh`, the development checks use it too.) */
MainView blender::ed::sharit::touch_layout_private::main_view(bContext *C)
{
  MainView mv;
  wmWindowManager *wm = CTX_wm_manager(C);
  mv.win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  mv.screen = mv.win ? WM_window_get_active_screen(mv.win) : nullptr;
  mv.area = mv.screen ? frame_main_area(mv.screen) : nullptr;
  if (mv.area && mv.area->spacetype == SPACE_VIEW3D) {
    mv.region = BKE_area_find_region_type(mv.area, RGN_TYPE_WINDOW);
    mv.v3d = reinterpret_cast<View3D *>(mv.area->spacedata.first());
  }
  mv.scene = mv.win ? WM_window_get_active_scene(mv.win) : nullptr;
  return mv;
}

/** Whether the Editors list offers "Blender's Toolbar": an editor the frame's toolbar rule covers
 * (the Movie Clip editor's panels; the Sequencer's, the node editors' and the Image Editor's tools
 * while their native views draw; -=S=- (interface, 12-10) the Spreadsheet's dataset tree), with a
 * toolbar the frame closes now or its switch has open. Not
 * the 3D view's: the tool column is its toolbar. */
bool blender::ed::sharit::touch_layout_private::toolbar_entry_wanted(const MainView & /*mv*/)
{
  /* -=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") No editor's: the tool
   * column, the canvas's tool control and the dock's Tool tab hold what Blender's toolbar held
   * (`test_main_editor_tools_shelves.py`). (Kept for the layout check's "toolbar:read".) */
  return false;
}

/** Runs `fn` with Blender's context in the main 3D view (as its header's buttons have). */
void blender::ed::sharit::touch_layout_private::in_main_view(
    bContext *C, const std::function<void(const MainView &)> &fn)
{
  const MainView mv = main_view(C);
  if (!mv.win || !mv.area || !mv.region) {
    return;
  }
  /* (The door's name for the same place: the main editor while it is a 3D view.) */
  const door::Scope scope(C, door::Where::main_view(SPACE_VIEW3D));
  if (!scope.ok()) {
    return;
  }
  fn(mv);
}

/* -------------------------------------------------------------------- */
/** -=S=- (editors, 12-11: decision 40, the master's "A") The editor whose tools the tool column
 * shows: the main 3D view, or an Image Editor as the main editor (UV, Mask, Paint: Blender's own
 * toolbar and tool header there go, `frame_region_hidden`). Blender's tool lists and its tool
 * system are per editor (`IMAGE_PT_tools_active`, `WM_toolsystem_ref_from_context` in that
 * area), so the column's readers and its tool choice run in that editor.
 * \{ */

/** The frame's main area when its tools are the column's (a 3D view or an Image Editor). */
static ScrArea *tool_view_area(bContext *C, short *r_spacetype = nullptr)
{
  const MainView mv = main_view(C);
  /* -=S=- (editors, 12-13: "Fix them first", A1) The Video Sequencer as the main editor too
   * (`SEQUENCER_PT_tools_active`: the preview's tools, the timeline's, both). */
  if (mv.win == nullptr || mv.area == nullptr ||
      !ELEM(mv.area->spacetype, SPACE_VIEW3D, SPACE_IMAGE, SPACE_SEQ) ||
      BKE_area_find_region_type(mv.area, RGN_TYPE_WINDOW) == nullptr)
  {
    return nullptr;
  }
  if (r_spacetype) {
    *r_spacetype = mv.area->spacetype;
  }
  return mv.area;
}

/** Runs `fn` with Blender's context in that editor (its main region); false when there is none. */
static bool in_tool_view(bContext *C, const std::function<void()> &fn)
{
  short spacetype = 0;
  if (tool_view_area(C, &spacetype) == nullptr) {
    return false;
  }
  const door::Scope scope(C, door::Where::main_view(spacetype));
  if (!scope.ok()) {
    return false;
  }
  fn();
  return true;
}

/** Blender's toolbar panel class of that editor (`space_toolsystem_toolbar.py`). */
static const char *tool_panel_class(const short spacetype)
{
  switch (spacetype) {
    case SPACE_IMAGE:
      return "IMAGE_PT_tools_active";
    case SPACE_SEQ: /* -=S=- (editors, 12-13) */
      return "SEQUENCER_PT_tools_active";
    default:
      return "VIEW3D_PT_tools_active";
  }
}

/** The tool list's key: the 3D view's mode (`CTX_data_mode_string`), or the Image Editor's own
 * mode ("image_uv:<object mode>", "image_paint", "image_mask", "image_view"; Blender's
 * `SpaceImage.mode`). */
static std::string tool_view_mode(bContext *C)
{
  std::string mode;
  ScrArea *area = tool_view_area(C);
  if (area && area->spacetype == SPACE_SEQ) {
    /* -=S=- (editors, 12-13) The Sequencer's list is its view type's (Blender's
     * `SpaceSeq.view`: the timeline, the preview, both). */
    const SpaceSeq *sseq = reinterpret_cast<const SpaceSeq *>(area->spacedata.first());
    return "sequencer:" + std::to_string(sseq ? int(sseq->view) : 0);
  }
  if (area && area->spacetype == SPACE_IMAGE) {
    const SpaceImage *sima = reinterpret_cast<const SpaceImage *>(area->spacedata.first());
    switch (sima ? int(sima->mode) : -1) {
      case SI_MODE_UV: {
        /* (Blender's UV list also follows the object's mode: Edit Mode's UV tools.) */
        std::string ob_mode;
        in_tool_view(C, [&]() { ob_mode = CTX_data_mode_string(C); });
        return "image_uv:" + ob_mode;
      }
      case SI_MODE_PAINT:
        return "image_paint";
      case SI_MODE_MASK:
        return "image_mask";
      default:
        return "image_view";
    }
  }
  in_tool_view(C, [&]() { mode = CTX_data_mode_string(C); });
  return mode;
}

/** The active tool of that editor (its `bToolRef`), or none. */
static bToolRef *tool_view_ref(bContext *C)
{
  bToolRef *tref = nullptr;
  in_tool_view(C, [&]() { tref = WM_toolsystem_ref_from_context(C); });
  return tref;
}

/** \} */

static Binding bind_path(const MainView &mv, const Root root, const char *path)
{
  Binding b;
  if (!mv.scene) {
    return b;
  }
  PointerRNA base;
  switch (root) {
    case Root::Scene:
      base = RNA_id_pointer_create(&mv.scene->id);
      break;
    case Root::ToolSettings:
      base = RNA_pointer_create_discrete(&mv.scene->id, RNA_ToolSettings, mv.scene->toolsettings);
      break;
    case Root::View3D:
      if (!mv.v3d) {
        return b;
      }
      base = RNA_pointer_create_discrete(&mv.screen->id, RNA_SpaceView3D, mv.v3d);
      break;
    case Root::ObjectData: {
      ViewLayer *view_layer = mv.win ? WM_window_get_active_view_layer(mv.win) : nullptr;
      if (view_layer == nullptr) {
        return b;
      }
      if (bContext *C = door::context()) {
        BKE_view_layer_synced_ensure(*CTX_data_main(C), mv.scene, view_layer);
      }
      Object *ob = BKE_view_layer_active_object_get(view_layer);
      if (ob == nullptr || ob->data == nullptr) {
        return b;
      }
      base = RNA_id_pointer_create(static_cast<ID *>(ob->data));
      break;
    }
  }
  PointerRNA r_ptr;
  PropertyRNA *r_prop = nullptr;
  int r_index = -1;
  if (RNA_path_resolve_property_full(&base, path, &r_ptr, &r_prop, &r_index) && r_prop) {
    b.ptr = r_ptr;
    b.prop = r_prop;
    b.index = r_index;
  }
  return b;
}

/** Queues an operator in the main 3D view, with its settings (`door::OpSettings`: a string or
 * an enum's identifier in quotes, see #quoted). `invoke`: as a button starts it, else run at
 * once. */
std::string blender::ed::sharit::touch_layout_private::quoted(const std::string &text)
{
  return "'" + text + "'";
}
void blender::ed::sharit::touch_layout_private::queue_operator(const char *idname,
                                                               door::OpSettings props,
                                                               const bool invoke,
                                                               const bool in_tool_editor)
{
  const std::string id = idname;
  /* What the operator opens (a popover, a dialog, a search: Blender places these at the
   * pointer) opens from the native control tapped, not where the screen was last touched. */
  double anchor[4] = {0.0, 0.0, 0.0, 0.0};
  const bool anchored = popups_anchor_peek(anchor);
  UIWindow *uiwin = blender_window();
  const double points_wide = uiwin ? double(uiwin.bounds.size.width) : 0.0;
  const double ax = anchor[0], ay = anchor[1], aw = anchor[2], ah = anchor[3];
  enqueue_edit(nullptr, [id, props, invoke, anchored, ax, ay, aw, ah, points_wide, in_tool_editor](
                           bContext *C) {
    auto run = [&](const MainView &mv) {
      wmOperatorType *ot = WM_operatortype_find(id.c_str(), true);
      if (ot == nullptr) {
        return;
      }
      rcti control = {0, 0, 0, 0};
      float scale = 1.0f;
      rcti before[1];
      bool other = false;
      const int popups_before = popups_blender_rects(before, 1, &other);
      /* -=S=- (editors, 12-16) Where the pointer was, given back once the popup is placed. */
      int pointer_was[2] = {0, 0};
      if (anchored && points_wide > 1.0 && mv.win) {
        const double s = double(WM_window_native_pixel_x(mv.win)) / points_wide;
        const int h = WM_window_native_pixel_y(mv.win);
        scale = float(s);
        BLI_rcti_init(&control, int(ax * s), int((ax + aw) * s), h - int((ay + ah) * s),
                      h - int(ay * s));
        pointer_was[0] = mv.win->runtime->eventstate->xy[0];
        pointer_was[1] = mv.win->runtime->eventstate->xy[1];
        /* The pointer under the control for now; the popup is put exactly once it is open. */
        mv.win->runtime->eventstate->xy[0] = BLI_rcti_cent_x(&control);
        mv.win->runtime->eventstate->xy[1] = std::clamp(control.ymin - int(40.0 * s), 0, h - 1);
      }
      /* (A button that starts a tool running on from the cursor: its start is prepared; not
       * what opens at the control tapped, whose place the pointer was just given.) */
      if (ot->modal != nullptr && !anchored) {
        door::tool_start(C);
      }
      door::operator_call(C, ot, invoke, props);
      if (anchored && points_wide > 1.0 && mv.win &&
          popups_blender_rects(before, 1, &other) > popups_before)
      {
        popups_place_newest(C, mv.win, &control, scale);
      }
      if (anchored && points_wide > 1.0 && mv.win) {
        /* -=S=- (editors, 12-16) The pointer back where it was, and no tooltip of Blender's for
         * what lay under it meanwhile: 40 pt below the Asset Browser's Import Settings the
         * pointer rested on the asset grid, and Blender's tooltip for an asset came up 0.65 s
         * after the native popover closed, for seconds. */
        mv.win->runtime->eventstate->xy[0] = pointer_was[0];
        mv.win->runtime->eventstate->xy[1] = pointer_was[1];
        WM_tooltip_clear(C, mv.win);
      }
    };
    if (in_tool_editor) {
      /* -=S=- (editors, 12-11) */
      if (!in_tool_view(C, [&]() { run(main_view(C)); })) {
        trace("touch layout: %s not run: no 3D view or Image Editor is the main editor", id.c_str());
      }
    }
    else if (main_view(C).region == nullptr) {
      /* -=S=- (interface, 12-15) The main editor is no 3D view (an Image Editor after Render
       * Image, the UV Editor or any drawer editor made full screen). "In the main 3D view" ran
       * nothing there, without a word: the top row's Render, Help, New, Export and the Menus
       * list opened nothing, and Open, Save, Import, Undo and Redo did nothing. Those are the
       * window's (Blender's top bar), not the 3D view's: they run in the main editor, whatever
       * it is, and the operator's own poll says what cannot run there, as in Blender. */
      const door::Scope scope(C, door::Where::main_view());
      if (scope.ok()) {
        run(main_view(C));
      }
      else {
        /* (A call dropped for want of its place says so.) */
        trace("touch layout: %s not run: no main editor", id.c_str());
      }
    }
    else {
      bool ran = false;
      in_main_view(C, [&](const MainView &mv) {
        ran = true;
        run(mv);
      });
      if (!ran) {
        trace("touch layout: %s not run: the main 3D view was not found", id.c_str());
      }
    }
  });
}

/** The main window's active object (its own view layer: the context's may be another window's
 * or none, which emptied the mode list and made switches fail). */
Object *blender::ed::sharit::touch_layout_private::main_active_object(bContext *C)
{
  const MainView mv = main_view(C);
  if (mv.win == nullptr || mv.scene == nullptr) {
    return nullptr;
  }
  ViewLayer *view_layer = WM_window_get_active_view_layer(mv.win);
  if (view_layer == nullptr) {
    return nullptr;
  }
  BKE_view_layer_synced_ensure(*CTX_data_main(C), mv.scene, view_layer);
  return BKE_view_layer_active_object_get(view_layer);
}

/** The icon of an object mode (`object.mode_set`'s, as Blender's mode menu shows it). */
std::string blender::ed::sharit::touch_layout_private::mode_icon(const int mode)
{
  for (const EnumPropertyItem *item = rna_enum_object_mode_items; item->identifier; item++) {
    if (item->identifier[0] && item->value == mode && item->icon) {
      return icon_name(item->icon);
    }
  }
  return "OBJECT_DATAMODE";
}

/** The modes the main window's active object allows (Blender's own list, read in the main 3D
 * view's context), with icons, the current one checked. */
/** The active object's modes, as Blender's header lists them: `object.mode_set`'s own filter
 * (`object_mode_set_itemf`: `mode_compat_test` for the object's type, its particles and its
 * armature), each mode once, in Blender's order. (Not through the operator's properties: a
 * properties pointer with no owner ID gets its item function without the context, which then
 * returns every mode of every object type: "duplicates of the modes".) */
NSArray<SKEnumItem *> *blender::ed::sharit::touch_layout_private::mode_items(bContext *C)
{
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  if (C == nullptr) {
    return items;
  }
  Object *ob = main_active_object(C);
  const int current = ob ? int(ob->mode) : int(OB_MODE_OBJECT);
  std::set<int> seen;
  for (const EnumPropertyItem *it = rna_enum_object_mode_items; it->identifier; it++) {
    if (!it->identifier[0] || seen.count(it->value)) {
      continue;
    }
    const bool ok = ob ? ed::object::mode_compat_test(ob, eObjectMode(it->value)) :
                         it->value == OB_MODE_OBJECT;
    if (!ok) {
      continue;
    }
    seen.insert(it->value);
    const std::string icon = it->icon ? icon_name(it->icon) : std::string();
    SKEnumItem *item = [SKEnumItem
        itemWithIdentifier:@(it->identifier)
                      name:@(it->name)
                      icon:icon.empty() ? nil : [NSString stringWithUTF8String:icon.c_str()]];
    item.checked = it->value == current;
    [items addObject:item];
  }
  return items;
}

/** Development (modes check): the mode list's identifiers for the active object, comma-joined. */
std::string mode_list_for_check(bContext *C)
{
  std::string out;
  for (SKEnumItem *item in mode_items(C)) {
    out += (out.empty() ? "" : ",") + std::string(item.identifier.UTF8String);
  }
  return out;
}

/** Switches mode with Blender's own operator in the main 3D view's context (the mode name set
 * with that context, so the object's own list resolves it). */
void blender::ed::sharit::touch_layout_private::switch_mode(const std::string &mode)
{
  enqueue_edit(nullptr, [mode](bContext *C) {
    in_main_view(C, [&](const MainView &) {
      wmOperatorType *ot = WM_operatortype_find("OBJECT_OT_mode_set", true);
      if (ot == nullptr) {
        return;
      }
      door::operator_call(C, ot, false, {{"mode", quoted(mode)}});
    });
  });
}

/** One of the workspace's editors beyond the main one and the dock's (the frame's list): its
 * name and icon as Blender's editor-type menu shows them, and whether it is the drawer's. */
struct OtherEditor {
  std::string name;
  std::string icon;
  bool in_drawer = false;
  bool drawer_ok = true; /* Not a 3D view: it can go in the drawer. */
};

/** The main 3D view has an asset shelf for its mode (Sculpt's and the paint modes' brushes,
 * Pose mode's poses): the drawer's slot can show it. */
static bool main_shelf_available(const MainView &mv)
{
  const ARegion *region = (mv.v3d && mv.area) ?
                              BKE_area_find_region_type(mv.area, RGN_TYPE_ASSET_SHELF) :
                              nullptr;
  return region && !(region->flag & RGN_FLAG_POLL_FAILED);
}

static OtherEditor editor_of(bContext *C, bScreen *screen, ScrArea *area)
{
  OtherEditor e;
  PointerRNA ptr = RNA_pointer_create_discrete(&screen->id, RNA_Area, area);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "ui_type");
  if (prop == nullptr) {
    return e;
  }
  const int value = RNA_property_enum_get(&ptr, prop);
  const EnumPropertyItem *items_c = nullptr;
  int count = 0;
  bool free_items = false;
  RNA_property_enum_items(C, &ptr, prop, &items_c, &count, &free_items);
  for (int i = 0; i < count; i++) {
    if (items_c[i].identifier && items_c[i].identifier[0] && items_c[i].value == value) {
      e.name = items_c[i].name ? items_c[i].name : "";
      e.icon = items_c[i].icon ? icon_name(items_c[i].icon) : std::string();
      break;
    }
  }
  if (free_items) {
    MEM_delete(const_cast<EnumPropertyItem *>(items_c));
  }
  if (e.name.empty()) {
    e.name = "Editor";
  }
  return e;
}

/** (editors, 12-07) One of the editors an area can be, as Blender's own editor-type menu lists them
 * (the area's `ui_type`, with its groups' headings: General, Animation, Scripting, Data). */
struct EditorType {
  std::string id;      /* `ui_type`'s identifier ("TIMELINE", "ShaderNodeTree"). */
  std::string name;    /* Its name ("Timeline"). */
  std::string icon;    /* Its icon's name. */
  std::string heading; /* The group it is listed under. */
};

/** Every editor `area` could be, in Blender's order and groups (read from the enum, so a type
 * Blender adds or an add-on's node editor is there too). */
static std::vector<EditorType> editor_types(bContext *C, bScreen *screen, ScrArea *area)
{
  std::vector<EditorType> out;
  if (screen == nullptr || area == nullptr) {
    return out;
  }
  PointerRNA ptr = RNA_pointer_create_discrete(&screen->id, RNA_Area, area);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "ui_type");
  if (prop == nullptr) {
    return out;
  }
  const EnumPropertyItem *items_c = nullptr;
  int count = 0;
  bool free_items = false;
  RNA_property_enum_items_gettexted(C, &ptr, prop, &items_c, &count, &free_items);
  std::string heading;
  for (int i = 0; i < count; i++) {
    const EnumPropertyItem &it = items_c[i];
    if (it.identifier == nullptr || it.identifier[0] == '\0') {
      if (it.name) {
        heading = it.name; /* A heading; one with no name is a separator. */
      }
      continue;
    }
    if (frame_active() && (STREQ(it.identifier, "PREFERENCES") || STREQ(it.identifier, "PROJECT")))
    {
      /* -=S=- (interface, 12-18, with the master's word, for Build 9) Not in Touch: Blender's
       * Preferences and Project Settings are all Blender-drawn as an editor (decision 40);
       * Preferences is the app menu's native sheet, Project Settings is left out for 1.05. */
      continue;
    }
    EditorType t;
    t.id = it.identifier;
    t.name = it.name ? it.name : it.identifier;
    t.icon = it.icon ? icon_name(it.icon) : std::string();
    t.heading = heading;
    out.push_back(std::move(t));
  }
  if (free_items) {
    MEM_delete(const_cast<EnumPropertyItem *>(items_c));
  }
  return out;
}

/** -=S=- (editors, 12-24, rule 42) The property of `area`'s editor that is its mode switch in
 * Blender's header ("" for an editor without one): the same names in the editors' header
 * descriptions. */
const char *blender::ed::sharit::editor_mode_prop(const ScrArea *area)
{
  const SpaceLink *sl = area ? area->spacedata.first() : nullptr;
  if (sl == nullptr) {
    return "";
  }
  switch (area->spacetype) {
    case SPACE_ACTION: /* (The Timeline is an editor of its own.) */
      return reinterpret_cast<const SpaceAction *>(sl)->mode == SACTCONT_TIMELINE ? "" : "ui_mode";
    case SPACE_IMAGE: /* (So is the UV Editor.) */
      return reinterpret_cast<const SpaceImage *>(sl)->mode == SI_MODE_UV ? "" : "ui_mode";
    case SPACE_CLIP:
      return "mode";
    case SPACE_SEQ:
      return "view_type";
  }
  return "";
}

/** -=S=- (editors, 12-24, rule 42) The second switch beside the mode's: the Movie Clip Editor's
 * Clip, Graph and Dope Sheet while tracking ("" otherwise). */
const char *blender::ed::sharit::editor_view_prop(const ScrArea *area)
{
  const SpaceLink *sl = area ? area->spacedata.first() : nullptr;
  return sl && area->spacetype == SPACE_CLIP &&
                 reinterpret_cast<const SpaceClip *>(sl)->mode == SC_MODE_TRACKING ?
             "view" :
             "";
}

/** -=S=- (editors, 12-24, rule 42) The modes of `area`'s editor as Blender's switch lists them;
 * `r_now`: the one in use (-1: none). Empty for an editor without a switch. */
static std::vector<EditorType> editor_modes(
    bContext *C, bScreen *screen, ScrArea *area, const char *name, int *r_now)
{
  std::vector<EditorType> out;
  *r_now = -1;
  if (name[0] == '\0' || screen == nullptr) {
    return out;
  }
  StructRNA *type = area->spacetype == SPACE_ACTION ? RNA_SpaceDopeSheetEditor :
                    area->spacetype == SPACE_IMAGE  ? RNA_SpaceImageEditor :
                    area->spacetype == SPACE_CLIP   ? RNA_SpaceClipEditor :
                                                      RNA_SpaceSequenceEditor;
  PointerRNA ptr = RNA_pointer_create_discrete(&screen->id, type, area->spacedata.first());
  PropertyRNA *prop = RNA_struct_find_property(&ptr, name);
  if (prop == nullptr) {
    return out;
  }
  const int value = RNA_property_enum_get(&ptr, prop);
  const EnumPropertyItem *items_c = nullptr;
  int count = 0;
  bool free_items = false;
  RNA_property_enum_items_gettexted(C, &ptr, prop, &items_c, &count, &free_items);
  for (int i = 0; i < count; i++) {
    const EnumPropertyItem &it = items_c[i];
    if (it.identifier == nullptr || it.identifier[0] == '\0') {
      continue;
    }
    if (it.value == value) {
      *r_now = int(out.size());
    }
    EditorType t;
    t.id = it.identifier;
    t.name = it.name ? it.name : it.identifier;
    t.icon = it.icon ? icon_name(it.icon) : std::string();
    out.push_back(std::move(t));
  }
  if (free_items) {
    MEM_delete(const_cast<EnumPropertyItem *>(items_c));
  }
  return out;
}

/** -=S=- (editors, 12-24, rule 42) As #editor_of, for a drawer's tab: the mode's name and icon
 * where Blender names the editor by it (Dope Sheet, Action Editor; Sequencer, Preview). The Image
 * Editor's View, Paint and Mask and the Movie Clip Editor's modes are no names: the editor's own
 * stays. */
static OtherEditor tab_editor_of(bContext *C, bScreen *screen, ScrArea *area)
{
  OtherEditor e = editor_of(C, screen, area);
  if (area && ELEM(area->spacetype, SPACE_ACTION, SPACE_SEQ)) {
    int now = -1;
    const std::vector<EditorType> modes = editor_modes(
        C, screen, area, editor_mode_prop(area), &now);
    if (now >= 0) {
      e.name = modes[now].name;
      e.icon = modes[now].icon.empty() ? e.icon : modes[now].icon;
    }
  }
  return e;
}

/** The `ui_type` identifier `area` is now ("" with none). */
static std::string editor_type_of(bContext *C, bScreen *screen, ScrArea *area)
{
  if (screen == nullptr || area == nullptr) {
    return "";
  }
  PointerRNA ptr = RNA_pointer_create_discrete(&screen->id, RNA_Area, area);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "ui_type");
  const char *id = nullptr;
  if (prop && RNA_property_enum_identifier(C, &ptr, prop, RNA_property_enum_get(&ptr, prop), &id)) {
    return id ? id : "";
  }
  return "";
}

/** -=S=- (editors, 12-24, A68) Which editor a bar is of, whatever its mode: its type, and its own
 * region's serial (two Dope Sheets are two). */
static NSString *editor_key(bContext *C, bScreen *screen, ScrArea *area)
{
  const ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_WINDOW) : nullptr;
  return [NSString stringWithFormat:@"%s#%u",
                                    editor_type_of(C, screen, area).c_str(),
                                    region ? region->runtime->serial : 0];
}

static constexpr int k_other_editors_max = 24;

/** " (Camera)" for a 3D view looking through the camera (Animation's small view), else "". */
static std::string area_qualifier(const ScrArea *area)
{
  if (area == nullptr || area->spacetype != SPACE_VIEW3D) {
    return "";
  }
  const ARegion *region = BKE_area_find_region_type(area, RGN_TYPE_WINDOW);
  const RegionView3D *rv3d = region ? static_cast<const RegionView3D *>(region->regiondata) :
                                      nullptr;
  return (rv3d && rv3d->persp == RV3D_CAMOB) ? " (Camera)" : "";
}

/** One of the Editors list's Full Screen entries. */
struct FullScreenEntry {
  std::string id, name, icon;
  bool checked = false;
  /** The editor it puts full screen, by name (F2; the entries live one pass, but nothing of
   * Blender's is kept in a struct): unset for none. */
  keys::Place place;
};

/** The Full Screen entries, every editor once, by a name the user can tell apart (not
 * "3D Viewport" twice, after the Timeline was put full screen: the workspace's own 3D view
 * was listed as the way back and again among the other editors). The way back stands for the
 * workspace's own main editor; a 3D view looking through the camera says so; any name still
 * shared gets a number. */
static std::vector<FullScreenEntry> full_screen_entries(bContext *C,
                                                        const MainView &mv,
                                                        const std::vector<OtherEditor> &editors)
{
  std::vector<FullScreenEntry> entries;
  const bool picked = mv.screen && frame_main_area_picked(mv.screen);
  const ScrArea *home_area = mv.screen ? frame_default_main_area(mv.screen) : nullptr;
  /* (editors, 11-29) The way back is named for the workspace's own main editor, whatever it is:
   * it read "3D Viewport" in Rendering and Compositing too, which have none, and would in
   * Scripting, whose main editor is the Text Editor. */
  const bool home = home_area != nullptr;
  if (home) {
    const OtherEditor own = editor_of(C, mv.screen, const_cast<ScrArea *>(home_area));
    entries.push_back({"m:home", own.name, own.icon, !picked, keys::Place::of(mv.win, home_area, nullptr)});
  }
  if (picked && mv.area) {
    const OtherEditor now = editor_of(C, mv.screen, mv.area);
    entries.push_back({"m:now",
                       now.name + area_qualifier(mv.area),
                       now.icon,
                       true,
                       keys::Place::of(mv.win, mv.area, nullptr)});
  }
  ScrArea *others[k_other_editors_max];
  const int n = mv.screen ? frame_other_areas(mv.screen, others, k_other_editors_max) : 0;
  for (size_t i = 0; i < editors.size(); i++) {
    const ScrArea *area = int(i) < n ? others[i] : nullptr;
    if (home && area == home_area) {
      continue; /* The way back stands for it. */
    }
    entries.push_back({"m:" + std::to_string(i),
                       editors[i].name + area_qualifier(area),
                       editors[i].icon,
                       false,
                       area ? keys::Place::of(mv.win, area, nullptr) : keys::Place()});
  }
  std::map<std::string, int> seen;
  for (FullScreenEntry &e : entries) {
    const int count = ++seen[e.name];
    if (count > 1) {
      e.name += " (" + std::to_string(count) + ")";
    }
  }
  return entries;
}

static std::vector<OtherEditor> other_editors(bContext *C)
{
  std::vector<OtherEditor> list;
  const MainView mv = main_view(C);
  if (mv.screen == nullptr) {
    return list;
  }
  ScrArea *areas[k_other_editors_max];
  const int n = frame_other_areas(mv.screen, areas, k_other_editors_max);
  const ScrArea *drawer = frame_drawer_area(mv.screen, nullptr);
  for (int i = 0; i < n; i++) {
    OtherEditor e = editor_of(C, mv.screen, areas[i]);
    e.in_drawer = areas[i] == drawer;
    e.drawer_ok = areas[i]->spacetype != SPACE_VIEW3D;
    list.push_back(e);
  }
  return list;
}

/** A pick in the Editors list: "d:<i>" the drawer shows editor i (and opens), "s:<n>" the
 * drawer's size, "m:<i>" editor i fills the window, "m:home" the workspace's own main editor
 * does again. */
/** (editors, 12-07) The drawer shows the editor `type` (a `ui_type` identifier): the workspace's
 * own editor of that type where it has one (its view as left), else the drawer's editor becomes
 * it (Blender's own change of an area's type: `area.ui_type`, as its editor-type menu sets it);
 * with no editor for the drawer, Blender's split of the main editor makes one along its foot (a
 * quarter of it), which then becomes that type. Then the drawer opens on it. */
/** -=S=- (editors, 12-22, rule 17) The `ui_type` of the editor last shown in a drawer this session
 * ("": none yet), for #touch_drawer_open. */
static std::string g_drawer_last_type;

/** -=S=- (interface, 12-24, the user's rule 37) `add`: the bar's "+", the editor as one more
 * tab, the others as they are (two may be of one type); without it, the tab that shows that editor
 * already, else in the showing tab's place. */
static void drawer_editor_set(bContext *C,
                              const MainView &mv,
                              const std::string &type,
                              bool add = false)
{
  if (mv.screen == nullptr || mv.win == nullptr) {
    return;
  }
  ScrArea *tabs[DRAWER_TABS_MAX];
  const int tabs_num = frame_drawer_tabs(mv.screen, tabs);
  if (add && tabs_num >= DRAWER_TABS_MAX) {
    return;
  }
  add = add && tabs_num > 0;
  ScrArea *showing = frame_drawer_area(mv.screen, nullptr);
  auto is_tab = [&](const ScrArea *area) {
    return std::find(tabs, tabs + tabs_num, area) != tabs + tabs_num;
  };
  auto show = [&](ScrArea *area) {
    frame_drawer_shelf_set(false);
    if (add) {
      frame_drawer_tab_add(mv.screen, area);
    }
    else {
      frame_drawer_area_set(area);
    }
    frame_drawer_set(true);
  };
  if (!add) {
    ScrArea *has = (showing && editor_type_of(C, mv.screen, showing) == type) ? showing : nullptr;
    for (int i = 0; i < tabs_num && has == nullptr; i++) {
      has = editor_type_of(C, mv.screen, tabs[i]) == type ? tabs[i] : nullptr;
    }
    if (has) {
      show(has);
      return;
    }
  }
  ScrArea *areas[k_other_editors_max];
  const int n = frame_other_areas(mv.screen, areas, k_other_editors_max);
  for (int i = 0; i < n; i++) {
    if (!(add && is_tab(areas[i])) && areas[i]->spacetype != SPACE_VIEW3D &&
        editor_type_of(C, mv.screen, areas[i]) == type)
    {
      show(areas[i]);
      return;
    }
  }
  /* (A new tab takes the editor of the one last closed, else one of its own is made.) */
  ScrArea *drawer = add ? frame_drawer_tab_spare(mv.screen) : showing;
  if (drawer == nullptr) {
    ScrArea *main = frame_main_area(mv.screen);
    ARegion *region = main ? BKE_area_find_region_type(main, RGN_TYPE_WINDOW) : nullptr;
    wmOperatorType *split = WM_operatortype_find("SCREEN_OT_area_split", false);
    if (main == nullptr || region == nullptr || split == nullptr) {
      return;
    }
    Vector<ScrArea *> before;
    for (ScrArea &a : mv.screen->areabase) {
      before.append(&a);
    }
    {
      door::Scope scope(C, door::Where::region_of(mv.win, main, region));
      /* -=S=- (editors, 12-15) Touch's own split: the operator is left out of Touch otherwise. */
      touch_left_out_own(true);
      frame_main_area_keep(mv.screen); /* -=S=- (usd, 12-24) */
      door::operator_call(C, split, false, {{"direction", "'HORIZONTAL'"}, {"factor", "0.25"}});
      touch_left_out_own(false);
    }
    for (ScrArea &a : mv.screen->areabase) {
      if (!before.contains(&a)) {
        drawer = &a;
      }
    }
    if (drawer == nullptr) {
      return;
    }
  }
  if (editor_type_of(C, mv.screen, drawer) != type) {
    ARegion *region = BKE_area_find_region_type(drawer, RGN_TYPE_WINDOW);
    wmOperatorType *set = WM_operatortype_find("WM_OT_context_set_enum", false);
    if (set == nullptr) {
      return;
    }
    door::Scope scope(C, door::Where::region_of(mv.win, drawer, region));
    door::operator_call(C, set, false, {{"data_path", "'area.ui_type'"}, {"value", quoted(type)}});
  }
  show(drawer);
}

/** -=S=- (interface, 12-20, the user's top priority) The 3D view's sidebar shows the Add-ons
 * list (Editors > Add-ons) instead of Blender's categories, for the session; its open and closed
 * stay Blender's (the region's flag), so N opens the sidebar as it was last shown. */
static bool g_sidebar_addons = false;
/** -=S=- (interface, 12-21, U6) The N Panel pane for a main editor other than the 3D view (whose
 * is Blender's own flag, `show_region_ui`), for the session. #g_sidebar_addons is the Add-ons
 * pane's, for every main editor. */
static bool g_npanel_other = false;

void blender::ed::sharit::view3d_sidebar_show_category(bContext *C, const std::string &category)
{
  const MainView mv = main_view(C);
  view3d_sidebar_category_set(mv.win, category);
  /* -=S=- (interface, 12-21, U6) In the N Panel, which opens (the Add-ons pane stays open). */
  queue_set(Root::View3D, "show_region_ui", 1, true);
  if (mv.area) {
    ED_area_tag_redraw(mv.area);
  }
}

static void editors_pick(bContext *C, const std::string &id)
{
  const MainView mv = main_view(C);
  if (mv.screen == nullptr || id.size() < 3) {
    return;
  }
  /* -=S=- (interface, 12-25) Another editor full screen: not under a tool that is changing data,
   * which holds on to its own editor. */
  if (id.compare(0, 2, "m:") == 0 && door::tool_is_changing_data(C)) {
    return;
  }
  if (id == "m:home") {
    frame_main_area_set(nullptr);
    return;
  }
  if (id == "m:now") {
    /* The editor already full screen: back to the workspace's own (as Blender's toggle). */
    frame_main_area_set(nullptr);
    return;
  }
  if (id[0] == 'r') {
    /* The main editor's sidebar, or another editor's asset shelf. Shown: the frame lets the
     * region through and Blender's own switch for it is on too (as View > Sidebar sets it; the
     * file keeps that, as on the desktop): the frame letting through a region Blender still hid
     * showed nothing but its reopen arrow. Hidden: the frame's switch off,
     * Blender's left as the file has it. */
    const int type = id == "r:shelf"   ? RGN_TYPE_ASSET_SHELF :
                     id == "r:toolbar" ? RGN_TYPE_TOOLS :
                                         RGN_TYPE_UI;
    ARegion *region = mv.area ? BKE_area_find_region_type(mv.area, type) : nullptr;
    if (mv.v3d == nullptr) {
      /* -=S=- (editors, 12-18) Another editor's sidebar is the native set ("r:sidebar_set"),
       * its toolbar and asset shelf are native elsewhere: never Blender's region in Touch. */
      return;
    }
    if (mv.v3d && type == RGN_TYPE_UI && region) {
      /* -=S=- (interface, 12-09) The 3D view's sidebar is the native panel: Blender's own switch
       * only, as View > Sidebar and N (the panel follows it). -=S=- (interface, 12-20) Sidebar
       * and Add-ons share it: the other's pick while it is open switches what it shows. */
      const bool open = !(region->flag & RGN_FLAG_HIDDEN);
      const bool addons = id == "r:addons";
      if (open && addons != g_sidebar_addons) {
        g_sidebar_addons = addons;
        ED_area_tag_redraw(mv.area);
        return;
      }
      g_sidebar_addons = addons;
      queue_set(Root::View3D, "show_region_ui", open ? 0 : 1, true);
      return;
    }
    const bool show = !(region && region->runtime->visible);
    frame_blender_region_set(type, show);
    if (!show || region == nullptr || !(region->flag & RGN_FLAG_HIDDEN)) {
      if (mv.area) {
        ED_area_tag_redraw(mv.area);
      }
      return;
    }
    if (mv.v3d && type == RGN_TYPE_UI) {
      queue_set(Root::View3D, "show_region_ui", 1, true);
    }
    else {
      /* Another editor (any space type): its region's own flag, as its View menu's switch
       * sets it; the frame lays the screen out again. */
      region->flag &= ~RGN_FLAG_HIDDEN;
      ED_area_tag_region_size_update(mv.area, region);
      ED_area_tag_redraw(mv.area);
    }
    return;
  }
  ScrArea *areas[k_other_editors_max];
  const int n = frame_other_areas(mv.screen, areas, k_other_editors_max);
  const int index = atoi(id.c_str() + 2);
  if (id[0] == 's') {
    frame_drawer_detent_set(index);
    frame_drawer_set(true);
    return;
  }
  if (id.compare(0, 2, "t:") == 0) {
    drawer_editor_set(C, mv, id.substr(2));
    return;
  }
  /* -=S=- (interface, 12-24, rule 37) The drawer's tabs: "a:<type>" one more, "k:<n>" the n-th
   * shows, "x:close" the showing one closes. */
  if (id.compare(0, 2, "a:") == 0) {
    drawer_editor_set(C, mv, id.substr(2), true);
    return;
  }
  if (id.compare(0, 2, "k:") == 0) {
    ScrArea *tabs[DRAWER_TABS_MAX];
    if (index >= 0 && index < frame_drawer_tabs(mv.screen, tabs)) {
      frame_drawer_area_set(tabs[index]);
      frame_drawer_set(true);
    }
    return;
  }
  if (id == "x:close") {
    frame_drawer_tab_close(mv.screen);
    return;
  }
  if (id.compare(0, 2, "v:") == 0) {
    /* -=S=- (editors, 12-24, rule 42) A mode of the drawer's editor, as Blender's own switch sets
     * it. */
    ScrArea *drawer = frame_drawer_area(mv.screen, nullptr);
    const size_t colon = id.find(':', 2);
    const std::string prop = colon == std::string::npos ? "" : id.substr(2, colon - 2);
    wmOperatorType *set = WM_operatortype_find("WM_OT_context_set_enum", false);
    if (!prop.empty() && set && mv.win && drawer) {
      /* -=S=- (editors, 12-24, A68) The tabs as they stand are the person's from here on (as at
       * a pick of another tab): the mode names this tab, and a tab that reads the same must not
       * go, nor one that was left out come. */
      frame_drawer_area_set(drawer);
      door::Scope scope(
          C, door::Where::region_of(
                 mv.win, drawer, BKE_area_find_region_type(drawer, RGN_TYPE_WINDOW)));
      door::operator_call(C,
                          set,
                          false,
                          {{"data_path", quoted("space_data." + prop)},
                           {"value", quoted(id.substr(colon + 1))}});
    }
    return;
  }
  if (id == "d:shelf") {
    /* The 3D view's asset shelf in the drawer's slot (SHARiT's own view of it). */
    frame_drawer_shelf_set(true);
    frame_drawer_set(true);
    return;
  }
  if (index < 0 || index >= n) {
    return;
  }
  if (id[0] == 'd') {
    if (areas[index]->spacetype == SPACE_VIEW3D) {
      return; /* A 3D view never goes in the drawer (full screen only). */
    }
    frame_drawer_shelf_set(false); /* An editor takes the slot back from the asset shelf. */
    frame_drawer_area_set(areas[index]);
    frame_drawer_set(true);
  }
  else if (id[0] == 'm') {
    frame_main_area_set(areas[index]);
  }
}

/** Opens one of Blender's menus (`TOPBAR_MT_file`...) or popovers (`VIEW3D_PT_overlay`). */
static void open_menu(const char *name)
{
  const std::string n = name;
  queue_operator("WM_OT_call_menu", {{"name", quoted(n)}});
}

/** The native version of a header popover (a panel set) and its height, or null: Blender's own
 * then. */
struct NativePopover {
  const char *set;
  CGFloat height;
};
static const NativePopover *native_popover_set(const std::string &name)
{
  static const std::pair<const char *, NativePopover> popovers[] = {
      {"VIEW3D_PT_slots_projectpaint", {"popover_texture_slots", 440.0}},
      {"VIEW3D_PT_mask", {"popover_texture_masking", 440.0}},
      {"VIEW3D_PT_shading", {"popover_shading", 560.0}},
      {"VIEW3D_PT_tools_meshedit_options", {"popover_mesh_options", 440.0}},
      {"VIEW3D_PT_snapping", {"popover_snapping", 600.0}},
      {"VIEW3D_PT_proportional_edit", {"popover_proportional", 300.0}},
      {"VIEW3D_PT_mesh_paint_automasking", {"popover_automasking", 560.0}},
      {"VIEW3D_PT_sculpt_snapping", {"popover_sculpt_snapping", 160.0}},
      {"VIEW3D_PT_sculpt_symmetry_for_topbar", {"popover_sculpt_symmetry", 440.0}},
      {"VIEW3D_PT_sculpt_dyntopo", {"popover_sculpt_dyntopo", 400.0}},
      {"VIEW3D_PT_sculpt_voxel_remesh", {"popover_sculpt_remesh", 360.0}},
      {"VIEW3D_PT_sculpt_options", {"popover_sculpt_options", 360.0}},
      {"VIEW3D_PT_tools_vertexpaint_symmetry_for_topbar", {"popover_vertex_symmetry", 200.0}},
      {"VIEW3D_PT_tools_weightpaint_symmetry_for_topbar", {"popover_weight_symmetry", 260.0}},
      {"VIEW3D_PT_tools_imagepaint_symmetry_for_topbar", {"popover_texture_symmetry", 160.0}},
      {"VIEW3D_PT_tools_weightpaint_options", {"popover_weight_options", 260.0}},
      {"VIEW3D_PT_tools_imagepaint_options", {"popover_texture_options", 360.0}},
      {"VIEW3D_PT_gizmo_display", {"popover_gizmos", 520.0}},
      {"VIEW3D_PT_overlay", {"popover_overlays", 560.0}},
      {"VIEW3D_PT_overlay_edit_mesh", {"popover_overlay_edit_mesh", 520.0}},
      {"VIEW3D_PT_overlay_sculpt", {"popover_overlay_sculpt", 300.0}},
      {"VIEW3D_PT_overlay_weight_paint", {"popover_overlay_weight_paint", 300.0}},
      {"VIEW3D_PT_overlay_texture_paint", {"popover_overlay_texture_paint", 200.0}},
      {"VIEW3D_PT_overlay_vertex_paint", {"popover_overlay_vertex_paint", 240.0}},
      {"VIEW3D_PT_overlay_bones", {"popover_overlay_bones", 300.0}},
      {"VIEW3D_PT_overlay_edit_curve", {"popover_overlay_edit_curve", 180.0}},
      {"VIEW3D_PT_overlay_edit_curves", {"popover_overlay_edit_curves", 140.0}},
      {"VIEW3D_PT_overlay_sculpt_curves", {"popover_overlay_sculpt_curves", 180.0}},
      {"VIEW3D_PT_overlay_grease_pencil_options", {"popover_overlay_grease_pencil", 560.0}},
      /* -=S=- (sculpt, 12-15) Grease Pencil's Layers and Materials. */
      {"TOPBAR_PT_grease_pencil_layers", {"popover_gpencil_layers", 480.0}},
      {"TOPBAR_PT_grease_pencil_materials", {"popover_gpencil_materials", 440.0}},
      /* -=S=- (sculpt, 12-15) Vertex Groups, the primitives' thickness curve, Cavity Mask. */
      {"VIEW3D_PT_slots_vertex_groups", {"popover_vertex_groups", 400.0}},
      {"TOPBAR_PT_gpencil_primitive", {"popover_gpencil_primitive", 320.0}},
      {"VIEW3D_PT_tools_imagepaint_options_cavity", {"popover_imagepaint_cavity", 360.0}},
      /* -=S=- (sculpt, 12-15) Grease Pencil's Color Attribute (Draw and Vertex Paint Mode). */
      {"TOPBAR_PT_grease_pencil_vertex_color", {"popover_gpencil_vertex_color", 560.0}},
      /* -=S=- (sculpt, 12-15) Color Attributes (Vertex Paint; Sculpt Mode with a paint brush). */
      {"VIEW3D_PT_slots_color_attributes", {"popover_color_attributes", 400.0}},
      /* -=S=- (interface, 12-25) Opened by themselves (a script, an add-on, a person's shortcut:
       * `wm.call_panel`): two parts of Shading's popover, and the Shader Editor's slots. */
      {"VIEW3D_PT_shading_lighting", {"popover_shading_lighting", 400.0}},
      {"VIEW3D_PT_shading_options", {"popover_shading_options", 440.0}},
      {"NODE_PT_material_slots", {"popover_node_material_slots", 320.0}},
  };
  for (const auto &entry : popovers) {
    if (name == entry.first) {
      return &entry.second;
    }
  }
  return nullptr;
}

/** A header popover: native in the kit's popover where SHARiT has it (from `source`), else
 * Blender's own (`wm.call_panel`). */
/** -=S=- (interface, 12-23, A8's follow-up) The popover of a button under a held finger, built
 * before the hold is recognized (#sk_prepares:popover:after:), so its first frame does not wait
 * for its panel. One at most: the next press, a lift without a hold, or its opening takes it. */
struct ReadyPopover {
  std::string name;
  UIView *content = nil;
  /** Counts the presses: a later one, or the lift, makes a build still to come void. */
  int press = 0;
};
static ReadyPopover g_ready_popover;

static UIView *ready_popover_take(const std::string &name)
{
  UIView *content = (g_ready_popover.name == name) ? g_ready_popover.content : nil;
  g_ready_popover.content = nil;
  return content;
}

/** One of Blender's own popovers with no native set of ours, as our rows: its panel read as the
 * popups' are (`popup_set_from_block`), but with no popup of Blender's to wait for. Nil when the
 * reader can't show all of it, or a row presses a button of Blender's block (its place is in the
 * popup): Blender's popup then, as before. */
static UIView *read_popover_view(const std::string &name)
{
  bContext *C = main_context();
  if (C == nullptr) {
    return nil;
  }
  std::string set_name;
  in_main_view(C, [&](const MainView &mv) {
    PanelType *pt = mv.v3d ? WM_paneltype_find(name, true) : nullptr;
    if (pt == nullptr || (pt->poll && !pt->poll(C, pt))) {
      return;
    }
    const int units = pt->ui_units_x > 0 ? pt->ui_units_x : 10;
    const ReadPanel read = layout_reader_read_popover(
        C, pt, "SHARIT_PT_popover_" + name, units * U.widget_unit);
    if (!read.whole || read.section_json.empty() ||
        read.section_json.find("\"blender_button\"") != std::string::npos)
    {
      return;
    }
    const std::string set = "{\"root\": \"scene\", \"needs\": \"\", \"sections\": ["
                            "{\"hide_header\": true, " +
                            read.section_json.substr(1) + "]}";
    set_name = "sharit_popover_" + std::to_string(std::hash<std::string>{}(set));
    panel_set_register(set_name, set);
  });
  return set_name.empty() ? nil :
                            (__bridge_transfer UIView *)panel_popover_view(set_name.c_str());
}

static void open_popover(const char *name, UIView *source = nil)
{
  const std::string n = name;
  const NativePopover *native = native_popover_set(n);
  UIView *content = ready_popover_take(n);
  if (content == nil && native) {
    content = (__bridge_transfer UIView *)panel_popover_view(native->set);
  }
  if (content && source) {
    /* (A read one is as tall as its rows, as `present_popover` has it.) */
    const CGFloat height = native ? native->height :
                                    MIN(MAX(content.frame.size.height + 24.0, 120.0), 600.0);
    [SKPopover presentContent:content
                preferredSize:CGSizeMake(340.0, height)
                     fromView:source
                    onDismiss:nil];
    return;
  }
  queue_operator("WM_OT_call_panel", {{"name", quoted(n)}, {"keep_open", "True"}});
}

namespace blender::ed::sharit::touch_layout_private {
/** #queue_set's edit, on the turn it is called on (-=S=- interface, 12-23: a pane's icon sets
 * Blender's switch in its own edit, not one more turn of the queue later). */
static void set_now(bContext *C,
                    const Root root,
                    const std::string &path,
                    const int value,
                    const bool is_bool)
{
  in_main_view(C, [&](const MainView &mv) {
    const Binding b = bind_path(mv, root, path.c_str());
    if (!b.valid()) {
      return;
    }
    if (is_bool) {
      set_bool(C, b, -1, value != 0);
    }
    else {
      set_enum(C, b, value);
    }
    finish_edit(C, b, -1);
    ED_area_tag_redraw(mv.area);
  });
}
}  // namespace blender::ed::sharit::touch_layout_private

/** Sets an enum or boolean of the 3D view's data, as its header button does. */
void blender::ed::sharit::touch_layout_private::queue_set(const Root root,
                                                          const std::string &path,
                                                          const int value,
                                                          const bool is_bool)
{
  enqueue_edit(nullptr, [root, path, value, is_bool](bContext *C) {
    set_now(C, root, path, value, is_bool);
  });
}

NSString *blender::ed::sharit::touch_layout_private::ns(const std::string &s)
{
  return [NSString stringWithUTF8String:s.c_str()] ?: @"";
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The native views
 * \{ */

/** A control bound to a property: refreshed from Blender a few times a second. */
struct BoundControl {
  __weak UIControl *control;
  Root root;
  std::string path;
  bool is_bool;
};

/** -=S=- (interface, 12-19, the master's word for 1.05) The main editor's header row: its leading
 * groups, a gap that grows, its trailing groups, in one row, as the drawer bar's
 * (`sharit_pane_bar.mm`). Where the row doesn't fit, the titled buttons fold to their icon
 * (`SHEditorHeader foldTitlesToFit:gap:`); where it doesn't fit even so, it scrolls sideways,
 * cut at its own edges: a group never lies on another (the frame group lay on the playback
 * group at every iPad width but 1376). A touch between the groups goes to the editor below. */
@interface SHHeaderScrollView : UIScrollView
@property(nonatomic, weak) SHEditorHeader *header;
@property(nonatomic) CGFloat gap;
@end

@implementation SHHeaderScrollView {
  CALayer *_cut;
}

- (void)layoutSubviews
{
  [super layoutSubviews];
  SHEditorHeader *header = self.header;
  if (header && self.bounds.size.width > 0.0) {
    [header foldTitlesToFit:self.bounds.size.width gap:self.gap];
  }
  /* Cut sideways only when it scrolls (the glass's shadow shows above and below, and at the
   * ends while it fits). */
  const bool scrolls = self.contentSize.width > self.bounds.size.width + 0.5;
  if (scrolls) {
    if (_cut == nil) {
      _cut = [CALayer layer];
      _cut.backgroundColor = UIColor.blackColor.CGColor;
    }
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    _cut.frame = CGRectInset(self.bounds, 0.0, -24.0);
    [CATransaction commit];
    if (self.layer.mask != _cut) {
      self.layer.mask = _cut;
    }
  }
  else if (self.layer.mask) {
    self.layer.mask = nil;
    if (self.contentOffset.x != 0.0) {
      self.contentOffset = CGPointZero;
    }
  }
}

- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  UIView *hit = [super hitTest:point withEvent:event];
  SHEditorHeader *header = self.header;
  if (hit == self || hit == self.subviews.firstObject ||
      (header && (hit == header.leading || hit == header.trailing)) ||
      (hit && hit.class == UIView.class && hit.superview == self.subviews.firstObject))
  {
    return nil; /* (The row, a stack or the gap: no group there.) */
  }
  return hit;
}

@end

/** Passes touches through except on its controls. */
/** The tool column's scroll view. A drag that starts on a tool button scrolls (UIKit's default
 * keeps a touch that began on a control with the control); the cut-off edges fade, so it is plain
 * that more tools are there. */
/** The tool column's rows: Classic Desktop's toolbar on the iPad, measured in style 0 (the user:
 * "the icons and the tool column should be the same size as desktop, including the icons"): UI
 * scale 2.542 at 2 px per point, rows 89 px apart and touching, icon squares 81.3 px, the column
 * 143 px wide. A row is also Apple's 44 pt minimum hit region. */
static constexpr CGFloat k_tool_row = 44.5; /* A tool's row, its button's height. */
static constexpr CGFloat k_tool_gap = 0.0;  /* Between rows (Desktop's touch). */
static constexpr CGFloat k_tool_pitch = k_tool_row + k_tool_gap;
/** Between the column's sections (Blender's toolbar's separators: the user, 11-27, "touch should
 * also separate them as separate sections like the undo is"): the gap above the undo group. */
static constexpr CGFloat k_tool_section_gap = 10.0;
/** A tool button: square, its row's height both ways, as a crop of Blender's toolbar button is
 * (the user, 11-28: "if you were to crop a button and icon on the blender stock toolbar it would
 * be square ... keep the hieth the same but reduce the width"); the icon Desktop's 40.7 pt in it. */
static constexpr CGFloat k_tool_button = k_tool_row;
/** The section glass's inset on each side (#sk_column). */
static constexpr CGFloat k_tool_glass_inset = 3.0;
/** The column: one square button and its glass's insets. */
static constexpr CGFloat k_tool_column_width = k_tool_button + 2.0 * k_tool_glass_inset;
/** Classic Desktop's toolbar measured on the iPad in style 0 (points): its icon square, its rows'
 * pitch and its width; the modes check holds the column to these. */
static constexpr CGFloat k_desktop_tool_icon = 40.7;
static constexpr CGFloat k_desktop_tool_pitch = 44.5;
static constexpr CGFloat k_desktop_tool_width = 71.5;

@interface SHToolScrollView : UIScrollView
/** One screen of tools up (-1) or down (+1), less one row so the last row seen stays in view
 * (HIG, Scroll views: page by page, a page "less an overlap unit"). */
- (void)sk_page:(int)direction animated:(BOOL)animated;
/** SHARiT (editors, 12-05): while the column folds into or unfolds from its Tools button, the
 * sections move outside the scroll's bounds: no clip and no edge fade. */
@property(nonatomic) BOOL sk_morphing;
/** -=S=- (interface, 12-09) One short glow where more tools are (in place of Apple's indicator's
 * flash): it tells a person the column scrolls. */
- (void)sk_glowPulse;
/** The view the glow sits just over (in its superview), cut away over the groups: outside the
 * column's glass container, where plain layers are drawn as they are. */
@property(nonatomic, weak) UIView *sk_glowBelow;
/** Other glass the glow is cut away over (the Tools button's, above the column). */
@property(nonatomic, weak) UIView *sk_glowAlsoCut;
@end

/** SHARiT (editors, 12-05): the Tools button and the tool column as one glass container (Apple's
 * `UIGlassContainerEffect`), so the column's glass flows out of the button and back into it.
 * Only its buttons and the column's scroll take touches: the rest of its area (the folded
 * column's room, the gaps) is the 3D view's.
 *
 * Merging only while the column folds or unfolds (12-05, on the iPad): the container draws the
 * glass inside it itself, past the column's scroll and its clip, so at rest a long column's
 * section (Edit Mode's from Extrude on) ran down behind Undo and Redo to the screen's bottom.
 * At rest it is a plain view and each section's glass is drawn in the scroll, clipped and faded
 * at its room's edge as before the fold. While merging it clips to its own bounds, the button's
 * top to the room's bottom, where every section moves. */
@interface SHToolsMerge : SKGlassContainer
@property(nonatomic) BOOL sk_merging;
@end
@implementation SHToolsMerge {
  UIVisualEffect *_merge_effect;
}
- (UIVisualEffectView *)sk_effectView
{
  UIView *v = self.contentView.superview;
  return [v isKindOfClass:UIVisualEffectView.class] ? (UIVisualEffectView *)v : nil;
}
- (void)setSk_merging:(BOOL)merging
{
  UIVisualEffectView *ev = [self sk_effectView];
  if (_merge_effect == nil) {
    _merge_effect = ev.effect; /* (The container's, from #initWithSpacing:; nil before iOS 26.) */
  }
  _sk_merging = merging;
  ev.effect = merging ? _merge_effect : nil;
  self.clipsToBounds = merging;
}
- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  UIView *hit = [super hitTest:point withEvent:event];
  for (UIView *v = hit; v != nil && v != self; v = v.superview) {
    if ([v isKindOfClass:UIControl.class] || [v isKindOfClass:UIScrollView.class]) {
      return hit;
    }
  }
  return nil;
}
@end

/** SHARiT (editors, 12-06): Sculpt Mode's Symmetry button (the butterfly), lit as Touch's
 * switches are (the accent icon of the Navigation and Overlays toggles) while any of the mesh's
 * Mirror X / Y / Z is on (the user: "if you have any of the mirrors X, Y, and Z selected, I want
 * that symmetry icon to be highlighted in blue").
 *
 * -=S=- (12-09, the user: "if I just tap it, I want it to automatically just go to X symmetry,
 * because that's what I'm doing 99% of the time with symmetry ... if you want to change that, you
 * can hold down the butterfly and then change it to Y or Z or something else"): a tap switches
 * the mesh's mirror (#symmetry_tap), a hold opens the mode's Symmetry popover (Mirror, Lock,
 * Tiling, Feather, Radial, Tile Offset, Symmetrize), as the row's other switches open their
 * options (#sk_holdOpens:options:). The button shows the tap's value at once. A tap made before
 * the app has caught up with the tap before it is dropped (#sk_settling; the user kept tapping
 * through a pause and the taps switched it back and forth). Caught up is no fixed time: Blender's
 * loop has set the mesh, gone round once more and come back to the run loop (#sk_caughtUp:), two
 * frames when nothing is slow, so a deliberate on-then-off is taken. VoiceOver hears a toggle
 * whose value names the mirrored axes. */
@interface SKToggleButton (SHSymmetryTap)
/** The kit's own tap of a toggle (`SKButton.m`): the value switched and shown, the haptic, the
 * value-changed action. */
- (void)sk_activate;
@end
@interface SHSymmetryButton : SKToggleButton
/** The mirrored axes ("X", "X, Z"), or nil for none. */
@property(nonatomic, copy, nullable) NSString *sk_axes;
/** A tap was taken and the app has not caught up with it yet: the next tap is not taken, and the
 * refresh leaves the button's value alone. */
@property(nonatomic, readonly) BOOL sk_settling;
/** Counts the taps taken: names the tap #sk_caughtUp: is about. */
@property(nonatomic, readonly) NSUInteger sk_tap;
/** The app has caught up with tap `tap` (nothing if a later tap was taken since). */
- (void)sk_caughtUp:(NSUInteger)tap;
/** The layout's refresh read the mesh for this button. (The net under #sk_caughtUp:, whose word
 * is lost when Blender's data is replaced before it comes, an undo or a file load: the third
 * refresh after a tap says it instead. Refreshes are Blender's loop's, so none comes while the
 * app is busy.) */
- (void)sk_refreshed;
@end
@implementation SHSymmetryButton {
  /** When the finger of the touch in progress came down (the system's uptime), else `DBL_MAX`. */
  NSTimeInterval _touch_began;
  /** When the app had last caught up with a tap (the system's uptime). */
  NSTimeInterval _caught_up;
  /** The refreshes since the tap the app has not caught up with. */
  int _refreshes;
}
- (instancetype)initWithFrame:(CGRect)frame
{
  if ((self = [super initWithFrame:frame])) {
    _touch_began = DBL_MAX;
  }
  return self;
}
- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  const NSTimeInterval began = touches.anyObject.timestamp;
  _touch_began = began > 0.0 ? began : DBL_MAX;
  [super touchesBegan:touches withEvent:event];
}
- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  [super touchesEnded:touches withEvent:event];
  _touch_began = DBL_MAX;
}
- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  [super touchesCancelled:touches withEvent:event];
  _touch_began = DBL_MAX;
}
- (void)sk_activate
{
  /* Not taken: the app has not caught up with the tap before, or this finger came down before
   * it had (the touch waited in the queue while the app was busy). */
  if (_sk_settling || _touch_began < _caught_up) {
    return;
  }
  _sk_settling = YES;
  _sk_tap++;
  _refreshes = 0;
  [super sk_activate]; /* The value switched and shown, the haptic, the value-changed action. */
}
- (void)sk_refreshed
{
  if (_sk_settling && ++_refreshes >= 3) {
    [self sk_caughtUp:_sk_tap];
  }
}
- (void)sk_caughtUp:(NSUInteger)tap
{
  if (tap == _sk_tap) {
    _caught_up = NSProcessInfo.processInfo.systemUptime;
    _sk_settling = NO;
  }
}
- (void)sk_updateAccessibility
{
  self.accessibilityTraits = UIAccessibilityTraitButton | UIAccessibilityTraitToggleButton |
                             (self.enabled ? 0 : UIAccessibilityTraitNotEnabled);
  self.accessibilityValue = _sk_axes.length ? [@"Mirror " stringByAppendingString:_sk_axes] :
                                              @"No mirror";
}
- (void)setSk_axes:(NSString *)axes
{
  if (axes == _sk_axes || [axes isEqualToString:_sk_axes]) {
    return;
  }
  _sk_axes = [axes copy];
  [self sk_updateAccessibility];
}
@end

/** SHARiT (editors, 12-07): the tool in use lit as a solid accent key with a glowing edge (the
 * user, comparing with their Joy-Con status app: "It's like solid blue, but then if you look on
 * the edges, it's glowing, like around the perimeter ... Instead of the faded blue gradient we
 * have now, I want this solid look with a glowing perimeter around it to really make it pop").
 * As the app's pressed button (`JoyConDiagram.swift`, PadButton): the shape filled with the
 * accent, a 1 pt accent edge, and the accent's light around it (its shadow, 0.6 opacity at a
 * 5 pt radius on its buttons; here 0.8 at 6 pt, for our larger 44 pt keys under glass). The key
 * is inset 3 pt in the button, so the glow fades in the 6 pt to the section glass's edge (3 pt
 * inside the button, the glass's own 3 pt inset) instead of being cut by it. Under Reduce
 * Transparency or Increase Contrast: the solid accent alone, no glow (#tool_lit). */
@interface SHToolGlow : UIView
@end
@implementation SHToolGlow {
  CALayer *_key;
  /* -=S=- (12-09, the user: "copy the exact code, whatever is highlighting that object"): on the
   * dark interface the key is the lit menu row's glass (#SKMakeHighlightGlass); the solid key
   * with its glow stays over a light canvas (the orange the user picked, 12-08). */
  SKGlassView *_glass;
}
/** The key's inset in the button, its glow's radius and strength. */
static constexpr CGFloat k_glow_inset = 3.0;
static constexpr CGFloat k_glow_radius = 6.0;
static constexpr float k_glow_opacity = 0.8f;
- (instancetype)initWithFrame:(CGRect)frame
{
  if (!(self = [super initWithFrame:frame])) {
    return nil;
  }
  self.userInteractionEnabled = NO;
  self.clipsToBounds = NO;
  self.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  _key = [CALayer layer];
  _key.cornerRadius = 8.0;
  _key.cornerCurve = kCACornerCurveContinuous;
  _key.borderWidth = 1.0;
  [self sk_colorKey];
  /* -=S=- (12-08): the accent follows a light canvas (the orange): a layer's colour is fixed
   * when set, so set again. */
  [self registerForTraitChanges:@[ SKLightCanvasTrait.class ] withAction:@selector(sk_colorKey)];
  _key.shadowOpacity = k_glow_opacity;
  _key.shadowRadius = k_glow_radius;
  _key.shadowOffset = CGSizeZero;
  [self.layer addSublayer:_key];
  _glass = SKMakeHighlightGlass();
  _glass.frame = CGRectInset(self.bounds, k_glow_inset, k_glow_inset);
  _glass.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  [self addSubview:_glass];
  [self sk_colorKey];
  return self;
}
- (void)sk_colorKey
{
  UITraitCollection *traits = self.traitCollection;
  const CGColorRef accent = [SKTheme.accentFill resolvedColorWithTraitCollection:traits].CGColor;
  _key.backgroundColor = accent;
  _key.borderColor = accent;
  _key.shadowColor = accent;
  /* (On the dark interface the key's faint blue lies under the glass, so the glass shows the blue
   * inside the column's own glass too, where a nested glass loses its tint.) */
  /* (Over a light canvas too, the user 12-09: the 2D view lit as modeling, on its dark glass.) */
  _key.shadowOpacity = 0.0f;
  _key.borderWidth = 0.0;
  _glass.hidden = NO;
}
- (void)layoutSubviews
{
  [super layoutSubviews];
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  _key.frame = CGRectInset(self.bounds, k_glow_inset, k_glow_inset);
  _key.shadowPath = [UIBezierPath bezierPathWithRoundedRect:_key.bounds cornerRadius:8.0].CGPath;
  [CATransaction commit];
}
@end

static constexpr NSInteger k_tool_glow_tag = 0x5106;

/** The tool in use lit (#SHToolGlow, its icon white) or not (its own colours), faded in 0.2 s
 * (none under Reduce Motion). */
static void tool_lit(SKButton *b, const bool on)
{
  const bool solid = UIAccessibilityIsReduceTransparencyEnabled() ||
                     UIAccessibilityDarkerSystemColorsEnabled();
  b.layer.cornerRadius = 10.0;
  b.layer.cornerCurve = kCACornerCurveContinuous;
  b.backgroundColor = (on && solid) ? [SKTheme.highlight colorWithAlphaComponent:0.35] :
                                      UIColor.clearColor;
  b.iconTemplate = on;
  /* (On the accent: its content colour, dark on the orange over a light canvas.) */
  b.iconColor = on ? SKTheme.accentContent : nil;
  UIView *glow = [b viewWithTag:k_tool_glow_tag];
  if (on && !solid && glow == nil) {
    glow = [[SHToolGlow alloc] initWithFrame:b.bounds];
    glow.tag = k_tool_glow_tag;
    glow.alpha = 0.0;
    [b insertSubview:glow atIndex:0];
  }
  const CGFloat alpha = (on && !solid) ? 1.0 : 0.0;
  if (glow && glow.alpha != alpha) {
    if (SKTheme.reduceMotion || b.window == nil) {
      glow.alpha = alpha;
    }
    else {
      [UIView animateWithDuration:0.2
                            delay:0.0
                          options:UIViewAnimationOptionBeginFromCurrentState |
                                  UIViewAnimationOptionAllowUserInteraction
                       animations:^{
                         glow.alpha = alpha;
                       }
                       completion:nil];
    }
  }
}

/** -=S=- (editors, 12-11) The same light for another tool control (the drawer Image Editor's
 * column, `sharit_image_tools.mm`): one look for the tool in use everywhere. */
void blender::ed::sharit::tool_button_lit(void *button, const bool on)
{
  tool_lit((__bridge SKButton *)button, on);
}

/** SHARiT (editors, 12-06): the Tools button. A tap folds or unfolds the tool column (its action;
 * it never switches itself); its toolbox is white, and while the column is open the accent glow
 * of the tool in use shines behind it (#tool_lit; the user, 12-06). VoiceOver hears a button, "Tools", with the value "expanded"
 * or "collapsed" set by the layout. */
@interface SHToolsButton : SKToggleButton
@end
@implementation SHToolsButton
- (void)sk_activate
{
  [self sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
}
- (UIColor *)sk_contentColor
{
  /* (12-06, the user: "leave it white, but let's have the blue glow behind it when we extend out
   * the toolbar palette"; -=S=- 12-09, the user: "anywhere there's blue and white ... I want it
   * to be that yellow": open, the lit glass behind it and its toolbox in the lit row's yellow.) */
  return self.value ? SKTheme.accentContent : SKTheme.labelPrimary;
}
- (void)sk_updateAccessibility
{
  self.accessibilityTraits = UIAccessibilityTraitButton |
                             (self.enabled ? 0 : UIAccessibilityTraitNotEnabled);
}
@end

/** A column longer than its room shows that it scrolls the way Apple's scroll views do (HIG,
 * Scroll views: "displaying partial content at the edge of a view indicates that there's more
 * content in that direction"): it ends half way through a row, and the system scroll indicator
 * flashes when the mode's column first needs scrolling. The half row dissolves over the last
 * 16 pt of a cut edge (11-29: on a hard line right above Undo it read as a broken button, twice
 * taken for a fault): at the bottom while rows are hidden below, at the top while rows are hidden
 * above, at neither when everything fits or the column is at that end. No chevrons. */
/** -=S=- (interface, 12-09, the user: no scroll bar on the tool column, "like there's a light
 * behind it where I'm scrolling, like a faint highlight that's this color, kind of orange ...
 * a little blurry"): while a finger scrolls the column and through its deceleration, a soft light
 * spills from behind the rims of the glass groups near the finger, falling off with distance;
 * drawn only outside the groups (cut away over the glass: never over it or its icons). The lit
 * row's content colour (its yellow), over a light canvas too (the user 12-09: the 2D view as
 * modeling). In 0.15 s, out 0.3 s after the scroll ends; Reduce Motion: a fade where the scroll
 * began, no travelling; Increase Contrast: a step stronger. A pre-blurred image per group (no
 * live blur); no touches. Its look is the four constants below: a change is one line. */
@interface SHToolScrollGlow : UIView
@end
@implementation SHToolScrollGlow
@end

/* The glow's look (the user tunes these on the iPad). */
static constexpr float k_glow_strength = 0.55f;          /* (The light's alpha at the finger.) */
static constexpr float k_glow_strength_contrast = 0.8f;  /* (With Increase Contrast.) */
static constexpr CGFloat k_glow_reach = 150.0;  /* (Spread along the column: gone this far.) */
static constexpr CGFloat k_glow_blur = 10.0;    /* (Spread out from a rim; "a little blurry".) */

@implementation SHToolScrollView {
  CAGradientLayer *_fade;
  SHToolScrollGlow *_glow;
  CAShapeLayer *_glow_mask;
  NSMutableArray<CALayer *> *_glow_rims;
  CGFloat _glow_y;  /* (The finger's place along the column, in the glow's own points.) */
  BOOL _glow_on;
  BOOL _glow_pulse;
}

/** The glow around one rounded rect, blurred, in `color`: drawn once per colour, stretched over
 * each group (its middle is one point that stretches; a pre-blurred image, no live blur). */
static UIImage *tool_glow_image(UIColor *color)
{
  static UIImage *image = nil;
  static UIColor *made_for = nil;
  if (image && [made_for isEqual:color]) {
    return image;
  }
  const CGFloat r = SKSectionCornerRadius, blur = k_glow_blur, pad = blur * 2.0;
  const CGFloat side = (pad + r) * 2.0 + 1.0;
  UIGraphicsImageRendererFormat *format = [UIGraphicsImageRendererFormat preferredFormat];
  format.opaque = NO;
  UIGraphicsImageRenderer *renderer =
      [[UIGraphicsImageRenderer alloc] initWithSize:CGSizeMake(side, side) format:format];
  image = [renderer imageWithActions:^(UIGraphicsImageRendererContext *ctx) {
    CGContextRef c = ctx.CGContext;
    const CGRect shape = CGRectInset(CGRectMake(0, 0, side, side), pad, pad);
    /* (The shape with its blurred light around it; the group's own inside is cut away by the
     * glow's mask, so only the light past the rim shows.) */
    CGContextSetShadowWithColor(c, CGSizeZero, blur, color.CGColor);
    [color setFill];
    [[UIBezierPath bezierPathWithRoundedRect:shape cornerRadius:r] fill];
  }];
  made_for = color;
  return image;
}

static UIColor *tool_glow_color(UITraitCollection *traits)
{
  /* (Over a light canvas the same, the user 12-09: the 2D view as modeling.) */
  return [SKTheme.menuHighlightContent resolvedColorWithTraitCollection:traits];
}

- (void)sk_ensureGlow
{
  UIView *below = _sk_glowBelow;
  UIView *host = below.superview;
  if (host == nil) {
    return;
  }
  if (_glow == nil) {
    _glow = [[SHToolScrollGlow alloc] initWithFrame:CGRectZero];
    _glow.userInteractionEnabled = NO;
    _glow.accessibilityIdentifier = @"tools.scroll.glow";
    _glow.isAccessibilityElement = NO;
    _glow.alpha = 0.0;
    _glow.hidden = YES;
    _glow_mask = [CAShapeLayer layer];
    _glow_mask.fillRule = kCAFillRuleEvenOdd;
    _glow.layer.mask = _glow_mask;
    _glow_rims = [NSMutableArray array];
  }
  if (_glow.superview != host) {
    /* (Above the column, cut away over every group: the glass under it would blur light that
     * lay behind it into its whole face; over it, the light shows past the rims only.) */
    [host insertSubview:_glow aboveSubview:below];
  }
  /* (Over the column and past it on every side, so the light that spills out of a rim is inside
   * it.) */
  const CGRect around = CGRectInset([self convertRect:self.bounds toView:host], -40.0, -40.0);
  if (!CGRectEqualToRect(_glow.frame, around)) {
    _glow.frame = around;
  }
}

/** The rims' places and strengths now: each group (a section of the column) as seen in the
 * scroll's bounds, lit by its distance from `_glow_y`. */
- (void)sk_placeGlow
{
  [self sk_ensureGlow];
  UIView *column = self.subviews.firstObject;
  if (_glow == nil || ![column isKindOfClass:UIStackView.class]) {
    return;
  }
  NSArray<UIView *> *groups = ((UIStackView *)column).arrangedSubviews;
  UIImage *image = tool_glow_image(tool_glow_color(self.traitCollection));
  const CGFloat pad = k_glow_blur * 2.0;
  const CGFloat side = image.size.width;
  const float strength = SKTheme.increaseContrast ? k_glow_strength_contrast : k_glow_strength;
  const CGRect seen = [self convertRect:self.bounds toView:_glow];
  UIBezierPath *holes = [UIBezierPath bezierPathWithRect:_glow.bounds];
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  while (_glow_rims.count < groups.count) {
    CALayer *rim = [CALayer layer];
    [_glow.layer addSublayer:rim];
    [_glow_rims addObject:rim];
  }
  for (NSUInteger i = 0; i < _glow_rims.count; i++) {
    CALayer *rim = _glow_rims[i];
    UIView *g = i < groups.count ? groups[i] : nil;
    const CGRect r = g ? [g convertRect:g.bounds toView:_glow] : CGRectNull;
    if (g == nil || g.hidden || !CGRectIntersectsRect(r, seen)) {
      rim.opacity = 0.0f;
      continue;
    }
    /* (The sections' one radius, #SKGlassShapeSection, as the image's own corners.) */
    const CGFloat radius = MIN(SKSectionCornerRadius, MIN(r.size.width, r.size.height) * 0.5);
    const CGFloat d = MAX(0.0, MAX(CGRectGetMinY(r) - _glow_y, _glow_y - CGRectGetMaxY(r)));
    const CGFloat weight = MAX(0.0, 1.0 - d / k_glow_reach);
    rim.contents = (id)image.CGImage;
    rim.contentsScale = image.scale;
    const CGFloat mid = (side * 0.5) / side;
    rim.contentsCenter = CGRectMake(mid - 0.5 / side, mid - 0.5 / side, 1.0 / side, 1.0 / side);
    rim.frame = CGRectInset(CGRectIntersection(r, seen), -pad, -pad); /* (What shows of it.) */
    rim.opacity = strength * float(weight * weight);
    [holes appendPath:[UIBezierPath bezierPathWithRoundedRect:CGRectIntersection(r, seen)
                                                  cornerRadius:radius]];
  }
  if (UIView *also = _sk_glowAlsoCut; also && !also.hidden && also.window) {
    const CGRect a = [also convertRect:also.bounds toView:_glow];
    [holes appendPath:[UIBezierPath bezierPathWithRoundedRect:a
                                                  cornerRadius:MIN(SKSectionCornerRadius,
                                                                   MIN(a.size.width, a.size.height) * 0.5)]];
  }
  _glow_mask.frame = _glow.bounds;
  _glow_mask.path = holes.CGPath;
  [CATransaction commit];
}

- (void)sk_glowShow:(BOOL)show
{
  if (show == _glow_on) {
    return;
  }
  _glow_on = show;
  [self sk_ensureGlow];
  if (show) {
    _glow.hidden = NO;
  }
  SHToolScrollGlow *glow = _glow;
  __weak SHToolScrollView *weak_self = self;
  [UIView animateWithDuration:show ? 0.15 : 0.3
                        delay:0.0
                      options:UIViewAnimationOptionBeginFromCurrentState |
                              UIViewAnimationOptionAllowUserInteraction
                   animations:^{ glow.alpha = show ? 1.0 : 0.0; }
                   completion:^(BOOL) {
                     SHToolScrollView *me = weak_self;
                     if (me && !me->_glow_on) {
                       glow.hidden = YES;
                     }
                   }];
}

/** Still scrolling? Else the glow goes (checked a little after the last step of a scroll). */
- (void)sk_glowSettle
{
  if (self.tracking || self.dragging || self.decelerating) {
    [self performSelector:@selector(sk_glowSettle) withObject:nil afterDelay:0.1];
    return;
  }
  _glow_pulse = NO;
  [self sk_glowShow:NO];
}

/** A scroll's step: the glow follows the finger (or stays where the scroll began, with Reduce
 * Motion) and shows while the column moves. */
- (void)sk_glowStep
{
  const BOOL moving = self.tracking || self.dragging || self.decelerating;
  if (!moving && !_glow_pulse) {
    if (_glow_on) {
      [self sk_placeGlow];
    }
    return;
  }
  [self sk_ensureGlow];
  if (moving && (self.tracking || self.dragging) && !(UIAccessibilityIsReduceMotionEnabled() && _glow_on)) {
    _glow_y = [self.panGestureRecognizer locationInView:_glow].y;
  }
  [self sk_placeGlow];
  [self sk_glowShow:YES];
  [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(sk_glowSettle) object:nil];
  [self performSelector:@selector(sk_glowSettle) withObject:nil afterDelay:0.12];
}

- (void)sk_glowPulse
{
  [self sk_ensureGlow];
  if (_glow == nil || self.contentSize.height <= self.bounds.size.height + 0.5) {
    return;
  }
  /* (At the edge where more tools are.) */
  const BOOL below = self.contentOffset.y < self.contentSize.height - self.bounds.size.height - 0.5;
  const CGRect seen = [self convertRect:self.bounds toView:_glow];
  _glow_y = below ? CGRectGetMaxY(seen) : CGRectGetMinY(seen);
  _glow_pulse = YES;
  [self sk_placeGlow];
  [self sk_glowShow:YES];
  [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(sk_glowSettle) object:nil];
  [self performSelector:@selector(sk_glowSettle) withObject:nil afterDelay:0.6];
}

static constexpr CGFloat k_tool_fade = 16.0;

- (void)layoutSubviews
{
  [super layoutSubviews];
  /* (A scroll moves the bounds, so this runs at every step of one.) */
  [self sk_glowStep];
  const CGRect b = self.bounds;
  const CGFloat more = self.contentSize.height - b.size.height;
  const BOOL above = self.contentOffset.y > 0.5;
  const BOOL below = self.contentOffset.y < more - 0.5;
  /* (Said as the view's value too: it is how a test knows which edge fades.) */
  NSString *said = (above && below) ? @"More tools above and below" :
                   above            ? @"More tools above" :
                   below            ? @"More tools below" :
                                      nil;
  if (said != self.accessibilityValue && ![said isEqualToString:self.accessibilityValue]) {
    self.accessibilityValue = said;
  }
  if ((!above && !below) || b.size.height < 2.0 * k_tool_fade || _sk_morphing) {
    if (self.layer.mask != nil) {
      self.layer.mask = nil;
    }
    return;
  }
  if (_fade == nil) {
    _fade = [CAGradientLayer layer];
  }
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  const CGFloat part = k_tool_fade / b.size.height;
  id clear = (id)UIColor.clearColor.CGColor, solid = (id)UIColor.blackColor.CGColor;
  _fade.colors = @[ above ? clear : solid, solid, solid, below ? clear : solid ];
  _fade.locations = @[ @0.0, @(part), @(1.0 - part), @1.0 ];
  _fade.frame = b; /* (In the scrolled content's coordinates: it stays over what shows.) */
  if (self.layer.mask != _fade) {
    self.layer.mask = _fade;
  }
  [CATransaction commit];
}

- (BOOL)touchesShouldCancelInContentView:(UIView *)view
{
  /* A finger that moves past the scroll's own few points becomes a scroll and the button's touch
   * is cancelled: no tool is picked and its hold (which needs the finger still) doesn't fire. A
   * tap, or a finger held still, stays the button's. */
  return YES;
}

- (void)sk_page:(int)direction animated:(BOOL)animated
{
  const CGFloat h = self.bounds.size.height;
  const CGFloat step = MAX(h - k_tool_pitch, k_tool_pitch);
  const CGFloat end = MAX(0.0, self.contentSize.height - h);
  const CGFloat y = MIN(end, MAX(0.0, self.contentOffset.y + direction * step));
  [self setContentOffset:CGPointMake(0.0, y) animated:animated];
}

@end

/* -=S=- (sculpt, 12-23, UX rule 31) See `sharit_dock_edge.hh`. */
@implementation SHEdgeGlow {
  CALayer *_rim;
}

- (instancetype)initWithFrame:(CGRect)frame
{
  self = [super initWithFrame:frame];
  if (self) {
    self.userInteractionEnabled = NO;
    self.isAccessibilityElement = NO;
    self.accessibilityIdentifier = @"edge.glow";
    self.clipsToBounds = YES; /* (The area's own side is cut away: only the light past it.) */
    self.alpha = 0.0;
    self.hidden = YES;
    _rim = [CALayer layer];
    [self.layer addSublayer:_rim];
  }
  return self;
}

- (void)setRim:(CGRect)rim side:(CGRectEdge)side
{
  if (CGRectIsNull(rim) || CGRectIsEmpty(rim)) {
    return;
  }
  const CGFloat pad = k_glow_blur * 2.0;
  CGRect strip = rim;
  switch (side) {
    case CGRectMinXEdge:
      strip = CGRectMake(CGRectGetMinX(rim) - pad, rim.origin.y, pad, rim.size.height);
      break;
    case CGRectMaxXEdge:
      strip = CGRectMake(CGRectGetMaxX(rim), rim.origin.y, pad, rim.size.height);
      break;
    case CGRectMinYEdge:
      strip = CGRectMake(rim.origin.x, CGRectGetMinY(rim) - pad, rim.size.width, pad);
      break;
    case CGRectMaxYEdge:
      strip = CGRectMake(rim.origin.x, CGRectGetMaxY(rim), rim.size.width, pad);
      break;
  }
  UIImage *image = tool_glow_image(tool_glow_color(self.traitCollection));
  const CGFloat size = image.size.width;
  [UIView performWithoutAnimation:^{
    self.frame = strip;
  }];
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  _rim.contents = (id)image.CGImage;
  _rim.contentsScale = image.scale;
  _rim.contentsCenter = CGRectMake(0.5 - 0.5 / size, 0.5 - 0.5 / size, 1.0 / size, 1.0 / size);
  _rim.frame = CGRectInset(CGRectOffset(rim, -strip.origin.x, -strip.origin.y), -pad, -pad);
  /* (`strong`: -=S=- (editors, 12-24, rule 39)) */
  _rim.opacity = _strong                  ? 1.0f :
                 SKTheme.increaseContrast ? k_glow_strength_contrast :
                                            k_glow_strength;
  /* Glass beside the edge (Properties' tabs) would blur light that lay behind it into its whole
   * face: over it, and cut away there, as the tool column's light. */
  UIView *glass = _cutOver;
  if (glass && !glass.hidden && glass.superview == self.superview &&
      CGRectIntersectsRect(glass.frame, strip))
  {
    NSArray<UIView *> *views = self.superview.subviews;
    if ([views indexOfObjectIdenticalTo:self] < [views indexOfObjectIdenticalTo:glass]) {
      [self.superview insertSubview:self aboveSubview:glass];
    }
    CAShapeLayer *mask = (CAShapeLayer *)self.layer.mask ?: [CAShapeLayer layer];
    mask.fillRule = kCAFillRuleEvenOdd;
    mask.frame = self.bounds;
    UIBezierPath *path = [UIBezierPath bezierPathWithRect:self.bounds];
    const CGRect hole = CGRectOffset(glass.frame, -strip.origin.x, -strip.origin.y);
    [path appendPath:[UIBezierPath bezierPathWithRoundedRect:hole
                                                cornerRadius:MIN(14.0, hole.size.width * 0.5)]];
    mask.path = path.CGPath;
    self.layer.mask = mask;
  }
  else if (self.layer.mask != nil) {
    self.layer.mask = nil;
  }
  [CATransaction commit];
}

- (void)setLit:(BOOL)lit
{
  if (lit == _lit) {
    return;
  }
  _lit = lit;
  if (lit) {
    self.hidden = NO;
  }
  [UIView animateWithDuration:lit ? 0.15 : 0.3
      delay:0.0
      options:UIViewAnimationOptionBeginFromCurrentState |
              UIViewAnimationOptionAllowUserInteraction
      animations:^{ self.alpha = lit ? 1.0 : 0.0; }
      completion:^(BOOL) {
        if (!self->_lit) {
          self.hidden = YES;
        }
      }];
}
@end

/** -=S=- (sculpt, 12-21, UX U6; the user's rule of 12-20: Apple's minimums everywhere) The right
 * toolbar's strip: its icons are drawn 38 pt with a 6 pt gap, so each has a 44 pt cell of its own;
 * the touch on a cell goes to its icon however small the icon is drawn (a short icon keeps a
 * 44 pt cell that reaches further down). #SHTouchLayoutView asks it first. */
@interface SHStripStack : UIStackView
/** The visible icon whose 44 x 44 pt cell holds `point` (in the stack's coordinates), or nil. */
- (nullable UIView *)sk_itemAt:(CGPoint)point;
@end
@implementation SHStripStack
- (UIView *)sk_itemAt:(CGPoint)point
{
  static const CGFloat cell = 44.0;
  CGFloat next_top = -CGFLOAT_MAX;
  for (UIView *v in self.arrangedSubviews) {
    if (v.hidden || v.alpha < 0.01 || !v.userInteractionEnabled) {
      continue;
    }
    const CGRect f = v.frame;
    /* The cell: the icon's frame grown to 44 pt both ways around its middle, but never into the
     * cell above it (a short icon's cell then reaches further down). */
    CGFloat top = MAX(CGRectGetMidY(f) - cell / 2.0, next_top);
    const CGFloat bottom = MAX(top + cell, CGRectGetMaxY(f));
    const CGFloat left = MIN(CGRectGetMidX(f) - cell / 2.0, CGRectGetMinX(f));
    const CGFloat right = MAX(CGRectGetMidX(f) + cell / 2.0, CGRectGetMaxX(f));
    next_top = bottom;
    if (point.y >= top && point.y < bottom && point.x >= left && point.x < right) {
      return v;
    }
  }
  return nil;
}
@end

/** -=S=- (sculpt, 12-21, UX U6) The Drawer's icon, drawn: a cabinet with two drawers, each with a
 * handle, in the Properties icon's proportions (the user, 12-21: variant B; the `cabinet` symbol
 * has doors). A template, named "SHARIT_DRAWER" for #SKIcons (#strip_drawer_icon_install). */
static UIImage *strip_drawer_glyph(CGFloat size)
{
  /* The user (12-21): "The proportion should be exactly like the properties icon ... split down
   * the middle ... and then just have the 2 lines for the handles"; of the two drawings shown,
   * "Variant B. Let's do that.": one outline of the Properties icon's outer size (as drawn in the
   * strip, measured on the bench's picture: 16 x 16 pt in an 18 pt icon) with 3 pt corners, one
   * line across its middle, and a short round-ended handle a third of its width in each half.
   * Its 1.25 pt line is the Properties icon's. Taken in units of the icon's size. */
  const CGFloat u = size / 18.0;
  const CGFloat line = 1.25 * u;
  const CGFloat w = 16.0 * u, h = 16.0 * u;
  UIGraphicsImageRenderer *r = [[UIGraphicsImageRenderer alloc]
      initWithSize:CGSizeMake(size, size)];
  UIImage *image = [r imageWithActions:^(UIGraphicsImageRendererContext *) {
    [UIColor.blackColor setStroke];
    const CGRect box = CGRectInset(CGRectMake((size - w) / 2.0, (size - h) / 2.0, w, h),
                                   line / 2.0, line / 2.0);
    UIBezierPath *shapes = [UIBezierPath bezierPathWithRoundedRect:box cornerRadius:3.0 * u];
    [shapes moveToPoint:CGPointMake(CGRectGetMinX(box), CGRectGetMidY(box))];
    [shapes addLineToPoint:CGPointMake(CGRectGetMaxX(box), CGRectGetMidY(box))];
    shapes.lineWidth = line;
    [shapes stroke];
    UIBezierPath *handles = [UIBezierPath bezierPath];
    handles.lineWidth = line;
    handles.lineCapStyle = kCGLineCapRound;
    const CGFloat half = w / 6.0;
    for (const CGFloat f : {0.25, 0.75}) {
      const CGFloat y = CGRectGetMinY(box) + box.size.height * f;
      [handles moveToPoint:CGPointMake(size / 2.0 - half, y)];
      [handles addLineToPoint:CGPointMake(size / 2.0 + half, y)];
    }
    [handles stroke];
  }];
  return [image imageWithRenderingMode:UIImageRenderingModeAlwaysTemplate];
}

/** Puts "SHARIT_DRAWER" in front of the app's icon provider (Blender's icons): every other name
 * goes to it unchanged. Again whenever the provider was replaced; nothing without one. */
static SKIconProvider g_strip_base_provider = nil;
static SKIconProvider g_strip_provider = nil;
static bool strip_drawer_icon_install()
{
  SKIconProvider now = SKIcons.provider;
  if (now == nil) {
    return false;
  }
  if (now == g_strip_provider) {
    return true;
  }
  g_strip_base_provider = now;
  g_strip_provider = [^UIImage *(NSString *name, CGFloat point_size) {
    if ([name isEqualToString:@"SHARIT_DRAWER"]) {
      return strip_drawer_glyph(point_size);
    }
    return g_strip_base_provider ? g_strip_base_provider(name, point_size) : nil;
  } copy];
  SKIcons.provider = g_strip_provider;
  g_strip_provider = SKIcons.provider;
  return true;
}

/** The strip the window's touches look at first (one window of Touch has one). */
static __weak SHStripStack *g_strip = nil;

/* (`SHTouchLayoutView`'s interface: `sharit_touch_layout_private.hh`.) */
@implementation SHTouchLayoutView
- (void)didAddSubview:(UIView *)subview
{
  [super didAddSubview:subview];
  if (_front && subview != _front && _front.superview == self) {
    [self bringSubviewToFront:_front];
  }
}
- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  /* The puck's resize: while its centre is held still, a second finger anywhere is the puck's
   * (the user: "a second finger to drag outward ... to enlarge it"). */
  if ([_front isKindOfClass:SKPuck.class] && ((SKPuck *)_front).capturesTouches) {
    return _front;
  }
  UIView *hit = [super hitTest:point withEvent:event];
  /* -=S=- (sculpt, 12-21) The right toolbar's 44 pt cells, around and under its icons: they win
   * over Blender's canvas and the toolbar's own glass, never over another native view. */
  SHStripStack *strip = g_strip;
  UIView *glass = strip.superview;
  for (; glass && ![glass isKindOfClass:SKGlassView.class]; glass = glass.superview) {
  }
  const bool canvas_or_strip = hit == nil || hit == self || (glass && [hit isDescendantOfView:glass]);
  if (strip && canvas_or_strip && strip.window == self.window && glass && !glass.hidden &&
      glass.alpha > 0.01)
  {
    const CGPoint p = [self convertPoint:point toView:strip];
    if (UIView *item = [strip sk_itemAt:p]) {
      const CGPoint q = [strip convertPoint:p toView:item];
      const CGPoint inside = CGPointMake(MIN(MAX(q.x, 0.0), item.bounds.size.width - 0.5),
                                         MIN(MAX(q.y, 0.0), item.bounds.size.height - 0.5));
      return [item hitTest:inside withEvent:event] ?: item;
    }
  }
  return (hit == self) ? nil : hit;
}
@end

/** The top row's gradient (black fading to clear, no glass). */
@interface SHTopRowView : UIView
@end
@implementation SHTopRowView
+ (Class)layerClass
{
  return CAGradientLayer.class;
}
- (instancetype)initWithFrame:(CGRect)frame
{
  if ((self = [super initWithFrame:frame])) {
    CAGradientLayer *g = (CAGradientLayer *)self.layer;
    g.colors = @[ (id)[UIColor colorWithWhite:0 alpha:0.85].CGColor, (id)UIColor.clearColor.CGColor ];
  }
  return self;
}
- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  UIView *hit = [super hitTest:point withEvent:event];
  return (hit == self) ? nil : hit;
}
@end

/** Watches every touch on Blender's window, never claiming one: a puck key latched for "the next
 * touch" lets go once a touch on Blender's own view (not a native control) has ended. */
@interface SHTouchEndObserver : UIGestureRecognizer
@end
@implementation SHTouchEndObserver
- (instancetype)init
{
  if ((self = [super initWithTarget:nil action:nil])) {
    self.cancelsTouchesInView = NO;
    self.delaysTouchesBegan = NO;
    self.delaysTouchesEnded = NO;
  }
  return self;
}
- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  if (SKModifiers.shared.latched) {
    /* After GHOST has sent the touch's release with the keys still down. */
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC / 20), dispatch_get_main_queue(), ^{
      [SKModifiers.shared consumeLatched];
    });
  }
  self.state = UIGestureRecognizerStateFailed;
}
- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  self.state = UIGestureRecognizerStateFailed;
}
- (BOOL)canPreventGestureRecognizer:(UIGestureRecognizer *)other
{
  return NO;
}
@end

/** Properties' scene tabs over the dock's Properties: an Apple-style strip of capsules, each a
 * Blender icon and its short name (fingers get no tooltips), the current one filled; it scrolls
 * sideways when they don't all fit. */
@interface SHSceneStrip : UIView
@property(nonatomic, copy) NSArray<SKEnumItem *> *items;
@property(nonatomic) NSInteger selectedIndex;
@property(nonatomic, copy) void (^onPick)(NSInteger index);
@end

@implementation SHSceneStrip {
  SKGlassView *_glass;
  UIScrollView *_scroll;
  UIStackView *_stack;
  NSMutableArray<UIButton *> *_buttons;
}

- (instancetype)initWithFrame:(CGRect)frame
{
  self = [super initWithFrame:frame];
  _selectedIndex = -1;
  _glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleClear shape:SKGlassShapeCapsule];
  _glass.frame = self.bounds;
  _glass.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  [self addSubview:_glass];
  _scroll = [[UIScrollView alloc] initWithFrame:self.bounds];
  _scroll.showsVerticalScrollIndicator = NO; /* -=S=- (sculpt, 12-24) Rule 35. */
  _scroll.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  _scroll.showsHorizontalScrollIndicator = NO;
  _scroll.alwaysBounceHorizontal = NO;
  [_glass.contentView addSubview:_scroll];
  _stack = [[UIStackView alloc] init];
  _stack.axis = UILayoutConstraintAxisHorizontal;
  _stack.spacing = 2.0;
  _stack.translatesAutoresizingMaskIntoConstraints = NO;
  [_scroll addSubview:_stack];
  [NSLayoutConstraint activateConstraints:@[
    [_stack.leadingAnchor constraintEqualToAnchor:_scroll.contentLayoutGuide.leadingAnchor
                                         constant:2.0],
    [_stack.trailingAnchor constraintEqualToAnchor:_scroll.contentLayoutGuide.trailingAnchor
                                          constant:-2.0],
    [_stack.topAnchor constraintEqualToAnchor:_scroll.contentLayoutGuide.topAnchor],
    [_stack.bottomAnchor constraintEqualToAnchor:_scroll.contentLayoutGuide.bottomAnchor],
    [_stack.heightAnchor constraintEqualToAnchor:_scroll.frameLayoutGuide.heightAnchor],
  ]];
  _buttons = [NSMutableArray array];
  return self;
}

- (void)setItems:(NSArray<SKEnumItem *> *)items
{
  _items = [items copy];
  for (UIButton *b in _buttons) {
    [b removeFromSuperview];
  }
  [_buttons removeAllObjects];
  __weak SHSceneStrip *weak_self = self;
  for (NSUInteger i = 0; i < items.count; i++) {
    SKEnumItem *item = items[i];
    UIButtonConfiguration *config = [UIButtonConfiguration plainButtonConfiguration];
    config.title = item.name;
    config.image = [SKIcons icon:item.icon size:16.0];
    config.imagePadding = 5.0;
    config.cornerStyle = UIButtonConfigurationCornerStyleCapsule;
    config.contentInsets = NSDirectionalEdgeInsetsMake(0.0, 10.0, 0.0, 10.0);
    config.titleTextAttributesTransformer = ^NSDictionary *(NSDictionary *attrs) {
      NSMutableDictionary *out = [attrs mutableCopy];
      out[NSFontAttributeName] = [UIFont systemFontOfSize:14.0 weight:UIFontWeightMedium];
      return out;
    };
    UIAction *pick = [UIAction actionWithHandler:^(UIAction *) {
      SHSceneStrip *strong = weak_self;
      if (strong && strong.onPick) {
        strong.onPick(NSInteger(i));
      }
    }];
    UIButton *b = [SKPointerButton buttonWithConfiguration:config primaryAction:pick];
    b.pointerInteractionEnabled = YES; /* -=S=- (usd, 12-24, A47) */
    b.accessibilityIdentifier = item.identifier;
    b.accessibilityTraits |= UIAccessibilityTraitButton;
    [b.heightAnchor constraintEqualToConstant:44.0].active = YES;
    /* As wide as its icon and name, no wider (three or four show at once; the rest scroll). */
    [b setContentHuggingPriority:UILayoutPriorityRequired forAxis:UILayoutConstraintAxisHorizontal];
    [b setContentCompressionResistancePriority:UILayoutPriorityRequired
                                       forAxis:UILayoutConstraintAxisHorizontal];
    [_stack addArrangedSubview:b];
    [_buttons addObject:b];
  }
  [self sk_applySelection];
}

- (void)setSelectedIndex:(NSInteger)index
{
  if (index == _selectedIndex) {
    return;
  }
  _selectedIndex = index;
  [self sk_applySelection];
}

- (void)sk_applySelection
{
  for (NSUInteger i = 0; i < _buttons.count; i++) {
    UIButton *b = _buttons[i];
    UIButtonConfiguration *config = b.configuration;
    const bool on = NSInteger(i) == _selectedIndex;
    config.background.backgroundColor = on ? self.tintColor : UIColor.clearColor;
    config.baseForegroundColor = on ? UIColor.whiteColor : UIColor.labelColor;
    b.configuration = config;
    b.selected = on;
    b.accessibilityTraits = on ? (UIAccessibilityTraitButton | UIAccessibilityTraitSelected) :
                                 UIAccessibilityTraitButton;
  }
  if (_selectedIndex >= 0 && NSUInteger(_selectedIndex) < _buttons.count) {
    UIButton *b = _buttons[NSUInteger(_selectedIndex)];
    dispatch_async(dispatch_get_main_queue(), ^{
      [self->_scroll layoutIfNeeded];
      [self->_scroll scrollRectToVisible:CGRectInset(b.frame, -12.0, 0.0) animated:YES];
    });
  }
}

@end

namespace blender::ed::sharit {

const char *touch_popover_set(const char *panel, float *r_height)
{
  const NativePopover *native = panel ? native_popover_set(panel) : nullptr;
  if (native && r_height) {
    *r_height = float(native->height);
  }
  return native ? native->set : nullptr;
}
/* (In the namespace their definitions are in, below with the feed: declared outside it these
 * were other functions, never defined, and the app did not link.) */
/** The report capsule's tap and the job capsule's Cancel; the Menus list's Reports and
 * Statistics. */
static void status_report_tapped();
static void status_job_cancel();
/** An error has been reported and its capsule not tapped yet (it stays until it is); and
 * whether that error's text starts with `prefix` (a check's own). */
bool touch_layout_private::g_error_unread = false;
/** Development (the bench's start state): no report on the row, none to list. */
static void status_reset(bContext *C);
/** Development: key hints shown though no hardware keyboard is attached (their check). */
bool touch_layout_private::g_hints_forced = false;
}  // namespace blender::ed::sharit

/* (`SHTouchLayout`'s interface: `sharit_touch_layout_private.hh`, the development checks use it
 * too.) */

static constexpr CGFloat k_group = 44.0;   /* Floating buttons, every density (decision 13). */
static constexpr CGFloat k_top_row = 40.0; /* The top row. */
/** A top-row element's height (its icon buttons', and the workspace button's with them). */
static constexpr CGFloat k_top_item = 38.0;
/** The gap under the top row, and between the groups (the margin used everywhere). */
static constexpr CGFloat k_gap = k_touch_layout_gap_pt;
/** The gap the column, the puck, the redo capsule and the sidebar keep above a drawer's top. */
static constexpr CGFloat k_above_drawer = 10.0;
/** The top row's icon buttons (the user: "the icons on the top bar are really small ...
 * the same height as the workspace button"): as tall as the workspace button, each end of the
 * row one Liquid Glass group (HIG, Toolbars: group items, three groups at most); the glyph's
 * square 26 pt (the kit's 18 pt x 1.444), so a glyph's visible height is about the workspace
 * label's (HIG, Icons: match icon weight to adjacent text; the HIG gives no glyph size for a
 * bar). The S mark is narrow and its strokes are thin: the same square, so it is 24 pt tall
 * (12-26). Hit regions 44 pt (the kit's minimum). */
static constexpr CGFloat k_top_icon_scale = 26.0 / 18.0;
static constexpr CGFloat k_top_mark_scale = 26.0 / 18.0;
static constexpr CGFloat k_top_icon_width = 40.0;

/** A tool of the column, read from Blender's own tool list for the mode (the list its toolbar
 * draws: `VIEW3D_PT_tools_active.tools_from_context`): its id, name, Blender's toolbar icon (an
 * icon id) and its group (tools of one group share a button; a hold opens the group). */
struct ModeTool {
  std::string idname;
  std::string label;
  int icon = 0;
  int group = 0;
  bool separator = false;
};

/** -=S=- (interface, 12-10: decision 40) The Spreadsheet's footer as a line in its pane's bar:
 * as Blender's `spreadsheet_footer_region_draw` says it ("Rows: 8 / 1,024 | Columns: 5", the
 * filtered rows first when a filter hides some); the counts its table's last drawing left, so
 * while its table isn't drawn (a closed drawer opened again) the line is the old one until the
 * table's first redraw. (The
 * Text Editor's is its header's `file` group now, wherever that header shows.) */
static NSString *footer_detail(const ScrArea *area)
{
  if (area == nullptr || area->spacetype != SPACE_SPREADSHEET ||
      area->spacedata.first() == nullptr)
  {
    return nil;
  }
  const auto *rt = reinterpret_cast<const SpaceSpreadsheet *>(area->spacedata.first())->runtime;
  if (rt == nullptr) {
    return nil;
  }
  NSString *rows = rt->visible_rows != rt->tot_rows ?
                       [NSString localizedStringWithFormat:@"%d / %d", rt->visible_rows,
                                                           rt->tot_rows] :
                       [NSString localizedStringWithFormat:@"%d", rt->tot_rows];
  return [NSString stringWithFormat:@"Rows: %@  |  Columns: %d", rows, rt->tot_columns];
}

/** (editors, 12-07: decision 40) The panel set that shows a drawer editor's sidebar (and tool
 * region) natively, from the drawer's bar: the Movie Clip editor's (Track, Solve, Mask and its
 * sidebar's tabs: the set the dock's Tool tab shows for it as the main editor); nullptr for an
 * editor without one (its own regions stay). `frame_region_hidden` hides the same editors'
 * regions in the drawer (`sharit_screen_frame.cc`, #frame_drawer_sidebar_native). */
static const char *drawer_sidebar_set(const ScrArea *area)
{
  /* -=S=- (editors, 12-12: decision 40, Image piece 2) The drawer's Image Editor while its canvas
   * is native: its sidebar's Tool tab, the active tool's and the brush's settings (Blender's tool
   * header, closed there), read by interface's area sidebar set. Its own sidebar stays Blender's
   * rule (not #frame_drawer_sidebar_native). */
  if (area && area->spacetype == SPACE_IMAGE &&
      frame_region_native(BKE_area_find_region_type(area, RGN_TYPE_WINDOW)))
  {
    return "sharit_area_sidebar:Tool";
  }
  if (area && frame_drawer_sidebar_read(area->spacetype)) {
    /* -=S=- (interface, 12-16, with the master's word: the user's rule of 12-14) Every category
     * of the editor's own sidebar, the panels the layout reader reads whole (the others are left
     * out of Touch); none when no panel would show (no Sidebar button then). */
    bContext *C = door::context();
    return C ? area_sidebar_set_if_any(C, main_view(C).win, const_cast<ScrArea *>(area)) : nullptr;
  }
  if (area == nullptr || !frame_drawer_sidebar_native(area->spacetype)) {
    return nullptr;
  }
  switch (area->spacetype) {
    case SPACE_CLIP:
      return "tooltab_clip_editor";
    case SPACE_ACTION: /* -=S=- (editors, 12-11) Not the Timeline's (none then). */
      return action_drawer_sidebar_set(area);
    default:
      return nullptr;
  }
}

/** The main 3D view's tools for its mode now, and that mode's name (`CTX_data_mode_string`). The
 * list is Blender's Python (as its toolbar is), asked for in the 3D view's context; one path for
 * every mode, so a new Blender release's tools appear by themselves. */
static std::vector<ModeTool> mode_tools(bContext *C, std::string *r_mode)
{
  std::vector<ModeTool> tools;
  /* -=S=- (editors, 12-11) In the tool view: the 3D view's or the Image Editor's list. */
  short spacetype = SPACE_VIEW3D;
  tool_view_area(C, &spacetype);
  *r_mode = tool_view_mode(C);
  in_tool_view(C, [&]() {
    const std::string expr = std::string(
        "(lambda T, H, ctx: '\\n'.join("
        "'-' if g is None else '\\n'.join("
        "'%d\\t%s\\t%s\\t%d' % (i, t.idname, t.label, "
        "(H._icon_value_from_icon_handle(t.icon) if t.icon else 0)) "
        "for t in (g if type(g) in (tuple, list) else (g,)) if hasattr(t, 'idname')) "
        "for i, g in enumerate(T.tools_from_context(ctx))))("
        "__import__('bl_ui.space_toolsystem_toolbar').space_toolsystem_toolbar.") +
        tool_panel_class(spacetype) +
        ", "
        "__import__('bl_ui.space_toolsystem_common').space_toolsystem_common."
        "ToolSelectPanelHelper, __import__('bpy').context)";
    char *result = nullptr;
    if (!BPY_run_string_as_string(C, nullptr, expr.c_str(), nullptr, &result) || result == nullptr) {
      trace("touch layout: Blender's tool list could not be read (mode %s)", r_mode->c_str());
      return;
    }
    std::string text = result;
    MEM_delete(result);
    size_t at = 0;
    while (at <= text.size()) {
      const size_t end = std::min(text.find('\n', at), text.size());
      const std::string line = text.substr(at, end - at);
      at = end + 1;
      if (line.empty()) {
        continue;
      }
      ModeTool tool;
      if (line == "-") {
        tool.separator = true;
        tools.push_back(tool);
        continue;
      }
      const size_t a = line.find('\t'), b = line.find('\t', a + 1), c = line.find('\t', b + 1);
      if (a == std::string::npos || b == std::string::npos || c == std::string::npos) {
        continue;
      }
      tool.group = atoi(line.substr(0, a).c_str());
      tool.idname = line.substr(a + 1, b - a - 1);
      tool.label = line.substr(b + 1, c - b - 1);
      tool.icon = atoi(line.substr(c + 1).c_str());
      tools.push_back(tool);
    }
  });
  return tools;
}

/** SHARiT (editors, 11-30): ONE memory of each tool group's chosen tool, Blender's own
 * (`ToolSelectPanelHelper._tool_group_active`, space_toolsystem_common.py). Blender's toolbar
 * writes it as it draws a group with its tool in use, and a tool chosen next takes its drag's
 * fallback from it (Move's drag off its gizmo runs the select group's tool: `_activate_by_item`).
 * Touch never draws Blender's toolbar, so the column writes it as that draw does, and a group's
 * button shows the tool it remembers: the button and the drag always agree. Gives, per group,
 * its first tool's id and the tool the memory gives. */
static std::map<std::string, std::string> tool_group_memory_sync(bContext *C,
                                                                 const std::string &active_tool)
{
  std::map<std::string, std::string> shown;
  std::string quoted;
  for (const char c : active_tool) {
    if (c == '\\' || c == '\'') {
      quoted += '\\';
    }
    quoted += c;
  }
  /* -=S=- (editors, 12-11) In the tool view, with its editor's toolbar class. */
  short spacetype = SPACE_VIEW3D;
  tool_view_area(C, &spacetype);
  in_tool_view(C, [&]() {
    const std::string expr =
        "(lambda T, a: '\\n'.join("
        "'%s\\t%s' % (g[0].idname, "
        "getattr(g[T._tool_group_active_get_from_item(g)], 'idname', '')) "
        "for g in T.tools_from_context(__import__('bpy').context) "
        "if type(g) is tuple and g and g[0] is not None and "
        "[T._tool_group_active.__setitem__(g[0].idname, i) "
        "for i, t in enumerate(g) if t is not None and t.idname == a] is not None))("
        "__import__('bl_ui.space_toolsystem_toolbar').space_toolsystem_toolbar." +
        std::string(tool_panel_class(spacetype)) + ", '" + quoted + "')";
    char *result = nullptr;
    if (!BPY_run_string_as_string(C, nullptr, expr.c_str(), nullptr, &result) || result == nullptr)
    {
      trace("touch layout: Blender's tool group memory could not be read");
      return;
    }
    const std::string text = result;
    MEM_delete(result);
    size_t at = 0;
    while (at < text.size()) {
      const size_t end = std::min(text.find('\n', at), text.size());
      const std::string line = text.substr(at, end - at);
      at = end + 1;
      const size_t tab = line.find('\t');
      if (tab != std::string::npos) {
        shown[line.substr(0, tab)] = line.substr(tab + 1);
      }
    }
  });
  return shown;
}

/** Blender's toolbar icon `icon_id` (a geometry icon, as its toolbar draws) as an image. */
static UIImage *tool_icon_image(const int icon_id, const CGFloat point_size)
{
  Icon *icon = icon_id ? BKE_icon_get(icon_id) : nullptr;
  if (icon == nullptr || icon->obj_type != ICON_DATA_GEOM || icon->obj == nullptr) {
    return nil;
  }
  const int px = std::max(16, int(point_size * 3.0));
  ImBuf *ibuf = BKE_icon_geom_rasterize(static_cast<const Icon_Geom *>(icon->obj), px, px);
  if (ibuf == nullptr || ibuf->byte_buffer.data == nullptr) {
    if (ibuf) {
      IMB_freeImBuf(ibuf);
    }
    return nil;
  }
  /* Rows top first (Blender's images start at the bottom). */
  NSMutableData *data = [NSMutableData dataWithLength:size_t(px) * size_t(px) * 4];
  uint8_t *dst = static_cast<uint8_t *>(data.mutableBytes);
  const uint8_t *src = ibuf->byte_buffer.data;
  for (int y = 0; y < px; y++) {
    memcpy(dst + size_t(y) * size_t(px) * 4, src + size_t(px - 1 - y) * size_t(px) * 4,
           size_t(px) * 4);
  }
  IMB_freeImBuf(ibuf);
  CGDataProviderRef provider = CGDataProviderCreateWithCFData((__bridge CFDataRef)data);
  CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
  CGImageRef cg = CGImageCreate(size_t(px), size_t(px), 8, 32, size_t(px) * 4, space,
                                CGBitmapInfo(kCGImageAlphaLast) | kCGBitmapByteOrderDefault,
                                provider, nullptr, true, kCGRenderingIntentDefault);
  UIImage *image = cg ? [UIImage imageWithCGImage:cg scale:3.0 orientation:UIImageOrientationUp] :
                        nil;
  if (cg) {
    CGImageRelease(cg);
  }
  CGColorSpaceRelease(space);
  CGDataProviderRelease(provider);
  return image;
}

/** The main 3D view's tool in use: its toolbar icon (an icon id, 0: none known yet), as the tool
 * column last read it. */
static int g_active_tool_icon = 0;
/** Its name in Blender's toolbar ("Select Box", "Bevel"). */
static std::string g_active_tool_label;

namespace blender::ed::sharit {
int touch_active_tool_icon()
{
  return g_active_tool_icon;
}
std::string touch_active_tool_label()
{
  return g_active_tool_label;
}
}  // namespace blender::ed::sharit

/** Names "tool:<icon id>" give Blender's toolbar icons; every other name goes on as before. */
static void tool_icons_install()
{
  static bool done = false;
  if (done) {
    return;
  }
  done = true;
  SKIconProvider before = SKIcons.provider;
  SKIcons.provider = ^UIImage *(NSString *name, CGFloat point_size) {
    if ([name hasPrefix:@"tool:"]) {
      return tool_icon_image([name substringFromIndex:5].intValue, point_size);
    }
    return before ? before(name, point_size) : nil;
  };
}

/** The brush picker of a paint mode (Blender's brush asset shelf, as a popup), or null. */
static const char *mode_brush_shelf(const std::string &mode)
{
  /* Blender's names for the modes (`CTX_data_mode_string`). */
  static const char *shelves[][2] = {
      {"sculpt_mode", "VIEW3D_AST_brush_sculpt"},
      {"vertexpaint", "VIEW3D_AST_brush_vertex_paint"},
      {"weightpaint", "VIEW3D_AST_brush_weight_paint"},
      {"imagepaint", "VIEW3D_AST_brush_texture_paint"},
      {"curves_sculpt", "VIEW3D_AST_brush_sculpt_curves"},
      {"grease_pencil_paint", "VIEW3D_AST_brush_gpencil_paint"},
      {"grease_pencil_sculpt", "VIEW3D_AST_brush_gpencil_sculpt"},
      {"grease_pencil_weight", "VIEW3D_AST_brush_gpencil_weight"},
      {"grease_pencil_vertex", "VIEW3D_AST_brush_gpencil_vertex"},
      /* -=S=- (editors, 12-11) The Image Editor's Paint mode (`tool_view_mode`). */
      {"image_paint", "IMAGE_AST_brush_paint"},
  };
  for (const auto &shelf : shelves) {
    if (mode == shelf[0]) {
      return shelf[1];
    }
  }
  return nullptr;
}

void blender::ed::sharit::touch_layout_private::set_tool(const std::string &idname)
{
  /* SHARiT (editors, 11-30): Blender's group memory holds the tool in use before the new tool is
   * set up, which takes its drag's fallback from it (`tool_group_memory_sync`). */
  enqueue_edit(nullptr, [](bContext *C) {
    std::string active;
    /* -=S=- (editors, 12-11) The tool view's (the 3D view's or the Image Editor's). */
    if (bToolRef *tref = tool_view_ref(C)) {
      active = tref->idname;
    }
    tool_group_memory_sync(C, active);
  });
  /* -=S=- (editors, 12-11) In the tool view: the 3D view's tool, or the main Image Editor's
   * (its own tool system), chosen inside Blender's loop. */
  queue_operator("WM_OT_tool_set_by_id", {{"name", quoted(idname)}}, true, true);
}

/** Development (drawer drag check): a pan whose state and translation the check sets, fed to the
 * resize's own handler (a finger's touches can't be made from here). */
@interface SHStubPan : UIPanGestureRecognizer
@property(nonatomic) CGPoint stubTranslation;
@end
@implementation SHStubPan
- (CGPoint)translationInView:(UIView *)view
{
  return _stubTranslation;
}
@end

/** -=S=- (interface, 12-09; decision 44, the user: "an icon of a finger ... that'll be the icon
 * for touch interface ... when you click it, replace it with the icon of a pencil ... you have to
 * use the pencil to press the icon to switch the mode, but you can switch back to touch with your
 * finger or the pencil") The top row's mode button: it remembers whether the touch that pressed
 * it was the Apple Pencil's (a control's action doesn't say). */
@interface SHWorkModeButton : SKButton
@property(nonatomic) BOOL pressedByPencil;
@end
@implementation SHWorkModeButton
- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  _pressedByPencil = touches.anyObject.type == UITouchTypePencil;
  [super touchesBegan:touches withEvent:event];
}
@end

/** `preferences.inputs.work_with` is FINGERS (editors' setting, read by its identifier: the
 * stored numbers change). Anything else is Pencil mode. No setting: fingers. */
static bool work_with_fingers()
{
  PointerRNA ptr = RNA_pointer_create_discrete(nullptr, RNA_PreferencesInput, &U);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "work_with");
  if (prop == nullptr) {
    return true;
  }
  const char *id = nullptr;
  RNA_property_enum_identifier(
      nullptr, &ptr, prop, RNA_property_enum_get(&ptr, prop), &id);
  return id != nullptr && STREQ(id, "FINGERS");
}

/** Sets `preferences.inputs.work_with` by its identifier ("FINGERS", "PENCIL"), as the
 * Preferences row sets it, kept with the preferences. */
static void work_with_set(bContext *C, const char *identifier)
{
  /* (The write goes through the panel layer's setter, the one place that writes a property:
   * `check_door.py`.) */
  PointerRNA ptr = RNA_pointer_create_discrete(nullptr, RNA_PreferencesInput, &U);
  if (set_enum_identifier(C, ptr, "work_with", identifier)) {
    U.runtime.is_dirty = true;
  }
}

@interface SHTouchLayout () <UIGestureRecognizerDelegate>
/** -=S=- (editors, 12-22) The drawer bar's menu of editor types. */
- (void)sk_drawerTypesMenuFrom:(UIView *)source adding:(BOOL)adding;
/** The right toolbar: icons of others' over the Drawer (sculpt, 12-21). */
- (void)sk_addStripItems:(NSArray<UIView *> *)views;
- (BOOL)sk_sidebarAtScreen:(CGPoint)on_screen;
- (BOOL)sk_sidebarAtBlender:(const int *)xy;
@end

/** Development (the drawer check's "dragsteps:"): each move of the drawer's top edge during a
 * stepped drag, whether the divider was on it once placed, and how long after the move. */
static struct {
  bool active = false;
  int moves = 0;
  int matched = 0;
  /** Moves where the bar spanned the drawer (the window's width). */
  int full_width = 0;
  double worst_px = 0.0;
  double worst_ms = 0.0;
  /** Blender's modal operators a press and drag would start, seen running during the drag. */
  std::string modal;
} g_divider_probe;

/** Blender's modal operators that a press and drag in the 3D view starts (the select tool's box,
 * lasso or circle, a transform, a view orbit or pan) running in the main window now, by name. */
static std::string drag_modals_running()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  std::string names;
  if (win == nullptr) {
    return names;
  }
  for (const char *idname : {"VIEW3D_OT_select_box",
                             "VIEW3D_OT_select_lasso",
                             "VIEW3D_OT_select_circle",
                             "TRANSFORM_OT_translate",
                             "TRANSFORM_OT_rotate",
                             "TRANSFORM_OT_resize",
                             "VIEW3D_OT_rotate",
                             "VIEW3D_OT_move"})
  {
    if (wmOperatorType *ot = WM_operatortype_find(idname, true)) {
      if (WM_operator_find_modal_by_type(win, ot)) {
        names += names.empty() ? idname : std::string(", ") + idname;
      }
    }
  }
  return names;
}

/** -=S=- (editors, 12-18) An editor's sidebar as native panels, in a popover from `from`: as tall
 * as its panels, and never over the floating row of the main editor's groups (the drawer bar's
 * Sidebar button since 12-12; the Editors list's Sidebar row for a main editor since 12-18). */
static void present_sidebar_popover(UIView *content, UIView *from)
{
  /* -=S=- (editors, 12-12; the master, 12-11) At most the room between that row and the
   * button (it was 480 pt always, and its top edge hid the 3D view's overlays row). */
  [content layoutIfNeeded];
  CGFloat content_h = 0.0;
  NSMutableArray<UIView *> *look = [NSMutableArray arrayWithObject:content];
  while (look.count) {
    UIView *v = look.firstObject;
    [look removeObjectAtIndex:0];
    if ([v isKindOfClass:UIScrollView.class]) {
      content_h = ((UIScrollView *)v).contentSize.height;
      break;
    }
    [look addObjectsFromArray:v.subviews];
  }
  UIView *root = from.window;
  CGFloat room = 480.0;
  if (root) {
    const CGFloat top = root.safeAreaInsets.top + touch_right_column_top();
    const CGRect at = [from convertRect:from.bounds toView:root];
    /* Above the button: down from the floating row; below it (a bar at the drawer's top, a
     * side drawer's): down to the window's bottom. The popover goes where it fits (below
     * first), so the larger room is its cap, and above it never reaches the row. (At least
     * 160 pt: in a very short window it may then reach the row, which is better than a
     * popover too small to use. Measured once, as it opens.) */
    const CGFloat above = CGRectGetMinY(at) - top - 12.0;
    const CGFloat below = root.bounds.size.height - root.safeAreaInsets.bottom -
                          CGRectGetMaxY(at) - 12.0;
    room = MAX(MAX(above, below), 160.0);
  }
  const CGFloat height = MIN(content_h > 0.0 ? MAX(content_h + 24.0, 120.0) : 480.0,
                             MIN(480.0, room));
  /* (The host fits its popover to its sections as they change: never past this room.) */
  panel_popover_height_limit((__bridge void *)content, MIN(480.0, room));
  [SKPopover presentContent:content
              preferredSize:CGSizeMake(360.0, height)
                   fromView:from
                  onDismiss:nil];
}

static void key_under_pointer(); /* (-=S=- interface, 12-25, A92) */

@implementation SHTouchLayout {
  std::vector<BoundControl> _bound;
  NSMutableArray<SKButton *> *_tool_buttons;
  /** Blender's tools for the mode the column shows, and that mode. */
  std::vector<ModeTool> _mode_tools;
  std::string _tools_mode;
  /** What #sk_refreshDrawerRoom read when the refresh last ran it, and when
   * (#sk_drawerRoomUnchanged). */
  std::vector<double> _drawer_room_key;
  double _drawer_room_at;
  bool _tools_read;
  /** SHARiT (editors, 11-30): Blender's group memory as last read (`tool_group_memory_sync`:
   * group's first tool -> the tool it remembers), and the mode, tool and fallback it was read
   * for. */
  std::map<std::string, std::string> _tools_memory;
  std::string _tools_memory_key;
  /** The mode's own groups beside the mode button (Edit mesh; the paint modes). */
  SKGlassView *_g_edit;
  /** Grease Pencil's Edit mode: its selection modes (point, stroke, segment). */
  SKGlassView *_g_gp_edit;
  NSArray<SKToggleButton *> *_gp_select_toggles;
  SKGlassView *_g_paint;
  /** The first row's groups never touch: the centre group's shift right from the window's
   * middle, and whether the mode's own popovers are folded into one button. */
  NSLayoutConstraint *_transform_centre;
  /** -=S=- (interface, 12-09) The leading constraints of the mode's own groups (Edit Mode's,
   * Grease Pencil Edit's, the paint modes'; after the mode button's group) and of the mode's
   * popovers' group: #sk_fitFirstRow moves the row's middle as one. */
  NSArray<NSLayoutConstraint *> *_own_leads;
  NSLayoutConstraint *_opts_lead;
  UIView *_g_transform;
  /** The transform group's controls by what they are (#sk_refreshTransformGroupWithContext:). */
  NSArray<UIView *> *_xf_orientation, *_xf_pivot, *_xf_snap;
  SKToggleButton *_xf_proportional_objects, *_xf_proportional_edit;
  UIView *_g_view_right;
  /** The display group's own controls, in their order, and the one button they fold into when
   * the first row has no room for them (#sk_fitFirstRow: after the mode's popovers have folded;
   * in every mode). The button's menu holds the same items under the same names. */
  NSArray<UIView *> *_view_items;
  SKButton *_view_fold_button;
  BOOL _view_folded;
  CGFloat _view_full_width;
  BOOL _opts_folded;
  BOOL _opts_fold_kept;
  /** The drawer's handle on its top edge (a tap folds or unfolds it, a drag resizes it); what
   * makes room for the drawer while it shows. */
  UIView *_drawer_handle;
  UIView *_drawer_line;
  SHEdgeGlow *_drawer_glow; /* -=S=- (sculpt, 12-23, UX rule 31) */
  SHEdgeGlow *_tab_rail_glow; /* -=S=- (sculpt, 12-23, UX rule 32) */
  /** The 3D view's asset shelf in the drawer's slot, made when first shown. */
  SHAssetShelfView *_shelf_view;
  /** The tool column's brush popover (the native grid), while it is open. */
  /** The drawer's resize: a vertical drag starting within 22 pt of the divider (either side). */
  UIPanGestureRecognizer *_drawer_pan;
  /** The same resize for a touch that lands on a native view in the zone (the drawer's own
   * header starts right under the line; the overlay window keeps such a touch). */
  UIPanGestureRecognizer *_drawer_pan_over;
  /** A finger down in the divider's zone, and a pointer over it: the divider shows it is
   * grabbable (HIG: make it apparent; else the drag isn't found). */
  UILongPressGestureRecognizer *_drawer_touch;
  UIHoverGestureRecognizer *_drawer_hover;
  BOOL _drawer_lit_touch, _drawer_lit_hover;
  /** The puck kept above the open drawer: where it showed before (the user's spot) and where it
   * was put; a drag of the user's in between makes the spot theirs. */
  BOOL _puck_lifted;
  CGPoint _puck_home;
  CGPoint _puck_lifted_to;
  /** -=S=- (interface, 12-11) The open puck moved right of Undo's column, where Undo had no room
   * above it (#sk_placeUndo): where it was; closed again, it goes back unless the person dragged
   * it in between. */
  BOOL _puck_sided;
  CGPoint _puck_sided_from;
  /** `movedByPerson` when it was moved aside (a drag of theirs since then makes the spot
   * theirs). */
  BOOL _puck_sided_moved;
  /** -=S=- (editors, 12-23, rule 25) The controller was over it then. */
  BOOL _puck_sided_pad;
  /** (editors, 12-07) #sk_puckLayoutChanged running (the room's pass may move the puck). */
  BOOL _puck_relayout;
  /** (editors, 12-07) The launch's puck follows Undo's place (#sk_placePuckHome) until the person
   * opens or drags it. */
  BOOL _puck_home_follows;
  /** -=S=- (editors, 12-18) The dot shown moved clear of the native controls (#sk_keepDotClear):
   * where it was wanted (the person's spot, or the layout's) and where it shows. Never saved. */
  BOOL _dot_cleared;
  BOOL _dot_clearing;
  CGPoint _dot_wanted;
  CGPoint _dot_cleared_to;
  NSLayoutConstraint *_tools_bottom;
  /** The column ends the sections' gap above Undo: off while the arrows are hidden (-=S=- 12-09,
   * #sk_toolsReachBottom). */
  NSLayoutConstraint *_tools_above_undo;
  CGFloat _tools_room;
  /** (editors, 11-29) The tool column's left edge from the mode group's: the width of a drawer on
   * the left edge while one shows (the column and Undo/Redo are the 3D view's, which is then the
   * part right of that drawer), else 0. */
  NSLayoutConstraint *_tools_leading;
  CGFloat _drawer_top_applied;
  CGFloat _drawer_drag_start;
  BOOL _drawer_side_drag; /* (editors) The drag under way resizes a drawer on the left edge. */
  UIView *_top_row;
  SKGlassView *_undo_glass;
  /** (editors, 12-06) Undo and Redo's top, set from the view's top by #sk_placeUndo: their own
   * place under the column, or pushed up by a drawer that comes under them, frame by frame with
   * it. Inactive until first placed (the column's bottom holds them till then). */
  NSLayoutConstraint *_undo_top;
  CGFloat _undo_top_y;
  /** Undo's own place (#sk_placeUndo): while a drawer pushes it above this, the column ends at it
   * continuously (#sk_snapToolColumn), not at half rows. */
  CGFloat _undo_anchor_y;
  /** The mode's own popovers of Blender's header (auto-masking, slots, Grease Pencil's drawing
   * plane...), built again when the mode changes; nil in a mode that has none. */
  SKGlassView *_g_mode_opts;
  /** Development (mode measure): the mode's popovers, and how many of them the row reaches
   * (each its own button, or all through the folded Mode Options menu). */
  NSUInteger _mode_opts_wanted;
  NSUInteger _mode_opts_reached;
  std::string _opts_mode;
  bool _opts_built;
  UIView *_g_mode_anchor;
  /** The mode's own overlays popover (Edit mode's mesh overlays...), beside the overlays' one. */
  SKButton *_mode_overlay_button;
  NSArray<SKToggleButton *> *_select_toggles;
  SKNumberField *_radius_field;
  SKNumberField *_strength_field;
  /** Sculpt Mode's own controls (decision 33; which mode shows which: #mode_paint_controls): the
   * brush's Hardness in the paint group; the Symmetry button and the Subdivision popover's button
   * at the top of the right column (12-06, the user). */
  SKNumberField *_hardness_field;
  /** The mode's Symmetry popover (mirror, lock, tiling, radial and the rest), lit while the
   * mesh mirrors in X, Y or Z (#SHSymmetryButton). (12-06, the user: "Get rid of
   * the X, Y, and Z. I don't need to see them": the three toggles that stood before it are gone;
   * the popover's Mirror row sets them.) */
  SHSymmetryButton *_symmetry_more;
  /** The Subdivision popover's button: the Divide icon alone, the -=S=- style's rail's own
   * glyph (12-06, the user: "just the icon of the divide symbol is what I want"); VoiceOver
   * hears "Subdivision" and the level. */
  SKButton *_subdivision_button;
  /** The Subdivision popover's controls while it is open (it reads Blender at each refresh). */
  __weak SKNumberField *_level_field;
  __weak SKButton *_multires_buttons[4];
  UIScrollView *_tool_scroll;
  /** Development (mode measure): how the scroll to the column's last tool went. */
  NSString *_scroll_note;
  BOOL _scroll_ok;
  /** The column's height while it scrolls: whole rows and half of the next one. */
  NSLayoutConstraint *_tools_snap;
  /** The mode whose column was last flashed (its scroll indicator, once per mode). */
  std::string _tools_flashed;
  UIStackView *_tool_column;
  UIView *_tools_glass; /* The tool column's container: its sections are glass groups of their own. */
  /** SHARiT (editors, 12-05): the Tools button's glass and button, the glass container holding it
   * and the column, and whether the column is open. */
  SKGlassView *_tools_toggle_glass;
  SKButton *_tools_toggle;
  SHToolsMerge *_tools_merge;
  BOOL _tools_open;
  SKPuck *_puck;
  /** -=S=- (editors, 12-23, rule 25) The on-screen controller, kept while the Slim puck has it off. */
  SKPuckControls *_puck_pad;
  UIGestureRecognizer *_touch_end_observer;
  /** -=S=- (editors, 12-24) The pointer over the native controls (#sk_overNative:). */
  UIHoverGestureRecognizer *_native_hover;
  /** -=S=- (interface, 12-25, A92) A key pressed with the pointer over a native control. */
  id _key_observer;
  /** The dock's two editors, one button each. */
  SKToggleButton *_outliner_button;
  SKToggleButton *_properties_button;
  SKTabRail *_tab_rail;
  std::vector<std::string> _tab_ids;
  /** The scene tabs (Render, Output, Scene, View Layer, Compositor, World), one rail button
   * between them, chosen in a labelled strip over Properties. */
  SHSceneStrip *_scene_rail;
  std::vector<std::string> _scene_ids;
  /** Where Properties and its strip begin and how tall they are together, in points: the
   * dock's place, which a tab does not change (#sk_refreshDockWithContext). */
  CGFloat _dock_top, _dock_height;
  BOOL _dock_place_known;
  /** The room asked of the frame for the strip, and how many refreshes the screen has been
   * waiting to be laid out again. */
  CGFloat _strip_asked;
  int _stale_refreshes;
  /** The right column (the dock stops just left of it). */
  UIView *_right_column;
  /** -=S=- (interface, 12-09) The 3D view's own sidebar: a glass panel at the trailing edge, its
   * tab strip and its panels (#sk_refreshSidebarWithContext); the right column's trailing
   * constraint, pushed left of it while it shows. */
  SKGlassView *_sidebar_glass;
  SKTabRail *_sidebar_tabs;
  UIView *_sidebar_panels;
  NSLayoutConstraint *_right_trailing;
  BOOL _sidebar_shown;
  std::vector<std::string> _sidebar_categories;
  std::string _sidebar_category;
  /** -=S=- (interface, 12-09) The categories only add-ons fill, in the More menu at the tab
   * row's end; the chosen one's name stands in the tab row's place. */
  std::vector<std::string> _sidebar_addon_categories;
  /** -=S=- (interface, 12-21, the user's U6) The toolbar's N Panel and Add-ons icons, and the
   * Add-ons pane (the N Panel's is #_sidebar_glass): each a pane in the dock's column, left of
   * the toolbar (#sk_refreshSidebarWithContext:window:). */
  SKToggleButton *_npanel_button, *_addons_button;
  SKGlassView *_addons_glass;
  UILabel *_addons_title;
  UIView *_addons_panels;    /* The 3D view's Add-ons list (its own host). */
  UIView *_addons_area_host; /* Another main editor's Add-ons list. */
  UIView *_npanel_area_host; /* Another main editor's sidebar, its native set. */
  std::string _addons_area_key, _npanel_area_key;
  BOOL _addons_shown;
  /** The stack's N Panel and Add-ons as this layout left them last (a change of the stack's own
   * since is followed). */
  BOOL _n_stack_last, _a_stack_last;
  const void *_n_main_last; /* (The main editor the N Panel last followed.) */
  /** -=S=- (interface, 12-09; decision 44) The top row's mode button, and the mode it shows. */
  SHWorkModeButton *_workModeButton;
  bool _workModeFingers;
  UIButton *_sidebar_more;
  UILabel *_sidebar_title;
  NSLayoutConstraint *_sidebar_tabs_trailing;
  NSLayoutConstraint *_sidebar_tabs_to_more;
  /** The drawer (one more of the workspace's editors along the bottom) and the list of the
   * workspace's editors. */
  SKToggleButton *_drawer_button;
  /** The right toolbar's strip. */
  SHStripStack *_strip_stack;
  /** -=S=- (editors, 12-24, rule 36b) The Asset Browser's Catalogs button, in the drawer's bar and
   * in the bar of an editor put full screen. */
  SKToggleButton *_drawer_catalogs;
  SKToggleButton *_main_catalogs;
  /** -=S=- (sculpt, 12-21, UX rule 14) The panes' column's leading edge, dragged. */
  SHDockWidthEdge *_dock_edge;
  SHDockHeightHandles *_dock_heights; /* -=S=- (interface, 12-24, UX rule 28) */
  /** The 3D view's own floating groups and tool column: hidden while another editor is full
   * screen. */
  NSArray<UIView *> *_view3d_groups;
  /** Another main editor's described header (the Image Editor's): its groups in the floating
   * row, the leading ones in a scroll view that ends before the trailing ones. */
  SHEditorHeader *_editor_header;
  /** The drawer editor's described header (the Timeline's), in a bar along the drawer's top:
   * the frame starts the drawer's area below it (#frame_set_drawer_header). */
  SHEditorHeader *_drawer_header;
  /* (editors, 11-29) The bar is the pane's frame for EVERY drawer editor (its name, the
   * editor's native header where it has one, Fill Screen): `sharit_pane_bar.mm`. The same bar
   * along the top of an editor the user put full screen (its name, Exit Full Screen); a 3D view
   * put full screen has its floating row for a frame, and the button in the row's first group. */
  SHPaneBar *_drawer_header_bar;
  bool _drawer_header_shown;
  bool _drawer_header_native;
  SHPaneBar *_main_bar;
  bool _main_bar_shown;
  SKButton *_view3d_exit;
  /** A modal operator's header text (transform's values, stitch, rip): a glass capsule in the
   * floating row in place of the editor's groups while it is set, as Blender's header shows it. */
  SKGlassView *_status_glass;
  SKLabel *_status_label;
  bool _status_shown;
  /** Blender's redo panel ("Adjust Last Operation") in Touch: a glass capsule naming the last
   * operator, at the place Blender's panel takes (the view's lower left, right of the puck's
   * home, above the drawer); a tap opens the operator's settings in a popover. Shown while
   * Blender would show its panel (#redo_panel_wanted). */
  SKButton *_redo_button;
  NSLayoutConstraint *_redo_bottom;
  /** In place of Blender's status bar: nothing permanent;
   * a capsule with the last report while it is news (a tap lists the recent ones), and one with
   * the running job, its progress and a Cancel. At the bottom's middle, on the redo capsule's
   * line, right of it. */
  UIStackView *_status_row;
  SKButton *_report_button;
  SKGlassView *_job_glass;
  SKLabel *_job_label;
  SKLabel *_job_percent;
  UIProgressView *_job_progress;
  SKButton *_job_cancel;
  int _report_kind;
  NSUInteger _reports_listed;
  /** The key hints (see #sk_setKeyHints:): first in `_status_row`, as wide as the row leaves it;
   * a long line scrolls sideways in its capsule. */
  SKGlassView *_hints_glass;
  UIScrollView *_hints_scroll;
  SKLabel *_hints_label;
  NSUInteger _statistics_listed;
  NSLayoutConstraint *_redo_leading;
  std::string _redo_name;
  SHHeaderScrollView *_editor_header_scroll;
  bool _editor_header_shown;
  id _modifier_observer;
}

- (void)dealloc
{
  frame_view3d_sidebar_native_set(false); /* -=S=- (interface, 12-09) */
  frame_view3d_sidebar_blender_draws_set(false);
  if (_key_observer) {
    [NSNotificationCenter.defaultCenter removeObserver:_key_observer];
  }
  if (_modifier_observer) {
    [NSNotificationCenter.defaultCenter removeObserver:_modifier_observer];
  }
  [_touch_end_observer.view removeGestureRecognizer:_touch_end_observer];
  [_native_hover.view removeGestureRecognizer:_native_hover];
  GHOST_ISystem::setGamepadModifierKeys(false, false, false);
}

/** The tool column (left) with undo and redo at its foot, and the puck (bottom left). */
/** Blender's small corner mark on a button that holds a group of tools (a hold opens the group;
 * without the mark nothing says so). */
- (void)sk_groupMark:(SKButton *)b
{
  constexpr CGFloat side = 7.0;
  UIView *mark = [[UIView alloc] initWithFrame:CGRectMake(0, 0, side, side)];
  mark.userInteractionEnabled = NO;
  mark.translatesAutoresizingMaskIntoConstraints = NO;
  mark.accessibilityIdentifier = @"group-mark";
  CAShapeLayer *triangle = [CAShapeLayer layer];
  UIBezierPath *path = [UIBezierPath bezierPath];
  [path moveToPoint:CGPointMake(side, 0.0)];
  [path addLineToPoint:CGPointMake(side, side)];
  [path addLineToPoint:CGPointMake(0.0, side)];
  [path closePath];
  triangle.path = path.CGPath;
  triangle.fillColor = [UIColor.whiteColor colorWithAlphaComponent:0.75].CGColor;
  [mark.layer addSublayer:triangle];
  [b addSubview:mark];
  [NSLayoutConstraint activateConstraints:@[
    [mark.widthAnchor constraintEqualToConstant:side],
    [mark.heightAnchor constraintEqualToConstant:side],
    [mark.trailingAnchor constraintEqualToAnchor:b.trailingAnchor constant:-6.0],
    [mark.bottomAnchor constraintEqualToAnchor:b.bottomAnchor constant:-5.0],
  ]];
}

/** A column button as a whole row: as wide as its column (the fixed 38 pt width from #sk_icon
 * taken off), as tall as Classic Desktop's toolbar row, its icon Desktop's size. */
- (void)sk_wideRow:(SKButton *)b iconScale:(CGFloat)scale
{
  for (NSLayoutConstraint *c in b.constraints) {
    if (c.firstItem == b && c.secondItem == nil) {
      if (c.firstAttribute == NSLayoutAttributeWidth) {
        c.active = NO;
      }
      else if (c.firstAttribute == NSLayoutAttributeHeight) {
        c.constant = k_tool_row;
      }
    }
  }
  b.iconScale = scale;
}

- (void)sk_buildToolsIn:(UIView *)view below:(UIView *)top
{
  UILayoutGuide *safe = view.safeAreaLayoutGuide;
  tool_icons_install();
  _tool_buttons = [NSMutableArray array];
  /* The mode's tools (filled in #sk_rebuildToolsWithContext:), scrolling inside the glass when
   * the mode has more than fit above undo and the puck. */
  _tool_column = [[UIStackView alloc] initWithArrangedSubviews:@[]];
  _tool_column.axis = UILayoutConstraintAxisVertical;
  _tool_column.spacing = k_tool_section_gap; /* (Between sections; each is its own glass.) */
  _tool_column.translatesAutoresizingMaskIntoConstraints = NO;
  _tool_scroll = [[SHToolScrollView alloc] initWithFrame:CGRectZero];
  _tool_scroll.delaysContentTouches = NO; /* A tap lights its button at once. */
  _tool_scroll.canCancelContentTouches = YES;
  _tool_scroll.bounces = YES;
  /* -=S=- (12-09, the user): no indicator; while it scrolls, the light behind the groups near the
   * finger (#SHToolScrollGlow), and the edge's fade where more tools are. */
  _tool_scroll.showsVerticalScrollIndicator = NO;
  _tool_scroll.showsHorizontalScrollIndicator = NO;
  _tool_scroll.alwaysBounceVertical = NO;
  _tool_scroll.translatesAutoresizingMaskIntoConstraints = NO;
  [_tool_scroll addSubview:_tool_column];
  /* A clear container: each of the column's sections is a glass group of its own (#sk_toolSection),
   * as Blender's toolbar breaks into sections at its separators. */
  UIView *tools = [[UIView alloc] initWithFrame:CGRectZero];
  tools.backgroundColor = UIColor.clearColor;
  tools.translatesAutoresizingMaskIntoConstraints = NO;
  [tools addSubview:_tool_scroll];
  /* SHARiT (editors, 12-05): the Tools button (the user: the column "collapse[s] into one toolbar
   * icon, and you hit that icon ... unfold out like some of the liquid glass examples"): a row of
   * the column's own glass and size at the column's top, the column under it. A temporary SF
   * Symbol until its icon is chosen. (12-06: the user's toolbox, traced from the icon they gave
   * into `SHARIT_TOOLBOX`, an SVG icon: the system has no `toolbox.fill`; #SHToolsButton colours
   * it.) */
  __weak SHTouchLayout *weak_tools = self;
  SHToolsButton *tools_button = [SHToolsButton buttonWithTitle:nil
                                                          icon:@"SHARIT_TOOLBOX"
                                                         style:SKButtonStyleBareIcon];
  tools_button.dragToggleEnabled = NO;
  tools_button.accessibilityLabel = @"Tools";
  tools_button.tooltip = @"Tools";
  [tools_button addAction:[UIAction actionWithHandler:^(UIAction *) {
                  SHTouchLayout *layout = weak_tools;
                  if (layout) {
                    [layout sk_setToolsOpen:!layout->_tools_open animated:YES];
                  }
                }]
         forControlEvents:UIControlEventPrimaryActionTriggered];
  [tools_button.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [tools_button.heightAnchor constraintEqualToConstant:38.0].active = YES;
  _tools_toggle = tools_button;
  _tools_toggle.accessibilityIdentifier = @"tools-toggle";
  [self sk_wideRow:_tools_toggle
         iconScale:k_desktop_tool_icon /
                   MAX(1.0, [SKTheme iconSizeForTraits:view.traitCollection] * 1.45)];
  UIStackView *toggle_stack = [[UIStackView alloc] initWithArrangedSubviews:@[ _tools_toggle ]];
  toggle_stack.axis = UILayoutConstraintAxisVertical;
  _tools_toggle_glass = [self sk_column:toggle_stack];
  ((SHToolScrollView *)_tool_scroll).sk_glowAlsoCut = _tools_toggle_glass; /* (-=S=- 12-09) */
  _tools_merge = [[SHToolsMerge alloc] initWithSpacing:k_tool_section_gap];
  _tools_merge.translatesAutoresizingMaskIntoConstraints = NO;
  [_tools_merge.contentView addSubview:_tools_toggle_glass];
  [_tools_merge.contentView addSubview:tools];
  [view addSubview:_tools_merge]; /* In the view before its constraints to the view are made. */
  /* -=S=- (12-09) The scroll's glow over the column's glass container, cut away over the groups. */
  ((SHToolScrollView *)_tool_scroll).sk_glowBelow = _tools_merge;
  [NSLayoutConstraint activateConstraints:@[
    [_tools_merge.leadingAnchor constraintEqualToAnchor:tools.leadingAnchor],
    [_tools_merge.trailingAnchor constraintEqualToAnchor:tools.trailingAnchor],
    [_tools_merge.topAnchor constraintEqualToAnchor:_tools_toggle_glass.topAnchor],
    [_tools_merge.bottomAnchor constraintEqualToAnchor:tools.bottomAnchor],
    [_tools_toggle_glass.leadingAnchor constraintEqualToAnchor:tools.leadingAnchor],
    [_tools_toggle_glass.widthAnchor constraintEqualToAnchor:tools.widthAnchor],
    [tools.topAnchor constraintEqualToAnchor:_tools_toggle_glass.bottomAnchor
                                    constant:k_tool_section_gap],
  ]];
  /* Folded at every launch (the user, 12-06: "the default state of the toolbar to be collapsed
   * ... unless you press that button"); within a session it stays as it was left. */
  _tools_open = NO;
  NSLayoutConstraint *fit = [_tool_scroll.heightAnchor
      constraintEqualToAnchor:_tool_column.heightAnchor];
  fit.priority = UILayoutPriorityDefaultHigh;
  /* (editors, 11-29) With no tools in it (another editor as the main one) nothing gave the column
   * a height, and the layout was free to keep the one it had: after Fill Screen from a tall
   * drawer (the column's room and its tools change in the same pass) it sometimes stayed as tall
   * as its room, with Undo and Redo low on the left under nothing. Empty, it is 0 pt tall. */
  NSLayoutConstraint *empty = [_tool_column.heightAnchor constraintEqualToConstant:0.0];
  empty.priority = UILayoutPriorityFittingSizeLevel;
  empty.active = YES;
  [NSLayoutConstraint activateConstraints:@[
    [_tool_scroll.leadingAnchor constraintEqualToAnchor:tools.leadingAnchor],
    [_tool_scroll.trailingAnchor constraintEqualToAnchor:tools.trailingAnchor],
    [_tool_scroll.topAnchor constraintEqualToAnchor:tools.topAnchor],
    [_tool_scroll.bottomAnchor constraintEqualToAnchor:tools.bottomAnchor],
    [_tool_column.leadingAnchor constraintEqualToAnchor:_tool_scroll.contentLayoutGuide.leadingAnchor],
    [_tool_column.trailingAnchor
        constraintEqualToAnchor:_tool_scroll.contentLayoutGuide.trailingAnchor],
    [_tool_column.topAnchor constraintEqualToAnchor:_tool_scroll.contentLayoutGuide.topAnchor],
    [_tool_column.bottomAnchor constraintEqualToAnchor:_tool_scroll.contentLayoutGuide.bottomAnchor],
    [_tool_column.widthAnchor constraintEqualToAnchor:_tool_scroll.frameLayoutGuide.widthAnchor],
    fit,
    /* Room below for undo and redo and the puck's home. */
    (_tools_bottom = [tools.bottomAnchor constraintLessThanOrEqualToAnchor:view.bottomAnchor
                                                                 constant:-266.0]),
  ]];
  /* The partial row: the column's height while it scrolls (see #sk_snapToolColumn). */
  _tools_snap = [_tool_scroll.heightAnchor constraintLessThanOrEqualToConstant:10000.0];
  _tools_snap.active = NO;
  _tools_glass = tools;
  _tools_room = 266.0;
  [self sk_buildDrawerHandle];
  /* -=S=- (sculpt, 12-21, UX rule 14) The panes' column's width, dragged at its leading edge. */
  _dock_edge = [[SHDockWidthEdge alloc] initWithView:_view blenderWindow:blender_window()];
  _dock_edge.glow.cutOver = _tab_rail; /* -=S=- (sculpt, 12-23, UX rule 31) */
  /* -=S=- (interface, 12-24, UX rule 28) The gaps between the panes. */
  _dock_heights = [[SHDockHeightHandles alloc] initWithView:_view blenderWindow:blender_window()];
  {
    __weak SHTouchLayout *weak_edge_layout = self;
    _dock_edge.viewportLeft = ^CGFloat {
      SHTouchLayout *l = weak_edge_layout;
      if (l == nil || l->_tools_glass == nil || l->_tools_glass.hidden) {
        return 0.0;
      }
      return CGRectGetMaxX([l->_tools_glass convertRect:l->_tools_glass.bounds toView:l->_view]);
    };
  }
  UIStackView *undo_stack = [[UIStackView alloc] initWithArrangedSubviews:@[
    [self sk_icon:@"LOOP_BACK" name:@"Undo" action:^(SKButton *) { queue_operator("ED_OT_undo"); }],
    [self sk_icon:@"LOOP_FORWARDS" name:@"Redo" action:^(SKButton *) { queue_operator("ED_OT_redo"); }],
  ]];
  /* Stacked, undo on top (the user, 11-27: "make the undo and redo buttons on top of each other
   * again"), each a whole row of the column's width, in their own glass group at its foot. */
  undo_stack.axis = UILayoutConstraintAxisVertical;
  undo_stack.spacing = k_tool_gap;
  for (UIView *row in undo_stack.arrangedSubviews) {
    [self sk_wideRow:(SKButton *)row
           iconScale:k_desktop_tool_icon /
                     MAX(1.0, [SKTheme iconSizeForTraits:view.traitCollection] * 1.45)];
  }
  SKGlassView *undo = [self sk_column:undo_stack];
  _undo_glass = undo;
  [view addSubview:_tools_merge];
  [view addSubview:undo];

  _puck = [[SKPuck alloc] initWithFrame:CGRectMake(0, 0, 120, 120)];
  _puck.layout = SKPuckLayoutPrototype;
  _puck.positionDefaultsKey = @"sharit.touch.puck";
  /* -=S=- (interface, 12-11) Kept with a hardware keyboard: the user, after build 6 ("Keep the
   * dot"): with a keyboard attached the puck had gone entirely, dot and all, and the Gizmos
   * popover's Puck switch did nothing (a switch that silently does nothing). The person's
   * switch (`userHidden`) alone shows and hides it. */
  _puck.hidesWithHardwareKeyboard = NO;
  _puck.quickMenuHandler = ^(SKPuck *puck) {
    popups_anchor_next(puck);
    open_menu("SCREEN_MT_user_menu"); /* Quick Favorites. */
  };
  _puck.quickMenuHoldHandler = ^(SKPuck *, CGPoint point) {
    /* The mode's pie under the finger that holds (the kit's pie: #popups_pie_at_next), and that
     * same finger's drag and lift go to it: hold, drag to an item, let go. */
    popups_pie_at_next(point.x, point.y);
    queue_operator("WM_OT_call_menu_pie", {{"name", "'VIEW3D_MT_object_mode_pie'"}});
  };
  _puck.quickMenuDragHandler = ^(CGPoint point, BOOL ended) {
    popups_pie_touch(point.x, point.y, ended);
  };
  /* (editors, 12-07) The on-screen controller over the expanded puck (the user: "so anybody with
   * the touchscreen could have the same controls and functionality as someone with the
   * Joy-Con"): a left stick and L2 / L1, merged into the controller's state where it is read
   * (`GHOST_SystemIOS.mm`, #GHOST_iosTouchPadSet), so the view's orbit, the quick meters and the
   * pies meet it as they meet a controller's. It hides and moves with the puck. (Apple's
   * GCVirtualController can't be placed: the system lays its elements out over the whole
   * screen, and it is unavailable on the Mac.) */
  SKPuckControls *pad = [[SKPuckControls alloc] initWithFrame:CGRectZero];
  pad.changed = ^(BOOL on, CGPoint stick, BOOL l1, BOOL l2) {
    GHOST_iosTouchPadSet(on, float(stick.x), float(stick.y), l1, l2);
    if (!on) {
      dev_bench_stick_lift(); /* -=S=- (editors, 12-16) Bench builds: the lift's time. */
    }
  };
  /* (editors, 12-10, the user) While a transform runs the stick is the axis puck
   * (#touch_transform_mirror): its X, Y, Z are the axis keys of the Transform Modal Map
   * (#WM_ios_transform_key), its Frame the selection framed with room round it, the transform
   * going on (#WM_ios_transform_frame). */
  pad.axisPressed = ^(NSInteger axis) {
    WM_ios_transform_key(int(axis));
  };
  pad.framePressed = ^{
    WM_ios_transform_frame();
  };
  _puck.accessoryView = pad;
  _puck_pad = pad;
  g_touch_pad_controls = pad;
  g_touch_pad_puck = _puck;
  GHOST_iosTouchPadHitTest(touch_pad_contains);
  __weak SHTouchLayout *weak_puck_layout = self;
  _puck.layoutChanged = ^(SKPuck *) {
    [weak_puck_layout sk_puckLayoutChanged];
  };
  _puck.translatesAutoresizingMaskIntoConstraints = YES;
  [view addSubview:_puck];
  if ([view isKindOfClass:[SHTouchLayoutView class]]) {
    ((SHTouchLayoutView *)view).front = _puck;
  }

  [NSLayoutConstraint activateConstraints:@[
    /* One square button wide and its glass's insets (the user, 11-27: "the same ratios, sizes
     * and section breakup of the toolbar as stock blender"; 11-28: square buttons), its left edge
     * in line with the mode group's. The undo group under it: the same left edge and width. */
    (_tools_leading = [tools.leadingAnchor constraintEqualToAnchor:_g_mode_anchor.leadingAnchor]),
    [tools.widthAnchor constraintEqualToConstant:k_tool_column_width],
    [undo.widthAnchor constraintEqualToAnchor:tools.widthAnchor],
    /* (The Tools button where the column's top was; the column under it, #sk_buildToolsIn.) */
    [_tools_toggle_glass.topAnchor constraintEqualToAnchor:top.bottomAnchor
                                                  constant:k_gap + k_group + k_gap],
    [undo.leadingAnchor constraintEqualToAnchor:tools.leadingAnchor],
    /* (editors, 12-06) The column ends the sections' gap above Undo, wherever Undo is. */
    (_tools_above_undo = [tools.bottomAnchor constraintLessThanOrEqualToAnchor:undo.topAnchor
                                                                      constant:-k_tool_section_gap]),
  ]];
  {
    /* Under the column until #sk_placeUndo places them (a fallback, below its constraint). */
    NSLayoutConstraint *under = [undo.topAnchor constraintEqualToAnchor:tools.bottomAnchor
                                                               constant:k_tool_section_gap];
    under.priority = UILayoutPriorityDefaultLow;
    under.active = YES;
    _undo_top = [undo.topAnchor constraintEqualToAnchor:view.topAnchor constant:0.0];
    _undo_top.priority = UILayoutPriorityRequired - 1;
    _undo_top.active = NO;
  }
  [self sk_setToolsOpen:_tools_open animated:NO];
  /* (-=S=- editors, 12-07, the user's default startup: "I have the puck minimized small and spaced
   * a little beside the undo and redo ... I want it to start minimized so it doesn't take up
   * screen space") Every launch: the puck as its dot, just right of Undo and Redo, level with
   * their middle (#sk_placePuckHome, as Undo settles in the first moments); a tap opens it, and
   * it goes wherever it is dragged for the rest of the session. */
  [_puck setCollapsed:YES animated:NO];
  /* -=S=- (interface, 12-09; decision 44, "a moved puck stays moved") A place the person dragged
   * it to (saved by the puck only for a person's drag) wins over the home, at every launch. */
  _puck_home_follows = ![self sk_puckPlacedByPerson];
  dispatch_async(dispatch_get_main_queue(), ^{
    [self sk_placePuckHome];
  });

  /* The right column: the dock (Outliner above Properties, closed by default). No Search (the
   * user, 12-06: "the search bar is unnecessary"). In Sculpt Mode the mode's Symmetry and
   * Subdivision buttons come first, under the top row's view group, where Search was (the user:
   * "in line with where the current search bar ... is"; they were in the Sculpt row): the dock's
   * buttons follow them. Shown by the mode (#sk_rebuildModeOptions, the refresh). */
  _outliner_button = [self sk_dockToggle:@"OUTLINER" name:@"Outliner" space:SPACE_OUTLINER];
  _properties_button = [self sk_dockToggle:@"PROPERTIES" name:@"Properties" space:SPACE_PROPERTIES];
  /* -=S=- (sculpt, 12-21, UX U6; the user: "a little drawer icon ... the drawer icon is basically
   * how you enable the drawer") A fixed drawer, a cabinet with two drawers (drawn,
   * #strip_drawer_glyph, from the first refresh; the `cabinet` symbol until then), not the icon of
   * what it shows. */
  _drawer_button = [SKToggleButton buttonWithTitle:nil icon:nil style:SKButtonStyleBareIcon];
  _drawer_button.symbol = @"cabinet";
  _drawer_button.accessibilityIdentifier = @"strip.drawer";
  _drawer_button.accessibilityLabel = @"Drawer";
  /* -=S=- (sculpt, 12-22, UX rule 17) It always opens a drawer; nothing is named "Editors". */
  _drawer_button.accessibilityHint = @"Opens the drawer along the bottom, or closes it.";
  _drawer_button.tooltip = @"Drawer";
  _drawer_button.dragToggleEnabled = NO;
  [_drawer_button.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [_drawer_button.heightAnchor constraintEqualToConstant:38.0].active = YES;
  {
    [_drawer_button addAction:[UIAction actionWithHandler:^(UIAction *) {
                      tap_noted(k_tap_drawer); /* (interface, 12-23, A5: as the panes') */
                      enqueue_edit(nullptr, [](bContext *C) {
                        g_taps_pending[k_tap_drawer] = std::max(
                            0, g_taps_pending[k_tap_drawer] - 1);
                        const bool open = !frame_drawer_open();
                        /* -=S=- (sculpt, 12-22, UX rule 17; the user: "when you click it, you
                         * get a drawer, and you can change what's in the drawer") It always
                         * opens one: where the workspace has nothing for a drawer, editors'
                         * #touch_drawer_open makes one (the editor last shown in a drawer this
                         * session, else the Timeline). The drawer bar's name button changes it. */
                        if (open && C != nullptr) {
                          touch_drawer_open(C);
                        }
                        else {
                          frame_drawer_set(false);
                        }
                      });
                    }]
             forControlEvents:UIControlEventValueChanged];
  }
  /* -=S=- (sculpt, 12-22, UX rule 17; the user: "I want to delete the triangle") The Editors
   * list's triangle under the Drawer icon is gone, and nothing in Touch opens the list now: what
   * is in the drawer is picked from the drawer bar's name button. The list's code stays (it may
   * come back); the test bench opens it (#editors_list_bench_open). */
  /* The strip, top to bottom (UX U6): [Sculpt Mode: Symmetry, Subdivision], Outliner,
   * Properties, (N and +), Drawer (the last). Others add theirs with #sk_addStripItems:. -=S=-
   * (usd, 12-24, the user's rule 41) No Asset Library icon: the drawer has the Asset Browser. */
  NSMutableArray<UIView *> *right_items = [NSMutableArray array];
  for (UIView *v in @[ _symmetry_more ?: [NSNull null], _subdivision_button ?: [NSNull null] ]) {
    if ([v isKindOfClass:UIView.class]) {
      [right_items addObject:v];
    }
  }
  [right_items addObjectsFromArray:@[
    _outliner_button, _properties_button, _drawer_button
  ]];
  SHStripStack *right_stack = [[SHStripStack alloc] initWithArrangedSubviews:right_items];
  right_stack.axis = UILayoutConstraintAxisVertical;
  right_stack.alignment = UIStackViewAlignmentCenter;
  /* 38 pt icons 6 pt apart: a 44 pt cell each. */
  right_stack.spacing = 6.0;
  _strip_stack = right_stack;
  g_strip = right_stack;
  /* -=S=- (interface, 12-21, the user's U6) The N Panel ("in Blender, this is referred to as the
   * N panel ... you can just use the font for the system") and Add-ons ("a little plus
   * symbol"). */
  _npanel_button = [self sk_paneToggle:@"text:N" name:@"N Panel" ident:@"toolbar.npanel" addons:NO];
  /* (-=S=- editors, 12-24: as bold as the N, the user's word.) */
  _addons_button = [self sk_paneToggle:@"heavy:plus"
                                  name:@"Add-ons"
                                 ident:@"toolbar.addons"
                                addons:YES];
  [self sk_addStripItems:@[ _npanel_button, _addons_button ]];
  SKGlassView *right_column = [self sk_column:right_stack];
  _right_column = right_column;
  [view addSubview:right_column];
  _right_trailing = [right_column.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor
                                                                 constant:-16.0];
  [NSLayoutConstraint activateConstraints:@[
    _right_trailing,
    /* (editors, 12-06) At the left column's top, the Tools button's: under the button the tools
     * start 60.5 pt lower, and pinned to them the right column and the dock (and the sculpt
     * rail that stands where they do) had moved down with them. */
    [right_column.topAnchor constraintEqualToAnchor:_tools_toggle_glass.topAnchor],
  ]];

  [self sk_buildSidebarIn:view safe:safe];

  /* Properties' tabs, beside it while the dock is open (the tabs Blender offers there). */
  _tab_rail = [[SKTabRail alloc] initWithItems:@[] vertical:YES];
  _tab_rail.showsGlass = YES;
  _tab_rail.hidden = YES;
  __weak SHTouchLayout *weak_self = self;
  [_tab_rail addAction:[UIAction actionWithHandler:^(UIAction *) {
               [weak_self sk_tabPicked];
             }]
      forControlEvents:UIControlEventValueChanged];
  /* -=S=- (sculpt, 12-23, UX rule 32) Scrolled, it has the tool column's light, along its side. */
  _tab_rail_glow = [[SHEdgeGlow alloc] initWithFrame:CGRectZero];
  [view addSubview:_tab_rail_glow];
  _tab_rail.onScroll = ^(BOOL moving) {
    [weak_self sk_tabRailScrolls:moving];
  };
  [view addSubview:_tab_rail];
  _dock_edge.glow.cutOver = _tab_rail; /* (Whichever of the two is made first.) */

  /* The scene tabs' strip over Properties (while one of them shows). */
  _scene_rail = [[SHSceneStrip alloc] initWithFrame:CGRectMake(0, 0, 340, 44)];
  _scene_rail.hidden = YES;
  _scene_rail.onPick = ^(NSInteger index) {
    [weak_self sk_sceneTabPicked:index];
  };
  [view addSubview:_scene_rail];

  if (UIWindow *blender = blender_window()) {
    _touch_end_observer = [[SHTouchEndObserver alloc] init];
    [blender addGestureRecognizer:_touch_end_observer];
    /* -=S=- (editors, 12-24) On the native views' container, which stands over Blender's view. */
    if (UIView *over = native_container()) {
      _native_hover = [[UIHoverGestureRecognizer alloc] initWithTarget:self
                                                                action:@selector(sk_overNative:)];
      _native_hover.cancelsTouchesInView = NO;
      _native_hover.delegate = self;
      [over addGestureRecognizer:_native_hover];
      /* -=S=- (interface, 12-25, A92) Said before Blender gets the key (GHOST's #ghostKey:). */
      _key_observer = [NSNotificationCenter.defaultCenter
          addObserverForName:@"SharitKeyPressed"
                      object:nil
                       queue:nil
                  usingBlock:^(NSNotification *) {
                    key_under_pointer();
                  }];
    }
  }
  /* The puck's Shift, Ctrl and Alt reach Blender as held keys (as a gamepad's do), so Blender's
   * own Shift-click, Ctrl-drag and the rest work in the 3D view. */
  _modifier_observer = [NSNotificationCenter.defaultCenter
      addObserverForName:SKModifiersDidChangeNotification
                  object:nil
                   queue:NSOperationQueue.mainQueue
              usingBlock:^(NSNotification *) {
                const SKModifierFlags m = SKModifiers.shared.active;
                GHOST_ISystem::setGamepadModifierKeys(
                    (m & SKModifierShift) != 0, (m & SKModifierCtrl) != 0, (m & SKModifierAlt) != 0);
              }];
}

/* -------------------------------------------------------------------- */
/** -=S=- (editors, 12-24) No file or asset lit in any editor of the main window. */
static void unlight_files()
{
  bContext *C = main_context();
  const MainView mv = C ? main_view(C) : MainView();
  if (mv.screen) {
    for (ScrArea &area : mv.screen->areabase) {
      frame_file_unlight(&area, nullptr);
    }
  }
}

/** -=S=- (editors, 12-24, rule 36b) The region of `area`'s catalogs, in the drawer or full screen. */
static ARegion *catalogs_region(ScrArea *area)
{
  ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_TOOLS) : nullptr;
  return frame_catalogs_region(area, region) ? region : nullptr;
}

/** The Asset Browser's button that hides and restores its catalog list: lit while the list shows.
 * The state is the region's own flag (#frame_catalogs_region), so it is the editor's and the
 * file's. */
static SKToggleButton *catalogs_button(NSString *identifier, const bool main)
{
  SKToggleButton *b = [SKToggleButton buttonWithTitle:nil icon:nil style:SKButtonStyleGlass];
  b.sectionShaped = YES;
  b.symbol = @"sidebar.left";
  b.tooltip = @"Catalogs";
  b.accessibilityLabel = @"Catalogs";
  b.accessibilityIdentifier = identifier;
  b.hidden = YES;
  [NSLayoutConstraint activateConstraints:@[
    [b.widthAnchor constraintEqualToConstant:SKTheme.minimumHitSize],
    [b.heightAnchor constraintEqualToConstant:SKTheme.minimumHitSize],
  ]];
  __weak SKToggleButton *weak_b = b;
  [b addAction:[UIAction actionWithHandler:^(UIAction *) {
       const bool show = weak_b.value;
       enqueue_edit(nullptr, [main, show](bContext *C) {
         const MainView mv = main_view(C);
         ScrArea *area = main ? mv.area : mv.screen ? frame_drawer_area(mv.screen, nullptr) : nullptr;
         ARegion *region = catalogs_region(area);
         if (region == nullptr || mv.win == nullptr) {
           return;
         }
         door::Scope scope(C, door::Where::region_of(mv.win, area, region));
         if (frame_catalogs_narrow(area)) {
           /* -=S=- (editors, 12-24, A62) No room beside the assets: the list goes over them. The
            * person's choice for a wide drawer is not touched. */
           frame_catalogs_over_set(C, area, show);
           return;
         }
         SET_FLAG_FROM_TEST(region->flag, !show, RGN_FLAG_HIDDEN | RGN_FLAG_HIDDEN_BY_USER);
         ED_region_visibility_change_update(C, area, region);
       });
     }]
      forControlEvents:UIControlEventValueChanged];
  return b;
}

static void catalogs_button_refresh(SKToggleButton *b, ScrArea *area)
{
  const ARegion *region = catalogs_region(area);
  if (b.hidden != (region == nullptr)) {
    b.hidden = region == nullptr;
    if (region == nullptr) {
      frame_catalogs_over_set(nullptr, nullptr, false); /* -=S=- (A62) Another editor: closed. */
    }
  }
  if (region == nullptr) {
    return;
  }
  /* -=S=- (editors, 12-24, A62) In a narrow drawer: whether the list is over the assets. */
  const BOOL shown = frame_catalogs_narrow(area) ? frame_catalogs_over(area) :
                                                   !(region->flag & RGN_FLAG_HIDDEN);
  if (b.value != shown) {
    b.value = shown;
  }
  NSString *said = shown ? @"shown" : @"hidden";
  if (![b.accessibilityValue isEqualToString:said]) {
    b.accessibilityValue = said;
  }
}

/** A dock button: opens or closes one of the dock's editors on its own. */
/** -=S=- (interface, 12-21, U6) A toolbar icon for one of interface's panes: the N Panel
 * (`addons` NO) or Add-ons. A toggle, lit while its pane shows; dimmed and inert while the main
 * editor has nothing for it (#sk_refreshSidebarWithContext:window:). */
- (SKToggleButton *)sk_paneToggle:(NSString *)symbol
                             name:(NSString *)name
                            ident:(NSString *)ident
                           addons:(BOOL)addons
{
  SKToggleButton *b = blender::ed::sharit::touch_column_toggle(nil, name);
  b.icon = nil;
  b.symbol = symbol;
  b.accessibilityIdentifier = ident;
  [b addAction:[UIAction actionWithHandler:^(UIAction *) {
       const int key = addons ? k_tap_addons : k_tap_npanel;
       tap_noted(key);
       enqueue_edit(nullptr, [key, addons](bContext *C) {
         g_taps_pending[key] = std::max(0, g_taps_pending[key] - 1);
         const MainView mv = main_view(C);
         /* (rule 22 r2: one flip of the state as it is now, each tap.) */
         const bool open = !(addons ? g_sidebar_addons :
                                      (mv.v3d ? (mv.win && view3d_sidebar_open(mv.win)) :
                                                g_npanel_other));
         if (addons) {
           g_sidebar_addons = open;
         }
         else if (mv.v3d) {
           /* The 3D view's: Blender's own switch, as View > Sidebar and N set it. */
           set_now(C, Root::View3D, "show_region_ui", open ? 1 : 0, true);
         }
         else {
           g_npanel_other = open;
         }
         if (mv.area) {
           ED_area_tag_redraw(mv.area);
         }
         g_refresh_now = true; /* (-=S=- interface, 12-23, rule 22) */
       });
     }]
      forControlEvents:UIControlEventValueChanged];
  return b;
}

- (SKToggleButton *)sk_dockToggle:(NSString *)icon name:(NSString *)name space:(int)spacetype
{
  SKToggleButton *b = blender::ed::sharit::touch_column_toggle(icon, name);
  [b addAction:[UIAction actionWithHandler:^(UIAction *) {
       tap_noted(spacetype);
       enqueue_edit(nullptr, [spacetype](bContext *) {
         g_taps_pending[spacetype] = std::max(0, g_taps_pending[spacetype] - 1);
         /* (rule 22 r2: one flip of the dock's state as it is now, each tap.) */
         const bool open = !frame_dock_part_open(spacetype);
         frame_dock_part_set(spacetype, open);
         g_refresh_now = true; /* (-=S=- interface, 12-23, rule 22) */
       });
     }]
      forControlEvents:UIControlEventValueChanged];
  return b;
}

/* -------------------------------------------------------------------- */
/** -=S=- (interface, 12-09) The 3D view's own sidebar (the user, 12-09: "I want the Blender sidebar
 * to come out ... all to be liquid glass looking ... I want that toolbar just to get pushed out to
 * the side of it"). A Liquid Glass panel at the window's trailing edge, the mode row's top level
 * with the right column's, its foot the standard gap above the drawer or the safe area. Blender
 * keeps whether it is open (the sidebar region's hidden flag: View > Sidebar, N, Editors >
 * Sidebar) and the chosen tab (the region's active category); Blender's own region doesn't draw
 * in Touch (#frame_view3d_sidebar_native_set). Open, the right column stands the standard gap left
 * of it. Below 1300 pt of window the dock and the sidebar show one at a time: the one opened last
 * stays. */


- (void)sk_buildSidebarIn:(UIView *)view safe:(UILayoutGuide *)safe
{
  frame_view3d_sidebar_native_set(true);
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular
                                                    shape:SKGlassShapeConcentric];
  /* -=S=- (interface, 12-21, U6) Placed in the dock's column by its slot, by frame
   * (#sk_placePane:in:). */
  glass.translatesAutoresizingMaskIntoConstraints = YES;
  glass.accessibilityIdentifier = @"view3d-sidebar";
  glass.clipsContentToShape = YES;
  glass.hidden = YES;
  _sidebar_glass = glass;
  [view addSubview:glass];

  /* The tabs: Blender's categories as one row of names, not turned; the chosen one in the lit
   * glass; the row scrolls sideways when they are many (the kit's tab rail, horizontal: a tab
   * bar to VoiceOver, a swipe along it moves to the next). */
  _sidebar_tabs = [[SKTabRail alloc] initWithItems:@[] vertical:NO];
  _sidebar_tabs.showsGlass = NO;
  _sidebar_tabs.translatesAutoresizingMaskIntoConstraints = NO;
  _sidebar_tabs.accessibilityIdentifier = @"view3d-sidebar.tabs";
  __weak SHTouchLayout *weak_self = self;
  [_sidebar_tabs addAction:[UIAction actionWithHandler:^(UIAction *) {
                   [weak_self sk_sidebarTabPicked];
                 }]
          forControlEvents:UIControlEventValueChanged];
  [glass.contentView addSubview:_sidebar_tabs];

  /* -=S=- (interface, 12-09; the user: add-ons behind one menu, the tab row never grows with
   * them) The More button at the row's end: the system's pull-down, one choice, its check on
   * the current one. Shown while an add-on has a category for this mode. */
  UIButtonConfiguration *more_config = [UIButtonConfiguration plainButtonConfiguration];
  more_config.image = [UIImage systemImageNamed:SKMoreSymbol];
  more_config.baseForegroundColor = UIColor.labelColor;
  UIButton *more = [SKPointerButton buttonWithConfiguration:more_config primaryAction:nil];
  more.pointerInteractionEnabled = YES; /* -=S=- (usd, 12-24, A47) */
  more.translatesAutoresizingMaskIntoConstraints = NO;
  more.showsMenuAsPrimaryAction = YES;
  more.accessibilityLabel = @"Add-on Tabs";
  more.accessibilityIdentifier = @"view3d-sidebar.more";
  more.hidden = YES;
  _sidebar_more = more;
  [glass.contentView addSubview:more];
  /* The chosen add-on category's name, in the tab row's place (a segmented row with none
   * selected is no state of Apple's control). A header to VoiceOver. */
  UILabel *title = [[UILabel alloc] init];
  title.translatesAutoresizingMaskIntoConstraints = NO;
  title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];
  title.adjustsFontForContentSizeCategory = YES;
  title.textColor = UIColor.labelColor;
  title.accessibilityTraits = UIAccessibilityTraitHeader;
  title.accessibilityIdentifier = @"view3d-sidebar.title";
  title.hidden = YES;
  _sidebar_title = title;
  [glass.contentView addSubview:title];
  _sidebar_tabs_trailing = [_sidebar_tabs.trailingAnchor
      constraintEqualToAnchor:glass.contentView.trailingAnchor
                     constant:-6.0];
  _sidebar_tabs_to_more = [_sidebar_tabs.trailingAnchor constraintEqualToAnchor:more.leadingAnchor
                                                                       constant:-2.0];

  [NSLayoutConstraint activateConstraints:@[
    /* (-=S=- interface, 12-21, rule 16: the Outliner's header row, from the card's top.) */
    [_sidebar_tabs.topAnchor constraintEqualToAnchor:glass.contentView.topAnchor],
    [_sidebar_tabs.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor
                                                constant:6.0],
    _sidebar_tabs_trailing,
    [_sidebar_tabs.heightAnchor constraintEqualToConstant:k_dock_pane_header],
    [more.trailingAnchor constraintEqualToAnchor:glass.contentView.trailingAnchor constant:-6.0],
    [more.centerYAnchor constraintEqualToAnchor:_sidebar_tabs.centerYAnchor],
    [more.widthAnchor constraintEqualToConstant:44.0],
    [more.heightAnchor constraintEqualToConstant:44.0],
    [title.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor constant:16.0],
    [title.trailingAnchor constraintLessThanOrEqualToAnchor:more.leadingAnchor constant:-4.0],
    [title.centerYAnchor constraintEqualToAnchor:_sidebar_tabs.centerYAnchor],
  ]];
}

/** The category picked in the More menu ("" for Default: the latest of Blender's own tabs,
 * from Blender's record of the tabs chosen). */
- (void)sk_sidebarMorePicked:(const std::string &)picked
{
  enqueue_edit(nullptr, [picked](bContext *C2) {
    const MainView mv = main_view(C2);
    if (mv.win == nullptr) {
      return;
    }
    std::string category = picked;
    if (category.empty()) {
      std::vector<std::string> addons;
      const std::vector<std::string> own = view3d_sidebar_categories(C2, mv.win, &addons);
      category = view3d_sidebar_category(mv.win, own);
    }
    if (!category.empty()) {
      view3d_sidebar_category_set(mv.win, category);
    }
    if (mv.area) {
      ED_area_tag_redraw(mv.area);
    }
  });
}

/** The More menu: Default, a divider, each add-on category; the check on the current. */
- (void)sk_sidebarMoreMenuFor:(const std::string &)current addon:(bool)addon
{
  __weak SHTouchLayout *weak_self = self;
  UIAction *def = [UIAction actionWithTitle:@"Default"
                                      image:nil
                                 identifier:nil
                                    handler:^(UIAction *) {
                                      [weak_self sk_sidebarMorePicked:std::string()];
                                    }];
  def.state = addon ? UIMenuElementStateOff : UIMenuElementStateOn;
  NSMutableArray<UIMenuElement *> *addons = [NSMutableArray array];
  for (const std::string &c : _sidebar_addon_categories) {
    UIAction *a = [UIAction actionWithTitle:ns(c)
                                      image:nil
                                 identifier:nil
                                    handler:^(UIAction *) {
                                      [weak_self sk_sidebarMorePicked:c];
                                    }];
    a.state = (addon && c == current) ? UIMenuElementStateOn : UIMenuElementStateOff;
    [addons addObject:a];
  }
  _sidebar_more.menu = [UIMenu menuWithTitle:@""
                                       image:nil
                                  identifier:nil
                                     options:UIMenuOptionsSingleSelection
                                    children:@[
                                      [UIMenu menuWithTitle:@""
                                                      image:nil
                                                 identifier:nil
                                                    options:UIMenuOptionsDisplayInline
                                                   children:@[ def ]],
                                      [UIMenu menuWithTitle:@""
                                                      image:nil
                                                 identifier:nil
                                                    options:UIMenuOptionsDisplayInline
                                                   children:addons],
                                    ]];
  _sidebar_more.accessibilityValue = addon ? ns(current) : @"Default";
}

- (void)sk_sidebarTabPicked
{
  const NSInteger i = _sidebar_tabs.selectedIndex;
  if (i < 0 || size_t(i) >= _sidebar_categories.size()) {
    return;
  }
  const std::string category = _sidebar_categories[size_t(i)];
  _sidebar_category = category;
  enqueue_edit(nullptr, [category](bContext *C2) {
    const MainView mv = main_view(C2);
    if (mv.win == nullptr) {
      return;
    }
    view3d_sidebar_category_set(mv.win, category);
    if (mv.area) {
      ED_area_tag_redraw(mv.area);
    }
  });
  bContext *C = door::context();
  if (C && _sidebar_panels) {
    const MainView mv = main_view(C);
    if (mv.win) {
      view3d_sidebar_view_refresh((__bridge void *)_sidebar_panels, C, mv.win, category);
    }
  }
}

/** Shows or hides a pane where it stands (a fade; nothing else moves). */
- (void)sk_setPane:(SKGlassView *)glass shown:(BOOL)shown animated:(BOOL)animated
{
  if (glass.hidden == !shown && (glass.alpha > 0.99) == shown) {
    return;
  }
  if (shown) {
    glass.hidden = NO;
  }
  if (!animated) {
    glass.alpha = shown ? 1.0 : 0.0;
    glass.hidden = !shown;
    [self sk_publishChrome];
    return;
  }
  [UIView animateWithDuration:0.2
      delay:0.0
      options:UIViewAnimationOptionBeginFromCurrentState | UIViewAnimationOptionAllowUserInteraction
      animations:^{
        glass.alpha = shown ? 1.0 : 0.0;
      }
      completion:^(BOOL) {
        if (glass.alpha < 0.01) {
          glass.hidden = YES;
        }
        [self sk_publishChrome];
      }];
}

- (void)sk_setSidebarShown:(BOOL)shown animated:(BOOL)animated
{
  _sidebar_shown = shown;
  [self sk_setPane:_sidebar_glass shown:shown animated:animated];
}

/** The Add-ons pane's glass: its title and, below, the list (built once). */
- (void)sk_buildAddonsPane
{
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular
                                                    shape:SKGlassShapeConcentric];
  glass.translatesAutoresizingMaskIntoConstraints = YES;
  glass.accessibilityIdentifier = @"addons-pane";
  glass.clipsContentToShape = YES;
  glass.hidden = YES;
  glass.alpha = 0.0;
  _addons_glass = glass;
  [_view insertSubview:glass belowSubview:_right_column];
  UILabel *title = [[UILabel alloc] init];
  title.translatesAutoresizingMaskIntoConstraints = NO;
  title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];
  title.adjustsFontForContentSizeCategory = YES;
  title.textColor = UIColor.labelColor;
  title.accessibilityTraits = UIAccessibilityTraitHeader;
  title.accessibilityIdentifier = @"addons-pane.title";
  title.text = @"Add-ons";
  _addons_title = title;
  [glass.contentView addSubview:title];
  [NSLayoutConstraint activateConstraints:@[
    [title.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor constant:16.0],
    [title.trailingAnchor constraintLessThanOrEqualToAnchor:glass.contentView.trailingAnchor
                                                   constant:-16.0],
    /* (Rule 16: the Outliner's header row, from the card's top.) */
    [title.topAnchor constraintEqualToAnchor:glass.contentView.topAnchor],
    [title.heightAnchor constraintEqualToConstant:k_dock_pane_header],
  ]];
}

/** -=S=- (interface, 12-22, the user's rule 16: "so it looks cohesive ... the same formatting
 * and colors") What a pane's glass stands on. The Outliner's and Properties' cards stand over
 * their own Blender areas, which the dock leaves undrawn (#frame_region_native: the window's
 * cleared black shows there), so their glass is one dark tone between and around its cards. A
 * pane in a slot of its own stands over the 3D view: its glass showed the viewport's grid where
 * it has no content, lighter, with the glass's bright edge as a seam. So the pane's card stands
 * on the same black, in the glass's own shape. */
static void pane_backing(SKGlassView *glass)
{
  if (![glass.backgroundColor isEqual:UIColor.blackColor]) {
    glass.backgroundColor = UIColor.blackColor;
  }
  const CGFloat radius = glass.effectiveCornerRadius;
  if (glass.layer.cornerRadius != radius) {
    glass.layer.cornerRadius = radius;
    glass.layer.cornerCurve = kCACornerCurveContinuous;
  }
}

/** A host filling a pane under its top row (`below`: the view it stands under). -=S=- (interface,
 * 12-21, the user's rule 16: every pane looks like the Outliner and Properties) The pane is the
 * card, the glass a panel host has in the dock (#sharit_host_glass: concentric, the dock's
 * radius); the host's own glass goes, so a pane is one card, not a card on a card. */
static void pane_host_add(UIView *host, SKGlassView *glass, UIView *below)
{
  for (UIView *sub in [host.subviews copy]) {
    if ([sub isKindOfClass:SKGlassView.class]) {
      [sub removeFromSuperview];
    }
  }
  host.translatesAutoresizingMaskIntoConstraints = NO;
  host.backgroundColor = UIColor.clearColor;
  [glass.contentView addSubview:host];
  [NSLayoutConstraint activateConstraints:@[
    [host.topAnchor constraintEqualToAnchor:below ? below.bottomAnchor :
                                                    glass.contentView.topAnchor
                                   constant:4.0],
    [host.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor],
    [host.trailingAnchor constraintEqualToAnchor:glass.contentView.trailingAnchor],
    [host.bottomAnchor constraintEqualToAnchor:glass.contentView.bottomAnchor],
  ]];
}

/** Another main editor's set in a pane (its native sidebar, or its Add-ons list), as the
 * popover showed it: a host made again when the editor or the set changes. */
- (UIView *)sk_areaHost:(UIView *)host
                    key:(std::string &)key
                    set:(const char *)set
                     mv:(const MainView &)mv
                  glass:(SKGlassView *)glass
                  below:(UIView *)below
{
  const std::string want = set ? std::string(set) + "|" +
                                     std::to_string(uintptr_t(mv.area)) :
                                 std::string();
  if (want == key && host) {
    return host;
  }
  [host removeFromSuperview];
  host = nil;
  key = want;
  ARegion *region = mv.area ? BKE_area_find_region_type(mv.area, RGN_TYPE_WINDOW) : nullptr;
  if (set && region) {
    host = (__bridge_transfer UIView *)panel_popover_view_in(set, mv.win, mv.area, region);
    if (host) {
      pane_host_add(host, glass, below);
    }
  }
  return host;
}

- (void)sk_refreshSidebarWithContext:(bContext *)C window:(wmWindow *)win
{
  if (_sidebar_glass == nil) {
    return;
  }
  if (_addons_glass == nil) {
    [self sk_buildAddonsPane];
  }
  const MainView mv = main_view(C);
  const bool v3d = mv.v3d != nullptr;
  /* -=S=- (interface, 12-21, U6) What each icon has in this main editor: the 3D view always (its
   * sidebar; its Add-ons list, whose empty state leads to Preferences); another editor its
   * native sidebar set, and an add-on panel that shows there (the r2 count). */
  const char *npanel_set = (!v3d && mv.area) ? area_sidebar_set_if_any(C, win, mv.area) :
                                               nullptr;
  const char *addons_set = (!v3d && mv.area) ? area_addons_set_if_any(C, win, mv.area) :
                                               nullptr;
  const bool npanel_live = v3d || npanel_set != nullptr;
  const bool addons_live = v3d || addons_set != nullptr;
  bool open = v3d ? (win != nullptr && view3d_sidebar_open(win)) :
                    (g_npanel_other && npanel_live);
  bool addons_open = g_sidebar_addons && addons_live;
  /* -=S=- (interface, 12-21, U6) Panes in editors' dock stack (#frame_dock_pane_set): a pane the
   * stack closed for room (never under 240 pt) is closed here too, Blender's own switch with it
   * for the 3D view's N Panel, so the key, the icon and the pane agree. */
  /* (Any change of the stack's own that this layout didn't make: the room rule, or a pane set
   * by the stack's other callers. The pane follows it, and so does Blender's switch.) */
  (void)frame_dock_pane_closed_by_room(DockPane::NPanel); /* (Read: it is the change below.) */
  (void)frame_dock_pane_closed_by_room(DockPane::Addons);
  const bool n_stack = frame_dock_pane_open(DockPane::NPanel);
  const bool a_stack = frame_dock_pane_open(DockPane::Addons);
  /* A new main editor (a workspace change, full screen): an open pane is kept, as the dock's are
   * for the session (editors' stack rule); the new 3D view's own switch follows it. */
  const void *main_now = v3d ? (const void *)mv.v3d : (const void *)mv.area;
  if (main_now != _n_main_last) {
    _n_main_last = main_now;
    if (_n_stack_last && npanel_live && !open) {
      _n_stack_last = !n_stack; /* (Carried below, as a change of the stack's own.) */
    }
  }
  if (n_stack != bool(_n_stack_last)) {
    if (v3d && n_stack != open) {
      queue_set(Root::View3D, "show_region_ui", n_stack ? 1 : 0, true);
    }
    if (!v3d) {
      g_npanel_other = n_stack;
    }
    open = n_stack && npanel_live;
  }
  if (a_stack != bool(_a_stack_last)) {
    g_sidebar_addons = a_stack;
    addons_open = a_stack && addons_live;
  }
  for (SKToggleButton *b in @[ _npanel_button ?: [NSNull null], _addons_button ?: [NSNull null] ]) {
    if (![b isKindOfClass:SKToggleButton.class]) {
      continue;
    }
    const bool live = b == _npanel_button ? npanel_live : addons_live;
    const bool on = b == _npanel_button ? open : addons_open;
    if (b.enabled != live) {
      b.enabled = live;
      b.alpha = live ? 1.0 : 0.35;
    }
    if (b.value != on && !taps_pending(b == _npanel_button ? k_tap_npanel : k_tap_addons)) {
      b.value = on;
    }
  }

  /* (The N Panel's own reading, from its host's last refresh: the Add-ons host's below tells the
   * same flag, always false.) */
  const bool n_blender_draws = view3d_sidebar_blender_draws();
  /* The Add-ons pane: the 3D view's list (its own host); another editor's set. Refreshed before
   * the N Panel: both hosts tell #view3d_sidebar_blender_draws, and the N Panel's must stand. */
  _addons_area_host = [self sk_areaHost:_addons_area_host
                                    key:_addons_area_key
                                    set:(addons_open && !v3d) ? addons_set : nullptr
                                     mv:mv
                                  glass:_addons_glass
                                  below:_addons_title];
  _addons_panels.hidden = !v3d;
  if (v3d && addons_open) {
    if (_addons_panels == nil) {
      if (UIView *panels = (__bridge_transfer UIView *)view3d_sidebar_view(win)) {
        panels.accessibilityIdentifier = @"addons-pane.panels";
        _addons_panels = panels;
        pane_host_add(panels, _addons_glass, _addons_title);
      }
    }
    if (_addons_panels) {
      view3d_sidebar_view_refresh((__bridge void *)_addons_panels, C, win,
                                  view3d_addons_category());
    }
  }

  /* Where they stand: the slots editors' stack keeps for them (the first after the next layout
   * pass; shown once the slot is there). */
  const bool blender_draws = v3d && open && n_blender_draws;
  const bool n_want = open && !blender_draws;
  if (frame_dock_pane_open(DockPane::NPanel) != n_want) {
    frame_dock_pane_set(DockPane::NPanel, n_want);
  }
  if (frame_dock_pane_open(DockPane::Addons) != addons_open) {
    frame_dock_pane_set(DockPane::Addons, addons_open);
  }
  _n_stack_last = frame_dock_pane_open(DockPane::NPanel);
  _a_stack_last = frame_dock_pane_open(DockPane::Addons);
  DockSlot n_slot = {}, a_slot = {};
  const bool n_placed = n_want && frame_dock_pane_slot(DockPane::NPanel, &n_slot);
  const bool a_placed = addons_open && frame_dock_pane_slot(DockPane::Addons, &a_slot);
  const CGRect n_rect = CGRectMake(n_slot.x, n_slot.y, n_slot.width, n_slot.height);
  const CGRect a_rect = CGRectMake(a_slot.x, a_slot.y, a_slot.width, a_slot.height);
  if (n_placed && !CGRectEqualToRect(_sidebar_glass.frame, n_rect)) {
    _sidebar_glass.frame = n_rect;
  }
  if (a_placed && !CGRectEqualToRect(_addons_glass.frame, a_rect)) {
    _addons_glass.frame = a_rect;
  }
  if (n_placed) {
    pane_backing(_sidebar_glass);
  }
  if (a_placed) {
    pane_backing(_addons_glass);
  }
  const bool npanel_shows = n_placed;

  /* The N Panel: the 3D view's tabs and panels; another editor's set. */
  if (!v3d) {
    _sidebar_tabs.hidden = YES;
  }
  _npanel_area_host = [self sk_areaHost:_npanel_area_host
                                    key:_npanel_area_key
                                    set:(open && !v3d) ? npanel_set : nullptr
                                     mv:mv
                                  glass:_sidebar_glass
                                  below:nil];
  _sidebar_panels.hidden = !v3d;
  if (v3d && open) {
    std::vector<std::string> addon_categories;
    const std::vector<std::string> categories = view3d_sidebar_categories(C, win, &addon_categories);
    /* (Blender's choice among all; an add-on's: its name in the tab row's place.) */
    std::vector<std::string> all = categories;
    all.insert(all.end(), addon_categories.begin(), addon_categories.end());
    const std::string chosen = view3d_sidebar_category(win, all);
    const bool addon_chosen = std::find(addon_categories.begin(), addon_categories.end(),
                                        chosen) != addon_categories.end();
    const std::string category = addon_chosen ? view3d_sidebar_category(win, categories) : chosen;
    /* -=S=- (interface, 12-20, the master's word: one place for add-ons) No More menu. */
    const bool more = false;
    NSString *title = addon_chosen ? ns(chosen) : nil;
    if (addon_categories != _sidebar_addon_categories || more == _sidebar_more.hidden ||
        addon_chosen == _sidebar_title.hidden ||
        (addon_chosen && title != nil && ![_sidebar_title.text isEqualToString:title]))
    {
      _sidebar_addon_categories = addon_categories;
      _sidebar_more.hidden = !more;
      _sidebar_tabs_trailing.active = !more;
      _sidebar_tabs_to_more.active = more;
      _sidebar_title.hidden = !addon_chosen;
      _sidebar_title.text = title;
      [self sk_sidebarMoreMenuFor:chosen addon:addon_chosen];
    }
    _sidebar_tabs.hidden = addon_chosen;
    if (categories != _sidebar_categories) {
      _sidebar_categories = categories;
      NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
      for (const std::string &c : categories) {
        SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns(c) name:ns(c) icon:nil];
        [items addObject:item];
      }
      _sidebar_tabs.items = items;
      _sidebar_category.clear();
    }
    if (category != _sidebar_category) {
      _sidebar_category = category;
      const auto it = std::find(categories.begin(), categories.end(), category);
      if (it != categories.end()) {
        [_sidebar_tabs setSelectedIndex:NSInteger(it - categories.begin()) animated:NO];
      }
    }
    if (_sidebar_panels == nil) {
      if (UIView *panels = (__bridge_transfer UIView *)view3d_sidebar_view(win)) {
        _sidebar_panels = panels;
        pane_host_add(panels, _sidebar_glass, _sidebar_tabs);
      }
    }
    if (_sidebar_panels) {
      view3d_sidebar_view_refresh((__bridge void *)_sidebar_panels, C, win,
                                  addon_chosen ? chosen : _sidebar_category);
    }
    if (addon_chosen && !view3d_sidebar_blender_draws() && !category.empty()) {
      /* -=S=- (interface, 12-20) An add-on's category Blender has active (from a file, or from
       * Blender's own tabs) that the reader reads whole: the add-ons are in the Add-ons pane, and
       * with no More menu the tabs would have no way back, so Blender's own tab. */
      view3d_sidebar_category_set(win, category);
    }
  }
  else if (!v3d) {
    _sidebar_title.hidden = YES;
  }

  /* (An add-on's category the reader doesn't read whole: Blender's own sidebar draws it, where
   * Blender lays its region, as before the native panel; Blender's tabs lead back.) */
  frame_view3d_sidebar_blender_draws_set(blender_draws);
  /* -=S=- (interface, 12-23, rule 22) No fade: the panes show and go at once, as the dock's
   * Outliner and Properties do. */
  const BOOL animated = NO;
  [self sk_setSidebarShown:npanel_shows animated:animated];
  _addons_shown = a_placed;
  [self sk_setPane:_addons_glass shown:a_placed animated:animated];
}

/** Where the native chrome ends, for Blender's overlays in the 3D view (#frame_set_chrome): the
 * top row and groups at the top, the tool column on the left, the right column (or the tab rail
 * beside the dock) on the right. The puck floats in the free area and doesn't count. */
- (void)sk_publishChrome
{
  UIView *v = _view;
  UIWindow *uiwin = blender_window();
  const CGSize size = v.bounds.size;
  if (size.width < 1.0 || uiwin == nil) {
    return;
  }
  const CGFloat safe_top = v.safeAreaInsets.top;
  CGFloat top = 0.0, left = 0.0, right_min = size.width;
  /* (editors, 11-29) Left or right of the 3D view's middle: beside a drawer on the left edge the
   * view is the part right of it, and its tool column stands right of the window's middle. */
  const CGFloat side = CGFloat(frame_drawer_side_pt());
  const CGFloat view_middle = side + (size.width - side) * 0.5;
  /* -=S=- (editors, 12-21, sculpt's finding) The dock's column: its own views (the panes' cards
   * and hosts) are never the tool column, however wide it is dragged (counted as the left chrome,
   * the widest clamp moved with the dock's own width). */
  CGFloat dock_left = size.width;
  UIView *left_from = nil; /* (Which view gave the left edge: traced when it changes.) */
  for (int pane = 0; pane < DOCK_PANE_NUM; pane++) {
    DockSlot slot;
    if (frame_dock_pane_slot(DockPane(pane), &slot)) {
      dock_left = MIN(dock_left, CGFloat(slot.x));
    }
  }
  for (UIView *sub in v.subviews) {
    /* A view stepped aside under one of Blender's popups (its alpha put away by
     * `sharit_panels.mm`) is still part of the chrome: with the splash up at launch nothing had
     * been published yet, and the view's text and gizmo sat under the top row. */
    const bool stepped_aside = native_view_stepped_aside(sub);
    if (sub.hidden || (sub.alpha < 0.01 && !stepped_aside) || sub == _puck || sub == _scene_rail ||
        sub == _drawer_handle || [sub isKindOfClass:SHEdgeGlow.class] || /* (A light: rule 31.) */
        sub == _shelf_view || sub == _redo_button ||
        sub == _drawer_header_bar || sub == _main_bar || sub == _status_row)
    {
      /* (The drawer's handle and the shelf in its slot: the bottom, not a column. Nor is the
       * reports row, centred at the bottom (11-29): shown, or stepped aside under a popup, its
       * right end was taken for the tool column's, and the view's text jumped from beside the
       * column to right of the window's middle while a menu or Search was open.) */
      continue;
    }
    const CGRect f = sub.frame;
    if (CGRectIsEmpty(f)) {
      continue;
    }
    if (sub != _tab_rail && CGRectGetMaxY(f) <= safe_top + k_top_row + k_group + 30.0) {
      top = MAX(top, CGRectGetMaxY(f));
    }
    else if (sub != _tab_rail && sub != _right_column && CGRectGetMidX(f) < view_middle &&
             CGRectGetMinX(f) < dock_left - 0.5)
    {
      if (CGRectGetMaxX(f) > left) {
        left = CGRectGetMaxX(f);
        left_from = sub;
      }
    }
    else {
      right_min = MIN(right_min, CGRectGetMinX(f));
    }
  }
  /* The dock fills the room between them, with the groups' 10 pt spacing. */
  if (_right_column && top > 0.0) {
    frame_set_dock_bounds(float(top + 10.0), float(CGRectGetMinX(_right_column.frame) - 10.0));
  }
  /* No margin of SHARiT's own: Blender keeps its overlays 12-14 pt in from the visible edge
   * (the gizmo's and the view text's own offsets), which matches the spacing the native controls
   * keep from each other (an extra 8 pt left them 22-27 pt away, uneven). */
  constexpr CGFloat margin = 0.0;
  {
    /* -=S=- (editors, 12-21) What gave the chrome's left edge, when it changes (the widest dock
     * column is clamped from it; sculpt saw it at 26 instead of the tool column's 66.5). */
    static CGFloat last_left = -1.0;
    if (fabs(left - last_left) > 0.5) {
      last_left = left;
      trace("chrome: left %.1f from %s %s (%.1f,%.1f %.1fx%.1f)", double(left),
            left_from ? NSStringFromClass(left_from.class).UTF8String : "none",
            left_from.accessibilityIdentifier ? left_from.accessibilityIdentifier.UTF8String : "",
            double(left_from.frame.origin.x), double(left_from.frame.origin.y),
            double(left_from.frame.size.width), double(left_from.frame.size.height));
    }
  }
  {
    /* -=S=- (editors, 12-21, sculpt's finding, rule 14) The tool column's own right edge, for the
     * widest dock column: the scan above reads the panes' places of the last pass, so while the
     * column widens its cards stood left of the old edge and counted as the left chrome (the
     * widest clamp then fell under 300 pt). Taken from the column's own views, nothing else. */
    CGFloat tools_right = 0.0;
    for (UIView *col : {(UIView *)_tools_glass, (UIView *)_tools_toggle_glass}) {
      if (col && col.window && !col.hidden && col.alpha > 0.01) {
        tools_right = MAX(tools_right, CGRectGetMaxX([col convertRect:col.bounds toView:v]));
      }
    }
    frame_set_viewport_left(float(tools_right));
  }
  frame_set_chrome(float(top + margin),
                   float(left + margin),
                   right_min < size.width ? float(right_min - margin) : 0.0f);
}

/** SHARiT (editors, 12-05): the tool column open or folded into its Tools button (the user's,
 * 12-05; the master's rules: the button toggles, picking a tool leaves the column as it is, the
 * state is kept across launches). Folded, the column's sections are hidden (out of the
 * accessibility tree, not touchable) and its room stays as it was, so Undo and Redo don't move.
 *
 * The morph (Apple's Liquid Glass, as its glass shapes merge and split in one
 * `UIGlassContainerEffect`): unfolding, each section starts gathered into the button (moved onto
 * it and squashed to its height), its glass not yet there, and springs to its place while its
 * glass materializes; folding is the same backwards. The system's spring with no bounce (HIG,
 * Motion: no more than the system's). Under Reduce Motion a cross-fade, nothing moves. */
- (void)sk_setToolsOpen:(BOOL)open animated:(BOOL)animated
{
  const BOOL changed = _tools_open != open;
  _tools_open = open;
  _tools_toggle.accessibilityValue = open ? @"expanded" : @"collapsed";
  if ([_tools_toggle isKindOfClass:SHToolsButton.class]) {
    ((SHToolsButton *)_tools_toggle).value = open;
  }
  /* Open: the accent glow behind the white toolbox, as behind the tool in use (12-06). */
  tool_lit(_tools_toggle, open);
  SHToolScrollView *scroll = (SHToolScrollView *)_tool_scroll;
  NSArray<UIView *> *sections = [_tool_column.arrangedSubviews copy];
  void (^settle)(void) = ^{
    for (UIView *s in sections) {
      s.transform = CGAffineTransformIdentity;
      if ([s isKindOfClass:SKGlassView.class]) {
        [(SKGlassView *)s setMaterialized:YES animated:NO];
        ((SKGlassView *)s).contentView.alpha = 1.0;
      }
    }
    scroll.sk_morphing = NO;
    scroll.clipsToBounds = YES;
    self->_tools_merge.sk_merging = NO;
    scroll.hidden = !self->_tools_open;
    [scroll setNeedsLayout];
  };
  if (!animated || _view.window == nil || sections.count == 0 || (!changed && scroll.hidden == !open))
  {
    settle();
    return;
  }
  if (SKTheme.reduceMotion) {
    [UIView transitionWithView:_tools_glass
                      duration:0.25
                       options:UIViewAnimationOptionTransitionCrossDissolve |
                               UIViewAnimationOptionBeginFromCurrentState
                    animations:^{
                      scroll.hidden = !open;
                    }
                    completion:^(BOOL) {
                      settle();
                    }];
    return;
  }
  [_view layoutIfNeeded];
  /* Each section's transform that lays it on the button: the same width, the button's height,
   * the button's centre. (In the column's coordinates: transforms are about the centre.) */
  const CGRect button = [_tools_toggle_glass convertRect:_tools_toggle_glass.bounds
                                                  toView:_tool_column];
  auto gathered = [&](UIView *s) {
    const CGRect r = s.frame;
    const CGFloat sy = r.size.height > 1.0 ? button.size.height / r.size.height : 1.0;
    return CGAffineTransformScale(
        CGAffineTransformMakeTranslation(0.0, CGRectGetMidY(button) - CGRectGetMidY(r)), 1.0, sy);
  };
  std::vector<CGAffineTransform> to_button;
  for (UIView *s in sections) {
    to_button.push_back(gathered(s));
  }
  scroll.sk_morphing = YES;
  scroll.clipsToBounds = NO;
  scroll.layer.mask = nil;
  _tools_merge.sk_merging = YES;
  if (open) {
    scroll.hidden = NO;
    for (NSUInteger i = 0; i < sections.count; i++) {
      UIView *s = sections[i];
      s.transform = to_button[i];
      if ([s isKindOfClass:SKGlassView.class]) {
        [(SKGlassView *)s setMaterialized:NO animated:NO];
        ((SKGlassView *)s).contentView.alpha = 0.0;
      }
    }
  }
  /* (Copied into the block: the vector is this call's.) */
  const std::vector<CGAffineTransform> targets = to_button;
  [UIView animateWithSpringDuration:0.45
      bounce:0.0
      initialSpringVelocity:0.0
      delay:0.0
      options:UIViewAnimationOptionBeginFromCurrentState | UIViewAnimationOptionAllowUserInteraction
      animations:^{
        for (NSUInteger i = 0; i < sections.count; i++) {
          UIView *s = sections[i];
          s.transform = open ? CGAffineTransformIdentity : targets[i];
          if ([s isKindOfClass:SKGlassView.class]) {
            /* (The effect set inside the animation: the system's materialize and dissolve.) */
            [(SKGlassView *)s setMaterialized:open animated:NO];
            ((SKGlassView *)s).contentView.alpha = open ? 1.0 : 0.0;
          }
        }
      }
      completion:^(BOOL) {
        settle();
      }];
}

/** A vertical glass column (the tool column, undo and redo). */
- (SKGlassView *)sk_column:(UIStackView *)stack
{
  return blender::ed::sharit::touch_column_glass(stack);
}

SKGlassView *blender::ed::sharit::touch_column_glass(UIStackView *stack)
{
  /* -=S=- (12-09) The section's corner, #SKSectionCornerRadius: one for every glass group. */
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleClear
                                                    shape:SKGlassShapeSection];
  stack.translatesAutoresizingMaskIntoConstraints = NO;
  [glass.contentView addSubview:stack];
  [NSLayoutConstraint activateConstraints:@[
    [stack.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor constant:3.0],
    [stack.trailingAnchor constraintEqualToAnchor:glass.contentView.trailingAnchor constant:-3.0],
    [stack.topAnchor constraintEqualToAnchor:glass.contentView.topAnchor constant:3.0],
    [stack.bottomAnchor constraintEqualToAnchor:glass.contentView.bottomAnchor constant:-3.0],
  ]];
  glass.translatesAutoresizingMaskIntoConstraints = NO;
  return glass;
}

SKToggleButton *blender::ed::sharit::touch_column_toggle(NSString *icon, NSString *name)
{
  SKToggleButton *b = [SKToggleButton buttonWithTitle:nil icon:icon style:SKButtonStyleBareIcon];
  b.accessibilityLabel = name;
  b.tooltip = name;
  b.dragToggleEnabled = NO;
  [b.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [b.heightAnchor constraintEqualToConstant:38.0].active = YES;
  return b;
}

CGFloat blender::ed::sharit::touch_right_column_top()
{
  /* The tool column's top, which the right column's is (`sk_build`): under the top row, a
   * gap, the groups' row and another gap. */
  return k_top_row + k_gap + k_group + k_gap;
}

/** The Properties editor in the dock, as an RNA pointer to its space. */
PointerRNA blender::ed::sharit::touch_layout_private::dock_properties_ptr(ScrArea **r_area)
{
  ScrArea *area = frame_dock_area(SPACE_PROPERTIES, nullptr);
  if (r_area) {
    *r_area = area;
  }
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (!area || !screen) {
    return PointerRNA();
  }
  return RNA_pointer_create_discrete(&screen->id, RNA_SpaceProperties, area->spacedata.first());
}

/** Properties' scene tabs: one rail button between them, the one shown last
 * remembered. */
static const std::vector<std::string> &scene_tabs()
{
  static const std::vector<std::string> tabs = {
      "RENDER", "OUTPUT", "SCENE", "VIEW_LAYER", "COMPOSITOR", "WORLD"};
  return tabs;
}
bool blender::ed::sharit::touch_layout_private::is_scene_tab(const std::string &id)
{
  const std::vector<std::string> &tabs = scene_tabs();
  return std::find(tabs.begin(), tabs.end(), id) != tabs.end();
}
static const char *k_scene_group = "SHARIT_SCENE";
bool blender::ed::sharit::touch_layout_private::is_scene_tab_first(const std::string &id)
{
  return id == scene_tabs().front();
}
static std::string g_last_scene_tab = "RENDER";
/** The strip over Properties for the scene tabs: 44 pt and the groups' 8 pt below it. */
static constexpr CGFloat k_scene_strip = 52.0;


static void set_properties_tab(const std::string &tab)
{
  /* (interface, with editors, 12-08) A Properties tab: no add-on's sidebar category any more. */
  addon_sidebar_native_clear();
  enqueue_edit(nullptr, [tab](bContext *C) {
    ScrArea *area = nullptr;
    PointerRNA ptr = dock_properties_ptr(&area);
    if (ptr.data == nullptr) {
      return;
    }
    set_enum_identifier(C, ptr, "context", tab.c_str());
    ED_area_tag_redraw(area);
  });
}

- (void)sk_tabPicked
{
  const NSInteger i = _tab_rail.selectedIndex;
  if (i < 0 || size_t(i) >= _tab_ids.size() || _tab_ids[size_t(i)].empty()) {
    return;
  }
  std::string tab = _tab_ids[size_t(i)];
  if (tab == k_scene_group) {
    /* The scene tab shown last (if Blender offers it now), else the first. */
    tab = std::find(_scene_ids.begin(), _scene_ids.end(), g_last_scene_tab) != _scene_ids.end() ?
              g_last_scene_tab :
              (_scene_ids.empty() ? std::string("SCENE") : _scene_ids.front());
  }
  set_properties_tab(tab);
}

- (void)sk_sceneTabPicked:(NSInteger)i
{
  if (i < 0 || size_t(i) >= _scene_ids.size()) {
    return;
  }
  _scene_rail.selectedIndex = i;
  g_last_scene_tab = _scene_ids[size_t(i)];
  set_properties_tab(g_last_scene_tab);
}

/** Development (overlap check): what is wrong with the scene tabs while one shows; nil: nothing.
 * One Scene button in the rail (selected), and the strip over Properties with every scene tab
 * Blender offers, each with its name. */
- (NSString *)sk_sceneTabProblem
{
  NSInteger scene_buttons = 0, scene_at = -1;
  for (size_t i = 0; i < _tab_ids.size(); i++) {
    if (_tab_ids[i] == k_scene_group) {
      scene_buttons++;
      scene_at = NSInteger(i);
    }
    else if (is_scene_tab(_tab_ids[i])) {
      return @"a scene tab has its own rail button";
    }
  }
  if (scene_buttons != 1) {
    return [NSString stringWithFormat:@"%ld Scene buttons in the rail", long(scene_buttons)];
  }
  if (_tab_rail.selectedIndex != scene_at) {
    return @"the rail's Scene button isn't the selected one";
  }
  if (_scene_rail.hidden || _scene_ids.size() < 2 || _scene_rail.items.count != _scene_ids.size()) {
    return [NSString stringWithFormat:@"the strip is %s with %lu tabs",
                                      _scene_rail.hidden ? "hidden" : "shown",
                                      (unsigned long)_scene_rail.items.count];
  }
  for (SKEnumItem *item in _scene_rail.items) {
    if (item.name.length == 0) {
      return @"a strip tab has no name";
    }
  }
  if (_scene_rail.selectedIndex < 0) {
    return @"no strip tab is selected";
  }
  rcti rect;
  if (frame_dock_area(SPACE_PROPERTIES, &rect) == nullptr) {
    return @"Properties isn't in the dock";
  }
  return nil;
}

- (NSUInteger)sk_sceneTabCount
{
  return NSUInteger(_scene_ids.size());
}

/** -=S=- (sculpt, 12-23, UX rule 27) The dock's column moved (its edge dragged; Blender's layout has
 * just placed it): what the layout itself places there follows on this turn, places only. The full
 * refresh comes five times a second, and until this what waited for it snapped ("aspects of the
 * interface that lag far behind and snap to it"): the edge's line, Properties' tabs, the N Panel's
 * and the add-ons' panes, and what Blender is told of the chrome. (With the hosts of
 * Blender's Outliner and Properties: #dock_moved.) */
- (void)sk_dockFollows
{
  /* (Rule 32: the drawer's own bar and divider with it, or a dock growing down as the drawer
   * is drawn down stands over them for a turn.) */
  [self sk_refreshDrawerRoom];
  [_dock_edge refresh];
  [_dock_heights refresh]; /* -=S=- (interface, 12-24, UX rule 28) */
  DockSlot slot;
  const std::pair<SKGlassView *, DockPane> panes[] = {{_sidebar_glass, DockPane::NPanel},
                                                      {_addons_glass, DockPane::Addons}};
  for (const auto &[glass, pane] : panes) {
    if (glass != nil && !glass.hidden && frame_dock_pane_slot(pane, &slot)) {
      glass.frame = CGRectMake(slot.x, slot.y, slot.width, slot.height);
    }
  }
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  UIWindow *uiwin = blender_window();
  rcti rect;
  if (win && uiwin && frame_dock_area(SPACE_PROPERTIES, &rect) != nullptr) {
    /* (As #sk_refreshDockWithContext: places them. The layout is done: the rectangle is the new
     * one, made with the strip's room as last asked. Rule 32: the drawer drawn up under the pane
     * left the tabs at their old height over it for up to 0.2 s.) */
    const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / MAX(uiwin.bounds.size.width, 1.0);
    const CGFloat x = CGFloat(rect.xmin) / s;
    _dock_top = CGFloat(WM_window_native_pixel_y(win) - rect.ymax) / s - _strip_asked;
    _dock_height = CGFloat(BLI_rcti_size_y(&rect)) / s + _strip_asked;
    if (!_tab_rail.hidden) {
      CGRect f = _tab_rail.frame;
      f.origin = CGPointMake(x - 8.0 - f.size.width, _dock_top);
      f.size.height = MIN(CGFloat(_tab_ids.size()) * 44.0 + 12.0, _dock_height);
      _tab_rail.frame = f;
      if (_tab_rail_glow.lit) {
        [_tab_rail_glow setRim:f side:CGRectMinXEdge];
      }
    }
    if (!_scene_rail.hidden) {
      _scene_rail.frame = CGRectMake(x, _dock_top, CGFloat(BLI_rcti_size_x(&rect)) / s, 44.0);
    }
  }
  [self sk_publishChrome];
}

/** -=S=- (sculpt, 12-23, UX rule 32) */
- (void)sk_tabRailScrolls:(BOOL)moving
{
  if (moving) {
    [_tab_rail_glow setRim:_tab_rail.frame side:CGRectMinXEdge];
  }
  _tab_rail_glow.lit = moving && !_tab_rail.hidden;
}

/** The tab rail beside the dock's Properties: Blender's tabs for this context (the scene ones as
 * one button), the current one selected; with a scene tab shown, the strip of scene tabs over
 * Properties. Their places follow the area's run-time rectangle. */
- (void)sk_refreshDockWithContext:(bContext *)C window:(wmWindow *)win
{
  if (!taps_pending(SPACE_OUTLINER)) { /* (rule 22 r2: not while a tap waits.) */
    _outliner_button.value = frame_dock_part_open(SPACE_OUTLINER);
  }
  if (!taps_pending(SPACE_PROPERTIES)) {
    _properties_button.value = frame_dock_part_open(SPACE_PROPERTIES);
  }
  [_dock_edge refresh]; /* (sculpt, 12-21) The column's edge follows it. */
  [_dock_heights refresh]; /* -=S=- (interface, 12-24, UX rule 28) */
  rcti rect;
  ScrArea *area = frame_dock_area(SPACE_PROPERTIES, &rect);
  UIWindow *uiwin = blender_window();
  if (uiwin && win) {
    frame_set_pixels_per_point(
        float(CGFloat(WM_window_native_pixel_x(win)) / MAX(uiwin.bounds.size.width, 1.0)));
  }
  if (!area || !uiwin || !win) {
    _tab_rail.hidden = YES;
    _scene_rail.hidden = YES;
    frame_set_dock_properties_top(0.0f);
    _strip_asked = 0.0;
    _dock_place_known = NO;
    return;
  }
  const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / MAX(uiwin.bounds.size.width, 1.0);
  PointerRNA ptr = dock_properties_ptr(nullptr);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "context");
  const EnumPropertyItem *items_c = nullptr;
  int count = 0;
  bool free_items = false;
  RNA_property_enum_items(C, &ptr, prop, &items_c, &count, &free_items);
  const int current = RNA_property_enum_get(&ptr, prop);
  std::vector<std::string> ids, scene_ids;
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  NSMutableArray<SKEnumItem *> *scene_items = [NSMutableArray array];
  NSInteger selected = -1, scene_selected = -1;
  bool current_is_scene = false;
  for (int i = 0; i < count; i++) {
    if (!items_c[i].identifier || !items_c[i].identifier[0]) {
      [items addObject:[SKEnumItem separatorWithName:nil]];
      ids.emplace_back();
      continue;
    }
    const std::string id = items_c[i].identifier;
    const std::string icon = items_c[i].icon ? icon_name(items_c[i].icon) : std::string();
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:@(items_c[i].identifier)
                                                 name:@(items_c[i].name)
                                                 icon:icon.empty() ? nil : ns(icon)];
    if (is_scene_tab(id)) {
      if (items_c[i].value == current) {
        scene_selected = NSInteger(scene_ids.size());
        current_is_scene = true;
        g_last_scene_tab = id;
      }
      [scene_items addObject:item];
      scene_ids.push_back(id);
      /* The rail's one Scene button, where the first scene tab was. */
      if (std::find(ids.begin(), ids.end(), k_scene_group) == ids.end()) {
        [items addObject:[SKEnumItem itemWithIdentifier:@(k_scene_group)
                                                   name:@"Scene"
                                                   icon:@"SCENE_DATA"]];
        ids.emplace_back(k_scene_group);
      }
      continue;
    }
    [items addObject:item];
    if (items_c[i].value == current) {
      selected = NSInteger(ids.size());
    }
    ids.push_back(id);
  }
  if (free_items) {
    MEM_delete(const_cast<EnumPropertyItem *>(items_c));
  }
  /* -=S=- (editors, 12-13: the user, 12-12) The rail is Properties' own tabs only: "That bar is for
   * object properties ... It's not for add-ons." An add-on's sidebar categories are where
   * Blender's sidebar has them: the 3D view's native sidebar's More menu, another editor's
   * Blender's Sidebar (Editors list). (From 12-08 they were rail tabs after a separator too.) */
  if (current_is_scene) {
    selected = NSInteger(std::find(ids.begin(), ids.end(), k_scene_group) - ids.begin());
  }
  if (ids != _tab_ids) {
    _tab_ids = ids;
    _tab_rail.items = items;
  }
  _tab_rail.selectedIndex = selected;
  if (scene_ids != _scene_ids) {
    _scene_ids = scene_ids;
    _scene_rail.items = scene_items;
  }
  _scene_rail.selectedIndex = scene_selected;
  /* The dock's place for Properties: where the area begins, with the strip's room given back.
   * The frame gives the area its rectangle when the screen is next laid out, not when the room
   * is asked for (`frame_set_dock_properties_top` only asks for that layout), so until then the
   * rectangle read here is the one before: it is taken with the room it was made with, and not
   * at all while the screen waits for its layout. (Taken with the room just asked for, the rail
   * and the strip were one strip's height too high for the frames in between, on the way into
   * a scene tab, and too low on the way out: "the whole UI jumps up and back down".) */
  const int win_h = WM_window_native_pixel_y(win);
  const bScreen *screen = WM_window_get_active_screen(win);
  const bool waits = screen != nullptr && screen->do_refresh;
  /* (A screen that asks for a layout on every pass would hold the rail still for good: after
   * half a second the rectangle is taken as it is.) */
  _stale_refreshes = waits ? _stale_refreshes + 1 : 0;
  if (!waits || !_dock_place_known || _stale_refreshes > 30) {
    _dock_top = CGFloat(win_h - rect.ymax) / s - _strip_asked;
    _dock_height = CGFloat(BLI_rcti_size_y(&rect)) / s + _strip_asked;
    _dock_place_known = YES;
  }
  /* The strip over Properties while a scene tab shows (the area makes room for it). */
  const CGFloat strip_wanted = current_is_scene ? k_scene_strip : 0.0;
  const bool room_changes = strip_wanted != _strip_asked;
  frame_set_dock_properties_top(float(strip_wanted));
  _strip_asked = strip_wanted;

  const CGFloat x = CGFloat(rect.xmin) / s;
  const CGFloat area_w = CGFloat(BLI_rcti_size_x(&rect)) / s;
  const CGFloat strip_top = _dock_top;
  if (current_is_scene) {
    _scene_rail.frame = CGRectMake(x, strip_top, area_w, 44.0);
    /* It appears when the area has made its room (not over the rows above it meanwhile). */
    if (!(room_changes || waits) || !_scene_rail.hidden) {
      _scene_rail.hidden = NO;
    }
  }
  else {
    _scene_rail.hidden = YES;
  }
  /* 44 pt per tab (Touch density), 52 pt wide, no taller than Properties (and its strip). */
  const CGFloat width = 52.0;
  const CGFloat height = MIN(CGFloat(items.count) * 44.0 + 12.0, _dock_height);
  _tab_rail.frame = CGRectMake(x - 8.0 - width, strip_top, width, height);
  _tab_rail.hidden = NO;
}

/** The column for the 3D view's mode: one button per tool or group of Blender's own list (read
 * again when the mode changes), a group showing its tool in use; the active tool lit. */
- (void)sk_rebuildToolsWithContext:(bContext *)C activeTool:(const std::string &)active_tool
{
  /* -=S=- (editors, 12-11) The tool view's mode: the 3D view's, or the main Image Editor's. */
  const bool tool_view = tool_view_area(C) != nullptr;
  std::string mode = tool_view ? tool_view_mode(C) : std::string();
  if (mode != _tools_mode || !_tools_read) {
    _tools_mode = mode;
    _mode_tools = tool_view ? mode_tools(C, &mode) : std::vector<ModeTool>();
    _tools_read = !_mode_tools.empty() || !tool_view;
    for (UIView *v in [_tool_column.arrangedSubviews copy]) {
      [_tool_column removeArrangedSubview:v];
      [v removeFromSuperview];
    }
    [_tool_buttons removeAllObjects];
    __weak SHTouchLayout *weak_self = self;
    /* The column's sections, as Blender's toolbar breaks at the separators (None) of the list
     * `tools_from_context` gives for the mode (the user, 11-27: the same "section breakup ... as
     * stock blender"): each section its own glass group, the undo group's gap between them. */
    __block UIStackView *section = nil;
    const CGFloat icon_scale = k_desktop_tool_icon /
                               MAX(1.0, [SKTheme iconSizeForTraits:_tool_column.traitCollection] *
                                            1.45);
    void (^add_row)(SKButton *, bool) = ^(SKButton *b, bool new_section) {
      if (section == nil || new_section) {
        section = [[UIStackView alloc] initWithArrangedSubviews:@[]];
        section.axis = UILayoutConstraintAxisVertical;
        section.spacing = k_tool_gap;
        section.accessibilityIdentifier = @"tool-section";
        [self->_tool_column addArrangedSubview:[self sk_column:section]];
      }
      [self sk_wideRow:b iconScale:icon_scale];
      [section addArrangedSubview:b];
    };
    if (const char *shelf = mode_brush_shelf(mode)) {
      /* The mode's brushes: Blender's brush asset popup (its own drawing, for now). */
      const std::string name = shelf;
      SKButton *b = [self sk_icon:@"BRUSH_DATA" name:@"Brushes" action:^(SKButton *button) {
        [weak_self sk_openBrushes:button shelf:name];
      }];
      b.accessibilityIdentifier = @"brushes";
      b.tag = -1;
      add_row(b, true); /* (The mode's brushes: a section of their own, above the tools.) */
    }
    int last_group = -1;
    bool section_break = true;
    for (const ModeTool &tool : _mode_tools) {
      if (tool.separator) {
        section_break = true;
        continue;
      }
      if (tool.group == last_group) {
        continue;
      }
      last_group = tool.group;
      const int group = tool.group;
      SKButton *b = [self sk_icon:ns("tool:" + std::to_string(tool.icon))
                             name:ns(tool.label)
                           action:^(SKButton *button) {
                             [weak_self sk_toolTapped:button];
                           }];
      b.tag = group;
      b.accessibilityIdentifier = ns(tool.idname);
      int members = 0;
      for (const ModeTool &t : _mode_tools) {
        members += (!t.separator && t.group == group) ? 1 : 0;
      }
      if (members > 1) {
        UILongPressGestureRecognizer *hold = [[UILongPressGestureRecognizer alloc] init];
        [hold addTarget:self action:@selector(sk_toolHold:)];
        [b addGestureRecognizer:hold];
        [self sk_groupMark:b];
      }
      [_tool_buttons addObject:b];
      add_row(b, section_break);
      section_break = false;
    }
    trace("touch layout: %d tools in %d buttons for mode %s", int(_mode_tools.size()),
          int(_tool_buttons.count), mode.c_str());
  }
  /* The tool in use's toolbar icon, for the Tool tab's active tool header. */
  g_active_tool_icon = 0;
  g_active_tool_label.clear();
  for (const ModeTool &t : _mode_tools) {
    if (!t.separator && t.idname == active_tool) {
      g_active_tool_icon = t.icon;
      g_active_tool_label = t.label;
    }
  }
  /* SHARiT (editors, 11-30): Blender's group memory, written for the tool in use and read for
   * the others, as its toolbar's draw does; again when the mode, the tool or its drag's fallback
   * (the Tool tab's Drag) changes. */
  {
    std::string fallback;
    if (bToolRef *tref = tool_view_ref(C)) { /* -=S=- (editors, 12-11) */
      fallback = tref->idname_fallback;
    }
    const std::string key = _tools_mode + "\t" + active_tool + "\t" + fallback;
    if (key != _tools_memory_key && !_mode_tools.empty()) {
      _tools_memory_key = key;
      _tools_memory = tool_group_memory_sync(C, active_tool);
    }
  }
  /* The tool in use: its group's button shows it (as Blender's toolbar does) and is lit. */
  for (SKButton *b in _tool_buttons) {
    const ModeTool *face = nullptr, *first = nullptr;
    for (const ModeTool &t : _mode_tools) {
      if (t.separator || t.group != int(b.tag)) {
        continue;
      }
      first = first ? first : &t;
      if (t.idname == active_tool) {
        face = &t;
      }
    }
    const bool on = face != nullptr;
    if (face == nullptr && first != nullptr) {
      /* SHARiT (editors, 11-30): not in use: the tool Blender's group memory gives, as its
       * toolbar shows it (the one a gizmo tool's drag runs, for the select group). */
      const auto remembered = _tools_memory.find(first->idname);
      if (remembered != _tools_memory.end()) {
        for (const ModeTool &t : _mode_tools) {
          if (!t.separator && t.group == int(b.tag) && t.idname == remembered->second) {
            face = &t;
          }
        }
      }
    }
    if (face == nullptr) {
      /* Not in use: the tool it showed last, else the group's first. */
      const std::string shown = b.accessibilityIdentifier.UTF8String;
      for (const ModeTool &t : _mode_tools) {
        if (!t.separator && t.group == int(b.tag) && t.idname == shown) {
          face = &t;
        }
      }
      face = face ? face : first;
    }
    if (face != nullptr) {
      NSString *icon = ns("tool:" + std::to_string(face->icon));
      if (![b.icon isEqualToString:icon]) {
        b.icon = icon;
        b.accessibilityIdentifier = ns(face->idname);
        b.accessibilityLabel = ns(face->label);
        b.tooltip = ns(face->label);
      }
    }
    if (b.selected != on) {
      b.selected = on;
      if (on) {
        /* Into view, once the column is laid out for the mode. */
        __weak SKButton *weak_b = b;
        __weak UIScrollView *weak_scroll = _tool_scroll;
        dispatch_async(dispatch_get_main_queue(), ^{
          SKButton *button = weak_b;
          UIScrollView *scroll = weak_scroll;
          if (button && scroll && button.superview) {
            [scroll layoutIfNeeded];
            [scroll scrollRectToVisible:CGRectInset(button.frame, 0.0, -8.0) animated:YES];
          }
        });
      }
      /* Lit: its icon white on an accent glow behind glass (#tool_lit; 12-06, it was a solid
       * accent square, which stays under Reduce Transparency and Increase Contrast). */
      tool_lit(b, on);
    }
  }
}

/** Development (mode measure): the column against Blender's list: how many tools and groups
 * Blender lists, how many buttons the column has; nil when every group has its button. */
- (NSString *)sk_toolsSummary:(BOOL *)r_ok
{
  int groups = 0, last = -1, tools = 0;
  for (const ModeTool &t : _mode_tools) {
    if (t.separator) {
      continue;
    }
    tools++;
    if (t.group != last) {
      groups++;
      last = t.group;
    }
  }
  int with_icon = 0;
  for (SKButton *b in _tool_buttons) {
    with_icon += (b.icon.length > 5 && ![b.icon isEqualToString:@"tool:0"]) ? 1 : 0;
  }
  /* The column one button wide at Classic Desktop's width, the undo group under it the same width
   * and left edge with undo above redo; the mode group's left edge in line (TBL, the user 11-27). */
  /* (editors, 12-05: the column sits in the Tools button's glass container: in the view's
   * coordinates, as the others' frames are.) */
  const CGRect column = [_tools_glass convertRect:_tools_glass.bounds toView:_tools_merge.superview],
               undo = _undo_glass.frame, above = _g_mode_anchor.frame;
  CGFloat narrowest = column.size.width;
  for (SKButton *b in _tool_buttons) {
    narrowest = MIN(narrowest, b.bounds.size.width);
  }
  bool undo_above_redo = false;
  {
    NSMutableArray<UIView *> *found = [NSMutableArray array];
    std::function<void(UIView *)> walk = [&](UIView *v) {
      if ([v isKindOfClass:SKButton.class]) {
        [found addObject:v];
      }
      for (UIView *sub in v.subviews) {
        walk(sub);
      }
    };
    walk(_undo_glass);
    UIView *u = nil, *r = nil;
    for (UIView *v in found) {
      if ([v.accessibilityLabel isEqualToString:@"Undo"]) {
        u = v;
      }
      if ([v.accessibilityLabel isEqualToString:@"Redo"]) {
        r = v;
      }
    }
    undo_above_redo = u && r && [u convertRect:u.bounds toView:_view].origin.y + 1.0 <
                                     [r convertRect:r.bounds toView:_view].origin.y &&
                      fabs([u convertRect:u.bounds toView:_view].origin.x -
                           [r convertRect:r.bounds toView:_view].origin.x) < 1.0;
  }
  CGFloat squareness = 0.0; /* (The largest |width - height| of a tool button.) */
  for (SKButton *b in _tool_buttons) {
    squareness = MAX(squareness, fabs(b.bounds.size.width - b.bounds.size.height));
  }
  const bool widths = squareness <= 0.5 && fabs(column.size.width - k_tool_column_width) <= 0.5 &&
                      fabs(undo.size.width - column.size.width) < 1.0 &&
                      fabs(column.origin.x - above.origin.x) < 1.0 &&
                      fabs(undo.origin.x - column.origin.x) < 1.0 &&
                      fabs(narrowest - k_tool_button) <= 0.5 && undo_above_redo;
  /* The sections: Blender's runs between separators against the column's glass groups. */
  std::vector<int> blender_runs;
  {
    int last_g = -1;
    bool fresh = true;
    for (const ModeTool &t : _mode_tools) {
      if (t.separator) {
        fresh = true;
        continue;
      }
      if (fresh) {
        blender_runs.push_back(0);
        fresh = false;
        last_g = -1;
      }
      if (t.group != last_g) {
        blender_runs.back()++;
        last_g = t.group;
      }
    }
  }
  std::vector<int> column_runs;
  for (UIView *glass in _tool_column.arrangedSubviews) {
    int n = 0;
    std::function<void(UIView *)> count = [&](UIView *v) {
      if ([v isKindOfClass:SKButton.class] && v.tag != -1) {
        n++;
      }
      for (UIView *sub in v.subviews) {
        if (![sub isKindOfClass:SKButton.class]) {
          count(sub);
        }
        else if (sub.tag != -1) {
          n++;
        }
      }
    };
    count(glass);
    if (n > 0) {
      column_runs.push_back(n);
    }
  }
  const bool sections = column_runs == blender_runs;
  std::string runs_text;
  for (size_t i = 0; i < blender_runs.size(); i++) {
    runs_text += (i ? "," : "") + std::to_string(blender_runs[i]);
  }
  runs_text += " vs ";
  for (size_t i = 0; i < column_runs.size(); i++) {
    runs_text += (i ? "," : "") + std::to_string(column_runs[i]);
  }
  int marked = 0, holding = 0;
  for (SKButton *b in _tool_buttons) {
    bool mark = false;
    for (UIView *sub in b.subviews) {
      mark = mark || [sub.accessibilityIdentifier isEqualToString:@"group-mark"];
    }
    int members = 0;
    for (const ModeTool &t : _mode_tools) {
      members += (!t.separator && t.group == int(b.tag)) ? 1 : 0;
    }
    marked += mark ? 1 : 0;
    holding += members > 1 ? 1 : 0;
  }
  /* Classic Desktop's sizes: each tool's icon square and the rows' pitch. */
  CGFloat icon_min = 1000.0, icon_max = 0.0, pitch_min = 1000.0, pitch_max = 0.0;
  SKButton *prev = nil;
  for (SKButton *b in _tool_buttons) {
    for (UIView *sub in b.subviews) {
      if ([sub isKindOfClass:UIImageView.class] && ((UIImageView *)sub).image) {
        const CGSize size = ((UIImageView *)sub).image.size;
        icon_min = MIN(icon_min, size.width);
        icon_max = MAX(icon_max, size.width);
      }
    }
    if (prev && prev.superview == b.superview) { /* (Within a section: between them, the gap.) */
      const CGFloat pitch = CGRectGetMinY(b.frame) - CGRectGetMinY(prev.frame);
      pitch_min = MIN(pitch_min, pitch);
      pitch_max = MAX(pitch_max, pitch);
    }
    prev = b;
  }
  const bool desktop_sizes = icon_max > 0.0 && fabs(icon_min - k_desktop_tool_icon) <= 1.0 &&
                             fabs(icon_max - k_desktop_tool_icon) <= 1.0 &&
                             (pitch_max == 0.0 ||
                              (fabs(pitch_min - k_desktop_tool_pitch) <= 1.0 &&
                               fabs(pitch_max - k_desktop_tool_pitch) <= 1.0));
  *r_ok = tools > 0 && groups == int(_tool_buttons.count) && !_tools_glass.hidden &&
          with_icon == int(_tool_buttons.count) && widths && marked == holding && desktop_sizes &&
          sections;
  return [NSString stringWithFormat:@"mode %s: Blender lists %d tools in %d groups; the native "
                                    @"column has %d buttons (%d with Blender's icon), %s; "
                                    @"widths: mode group %.0f, column %.0f, undo %.0f, narrowest "
                                    @"row %.0f, left edges %.0f %.0f %.0f (%s); %d of %d group "
                                    @"buttons have the corner mark; icons %.1f..%.1f pt, rows "
                                    @"%.1f..%.1f pt apart (Classic Desktop: %.1f and %.1f, %s); "
                                    @"column %.0f pt of tools in %.0f pt (%s); sections %s (%s)",
                                    _tools_mode.c_str(), tools, groups, int(_tool_buttons.count),
                                    with_icon, _tools_glass.hidden ? "hidden" : "shown",
                                    above.size.width, column.size.width, undo.size.width,
                                    narrowest, above.origin.x, column.origin.x, undo.origin.x,
                                    widths ? "square buttons, the glass their width and insets, undo above redo" :
                                             "NOT as asked",
                                    marked, holding, icon_max > 0.0 ? icon_min : 0.0, icon_max,
                                    prev && _tool_buttons.count > 1 ? pitch_min : 0.0, pitch_max,
                                    k_desktop_tool_icon, k_desktop_tool_pitch,
                                    desktop_sizes ? "the same" : "NOT the same",
                                    _tool_scroll.contentSize.height,
                                    _tool_scroll.bounds.size.height,
                                    _tool_scroll.contentSize.height >
                                            _tool_scroll.bounds.size.height + 1.0 ?
                                        "scrolls: a drag from a button scrolls; half of the next "
                                        "row shows at the cut-off edge" :
                                        "all in view",
                                    runs_text.c_str(), sections ? "as Blender's" : "NOT as Blender's"];
}

/** Development (mode measure): every element of the top row lies inside the row (and the window
 * and its safe area), and the groups under the row all start the same gap below it. */
- (NSString *)sk_topRowSummary:(BOOL *)r_ok
{
  [_view layoutIfNeeded];
  const CGRect row = _top_row.frame;
  const CGFloat safe_top = _view.safeAreaInsets.top;
  const CGRect inside = CGRectMake(0.0, safe_top, _view.bounds.size.width,
                                   CGRectGetMaxY(row) - safe_top);
  NSMutableArray<NSString *> *outside = [NSMutableArray array];
  int elements = 0;
  CGFloat tallest = 0.0;
  NSMutableArray<UIView *> *stack = [NSMutableArray arrayWithArray:_top_row.subviews];
  while (stack.count) {
    UIView *v = stack.lastObject;
    [stack removeLastObject];
    if (v.hidden || v.alpha < 0.01) {
      continue;
    }
    if ([v isKindOfClass:UIStackView.class]) {
      [stack addObjectsFromArray:v.subviews];
      continue;
    }
    const CGRect f = [v convertRect:v.bounds toView:_view];
    if (CGRectIsEmpty(f)) {
      continue;
    }
    elements++;
    tallest = MAX(tallest, f.size.height);
    if (!CGRectContainsRect(CGRectInset(inside, -0.5, -0.5), f)) {
      [outside addObject:[NSString stringWithFormat:@"%@ %.0f..%.0f",
                                                    v.accessibilityLabel ?: NSStringFromClass(v.class),
                                                    CGRectGetMinY(f), CGRectGetMaxY(f)]];
    }
  }
  /* The first row under it: the three floating groups and whatever mode group shows. */
  CGFloat gap_min = 1000.0, gap_max = -1000.0;
  NSMutableArray<UIView *> *first_row = [NSMutableArray arrayWithArray:_view3d_groups];
  for (UIView *g in @[ _g_edit, _g_gp_edit, _g_paint ]) {
    [first_row addObject:g];
  }
  if (_g_mode_opts) {
    [first_row addObject:_g_mode_opts];
  }
  int groups = 0;
  for (UIView *g in first_row) {
    if (g.hidden || g.alpha < 0.01 || CGRectIsEmpty(g.frame)) {
      continue;
    }
    const CGFloat gap = CGRectGetMinY(g.frame) - CGRectGetMaxY(row);
    gap_min = MIN(gap_min, gap);
    gap_max = MAX(gap_max, gap);
    groups++;
  }
  const bool gaps = groups > 0 && fabs(gap_min - k_gap) < 0.6 && fabs(gap_max - k_gap) < 0.6;
  /* Side by side: no two of the first row's groups closer than the gap. */
  NSMutableArray<UIView *> *shown = [NSMutableArray array];
  for (UIView *g in first_row) {
    if (!g.hidden && g.alpha >= 0.01 && !CGRectIsEmpty(g.frame)) {
      [shown addObject:g];
    }
  }
  [shown sortUsingComparator:^NSComparisonResult(UIView *a, UIView *b) {
    return CGRectGetMinX(a.frame) < CGRectGetMinX(b.frame) ? NSOrderedAscending : NSOrderedDescending;
  }];
  CGFloat closest = 1000.0;
  for (NSUInteger i = 1; i < shown.count; i++) {
    closest = MIN(closest, CGRectGetMinX(shown[i].frame) - CGRectGetMaxX(shown[i - 1].frame));
  }
  const bool apart = shown.count < 2 || closest >= k_gap - 0.6;
  /* The row's icon buttons: every one as tall as the workspace button, every
   * glyph but the S mark's the same size. */
  int icons = 0, short_buttons = 0;
  CGFloat glyph_min = 1000.0, glyph_max = 0.0;
  NSMutableArray<UIView *> *walk = [NSMutableArray arrayWithArray:_top_row.subviews];
  while (walk.count) {
    UIView *v = walk.lastObject;
    [walk removeLastObject];
    if ([v isKindOfClass:SKButton.class] && v != _workspaceButton) {
      SKButton *b = (SKButton *)v;
      icons++;
      short_buttons += fabs(b.bounds.size.height - _workspaceButton.bounds.size.height) > 0.5 ? 1 : 0;
      if (![b.accessibilityLabel isEqualToString:@"S"]) {
        for (UIView *sub in b.subviews) {
          if ([sub isKindOfClass:UIImageView.class] && ((UIImageView *)sub).image) {
            glyph_min = MIN(glyph_min, ((UIImageView *)sub).image.size.height);
            glyph_max = MAX(glyph_max, ((UIImageView *)sub).image.size.height);
          }
        }
      }
      continue;
    }
    [walk addObjectsFromArray:v.subviews];
  }
  const bool icons_ok = icons > 0 && short_buttons == 0 && glyph_max - glyph_min < 0.5;
  /* The mode's popovers (Sculpt's seven): each its own button where they fit, else all in the
   * folded Mode Options menu; either way inside the window. */
  const bool opts_shown = _g_mode_opts && !_g_mode_opts.hidden && !CGRectIsEmpty(_g_mode_opts.frame);
  const bool opts_inside = !opts_shown ||
                           (CGRectGetMinX(_g_mode_opts.frame) >= -0.5 &&
                            CGRectGetMaxX(_g_mode_opts.frame) <= _view.bounds.size.width + 0.5);
  const bool opts_ok = _mode_opts_wanted == 0 ||
                       (opts_shown && opts_inside && _mode_opts_reached == _mode_opts_wanted);
  *r_ok = outside.count == 0 && elements > 0 && gaps && apart && icons_ok && opts_ok;
  return [NSString
      stringWithFormat:@"top row %.0f..%.0f (safe area from %.0f): %d elements, the tallest %.0f "
                       @"pt, %lu outside the row%@; %d groups under it, gap %.1f to %.1f pt "
                       @"(wanted %.0f); closest two groups side by side %.1f pt apart%s; %d icon "
                       @"buttons, %d not as tall as the workspace button (%.0f pt), glyphs "
                       @"%.1f..%.1f pt; the mode's popovers: %lu of %lu reached (%s)%s",
                       CGRectGetMinY(row), CGRectGetMaxY(row), safe_top, elements, tallest,
                       (unsigned long)outside.count,
                       outside.count ? [@": " stringByAppendingString:[outside componentsJoinedByString:@", "]] : @"",
                       groups, groups ? gap_min : 0.0, groups ? gap_max : 0.0, k_gap,
                       shown.count < 2 ? 0.0 : closest, _opts_folded ? " (mode options folded)" : "",
                       icons, short_buttons, _workspaceButton.bounds.size.height,
                       glyph_max > 0.0 ? glyph_min : 0.0, glyph_max,
                       (unsigned long)_mode_opts_reached, (unsigned long)_mode_opts_wanted,
                       _opts_folded ? "folded into Mode Options" : "each its own button",
                       opts_inside ? "" : ", the group past the window's edge"];
}

/** Development (mode measure): taps the first tool button that isn't the tool in use; its tool's
 * id (empty: none to tap). */
- (NSString *)sk_scrollNote
{
  return _scroll_note;
}

- (BOOL)sk_scrollOk
{
  return _scroll_ok;
}

- (std::string)sk_toolTapForCheck:(const std::string &)active_tool
{
  /* A column longer than its room: half of the row at the cut-off edge shows; the last tool is
   * reached page by page (a finger's drag on UIKit views can't be made from here). */
  SHToolScrollView *scroll = (SHToolScrollView *)_tool_scroll;
  [scroll setContentOffset:CGPointZero animated:NO];
  [scroll layoutIfNeeded];
  const CGFloat more = scroll.contentSize.height - scroll.bounds.size.height;
  SKButton *last = _tool_buttons.lastObject;
  _scroll_note = nil;
  _scroll_ok = YES;
  if (more > 1.0 && last != nil) {
    /* At the top: the row at the cut-off edge shows in part (a quarter to three quarters). */
    CGFloat cut_part = -1.0;
    for (SKButton *b in _tool_buttons) {
      const CGRect r = [b convertRect:b.bounds toView:scroll];
      if (CGRectGetMinY(r) < CGRectGetMaxY(scroll.bounds) - 0.5 &&
          CGRectGetMaxY(r) > CGRectGetMaxY(scroll.bounds) + 0.5)
      {
        cut_part = (CGRectGetMaxY(scroll.bounds) - CGRectGetMinY(r)) / MAX(r.size.height, 1.0);
        break;
      }
    }
    const bool partial = cut_part >= 0.25 && cut_part <= 0.75;
    int pages = 0;
    while (pages < 30 && scroll.contentOffset.y < more - 1.0) {
      [scroll sk_page:1 animated:NO];
      [scroll layoutIfNeeded];
      pages++;
    }
    const bool at_end = scroll.contentOffset.y >= more - 1.0;
    const std::string id = last.accessibilityIdentifier.UTF8String;
    const CGRect in_scroll = [last convertRect:last.bounds toView:scroll];
    const bool visible = CGRectContainsRect(CGRectInset(scroll.bounds, 0.0, -1.0), in_scroll);
    /* A finger on the last tool reaches it (nothing lies over the column). */
    const CGRect in_view = [last convertRect:last.bounds toView:_view];
    UIView *hit = [_view hitTest:CGPointMake(CGRectGetMidX(in_view), CGRectGetMidY(in_view))
                       withEvent:nil];
    const bool hittable = hit != nil && [hit isDescendantOfView:last];
    /* (-=S=- 12-09: the column's cue that it scrolls is the faded edge and the glow, no
     * indicator.) */
    const bool cue = !scroll.showsVerticalScrollIndicator && scroll.layer.mask != nil;
    _scroll_ok = partial && cue && at_end && visible && hittable;
    _scroll_note = [NSString
        stringWithFormat:@"the column scrolls (%.0f pt more): at its top %.0f%% of the row at the "
                         @"cut-off edge shows (%s), its cue (no indicator, a faded edge) is %s; %d pages reach the "
                         @"end (%s); the last tool %s is %s and a finger on it %s",
                         more, cut_part * 100.0, partial ? "a partial row" : "NOT a partial row",
                         cue ? "there" : "MISSING", pages,
                         at_end ? "yes" : "NO", id.c_str(), visible ? "in view" : "NOT in view",
                         hittable ? "reaches it" : "does NOT reach it"];
    if (_scroll_ok && !last.selected && !id.empty() && id != active_tool) {
      [last sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
      return id;
    }
  }
  for (SKButton *b in _tool_buttons) {
    const std::string id = b.accessibilityIdentifier.UTF8String;
    if (!b.selected && !id.empty() && id != active_tool) {
      [b sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
      return id;
    }
  }
  return std::string();
}

/** Development (anchor check): the shown native control named `name` (its accessibility
 * label), or nil. */
- (UIControl *)sk_controlNamed:(NSString *)name
{
  NSMutableArray<UIView *> *stack = [NSMutableArray arrayWithObject:_view];
  while (stack.count) {
    UIView *v = stack.lastObject;
    [stack removeLastObject];
    if (v.hidden || v.alpha < 0.01) {
      continue;
    }
    if ([v isKindOfClass:UIControl.class] && [v.accessibilityLabel isEqualToString:name] &&
        v.window != nil)
    {
      return (UIControl *)v;
    }
    [stack addObjectsFromArray:v.subviews];
  }
  return nil;
}

/** A tap on a tool button: the tool it shows. */
- (void)sk_toolTapped:(SKButton *)button
{
  if (button.accessibilityIdentifier.length) {
    set_tool(button.accessibilityIdentifier.UTF8String);
  }
}

- (void)sk_toolHold:(UILongPressGestureRecognizer *)hold
{
  if (hold.state != UIGestureRecognizerStateBegan) {
    return;
  }
  /* The group's tools, by Blender's names (its toolbar's hold). */
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  for (const ModeTool &t : _mode_tools) {
    if (!t.separator && t.group == int(hold.view.tag)) {
      [items addObject:[SKEnumItem itemWithIdentifier:ns(t.idname)
                                                 name:ns(t.label)
                                                 icon:ns("tool:" + std::to_string(t.icon))]];
    }
  }
  [SKMenuPopover presentItems:items
                        title:nil
                     fromView:hold.view
                      handler:^(SKEnumItem *item) {
                        set_tool(item.identifier.UTF8String);
                      }];
}

/** Puck Size: the resize gesture's alternative (HIG, Accessibility: another way than a
 * gesture): a slider over the same range, the puck following live; saved as the gesture saves. */
- (void)sk_puckSizeFrom:(UIView *)source
{
  SKPuck *puck = _puck;
  if (puck == nil) {
    return;
  }
  SKNumberField *size = [[SKNumberField alloc] init];
  size.label = @"Puck Size";
  size.showsSlider = YES;
  size.precision = 0;
  size.integer = YES;
  size.step = 100.0;
  size.hardMin = puck.minimumDiameter;
  size.softMin = puck.minimumDiameter;
  size.hardMax = puck.maximumDiameter;
  size.softMax = puck.maximumDiameter;
  size.unitSuffix = @" pt";
  size.value = puck.diameter;
  __weak SKNumberField *weak_size = size;
  __weak SKPuck *weak_puck = puck;
  [size addAction:[UIAction actionWithHandler:^(UIAction *) {
          [weak_puck setDiameterAndSave:weak_size.value];
        }]
      forControlEvents:UIControlEventValueChanged];
  size.translatesAutoresizingMaskIntoConstraints = NO;
  UIView *content = [[UIView alloc] init];
  [content addSubview:size];
  [NSLayoutConstraint activateConstraints:@[
    [size.leadingAnchor constraintEqualToAnchor:content.leadingAnchor constant:16.0],
    [size.trailingAnchor constraintEqualToAnchor:content.trailingAnchor constant:-16.0],
    [size.centerYAnchor constraintEqualToAnchor:content.centerYAnchor],
    [size.heightAnchor constraintEqualToConstant:44.0],
  ]];
  [SKPopover presentContent:content
              preferredSize:CGSizeMake(300.0, 76.0)
                   fromView:source
                  onDismiss:nil];
}

/** (editors, 12-06) The Quick Menu, as the puck's key opens it (native, hung from the puck while
 * it shows): a game controller's left button (#touch_quick_menu_open). */
- (void)sk_openQuickMenu
{
  if (_puck && !_puck.hidden) {
    popups_anchor_next(_puck);
  }
  open_menu("SCREEN_MT_user_menu"); /* Quick Favorites. */
}

/** (editors, 12-07) The mode's pie, as the puck's Quick Menu key held opens it (its
 * #quickMenuHoldHandler): at the puck, or the view's middle with the puck hidden. */
- (CGPoint)sk_openQuickPie
{
  UIView *from = (_puck && !_puck.hidden) ? _puck : _view;
  const CGPoint at = [from convertPoint:CGPointMake(CGRectGetMidX(from.bounds),
                                                    CGRectGetMidY(from.bounds))
                                 toView:nil];
  popups_pie_at_next(at.x, at.y);
  queue_operator("WM_OT_call_menu_pie", {{"name", "'VIEW3D_MT_object_mode_pie'"}});
  return at;
}

/** Development (`Documents/touch_puck_request`): "resize" drives the resize as the gesture does
 * (begin, x1.5, end), "read" reports, "set:<size>" puts a size back, "restore" puts the puck
 * back at its saved place, "show"/"hide" keep it shown with a hardware keyboard or not.
 * (editors, 12-07) "controls" reports the on-screen controller over the puck: whether it shows,
 * the dot, and in the window the stick's, L1's, L2's, the puck's and Undo's frames (x y w h) and
 * the stick's travel; "collapse" / "expand" shrink the puck to its dot or back, as its tap. */
- (NSString *)sk_puckRequest:(NSString *)request
{
  if ([request isEqualToString:@"refreshes"]) {
    /* (Development: the layout's refreshes so far, whether a stroke holds them back now, and
     * the time they took, in milliseconds in all; `test_refresh_during_strokes.py`.) */
    return [NSString stringWithFormat:@"stroking=%d|count=%d|ms=%.1f", int(g_stroking),
                                      g_refreshes, g_refresh_seconds * 1000.0];
  }
  if ([request hasPrefix:@"area_sidebar:"]) {
    /* (Development, interface 12-12: the drawer editor's sidebar category in a popover from the
     * drawer bar, as editors' bar button will open it: `sharit_area_sidebar:<category>`.) */
    bContext *C = door::context();
    const MainView mv = C ? main_view(C) : MainView();
    ScrArea *drawer = mv.screen ? frame_drawer_area(mv.screen, nullptr) : nullptr;
    ARegion *region = drawer ? BKE_area_find_region_type(drawer, RGN_TYPE_WINDOW) : nullptr;
    if (region == nullptr) {
      return @"no drawer";
    }
    const std::string set = std::string("sharit_area_sidebar:") +
                            [request substringFromIndex:13].UTF8String;
    UIView *content = (__bridge_transfer UIView *)panel_popover_view_in(set.c_str(), mv.win, drawer,
                                                                         region);
    if (content == nil) {
      return @"no view";
    }
    content.accessibilityIdentifier = @"area-sidebar";
    /* -=S=- (interface, 12-12) Never taller than its popover, as the bar button's: the rest
     * scrolls (without it the host grew past the popover and its lower rows were out of reach). */
    panel_popover_height_limit((__bridge void *)content, 480.0);
    [SKPopover presentContent:content
                preferredSize:CGSizeMake(360.0, 480.0)
                     fromView:_drawer_header_bar
                    onDismiss:nil];
    return @"shown";
  }
  SKPuck *puck = _puck;
  if (puck == nil) {
    return @"no puck";
  }
  if ([request hasPrefix:@"at:"]) {
    /* -=S=- (editors, 12-23) "at:<x> <y>": its middle there (the layout's points), never saved. */
    NSArray<NSString *> *xy = [[request substringFromIndex:3] componentsSeparatedByString:@" "];
    if (xy.count == 2) {
      NSString *key = puck.positionDefaultsKey;
      puck.positionDefaultsKey = nil;
      [puck moveToCenter:CGPointMake(xy[0].doubleValue, xy[1].doubleValue) animated:NO];
      puck.positionDefaultsKey = key;
    }
    request = @"controls";
  }
  if ([request isEqualToString:@"collapse"] || [request isEqualToString:@"expand"]) {
    [puck setCollapsed:[request isEqualToString:@"collapse"] animated:NO];
    request = @"controls";
  }
  if ([request isEqualToString:@"controls"]) {
    [_view layoutIfNeeded];
    auto rect = [](CGRect r) {
      return [NSString stringWithFormat:@"%.1f %.1f %.1f %.1f", r.origin.x, r.origin.y,
                                        r.size.width, r.size.height];
    };
    NSMutableString *out = [NSMutableString stringWithFormat:@"shown=%d collapsed=%d hidden=%d",
                                                             int(puck.accessoryShown),
                                                             int(puck.collapsed),
                                                             int(puck.hidden)];
    SKPuckControls *pad = [puck.accessoryView isKindOfClass:SKPuckControls.class] ?
                              (SKPuckControls *)puck.accessoryView :
                              nil;
    if (pad) {
      NSDictionary<NSString *, NSValue *> *f = [pad framesInWindowForCheck];
      [out appendFormat:@"|stick=%@|l1=%@|l2=%@|travel=%.1f|alpha=%.2f", rect(f[@"stick"].CGRectValue),
                        rect(f[@"l1"].CGRectValue), rect(f[@"l2"].CGRectValue),
                        f[@"travel"].CGPointValue.x, pad.alpha];
      /* (12-07) What is lit (the puck's keys, then the controller's), and the thumb. */
      NSMutableArray<NSString *> *lit = [[puck litKeyNamesForCheck] mutableCopy];
      [lit addObjectsFromArray:[pad litNamesForCheck]];
      [out appendFormat:@"|lit=%@|thumb=%@",
                        [[lit componentsJoinedByString:@","] stringByReplacingOccurrencesOfString:@" "
                                                                                       withString:@"_"],
                        rect(f[@"thumb"].CGRectValue)];
      /* (editors, 12-10) The axis puck, while a transform runs: its quadrants' labels. */
      [out appendFormat:@"|axis=%d", int(pad.axisPuckShown)];
      for (NSString *k in @[ @"X", @"Y", @"Z", @"Frame" ]) {
        if (f[k]) {
          [out appendFormat:@"|%@=%@", k, rect(f[k].CGRectValue)];
        }
      }
    }
    else {
      /* -=S=- (editors, 12-23, rule 25) The Slim puck: its own keys. */
      [out appendFormat:@"|lit=%@",
                        [[[puck litKeyNamesForCheck] componentsJoinedByString:@","]
                            stringByReplacingOccurrencesOfString:@" "
                                                      withString:@"_"]];
    }
    [out appendFormat:@"|puck=%@|group=%@|undo=%@",
                      rect([puck convertRect:puck.bounds toView:nil]),
                      rect([puck.superview convertRect:puck.visibleFrame toView:nil]),
                      rect([_undo_glass convertRect:_undo_glass.bounds toView:nil])];
    return out;
  }
  const CGFloat before = puck.diameter;
  if ([request isEqualToString:@"resize"]) {
    [puck resizeBeginForCheck];
    [puck resizeScaleForCheck:1.5];
    [puck resizeEndForCheck];
  }
  else if ([request hasPrefix:@"set:"]) {
    [puck setDiameterAndSave:[request substringFromIndex:4].doubleValue];
  }
  else if ([request isEqualToString:@"show"] || [request isEqualToString:@"hide"]) {
    /* (Before 12-11 "show" kept the puck with the Mac bench's hardware keyboard, "hide" put the
     * app's rule back, which hid it on the bench: the checks that end with "hide" left whatever
     * they did to it out of sight. The app keeps it with a keyboard now, so "hide" puts it back
     * as a launch has it, its dot (run 54: an open puck left by the stick's checks pushed the
     * next modules' tools out of the column). Both still answered for the checks that send
     * them.) */
    puck.hidesWithHardwareKeyboard = NO;
    if ([request isEqualToString:@"hide"]) {
      [puck setCollapsed:YES animated:NO];
    }
  }
  else if ([request isEqualToString:@"restore"]) {
    /* Back where the user left it (the saved place, as a launch restores it): a check's resize
     * near the window's edge pushes the puck inwards to keep it on screen, and the size put back
     * doesn't bring it back (the frames check, 11-24). */
    NSString *saved = puck.positionDefaultsKey.length ?
                          [NSUserDefaults.standardUserDefaults stringForKey:puck.positionDefaultsKey] :
                          nil;
    UIView *sv = puck.superview;
    if (saved != nil && sv != nil && !CGRectIsEmpty(sv.bounds)) {
      const CGPoint n = CGPointFromString(saved);
      [puck moveToCenter:CGPointMake(n.x * sv.bounds.size.width, n.y * sv.bounds.size.height)
                animated:NO];
    }
  }
  NSString *key = [puck.positionDefaultsKey stringByAppendingString:@".diameter"];
  return [NSString stringWithFormat:@"size %.1f -> %.1f pt (min %.1f, max %.1f), saved %.1f",
                                    before, puck.diameter, puck.minimumDiameter,
                                    puck.maximumDiameter,
                                    [NSUserDefaults.standardUserDefaults doubleForKey:key]];
}

/** A top row icon: as tall as the workspace button, a little wider, its glyph scaled. */
/** The modes' glyphs (system symbols): a hand pointing down, the user's "finger out ... pointing
 * like towards the bottom", and the Apple Pencil. */
static NSString *const k_symbol_touch_mode = @"hand.point.down";
static NSString *const k_symbol_pencil_mode = @"applepencil";

/** The mode button's glyph and VoiceOver value for the mode. */
- (void)sk_showWorkMode:(bool)fingers
{
  _workModeFingers = fingers;
  /* -=S=- (sculpt, 12-20, 1.06 C6) The glyph, value and tooltip go through the Pencil's battery
   * gauge (`sharit_pencil_gauge.mm`): as given while no level is known. */
  blender::ed::sharit::pencil_gauge_show_mode(_workModeButton,
                                              fingers,
                                              fingers ? k_symbol_touch_mode : k_symbol_pencil_mode,
                                              fingers ? @"Fingers" : @"Apple Pencil",
                                              fingers ? @"Touch mode" : @"Pencil mode");
  _workModeButton.accessibilityHint =
      fingers ? @"Tap with Apple Pencil to switch to Pencil mode, or use Preferences, Input, Touch." :
                @"Switches to Touch mode.";
}

/** A press on the mode button: in Touch mode the Pencil's switches to Pencil mode and a finger's
 * says how (a short tip, gone by itself); in Pencil mode any goes back to Touch mode. At once,
 * with the row's haptic. */
- (void)sk_workModePressed
{
  SHWorkModeButton *b = _workModeButton;
  const bool by_pencil = b.pressedByPencil;
  b.pressedByPencil = NO; /* (A press without touches, VoiceOver's, is not the Pencil's.) */
  /* (VoiceOver and Switch Control can't press with a Pencil: their activation says how, in the
   * hint, and the Preferences row does it.) */
  if (_workModeFingers && !by_pencil) {
    SKTooltipContent *tip = [SKTooltipContent
        contentWithTitle:@"Tap with Apple Pencil to switch to Pencil mode"
             description:nil];
    [SKTooltip showContent:tip forView:b];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(2.5 * NSEC_PER_SEC)),
                   dispatch_get_main_queue(), ^{
                     [SKTooltip hideAnimated:YES];
                   });
    if (UIAccessibilityIsVoiceOverRunning()) {
      UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification,
                                      @"Tap with Apple Pencil to switch to Pencil mode, or use "
                                      @"Preferences, Input, Touch.");
    }
    return;
  }
  const bool fingers = !_workModeFingers;
  [self sk_showWorkMode:fingers];
  [SKHaptics play:SKHapticEventSelection
          inView:b
              at:CGPointMake(CGRectGetMidX(b.bounds), CGRectGetMidY(b.bounds))];
  enqueue_edit(nullptr, [fingers](bContext *C2) {
    work_with_set(C2, fingers ? "FINGERS" : "PENCIL");
  });
}

/** -=S=- (render, 12-25, UX rule 49) The Pencil drew in Touch mode, so it is Pencil mode now. */
- (void)sk_pencilModeBegan
{
  SHWorkModeButton *b = _workModeButton;
  [self sk_showWorkMode:false];
  [SKHaptics play:SKHapticEventSelection
          inView:b
              at:CGPointMake(CGRectGetMidX(b.bounds), CGRectGetMidY(b.bounds))];
  [SKTooltip showContent:[SKTooltipContent contentWithTitle:@"Pencil mode" description:nil]
                 forView:b];
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(2.0 * NSEC_PER_SEC)),
                 dispatch_get_main_queue(), ^{
                   [SKTooltip hideAnimated:YES];
                 });
  if (UIAccessibilityIsVoiceOverRunning()) {
    UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, @"Pencil mode");
  }
}

- (void)sk_topIcon:(SKButton *)b scale:(CGFloat)scale
{
  for (NSLayoutConstraint *c in b.constraints) {
    if (c.firstItem == b && c.secondItem == nil) {
      c.constant = c.firstAttribute == NSLayoutAttributeWidth ? k_top_icon_width : k_top_item;
    }
  }
  b.iconScale = scale;
}

/** One end of the top row: its icons in a Liquid Glass group as tall as the workspace button
 * (no inner padding: the buttons are the group's height); the section's corners (-=S=- 12-09). */
- (UIView *)sk_topGroup:(UIStackView *)items
{
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular
                                                    shape:SKGlassShapeSection];
  items.axis = UILayoutConstraintAxisHorizontal;
  items.spacing = 0.0;
  items.alignment = UIStackViewAlignmentCenter;
  items.translatesAutoresizingMaskIntoConstraints = NO;
  [glass.contentView addSubview:items];
  [NSLayoutConstraint activateConstraints:@[
    [items.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor constant:4.0],
    [items.trailingAnchor constraintEqualToAnchor:glass.contentView.trailingAnchor constant:-4.0],
    [items.topAnchor constraintEqualToAnchor:glass.contentView.topAnchor],
    [items.bottomAnchor constraintEqualToAnchor:glass.contentView.bottomAnchor],
    [glass.heightAnchor constraintEqualToConstant:k_top_item],
  ]];
  glass.translatesAutoresizingMaskIntoConstraints = NO;
  return glass;
}

/** A glass group (the section's 15 pt corners, #SKGlassShapeSection; 3 pt padding) holding
 * `items` in a row. */
- (SKGlassView *)sk_group:(NSArray<UIView *> *)items
{
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleClear
                                                    shape:SKGlassShapeSection];
  UIStackView *row = [[UIStackView alloc] initWithArrangedSubviews:items];
  row.axis = UILayoutConstraintAxisHorizontal;
  row.spacing = 0.0;
  row.alignment = UIStackViewAlignmentCenter;
  row.translatesAutoresizingMaskIntoConstraints = NO;
  [glass.contentView addSubview:row];
  [NSLayoutConstraint activateConstraints:@[
    [row.leadingAnchor constraintEqualToAnchor:glass.contentView.leadingAnchor constant:3.0],
    [row.trailingAnchor constraintEqualToAnchor:glass.contentView.trailingAnchor constant:-3.0],
    [row.topAnchor constraintEqualToAnchor:glass.contentView.topAnchor constant:3.0],
    [row.bottomAnchor constraintEqualToAnchor:glass.contentView.bottomAnchor constant:-3.0],
  ]];
  glass.translatesAutoresizingMaskIntoConstraints = NO;
  return glass;
}

- (SKButton *)sk_icon:(NSString *)icon name:(NSString *)name action:(void (^)(SKButton *))action
{
  SKButton *b = [SKButton buttonWithTitle:nil icon:icon style:SKButtonStyleBareIcon];
  b.accessibilityLabel = name;
  b.tooltip = name;
  __weak SKButton *weak_b = b;
  [b addAction:[UIAction actionWithHandler:^(UIAction *) {
       popups_anchor_next(weak_b); /* A Blender menu it opens hangs from it. */
       action(weak_b);
     }]
      forControlEvents:UIControlEventPrimaryActionTriggered];
  [b.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [b.heightAnchor constraintEqualToConstant:38.0].active = YES;
  return b;
}

/** The hint VoiceOver reads for a button whose options open on a hold. */
static NSString *const k_hold_hint = @"Touch and hold for options.";

/**
 * A switch of the 3D view's row whose options open on a hold (the user, 12-05: "tap it to toggle
 * it on ... and then I hold it to change the options. So we don't need the drop downs"): a tap
 * switches, a hold (the system's long press, felt; it never also switches) opens the options at
 * the button. VoiceOver reaches the options without a hold: the custom action "Options", and
 * the hint says so.
 */
- (void)sk_holdOpens:(SKButton *)button options:(void (^)(SKButton *))open
{
  void (^opens)(SKButton *) = [open copy];
  button.holdAction = ^(SKButton *b) {
    popups_anchor_next(b); /* A Blender popover it opens hangs from it. */
    opens(b);
  };
  if ([button isKindOfClass:SKToggleButton.class]) {
    /* (Drag-toggle starts on a still finger too: a hold would switch it before the options.) */
    ((SKToggleButton *)button).dragToggleEnabled = NO;
  }
  button.accessibilityHint = k_hold_hint;
  __weak SKButton *weak_b = button;
  button.accessibilityCustomActions = @[ [[UIAccessibilityCustomAction alloc]
      initWithName:@"Options"
      actionHandler:^BOOL(UIAccessibilityCustomAction *) {
        SKButton *b = weak_b;
        if (b == nil) {
          return NO;
        }
        popups_anchor_next(b);
        opens(b);
        return YES;
      }] ];
}

/** A toggle bound to a boolean (snapping, overlays, X-ray...). */
- (SKToggleButton *)sk_toggle:(NSString *)icon
                         name:(NSString *)name
                         root:(Root)root
                         path:(const char *)path
{
  SKToggleButton *t = [SKToggleButton buttonWithTitle:nil icon:icon style:SKButtonStyleBareIcon];
  t.accessibilityLabel = name;
  t.tooltip = name;
  const std::string p = path;
  __weak SKToggleButton *weak_t = t;
  [t addAction:[UIAction actionWithHandler:^(UIAction *) {
       queue_set(root, p, weak_t.value ? 1 : 0, true);
     }]
      forControlEvents:UIControlEventValueChanged];
  [t.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [t.heightAnchor constraintEqualToConstant:38.0].active = YES;
  _bound.push_back({t, root, p, true});
  return t;
}

/** X-Ray, as Blender's header button: Blender's `view3d.toggle_xray` (the shading's X-ray, the
 * wireframe's, or the bones' in Pose Mode), shown pressed by the one it toggles. */
- (SKToggleButton *)sk_xrayToggle
{
  SKToggleButton *t = [SKToggleButton buttonWithTitle:nil icon:@"XRAY" style:SKButtonStyleBareIcon];
  t.accessibilityLabel = @"Toggle X-Ray";
  t.tooltip = @"Toggle X-Ray";
  [t addAction:[UIAction actionWithHandler:^(UIAction *) {
       queue_operator("VIEW3D_OT_toggle_xray");
     }]
      forControlEvents:UIControlEventValueChanged];
  [t.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [t.heightAnchor constraintEqualToConstant:38.0].active = YES;
  _bound.push_back({t, Root::View3D, "shading.show_xray", true});
  return t;
}

/**
 * Proportional Editing's hold (-=S=- 12-06, the user: "should just be a drop down of the curves
 * I want to use"): the falloff curves, `proportional_edit_falloff`'s own items with Blender's
 * names and icons, the current one checked; a pick sets it. After them, in a section of their
 * own, the panel's two switches outside Object Mode (Blender's `VIEW3D_PT_proportional_edit`
 * draws them there only): Connected Only, and Projected from View (greyed while Connected Only
 * is on, as Blender greys it); last, Proportional Size (`proportional_distance`, its value beside
 * it), which opens the whole panel with its field. So nothing of Blender's panel is lost. The
 * button keeps
 * Proportional Editing's own icon: it shows the switch's state (and Connected / Projected, as
 * Blender's header does), not the falloff, which this menu shows checked.
 */
- (void)sk_proportionalMenuFrom:(SKButton *)source
{
  bContext *C = main_context();
  if (C == nullptr || source == nil) {
    return;
  }
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  bool connected = false, projected = false, edit_mode = false;
  NSString *connected_name = nil, *projected_name = nil, *size_name = nil, *size_text = nil;
  in_main_view(C, [&](const MainView &mv) {
    const Binding falloff = bind_path(mv, Root::ToolSettings, "proportional_edit_falloff");
    if (falloff.valid()) {
      const PropInfo info = prop_info(C, falloff);
      const int current = get_enum(falloff);
      for (const EnumItemInfo &it : info.items) {
        if (it.separator) {
          continue;
        }
        SKEnumItem *item = [SKEnumItem itemWithIdentifier:[@"falloff:" stringByAppendingString:ns(it.identifier)]
                                                     name:ns(it.name)
                                                     icon:it.icon.empty() ? nil : ns(it.icon)];
        item.value = it.value;
        item.checked = it.value == current;
        [items addObject:item];
      }
    }
    Object *ob = main_active_object(C);
    edit_mode = ob != nullptr && ob->mode != OB_MODE_OBJECT;
    const Binding c = bind_path(mv, Root::ToolSettings, "use_proportional_connected");
    const Binding p = bind_path(mv, Root::ToolSettings, "use_proportional_projected");
    if (c.valid() && p.valid()) {
      connected = get_bool(c, -1);
      projected = get_bool(p, -1);
      connected_name = ns(prop_info(C, c).name);
      projected_name = ns(prop_info(C, p).name);
    }
    const Binding d = bind_path(mv, Root::ToolSettings, "proportional_distance");
    if (d.valid()) {
      size_name = ns(prop_info(C, d).name);
      const PropInfo info = prop_info(C, d);
      size_text = ns(format_number(C, d, info, get_number(d, -1)));
    }
  });
  if (items.count == 0) {
    return;
  }
  if (edit_mode && connected_name && projected_name) {
    [items addObject:[SKEnumItem separatorWithName:nil]];
    SKEnumItem *c = [SKEnumItem itemWithIdentifier:@"connected" name:connected_name icon:@"PROP_CON"];
    c.checked = connected;
    [items addObject:c];
    SKEnumItem *p = [SKEnumItem itemWithIdentifier:@"projected" name:projected_name icon:@"PROP_PROJECTED"];
    p.checked = projected;
    p.enabled = !connected;
    [items addObject:p];
  }
  if (size_name) {
    [items addObject:[SKEnumItem separatorWithName:nil]];
    SKEnumItem *size = [SKEnumItem itemWithIdentifier:@"size" name:size_name icon:nil];
    size.shortcut = size_text;
    [items addObject:size];
  }
  __weak SKButton *weak_source = source;
  [SKMenuPopover presentItems:items
                        title:@"Proportional Editing Falloff"
                     fromView:source
                      handler:^(SKEnumItem *item) {
                        NSString *identifier = item.identifier;
                        if ([identifier hasPrefix:@"falloff:"]) {
                          queue_set(Root::ToolSettings, "proportional_edit_falloff", int(item.value), false);
                        }
                        else if ([identifier isEqualToString:@"connected"]) {
                          queue_set(Root::ToolSettings, "use_proportional_connected", connected ? 0 : 1, true);
                        }
                        else if ([identifier isEqualToString:@"projected"]) {
                          queue_set(Root::ToolSettings, "use_proportional_projected", projected ? 0 : 1, true);
                        }
                        else if ([identifier isEqualToString:@"size"]) {
                          SKButton *b = weak_source;
                          popups_anchor_next(b);
                          open_popover("VIEW3D_PT_proportional_edit", b);
                        }
                      }];
}

/** How long into a press a popover is built. A hold's: a tap is over by then, so none is made
 * slower, and the hold (the system's long press, 0.5 s) has the rest to go. A tap's, for a button
 * that does nothing else: once its pressed look has had a frame. */
static const double k_prepare_hold = 0.2, k_prepare_tap = 0.02;

/** -=S=- (interface, 12-23, A8's follow-up; the user: "I want them all to be pretty snappy") The
 * popover `name`, which a hold or a tap on `button` opens, is built while the finger is still
 * down, `seconds` into the press. */
- (void)sk_prepares:(SKButton *)button popover:(const char *)name after:(double)seconds
{
  const std::string n = name;
  __weak SKButton *weak_b = button;
  [button addAction:[UIAction actionWithHandler:^(UIAction *) {
            const int press = ++g_ready_popover.press;
            g_ready_popover.content = nil;
            const int64_t after = int64_t(seconds * NSEC_PER_SEC);
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, after),
                           dispatch_get_main_queue(),
                           ^{
                             if (press != g_ready_popover.press || !weak_b.tracking) {
                               return;
                             }
                             const NativePopover *native = native_popover_set(n);
                             UIView *content = native ? (__bridge_transfer UIView *)
                                                            panel_popover_view(native->set) :
                                                        read_popover_view(n);
                             if (native) {
                               content.frame = CGRectMake(0.0, 0.0, 340.0, native->height);
                             }
                             [content layoutIfNeeded];
                             g_ready_popover.name = n;
                             g_ready_popover.content = content;
                           });
          }]
      forControlEvents:UIControlEventTouchDown];
  [button addAction:[UIAction actionWithHandler:^(UIAction *) {
            /* (A turn later: a hold that fires may cancel the touch before it opens.) */
            const int press = g_ready_popover.press;
            dispatch_async(dispatch_get_main_queue(), ^{
              if (press == g_ready_popover.press) {
                g_ready_popover.press++;
                g_ready_popover.content = nil;
              }
            });
          }]
      forControlEvents:UIControlEventTouchUpInside | UIControlEventTouchUpOutside |
                       UIControlEventTouchCancel];
}

/** A button showing an enum's current item that opens a native menu of its items. */
- (SKButton *)sk_enum:(NSString *)name root:(Root)root path:(const char *)path
{
  SKButton *b = [SKButton buttonWithTitle:nil icon:@"BLANK1" style:SKButtonStyleBareIcon];
  b.accessibilityLabel = name;
  b.tooltip = name;
  const std::string p = path;
  __weak SKButton *weak_b = b;
  [b addAction:[UIAction actionWithHandler:^(UIAction *) {
       bContext *C = main_context();
       if (C == nullptr) {
         return;
       }
       NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
       in_main_view(C, [&](const MainView &mv) {
         const Binding bd = bind_path(mv, root, p.c_str());
         if (!bd.valid()) {
           return;
         }
         const PropInfo info = prop_info(C, bd);
         const int current = get_enum(bd);
         for (const EnumItemInfo &it : info.items) {
           SKEnumItem *item = it.separator ?
                                  [SKEnumItem separatorWithName:it.name.empty() ? nil : ns(it.name)] :
                                  [SKEnumItem itemWithIdentifier:ns(it.identifier)
                                                            name:ns(it.name)
                                                            icon:it.icon.empty() ? nil :
                                                                                   ns(it.icon)];
           item.value = it.value;
           item.checked = !it.separator && it.value == current;
           [items addObject:item];
         }
       });
       if (items.count == 0 || weak_b == nil) {
         return;
       }
       [SKMenuPopover presentItems:items
                             title:name
                          fromView:weak_b
                           handler:^(SKEnumItem *item) {
                             queue_set(root, p, int(item.value), false);
                           }];
     }]
      forControlEvents:UIControlEventPrimaryActionTriggered];
  [b.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [b.heightAnchor constraintEqualToConstant:38.0].active = YES;
  _bound.push_back({b, root, p, false});
  return b;
}

/** A native menu of named actions (the ≡ buttons). */
- (void)sk_menu:(NSString *)title
           from:(UIView *)source
          items:(NSArray<NSArray<NSString *> *> *)entries
         action:(void (^)(NSString *identifier))action
{
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  for (NSArray<NSString *> *e in entries) {
    [items addObject:[SKEnumItem itemWithIdentifier:e[0]
                                               name:e[1]
                                               icon:e.count > 2 ? e[2] : nil]];
  }
  [SKMenuPopover presentItems:items
                        title:title
                     fromView:source
                      handler:^(SKEnumItem *item) {
                        popups_anchor_next(source);
                        action(item.identifier);
                      }];
}

- (void)buildInView:(UIView *)container
{
  _view = [[SHTouchLayoutView alloc] initWithFrame:container.bounds];
  _view.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  [container addSubview:_view];
  __weak SHTouchLayout *weak_self = self;

  /* The top row. */
  SHTopRowView *top = [[SHTopRowView alloc] initWithFrame:CGRectZero];
  top.translatesAutoresizingMaskIntoConstraints = NO;
  [_view addSubview:top];
  /* -=S=-: the S mark in its red; VoiceOver says "S", the tooltip shows the name. */
  SKButton *app = [self sk_icon:@"SHARIT_MARK" name:@"S" action:^(SKButton *) {
    open_menu("TOPBAR_MT_blender");
  }];
  /* (-=S=- editors, 12-23: no tooltip. "S" with "-=S=-" under it told nothing, and VoiceOver read
   * it after the name.) */
  SKButton *export_button = [self sk_icon:@"EXPORT" name:@"Export" action:^(SKButton *) {
    open_menu("TOPBAR_MT_file_export");
  }];
  /* -=S=- hook (usd U4): Share as USDZ (the Export menu's first item) opens its share sheet
   * from the Export button (`io_usd_share_ios.mm`). */
  if (WM_usd_share_anchor_set != nullptr) {
    WM_usd_share_anchor_set((__bridge void *)export_button);
  }
  NSArray *file_actions = @[
    [self sk_icon:@"FILE_NEW" name:@"New" action:^(SKButton *) { open_menu("TOPBAR_MT_file_new"); }],
    [self sk_icon:@"FILE_FOLDER" name:@"Open" action:^(SKButton *) {
      queue_operator("WM_OT_open_mainfile");
    }],
    [self sk_icon:@"FILE_TICK" name:@"Save" action:^(SKButton *) {
      queue_operator("WM_OT_save_mainfile");
    }],
    [self sk_icon:@"IMPORT" name:@"Import" action:^(SKButton *) {
      /* (editors, 12-09: one Import, the picker at once and the type found from the file's
       * name, `sharit_files.mm`; every format's own row stays in File > Import.) */
      queue_operator("SHARIT_OT_import_any");
    }],
    export_button,
  ];
  SKButton *more = [self sk_icon:@"COLLAPSEMENU" name:@"Menus" action:^(SKButton *b) {
    weak_self.menusButton = b;
    [weak_self sk_menu:@"Menus"
                  from:b
                 items:@[
                   @[ @"TOPBAR_MT_file", @"File" ], @[ @"TOPBAR_MT_edit", @"Edit" ],
                   @[ @"TOPBAR_MT_render", @"Render" ], @[ @"TOPBAR_MT_window", @"Window" ],
                   @[ @"TOPBAR_MT_help", @"Help" ], @[ @"sharit:puck_size", @"Puck Size..." ],
                   @[ @"sharit:reports", @"Reports..." ], @[ @"sharit:statistics", @"Statistics..." ]
                 ]
                action:^(NSString *menu) {
                  if ([menu isEqualToString:@"sharit:puck_size"]) {
                    [weak_self sk_puckSizeFrom:b];
                    return;
                  }
                  /* What Blender's status bar held besides the news (Touch has none): the
                   * recent reports at any time, and the scene's statistics on request. */
                  if ([menu isEqualToString:@"sharit:reports"]) {
                    status_reports_show();
                    return;
                  }
                  if ([menu isEqualToString:@"sharit:statistics"]) {
                    status_statistics_show();
                    return;
                  }
                  open_menu(menu.UTF8String);
                }];
  }];
  UIStackView *left_items = [[UIStackView alloc]
      initWithArrangedSubviews:[@[ app ] arrayByAddingObjectsFromArray:[file_actions
                                                                           arrayByAddingObject:more]]];
  for (UIView *b in left_items.arrangedSubviews) {
    [self sk_topIcon:(SKButton *)b scale:(b == app ? k_top_mark_scale : k_top_icon_scale)];
  }
  UIView *left = [self sk_topGroup:left_items];
  [top addSubview:left];

  _workspaceButton = [SKButton buttonWithTitle:@"Layout" icon:@"WORKSPACE" style:SKButtonStyleGlass];
  /* (editors, 11-29) Its label is the workspace's name, which another control may share (the 3D
   * view's Shading popover in the Shading workspace): found by this instead. */
  _workspaceButton.accessibilityIdentifier = @"workspace";
  _workspaceButton.sectionShaped = YES; /* (-=S=- 12-09: a group's corners, not a capsule.) */
  [_workspaceButton addAction:[UIAction actionWithHandler:^(UIAction *) {
                      [weak_self sk_workspaceMenu];
                    }]
             forControlEvents:UIControlEventPrimaryActionTriggered];
  /* The size of the row's other elements, inside the row (the user: "the workspace
   * button is too big ... clipping out of frame or into the interface": a floating-size glass
   * button, 44 pt and more, in a 40 pt row). */
  [_workspaceButton.heightAnchor constraintEqualToConstant:k_top_item].active = YES;
  _fileLabel = [SKLabel labelWithText:@"Untitled" icon:nil];
  _fileLabel.style = SKLabelStyleSecondary;
  /* -=S=- (12-09, the user: "the layout where you pick your workspace ... perfectly centered ...
   * and then the file name I want to be centered on the right of that"): the workspace button on
   * the window's middle and the file name on its own, in the middle of the room between the
   * button and the right group (#sk_placeTopCentre's constraints below). */
  _workspaceButton.translatesAutoresizingMaskIntoConstraints = NO;
  _fileLabel.translatesAutoresizingMaskIntoConstraints = NO;
  [top addSubview:_workspaceButton];
  [top addSubview:_fileLabel];

  /* -=S=- (interface, 12-09; decision 44) The mode button, beside the controller's icon: the
   * pointing hand in Touch mode, the Apple Pencil in Pencil mode (one look, the glyph says the
   * mode). A Pencil's press goes to Pencil mode; a finger's there shows how; either goes back. */
  _workModeButton = [SHWorkModeButton buttonWithTitle:nil icon:nil style:SKButtonStyleBareIcon];
  _workModeButton.accessibilityLabel = @"Work With";
  _workModeButton.accessibilityIdentifier = @"main.bar.work_with";
  [_workModeButton.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [_workModeButton.heightAnchor constraintEqualToConstant:38.0].active = YES;
  [_workModeButton addAction:[UIAction actionWithHandler:^(UIAction *) {
                     [weak_self sk_workModePressed];
                   }]
            forControlEvents:UIControlEventPrimaryActionTriggered];
  /* -=S=- (sculpt, 12-20, 1.06 C6) The Apple Pencil's battery on it, once a level is read. */
  blender::ed::sharit::pencil_gauge_attach(_workModeButton);
  [self sk_showWorkMode:work_with_fingers()];
  UIStackView *right_items = [[UIStackView alloc] initWithArrangedSubviews:@[
    _workModeButton,
    /* -=S=- (12-06, the user): a connected game controller's icon; a tap shows its battery. */
    gamepad_status_button(),
    [self sk_icon:@"SCENE_DATA" name:@"Scene" action:^(SKButton *b) { [weak_self sk_sceneMenuFrom:b]; }],
    [self sk_icon:@"RENDER_STILL" name:@"Render" action:^(SKButton *) { open_menu("TOPBAR_MT_render"); }],
    [self sk_icon:@"HELP" name:@"Help" action:^(SKButton *) { open_menu("TOPBAR_MT_help"); }],
    [self sk_icon:@"PREFERENCES" name:@"Preferences" action:^(SKButton *) {
      /* -=S=- (12-06, decision 40): Touch's own native Preferences; Blender's if it can't show. */
      if (!preferences_sheet_show()) {
        queue_operator("SCREEN_OT_userpref_show");
      }
    }],
  ]];
  for (UIView *b in right_items.arrangedSubviews) {
    [self sk_topIcon:(SKButton *)b scale:k_top_icon_scale];
  }
  UIView *right = [self sk_topGroup:right_items];
  [top addSubview:right];

  _top_row = top;
  /* Floating groups below the top row. */
  /* The mode: one square button with the mode's own icon (no words); a tap or a hold opens the
   * object's modes. */
  _modeButton = [self sk_icon:@"OBJECT_DATAMODE" name:@"Mode" action:^(SKButton *) {
    [weak_self sk_modeMenu];
  }];
  _modeButton.holdEnabled = YES;
  _modeButton.holdAction = ^(SKButton *) {
    [weak_self sk_modeMenu];
  };
  SKButton *editor_menus = [self sk_icon:@"COLLAPSEMENU" name:@"View, Select, Add, Object"
                                  action:^(SKButton *b) { [weak_self sk_editorMenusFrom:b]; }];
  /* (editors, 11-29) Exit Full Screen for a 3D view the user put full screen from the Editors
   * list (Scripting's, Animation's camera view): hidden otherwise. */
  _view3d_exit = [self sk_icon:nil name:@"Exit Full Screen" action:^(SKButton *) {
    enqueue_edit(nullptr, [](bContext *C2) { frame_drawer_fill_set(main_view(C2).screen, false); });
  }];
  _view3d_exit.symbol = @"arrow.down.right.and.arrow.up.left";
  _view3d_exit.accessibilityIdentifier = @"main.bar.exit";
  _view3d_exit.extraHitInsets = UIEdgeInsetsMake(-3.0, -3.0, -3.0, -3.0);
  _view3d_exit.hidden = YES;
  SKGlassView *g_mode = [self sk_group:@[ _modeButton, editor_menus, _view3d_exit ]];

  /* The transform group: each of its controls shows where Blender's own header draws it
   * (#sk_refreshTransformGroupWithContext:), so the group is empty and gone in Sculpt Mode and
   * the other paint modes. Proportional Editing has two switches, as Blender binds two
   * properties: the objects' in Object Mode, the mode's own elsewhere. */
  /* -=S=- (12-05, the user): no drop-downs and no falloff curve in the row. Orientation and
   * Pivot Point have no switch: a tap (or a hold, which ends in one) opens their choices, as
   * Selectability & Visibility does; Orientation's are Blender's `VIEW3D_PT_transform_orientations`
   * (12-06: its list instead, as Pivot Point's). Snap: a tap switches, a hold opens Snapping
   * (#sk_holdOpens:options:). Proportional Editing: a tap switches, a hold opens the list of
   * falloff curves (#sk_proportionalMenuFrom:). */
  /* (-=S=- 12-06, the user: "if I select pivot, I get a list of options. I want that the same
   * for when I hit the transformation orientation": the orientations' own list, Blender's names
   * and icons, custom orientations included; the button shows the picked one's icon.) */
  _xf_orientation = @[ [self sk_enum:@"Transform Orientation"
                                root:Root::Scene
                                path:"transform_orientation_slots[0].type"] ];
  _xf_pivot = @[ [self sk_enum:@"Pivot Point" root:Root::ToolSettings path:"transform_pivot_point"] ];
  SKToggleButton *snap = [self sk_toggle:@"SNAP_OFF" name:@"Snap" root:Root::ToolSettings path:"use_snap"];
  [self sk_holdOpens:snap
             options:^(SKButton *b) {
               open_popover("VIEW3D_PT_snapping", b);
             }];
  [self sk_prepares:snap popover:"VIEW3D_PT_snapping" after:k_prepare_hold];
  _xf_snap = @[ snap ];
  _xf_proportional_objects = [self sk_toggle:@"PROP_OFF" name:@"Proportional Editing"
                                        root:Root::ToolSettings
                                        path:"use_proportional_edit_objects"];
  _xf_proportional_edit = [self sk_toggle:@"PROP_OFF" name:@"Proportional Editing"
                                     root:Root::ToolSettings
                                     path:"use_proportional_edit"];
  _xf_proportional_edit.hidden = YES;
  for (SKToggleButton *t in @[ _xf_proportional_objects, _xf_proportional_edit ]) {
    [self sk_holdOpens:t
               options:^(SKButton *b) {
                 [weak_self sk_proportionalMenuFrom:b];
               }];
  }
  NSMutableArray<UIView *> *xf_items = [NSMutableArray array];
  [xf_items addObjectsFromArray:_xf_orientation];
  [xf_items addObjectsFromArray:_xf_pivot];
  [xf_items addObjectsFromArray:_xf_snap];
  [xf_items addObject:_xf_proportional_objects];
  [xf_items addObject:_xf_proportional_edit];
  SKGlassView *g_transform = [self sk_group:xf_items];

  /* -=S=- (12-05, the user): Gizmos and Overlays switch on a tap and open their options on a
   * hold (#sk_holdOpens:options:), with no drop-downs; Selectability & Visibility and X-Ray as
   * before. */
  SKToggleButton *gizmo = [self sk_toggle:@"GIZMO" name:@"Show Gizmo" root:Root::View3D path:"show_gizmo"];
  /* (The user, earlier: "there is no gizmo options on touch like in desktop".) */
  [self sk_holdOpens:gizmo
             options:^(SKButton *b) {
               open_popover("VIEW3D_PT_gizmo_display", b);
             }];
  [self sk_prepares:gizmo popover:"VIEW3D_PT_gizmo_display" after:k_prepare_hold];
  SKToggleButton *overlays = [self sk_toggle:@"OVERLAY"
                                        name:@"Show Overlays"
                                        root:Root::View3D
                                        path:"overlay.show_overlays"];
  [self sk_holdOpens:overlays
             options:^(SKButton *b) {
               open_popover("VIEW3D_PT_overlay", b);
             }];
  [self sk_prepares:overlays popover:"VIEW3D_PT_overlay" after:k_prepare_hold];
  /* Viewport Shading: a tap opens the shading types (as before), a hold its options
   * (`VIEW3D_PT_shading`); its drop-down is gone too (the user's marked picture, 12-05). */
  SKButton *shading = [self sk_enum:@"Shading" root:Root::View3D path:"shading.type"];
  [self sk_holdOpens:shading
             options:^(SKButton *b) {
               open_popover("VIEW3D_PT_shading", b);
             }];
  [self sk_prepares:shading popover:"VIEW3D_PT_shading" after:k_prepare_hold];
  SKButton *visibility = [self sk_icon:@"HIDE_OFF"
                                  name:@"Selectability & Visibility"
                                action:^(SKButton *b) {
                                  open_popover("VIEW3D_PT_object_type_visibility", b);
                                }];
  [self sk_prepares:visibility popover:"VIEW3D_PT_object_type_visibility" after:k_prepare_tap];
  _view_items = @[
    visibility,
    gizmo,
    overlays,
    (_mode_overlay_button = [self sk_icon:@"EDITMODE_HLT" name:@"Mode Overlays" action:^(SKButton *) {
       [weak_self sk_modeOverlays];
     }]),
    [self sk_xrayToggle],
    shading,
  ];
  /* Folded: an icon, with the items' own names for VoiceOver (no word of SHARiT's). The
   * names here are placeholders until Blender's are read (#sk_nameViewGroup, on the first mode). */
  _view_fold_button = [self sk_icon:@"OVERLAY"
                               name:@"Selectability & Visibility, Gizmos, Overlays, X-Ray, Shading"
                             action:^(SKButton *b) {
                               [weak_self sk_viewGroupMenuFrom:b];
                             }];
  _view_fold_button.accessibilityIdentifier = @"view.display.folded";
  _view_fold_button.hidden = YES;
  SKGlassView *g_view = [self sk_group:[_view_items arrayByAddingObject:_view_fold_button]];
  for (UIView *g in @[ g_mode, g_transform, g_view ]) {
    [_view addSubview:g];
  }
  _view3d_groups = @[ g_mode, g_transform, g_view ];
  _g_transform = g_transform;
  _g_view_right = g_view;
  g_mode.accessibilityIdentifier = @"mode-row.left";
  g_transform.accessibilityIdentifier = @"mode-row.transform";
  g_view.accessibilityIdentifier = @"mode-row.view";
  [self sk_buildModeGroupsBeside:g_mode];

  /* The drawer editor's header (described: the Timeline's), a bar along the drawer's top: its
   * groups leading and trailing, scrolling when the drawer is too narrow for all of them. */
  _drawer_header = [[SHEditorHeader alloc] init];
  _drawer_header.modeInTab = YES; /* -=S=- (editors, 12-24, rule 42) */
  /* (editors, 11-29) Built by `sharit_pane_bar.mm`: the name, these groups, Fill Screen. */
  _drawer_header_bar = [[SHPaneBar alloc]
      initWithIdentifier:@"drawer.bar"
                 leading:_drawer_header.leading
                trailing:_drawer_header.trailing
                   exits:NO
                  action:^{
                    enqueue_edit(nullptr, [](bContext *C2) {
                      frame_drawer_fill_set(main_view(C2).screen, true);
                    });
                  }];
  _main_bar = [[SHPaneBar alloc]
      initWithIdentifier:@"main.bar"
                 leading:nil
                trailing:nil
                   exits:YES
                  action:^{
                    enqueue_edit(nullptr, [](bContext *C2) {
                      frame_drawer_fill_set(main_view(C2).screen, false);
                    });
                  }];
  /* -=S=- (editors, 12-24, rule 36b; the user: "it would be nice to have UI that would collapse and
   * restore it") */
  _drawer_catalogs = catalogs_button(@"drawer.bar.catalogs", false);
  _drawer_header_bar.accessoryAfterTabs = YES;
  _drawer_header_bar.accessory = _drawer_catalogs;
  _main_catalogs = catalogs_button(@"main.bar.catalogs", true);
  _main_bar.accessory = _main_catalogs;
  /* (editors, 11-29, R-d) A tap on one of the bar's tabs: that editor in the drawer, as its
   * Drawer row of the Editors list. */
  /* (editors, 12-07: decision 40) The drawer editor's sidebar, natively, from its bar. */
  _drawer_header_bar.sidebarAction = ^(UIView *from) {
    bContext *C2 = door::context();
    if (C2 == nullptr) {
      return;
    }
    const MainView mv2 = main_view(C2);
    ScrArea *drawer = mv2.screen ? frame_drawer_area(mv2.screen, nullptr) : nullptr;
    ARegion *region = drawer ? BKE_area_find_region_type(drawer, RGN_TYPE_WINDOW) : nullptr;
    const char *set = drawer_sidebar_set(drawer);
    /* -=S=- (interface, 12-20, the user's top priority) The drawer editor's Add-ons list, as the
     * Editors list offers it for a main editor: beside its sidebar a two-row menu, alone the
     * list itself. */
    const char *addons = drawer ? area_addons_set_if_any(C2, mv2.win, drawer) : nullptr;
    if ((set == nullptr && addons == nullptr) || region == nullptr) {
      return;
    }
    if (set && addons) {
      NSArray<SKEnumItem *> *items = @[
        [SKEnumItem itemWithIdentifier:@"sidebar" name:@"Sidebar" icon:nil],
        [SKEnumItem itemWithIdentifier:@"addons" name:@"Add-ons" icon:nil],
      ];
      const std::string sidebar_set = set, addons_set = addons;
      __weak UIView *weak_from = from;
      [SKMenuPopover presentItems:items
                            title:@"Sidebar"
                         fromView:from
                          handler:^(SKEnumItem *item) {
                            const std::string chosen = [item.identifier isEqualToString:@"addons"] ?
                                                           addons_set :
                                                           sidebar_set;
                            /* (After the menu has gone, as the Editors list's sidebar.) */
                            dispatch_async(dispatch_get_main_queue(), ^{
                              bContext *C3 = door::context();
                              UIView *from3 = weak_from;
                              if (C3 == nullptr || from3 == nil) {
                                return;
                              }
                              const MainView mv3 = main_view(C3);
                              ScrArea *drawer3 = mv3.screen ? frame_drawer_area(mv3.screen,
                                                                                nullptr) :
                                                              nullptr;
                              ARegion *region3 = drawer3 ? BKE_area_find_region_type(
                                                               drawer3, RGN_TYPE_WINDOW) :
                                                           nullptr;
                              if (region3 == nullptr) {
                                return;
                              }
                              UIView *content = (__bridge_transfer UIView *)panel_popover_view_in(
                                  chosen.c_str(), mv3.win, drawer3, region3);
                              if (content) {
                                present_sidebar_popover(content, from3);
                              }
                            });
                          }];
      return;
    }
    UIView *content = (__bridge_transfer UIView *)panel_popover_view_in(
        set ? set : addons, mv2.win, drawer, region);
    if (content) {
      present_sidebar_popover(content, from);
    }
  };
  /* -=S=- (editors, 12-22, the user: "the green circled thing should be a button and a menu to
   * select drawer type should pop up to select a different type") The drawer bar's name (or,
   * with several tabs, a tap on the one showing) opens the menu of editor types
   * (#sk_drawerTypesMenuFrom:adding:). */
  __weak SHTouchLayout *weak_layout_for_name = self;
  _drawer_header_bar.nameAction = ^(UIView *from) {
    [weak_layout_for_name sk_drawerTypesMenuFrom:from adding:NO];
  };
  /* -=S=- (interface, 12-24, the user's rule 37) "+": the same list, the pick one more tab. */
  _drawer_header_bar.addAction = ^(UIView *from) {
    [weak_layout_for_name sk_drawerTypesMenuFrom:from adding:YES];
  };
  _drawer_header_bar.tabPicked = ^(NSString *identifier) {
    const std::string id = identifier.UTF8String ?: "";
    enqueue_edit(nullptr, [id](bContext *C2) { editors_pick(C2, id); });
  };
  [_view addSubview:_main_bar];
  [_view addSubview:_drawer_header_bar];

  /* Another main editor's header (described): in the same row, while the 3D view's groups are
   * away. The leading groups scroll when the row is too narrow for all of them. */
  _editor_header = [[SHEditorHeader alloc] init];
  _editor_header_scroll = [[SHHeaderScrollView alloc] init];
  _editor_header_scroll.showsVerticalScrollIndicator = NO; /* -=S=- (sculpt, 12-24) Rule 35. */
  _editor_header_scroll.translatesAutoresizingMaskIntoConstraints = NO;
  _editor_header_scroll.showsHorizontalScrollIndicator = NO;
  _editor_header_scroll.clipsToBounds = NO; /* (The glass's shadow; cut when it scrolls.) */
  _editor_header_scroll.hidden = YES;
  _editor_header_scroll.header = _editor_header;
  _editor_header_scroll.gap = k_gap;
  _editor_header.trailing.hidden = YES;
  UIStackView *hdr_leading = _editor_header.leading;
  UIStackView *hdr_trailing = _editor_header.trailing;
  {
    /* -=S=- (interface, 12-19) Leading, a gap that grows, trailing: one row, scrolling as one
     * (it was the leading groups' scroll beside the trailing ones, pinned right: the scroll's
     * groups ran on under them). */
    UIView *spacer = [[UIView alloc] init];
    spacer.translatesAutoresizingMaskIntoConstraints = NO;
    [spacer setContentHuggingPriority:UILayoutPriorityDefaultLow
                              forAxis:UILayoutConstraintAxisHorizontal];
    UIStackView *row = [[UIStackView alloc]
        initWithArrangedSubviews:@[ hdr_leading, spacer, hdr_trailing ]];
    row.axis = UILayoutConstraintAxisHorizontal;
    row.alignment = UIStackViewAlignmentCenter;
    row.spacing = 0.0;
    row.translatesAutoresizingMaskIntoConstraints = NO;
    [_editor_header_scroll addSubview:row];
    [_view addSubview:_editor_header_scroll];
    UILayoutGuide *content = _editor_header_scroll.contentLayoutGuide;
    UILayoutGuide *frame_guide = _editor_header_scroll.frameLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
      [spacer.widthAnchor constraintGreaterThanOrEqualToConstant:k_gap],
      [row.leadingAnchor constraintEqualToAnchor:content.leadingAnchor],
      [row.trailingAnchor constraintEqualToAnchor:content.trailingAnchor],
      [row.topAnchor constraintEqualToAnchor:content.topAnchor],
      [row.bottomAnchor constraintEqualToAnchor:content.bottomAnchor],
      [row.heightAnchor constraintEqualToAnchor:frame_guide.heightAnchor],
      [row.widthAnchor constraintGreaterThanOrEqualToAnchor:frame_guide.widthAnchor],
    ]];
  }

  /* A modal operator's header text (`ED_area_status_text`). */
  _status_label = [SKLabel labelWithText:@"" icon:nil];
  _status_label.style = SKLabelStyleBody;
  _status_label.translatesAutoresizingMaskIntoConstraints = NO;
  _status_glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular shape:SKGlassShapeSection];
  _status_glass.translatesAutoresizingMaskIntoConstraints = NO;
  [_status_glass.contentView addSubview:_status_label];
  _status_glass.hidden = YES;
  _status_glass.accessibilityIdentifier = @"modal header text";
  [_view addSubview:_status_glass];
  [NSLayoutConstraint activateConstraints:@[
    [_status_label.leadingAnchor constraintEqualToAnchor:_status_glass.contentView.leadingAnchor constant:18.0],
    [_status_label.trailingAnchor constraintEqualToAnchor:_status_glass.contentView.trailingAnchor constant:-18.0],
    [_status_label.centerYAnchor constraintEqualToAnchor:_status_glass.contentView.centerYAnchor],
  ]];

  /* Blender's redo panel as a capsule (see `_redo_button`). */
  _redo_button = [SKButton buttonWithTitle:@"" icon:@"DOWNARROW_HLT" style:SKButtonStyleGlass];
  _redo_button.sectionShaped = YES; /* (-=S=- 12-09) */
  _redo_button.translatesAutoresizingMaskIntoConstraints = NO;
  _redo_button.accessibilityLabel = @"Adjust Last Operation";
  _redo_button.tooltip = @"Adjust Last Operation";
  _redo_button.hidden = YES;
  __weak SKButton *weak_redo = _redo_button;
  [_redo_button addAction:[UIAction actionWithHandler:^(UIAction *) {
                  SKButton *b = weak_redo;
                  UIView *content = (__bridge_transfer UIView *)panel_popover_view(
                      "sharit_last_operator");
                  if (b && content) {
                    [SKPopover presentContent:content
                                preferredSize:CGSizeMake(340.0, 360.0)
                                     fromView:b
                                    onDismiss:nil];
                  }
                }]
         forControlEvents:UIControlEventPrimaryActionTriggered];
  [_view addSubview:_redo_button];
  _redo_bottom = [_redo_button.bottomAnchor constraintEqualToAnchor:_view.bottomAnchor
                                                           constant:-60.0];
  /* (Its leading edge: see #sk_refreshDrawerRoom, right of the puck while the puck rests there.) */
  _redo_leading = [_redo_button.leadingAnchor constraintEqualToAnchor:_view.leadingAnchor
                                                             constant:244.0];
  [NSLayoutConstraint activateConstraints:@[
    _redo_leading,
    [_redo_button.heightAnchor constraintEqualToConstant:k_group],
    [_redo_button.widthAnchor constraintLessThanOrEqualToConstant:320.0],
    _redo_bottom,
  ]];

  /* The report and the job (see `_status_row`). */
  _report_button = [SKButton buttonWithTitle:@"" icon:@"INFO" style:SKButtonStyleGlass];
  _report_button.sectionShaped = YES; /* (-=S=- 12-09) */
  /* (editors, 12-09) A report is never cut: it wraps in the capsule's width, which grows taller
   * (the layout check, run 21: "\u201cdrawing.xyz\u201d can't be opened: its forma..."). */
  _report_button.titleWraps = YES;
  _report_button.accessibilityIdentifier = @"report";
  _report_button.tooltip = @"Show the recent reports";
  _report_button.hidden = YES;
  [_report_button addAction:[UIAction actionWithHandler:^(UIAction *) {
                    status_report_tapped();
                  }]
           forControlEvents:UIControlEventPrimaryActionTriggered];
  _job_label = [SKLabel labelWithText:@"" icon:nil];
  _job_label.style = SKLabelStyleBody;
  _job_percent = [SKLabel labelWithText:@"" icon:nil];
  _job_percent.style = SKLabelStyleBody;
  _job_progress = [[UIProgressView alloc] initWithProgressViewStyle:UIProgressViewStyleDefault];
  _job_progress.progressTintColor = SKTheme.highlight;
  _job_cancel = [SKButton buttonWithTitle:nil icon:@"PANEL_CLOSE" style:SKButtonStyleBareIcon];
  _job_cancel.accessibilityLabel = @"Stop This Job";
  _job_cancel.tooltip = @"Stop this job";
  [_job_cancel addAction:[UIAction actionWithHandler:^(UIAction *) {
                 status_job_cancel();
               }]
        forControlEvents:UIControlEventPrimaryActionTriggered];
  UIStackView *job_row = [[UIStackView alloc]
      initWithArrangedSubviews:@[ _job_label, _job_progress, _job_percent, _job_cancel ]];
  job_row.axis = UILayoutConstraintAxisHorizontal;
  job_row.spacing = 10.0;
  job_row.alignment = UIStackViewAlignmentCenter;
  job_row.translatesAutoresizingMaskIntoConstraints = NO;
  _job_glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular shape:SKGlassShapeSection];
  _job_glass.accessibilityIdentifier = @"running job";
  _job_glass.hidden = YES;
  [_job_glass.contentView addSubview:job_row];
  _hints_label = [SKLabel labelWithText:@"" icon:nil];
  _hints_label.style = SKLabelStyleBody;
  _hints_label.translatesAutoresizingMaskIntoConstraints = NO;
  _hints_scroll = [[UIScrollView alloc] init];
  _hints_scroll.showsHorizontalScrollIndicator = NO;
  _hints_scroll.showsVerticalScrollIndicator = NO;
  _hints_scroll.alwaysBounceVertical = NO;
  _hints_scroll.translatesAutoresizingMaskIntoConstraints = NO;
  [_hints_scroll addSubview:_hints_label];
  _hints_glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular shape:SKGlassShapeCapsule];
  _hints_glass.accessibilityIdentifier = @"key hints";
  _hints_glass.hidden = YES;
  [_hints_glass.contentView addSubview:_hints_scroll];
  {
    /* As wide as its text when the row has the room; the first to give way when it hasn't. */
    NSLayoutConstraint *fit = [_hints_glass.widthAnchor
        constraintEqualToAnchor:_hints_label.widthAnchor
                       constant:36.0];
    fit.priority = UILayoutPriorityDefaultLow;
    [_hints_glass setContentCompressionResistancePriority:UILayoutPriorityDefaultLow - 1
                                                 forAxis:UILayoutConstraintAxisHorizontal];
    UILayoutGuide *content = _hints_scroll.contentLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
      fit,
      [_hints_glass.widthAnchor constraintGreaterThanOrEqualToConstant:120.0],
      [_hints_glass.heightAnchor constraintEqualToConstant:k_group],
      [_hints_scroll.leadingAnchor constraintEqualToAnchor:_hints_glass.contentView.leadingAnchor
                                                  constant:18.0],
      [_hints_scroll.trailingAnchor constraintEqualToAnchor:_hints_glass.contentView.trailingAnchor
                                                   constant:-18.0],
      [_hints_scroll.topAnchor constraintEqualToAnchor:_hints_glass.contentView.topAnchor],
      [_hints_scroll.bottomAnchor constraintEqualToAnchor:_hints_glass.contentView.bottomAnchor],
      [_hints_label.leadingAnchor constraintEqualToAnchor:content.leadingAnchor],
      [_hints_label.trailingAnchor constraintEqualToAnchor:content.trailingAnchor],
      [_hints_label.centerYAnchor constraintEqualToAnchor:_hints_scroll.frameLayoutGuide.centerYAnchor],
      [content.heightAnchor constraintEqualToAnchor:_hints_scroll.frameLayoutGuide.heightAnchor],
    ]];
  }
  _status_row = [[UIStackView alloc]
      initWithArrangedSubviews:@[ _hints_glass, _report_button, _job_glass ]];
  _status_row.axis = UILayoutConstraintAxisHorizontal;
  _status_row.spacing = k_gap;
  _status_row.alignment = UIStackViewAlignmentCenter;
  _status_row.translatesAutoresizingMaskIntoConstraints = NO;
  _status_row.accessibilityLabel = @"Reports and progress";
  _status_row.hidden = YES;
  [_view addSubview:_status_row];
  {
    /* In the middle of the main editor's room when that leaves the redo capsule clear, else
     * right of it. */
    NSLayoutConstraint *middle = [_status_row.centerXAnchor
        constraintEqualToAnchor:g_transform.centerXAnchor];
    middle.priority = UILayoutPriorityDefaultHigh;
    [NSLayoutConstraint activateConstraints:@[
      middle,
      [_status_row.leadingAnchor constraintGreaterThanOrEqualToAnchor:_redo_button.trailingAnchor
                                                             constant:k_gap],
      [_status_row.trailingAnchor
          constraintLessThanOrEqualToAnchor:_view.safeAreaLayoutGuide.trailingAnchor
                                   constant:-16.0],
      [_status_row.bottomAnchor constraintEqualToAnchor:_redo_button.bottomAnchor],
      /* (editors, 12-09) At least a row: taller for a report on more lines (it grows upward,
       * its bottom on the redo capsule's). */
      [_status_row.heightAnchor constraintGreaterThanOrEqualToConstant:k_group],
      [_report_button.heightAnchor constraintGreaterThanOrEqualToConstant:k_group],
      [_report_button.widthAnchor constraintLessThanOrEqualToConstant:460.0],
      [_job_glass.heightAnchor constraintEqualToConstant:k_group],
      [_job_progress.widthAnchor constraintEqualToConstant:120.0],
      [_job_cancel.widthAnchor constraintEqualToConstant:k_group],
      [_job_cancel.heightAnchor constraintEqualToConstant:k_group],
      [job_row.leadingAnchor constraintEqualToAnchor:_job_glass.contentView.leadingAnchor
                                            constant:18.0],
      [job_row.trailingAnchor constraintEqualToAnchor:_job_glass.contentView.trailingAnchor],
      [job_row.topAnchor constraintEqualToAnchor:_job_glass.contentView.topAnchor],
      [job_row.bottomAnchor constraintEqualToAnchor:_job_glass.contentView.bottomAnchor],
    ]];
  }

  [self sk_buildToolsIn:_view below:top];

  {
    /* -=S=- (12-09) The workspace button on the window's middle; the file name in the middle of
     * the room between the button and the right group (cut there as before, the standard gap each
     * side). Both a little below required: the gaps to the groups win where the row is narrow. */
    UILayoutGuide *room = [[UILayoutGuide alloc] init];
    [top addLayoutGuide:room];
    NSLayoutConstraint *middle = [_workspaceButton.centerXAnchor
        constraintEqualToAnchor:top.centerXAnchor];
    middle.priority = UILayoutPriorityRequired - 1;
    NSLayoutConstraint *name_middle = [_fileLabel.centerXAnchor
        constraintEqualToAnchor:room.centerXAnchor];
    name_middle.priority = UILayoutPriorityRequired - 1;
    [NSLayoutConstraint activateConstraints:@[
      [room.leadingAnchor constraintEqualToAnchor:_workspaceButton.trailingAnchor],
      [room.trailingAnchor constraintEqualToAnchor:right.leadingAnchor],
      middle,
      name_middle,
    ]];
  }
  UILayoutGuide *safe = _view.safeAreaLayoutGuide;
  [NSLayoutConstraint activateConstraints:@[
    [top.leadingAnchor constraintEqualToAnchor:_view.leadingAnchor],
    [top.trailingAnchor constraintEqualToAnchor:_view.trailingAnchor],
    [top.topAnchor constraintEqualToAnchor:_view.topAnchor],
    [top.bottomAnchor constraintEqualToAnchor:safe.topAnchor constant:k_top_row],
    [left.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:12.0],
    [left.bottomAnchor constraintEqualToAnchor:top.bottomAnchor constant:-1.0],
    [_workspaceButton.centerYAnchor constraintEqualToAnchor:left.centerYAnchor],
    [_fileLabel.centerYAnchor constraintEqualToAnchor:left.centerYAnchor],
    [right.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-12.0],
    [right.centerYAnchor constraintEqualToAnchor:left.centerYAnchor],
    [g_mode.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:16.0],
    [g_mode.topAnchor constraintEqualToAnchor:top.bottomAnchor constant:k_gap],
    [g_mode.heightAnchor constraintEqualToConstant:k_group],
    /* (-=S=- 12-09: under the workspace button's middle, the window's when the row has room.) */
    (_transform_centre = [g_transform.centerXAnchor
        constraintEqualToAnchor:_workspaceButton.centerXAnchor]),
    [g_transform.topAnchor constraintEqualToAnchor:g_mode.topAnchor],
    [g_transform.heightAnchor constraintEqualToConstant:k_group],
    [g_view.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-16.0],
    [g_view.topAnchor constraintEqualToAnchor:g_mode.topAnchor],
    [g_view.heightAnchor constraintEqualToConstant:k_group],
    [_editor_header_scroll.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:16.0],
    /* -=S=- (12-09) The workspace button never nearer the left or right group than the standard
     * gap; between them, on the window's middle (a little below required: where the row is too
     * narrow it stands the gap from the group it would touch, as near the middle as it can). */
    [_workspaceButton.leadingAnchor constraintGreaterThanOrEqualToAnchor:left.trailingAnchor
                                                                 constant:k_gap],
    [_workspaceButton.trailingAnchor constraintLessThanOrEqualToAnchor:right.leadingAnchor
                                                              constant:-k_gap],
    [_fileLabel.leadingAnchor constraintGreaterThanOrEqualToAnchor:_workspaceButton.trailingAnchor
                                                           constant:k_gap],
    [_fileLabel.trailingAnchor constraintLessThanOrEqualToAnchor:right.leadingAnchor
                                                        constant:-k_gap],
    [_editor_header_scroll.topAnchor constraintEqualToAnchor:g_mode.topAnchor],
    [_editor_header_scroll.heightAnchor constraintEqualToConstant:k_group],
    [_editor_header_scroll.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor
                                                         constant:-16.0],
    [_status_glass.centerXAnchor constraintEqualToAnchor:_view.centerXAnchor],
    [_status_glass.topAnchor constraintEqualToAnchor:g_mode.topAnchor],
    [_status_glass.heightAnchor constraintEqualToConstant:k_group],
    [_status_glass.leadingAnchor constraintGreaterThanOrEqualToAnchor:safe.leadingAnchor constant:16.0],
    [_status_glass.trailingAnchor constraintLessThanOrEqualToAnchor:safe.trailingAnchor constant:-16.0],
  ]];
}

- (NSString *)statusText
{
  return _status_shown ? _status_label.text : nil;
}

- (NSString *)statusOverlaps
{
  NSMutableArray<NSString *> *names = [NSMutableArray array];
  if (_status_shown) {
    [_view layoutIfNeeded];
    for (UIView *sub in _view.subviews) {
      if (sub == _status_glass || sub.hidden || sub.alpha < 0.01 || CGRectIsEmpty(sub.frame)) {
        continue;
      }
      if (CGRectIntersectsRect(sub.frame, _status_glass.frame)) {
        [names addObject:sub.accessibilityIdentifier ?: sub.accessibilityLabel ?:
                                                        NSStringFromClass(sub.class)];
      }
    }
  }
  return [names componentsJoinedByString:@"; "];
}

/** Shows `text` (a modal operator's header text) in place of the editor's groups, or (nil) the
 * groups again. */
- (void)sk_setStatusText:(NSString *)text
{
  const bool shown = text.length > 0;
  if (shown && ![_status_label.text isEqualToString:text]) {
    _status_label.text = text;
  }
  if (shown == _status_shown) {
    return;
  }
  _status_shown = shown;
  _status_glass.hidden = !shown;
  if (shown) {
    for (UIView *g in _view3d_groups) {
      g.hidden = YES;
    }
    /* The mode's own groups share the row (Edit Mode's select modes, a paint mode's radius and
     * strength, the mode's popovers): they step out too, or the text would lie over them. */
    _g_edit.hidden = YES;
    _g_gp_edit.hidden = YES;
    _g_paint.hidden = YES;
    _g_mode_opts.hidden = YES;
    _editor_header_scroll.hidden = YES;
    _editor_header.trailing.hidden = YES;
  }
  else if (bContext *C = main_context()) {
    /* The groups the editor and mode have, back at once (not a refresh interval later: the
     * row would stand empty after every drag of a transform gizmo). */
    [self refreshWithContext:C];
  }
}

- (void)sk_setReport:(NSString *)text kind:(int)kind
{
  const BOOL shown = text.length > 0;
  if (shown) {
    if (![_report_button.title isEqualToString:text]) {
      _report_button.title = text;
    }
    if (kind != _report_kind || _report_button.icon == nil) {
      _report_kind = kind;
      /* Blender's own symbols for the three kinds; a warning and an error in the system's
       * colours for them (HIG, Color: yellow for caution, red for a problem). */
      _report_button.icon = kind >= 2 ? @"CANCEL" : kind == 1 ? @"ERROR" : @"INFO";
      _report_button.iconColor = kind >= 2 ? UIColor.systemRedColor :
                                 kind == 1 ? UIColor.systemYellowColor :
                                             nil;
    }
    _report_button.accessibilityLabel = [NSString
        stringWithFormat:@"%@: %@", kind >= 2 ? @"Error" : kind == 1 ? @"Warning" : @"Report", text];
  }
  if (_report_button.hidden != !shown) {
    _report_button.hidden = !shown;
    if (shown) {
      UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, text);
    }
  }
  _status_row.hidden = _report_button.hidden && _job_glass.hidden && _hints_glass.hidden;
}

- (void)sk_setKeyHints:(NSString *)hints
{
  const BOOL shown = hints.length > 0;
  if (shown && ![_hints_label.text isEqualToString:hints]) {
    _hints_label.text = hints;
    _hints_glass.accessibilityLabel = [@"Keys: " stringByAppendingString:hints];
    _hints_scroll.contentOffset = CGPointZero;
  }
  if (_hints_glass.hidden != !shown) {
    _hints_glass.hidden = !shown;
  }
  _status_row.hidden = _report_button.hidden && _job_glass.hidden && _hints_glass.hidden;
}

- (void)sk_setJob:(NSString *)name
         progress:(float)progress
           active:(BOOL)active
        canCancel:(BOOL)can_cancel
{
  const BOOL shown = name != nil;
  if (shown) {
    if (![_job_label.text isEqualToString:name]) {
      _job_label.text = name;
    }
    NSString *percent = [NSString stringWithFormat:@"%d%%", int(progress * 100.0f)];
    if (![_job_percent.text isEqualToString:percent]) {
      _job_percent.text = percent;
    }
    _job_progress.progress = MAX(0.0f, MIN(1.0f, progress));
    _job_glass.alpha = active ? 1.0 : 0.6;
    _job_cancel.hidden = !can_cancel;
    _job_cancel.enabled = active;
    _job_glass.accessibilityLabel = [NSString stringWithFormat:@"%@, %@", name, percent];
  }
  if (_job_glass.hidden != !shown) {
    _job_glass.hidden = !shown;
  }
  _status_row.hidden = _report_button.hidden && _job_glass.hidden && _hints_glass.hidden;
}

- (void)sk_showReports:(NSArray<NSArray *> *)reports
{
  /* Blender's Info log for touch: the recent reports, the newest first, each with its kind's
   * symbol and its whole text. */
  UIStackView *rows = [[UIStackView alloc] init];
  rows.axis = UILayoutConstraintAxisVertical;
  rows.spacing = 10.0;
  rows.translatesAutoresizingMaskIntoConstraints = NO;
  for (NSArray *report in reports) {
    const int kind = [report[0] intValue];
    SKLabel *row = [SKLabel labelWithText:report[1]
                                     icon:kind >= 2 ? @"CANCEL" : kind == 1 ? @"ERROR" : @"INFO"];
    row.style = SKLabelStyleBody;
    row.numberOfLines = 0;
    row.iconColor = kind >= 2 ? UIColor.systemRedColor :
                    kind == 1 ? UIColor.systemYellowColor :
                                nil;
    [rows addArrangedSubview:row];
  }
  if (reports.count == 0) {
    SKLabel *none = [SKLabel labelWithText:@"No reports yet" icon:nil];
    none.style = SKLabelStyleBody;
    [rows addArrangedSubview:none];
  }
  UIScrollView *scroll = [[UIScrollView alloc] initWithFrame:CGRectMake(0, 0, 440.0, 320.0)];
  [SKScrollCue attachTo:scroll]; /* -=S=- (sculpt, 12-24) Rules 35, 35c. */
  scroll.accessibilityLabel = @"Reports";
  [scroll addSubview:rows];
  UILayoutGuide *content = scroll.contentLayoutGuide;
  [NSLayoutConstraint activateConstraints:@[
    [rows.leadingAnchor constraintEqualToAnchor:content.leadingAnchor constant:16.0],
    [rows.trailingAnchor constraintEqualToAnchor:content.trailingAnchor constant:-16.0],
    [rows.topAnchor constraintEqualToAnchor:content.topAnchor constant:14.0],
    [rows.bottomAnchor constraintEqualToAnchor:content.bottomAnchor constant:-14.0],
    [rows.widthAnchor constraintEqualToAnchor:scroll.frameLayoutGuide.widthAnchor constant:-32.0],
  ]];
  _reports_listed = reports.count;
  /* From the capsule while it shows, else from the Menus button that asked. */
  SKButton *menus = self.menusButton;
  UIView *from = !_report_button.hidden ? (UIView *)_report_button :
                 (menus != nil && menus.window != nil) ? (UIView *)menus :
                                                         (UIView *)_workspaceButton;
  const CGFloat height = MIN(320.0, MAX(64.0, 34.0 * CGFloat(MAX(reports.count, 1)) + 40.0));
  [SKPopover presentContent:scroll
              preferredSize:CGSizeMake(440.0, height)
                   fromView:from
                  onDismiss:nil];
}

- (void)sk_showStatistics:(NSArray<NSString *> *)lines
{
  /* Blender's status bar statistics as a readout: one line a part (the collection and object,
   * the counts, memory, the version), as read when asked. */
  UIStackView *rows = [[UIStackView alloc] init];
  rows.axis = UILayoutConstraintAxisVertical;
  rows.spacing = 8.0;
  rows.translatesAutoresizingMaskIntoConstraints = NO;
  for (NSString *line in lines) {
    SKLabel *row = [SKLabel labelWithText:line icon:nil];
    row.style = SKLabelStyleBody;
    row.numberOfLines = 0;
    [rows addArrangedSubview:row];
  }
  UIView *content = [[UIView alloc] initWithFrame:CGRectMake(0, 0, 320.0, 200.0)];
  content.accessibilityLabel = @"Statistics";
  [content addSubview:rows];
  [NSLayoutConstraint activateConstraints:@[
    [rows.leadingAnchor constraintEqualToAnchor:content.leadingAnchor constant:16.0],
    [rows.trailingAnchor constraintEqualToAnchor:content.trailingAnchor constant:-16.0],
    [rows.topAnchor constraintEqualToAnchor:content.topAnchor constant:14.0],
  ]];
  _statistics_listed = lines.count;
  SKButton *menus = self.menusButton;
  UIView *from = (menus != nil && menus.window != nil) ? (UIView *)menus : (UIView *)_workspaceButton;
  const CGFloat height = MIN(420.0, 28.0 * CGFloat(MAX(lines.count, 1)) + 28.0);
  [SKPopover presentContent:content
              preferredSize:CGSizeMake(320.0, height)
                   fromView:from
                  onDismiss:nil];
}

- (NSString *)sk_statusState
{
  /* Development (the status check): what the two capsules show now. */
  [_view layoutIfNeeded];
  NSMutableString *text = [NSMutableString string];
  if (_report_button.hidden) {
    [text appendString:@"no report"];
  }
  else {
    [text appendFormat:@"report '%@' kind %d", _report_button.title, _report_kind];
  }
  if (_job_glass.hidden) {
    [text appendString:@"; no job"];
  }
  else {
    [text appendFormat:@"; job '%@' %@, cancel %s", _job_label.text, _job_percent.text,
                       _job_cancel.hidden ? "no" : "yes"];
  }
  if (_hints_glass.hidden) {
    [text appendString:@"; no key hints"];
  }
  else {
    [text appendFormat:@"; key hints '%@' (%.0f pt wide)", _hints_label.text,
                       _hints_glass.frame.size.width];
  }
  /* (For the checks: with one attached a hint shows without the dev step's switch.) */
  [text appendString:SKMenuBuilder.hardwareKeyboardAttached ? @"; hardware keyboard attached" :
                                                               @"; no hardware keyboard"];
  NSMutableArray<NSString *> *over = [NSMutableArray array];
  if (!_status_row.hidden) {
    for (UIView *sub in _view.subviews) {
      if (sub == _status_row || sub.hidden || sub.alpha < 0.01 || CGRectIsEmpty(sub.frame)) {
        continue;
      }
      if (CGRectIntersectsRect(sub.frame, _status_row.frame)) {
        [over addObject:sub.accessibilityIdentifier ?: sub.accessibilityLabel ?:
                                                       NSStringFromClass(sub.class)];
      }
    }
    [text appendFormat:@"; at %.0f,%.0f %.0fx%.0f; over %@", _status_row.frame.origin.x,
                       _status_row.frame.origin.y, _status_row.frame.size.width,
                       _status_row.frame.size.height,
                       over.count ? [over componentsJoinedByString:@", "] : @"nothing"];
  }
  UIView *content = SKPopover.currentContent;
  if ([content.accessibilityLabel isEqualToString:@"Reports"]) {
    [text appendFormat:@"; list of %lu shown", (unsigned long)_reports_listed];
  }
  if ([content.accessibilityLabel isEqualToString:@"Statistics"]) {
    [text appendFormat:@"; statistics of %lu lines shown", (unsigned long)_statistics_listed];
  }
  return text;
}

- (BOOL)sk_statusTapReport
{
  if (_report_button.hidden) {
    return NO;
  }
  [_report_button sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
  return YES;
}

- (BOOL)sk_statusTapCancel
{
  if (_job_glass.hidden || _job_cancel.hidden) {
    return NO;
  }
  [_job_cancel sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
  return YES;
}

- (SKButton *)redoButton
{
  return _redo_button;
}

- (void)sk_workspaceMenu
{
  bContext *C = main_context();
  if (C == nullptr) {
    return;
  }
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  const MainView mv = main_view(C);
  WorkSpace *active = mv.win ? WM_window_get_active_workspace(mv.win) : nullptr;
  for (const WorkSpace &ws : CTX_data_main(C)->workspaces) {
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns(ws.id.name + 2)
                                                 name:ns(ws.id.name + 2)
                                                 icon:nil];
    item.checked = &ws == active;
    [items addObject:item];
  }
  [SKMenuPopover presentItems:items
                        title:@"Workspace"
                     fromView:_workspaceButton
                      handler:^(SKEnumItem *item) {
                        const std::string name = item.identifier.UTF8String;
                        enqueue_edit(nullptr, [name](bContext *C2) {
                          const MainView m = main_view(C2);
                          for (WorkSpace &ws : CTX_data_main(C2)->workspaces) {
                            if (name == ws.id.name + 2 && m.win) {
                              workspace_switch(C2, m.win, &ws);
                            }
                          }
                        });
                      }];
}

/** The drawer's handle: a small capsule centred on the drawer's top edge. */
- (void)sk_buildDrawerHandle
{
  /* Apple's pane divider (HIG, Split Views: a thin divider; Buttons: a hit region of at least
   * 44 x 44 pt): a hairline on the drawer's top edge, taking no touches; its 44 pt touch zone
   * straddles it over both panes, a drag gesture on Blender's view (#gestureRecognizerShouldBegin:)
   * so that taps there stay Blender's. */
  _drawer_handle = [[UIView alloc] initWithFrame:CGRectZero];
  _drawer_handle.backgroundColor = UIColor.clearColor;
  _drawer_handle.userInteractionEnabled = NO;
  _drawer_handle.translatesAutoresizingMaskIntoConstraints = YES;
  _drawer_handle.accessibilityLabel = @"Drawer divider";
  _drawer_handle.accessibilityHint = @"Drag to resize the drawer; drag down to hide it";
  _drawer_handle.isAccessibilityElement = YES;
  _drawer_handle.hidden = YES;
  UIView *line = [[UIView alloc] initWithFrame:CGRectZero];
  line.backgroundColor = UIColor.clearColor; /* -=S=- (sculpt, 12-23, UX rule 31) */
  line.userInteractionEnabled = NO;
  line.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleTopMargin;
  [_drawer_handle addSubview:line];
  _drawer_line = line;

  _drawer_pan = [[UIPanGestureRecognizer alloc] initWithTarget:self
                                                        action:@selector(sk_drawerHandlePan:)];
  _drawer_pan.delegate = self;
  _drawer_pan.name = @"sharit.takes_drag"; /* -=S=- (sculpt, 12-23, rule 27b) */
  /* On Blender's window: the native views are in an overlay window that passes touches through. */
  [(blender_window() ?: (UIView *)_view) addGestureRecognizer:_drawer_pan];
  /* And on the native views (11-29): the half of the zone under the line lies over the drawer's
   * header, whose views take the touch in the overlay window, so from the line down the drawer
   * never moved. As a scroll view does with the buttons in it: a tap stays the button's, a drag
   * across the line is the divider's (the header's own sideways scroll waits for it to decide). */
  if (blender_window() != nil) {
    _drawer_pan_over = [[UIPanGestureRecognizer alloc] initWithTarget:self
                                                               action:@selector(sk_drawerHandlePan:)];
    _drawer_pan_over.maximumNumberOfTouches = 1;
    _drawer_pan_over.delegate = self;
    _drawer_pan_over.name = @"sharit.takes_drag"; /* -=S=- (sculpt, 12-23, rule 27b) */
    [_view addGestureRecognizer:_drawer_pan_over];
  }
  /* Touch down in the zone: lit at once (before the drag starts), never claiming the touch. */
  _drawer_touch = [[UILongPressGestureRecognizer alloc] initWithTarget:self
                                                                action:@selector(sk_drawerTouch:)];
  _drawer_touch.minimumPressDuration = 0.0;
  _drawer_touch.allowableMovement = CGFLOAT_MAX;
  _drawer_touch.cancelsTouchesInView = NO;
  _drawer_touch.delaysTouchesBegan = NO;
  _drawer_touch.delaysTouchesEnded = NO;
  _drawer_touch.delegate = self;
  [(blender_window() ?: (UIView *)_view) addGestureRecognizer:_drawer_touch];
  _drawer_hover = [[UIHoverGestureRecognizer alloc] initWithTarget:self
                                                            action:@selector(sk_drawerHover:)];
  _drawer_hover.delegate = self; /* Alongside Blender's own hover (the Pencil's). */
  [(blender_window() ?: (UIView *)_view) addGestureRecognizer:_drawer_hover];
  _drawer_glow = [[SHEdgeGlow alloc] initWithFrame:CGRectZero];
  [_view addSubview:_drawer_glow];
  [_view addSubview:_drawer_handle];
}

/** Development (workspaces and shelf checks): everything of the drawer's drag that can be checked
 * without a finger: the resize is on Blender's window and enabled; Blender's own one-finger drags
 * wait for it; the zone holds the line and 20 pt either side, not 40 pt away; and the resize's
 * handler is given a drag of `dy` points (up: negative) as the gesture gives it (the workspaces
 * check: 60 pt up, the drawer 60 pt taller; read back by the caller). */
- (NSString *)sk_drawerDragProbe:(CGFloat)dy ok:(BOOL *)r_ok
{
  UIWindow *bw = blender_window();
  const BOOL attached = bw && [bw.gestureRecognizers containsObject:_drawer_pan] &&
                        _drawer_pan.enabled && !_drawer_handle.hidden;
  int pans = 0, waiting = 0;
  NSMutableArray<UIView *> *stack = bw ? [NSMutableArray arrayWithObject:bw] : [NSMutableArray array];
  while (stack.count) {
    UIView *v = stack.lastObject;
    [stack removeLastObject];
    for (UIGestureRecognizer *g in v.gestureRecognizers) {
      /* (Its one-finger drags and holds: #sk_isBlenderOneFinger:.) */
      if ([self sk_isBlenderOneFinger:g]) {
        pans++;
        waiting += [self gestureRecognizer:_drawer_pan shouldBeRequiredToFailByGestureRecognizer:g] ?
                       1 :
                       0;
      }
    }
    [stack addObjectsFromArray:v.subviews];
  }
  const CGRect zone = [self sk_drawerZone];
  const CGRect line = _drawer_handle.frame;
  const CGFloat x = CGRectGetMidX(line), y = CGRectGetMidY(line);
  const BOOL zone_ok = CGRectContainsPoint(zone, CGPointMake(x, y)) &&
                       CGRectContainsPoint(zone, CGPointMake(x, y - 20.0)) &&
                       CGRectContainsPoint(zone, CGPointMake(x, y + 20.0)) &&
                       !CGRectContainsPoint(zone, CGPointMake(x, y - 40.0)) &&
                       !CGRectContainsPoint(zone, CGPointMake(x, y + 40.0));
  /* The handler as the gesture drives it (a recognizer not on a view keeps no state set on it). */
  [self sk_drawerPan:UIGestureRecognizerStateBegan dy:0.0];
  [self sk_drawerPan:UIGestureRecognizerStateChanged dy:dy * 0.5];
  [self sk_drawerPan:UIGestureRecognizerStateEnded dy:dy];
  *r_ok = attached && pans > 0 && waiting == pans && zone_ok;
  return [NSString stringWithFormat:@"the resize is %@ on Blender's window; %d of %d of "
                                    @"Blender's one-finger drags and holds wait for it; the "
                                    @"zone %@ the line and 20 pt either side and %@ 40 pt away",
                                    attached ? @"enabled" : @"NOT enabled", waiting, pans,
                                    zone_ok ? @"holds" : @"does NOT hold",
                                    zone_ok ? @"not" : @"maybe"];
}

/** Development: a drag on the divider in ten steps 80 ms apart (`total` points down in all), as
 * the gesture drives it; each move of the drawer's top is noted by the layout's tick; `done` with
 * a summary once it has settled. Pass: every move had the divider on the drawer's top within a
 * frame (20 ms). */
- (void)sk_drawerDragSteps:(CGFloat)total done:(void (^)(NSString *summary, BOOL ok))done
{
  g_divider_probe = {};
  g_divider_probe.active = true;
  [self sk_drawerPan:UIGestureRecognizerStateBegan dy:0.0];
  for (int i = 1; i <= 10; i++) {
    const CGFloat dy = total * CGFloat(i) / 10.0;
    const UIGestureRecognizerState state = i < 10 ? UIGestureRecognizerStateChanged :
                                                    UIGestureRecognizerStateEnded;
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(0.08 * double(i) * NSEC_PER_SEC)),
                   dispatch_get_main_queue(),
                   ^{
                     [self sk_drawerPan:state dy:dy];
                   });
  }
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(1.5 * NSEC_PER_SEC)),
                 dispatch_get_main_queue(),
                 ^{
                   g_divider_probe.active = false;
                   /* After the drag too: nothing of Blender's left running. */
                   const std::string after = drag_modals_running();
                   if (!after.empty()) {
                     g_divider_probe.modal += (g_divider_probe.modal.empty() ? "" : "; ") +
                                              std::string("after: ") + after;
                   }
                   const BOOL ok = g_divider_probe.moves >= 5 &&
                                   g_divider_probe.matched == g_divider_probe.moves &&
                                   g_divider_probe.full_width == g_divider_probe.moves &&
                                   g_divider_probe.worst_ms < 20.0 &&
                                   g_divider_probe.modal.empty();
                   done([NSString
                            stringWithFormat:@"%d moves of the drawer's top, the divider on it "
                                             @"after %d, full width %d; worst %.1f pt off, %.1f "
                                             @"ms after the move; Blender's drag operators "
                                             @"running: %s",
                                             g_divider_probe.moves,
                                             g_divider_probe.matched,
                                             g_divider_probe.full_width,
                                             g_divider_probe.worst_px,
                                             g_divider_probe.worst_ms,
                                             g_divider_probe.modal.empty() ?
                                                 "none" :
                                                 g_divider_probe.modal.c_str()],
                        ok);
                 });
}

/** The divider's zone in the host view (44 pt straddling the line), empty while it's hidden. */
- (CGRect)sk_drawerZone
{
  if (_drawer_handle.hidden) {
    return CGRectNull;
  }
  /* (editors, 11-29) A drawer on the left edge has an upright divider: 44 pt across it. */
  const CGRect f = _drawer_handle.frame;
  return f.size.height > f.size.width ? CGRectInset(f, -22.0 + 1.0, 0.0) :
                                        CGRectInset(f, 0.0, -22.0 + 1.0);
}

/** -=S=- (sculpt, 12-23, UX rule 31) The divider draws nothing at rest; a finger down in its zone, a
 * drag of it or a pointer over it lights the drawer's edge from behind, as the tool column's light. */
- (void)sk_drawerLight
{
  const BOOL lit = _drawer_lit_touch || _drawer_lit_hover ||
                   _drawer_pan.state == UIGestureRecognizerStateBegan ||
                   _drawer_pan.state == UIGestureRecognizerStateChanged ||
                   _drawer_pan_over.state == UIGestureRecognizerStateBegan ||
                   _drawer_pan_over.state == UIGestureRecognizerStateChanged;
  const CGRect f = _drawer_handle.frame;
  if (f.size.height > f.size.width) {
    /* A side drawer: its right edge. */
    [_drawer_glow setRim:CGRectMake(CGRectGetMidX(f) - 200.0, f.origin.y, 200.0, f.size.height)
                    side:CGRectMaxXEdge];
  }
  else {
    [_drawer_glow setRim:CGRectMake(f.origin.x, CGRectGetMidY(f), f.size.width, 200.0)
                    side:CGRectMinYEdge];
  }
  _drawer_glow.lit = lit && !_drawer_handle.hidden;
}

/** Development (UX rule 31's test): what keeps the divider lit. */
- (NSString *)sk_drawerLitSaid
{
  return [NSString stringWithFormat:@"lit_touch=%d lit_hover=%d lit_pan=%ld lit_over=%ld",
                                    int(_drawer_lit_touch), int(_drawer_lit_hover),
                                    long(_drawer_pan.state), long(_drawer_pan_over.state)];
}

- (void)sk_drawerTouch:(UILongPressGestureRecognizer *)touch
{
  _drawer_lit_touch = touch.state == UIGestureRecognizerStateBegan ||
                      touch.state == UIGestureRecognizerStateChanged;
  [self sk_drawerLight];
}

/** -=S=- (editors, 12-24) The pointer went onto a native control (a bar, a list, the dock), which
 * Blender does not hear of: no asset or file stays lit under where it was. */
- (void)sk_overNative:(UIHoverGestureRecognizer *)hover
{
  if (hover.state == UIGestureRecognizerStateBegan) {
    unlight_files();
  }
  UIWindow *window = hover.view.window;
  /* (Not as it ends: the pointer is where it was last. The Pencil's hover has a height.) */
  if (window != nil && hover.zOffset <= 0.0 &&
      ELEM(hover.state, UIGestureRecognizerStateBegan, UIGestureRecognizerStateChanged))
  {
    const CGPoint at = [window convertPoint:[hover locationInView:nil]
                          toCoordinateSpace:window.screen.coordinateSpace];
#ifndef WITH_SHARIT_IPAD
    if (GHOST_iosBenchPointerDrives()) {
      return; /* -=S=- (sculpt, 12-25, rule 47) Bench builds only: the Mac's own, at rest. */
    }
#endif
    GHOST_iosPointerOverNative(float(at.x), float(at.y));
  }
}

/** -=S=- (interface, 12-25, A92) Whether the N Panel or the Add-ons pane is shown there. */
- (BOOL)sk_sidebarAtScreen:(CGPoint)on_screen
{
  for (UIView *pane in @[ _sidebar_glass ?: (id)[NSNull null], _addons_glass ?: (id)[NSNull null] ])
  {
    if (![pane isKindOfClass:UIView.class] || pane.window == nil || pane.hidden ||
        pane.alpha < 0.05)
    {
      continue;
    }
    const CGPoint at = [pane convertPoint:on_screen
                      fromCoordinateSpace:pane.window.screen.coordinateSpace];
    if (CGRectContainsPoint(pane.bounds, at)) {
      return YES;
    }
  }
  return NO;
}

- (BOOL)sk_sidebarAtBlender:(const int *)xy
{
  UIWindow *blender = blender_window();
  const wmWindowManager *wm = G_MAIN->wm.first();
  const wmWindow *win = wm ? wm->windows.first() : nullptr;
  if (blender == nil || win == nullptr) {
    return NO;
  }
  const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / MAX(blender.bounds.size.width, 1.0);
  const CGPoint at = CGPointMake(xy[0] / s, (WM_window_native_pixel_y(win) - xy[1]) / s);
  return [self sk_sidebarAtScreen:[blender convertPoint:at
                                      toCoordinateSpace:blender.screen.coordinateSpace]];
}

- (void)sk_drawerHover:(UIHoverGestureRecognizer *)hover
{
  const BOOL in_zone = CGRectContainsPoint([self sk_drawerZone], [hover locationInView:_view]);
  _drawer_lit_hover = in_zone && (hover.state == UIGestureRecognizerStateBegan ||
                                  hover.state == UIGestureRecognizerStateChanged);
  [self sk_drawerLight];
}

/** The touch and hover lights watch alongside everything (they never take a touch). */
- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)other
{
  return gesture == _drawer_touch || other == _drawer_touch || gesture == _drawer_hover ||
         other == _drawer_hover || gesture == _native_hover || other == _native_hover;
}

/** A one-finger gesture of Blender's (GHOST's): its drag, and its hold (in Classic Touch a held
 * finger presses at once and carries the drag itself, which ran Blender's box select under a
 * divider drag held before it moved). Not the divider's own lights. */
- (BOOL)sk_isBlenderOneFinger:(UIGestureRecognizer *)other
{
  if (other == _drawer_pan || other == _drawer_pan_over || other == _drawer_touch ||
      other == _drawer_hover)
  {
    return NO;
  }
  if ([other isKindOfClass:UIPanGestureRecognizer.class]) {
    return ((UIPanGestureRecognizer *)other).maximumNumberOfTouches == 1;
  }
  if ([other isKindOfClass:UILongPressGestureRecognizer.class]) {
    return ((UILongPressGestureRecognizer *)other).numberOfTouchesRequired == 1;
  }
  return NO;
}

/** Blender's one-finger drag and hold wait for the resize to decide, for a touch that starts in
 * the divider's zone only (the resize takes no other touch, #gestureRecognizer:shouldReceiveTouch:,
 * so elsewhere nothing waits); in the zone the resize wins and Blender gets nothing of that
 * touch (before, its drag could take the touch first and the drawer never moved; its hold
 * pressed and dragged a box select along with the resize). */
- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldBeRequiredToFailByGestureRecognizer:(UIGestureRecognizer *)other
{
  if (gesture == _drawer_pan_over) {
    /* A native scroll view's own drag (the drawer's header scrolls sideways). */
    return other != _drawer_pan && [other isKindOfClass:UIPanGestureRecognizer.class];
  }
  return gesture == _drawer_pan && [self sk_isBlenderOneFinger:other];
}

/** The resize follows only touches that start in the divider's zone. */
- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture shouldReceiveTouch:(UITouch *)touch
{
  if (gesture != _drawer_pan && gesture != _drawer_pan_over) {
    return YES;
  }
  return !_drawer_handle.hidden &&
         CGRectContainsPoint([self sk_drawerZone], [touch locationInView:_view]);
}

/** The drawer's resize begins only for a mostly vertical drag starting within 22 pt of the
 * divider line, either side (Apple's divider touch zone, 44 pt); anything else is Blender's, or
 * the native view's it landed on. */
- (BOOL)gestureRecognizerShouldBegin:(UIGestureRecognizer *)gesture
{
  if (gesture == _drawer_touch) {
    return CGRectContainsPoint([self sk_drawerZone], [gesture locationInView:_view]);
  }
  if (gesture != _drawer_pan && gesture != _drawer_pan_over) {
    return YES;
  }
  if (_drawer_handle.hidden) {
    return NO;
  }
  /* Where the finger went down decides (#gestureRecognizer:shouldReceiveTouch:), not where it is
   * now (11-29): a drag is recognised some 10 pt on, which is outside the zone for a finger that
   * went down in its outer half and moves away from the line, or that sets off fast, and the
   * drawer never moved (the 3D view turned instead). */
  const CGPoint v = [(UIPanGestureRecognizer *)gesture velocityInView:_view];
  /* (editors, 11-29) Across the divider: sideways for a drawer on the left edge. */
  return frame_drawer_side_pt() > 0.0f ? fabs(v.x) > fabs(v.y) : fabs(v.y) > fabs(v.x);
}

/** A drag on the divider resizes the drawer (the frame keeps it between 120 pt and half the
 * window); let go well under the minimum and the drawer hides (HIG: "Consider letting people hide
 * a pane"), shown again with the drawer button or the Editors list. */
- (void)sk_drawerHandlePan:(UIPanGestureRecognizer *)pan
{
  if (frame_drawer_side_pt() > 0.0f || _drawer_side_drag) {
    [self sk_drawerPan:pan.state dx:[pan translationInView:_view].x];
    return;
  }
  [self sk_drawerPan:pan.state dy:[pan translationInView:_view].y];
}

/** (editors, 11-29) The same resize for a drawer on the left edge: `dx` points to the right from
 * where the drag began; the frame keeps the width between 320 pt and two thirds of the window,
 * and let go under 70 pt the drawer hides. */
- (void)sk_drawerPan:(UIGestureRecognizerState)state dx:(CGFloat)dx
{
  [self sk_drawerLight];
  if (state == UIGestureRecognizerStateBegan) {
    _drawer_drag_start = CGFloat(frame_drawer_side_pt());
    _drawer_side_drag = YES;
    return;
  }
  const bool ended = state == UIGestureRecognizerStateEnded;
  if (state != UIGestureRecognizerStateChanged) {
    _drawer_side_drag = NO;
  }
  if (state != UIGestureRecognizerStateChanged && !ended) {
    return;
  }
  const CGFloat wanted = _drawer_drag_start + dx;
  enqueue_edit(nullptr, [wanted, ended](bContext *) {
    if (wanted < CGFloat(frame_drawer_hide_pt())) {
      if (ended) {
        frame_drawer_set(false);
      }
      return;
    }
    frame_drawer_width_set(float(wanted));
  });
}

/** The drawer's resize for a drag in `state`, `dy` points down from where it began. */
- (void)sk_drawerPan:(UIGestureRecognizerState)state dy:(CGFloat)dy
{
  [self sk_drawerLight];
  if (state == UIGestureRecognizerStateBegan) {
    _drawer_drag_start = CGFloat(frame_drawer_height_pt());
    return;
  }
  if (state != UIGestureRecognizerStateChanged && state != UIGestureRecognizerStateEnded) {
    return;
  }
  const CGFloat wanted = _drawer_drag_start - dy;
  const bool ended = state == UIGestureRecognizerStateEnded;
  enqueue_edit(nullptr, [wanted, ended](bContext *) {
    /* (Under 70 pt; under half a row for the asset shelf.) */
    if (wanted < CGFloat(frame_drawer_hide_pt())) {
      if (ended) {
        frame_drawer_set(false);
      }
      return;
    }
    frame_drawer_height_set(float(wanted));
  });
}

/** While the drawer shows nothing native is behind or over it: the tool column (and the undo
 * group under it) ends above it, the divider rides its top edge and the puck keeps above it.
 * Hidden, all of that is back. */
/** While the mode's tools are more than the column's room: whole rows and half of the next one
 * show (Apple's cue that there's more), and the scroll indicator flashes once for the mode. */
/** (editors, 12-06) The column's room from its top: to the room kept for Undo, Redo and the puck
 * above the window's foot (#_tools_room), and never past the sections' gap above Undo (a drawer
 * pushes Undo up into it). */
- (CGFloat)sk_toolsRoom
{
  const CGFloat tools_top = CGRectGetMinY([_tools_glass convertRect:_tools_glass.bounds
                                                             toView:_view]);
  const CGFloat h = _view.bounds.size.height;
  if ([self sk_toolsReachBottom]) {
    /* -=S=- (12-09) The arrows hidden: to the window's bottom edge, or the gap above a drawer. */
    CGFloat bottom = h;
    const CGFloat top = CGFloat(frame_drawer_top_pt());
    if ([self sk_bottomDrawerShows]) {
      bottom = h - top - k_above_drawer;
    }
    return bottom - tools_top;
  }
  CGFloat bottom = h - _tools_room;
  if (_undo_top.active) {
    bottom = MIN(bottom, _undo_top_y - k_tool_section_gap);
  }
  return bottom - tools_top;
}

/** -=S=- (interface, 12-09, the user: "if the toolbar can be displayed, the whole thing can be
 * displayed from top to bottom, all the way to the bottom of the very bottom of the app or the
 * screen ... only clip it ... when we open the drawer or we enable the undo and redo buttons"):
 * with the Undo and Redo arrows hidden, the column's room runs to the window's bottom edge (the
 * view's, not the safe area's: its last tool scrolls clear of the home indicator by the scroll's
 * bottom inset), cut by the screen's edge with the edge's fade, no half-row snap; above a drawer,
 * the gap above its top. With the arrows shown, the room under the column stays theirs and the
 * puck's (#_tools_room), as before. */
- (BOOL)sk_toolsReachBottom
{
  return _undo_glass != nil && _undo_glass.hidden;
}

/** A drawer showing along the window's bottom (open, not folded, taller than its base). */
- (BOOL)sk_bottomDrawerShows
{
  const CGFloat top = CGFloat(frame_drawer_top_pt());
  const CGFloat base = MAX(CGFloat(frame_drawer_base_pt()), _view.safeAreaInsets.bottom);
  return frame_drawer_open() && !frame_drawer_collapsed() && top > base + 1.0;
}

/** The column's foot: the room's constraint and the scroll's bottom inset, for the arrows shown
 * or hidden and a drawer showing or not (#sk_toolsReachBottom). */
- (void)sk_placeToolsFoot
{
  const BOOL reach = [self sk_toolsReachBottom];
  const BOOL drawer = [self sk_bottomDrawerShows];
  CGFloat constant = -_tools_room;
  if (reach) {
    constant = drawer ? -(CGFloat(frame_drawer_top_pt()) + k_above_drawer) : 0.0;
  }
  if (_tools_bottom && fabs(_tools_bottom.constant - constant) > 0.25) {
    _tools_bottom.constant = constant;
  }
  if (_tools_above_undo && _tools_above_undo.active == reach) {
    _tools_above_undo.active = !reach; /* (Their place, hidden, holds nothing up.) */
  }
  /* (To the screen's edge: the last tool scrolls clear of the home indicator, the standard gap
   * above the safe area's bottom, where a finger can tap it.) */
  const CGFloat inset = (reach && !drawer) ? _view.safeAreaInsets.bottom + k_gap : 0.0;
  UIScrollView *scroll = _tool_scroll;
  if (scroll && fabs(scroll.contentInset.bottom - inset) > 0.25) {
    UIEdgeInsets in = scroll.contentInset;
    in.bottom = inset;
    scroll.contentInset = in;
  }
}

/** The height the column takes in `room`: all of it when it fits, else cut half way through the
 * lowest row whose middle fits (#sk_snapToolColumn's rule, measured on the rows as laid out). */
- (CGFloat)sk_columnHeightForRoom:(CGFloat)room content:(CGFloat)content
{
  if (content <= room + 0.5 || room <= k_tool_pitch) {
    return MIN(content, MAX(room, 0.0));
  }
  [_tool_column layoutIfNeeded];
  CGFloat height = 0.0;
  std::function<void(UIView *)> walk = [&](UIView *v) {
    for (UIView *sub in v.subviews) {
      if ([sub isKindOfClass:SKButton.class]) {
        const CGFloat mid = CGRectGetMidY([sub convertRect:sub.bounds toView:_tool_column]);
        if (mid <= room && mid > height) {
          height = mid;
        }
      }
      else {
        walk(sub);
      }
    }
  };
  walk(_tool_column);
  return height < k_tool_row * 0.5 ? k_tool_pitch * 0.5 : height;
}

/**
 * (editors, 12-06) Undo and Redo: at their own place, the sections' gap under the column as the
 * column stands with no drawer, while a drawer grows; once the drawer's top comes the gap under
 * them, pushed up with it, frame by frame as it is dragged; back to their place as it goes down
 * again (the user: they "pop and snap" up and down; a drawer drag is smooth). Set in the same
 * pass as the drawer (#sk_refreshDrawerRoom), with no animation: the column's own cut steps (whole
 * and half rows, #sk_snapToolColumn) no longer move them.
 */
/** (editors, 12-07) The puck moved, shrank, grew or hid: Undo and the column follow its group
 * (#sk_placeUndo). */
- (void)sk_puckLayoutChanged
{
  if (_puck_relayout) {
    return;
  }
  _puck_relayout = YES;
  [self sk_refreshDrawerRoom];
  [self sk_keepDotClear]; /* -=S=- (editors, 12-18) */
  _puck_relayout = NO;
}

/** (editors, 12-07) The launch's puck: its dot the standard gap right of the Undo and Redo group,
 * level with its middle, again each time Undo is placed (the column's room settles over the
 * launch's first moments, and after a mode change), until the person opens the puck or moves it
 * from there: then it is theirs for the session. */
/** -=S=- (interface, 12-09; decision 44, "a moved puck stays moved") The person put the puck
 * where it is: dragged this session, or a place they dragged it to before (saved by the puck only
 * for a person's drag), which wins over the home at every launch. */
- (BOOL)sk_puckPlacedByPerson
{
  return _puck.movedByPerson ||
         (_puck.positionDefaultsKey.length &&
          [NSUserDefaults.standardUserDefaults stringForKey:_puck.positionDefaultsKey] != nil);
}

- (void)sk_placePuckHome
{
  if (_puck == nil || _undo_glass == nil || !_puck_home_follows) {
    return;
  }
  if (!_puck.collapsed || [self sk_puckPlacedByPerson]) {
    _puck_home_follows = NO; /* Opened, or dragged by the person: theirs for the session. */
    return;
  }
  [_view layoutIfNeeded];
  const CGRect undo = [_undo_glass convertRect:_undo_glass.bounds toView:_puck.superview];
  if (CGRectIsEmpty(undo) || CGRectGetMaxY(undo) < 1.0) {
    return;
  }
  constexpr CGFloat k_dot_radius = 15.0; /* (`SKPuck`'s dot, 30 pt.) */
  /* -=S=- (interface, 12-09; decision 44: "the puck is there, but it's minimized", at the bottom
   * left) The standard gap right of the tool column (Undo's column) and above the window's
   * bottom edge (its safe area, the status bar's room), or above an open drawer as Undo keeps. */
  const CGFloat h = _view.bounds.size.height;
  const CGFloat base = MAX(CGFloat(frame_drawer_base_pt()), _view.safeAreaInsets.bottom);
  const CGFloat top = CGFloat(frame_drawer_top_pt());
  CGFloat floor_y = h - base - k_gap;
  if (frame_drawer_open() && !frame_drawer_collapsed() && top > base + 1.0) {
    floor_y = MIN(floor_y, h - top - k_above_drawer);
  }
  const CGPoint at = CGPointMake(CGRectGetMaxX(undo) + k_gap + k_dot_radius,
                                 floor_y - k_dot_radius);
  if (hypot(at.x - CGRectGetMidX(_puck.visibleFrame), at.y - CGRectGetMidY(_puck.visibleFrame)) >
      0.5)
  {
    NSString *key = _puck.positionDefaultsKey;
    _puck.positionDefaultsKey = nil; /* (The person's own spot, if any, stays saved.) */
    [_puck moveToCenter:at animated:NO];
    _puck.positionDefaultsKey = key;
  }
}

/** -=S=- (editors, 12-18; the master, for Build 9: "a control that blocks a tool button is a 1.05
 * fault") Whether the dot's touch target, the square around its circle `r` from `c` (and a 2 pt
 * gap), lies over one of `avoid`. */
static bool dot_over(const CGPoint c, const CGFloat r, const std::vector<CGRect> &avoid)
{
  const CGRect t = CGRectMake(c.x - r - 2.0, c.y - r - 2.0, 2.0 * (r + 2.0), 2.0 * (r + 2.0));
  for (const CGRect &a : avoid) {
    if (CGRectIntersectsRect(t, a)) {
      return true;
    }
  }
  return false;
}

/** The nearest place to `want`, inside `room` (the dot's centre's range), where the dot covers
 * none of `avoid`: pushed off each control it lies over by the shortest way, three steps deep,
 * then a search of the room. When none fits its 44 pt target (a very small view: the master,
 * 12-18), its home: the room's lower left. */
static CGPoint dot_clear_spot(const CGPoint want,
                              const CGFloat r,
                              const CGRect room,
                              const std::vector<CGRect> &avoid)
{
  auto clamp = [&](CGPoint p) {
    p.x = MAX(CGRectGetMinX(room), MIN(p.x, CGRectGetMaxX(room)));
    p.y = MAX(CGRectGetMinY(room), MIN(p.y, CGRectGetMaxY(room)));
    return p;
  };
  const CGPoint start = clamp(want);
  if (!dot_over(start, r, avoid)) {
    return start;
  }
  auto dist = [&](const CGPoint p) { return hypot(p.x - want.x, p.y - want.y); };
  const CGFloat d = r + 2.0 + 0.5;
  std::vector<CGPoint> level = {start};
  bool found = false;
  CGPoint best = start;
  for (int depth = 0; depth < 3 && !level.empty(); depth++) {
    std::vector<CGPoint> next;
    for (const CGPoint p : level) {
      const CGRect t = CGRectMake(p.x - d, p.y - d, 2.0 * d, 2.0 * d);
      for (const CGRect &a : avoid) {
        if (!CGRectIntersectsRect(t, a)) {
          continue;
        }
        for (const CGPoint q : {CGPointMake(CGRectGetMinX(a) - d, p.y),
                                CGPointMake(CGRectGetMaxX(a) + d, p.y),
                                CGPointMake(p.x, CGRectGetMinY(a) - d),
                                CGPointMake(p.x, CGRectGetMaxY(a) + d)})
        {
          const CGPoint c = clamp(q);
          if (!dot_over(c, r, avoid)) {
            if (!found || dist(c) < dist(best)) {
              best = c;
              found = true;
            }
          }
          else {
            next.push_back(c);
          }
        }
      }
    }
    level.swap(next);
  }
  if (found) {
    return best;
  }
  /* (A corner the pushes don't reach: the room, every 8 pt.) */
  for (CGFloat y = CGRectGetMinY(room); y <= CGRectGetMaxY(room); y += 8.0) {
    for (CGFloat x = CGRectGetMinX(room); x <= CGRectGetMaxX(room); x += 8.0) {
      const CGPoint c = CGPointMake(x, y);
      if ((!found || dist(c) < dist(best)) && !dot_over(c, r, avoid)) {
        best = c;
        found = true;
      }
    }
  }
  return found ? best : CGPointMake(CGRectGetMinX(room), CGRectGetMaxY(room));
}

/** -=S=- (editors, 12-18; the master, for Build 9) The dot covers no native control: where the
 * person left it, or where the layout put it (a puck closed where it stood, its home), it shows
 * only while that spot is free. Else it shows the nearest place clear of every native control
 * (the tool column, Undo and Redo, the top row, the dock, the bars, the capsules), inside the
 * main editor's room above an open drawer and right of a side one. Again at every layout: a
 * workspace switched, the drawer opened, the window resized or turned. Never saved: the spot
 * saved stays the person's, and the dot goes back to it once it is free (the UV Editing tool
 * column under a dot left from Animation, 12-18: Annotate and Measure couldn't be tapped). Its
 * touch target is its circle, 44 pt across at least (`SKPuck`'s `pointInside`). */
- (void)sk_keepDotClear
{
  SKPuck *puck = _puck;
  if (puck == nil || _dot_clearing || puck.hidden || puck.superview != _view || puck.touched ||
      puck.capturesTouches)
  {
    return;
  }
  if (!puck.collapsed || puck.accessoryShown) {
    _dot_cleared = NO;
    return;
  }
  const CGSize size = _view.bounds.size;
  if (size.width < 1.0 || size.height < 1.0) {
    return;
  }
  const CGRect vf = puck.visibleFrame;
  const CGPoint now = CGPointMake(CGRectGetMidX(vf), CGRectGetMidY(vf));
  if (_dot_cleared && hypot(now.x - _dot_cleared_to.x, now.y - _dot_cleared_to.y) > 2.0) {
    _dot_cleared = NO; /* Moved since: a drag of the person's, or the layout's own placing. */
  }
  const CGPoint want = _dot_cleared ? _dot_wanted : now;
  const CGFloat r = MAX(vf.size.width * 0.5 + 4.0, SKTheme.minimumHitSize * 0.5);
  /* The room: the window's safe area, the margin the puck keeps from its sides; the main
   * editor's rectangle; above an open drawer and right of a side one, the standard gap. */
  CGRect room = CGRectInset(UIEdgeInsetsInsetRect(_view.bounds, _view.safeAreaInsets), 8.0, 8.0);
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *main = screen ? frame_main_area(screen) : nullptr;
  if (main && win) {
    const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / size.width;
    const CGFloat win_h = CGFloat(WM_window_native_pixel_y(win));
    if (s > 0.0) {
      const CGRect area = CGRectMake(CGFloat(main->totrct.xmin) / s,
                                     (win_h - CGFloat(main->totrct.ymax + 1)) / s,
                                     CGFloat(BLI_rcti_size_x(&main->totrct) + 1) / s,
                                     CGFloat(BLI_rcti_size_y(&main->totrct) + 1) / s);
      const CGRect in = CGRectIntersection(room, area);
      if (!CGRectIsNull(in) && in.size.width > 4.0 * r && in.size.height > 4.0 * r) {
        room = in;
      }
    }
  }
  const bool open = frame_drawer_open() && !frame_drawer_collapsed();
  const CGFloat top = CGFloat(frame_drawer_top_pt()), side = CGFloat(frame_drawer_side_pt());
  if (open && top > CGFloat(frame_drawer_base_pt()) + 1.0) {
    room.size.height = MIN(CGRectGetMaxY(room), size.height - top - k_gap) - room.origin.y;
  }
  if (open && side > 1.0 && side + k_gap > room.origin.x) {
    room.size.width -= side + k_gap - room.origin.x;
    room.origin.x = side + k_gap;
  }
  room = CGRectInset(room, r, r); /* (The centre's range.) */
  if (room.size.width < 0.0 || room.size.height < 0.0) {
    return;
  }
  /* What it may not cover: the native groups and controls on the layout (its own view's
   * children, as #native_rects names them), not the puck, the drawer's divider (a hairline taking
   * no touch of the dot's) or a view that spans the window (a container). */
  std::vector<CGRect> avoid;
  for (UIView *sub in _view.subviews) {
    if (sub == puck || sub == _drawer_handle || [sub isKindOfClass:SHEdgeGlow.class] ||
        sub.hidden || sub.alpha < 0.01 ||
        !sub.userInteractionEnabled || CGRectIsEmpty(sub.frame))
    {
      continue;
    }
    const CGRect f = sub.frame;
    if (f.size.width * f.size.height > 0.4 * size.width * size.height) {
      continue;
    }
    avoid.push_back(f);
  }
  const CGPoint at = dot_clear_spot(want, r, room, avoid);
  _dot_clearing = YES;
  if (hypot(at.x - now.x, at.y - now.y) > 0.5) {
    NSString *key = puck.positionDefaultsKey;
    puck.positionDefaultsKey = nil; /* (The person's own spot stays saved.) */
    [puck moveToCenter:at animated:NO];
    puck.positionDefaultsKey = key;
  }
  _dot_clearing = NO;
  const CGRect moved = puck.visibleFrame;
  _dot_cleared_to = CGPointMake(CGRectGetMidX(moved), CGRectGetMidY(moved));
  _dot_cleared = hypot(_dot_cleared_to.x - want.x, _dot_cleared_to.y - want.y) > 0.5;
  _dot_wanted = want;
}

- (void)sk_placeUndo
{
  if (_undo_glass == nil || _tools_glass == nil || _undo_top == nil || _tool_column == nil) {
    return;
  }
  const CGFloat h = _view.bounds.size.height;
  if (h < 1.0) {
    return;
  }
  const CGFloat tools_top = CGRectGetMinY([_tools_glass convertRect:_tools_glass.bounds
                                                             toView:_view]);
  /* (Undo's place, and the puck dot's beside it, from the room kept for them: the same with the
   * arrows hidden, where the column runs on past it, #sk_toolsReachBottom.) */
  const CGFloat room0 = h - _tools_room - tools_top;
  const CGFloat content =
      _tool_buttons.count ?
          [_tool_column systemLayoutSizeFittingSize:UILayoutFittingCompressedSize].height :
          0.0;
  const CGFloat anchor = tools_top + [self sk_columnHeightForRoom:room0 content:content] +
                         k_tool_section_gap;
  CGFloat y = anchor;
  const CGFloat top = CGFloat(frame_drawer_top_pt()); /* From the window's bottom; 0: none. */
  const CGFloat base = MAX(CGFloat(frame_drawer_base_pt()), _view.safeAreaInsets.bottom);
  if (frame_drawer_open() && !frame_drawer_collapsed() && top > base + 1.0) {
    y = MIN(anchor, h - top - k_above_drawer - _undo_glass.bounds.size.height);
  }
  /* (editors, 12-07) The on-screen stick and L1 / L2 over the expanded puck reach up into the
   * column's band from the puck's home: Undo (and the column, which ends above Undo) stays the
   * standard gap above them, as above a drawer. */
  if (_puck && _puck_sided) {
    if (_puck.movedByPerson && !_puck_sided_moved) {
      _puck_sided = NO; /* The person dragged it: that spot is theirs. */
    }
    else if (!touch_puck_open(_puck) || (_puck_sided_pad && !_puck.accessoryShown)) {
      /* Closed to its dot again (or the Slim puck's axis puck gone): back where it was opened. */
      _puck_sided = NO;
      NSString *key = _puck.positionDefaultsKey;
      _puck.positionDefaultsKey = nil;
      [_puck moveToCenter:_puck_sided_from animated:YES];
      _puck.positionDefaultsKey = key;
    }
  }
  if (touch_puck_open(_puck)) {
    const CGRect group = _puck.visibleFrame;
    const CGRect uf = _undo_glass.frame;
    const CGRect band = CGRectMake(CGRectGetMinX(uf) - k_gap, 0.0, uf.size.width + 2.0 * k_gap, h);
    if (CGRectIntersectsRect(group, band)) {
      const CGFloat above = CGRectGetMinY(group) - k_gap - _undo_glass.bounds.size.height;
      if (above >= tools_top + k_tool_pitch) {
        y = MIN(y, above);
      }
      else {
        /* -=S=- (interface, 12-11) No room for Undo above the open puck (the drawer open over
         * half the window, the node editor in it: run 52's layout check, Undo under L1 and the
         * stick): the open puck moves right of Undo's column, the standard gap from it, and
         * comes back when it closes. Never saved: the spot saved stays the person's. */
        const CGRect pf = _puck.frame;
        const CGPoint now = CGPointMake(CGRectGetMidX(pf), CGRectGetMidY(pf));
        const CGPoint to = CGPointMake(now.x + (CGRectGetMaxX(band) - CGRectGetMinX(group)),
                                       now.y);
        if (!_puck_sided) {
          _puck_sided = YES;
          _puck_sided_from = now;
          _puck_sided_moved = _puck.movedByPerson;
          _puck_sided_pad = _puck.accessoryShown;
        }
        NSString *key = _puck.positionDefaultsKey;
        _puck.positionDefaultsKey = nil;
        [_puck moveToCenter:to animated:NO];
        _puck.positionDefaultsKey = key;
      }
    }
  }
  _undo_top_y = y;
  _undo_anchor_y = anchor;
  if (!_undo_top.active || fabs(_undo_top.constant - y) > 0.25) {
    _undo_top.constant = y;
    _undo_top.active = YES;
  }
  [self sk_placePuckHome];
}

- (void)sk_snapToolColumn
{
  if (_tools_snap == nil || _tools_glass == nil || _tool_column == nil) {
    return;
  }
  const CGFloat room = [self sk_toolsRoom];
  const CGFloat content = [_tool_column systemLayoutSizeFittingSize:UILayoutFittingCompressedSize]
                              .height;
  if ([self sk_toolsReachBottom]) {
    /* -=S=- (12-09) To the screen's edge or the gap above a drawer, whatever row is cut there: the
     * scroll's edge fade dissolves it (#sk_toolsReachBottom). */
    if (_tools_snap.active) {
      _tools_snap.active = NO;
    }
    if (content > room + 0.5 && room > k_tool_pitch && _tools_flashed != _tools_mode) {
      _tools_flashed = _tools_mode;
      [_view layoutIfNeeded];
      [(SHToolScrollView *)_tool_scroll sk_glowPulse];
    }
    return;
  }
  /* (editors, 12-06) A drawer pushing Undo up: the column ends the gap above Undo wherever that
   * is, frame by frame with the drawer, its cut row dissolving in the scroll's edge fade; no
   * half-row steps (the user: "that fade pop ... I want to get rid of all the popping"). Undo's
   * own place is where the half-row cut ends, so leaving or reaching it changes nothing. */
  if (_undo_top.active && _undo_top_y < _undo_anchor_y - 0.25 && content > room + 0.5) {
    const CGFloat height = MAX(room, 0.0);
    if (!_tools_snap.active || fabs(_tools_snap.constant - height) > 0.25) {
      _tools_snap.constant = height;
      _tools_snap.active = YES;
    }
    return;
  }
  const bool scrolls = content > room + 0.5 && room > k_tool_pitch;
  if (scrolls) {
    /* Half of a row at the cut-off edge: the middle of the lowest row whose middle fits in the
     * room, measured on the rows as laid out (the sections' gaps and glass insets between them:
     * TBL's first try counted whole pitches and cut in a gap). */
    [_tool_column layoutIfNeeded];
    CGFloat height = 0.0;
    std::function<void(UIView *)> walk = [&](UIView *v) {
      for (UIView *sub in v.subviews) {
        if ([sub isKindOfClass:SKButton.class]) {
          const CGRect r = [sub convertRect:sub.bounds toView:_tool_column];
          const CGFloat mid = CGRectGetMidY(r);
          if (mid <= room && mid > height) {
            height = mid;
          }
        }
        else {
          walk(sub);
        }
      }
    };
    walk(_tool_column);
    if (height < k_tool_row * 0.5) {
      height = k_tool_pitch * 0.5; /* (Not laid out yet: half a row, corrected on the next pass.) */
    }
    if (!_tools_snap.active || fabs(_tools_snap.constant - height) > 0.5) {
      _tools_snap.constant = height;
      _tools_snap.active = YES;
    }
    if (_tools_flashed != _tools_mode) {
      _tools_flashed = _tools_mode;
      [_view layoutIfNeeded];
      [(SHToolScrollView *)_tool_scroll sk_glowPulse]; /* (-=S=- 12-09: in place of the flash.) */
    }
  }
  else if (_tools_snap.active) {
    _tools_snap.active = NO;
  }
}

/** (GP speed, 12-10) Whether what #sk_refreshDrawerRoom places by is as the refresh last saw
 * it: the drawer's edges, the window and its safe area, the tool column's place and contents,
 * the arrows' switch, the puck's state and place. The refresh then leaves the pass out (it was
 * most of a refresh's time, five times a second); the tick still runs it the moment the drawer
 * moves, and the refresh at least every 2 s whatever this says. */
- (BOOL)sk_drawerRoomUnchanged
{
  const CGRect tools = _tools_glass ? [_tools_glass convertRect:_tools_glass.bounds toView:_view] :
                                      CGRectZero;
  const CGRect pf = _puck ? _puck.frame : CGRectZero;
  const CGRect pv = _puck ? _puck.visibleFrame : CGRectZero;
  const UIEdgeInsets safe = _view.safeAreaInsets;
  std::vector<double> key = {
      frame_drawer_top_pt(),
      frame_drawer_base_pt(),
      frame_drawer_side_pt(),
      frame_drawer_side_top_pt(),
      frame_drawer_divider_pt(),
      double(frame_drawer_open()),
      double(frame_drawer_collapsed()),
      _view.bounds.size.width,
      _view.bounds.size.height,
      safe.top,
      safe.bottom,
      safe.left,
      tools.origin.x,
      tools.origin.y,
      tools.size.width,
      tools.size.height,
      double(_tool_buttons.count),
      _tool_scroll ? _tool_scroll.contentSize.height : 0.0,
      double(_undo_glass ? _undo_glass.hidden : 0),
      _tools_room,
      double(_drawer_header_bar ? _drawer_header_bar.hidden : 1),
      double(_puck ? _puck.hidden : 1),
      double(_puck ? _puck.collapsed : 0),
      double(_puck ? _puck.accessoryShown : 0),
      double(_puck ? _puck.layer.animationKeys.count : 0),
      double(_puck_lifted),
      pf.origin.x,
      pf.origin.y,
      pf.size.width,
      pf.size.height,
      pv.origin.x,
      pv.origin.y,
  };
  const double now = CACurrentMediaTime();
  if (key == _drawer_room_key && now - _drawer_room_at < 2.0) {
    return YES;
  }
  _drawer_room_key = std::move(key);
  _drawer_room_at = now;
  return NO;
}

- (void)sk_refreshDrawerRoom
{
  [self sk_placeToolsFoot];
  [self sk_placeUndo];
  [self sk_snapToolColumn];
  const CGFloat h = _view.bounds.size.height;
  if (h < 1.0 || _drawer_handle == nil) {
    return;
  }
  /* (editors, 11-29) What the tool column needs of the 3D view above a bottom drawer at its
   * tallest (two thirds of the room since R-e): from its top, one whole tool and half of the
   * next (#sk_snapToolColumn's cue), and the room kept under it for Undo, Redo and the puck. */
  const CGFloat tools_top = _tools_glass ? CGRectGetMinY([_tools_glass
                                                 convertRect:_tools_glass.bounds
                                                      toView:_view]) :
                                           0.0;
  if (_tools_glass != nil && tools_top > 1.0) {
    /* (-=S=- 12-09: the arrows hidden, nothing rests under the column: one tool and half of the
     * next, and the gap above the drawer.) */
    const CGFloat under = [self sk_toolsReachBottom] ? k_above_drawer : _tools_room;
    frame_set_main_view_floor(float(tools_top + k_tool_pitch * 1.5 + 8.0 + under));
  }
  const bool open = frame_drawer_open();
  const bool folded = frame_drawer_collapsed();
  const CGFloat top = CGFloat(frame_drawer_top_pt());   /* From the window's bottom; 0: none. */
  /* (editors, 11-29) A drawer on the left edge (UV Editing, Texture Paint): its right edge from
   * the window's left, 0 without one. The tool column and Undo/Redo stand right of it. */
  const CGFloat side = CGFloat(frame_drawer_side_pt());
  if (_tools_leading && fabs(_tools_leading.constant - side) > 0.5) {
    _tools_leading.constant = side;
  }
  /* The Timeline's header bar rides on the drawer's top edge with it. */
  if (!_drawer_header_bar.hidden && top > 0.0) {
    CGRect f = _drawer_header_bar.frame;
    if (fabs(f.origin.y - (h - top)) > 0.25) {
      f.origin.y = h - top;
      _drawer_header_bar.frame = f;
    }
  }
  /* The floor the layout's low controls rest on (the puck, the redo capsule and the report and
   * job capsules on its line, the tool column): the drawer's bottom edge, which was the status
   * bar's top and is the window's bottom now that Touch has no status bar, but never lower than
   * the safe area's lower edge (the home indicator's strip; HIG, Layout: controls stay in the
   * safe area). */
  const CGFloat drawer_base = CGFloat(frame_drawer_base_pt());
  const CGFloat base = MAX(drawer_base, _view.safeAreaInsets.bottom);
  /* (The top edge; with the asset shelf in the slot, the top of its rows, its tab bar above.) */
  const CGFloat divider = CGFloat(frame_drawer_divider_pt());
  /* The divider: its hairline on the drawer's top edge, as wide as the drawer (the window), its
   * 44 pt touch zone straddling it (the bar is the drawer's edge, full width).
   * The tool column, the dock and the rails end above the drawer, and they are native views:
   * the zone, on Blender's window, takes none of their touches. */
  const bool shows = open && !folded && top > drawer_base + 1.0;
  const bool side_shows = open && !folded && side > 1.0;
  if (_drawer_handle.hidden != !(shows || side_shows)) {
    _drawer_handle.hidden = !(shows || side_shows);
  }
  if (shows || side_shows) {
    /* (editors) On a side drawer's right edge, upright, from the drawer's top to the bottom. */
    const CGFloat side_top = CGFloat(frame_drawer_side_top_pt());
    const CGRect frame = side_shows ? CGRectMake(side - 1.0, side_top, 2.0, h - side_top) :
                                      CGRectMake(0.0, h - divider - 1.0, _view.bounds.size.width,
                                                 2.0);
    if (!CGRectEqualToRect(_drawer_handle.frame, frame)) {
      _drawer_handle.frame = frame;
      [self sk_drawerLight];
    }
  }
  /* The puck: kept above the open drawer, in the room it leaves (HIG, Layout: controls lay out
   * in the safe area, not under views such as bars); back to the user's spot when the drawer
   * hides. Never saved: the spot saved stays the user's. */
  if (_puck && !_puck.hidden) {
    /* (12-07) As its dot, what shows is the dot: the view keeps the open puck's size. */
    const CGRect pf = _puck.collapsed ? _puck.visibleFrame : _puck.frame;
    const CGPoint now = CGPointMake(CGRectGetMidX(pf), CGRectGetMidY(pf));
    /* -=S=- (usd, 12-25) Its dot moved on from there, clear of a native control (#sk_keepDotClear),
     * is no move of the person's: after UV Editing's drawer the dot stayed in the middle of
     * Layout's view. (That move comes here itself, before its place is noted: `_dot_clearing`.) */
    const bool cleared = _dot_clearing ||
                         (_dot_cleared && hypot(now.x - _dot_cleared_to.x,
                                                now.y - _dot_cleared_to.y) <= 2.0);
    if (_puck_lifted && !cleared &&
        hypot(now.x - _puck_lifted_to.x, now.y - _puck_lifted_to.y) > 2.0 &&
        ![_puck.layer animationForKey:@"transform"] && _puck.layer.animationKeys.count == 0)
    {
      _puck_lifted = NO; /* The user moved it: that spot is theirs now. */
    }
    NSString *key = _puck.positionDefaultsKey;
    /* The lowest it may rest: the gap above the open drawer, else above the status bar by the
     * margin the puck keeps from the window's side, 8 pt (11-23: left a few points lower by hand,
     * its ring lay over the status bar, which the overlap check counts: nothing native over
     * Blender's interface. One point of margin was not enough: the puck's own placement rounded
     * it away). The spot saved stays the user's. */
    constexpr CGFloat k_puck_rest = 8.0;
    const CGFloat lowest = shows ? h - top - 10.0 : h - base - k_puck_rest;
    /* (editors) And right of a drawer on the left edge, by the same rule. */
    const CGFloat leftmost = side_shows ? side + 10.0 : -CGFLOAT_MAX;
    if (CGRectGetMaxY(pf) > lowest + 0.5 || CGRectGetMinX(pf) < leftmost - 0.5) {
      if (!_puck_lifted) {
        _puck_lifted = YES;
        _puck_home = now;
      }
      _puck_lifted_to = CGPointMake(MAX(now.x, leftmost + pf.size.width * 0.5),
                                    MIN(now.y, lowest - pf.size.height * 0.5));
      _puck.positionDefaultsKey = nil;
      /* (editors, 12-06) With the drawer's edge, frame by frame, no animation: an animation per
       * step of a drag lagged behind it and caught up in jumps. */
      [_puck moveToCenter:_puck_lifted_to animated:NO];
      _puck.positionDefaultsKey = key;
    }
    else if (!shows && !side_shows && _puck_lifted) {
      /* The drawer hid: back to the user's spot, as far as the status bar lets it. */
      _puck_lifted = NO;
      const CGPoint home = CGPointMake(
          _puck_home.x, MIN(_puck_home.y, h - base - k_puck_rest - pf.size.height * 0.5));
      if (hypot(now.x - home.x, now.y - home.y) > 0.5) {
        _puck.positionDefaultsKey = nil;
        [_puck moveToCenter:home animated:YES];
        _puck.positionDefaultsKey = key;
      }
    }
  }
  /* The redo capsule: the standard gap above the drawer while it shows, else above the status
   * bar. */
  const CGFloat redo_floor = -((shows ? MAX(top, base) : base) + 10.0);
  if (_redo_bottom && fabs(_redo_bottom.constant - redo_floor) > 0.5) {
    _redo_bottom.constant = redo_floor;
  }
  /* Its leading edge: in line with the tool column; right of the puck, with the standard gap,
   * while the puck rests in its row (the puck's home is the lower left: try 1 of 11-23 put the
   * capsule's start under the puck's ring). */
  if (_redo_leading) {
    CGFloat lead = (_g_mode_anchor ? CGRectGetMinX(_g_mode_anchor.frame) : 16.0) + side;
    const CGRect row = CGRectMake(lead, h + redo_floor - k_group, 320.0, k_group);
    /* (editors, 12-07: F5's one overlap) Undo and Redo, lifted above a drawer as the capsule is,
     * stand in its row too: the capsule starts the standard gap right of them (their place as
     * #sk_placeUndo set it just now, not yet laid out). */
    if (_undo_glass && !_undo_glass.hidden && _undo_top_y > 0.0) {
      const CGRect uf = [_undo_glass convertRect:_undo_glass.bounds toView:_view];
      const CGRect undo = CGRectMake(uf.origin.x, _undo_top_y, uf.size.width, uf.size.height);
      if (CGRectIntersectsRect(CGRectInset(row, 0.0, -k_gap), undo)) {
        lead = MAX(lead, CGRectGetMaxX(undo) + k_gap);
      }
    }
    /* (-=S=- 12-09) The column itself, run down past the arrows' place: the capsule starts the
     * standard gap right of it while it reaches the capsule's row. */
    if ([self sk_toolsReachBottom] && _tools_glass && !_tools_glass.hidden) {
      const CGRect col = [_tools_glass convertRect:_tools_glass.bounds toView:_view];
      if (CGRectIntersectsRect(CGRectInset(row, 0.0, -k_gap), col)) {
        lead = MAX(lead, CGRectGetMaxX(col) + k_gap);
      }
    }
    const CGRect puck = (_puck && _puck.collapsed) ? _puck.visibleFrame : _puck.frame;
    if (_puck && !_puck.hidden && CGRectIntersectsRect(CGRectInset(row, 0.0, -k_gap), puck)) {
      lead = CGRectGetMaxX(puck) + k_gap;
    }
    if (fabs(_redo_leading.constant - lead) > 0.5) {
      _redo_leading.constant = lead;
    }
  }
  if (fabs(top - _drawer_top_applied) < 0.5) {
    return;
  }
  _drawer_top_applied = top;
  /* The column's room: above the status bar's room as before; a drawer under it pushes Undo up
   * and the column ends above Undo (#sk_placeUndo, #sk_toolsRoom; 12-06: the drawer's height no
   * longer comes off the room at once, which moved Undo with every step of the column's cut).
   * (-=S=- 12-09: set each pass in #sk_placeToolsFoot, the arrows hidden too.) */
}

/** The drawer's button: lit while open, with its editor's icon; off with no editor to show. */
/** The drawer's Timeline header (`header_dopesheet_editor`, in Timeline mode): shown in its bar
 * over the drawer's top while the drawer shows that editor; the frame gives the bar its room and
 * hides Blender's header there. Switch: `touch_timeline_header_off_`. */
static constexpr CGFloat k_drawer_header_pt = 46.0;

- (void)sk_refreshDrawerHeaderWithContext:(bContext *)C main:(const MainView &)mv
{
  ScrArea *drawer = mv.screen ? frame_drawer_area(mv.screen, nullptr) : nullptr;
  rcti rect;
  /* (editors, 11-29) The bar shows for every drawer editor; the editor's native header in it
   * (and Blender's own header hidden) where it has a described one (R-g: the Image and UV
   * editors and the node editors, as the Timeline before; the same header code as the main
   * editor's). */
  const bool shown = drawer && frame_drawer_rect(&rect) && !frame_shelf_shown();
  if (shown) {
    /* -=S=- (editors, 12-22, rule 17) The editor last shown in a drawer, for #touch_drawer_open. */
    g_drawer_last_type = editor_type_of(C, mv.screen, drawer);
  }
  /* -=S=- (editors, 12-22, rule 19) A system view over the drawer's editor (usd's browser): no
   * header groups for it in the bar. */
  const bool native = shown && !frame_area_system_view(drawer) &&
                      !(drawer->spacetype == SPACE_ACTION &&
                        SHARIT_DEV_SWITCH("touch_timeline_header_off_")) &&
                      [_drawer_header refreshWithContext:C window:mv.win area:drawer];
  if (shown != _drawer_header_shown || native != _drawer_header_native) {
    _drawer_header_shown = shown;
    _drawer_header_native = native;
    if (!native) {
      [_drawer_header endTyping]; /* -=S=- (interface, 12-24, A79) */
    }
    frame_set_drawer_header(shown ? float(k_drawer_header_pt) : 0.0f, native);
    _drawer_header_bar.groupsShown = native;
  }
  if (_drawer_header_bar.hidden != !shown) {
    _drawer_header_bar.hidden = !shown;
  }
  if (mv.win == nullptr) {
    return;
  }
  /* The bar in a pane's top strip (the window's pixels to the layout's points). */
  UIWindow *uiwin = blender_window();
  const CGFloat s = uiwin ? CGFloat(WM_window_native_pixel_x(mv.win)) / MAX(uiwin.bounds.size.width, 1.0) :
                            2.0;
  const int win_h = WM_window_native_pixel_y(mv.win);
  if (shown) {
    /* -=S=- (editors, 12-24, rule 42) */
    const OtherEditor e = tab_editor_of(C, mv.screen, drawer);
    _drawer_header_bar.editor = editor_key(C, mv.screen, drawer);
    [_drawer_header_bar setName:ns(e.name) icon:e.icon.empty() ? nil : ns(e.icon)];
    /* (editors, 11-29, R-d) The drawer's editors as the bar's tabs. -=S=- (interface, 12-24, the
     * user's rule 37) The workspace's own, less the ones closed, and the ones the person added
     * (#frame_drawer_tabs); the bar shows them when there are several. */
    NSMutableArray<SKEnumItem *> *tabs = [NSMutableArray array];
    NSString *tab_now = nil;
    ScrArea *tab_areas[DRAWER_TABS_MAX];
    const int tabs_num = frame_drawer_tabs(mv.screen, tab_areas);
    for (int i = 0; i < tabs_num; i++) {
      const OtherEditor tab = tab_editor_of(C, mv.screen, tab_areas[i]);
      NSString *identifier = [NSString stringWithFormat:@"k:%d", i];
      [tabs addObject:[SKEnumItem itemWithIdentifier:identifier
                                                name:ns(tab.name)
                                                icon:tab.icon.empty() ? nil : ns(tab.icon)]];
      if (tab_areas[i] == drawer) {
        tab_now = identifier;
      }
    }
    [_drawer_header_bar setTabs:tabs selected:tab_now];
    _drawer_header_bar.addShown = tabs_num < DRAWER_TABS_MAX;
    /* -=S=- (interface, 12-20) Its sidebar, or its Add-ons list. */
    _drawer_header_bar.sidebarShown = drawer_sidebar_set(drawer) != nullptr ||
                                      (drawer && area_addons_set_if_any(C, mv.win, drawer));
    [_drawer_header_bar setDetail:footer_detail(drawer)];
    catalogs_button_refresh(_drawer_catalogs, drawer); /* -=S=- (editors, 12-24, rule 36b) */
    const CGRect frame = CGRectMake(rect.xmin / s, (win_h - rect.ymax - 1) / s,
                                    (BLI_rcti_size_x(&rect) + 1) / s, k_drawer_header_pt);
    if (!CGRectEqualToRect(_drawer_header_bar.frame, frame)) {
      _drawer_header_bar.frame = frame;
    }
  }
  /* (editors, 11-29) An editor the user put full screen (Fill Screen, or the Editors list): the
   * same bar along its top, with the way back; a 3D view has the button in its row instead. */
  const bool picked = mv.screen && mv.area && frame_main_area_picked(mv.screen);
  const bool main_bar = picked && mv.v3d == nullptr;
  if (main_bar != _main_bar_shown) {
    _main_bar_shown = main_bar;
    frame_set_main_bar(main_bar ? float(k_drawer_header_pt) : 0.0f);
    _main_bar.hidden = !main_bar;
  }
  if (_view3d_exit.hidden != !(picked && mv.v3d != nullptr)) {
    _view3d_exit.hidden = !(picked && mv.v3d != nullptr);
  }
  if (main_bar) {
    const OtherEditor e = editor_of(C, mv.screen, mv.area);
    _main_bar.editor = editor_key(C, mv.screen, mv.area);
    [_main_bar setName:ns(e.name) icon:e.icon.empty() ? nil : ns(e.icon)];
    catalogs_button_refresh(_main_catalogs, mv.area); /* -=S=- (editors, 12-24, rule 36b) */
    [_main_bar setDetail:footer_detail(mv.area)];
    const rcti &r = mv.area->totrct;
    const CGRect frame = CGRectMake(r.xmin / s, (win_h - r.ymax - 1) / s - k_drawer_header_pt,
                                    (BLI_rcti_size_x(&r) + 1) / s, k_drawer_header_pt);
    if (!CGRectEqualToRect(_main_bar.frame, frame)) {
      _main_bar.frame = frame;
    }
  }
}

- (SHEditorHeader *)drawerHeader
{
  return _drawer_header;
}

- (UIView *)drawerHeaderBar
{
  return _drawer_header_bar;
}

/** -=S=- (sculpt, 12-21, UX U6) Puts `views` in the right toolbar over the Drawer, after the ones
 * put there before: interface's N and +. Each is drawn 38 pt
 * (as #sk_dockToggle: makes them); the strip gives each a 44 pt touch cell. Call it once the
 * strip is built (from #sk_build... after the right column, or later). */
- (void)sk_addStripItems:(NSArray<UIView *> *)views
{
  if (_strip_stack == nil) {
    return;
  }
  for (UIView *v in views) {
    NSUInteger at = [_strip_stack.arrangedSubviews indexOfObject:_drawer_button];
    if (at == NSNotFound) {
      return;
    }
    [_strip_stack insertArrangedSubview:v atIndex:at];
  }
}

- (void)sk_refreshDrawerWithContext:(bContext *)C
{
  /* -=S=- (sculpt, 12-21) The drawn drawer icon, once the icon provider is there. */
  if (strip_drawer_icon_install() && ![_drawer_button.icon isEqualToString:@"SHARIT_DRAWER"]) {
    _drawer_button.symbol = nil;
    _drawer_button.icon = @"SHARIT_DRAWER";
  }
  /* -=S=- (sculpt, 12-21, UX U6) The Drawer's icon is fixed (a cabinet). (12-22, UX rule 17) It
   * is never dimmed: with nothing for a drawer, its tap makes one (#touch_drawer_open). */
  (void)C;
  _drawer_button.enabled = YES;
  if (!taps_pending(k_tap_drawer)) { /* (interface, 12-23, A5) */
    _drawer_button.value = frame_drawer_open();
  }
}

/** -=S=- (sculpt, 12-22, UX rule 17) The test bench's way to the Editors list (Touch has none):
 * as the triangle opened it, from the Drawer icon. */
- (void)sk_benchEditorsList
{
  [self sk_editorsMenuFrom:_drawer_button];
}

/** -=S=- (editors, 12-22, UX rule 17; the user: "I don't need the triangle or the options in that
 * menu for now") The drawer's editor types, from its bar's name: Blender's groups (General,
 * Animation, Scripting, Data), each its editors by icon and name, the one showing checked, as the
 * Editors list's "Show in the Drawer" offers them (#editor_types; not the 3D Viewport). Picked,
 * the drawer shows that editor (#drawer_editor_set). Nothing else in it. */
/** -=S=- (interface, 12-24, rule 37) `adding`: from the bar's "+", the pick one more tab. Else,
 * with two tabs or more, "Close Tab" is the last row. */
- (void)sk_drawerTypesMenuFrom:(UIView *)source adding:(BOOL)adding
{
  bContext *C = main_context();
  if (C == nullptr || source == nil) {
    return;
  }
  const MainView mv = main_view(C);
  ScrArea *drawer = mv.screen ? frame_drawer_area(mv.screen, nullptr) : nullptr;
  const std::string now = (!adding && drawer && frame_drawer_open() && !frame_shelf_shown()) ?
                              editor_type_of(C, mv.screen, drawer) :
                              std::string();
  NSMutableArray<SKEnumItem *> *groups = [NSMutableArray array];
  NSMutableDictionary<NSString *, NSMutableArray<SKEnumItem *> *> *by_group =
      [NSMutableDictionary dictionary];
  for (const EditorType &t : editor_types(C, mv.screen, drawer ? drawer : mv.area)) {
    if (t.id == "VIEW_3D") {
      continue;
    }
    NSString *group = t.heading.empty() ? @"Editors" : ns(t.heading);
    if (by_group[group] == nil) {
      by_group[group] = [NSMutableArray array];
      SKEnumItem *g = [SKEnumItem itemWithIdentifier:[@"x:g:" stringByAppendingString:group]
                                                name:group
                                                icon:nil];
      g.opensSubmenu = YES;
      [groups addObject:g];
    }
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns((adding ? "a:" : "t:") + t.id)
                                                 name:ns(t.name)
                                                 icon:t.icon.empty() ? nil : ns(t.icon)];
    item.checked = t.id == now;
    [by_group[group] addObject:item];
  }
  for (SKEnumItem *g in groups) {
    for (SKEnumItem *e in by_group[g.name]) {
      g.checked = g.checked || e.checked;
    }
  }
  if (groups.count == 0) {
    return;
  }
  /* -=S=- (editors, 12-24, rule 42) The showing editor's modes first: Blender's own switch, which
   * its header has beside the editor's name. */
  NSString *title = adding ? @"Add Drawer Tab" : @"Editor Type";
  NSMutableArray<SKEnumItem *> *rows = [NSMutableArray array];
  const std::pair<const char *, NSString *> switches[] = {{editor_mode_prop(drawer), @"Mode"},
                                                          {editor_view_prop(drawer), @"View"}};
  for (const auto &[prop, heading] : switches) {
    int mode_now = -1;
    const std::vector<EditorType> modes = now.empty() ?
                                              std::vector<EditorType>() :
                                              editor_modes(C, mv.screen, drawer, prop, &mode_now);
    if (modes.empty()) {
      continue;
    }
    [rows addObject:[SKEnumItem separatorWithName:heading]];
    for (int i = 0; i < int(modes.size()); i++) {
      const std::string id = std::string("v:") + prop + ":" + modes[i].id;
      SKEnumItem *item = [SKEnumItem
          itemWithIdentifier:ns(id)
                        name:ns(modes[i].name)
                        icon:modes[i].icon.empty() ? nil : ns(modes[i].icon)];
      item.checked = i == mode_now;
      [rows addObject:item];
    }
  }
  if (rows.count) {
    title = ns(tab_editor_of(C, mv.screen, drawer).name);
    [rows addObject:[SKEnumItem separatorWithName:@"Editor Type"]];
    [groups insertObjects:rows
                atIndexes:[NSIndexSet indexSetWithIndexesInRange:NSMakeRange(0, rows.count)]];
  }
  ScrArea *tabs[DRAWER_TABS_MAX];
  if (!adding && frame_drawer_tabs(mv.screen, tabs) > 1) {
    [groups addObject:[SKEnumItem separatorWithName:nil]];
    [groups addObject:[SKEnumItem itemWithIdentifier:@"x:close" name:@"Close Tab" icon:@"X"]];
  }
  SKMenuHandler pick = ^(SKEnumItem *item) {
    const std::string id = item.identifier.UTF8String ?: "";
    if (id.compare(0, 2, "t:") == 0 || id.compare(0, 2, "a:") == 0 ||
        id.compare(0, 2, "v:") == 0 || id == "x:close")
    {
      enqueue_edit(nullptr, [id](bContext *C2) { editors_pick(C2, id); });
    }
  };
  SKMenuPopover *menu = [SKMenuPopover presentItems:groups
                                              title:title
                                           fromView:source
                                            handler:pick];
  __weak SKMenuPopover *weak_menu = menu;
  menu.onSubmenu = ^(SKEnumItem *g) {
    SKMenuPopover *owner = weak_menu;
    NSString *group = [g.identifier hasPrefix:@"x:g:"] ? [g.identifier substringFromIndex:4] : nil;
    if (owner == nil || group == nil || by_group[group] == nil) {
      [owner submenuDidNotOpen];
      return;
    }
    [SKMenuPopover presentItems:by_group[group] title:group asSubmenuOf:owner item:g handler:pick];
  };
}

/** The workspace's editors beyond the main one and the dock's: which one the drawer shows, the
 * drawer's size, and which editor fills the window. */
- (void)sk_editorsMenuFrom:(UIView *)source
{
  bContext *C = main_context();
  if (C == nullptr) {
    return;
  }
  const std::vector<OtherEditor> editors = other_editors(C);
  const MainView mv = main_view(C);
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  /* The drawer's slot: one of the workspace's editors, or the 3D view's asset shelf where the
   * mode has one ("exactly where the timeline is"); one place, one divider. */
  const bool shelf = main_shelf_available(mv);
  const bool shelf_in_slot = frame_shelf_shown();
  if (!editors.empty() || shelf) {
    [items addObject:[SKEnumItem separatorWithName:@"Drawer"]];
    for (size_t i = 0; i < editors.size(); i++) {
      if (!editors[i].drawer_ok) {
        continue; /* A 3D view: full screen only. */
      }
      SKEnumItem *item = [SKEnumItem
          itemWithIdentifier:[NSString stringWithFormat:@"d:%zu", i]
                        name:ns(editors[i].name)
                        icon:editors[i].icon.empty() ? nil : ns(editors[i].icon)];
      item.checked = editors[i].in_drawer && frame_drawer_open() && !shelf_in_slot;
      [items addObject:item];
    }
    if (shelf) {
      SKEnumItem *item = [SKEnumItem itemWithIdentifier:@"d:shelf"
                                                   name:@"Asset Shelf"
                                                   icon:@"ASSET_MANAGER"];
      item.checked = shelf_in_slot;
      [items addObject:item];
    }
    /* (No Drawer Size: the drawer's top edge is dragged.) */
  }
  /* (editors, 12-07) Any editor an area can be (the user: "the drawer I can basically assign to
   * whatever I could probably assign to another window in Blender"), as Blender's editor-type
   * menu lists and groups them: one row here, its submenu Blender's groups (General, Animation,
   * Scripting, Data), each group's submenu its editors (every list short enough to show whole).
   * Picked, the drawer shows that editor (#drawer_editor_set). Not the 3D Viewport: the drawer
   * holds no 3D view (one fills the screen, the Full Screen list's). */
  NSMutableArray<NSString *> *any_groups = [NSMutableArray array];
  NSMutableDictionary<NSString *, NSMutableArray<SKEnumItem *> *> *any_items =
      [NSMutableDictionary dictionary];
  {
    ScrArea *drawer = mv.screen ? frame_drawer_area(mv.screen, nullptr) : nullptr;
    const std::string now = (drawer && frame_drawer_open() && !shelf_in_slot) ?
                                editor_type_of(C, mv.screen, drawer) :
                                std::string();
    for (const EditorType &t : editor_types(C, mv.screen, drawer ? drawer : mv.area)) {
      if (t.id == "VIEW_3D") {
        continue;
      }
      NSString *group = t.heading.empty() ? @"Editors" : ns(t.heading);
      if (any_items[group] == nil) {
        [any_groups addObject:group];
        any_items[group] = [NSMutableArray array];
      }
      SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns("t:" + t.id)
                                                   name:ns(t.name)
                                                   icon:t.icon.empty() ? nil : ns(t.icon)];
      item.checked = t.id == now;
      [any_items[group] addObject:item];
    }
  }
  SKEnumItem *any_row = nil;
  if (any_groups.count) {
    [items addObject:[SKEnumItem separatorWithName:@"Any Editor"]];
    any_row = [SKEnumItem itemWithIdentifier:@"x:any" name:@"Show in the Drawer" icon:@"WINDOW"];
    any_row.opensSubmenu = YES;
    [items addObject:any_row];
  }
  /* -=S=- (interface, 12-21, the user's U6: "we're going to get rid of what we know of as sidebar
   * and add-ons, and they're going to be a part of the actual toolbar") No "Blender's Own" group:
   * the main editor's sidebar is the toolbar's N Panel and its add-ons the toolbar's Add-ons, each
   * a pane in the dock's column (#sk_refreshPanesWithContext:window:). */
  /* Blender's toolbar, for an editor whose toolbar the frame closes (the Movie Clip editor's
   * panels; the Sequencer's and the node editors' tools while their native views draw): closed
   * until asked for, as the sidebar is. Not the 3D view's: the tool column is its toolbar. */
  /* -=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") No "Blender's
   * Toolbar" row in Touch: the tool column (the Image Editor's tools), the canvas's tool control
   * (the Video Sequencer's and the node editors') and the dock's Tool tab (the Movie Clip
   * editor's panels) hold what it held (`test_main_editor_tools_shelves.py`). */
  [items addObject:[SKEnumItem separatorWithName:@"Full Screen"]];
  const std::vector<FullScreenEntry> entries = full_screen_entries(C, mv, editors);
  for (const FullScreenEntry &e : entries) {
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns(e.id)
                                                 name:ns(e.name)
                                                 icon:e.icon.empty() ? nil : ns(e.icon)];
    item.checked = e.checked;
    [items addObject:item];
  }
  __weak UIView *weak_source = source;
  SKMenuHandler pick = ^(SKEnumItem *item) {
    const std::string id = item.identifier.UTF8String;
    if (id == "r:sidebar_set" || id == "r:addons_set") {
      /* -=S=- (editors, 12-18) The main editor's sidebar, natively (the row above). After the
       * list has gone, so the popover is not presented over a menu being dismissed. -=S=-
       * (interface, 12-20) Its Add-ons list the same way. */
      const bool addons = id == "r:addons_set";
      dispatch_async(dispatch_get_main_queue(), ^{
        bContext *C2 = door::context();
        UIView *from = weak_source;
        if (C2 == nullptr || from == nil) {
          return;
        }
        const MainView mv2 = main_view(C2);
        ARegion *region = mv2.area ? BKE_area_find_region_type(mv2.area, RGN_TYPE_WINDOW) :
                                     nullptr;
        const char *set = !region ? nullptr :
                          addons  ? area_addons_set_if_any(C2, mv2.win, mv2.area) :
                                    area_sidebar_set_if_any(C2, mv2.win, mv2.area);
        UIView *content = set ? (__bridge_transfer UIView *)panel_popover_view_in(
                                    set, mv2.win, mv2.area, region) :
                                nil;
        if (content) {
          present_sidebar_popover(content, from);
        }
      });
      return;
    }
    enqueue_edit(nullptr, [id](bContext *C2) { editors_pick(C2, id); });
  };
  SKMenuPopover *menu = [SKMenuPopover presentItems:items
                                              title:@"Editors"
                                           fromView:source
                                            handler:pick];
  /* (12-07) "Show in the Drawer": Blender's groups, then a group's editors, as submenus. */
  __weak SKMenuPopover *weak_menu = menu;
  menu.onSubmenu = ^(SKEnumItem *item) {
    SKMenuPopover *owner = weak_menu;
    if (owner == nil || ![item.identifier isEqualToString:@"x:any"]) {
      [owner submenuDidNotOpen];
      return;
    }
    NSMutableArray<SKEnumItem *> *groups = [NSMutableArray array];
    for (NSString *group in any_groups) {
      SKEnumItem *g = [SKEnumItem itemWithIdentifier:[@"x:g:" stringByAppendingString:group]
                                                name:group
                                                icon:nil];
      g.opensSubmenu = YES;
      for (SKEnumItem *e in any_items[group]) {
        g.checked = g.checked || e.checked;
      }
      [groups addObject:g];
    }
    SKMenuPopover *groups_menu = [SKMenuPopover presentItems:groups
                                                       title:@"Show in the Drawer"
                                                 asSubmenuOf:owner
                                                        item:item
                                                     handler:pick];
    __weak SKMenuPopover *weak_groups = groups_menu;
    groups_menu.onSubmenu = ^(SKEnumItem *g) {
      SKMenuPopover *gm = weak_groups;
      NSString *group = [g.identifier hasPrefix:@"x:g:"] ? [g.identifier substringFromIndex:4] :
                                                           nil;
      if (gm == nil || group == nil || any_items[group] == nil) {
        [gm submenuDidNotOpen];
        return;
      }
      [SKMenuPopover presentItems:any_items[group] title:group asSubmenuOf:gm item:g handler:pick];
    };
  };
  (void)any_row;
}

- (void)sk_sceneMenuFrom:(UIView *)source
{
  bContext *C = main_context();
  if (C == nullptr) {
    return;
  }
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  const MainView mv = main_view(C);
  for (const Scene &sc : CTX_data_main(C)->scenes) {
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:ns(sc.id.name + 2)
                                                 name:ns(sc.id.name + 2)
                                                 icon:@"SCENE_DATA"];
    item.checked = &sc == mv.scene;
    [items addObject:item];
  }
  [SKMenuPopover presentItems:items
                        title:@"Scene"
                     fromView:source
                      handler:^(SKEnumItem *item) {
                        const std::string name = item.identifier.UTF8String;
                        enqueue_edit(nullptr, [name](bContext *C2) {
                          const MainView m = main_view(C2);
                          for (Scene &sc : CTX_data_main(C2)->scenes) {
                            if (name == sc.id.name + 2 && m.win) {
                              WM_window_set_active_scene(CTX_data_main(C2), C2, m.win, &sc);
                            }
                          }
                        });
                      }];
}

/** The object's modes (`object.mode_set`'s items), checked at the current one. */
- (void)sk_modeMenu
{
  bContext *C = main_context();
  NSArray<SKEnumItem *> *items = mode_items(C);
  if (items.count == 0) {
    return;
  }
  [SKMenuPopover presentItems:items
                        title:@"Mode"
                     fromView:_modeButton
                      handler:^(SKEnumItem *item) {
                        switch_mode(item.identifier.UTF8String);
                      }];
}

/** View, Select, Add and the mode's own menu, as `VIEW3D_MT_editor_menus` picks them. */
- (void)sk_editorMenusFrom:(UIView *)source
{
  /* The mode's own menus (View, Select, Add, Mesh, Vertex... / Sculpt, Mask, Face Sets...):
   * Blender's header menu list for the mode, shown as a native menu whose entries open each
   * menu in turn. */
  popups_anchor_next(source);
  open_menu("VIEW3D_MT_editor_menus");
}

/** A popover of Blender's 3D view header that only one mode has: its icon, name and panel. */
struct ModePanel {
  const char *icon;
  const char *name;
  const char *panel;
};

/** The mode's overlays popover in Blender's header (beside the overlays' own), or null. */
static const ModePanel *mode_overlay_panel(const std::string &mode)
{
  static const std::pair<const char *, ModePanel> panels[] = {
      {"mesh_edit", {"EDITMODE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_edit_mesh"}},
      {"curve_edit", {"EDITMODE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_edit_curve"}},
      {"curves_edit", {"EDITMODE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_edit_curves"}},
      {"sculpt_mode", {"SCULPTMODE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_sculpt"}},
      {"curves_sculpt", {"SCULPTMODE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_sculpt_curves"}},
      {"weightpaint", {"WPAINT_HLT", "Mode Overlays", "VIEW3D_PT_overlay_weight_paint"}},
      {"imagepaint", {"TPAINT_HLT", "Mode Overlays", "VIEW3D_PT_overlay_texture_paint"}},
      {"vertexpaint", {"VPAINT_HLT", "Mode Overlays", "VIEW3D_PT_overlay_vertex_paint"}},
      {"posemode", {"POSE_HLT", "Mode Overlays", "VIEW3D_PT_overlay_bones"}},
  };
  for (const auto &entry : panels) {
    if (mode == entry.first) {
      return &entry.second;
    }
  }
  static const ModePanel pencil = {"OUTLINER_DATA_GREASEPENCIL", "Mode Overlays",
                                   "VIEW3D_PT_overlay_grease_pencil_options"};
  return mode.rfind("grease_pencil_", 0) == 0 ? &pencil : nullptr;
}

/** The mode's own popovers in Blender's header, left to right as there (Sculpt's then its tool
 * header's). */
static std::vector<ModePanel> mode_option_panels(const std::string &mode)
{
  const ModePanel colors = {"GROUP_VCOL", "Color Attributes", "VIEW3D_PT_slots_color_attributes"};
  const ModePanel groups = {"GROUP_VERTEX", "Vertex Groups", "VIEW3D_PT_slots_vertex_groups"};
  const ModePanel snapping = {"SNAP_INCREMENT", "Sculpt Snapping", "VIEW3D_PT_sculpt_snapping"};
  const ModePanel masking = {"MOD_MASK", "Auto-Masking", "VIEW3D_PT_mesh_paint_automasking"};
  const ModePanel plane = {"VIEW_ORTHO", "Drawing Plane", "VIEW3D_PT_grease_pencil_lock"};
  const ModePanel layers = {"RENDERLAYERS", "Layers", "TOPBAR_PT_grease_pencil_layers"};
  /* Then the tool header's (Blender's second header row): Symmetry, Sculpt's Dyntopo and
   * Remesh, and Options (Vertex Paint's hides itself, as Blender's). */
  auto symmetry = [](const char *panel) { return ModePanel{"MOD_MIRROR", "Symmetry", panel}; };
  if (mode == "sculpt_mode") {
    return {colors,
            snapping,
            masking,
            symmetry("VIEW3D_PT_sculpt_symmetry_for_topbar"),
            {"MESH_ICOSPHERE", "Dyntopo", "VIEW3D_PT_sculpt_dyntopo"},
            {"MOD_REMESH", "Remesh", "VIEW3D_PT_sculpt_voxel_remesh"},
            {"OPTIONS", "Sculpt Options", "VIEW3D_PT_sculpt_options"}};
  }
  if (mode == "vertexpaint") {
    return {colors, masking, symmetry("VIEW3D_PT_tools_vertexpaint_symmetry_for_topbar")};
  }
  if (mode == "weightpaint") {
    return {groups,
            snapping,
            masking,
            symmetry("VIEW3D_PT_tools_weightpaint_symmetry_for_topbar"),
            {"OPTIONS", "Weight Paint Options", "VIEW3D_PT_tools_weightpaint_options"}};
  }
  if (mode == "imagepaint") {
    return {{"IMAGE_DATA", "Texture Slots", "VIEW3D_PT_slots_projectpaint"},
            {"MOD_MASK", "Texture Masking", "VIEW3D_PT_mask"},
            symmetry("VIEW3D_PT_tools_imagepaint_symmetry_for_topbar"),
            {"OPTIONS", "Texture Paint Options", "VIEW3D_PT_tools_imagepaint_options"}};
  }
  if (mode == "grease_pencil_paint") {
    return {{"OBJECT_ORIGIN", "Stroke Placement", "VIEW3D_PT_grease_pencil_origin"},
            plane,
            layers,
            {"GRID", "Guides", "VIEW3D_PT_grease_pencil_guide"}};
  }
  if (mode == "grease_pencil_sculpt") {
    return {plane,
            layers,
            {"MOD_MASK", "Auto-Masking", "VIEW3D_PT_grease_pencil_sculpt_automasking"}};
  }
  if (mode == "grease_pencil_weight") {
    return {groups, layers};
  }
  if (mode == "grease_pencil_vertex") {
    return {layers};
  }
  return {};
}

/** The paint settings of a mode in the tool settings ("sculpt", "vertex_paint"...), or null. */
const char *blender::ed::sharit::touch_layout_private::mode_paint_path(const std::string &mode)
{
  if (mode == "sculpt_mode") {
    return "sculpt";
  }
  if (mode == "vertexpaint") {
    return "vertex_paint";
  }
  if (mode == "weightpaint") {
    return "weight_paint";
  }
  if (mode == "imagepaint") {
    return "image_paint";
  }
  /* Curves sculpting and Grease Pencil's brush modes have a brush with a size and a strength
   * too (and the same per-mode unified settings). */
  if (mode == "curves_sculpt") {
    return "curves_sculpt";
  }
  if (mode == "grease_pencil_paint") {
    return "gpencil_paint";
  }
  if (mode == "grease_pencil_sculpt") {
    return "gpencil_sculpt_paint";
  }
  if (mode == "grease_pencil_weight") {
    return "gpencil_weight_paint";
  }
  if (mode == "grease_pencil_vertex") {
    return "gpencil_vertex_paint";
  }
  return nullptr;
}

/** The brush's radius or strength as Blender's tool settings bar binds it
 * (`UnifiedPaintPanel.prop_unified`, `properties_paint_common.py`): the mode's unified value
 * while the brush says so (the brush's own `use_unified_size` / `use_unified_strength`, which is
 * what a stroke reads: `BKE_brush_use_unified_size`, `brush.cc`), else the brush's own. With no
 * brush the unified value, as Blender's stroke code takes it. (Since Blender 5.3 the choice is
 * the brush's; the mode's `unified_paint_settings.use_unified_size` is only the old flag kept
 * for scripts, and following it wrote a radius no stroke read: the user's iPad test, 11-30.) */
static Binding brush_binding(const MainView &mv, const std::string &mode, const bool strength)
{
  const char *paint = mode_paint_path(mode);
  if (paint == nullptr) {
    return Binding();
  }
  const std::string base = paint;
  const Binding brush_says = bind_path(
      mv,
      Root::ToolSettings,
      (base + ".brush." + (strength ? "use_unified_strength" : "use_unified_size")).c_str());
  const bool use_unified = !brush_says.valid() || get_bool(brush_says, -1);
  return bind_path(mv, Root::ToolSettings,
                   (base + (use_unified ? ".unified_paint_settings." : ".brush.") +
                    (strength ? "strength" : "size"))
                       .c_str());
}

/** Which of a paint mode's own controls its header group shows beside Radius and Strength
 * (decision 33: Sculpt Mode's Hardness, Symmetry and Subdivision). Another paint mode gets one
 * by an entry here, not by new code. */
struct ModePaintControls {
  const char *mode;
  bool hardness, symmetry, subdivision;
};
static ModePaintControls mode_paint_controls(const std::string &mode)
{
  static const ModePaintControls table[] = {
      {"sculpt_mode", true, true, true},
  };
  for (const ModePaintControls &entry : table) {
    if (mode == entry.mode) {
      return entry;
    }
  }
  return {nullptr, false, false, false};
}

/** The brush's hardness (`Brush.hardness`, the brush's own: Blender has no unified one). */
static Binding hardness_binding(const MainView &mv, const std::string &mode)
{
  const char *paint = mode_paint_path(mode);
  if (paint == nullptr) {
    return Binding();
  }
  return bind_path(mv, Root::ToolSettings, (std::string(paint) + ".brush.hardness").c_str());
}

static const char *const k_symmetry_paths[3] = {"use_mirror_x", "use_mirror_y", "use_mirror_z"};

/** -=S=- (12-09): a tap on the Symmetry button: the shared action of both interface styles
 * (#ed::sharit_sculpt::symmetry_tap: X, or the axes a tap last switched off), on the main view's
 * active mesh. */
static void symmetry_tap(bContext *C, const bool on)
{
  in_main_view(C, [&](const MainView &mv) {
    ed::sharit_sculpt::symmetry_tap(C, main_active_object(C), on);
    ED_area_tag_redraw(mv.area);
  });
}

/** The active object's Multires modifier as Blender has it now (nothing of it is kept). */
struct MultiresNow {
  /** The active object is a mesh. */
  bool mesh = false;
  /** It has a Multires modifier (the first one, as the sculpt actions take it). */
  bool has = false;
  int level = 0;
  int level_min = 0, level_max = 0;
};
static MultiresNow multires_now(bContext *C)
{
  MultiresNow now;
  Object *ob = main_active_object(C);
  if (ob == nullptr || ob->type != OB_MESH) {
    return now;
  }
  now.mesh = true;
  ModifierData *md = BKE_modifiers_findby_type(ob, eModifierType_Multires);
  if (md == nullptr) {
    return now;
  }
  PointerRNA ptr = RNA_pointer_create_discrete(&ob->id, RNA_MultiresModifier, md);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "sculpt_levels");
  if (prop == nullptr) {
    return now;
  }
  now.has = true;
  now.level = RNA_property_int_get(&ptr, prop);
  RNA_property_int_range(&ptr, prop, &now.level_min, &now.level_max);
  return now;
}

/** The Subdivision popover's four actions, in its order. Each is whole: SHARiT's sculpt action
 * pushes its own undo step and says whether it acted (`notes/sculpt-6a-contract.md`); nothing
 * is pushed here. */
enum class MultiresAction { Subdivide = 0, Rebuild = 1, DeleteHigher = 2, DeleteLower = 3 };

static void multires_action_queue(const MultiresAction action)
{
  enqueue_edit(nullptr, [action](bContext *C) {
    in_main_view(C, [&](const MainView &mv) {
      Object *ob = main_active_object(C);
      if (ob == nullptr) {
        return;
      }
      switch (action) {
        case MultiresAction::Subdivide:
          ed::sharit_sculpt::multires_divide(C, ob);
          break;
        case MultiresAction::Rebuild:
          ed::sharit_sculpt::multires_reconstruct(C, ob);
          break;
        case MultiresAction::DeleteHigher:
          ed::sharit_sculpt::multires_delete_higher(C, ob);
          break;
        case MultiresAction::DeleteLower:
          ed::sharit_sculpt::multires_delete_lower(C, ob);
          break;
      }
      ED_area_tag_redraw(mv.area);
    });
  });
}

/** One of the paint group's number fields (brush radius, strength). */
- (SKNumberField *)sk_brushField:(NSString *)label strength:(BOOL)strength
{
  SKNumberField *f = [[SKNumberField alloc] initWithFrame:CGRectZero];
  f.label = label;
  f.showsSlider = YES;
  f.integer = !strength;
  f.precision = strength ? 3 : 0;
  f.hardMin = strength ? 0.0 : 1.0;
  f.softMin = f.hardMin;
  f.softMax = strength ? 1.0 : 500.0;
  f.hardMax = strength ? 10.0 : 10000.0;
  f.step = strength ? 1.0 : 100.0;
  f.unitSuffix = strength ? nil : @"px";
  f.accessibilityLabel = label;
  [f.widthAnchor constraintEqualToConstant:132.0].active = YES;
  [f.heightAnchor constraintEqualToConstant:38.0].active = YES;
  __weak SKNumberField *weak_f = f;
  __weak SHTouchLayout *weak_self = self;
  field_trace::watch(f, strength ? "header Strength" : "header Radius");
  const std::shared_ptr<int> sent = std::make_shared<int>(0);
  [f addAction:[UIAction actionWithHandler:^(UIAction *) {
       SHTouchLayout *layout = weak_self;
       SKNumberField *field = weak_f;
       if (layout == nil || field == nil) {
         return;
       }
       const double value = field.value;
       const std::string mode = layout->_tools_mode;
       const bool is_strength = strength;
       /* (Fault finding, `sharit_field_trace.hh`: the first values of a drag and every tenth.) */
       const int nth = (*sent)++;
       const bool told = nth < 3 || nth % 10 == 0;
       const char *who = is_strength ? "header Strength" : "header Radius";
       if (told) {
         field_trace::line("%s: value %g sent (%d of this edit, mode '%s')", who, value, nth + 1,
                           mode.c_str());
       }
       enqueue_edit((__bridge const void *)field, [value, mode, is_strength, told, who](bContext *C) {
         bool found = false;
         in_main_view(C, [&](const MainView &mv) {
           found = true;
           const Binding b = brush_binding(mv, mode, is_strength);
           if (b.valid()) {
             set_number(C, b, -1, value);
             ED_area_tag_redraw(mv.area);
           }
           if (told || !b.valid()) {
             field_trace::line("%s: value %g ran; Blender now: %s", who, value,
                               field_trace::describe(b));
           }
         });
         if (!found) {
           field_trace::line("%s: value %g NOT WRITTEN: the main editor is not a 3D view", who,
                             value);
         }
       });
     }]
      forControlEvents:UIControlEventValueChanged];
  for (const UIControlEvents event : {UIControlEvents(UIControlEventEditingDidBegin),
                                      UIControlEvents(UIControlEventEditingDidEnd),
                                      UIControlEvents(SKControlEventEditingCancelled)})
  {
    [f addAction:[UIAction actionWithHandler:^(UIAction *) {
         SHTouchLayout *layout = weak_self;
         if (layout == nil) {
           return;
         }
         if (event == UIControlEventEditingDidBegin) {
           *sent = 0;
         }
         const std::string mode = layout->_tools_mode;
         const bool is_strength = strength;
         const char *who = is_strength ? "header Strength" : "header Radius";
         const char *when = (event == UIControlEventEditingDidBegin) ? "edit begins" :
                            (event == UIControlEventEditingDidEnd)   ? "edit ended" :
                                                                       "edit cancelled";
         /* (After the values still waiting: asked through the door like them.) */
         enqueue_edit(nullptr, [mode, is_strength, who, when](bContext *C) {
           in_main_view(C, [&](const MainView &mv) {
             field_trace::line("%s: %s; Blender holds: %s", who, when,
                               field_trace::describe(brush_binding(mv, mode, is_strength)));
           });
         });
       }]
        forControlEvents:event];
  }
  return f;
}

/** The brush's Hardness, bound to Blender's own property as Strength is (the field shows
 * Blender's number: hardness, not one minus it). */
- (SKNumberField *)sk_hardnessField
{
  SKNumberField *f = [[SKNumberField alloc] initWithFrame:CGRectZero];
  f.label = @"Hardness";
  f.showsSlider = YES;
  f.precision = 3;
  f.hardMin = f.softMin = 0.0;
  f.hardMax = f.softMax = 1.0;
  f.step = 1.0;
  f.accessibilityLabel = @"Hardness";
  [f.widthAnchor constraintEqualToConstant:132.0].active = YES;
  [f.heightAnchor constraintEqualToConstant:38.0].active = YES;
  __weak SKNumberField *weak_f = f;
  __weak SHTouchLayout *weak_self = self;
  [f addAction:[UIAction actionWithHandler:^(UIAction *) {
       SHTouchLayout *layout = weak_self;
       SKNumberField *field = weak_f;
       if (layout == nil || field == nil) {
         return;
       }
       const double value = field.value;
       const std::string mode = layout->_tools_mode;
       enqueue_edit((__bridge const void *)field, [value, mode](bContext *C) {
         in_main_view(C, [&](const MainView &mv) {
           const Binding b = hardness_binding(mv, mode);
           if (b.valid()) {
             set_number(C, b, -1, value);
             ED_area_tag_redraw(mv.area);
           }
         });
       });
     }]
      forControlEvents:UIControlEventValueChanged];
  return f;
}

/** The Subdivision popover (decision 33; the names are the ones the user approved): Level,
 * Subdivide, Rebuild Subdivisions, Delete Higher, Delete Lower. Level goes through the sculpt
 * action that sets the sculpt level and the Object Mode level together, and NO undo step is
 * pushed for it: in Sculpt Mode Blender pushes none for a property edit
 * (`ED_undo_is_legacy_compatible_for_property`, `ed_undo.cc`: the paint BVH would be rebuilt),
 * as for its own Sculpt level field, and a step forced after a stroke makes the next Undo do
 * nothing. So a level change in Sculpt Mode is not undoable, by Blender's rule.
 * The four buttons push their own step (inside sculpt's actions). What is shown and what can be used is read from
 * Blender at each refresh (#sk_refreshSubdivisionWithContext:). */
- (void)sk_openSubdivision:(UIView *)source
{
  UIStackView *column = [[UIStackView alloc] init];
  column.axis = UILayoutConstraintAxisVertical;
  column.spacing = 6.0;
  column.layoutMargins = UIEdgeInsetsMake(10.0, 10.0, 10.0, 10.0);
  column.layoutMarginsRelativeArrangement = YES;
  column.accessibilityIdentifier = @"sculpt.subdivision";

  SKNumberField *level = [[SKNumberField alloc] initWithFrame:CGRectZero];
  level.label = @"Level";
  level.accessibilityLabel = @"Level";
  level.integer = YES;
  level.showsSlider = YES;
  level.precision = 0;
  [level.heightAnchor constraintEqualToConstant:44.0].active = YES;
  __weak SKNumberField *weak_level = level;
  [level addAction:[UIAction actionWithHandler:^(UIAction *) {
           SKNumberField *field = weak_level;
           if (field == nil) {
             return;
           }
           const int value = int(lround(field.value));
           enqueue_edit((__bridge const void *)field, [value](bContext *C) {
             in_main_view(C, [&](const MainView &mv) {
               Object *ob = main_active_object(C);
               if (ob == nullptr) {
                 return;
               }
               ed::sharit_sculpt::multires_set_level(C, ob, value);
               ED_area_tag_redraw(mv.area);
             });
           });
         }]
      forControlEvents:UIControlEventValueChanged];
  [column addArrangedSubview:level];
  _level_field = level;

  NSArray<NSString *> *names =
      @[ @"Subdivide", @"Rebuild Subdivisions", @"Delete Higher", @"Delete Lower" ];
  for (NSUInteger i = 0; i < names.count; i++) {
    SKButton *b = [SKButton buttonWithTitle:names[i] icon:nil style:SKButtonStyleField];
    b.accessibilityLabel = names[i];
    [b.heightAnchor constraintEqualToConstant:44.0].active = YES;
    const MultiresAction action = MultiresAction(int(i));
    [b addAction:[UIAction actionWithHandler:^(UIAction *) {
         multires_action_queue(action);
       }]
        forControlEvents:UIControlEventPrimaryActionTriggered];
    [column addArrangedSubview:b];
    _multires_buttons[i] = b;
  }
  if (bContext *C = door::context()) {
    [self sk_refreshSubdivisionWithContext:C];
  }
  [SKPopover presentContent:column
              preferredSize:CGSizeMake(280.0, 5.0 * 44.0 + 4.0 * 6.0 + 20.0)
                   fromView:source
                  onDismiss:nil];
}

/** The open Subdivision popover's Level and which of its controls can be used, from Blender:
 * without a Multires modifier Subdivide and Rebuild Subdivisions stay (each adds one), Level and
 * the two deletes wait for one. */
- (void)sk_refreshSubdivisionWithContext:(bContext *)C
{
  const MultiresNow now = multires_now(C);
  /* The button's value for VoiceOver: the level, as the popover's Level field has it. */
  NSString *value = now.has ? [NSString stringWithFormat:@"Level %d of %d", now.level, now.level_max] :
                              @"No subdivision";
  if (![_subdivision_button.accessibilityValue isEqualToString:value]) {
    _subdivision_button.accessibilityValue = value;
  }
  SKNumberField *level = _level_field;
  if (level == nil) {
    return;
  }
  if (level.enabled != now.has) {
    level.enabled = now.has;
  }
  if (now.has && !(level.isDragging || level.isTypedEditing)) {
    if (level.hardMin != now.level_min || level.hardMax != now.level_max) {
      level.hardMin = level.softMin = now.level_min;
      level.hardMax = level.softMax = now.level_max;
    }
    if (level.value != now.level) {
      level.value = now.level;
    }
  }
  const bool can[4] = {now.mesh, now.mesh, now.has, now.has};
  for (int i = 0; i < 4; i++) {
    SKButton *b = _multires_buttons[i];
    if (b != nil && b.enabled != can[i]) {
      b.enabled = can[i];
    }
  }
}

/** The mode's own header controls beside the mode button: Edit mode's vertex, edge and face
 * select modes and its options; a paint mode's brush radius and strength and its options. */
/** The mode's own overlays popover (Blender's header has it beside the overlays' one). */
- (void)sk_modeOverlays
{
  if (const ModePanel *panel = mode_overlay_panel(_tools_mode)) {
    open_popover(panel->panel, _view_folded ? (UIView *)_view_fold_button : _mode_overlay_button);
  }
}

/** The display group folded into its one button, or back. */
- (void)sk_setViewFolded:(BOOL)folded
{
  if (_view_folded == folded) {
    return;
  }
  _view_folded = folded;
  for (UIView *v in _view_items) {
    /* (The mode's overlays button shows only in a mode that has such a popover.) */
    v.hidden = folded || (v == _mode_overlay_button && mode_overlay_panel(_tools_mode) == nullptr);
  }
  _view_fold_button.hidden = !folded;
  [_view layoutIfNeeded];
}

/** The display group's nine names, in its order, each Blender's own name for the thing, read
 * from Blender: a popover by its panel's label, a switch by its property's name, X-Ray by its
 * operator's name, the shading types by their property's name. The unfolded buttons' names (for
 * VoiceOver and their tooltips) and the folded menu's rows are these, so the two read the same.
 * The mode overlays' entry is the mode's panel, or empty in a mode without one. */
- (NSArray<NSString *> *)sk_viewGroupNames:(bContext *)C
{
  auto panel_name = [](const char *idname) -> NSString * {
    const PanelType *pt = WM_paneltype_find(idname, true);
    return pt ? ns(CTX_IFACE_(pt->translation_context, pt->label)) : ns(idname);
  };
  NSString *gizmo_name = @"Show Gizmo", *overlays_name = @"Show Overlays",
           *shading_name = @"Viewport Shading";
  if (C) {
    in_main_view(C, [&](const MainView &mv) {
      const Binding g = bind_path(mv, Root::View3D, "show_gizmo");
      const Binding o = bind_path(mv, Root::View3D, "overlay.show_overlays");
      const Binding shading = bind_path(mv, Root::View3D, "shading.type");
      if (g.valid()) {
        gizmo_name = ns(prop_info(C, g).name);
      }
      if (o.valid()) {
        overlays_name = ns(prop_info(C, o).name);
      }
      if (shading.valid()) {
        shading_name = ns(prop_info(C, shading).name);
      }
    });
  }
  wmOperatorType *xray_ot = WM_operatortype_find("VIEW3D_OT_toggle_xray", true);
  const ModePanel *mode_panel = mode_overlay_panel(_tools_mode);
  return @[
    panel_name("VIEW3D_PT_object_type_visibility"),
    gizmo_name,
    panel_name("VIEW3D_PT_gizmo_display"),
    overlays_name,
    panel_name("VIEW3D_PT_overlay"),
    mode_panel ? panel_name(mode_panel->panel) : @"",
    xray_ot ? ns(WM_operatortype_name(xray_ot, nullptr)) : @"Toggle X-Ray",
    shading_name,
    panel_name("VIEW3D_PT_shading"),
  ];
}

/** The unfolded buttons named by Blender (#sk_viewGroupNames), and the folded button by the
 * names of what it holds. Called when the mode changes (the mode overlays' panel is the mode's). */
- (void)sk_nameViewGroup:(bContext *)C
{
  NSArray<NSString *> *names = [self sk_viewGroupNames:C];
  NSMutableArray<NSString *> *shown = [NSMutableArray array];
  /* The unfolded buttons, in #_view_items' order, by their place in the names (-=S=- 12-05:
   * Gizmos', Overlays' and Shading's popovers have no buttons of their own: their holds). */
  static const NSUInteger k_button_name[] = {0, 1, 3, 5, 6, 7};
  for (NSUInteger i = 0; i < _view_items.count && i < sizeof(k_button_name) / sizeof(*k_button_name); i++) {
    const NSUInteger n = k_button_name[i];
    if (n >= names.count || names[n].length == 0) {
      continue;
    }
    UIView *v = _view_items[i];
    v.accessibilityLabel = names[n];
    if ([v isKindOfClass:SKControl.class]) {
      ((SKControl *)v).tooltip = names[n];
    }
    if ([v isKindOfClass:SKButton.class] && ((SKButton *)v).holdEnabled) {
      v.accessibilityHint = k_hold_hint; /* (The tooltip set it to the name.) */
    }
  }
  for (NSString *name in names) {
    if (name.length) {
      [shown addObject:name];
    }
  }
  _view_fold_button.accessibilityLabel = [shown componentsJoinedByString:@", "];
  _view_fold_button.tooltip = _view_fold_button.accessibilityLabel;
}

/** The folded display group's menu: its items, each doing what its button does (a popover
 * opens from the folded button; a switch switches; the shading's row lists the shading types).
 * Every row's text is Blender's own name for the thing, read from Blender here: a popover by
 * its panel's label, a switch by its property's name, X-Ray by its operator's name. */
- (void)sk_viewGroupMenuFrom:(SKButton *)source
{
  bContext *C = main_context();
  if (C == nullptr) {
    return;
  }
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  auto add = [&](NSString *identifier, NSString *name, NSString *icon, const BOOL checked) {
    SKEnumItem *item = [SKEnumItem itemWithIdentifier:identifier name:name icon:icon];
    item.checked = checked;
    [items addObject:item];
    return item;
  };
  int shading_now = 0;
  NSMutableArray<SKEnumItem *> *shading_types = [NSMutableArray array];
  BOOL gizmo = NO, overlays = NO, xray = NO;
  NSArray<NSString *> *names = [self sk_viewGroupNames:C];
  in_main_view(C, [&](const MainView &mv) {
    const Binding g = bind_path(mv, Root::View3D, "show_gizmo");
    const Binding o = bind_path(mv, Root::View3D, "overlay.show_overlays");
    gizmo = g.valid() && get_bool(g, -1);
    overlays = o.valid() && get_bool(o, -1);
    const Binding x = bind_path(mv, Root::View3D, "shading.show_xray");
    xray = x.valid() && get_bool(x, -1);
    const Binding shading = bind_path(mv, Root::View3D, "shading.type");
    if (shading.valid()) {
      const PropInfo info = prop_info(C, shading);
      shading_now = get_enum(shading);
      for (const EnumItemInfo &it : info.items) {
        if (it.separator) {
          continue;
        }
        SKEnumItem *item = [SKEnumItem itemWithIdentifier:[@"shading:" stringByAppendingString:ns(it.identifier)]
                                                     name:ns(it.name)
                                                     icon:it.icon.empty() ? nil : ns(it.icon)];
        item.value = it.value;
        item.checked = it.value == shading_now;
        [shading_types addObject:item];
      }
    }
  });
  add(@"visibility", names[0], @"HIDE_OFF", NO);
  add(@"gizmo", names[1], @"GIZMO", gizmo);
  add(@"gizmos", names[2], nil, NO);
  add(@"overlay", names[3], @"OVERLAY", overlays);
  add(@"overlays", names[4], nil, NO);
  if (const ModePanel *panel = mode_overlay_panel(_tools_mode)) {
    add(@"mode_overlays", names[5], ns(panel->icon), NO);
  }
  add(@"xray", names[6], @"XRAY", xray);
  SKEnumItem *shading = add(@"shading", names[7], nil, NO);
  shading.children = shading_types;
  add(@"shading_options", names[8], nil, NO);
  __weak SKButton *weak_source = source;
  __weak SHTouchLayout *weak_self = self;
  [SKMenuPopover presentItems:items
                        title:nil
                     fromView:source
                      handler:^(SKEnumItem *item) {
                        SKButton *b = weak_source;
                        NSString *identifier = item.identifier;
                        popups_anchor_next(b);
                        if ([identifier isEqualToString:@"visibility"]) {
                          open_popover("VIEW3D_PT_object_type_visibility", b);
                        }
                        else if ([identifier isEqualToString:@"gizmo"]) {
                          queue_set(Root::View3D, "show_gizmo", gizmo ? 0 : 1, true);
                        }
                        else if ([identifier isEqualToString:@"gizmos"]) {
                          open_popover("VIEW3D_PT_gizmo_display", b);
                        }
                        else if ([identifier isEqualToString:@"overlay"]) {
                          queue_set(Root::View3D, "overlay.show_overlays", overlays ? 0 : 1, true);
                        }
                        else if ([identifier isEqualToString:@"overlays"]) {
                          open_popover("VIEW3D_PT_overlay", b);
                        }
                        else if ([identifier isEqualToString:@"mode_overlays"]) {
                          [weak_self sk_modeOverlays];
                        }
                        else if ([identifier isEqualToString:@"xray"]) {
                          queue_operator("VIEW3D_OT_toggle_xray");
                        }
                        else if ([identifier hasPrefix:@"shading:"]) {
                          queue_set(Root::View3D, "shading.type", int(item.value), false);
                        }
                        else if ([identifier isEqualToString:@"shading_options"]) {
                          open_popover("VIEW3D_PT_shading", b);
                        }
                      }];
}

/** The first row's groups left to right with the standard gap, never touching (Grease
 * Pencil Draw's popovers ran into the centre group). When the left groups reach the
 * centre group, it moves right first (as far as the right group allows); when that isn't enough,
 * the mode's own popovers fold into one button. */
- (void)sk_fitFirstRow
{
  if (_g_transform == nil || _transform_centre == nil) {
    return;
  }
  [_view layoutIfNeeded];
  /* -=S=- (interface, 12-09, the master's ruling for the user's "Sculpting ... Texture Paint ...
   * off-centre") What stands in the middle of the row, between the mode button's group and the
   * display group, is centred as one on the workspace button's middle (the window's when the top
   * row has room): the mode's own group (Edit Mode's select modes, a paint mode's fields), the
   * mode's popovers (or Mode Options) and the transform group, in that order, the standard gap
   * between them. The gaps to the two sides come first: the middle moves right when the left
   * group reaches it and left when the right group does; with no room, the folds below. */
  UIView *own = nil;
  NSLayoutConstraint *own_lead = nil;
  const NSArray<UIView *> *owns = @[ _g_edit, _g_gp_edit, _g_paint ];
  for (NSUInteger i = 0; i < owns.count && i < _own_leads.count; i++) {
    if (owns[i] && !owns[i].hidden) {
      own = owns[i];
      own_lead = _own_leads[i];
      break;
    }
  }
  const CGFloat own_w = own ? own.frame.size.width : 0.0;
  const CGFloat opts_w = (_g_mode_opts && !_g_mode_opts.hidden) ? _g_mode_opts.frame.size.width : 0.0;
  /* (The transform group is gone in the modes where Blender's header has none of it.) */
  const CGFloat centre_w = _g_transform.hidden ? 0.0 : _g_transform.frame.size.width;
  CGFloat total = 0.0;
  int parts = 0;
  for (const CGFloat w : {own_w, opts_w, centre_w}) {
    if (w > 0.0) {
      total += (parts ? k_gap : 0.0) + w;
      parts++;
    }
  }
  const CGFloat middle = _workspaceButton ?
                             CGRectGetMidX([_workspaceButton convertRect:_workspaceButton.bounds
                                                                  toView:_view]) :
                             _view.bounds.size.width * 0.5;
  const CGFloat left_end = CGRectGetMaxX(_g_mode_anchor.frame);
  const CGFloat left_min = left_end + k_gap;                         /* The middle's least left. */
  const CGFloat right_limit = CGRectGetMinX(_g_view_right.frame) - k_gap; /* Its most right. */
  const bool fits = total <= right_limit - left_min + 0.5;
  /* On the middle while it can; else the gap from the group it would reach (the left one first). */
  const CGFloat x = parts ? MAX(left_min, MIN(middle - total * 0.5, right_limit - total)) :
                            left_min;
  if (own_lead && fabs(own_lead.constant - (x - left_end)) > 0.5) {
    own_lead.constant = x - left_end;
  }
  if (_opts_lead) {
    /* (After the mode's own group, the gap kept; with none, where the middle starts.) */
    const CGFloat c = own ? k_gap : x - left_end;
    if (fabs(_opts_lead.constant - c) > 0.5) {
      _opts_lead.constant = c;
    }
  }
  const CGFloat centre_left = x + (own_w > 0.0 ? own_w + k_gap : 0.0) +
                              (opts_w > 0.0 ? opts_w + k_gap : 0.0);
  const CGFloat shift = centre_w > 0.0 ? centre_left + centre_w * 0.5 - middle : 0.0;
  if (fabs(_transform_centre.constant - shift) > 0.5) {
    _transform_centre.constant = shift;
  }
  if (!_view_folded) {
    _view_full_width = _g_view_right.frame.size.width;
  }
  if (!fits && !_opts_folded && opts_w > 0.0) {
    _opts_folded = YES;
    [self sk_rebuildModeOptions];
    [self sk_fitFirstRow];
    return;
  }
  /* Still no room with the mode's popovers folded (or none): the display group folds into its
   * one button, before anything a mode's own work needs gives way (every mode). */
  if (!fits && !_view_folded) {
    [self sk_setViewFolded:YES];
    [self sk_fitFirstRow];
    return;
  }
  /* Room again (a wider window, another mode): the display group whole first, the mode's
   * popovers after it. (Subdivision is its icon alone at every width since 12-06.) */
  if (_view_folded && _view_full_width > 0.0) {
    const CGFloat full_left = CGRectGetMaxX(_g_view_right.frame) - _view_full_width;
    if (total <= full_left - k_gap - left_min + 0.5) {
      [self sk_setViewFolded:NO];
      [self sk_fitFirstRow];
      return;
    }
  }
  if (fits && _opts_folded && !_opts_fold_kept && !_view_folded) {
    /* Unfold only when the unfolded group fits too (the next mode change measures again). */
    _opts_folded = NO;
    [self sk_rebuildModeOptions];
    [_view layoutIfNeeded];
    const CGFloat w = _g_mode_opts ? _g_mode_opts.frame.size.width : 0.0;
    /* (Unfolded, the mode's own group may be wider too: its Symmetry popover's button.) */
    const CGFloat own_now = own ? own.frame.size.width : 0.0;
    CGFloat unfolded = 0.0;
    int n = 0;
    for (const CGFloat part : {own_now, w, centre_w}) {
      if (part > 0.0) {
        unfolded += (n ? k_gap : 0.0) + part;
        n++;
      }
    }
    if (unfolded > right_limit - left_min + 0.5) {
      /* Unfolded it can't fit even with the centre group moved: folded again, and kept so
       * until the next mode change (no fold and unfold back and forth). */
      _opts_folded = YES;
      [self sk_rebuildModeOptions];
      _opts_fold_kept = YES;
    }
    [self sk_fitFirstRow];
  }
}

/** The mode's own popovers as a group after the mode's other groups; built again per mode. */
- (void)sk_rebuildModeOptions
{
  [_g_mode_opts removeFromSuperview];
  _g_mode_opts = nil;
  _opts_lead = nil;
  const std::vector<ModePanel> panels = mode_option_panels(_tools_mode);
  _mode_opts_wanted = panels.size();
  _mode_opts_reached = 0;
  /* A mode with its own Symmetry button has it at the top of the right column (12-06), whether
   * or not the row's popovers are folded: never also in the row or Mode Options' list. */
  const bool symmetry_in_row = mode_paint_controls(_tools_mode).symmetry;
  _symmetry_more.hidden = !(symmetry_in_row && !panels.empty());
  if (panels.empty() || _g_mode_anchor == nil) {
    return;
  }
  NSMutableArray<UIView *> *items = [NSMutableArray array];
  if (_opts_folded) {
    /* Not enough room in the row: one button, its menu listing the popovers. */
    NSMutableArray<NSArray<NSString *> *> *entries = [NSMutableArray array];
    for (const ModePanel &panel : panels) {
      if (symmetry_in_row && std::string(panel.name) == "Symmetry") {
        continue; /* (Its button stands in the right column.) */
      }
      [entries addObject:@[ ns(panel.panel), ns(panel.name), ns(panel.icon) ]];
    }
    __weak SHTouchLayout *weak_self = self;
    /* -=S=- (interface, 12-09, the master's ruling) Blender's own Options glyph, not More: the
     * editor's menus beside the mode button have More, and the folded row showed it twice. */
    [items addObject:[self sk_icon:@"OPTIONS" name:@"Mode Options" action:^(SKButton *b) {
             __weak SKButton *weak_b = b;
             [weak_self sk_menu:@"Mode Options"
                           from:b
                          items:entries
                         action:^(NSString *panel) {
                           open_popover(panel.UTF8String, weak_b);
                         }];
           }]];
    _mode_opts_reached = entries.count;
  }
  else {
    for (const ModePanel &panel : panels) {
      _mode_opts_reached++;
      if (symmetry_in_row && std::string(panel.name) == "Symmetry") {
        continue; /* (Its button stands in the right column.) */
      }
      const std::string idname = panel.panel;
      [items addObject:[self sk_icon:ns(panel.icon) name:ns(panel.name) action:^(SKButton *b) {
               open_popover(idname.c_str(), b);
             }]];
    }
  }
  _g_mode_opts = [self sk_group:items];
  _g_mode_opts.accessibilityIdentifier = @"mode-row.options";
  [_view addSubview:_g_mode_opts];
  /* After whichever of the mode's groups shows (they share the place beside the mode button);
   * with none, where #sk_fitFirstRow puts the row's middle. */
  UIView *before = !_g_paint.hidden ? _g_paint : !_g_edit.hidden ? _g_edit :
                   !_g_gp_edit.hidden ? _g_gp_edit : _g_mode_anchor;
  _opts_lead = [_g_mode_opts.leadingAnchor constraintEqualToAnchor:before.trailingAnchor
                                                          constant:k_gap];
  [NSLayoutConstraint activateConstraints:@[
    _opts_lead,
    [_g_mode_opts.topAnchor constraintEqualToAnchor:_g_mode_anchor.topAnchor],
    [_g_mode_opts.heightAnchor constraintEqualToConstant:k_group],
  ]];
}

- (void)sk_buildModeGroupsBeside:(UIView *)g_mode
{
  _g_mode_anchor = g_mode;
  NSMutableArray<UIView *> *select = [NSMutableArray array];
  NSArray<NSArray<NSString *> *> *modes = @[
    @[ @"VERTEXSEL", @"Vertex", @"VERT" ], @[ @"EDGESEL", @"Edge", @"EDGE" ],
    @[ @"FACESEL", @"Face", @"FACE" ]
  ];
  NSMutableArray<SKToggleButton *> *toggles = [NSMutableArray array];
  for (NSArray<NSString *> *m in modes) {
    SKToggleButton *t = [SKToggleButton buttonWithTitle:nil icon:m[0] style:SKButtonStyleBareIcon];
    t.accessibilityLabel = m[1];
    t.tooltip = m[1];
    t.dragToggleEnabled = NO;
    [t.widthAnchor constraintEqualToConstant:38.0].active = YES;
    [t.heightAnchor constraintEqualToConstant:38.0].active = YES;
    const std::string type = m[2].UTF8String;
    [t addAction:[UIAction actionWithHandler:^(UIAction *) {
         /* Blender's own operator (the header's buttons): this mode alone, as a click does. */
         queue_operator("MESH_OT_select_mode", {{"type", quoted(type)}}, false);
       }]
        forControlEvents:UIControlEventValueChanged];
    [toggles addObject:t];
    [select addObject:t];
  }
  _select_toggles = toggles;
  [select addObject:[self sk_icon:@"DOWNARROW_HLT" name:@"Mesh Options" action:^(SKButton *b) {
            open_popover("VIEW3D_PT_tools_meshedit_options", b);
          }]];
  _g_edit = [self sk_group:select];

  /* Grease Pencil's Edit mode: point, stroke or segment selection (Blender's header buttons). */
  NSMutableArray<UIView *> *gp_select = [NSMutableArray array];
  NSMutableArray<SKToggleButton *> *gp_toggles = [NSMutableArray array];
  NSArray<NSArray<NSString *> *> *gp_modes = @[
    @[ @"GP_SELECT_POINTS", @"Point", @"POINT" ], @[ @"GP_SELECT_STROKES", @"Stroke", @"STROKE" ],
    @[ @"GP_SELECT_BETWEEN_STROKES", @"Segment", @"SEGMENT" ]
  ];
  for (NSArray<NSString *> *m in gp_modes) {
    SKToggleButton *t = [SKToggleButton buttonWithTitle:nil icon:m[0] style:SKButtonStyleBareIcon];
    t.accessibilityLabel = m[1];
    t.tooltip = m[1];
    t.dragToggleEnabled = NO;
    [t.widthAnchor constraintEqualToConstant:38.0].active = YES;
    [t.heightAnchor constraintEqualToConstant:38.0].active = YES;
    const std::string mode = m[2].UTF8String;
    [t addAction:[UIAction actionWithHandler:^(UIAction *) {
         queue_operator("GREASE_PENCIL_OT_set_selection_mode", {{"mode", quoted(mode)}}, false);
       }]
        forControlEvents:UIControlEventValueChanged];
    [gp_toggles addObject:t];
    [gp_select addObject:t];
  }
  _gp_select_toggles = gp_toggles;
  _g_gp_edit = [self sk_group:gp_select];

  _radius_field = [self sk_brushField:@"Radius" strength:NO];
  _strength_field = [self sk_brushField:@"Strength" strength:YES];
  /* The group ends after Strength (the user: "the drop down after the radius and
   * strength is redundant ... remove the drop down"): the tool's other settings are the dock's
   * Tool tab, which the mode measure opens in each brush mode. */
  _hardness_field = [self sk_hardnessField];
  __weak SHTouchLayout *weak_layout = self;
  _subdivision_button = [SKButton buttonWithTitle:nil icon:nil style:SKButtonStyleBareIcon];
  /* The rail's Divide glyph (`sharit_sculpt_rail.mm`, its "divide" panel: the SF Symbol). */
  _subdivision_button.symbol = @"divide";
  _subdivision_button.accessibilityLabel = @"Subdivision";
  _subdivision_button.tooltip = @"Subdivision";
  _subdivision_button.accessibilityIdentifier = @"sculpt-subdivision";
  [_subdivision_button.heightAnchor constraintEqualToConstant:38.0].active = YES;
  [_subdivision_button.widthAnchor constraintEqualToConstant:38.0].active = YES;
  __weak SKButton *weak_subdivision = _subdivision_button;
  [_subdivision_button addAction:[UIAction actionWithHandler:^(UIAction *) {
                         [weak_layout sk_openSubdivision:weak_subdivision];
                       }]
              forControlEvents:UIControlEventPrimaryActionTriggered];
  NSMutableArray<UIView *> *paint_items =
      [NSMutableArray arrayWithObjects:_radius_field, _strength_field, _hardness_field, nil];
  _symmetry_more = [SHSymmetryButton buttonWithTitle:nil icon:@"MOD_MIRROR" style:SKButtonStyleBareIcon];
  _symmetry_more.accessibilityLabel = @"Symmetry";
  _symmetry_more.tooltip = @"Symmetry";
  _symmetry_more.dragToggleEnabled = NO;
  _symmetry_more.accessibilityIdentifier = @"sculpt-symmetry";
  [_symmetry_more.widthAnchor constraintEqualToConstant:38.0].active = YES;
  [_symmetry_more.heightAnchor constraintEqualToConstant:38.0].active = YES;
  /* -=S=- (12-09): a tap switches the mesh's mirror (the button has shown the value already),
   * a hold opens the mode's Symmetry popover; VoiceOver's action for the hold says what opens. */
  __weak SHSymmetryButton *weak_symmetry = _symmetry_more;
  [_symmetry_more addAction:[UIAction actionWithHandler:^(UIAction *) {
                    SHSymmetryButton *b = weak_symmetry;
                    if (b == nil) {
                      return;
                    }
                    const bool on = b.value;
                    const NSUInteger tap = b.sk_tap;
                    b.sk_axes = nil; /* (Named at the next refresh, from the mesh.) */
                    enqueue_edit(nullptr, [on, tap, weak_symmetry](bContext *C) {
                      symmetry_tap(C, on);
                      /* Caught up with this tap: Blender's loop has gone round once more after
                       * the turn that set the mesh (whatever the change made slow, an evaluation
                       * or a frame, is in one of the two) and is back at the run loop. */
                      enqueue_edit(nullptr, [tap, weak_symmetry](bContext *) {
                        dispatch_async(dispatch_get_main_queue(), ^{
                          [weak_symmetry sk_caughtUp:tap];
                        });
                      });
                    });
                  }]
         forControlEvents:UIControlEventValueChanged];
  [self sk_holdOpens:_symmetry_more
             options:^(SKButton *b) {
               SHTouchLayout *layout = weak_layout;
               if (layout == nil) {
                 return;
               }
               for (const ModePanel &panel : mode_option_panels(layout->_tools_mode)) {
                 if (std::string(panel.name) == "Symmetry") {
                   open_popover(panel.panel, b);
                 }
               }
             }];
  if (UIAccessibilityCustomAction *options = _symmetry_more.accessibilityCustomActions.firstObject) {
    options.name = @"Symmetry Options";
  }
  /* Symmetry and Subdivision stand at the top of the right column (12-06, `sk_buildToolsIn`),
   * not in this group: hidden until the mode shows them. */
  _symmetry_more.hidden = YES;
  _subdivision_button.hidden = YES;
  for (UIView *v in paint_items) {
    /* (Sculpt Mode's own are shown by the mode's entry, at the refresh.) */
    v.hidden = v != _radius_field && v != _strength_field;
  }
  _g_paint = [self sk_group:paint_items];
  _g_edit.accessibilityIdentifier = @"mode-row.edit";
  _g_gp_edit.accessibilityIdentifier = @"mode-row.gp-edit";
  _g_paint.accessibilityIdentifier = @"mode-row.paint";
  NSMutableArray<NSLayoutConstraint *> *leads = [NSMutableArray array];
  for (UIView *g in @[ _g_edit, _g_gp_edit, _g_paint ]) {
    g.hidden = YES;
    [_view addSubview:g];
    NSLayoutConstraint *lead = [g.leadingAnchor constraintEqualToAnchor:g_mode.trailingAnchor
                                                               constant:k_gap];
    [leads addObject:lead];
    [NSLayoutConstraint activateConstraints:@[
      lead,
      [g.topAnchor constraintEqualToAnchor:g_mode.topAnchor],
      [g.heightAnchor constraintEqualToConstant:k_group],
    ]];
  }
  _own_leads = leads;
}

/** Every setting of the active tool or brush: Properties' Tool tab in the dock (Blender's own
 * tool settings, the same as its bar's). Development now (the mode measure): the button that
 * called it is gone. */
- (void)sk_toolSettings
{
  enqueue_edit(nullptr, [](bContext *C) {
    frame_dock_part_set(SPACE_PROPERTIES, true);
    ScrArea *area = nullptr;
    PointerRNA ptr = dock_properties_ptr(&area);
    if (ptr.data) {
      set_enum_identifier(C, ptr, "context", "TOOL");
      ED_area_tag_redraw(area);
    }
  });
}

/** Development (mode measure): the mode's own group as it should be for the mode. */
- (NSString *)sk_modeGroupSummary:(BOOL *)r_ok
{
  const bool edit_mesh = _tools_mode == "mesh_edit";
  const bool edit_gp = _tools_mode == "grease_pencil_edit";
  const bool paint = mode_paint_path(_tools_mode) != nullptr;
  if (edit_gp) {
    *r_ok = !_g_gp_edit.hidden && _g_edit.hidden && _g_paint.hidden &&
            (int(_gp_select_toggles[0].value) + int(_gp_select_toggles[1].value) +
                 int(_gp_select_toggles[2].value) == 1);
    return [NSString stringWithFormat:@"Grease Pencil's selection modes show (point %d, stroke %d, "
                                      @"segment %d)",
                                      int(_gp_select_toggles[0].value),
                                      int(_gp_select_toggles[1].value),
                                      int(_gp_select_toggles[2].value)];
  }
  *r_ok = (_g_edit.hidden == !edit_mesh) && (_g_paint.hidden == !paint) && _g_gp_edit.hidden &&
          (!paint || (_radius_field.enabled && _radius_field.value >= 1.0 &&
                      _strength_field.enabled));
  if (edit_mesh) {
    return [NSString stringWithFormat:@"the select-mode group shows (vertex %d, edge %d, face %d)",
                                      int(_select_toggles[0].value), int(_select_toggles[1].value),
                                      int(_select_toggles[2].value)];
  }
  if (paint) {
    return [NSString stringWithFormat:@"the brush group shows (radius %.0f px, strength %.3f)",
                                      _radius_field.value, _strength_field.value];
  }
  return @"no mode group (none for this mode)";
}

/** Development (mode measure): a tap on the select-mode toggle `i` (0 vertex, 1 edge, 2 face). */
- (void)sk_selectModeTapForCheck:(NSUInteger)i
{
  if (i < _select_toggles.count) {
    _select_toggles[i].value = YES;
    [_select_toggles[i] sendActionsForControlEvents:UIControlEventValueChanged];
  }
}

/** Which of the transform group's controls show: as Blender's own 3D view header
 * (`space_view3d.py`, `VIEW3D_HT_header.draw`), by the active object's mode.
 * - The header draws its transform controls (`draw_xform_template`) only in the last branch of
 *   its chain of modes: NOT in Sculpt, Vertex Paint, Weight Paint, Texture Paint, nor in Grease
 *   Pencil's Draw, Sculpt, Vertex Paint and Weight Paint modes. There the group is gone. (The
 *   template has clauses for those modes too, a curve-stroke brush's Snap for one; this header
 *   never reaches them.)
 * - In the other modes, the template's own conditions: Transform Orientation and Pivot Point in
 *   Object, Edit (and the legacy Grease Pencil edit) and Pose; Snap always; Proportional Editing
 *   in Object, Edit (not an armature's) and Particle Edit: the objects' own switch in Object
 *   Mode, the mode's elsewhere.
 * `test_header_transform_group.py` asks Blender's own header for the same, mode by mode. */
- (void)sk_refreshTransformGroupWithContext:(bContext *)C
{
  Object *ob = main_active_object(C);
  const int mode = ob ? int(ob->mode) : int(OB_MODE_OBJECT);
  const bool pose = ob && (mode == OB_MODE_POSE ||
                           (mode == OB_MODE_WEIGHT_PAINT &&
                            BKE_object_pose_armature_get(ob) != nullptr));
  const bool orientation = pose ||
                           ELEM(mode, OB_MODE_OBJECT, OB_MODE_EDIT, OB_MODE_EDIT_GPENCIL_LEGACY);
  const bool pivot = pose || ELEM(mode,
                                  OB_MODE_OBJECT,
                                  OB_MODE_EDIT,
                                  OB_MODE_EDIT_GPENCIL_LEGACY,
                                  OB_MODE_SCULPT_GREASE_PENCIL);
  /* The group is the 3D view's header's and acts on the main 3D view (`in_main_view`): where the
   * workspace's main editor is another (Compositing's node editor, Rendering's image editor,
   * Scripting's text editor) it has nothing to act on and is gone. That editor's own header,
   * left and right of the row, keeps what Blender gives it there (the node editor's Snap). */
  const bool main_is_3d = main_view(C).v3d != nullptr;
  /* The modes whose branch of the header's chain comes before the transform controls. */
  const bool drawn = main_is_3d && !ELEM(mode,
                                         OB_MODE_PAINT_GREASE_PENCIL,
                                         OB_MODE_SCULPT_GREASE_PENCIL,
                                         OB_MODE_SCULPT,
                                         OB_MODE_VERTEX_PAINT,
                                         OB_MODE_VERTEX_GREASE_PENCIL,
                                         OB_MODE_WEIGHT_PAINT,
                                         OB_MODE_WEIGHT_GREASE_PENCIL,
                                         OB_MODE_TEXTURE_PAINT);
  bool snap = true;
  if (ob != nullptr && !pose &&
      ELEM(mode,
           OB_MODE_SCULPT,
           OB_MODE_SCULPT_CURVES,
           OB_MODE_VERTEX_PAINT,
           OB_MODE_WEIGHT_PAINT,
           OB_MODE_TEXTURE_PAINT,
           OB_MODE_PAINT_GREASE_PENCIL,
           OB_MODE_SCULPT_GREASE_PENCIL,
           OB_MODE_WEIGHT_GREASE_PENCIL,
           OB_MODE_VERTEX_GREASE_PENCIL))
  {
    const Paint *paint = BKE_paint_get_active_from_context(C);
    const Brush *brush = paint ? BKE_paint_brush_for_read(paint) : nullptr;
    snap = brush != nullptr && brush->stroke_method == BRUSH_STROKE_CURVE;
  }
  const bool proportional = ELEM(mode,
                                 OB_MODE_EDIT,
                                 OB_MODE_PARTICLE_EDIT,
                                 OB_MODE_SCULPT_GREASE_PENCIL,
                                 OB_MODE_EDIT_GPENCIL_LEGACY,
                                 OB_MODE_OBJECT) &&
                            !(mode == OB_MODE_EDIT && ob && ob->type == OB_ARMATURE);
  auto show = [](NSArray<UIView *> *views, const bool shown) {
    for (UIView *v in views) {
      if (v.hidden != !shown) {
        v.hidden = !shown;
      }
    }
  };
  show(_xf_orientation, drawn && orientation);
  show(_xf_pivot, drawn && pivot);
  show(_xf_snap, drawn && snap);
  show(@[ _xf_proportional_objects ], drawn && proportional && mode == OB_MODE_OBJECT);
  show(@[ _xf_proportional_edit ], drawn && proportional && mode != OB_MODE_OBJECT);
  const BOOL any = drawn && (orientation || pivot || snap || proportional);
  if (_g_transform.hidden != !any) {
    _g_transform.hidden = !any;
  }
}

/** The mode's groups shown for the mode, with Blender's values. */
- (void)sk_refreshModeGroupsWithContext:(bContext *)C
{
  [self sk_refreshTransformGroupWithContext:C];
  const MainView mv = main_view(C);
  /* (While a modal operator's header text has the row, the mode's groups are away like the 3D
   * view's own.) */
  const bool view3d = mv.v3d != nullptr && !_status_shown;
  const bool edit_mesh = view3d && _tools_mode == "mesh_edit";
  const bool paint = view3d && mode_paint_path(_tools_mode) != nullptr;
  if (_g_edit.hidden != !edit_mesh) {
    _g_edit.hidden = !edit_mesh;
  }
  const bool edit_gp = view3d && _tools_mode == "grease_pencil_edit";
  if (_g_gp_edit.hidden != !edit_gp) {
    _g_gp_edit.hidden = !edit_gp;
  }
  if (edit_gp && mv.scene && mv.scene->toolsettings) {
    const int values[3] = {GP_SELECTMODE_POINT, GP_SELECTMODE_STROKE, GP_SELECTMODE_SEGMENT};
    for (NSUInteger i = 0; i < _gp_select_toggles.count && i < 3; i++) {
      const BOOL on = mv.scene->toolsettings->gpencil_selectmode_edit == values[i];
      if (_gp_select_toggles[i].value != on) {
        _gp_select_toggles[i].value = on;
      }
    }
  }
  if (_g_paint.hidden != !paint) {
    _g_paint.hidden = !paint;
  }
  /* The mode's own popovers and its overlays' popover. */
  if (!_opts_built || _opts_mode != _tools_mode) {
    _opts_built = true;
    _opts_mode = _tools_mode;
    _opts_folded = NO;
    _opts_fold_kept = NO;
    [self sk_rebuildModeOptions];
    const ModePanel *overlay = mode_overlay_panel(_tools_mode);
    _mode_overlay_button.hidden = overlay == nullptr;
    if (overlay) {
      _mode_overlay_button.icon = ns(overlay->icon);
    }
    [self sk_nameViewGroup:C];
  }
  if (_g_mode_opts && _g_mode_opts.hidden != !view3d) {
    _g_mode_opts.hidden = !view3d;
  }
  /* The mode's own controls of the paint group (Sculpt Mode: Hardness, Symmetry, Subdivision).
   * -=S=- (interface, 12-11) Shown or hidden before the row is fitted: shown after it, Hardness
   * widened the group 132 pt after its place was set, and the whole group (Radius and Strength
   * with it) jumped 66 pt left at the next refresh, 0.1-0.15 s after every switch to Sculpt Mode
   * (sculpt's 12-10 reading: a tap on Radius just after the switch landed on Strength). */
  const ModePaintControls own = paint ? mode_paint_controls(_tools_mode) :
                                        ModePaintControls{nullptr, false, false, false};
  if (_hardness_field.hidden != !own.hardness) {
    _hardness_field.hidden = !own.hardness;
  }
  if (!own.symmetry && !_symmetry_more.hidden) {
    _symmetry_more.hidden = YES;
  }
  if (_subdivision_button.hidden != !own.subdivision) {
    _subdivision_button.hidden = !own.subdivision;
  }
  if (!_status_shown) {
    /* (Not while the groups are away for the text: the fit would unfold the mode's popovers
     * for a row it sees as empty.) */
    [self sk_fitFirstRow];
  }
  if (edit_mesh && mv.scene && mv.scene->toolsettings) {
    const int bits[3] = {SCE_SELECT_VERTEX, SCE_SELECT_EDGE, SCE_SELECT_FACE};
    for (NSUInteger i = 0; i < _select_toggles.count && i < 3; i++) {
      const BOOL on = (mv.scene->toolsettings->selectmode & bits[i]) != 0;
      if (_select_toggles[i].value != on) {
        _select_toggles[i].value = on;
      }
    }
  }
  if (paint) {
    for (SKNumberField *field in @[ _radius_field, _strength_field ]) {
      if (field.isDragging || field.isTypedEditing) {
        continue;
      }
      const Binding b = brush_binding(mv, _tools_mode, field == _strength_field);
      {
        /* (Fault finding, `sharit_field_trace.hh`: a change of the field's owner or of whether
         * it can be used, as a refresh finds it.) */
        static std::string last[2];
        const bool is_strength = field == _strength_field;
        const std::string now = std::string(b.valid() ? "enabled, " : "DISABLED, ") +
                                (b.valid() ?
                                     std::string(RNA_struct_identifier(b.ptr.type)) + "." +
                                         RNA_property_identifier(b.prop) :
                                     std::string("no owner")) +
                                " in mode '" + _tools_mode + "'";
        if (now != last[is_strength]) {
          last[is_strength] = now;
          field_trace::line("%s: a refresh finds it %s: %s",
                            is_strength ? "header Strength" : "header Radius", now.c_str(),
                            field_trace::describe(b));
        }
      }
      field.enabled = b.valid();
      if (b.valid()) {
        /* Blender's own range for the setting (the unified size's and the brush's differ, and a
         * range written here by hand ended at 500 px where Blender allows more). */
        double hard_min, hard_max, soft_min, soft_max;
        if (prop_range_now(b, &hard_min, &hard_max, &soft_min, &soft_max) &&
            (field.hardMin != hard_min || field.hardMax != hard_max ||
             field.softMin != soft_min || field.softMax != soft_max))
        {
          field.hardMin = hard_min;
          field.hardMax = hard_max;
          field.softMin = soft_min;
          field.softMax = soft_max;
        }
        const double value = get_number(b, -1);
        if (field.value != value) {
          field.value = value;
        }
      }
    }
  }
  if (own.hardness && !(_hardness_field.isDragging || _hardness_field.isTypedEditing)) {
    const Binding b = hardness_binding(mv, _tools_mode);
    _hardness_field.enabled = b.valid();
    if (b.valid()) {
      double hard_min, hard_max, soft_min, soft_max;
      if (prop_range_now(b, &hard_min, &hard_max, &soft_min, &soft_max) &&
          (_hardness_field.hardMin != hard_min || _hardness_field.hardMax != hard_max ||
           _hardness_field.softMin != soft_min || _hardness_field.softMax != soft_max))
      {
        _hardness_field.hardMin = hard_min;
        _hardness_field.hardMax = hard_max;
        _hardness_field.softMin = soft_min;
        _hardness_field.softMax = soft_max;
      }
      const double value = get_number(b, -1);
      if (_hardness_field.value != value) {
        _hardness_field.value = value;
      }
    }
  }
  if (own.symmetry) {
    /* The butterfly lit while the mesh mirrors in any axis, read at each refresh, so a change
     * from anywhere (the popover, a script, undo) shows. */
    NSMutableArray<NSString *> *axes = [NSMutableArray array];
    for (int i = 0; i < 3; i++) {
      const Binding b = bind_path(mv, Root::ObjectData, k_symmetry_paths[i]);
      if (b.valid() && get_bool(b, -1)) {
        [axes addObject:@[ @"X", @"Y", @"Z" ][i]];
      }
    }
    const BOOL any = axes.count > 0;
    [_symmetry_more sk_refreshed];
    /* (Not while a tap's own value is on its way to the mesh: the button shows that value.) */
    if (!_symmetry_more.sk_settling || _symmetry_more.value == any) {
      if (_symmetry_more.value != any) {
        _symmetry_more.value = any;
      }
      _symmetry_more.sk_axes = any ? [axes componentsJoinedByString:@", "] : nil;
    }
  }
  if (own.subdivision) {
    [self sk_refreshSubdivisionWithContext:C];
  }
}

/** Values from Blender: the bound controls, the mode, workspace and file name. */
- (void)refreshWithContext:(bContext *)C
{
  const MainView mv = main_view(C);
  /* (editors, 12-06) The puck shown or hidden by the person's choice: Preferences > the Gizmos
   * popover's "Puck" (`show_touch_puck`), kept with the preferences. */
  _puck.userHidden = (U.interface_style.flag & USER_INTERFACE_STYLE_HIDE_PUCK) != 0;
  if (_puck.userHidden && show_input_on() && GCController.controllers.count > 0) {
    /* -=S=- (usd, 12-25, rule 50) Show Input: a controller's input is seen on the puck. */
    _puck.userHidden = NO;
  }
  /* -=S=- (editors, 12-23, rule 25) Its style: Controller or Slim, at once, where it is. */
  touch_puck_accessory_sync();
  /* -=S=- (editors, 12-23, 1.06 M8) Tooltips under a resting pointer: Blender's own choice
   * (Preferences > Interface > User Tooltips). */
  SKTooltip.enabled = (U.flag & USER_TOOLTIPS) != 0;
  /* -=S=- (12-08) The Undo and Redo arrows shown or hidden by the person's choice, beside the
   * Puck's (`show_touch_undo_redo`): hidden, the column runs to the window's bottom (above a
   * drawer, the gap above it; #sk_toolsReachBottom) and the puck's dot rests right of it at their
   * height; the taps still undo and redo. */
  {
    const bool undo_hidden = (U.interface_style.flag & USER_INTERFACE_STYLE_HIDE_UNDO_REDO) != 0;
    if (_undo_glass && _undo_glass.hidden != undo_hidden) {
      _undo_glass.hidden = undo_hidden;
      if (_puck && _puck.collapsed && ![self sk_puckPlacedByPerson]) {
        _puck_home_follows = YES; /* (Its home moves with the arrows' place, unless it's theirs.) */
      }
      /* (-=S=- 12-09: the column's foot too: to the bottom with them hidden, live both ways.) */
      [self sk_refreshDrawerRoom];
      [_view setNeedsLayout]; /* (The redo capsule's leading edge, beside them or not.) */
    }
  }
  for (const BoundControl &bc : _bound) {
    UIControl *control = bc.control;
    if (control == nil) {
      continue;
    }
    const Binding b = bind_path(mv, bc.root, bc.path.c_str());
    control.enabled = b.valid();
    if (!b.valid()) {
      continue;
    }
    if (bc.is_bool) {
      SKToggleButton *t = (SKToggleButton *)control;
      bool value = get_bool(b, -1);
      std::string on_icon;
      /* Icons that follow the state, as Blender's header draws them: a property's "on" icon
       * (SNAP_OFF / SNAP_ON); Proportional Editing's by its options. */
      const int icon = RNA_property_ui_icon(b.prop);
      if (icon && (RNA_property_flag(b.prop) & PROP_ICONS_CONSECUTIVE)) {
        on_icon = icon_name(icon + 1);
      }
      if (bc.path == "use_proportional_edit") {
        const Binding connected = bind_path(mv, Root::ToolSettings, "use_proportional_connected");
        const Binding projected = bind_path(mv, Root::ToolSettings, "use_proportional_projected");
        on_icon = (connected.valid() && get_bool(connected, -1)) ? "PROP_CON" :
                  (projected.valid() && get_bool(projected, -1)) ? "PROP_PROJECTED" :
                                                                   "PROP_ON";
      }
      if (bc.path == "shading.show_xray") {
        /* Pressed by the X-ray `view3d.toggle_xray` toggles now (Blender's `draw_depressed`). */
        Object *ob = main_active_object(C);
        const bool pose = ob && (ob->mode == OB_MODE_POSE ||
                                 (ob->mode == OB_MODE_WEIGHT_PAINT &&
                                  BKE_object_pose_armature_get(ob) != nullptr));
        const char *path = pose ? "overlay.show_xray_bone" :
                           (mv.v3d && mv.v3d->shading.type == OB_WIRE) ?
                                  "shading.show_xray_wireframe" :
                                  "shading.show_xray";
        const Binding x = bind_path(mv, Root::View3D, path);
        value = x.valid() && get_bool(x, -1);
      }
      if (t.value != value) {
        t.value = value;
      }
      NSString *on = on_icon.empty() ? nil : ns(on_icon);
      if (!(t.onIcon == on || [t.onIcon isEqualToString:on])) {
        t.onIcon = on;
      }
    }
    else {
      const PropInfo info = prop_info(C, b);
      const int current = get_enum(b);
      for (const EnumItemInfo &it : info.items) {
        if (!it.separator && it.value == current) {
          SKButton *button = (SKButton *)control;
          /* -=S=- (12-05, the user: "maybe change the icon to something more appropriate"):
           * Viewport Shading shows its type as an SF Symbol that reads as it (Blender's solid
           * shading icon is a plain white disc): Wireframe an outlined cube, Solid a filled one,
           * Material Preview a shaded sphere, Rendered the sun (the scene's own lights). Its
           * menu keeps Blender's icons. */
          NSString *symbol = nil;
          if (bc.path == "shading.type") {
            symbol = it.identifier == "WIREFRAME" ? @"cube" :
                     it.identifier == "SOLID"     ? @"cube.fill" :
                     it.identifier == "MATERIAL"  ? @"circle.lefthalf.filled" :
                     it.identifier == "RENDERED"  ? @"sun.max.fill" :
                                                    nil;
          }
          NSString *icon = symbol ? nil : (it.icon.empty() ? nil : ns(it.icon));
          if (!(button.icon == icon || [button.icon isEqualToString:icon])) {
            button.icon = icon;
          }
          if (!(button.symbol == symbol || [button.symbol isEqualToString:symbol])) {
            button.symbol = symbol;
          }
          button.accessibilityValue = ns(it.name);
        }
      }
    }
  }
  [self sk_refreshDockWithContext:C window:mv.win];
  [self sk_refreshSidebarWithContext:C window:mv.win];
  if (mv.win) {
    if (WorkSpace *ws = WM_window_get_active_workspace(mv.win)) {
      frame_drawer_workspace(ws->id.name + 2); /* Its own drawer state, for the session. */
    }
  }
  if (![self sk_drawerRoomUnchanged]) {
    [self sk_refreshDrawerRoom];
  }
  /* -=S=- (editors, 12-18) The dot clear of the native controls as they stand now (a workspace
   * switched moves the tool column without a change of the drawer's room). */
  [self sk_keepDotClear];
  [self sk_refreshShelfWithContext:C];
  [self sk_publishChrome];
  if (mv.win) {
    if (WorkSpace *ws = WM_window_get_active_workspace(mv.win)) {
      _workspaceButton.title = ns(ws->id.name + 2);
    }
  }
  const char *path = BKE_main_blendfile_path(CTX_data_main(C));
  std::string name = (path && path[0]) ? std::string(BLI_path_basename(path)) : "Untitled";
  wmWindowManager *wm = CTX_wm_manager(C);
  if (wm && !wm->file_saved) {
    name += " •";
  }
  _fileLabel.text = ns(name);
  /* (The mode, as set anywhere: the Preferences row, a script.) */
  if (_workModeButton && work_with_fingers() != _workModeFingers) {
    [self sk_showWorkMode:work_with_fingers()];
  }
  /* The active tool, highlighted; the column shows Object mode's tools there only. */
  std::string active_tool;
  if (bToolRef *tref = tool_view_ref(C)) { /* -=S=- (editors, 12-11) The tool view's. */
    active_tool = tref->idname;
  }
  Object *active_ob = main_active_object(C);
  const bool object_mode = !active_ob || active_ob->mode == OB_MODE_OBJECT;
  /* The redo capsule, while Blender would show its panel; named by the operator. */
  std::string redo_name;
  const bool redo = redo_panel_wanted(C, &redo_name);
  if (_redo_button.hidden != !redo) {
    _redo_button.hidden = !redo;
  }
  if (redo && redo_name != _redo_name) {
    _redo_name = redo_name;
    _redo_button.title = ns(redo_name);
  }
  /* Another editor full screen (the Editors list): the 3D view's own controls step out. */
  const bool view3d = mv.v3d != nullptr;
  for (UIView *g in _view3d_groups) {
    const bool hide = !view3d || _status_shown;
    if (g.hidden != hide) {
      g.hidden = hide;
    }
  }
  /* Another main editor with a described header: its groups, and Blender's header goes. */
  const bool editor_header = !view3d && mv.area && !frame_area_system_view(mv.area) &&
                             [_editor_header refreshWithContext:C window:mv.win area:mv.area];
  if (editor_header != _editor_header_shown) {
    _editor_header_shown = editor_header;
    if (!editor_header) {
      [_editor_header endTyping]; /* -=S=- (interface, 12-24, A79) */
    }
    frame_main_header_native_set(editor_header);
  }
  if (_editor_header_scroll.hidden != (!editor_header || _status_shown)) {
    _editor_header_scroll.hidden = !editor_header || _status_shown;
    _editor_header.trailing.hidden = !editor_header || _status_shown;
  }
  [self sk_refreshDrawerHeaderWithContext:C main:mv];
  /* Blender's own header, tool settings and toolbar never show by themselves in Classic Touch:
   * the native column and groups stand in for them in every mode. */
  frame_view3d_object_mode_set(true);
  (void)object_mode;
  [self sk_refreshDrawerWithContext:C];
  const std::string tools_mode_was = _tools_mode;
  const bool tools_read_was = _tools_read;
  [self sk_rebuildToolsWithContext:C activeTool:active_tool];
  /* -=S=- (editors, 12-11) And for an Image Editor as the main editor (its tools). */
  _tools_glass.hidden = !(view3d || tool_view_area(C) != nullptr) || _tool_buttons.count == 0;
  _tools_merge.hidden = _tools_glass.hidden; /* (editors, 12-05: with its Tools button.) */
  if (_tools_mode != tools_mode_was || _tools_read != tools_read_was) {
    /* (editors, 12-05) The new mode's column cut at its room in this same pass: the cut above
     * (#sk_refreshDrawerRoom) measured the old mode's tools, so until the next refresh the new
     * column was laid out whole, its half row a whole row, Undo lower. A tap in that moment
     * landed on the edge the cut then made (12-05: Bevel missed). */
    [self sk_placeUndo];
    [self sk_snapToolColumn];
  }
  [self sk_refreshModeGroupsWithContext:C];
  {
    /* The mode's own icon (the main window's active object; Object with none). */
    Object *ob = main_active_object(C);
    NSString *icon = ns(mode_icon(ob ? int(ob->mode) : int(OB_MODE_OBJECT)));
    if (![_modeButton.icon isEqualToString:icon]) {
      _modeButton.icon = icon;
    }
  }
}


/** Development: the free room the native views leave for a main editor that isn't a 3D view
 * (points, the host view's coordinates): right of the tool column and undo group, left of the
 * right column, the tab rail and the open dock, under the top row and its groups. Taken from the
 * views by name, not by the side of the window they are on (the drawer's handle, mid window, was
 * taken for the right column and the editor ended there). */
/** The asset shelf in the drawer's slot: SHARiT's own view where the frame keeps the
 * slot for it (the window's width, on the status bar), under every other native view (the
 * divider rides its top edge, the puck keeps above it). */
/** The tool column's brushes: Blender's asset shelf popover, which the popups hook shows as the
 * native shelf grid in the kit's popover beside the button (on Blender's own shelf for the
 * popup: its catalog and search its own, the drawer's left alone); a tap on a brush makes it
 * active through the shelf type's operator and closes the popover, as Blender's does. */
- (void)sk_openBrushes:(UIView *)source shelf:(const std::string &)name
{
  /* (Anchored to the tool column's whole width at the button's height, so the column stays in
   * view: the column's view, else the button.) */
  UIView *column = source;
  while (column.superview && column.superview != _view) {
    column = column.superview;
  }
  popups_anchor_next(column.superview == _view ? column : source);
  /* -=S=- (editors, 12-11) In the tool view: the Image Editor's brush shelf is its own. */
  queue_operator("WM_OT_call_asset_shelf_popover", {{"name", quoted(name)}}, true, true);
}

- (void)sk_refreshShelfWithContext:(bContext *)C
{
  if (!frame_shelf_shown()) {
    if (_shelf_view && !_shelf_view.hidden) {
      _shelf_view.hidden = YES;
    }
    return;
  }
  if (_shelf_view == nil) {
    _shelf_view = [[SHAssetShelfView alloc] initWithFrame:CGRectZero];
    [_view insertSubview:_shelf_view atIndex:0];
  }
  const CGSize size = _view.bounds.size;
  const CGFloat top = CGFloat(frame_drawer_top_pt()), base = CGFloat(frame_drawer_base_pt());
  const CGRect frame = CGRectMake(0.0, size.height - top, size.width, MAX(0.0, top - base));
  if (!CGRectEqualToRect(_shelf_view.frame, frame)) {
    _shelf_view.frame = frame;
  }
  _shelf_view.hidden = NO;
  [_shelf_view refreshWithContext:C];
}

- (SHAssetShelfView *)shelfView
{
  return (_shelf_view && !_shelf_view.hidden) ? _shelf_view : nil;
}

- (SHEditorHeader *)editorHeader
{
  return _editor_header_shown ? _editor_header : nil;
}

- (UIView *)drawerDivider
{
  return _drawer_handle;
}

- (CGRect)sk_freeRoomForCheck
{
  [_view layoutIfNeeded];
  const CGFloat w = _view.bounds.size.width;
  const CGFloat band = _view.safeAreaInsets.top + k_top_row + k_group + 30.0;
  CGFloat top = 0.0, left = 0.0, right = w;
  for (UIView *sub in _view.subviews) {
    if (sub.hidden || sub.alpha < 0.01 || sub == _puck || sub == _drawer_handle ||
        [sub isKindOfClass:SHEdgeGlow.class] ||
        sub == _shelf_view || sub == _scene_rail || sub == _tab_rail || CGRectIsEmpty(sub.frame))
    {
      continue;
    }
    if (CGRectGetMaxY(sub.frame) <= band) {
      top = MAX(top, CGRectGetMaxY(sub.frame));
    }
  }
  for (UIView *v in @[ _tools_glass ?: [NSNull null], _undo_glass ?: [NSNull null] ]) {
    if ([v isKindOfClass:UIView.class] && !v.hidden && v.alpha >= 0.01 &&
        CGRectGetMaxY(v.frame) > band)
    {
      left = MAX(left, CGRectGetMaxX(v.frame));
    }
  }
  for (UIView *v in @[ _right_column ?: [NSNull null], _tab_rail ?: [NSNull null] ]) {
    if ([v isKindOfClass:UIView.class] && !v.hidden && v.alpha >= 0.01) {
      right = MIN(right, CGRectGetMinX(v.frame));
    }
  }
  return CGRectMake(left, top, right - left, _view.bounds.size.height - top);
}

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name Life cycle: shown with the frame
 * \{ */

SHTouchLayout *blender::ed::sharit::touch_layout_private::g_layout = nil;

/** -=S=- (interface, 12-25, A92) The last key was pressed with the pointer over the N Panel or the
 * Add-ons pane. */
static bool g_key_over_sidebar = false;

/** A key goes to the editor under the pointer, as on a desktop. Over a native pane (the Outliner,
 * Properties) Blender did not hear of the pointer, and the key ran in the editor it was over
 * before: X over the Outliner deleted in the 3D view. Blender's cursor goes where the pointer is
 * just before the key; it is not told of the moves themselves, so nothing of its hidden regions
 * lights up under them. The place is GHOST's (#GHOST_iosPointerPlace): what lies there now
 * counts, also when a pane or a menu opened or closed under a resting pointer; none after a
 * finger's or the Pencil's touch. */
static void key_under_pointer()
{
  float x = 0.0f, y = 0.0f;
  const int place = GHOST_iosPointerPlace(&x, &y);
  g_key_over_sidebar = place != 0 && [g_layout sk_sidebarAtScreen:CGPointMake(x, y)];
  if (place == 2 && popups_native_count() == 0) { /* (An open menu has its own pointer.) */
    GHOST_iosPointerAtScreen(x, y, 0);
  }
}

/** On a desktop the sidebar is a region of its own: of the editor's keys only the ones of its
 * "... Generic" keymap (N, Ctrl Space...) run there, not X or G. Over a native sidebar pane there
 * is only the editor's main region to give the key to. */
bool blender::ed::sharit::key_not_for_sidebar(const wmEvent *event,
                                              const ARegion *region,
                                              const char *keymap)
{
  if (!g_key_over_sidebar || region == nullptr || region->regiontype != RGN_TYPE_WINDOW ||
      !ISKEYBOARD(event->type) || STREQ(keymap, "Clip"))
  {
    return false;
  }
  const size_t len = strlen(keymap);
  if (len >= 7 && STREQ(keymap + len - 7, "Generic")) {
    return false;
  }
  return [g_layout sk_sidebarAtBlender:event->xy];
}


namespace blender::ed::sharit {


/** Closes Blender's popups (the splash) through its own path, each in its window's context
 * (freeing a popup updates the window's status bar, which needs the window). */
void touch_layout_private::close_blender_popups(bContext *C)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  if (wm == nullptr) {
    return;
  }
  for (wmWindow &win : wm->windows) {
    const door::Scope in_window(C, door::Where::given(&win, nullptr, nullptr));
    ui::popup_handlers_remove_all(C, &win.runtime->modalhandlers);
  }
  /* The splash's native stand-in goes with them. */
  welcome_dismiss();
}

/** Development: `Documents/sharit_screenshot_request` draws Blender's window and SHARiT's native
 * views into `Documents/run/sharit_screenshot.png` (to check the layout without a person). */
/** Development (`Documents/sharit_key_request`, for any check): text with named keys
 * in braces ("Vector Math{RETURN}"), given to Blender as a keyboard gives it (`GHOST_iosDevKey`):
 * one step every 0.3 s, so Blender handles each (a search's list follows the typed text before
 * Return picks from it). The file is removed when read; the steps done, `run/sharit_key.txt`
 * gets "done <request>" (or "unknown key <name>"). */
static void key_request_if_asked()
{
  static std::vector<std::pair<bool, std::string>> steps; /* (is a key, text or key name) */
  static std::string request_text;
  static double next_at = 0.0;
  const double now = CACurrentMediaTime();
  if (steps.empty()) {
    static double last_look = 0.0;
    if (now - last_look < 0.4) {
      return;
    }
    last_look = now;
    const std::string path = documents_dir() + "/sharit_key_request";
    NSString *ns_path = [NSString stringWithUTF8String:path.c_str()];
    if (![NSFileManager.defaultManager fileExistsAtPath:ns_path]) {
      return;
    }
    NSString *text = [NSString stringWithContentsOfFile:ns_path
                                               encoding:NSUTF8StringEncoding
                                                  error:nil];
    [NSFileManager.defaultManager removeItemAtPath:ns_path error:nil];
    request_text = text.UTF8String ?: "";
    size_t at = 0;
    while (at < request_text.size()) {
      const size_t open = request_text.find('{', at);
      if (open != at) {
        steps.emplace_back(false, request_text.substr(at, open == std::string::npos ? std::string::npos : open - at));
      }
      if (open == std::string::npos) {
        break;
      }
      const size_t close = request_text.find('}', open);
      if (close == std::string::npos) {
        break;
      }
      steps.emplace_back(true, request_text.substr(open + 1, close - open - 1));
      at = close + 1;
    }
    next_at = now;
    if (steps.empty()) {
      return;
    }
  }
  if (now < next_at) {
    return;
  }
  const auto step = steps.front();
  steps.erase(steps.begin());
  std::string answer;
  if (!GHOST_iosDevKey(step.first ? nullptr : step.second.c_str(),
                       step.first ? step.second.c_str() : nullptr))
  {
    answer = "unknown key " + step.second;
    steps.clear();
  }
  next_at = now + 0.3;
  if (steps.empty()) {
    if (FILE *out = fopen((documents_dir() + "/run/sharit_key.txt").c_str(), "a")) {
      fprintf(out, "%s %s\n", answer.empty() ? "done" : answer.c_str(), request_text.c_str());
      fclose(out);
    }
  }
}

static void screenshot_if_asked()
{
  static double last = 0.0;
  const double now = CACurrentMediaTime();
  if (now - last < 1.0) {
    return;
  }
  last = now;
  NSString *docs = [NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES)
      firstObject];
  NSString *request = [docs stringByAppendingPathComponent:@"sharit_screenshot_request"];
  if (![NSFileManager.defaultManager fileExistsAtPath:request]) {
    return;
  }
  NSString *text = [NSString stringWithContentsOfFile:request encoding:NSUTF8StringEncoding error:nil];
  /* The bench's start state ("reset closed": Touch, the dock closed; "reset": another style):
   * as "closed" or "close" below, and the row of reports empty. An error waits there for a tap
   * (it must not go unread), and a test is not a person who read the test before's. */
  if ([text hasPrefix:@"reset"]) {
    const bool dock_closed = [text hasPrefix:@"reset closed"];
    [@"close" writeToFile:request atomically:YES encoding:NSUTF8StringEncoding error:nil];
    enqueue_edit(nullptr, [dock_closed](bContext *C) {
      if (dock_closed) {
        frame_dock_part_set(SPACE_OUTLINER, false);
        frame_dock_part_set(SPACE_PROPERTIES, false);
      }
      status_reset(C);
    });
    return;
  }
  /* The dock first (development: to look at each state), then close popups, then the picture:
   * "dock" or "both" (Outliner and Properties), "outliner", "properties", "closed". */
  for (NSString *state in @[ @"dock", @"both", @"outliner", @"properties", @"closed" ]) {
    if ([text hasPrefix:state]) {
      const bool outliner = [state isEqualToString:@"dock"] || [state isEqualToString:@"both"] ||
                            [state isEqualToString:@"outliner"];
      const bool properties = [state isEqualToString:@"dock"] || [state isEqualToString:@"both"] ||
                              [state isEqualToString:@"properties"];
      [@"close" writeToFile:request atomically:YES encoding:NSUTF8StringEncoding error:nil];
      enqueue_edit(nullptr, [outliner, properties](bContext *) {
        frame_dock_part_set(SPACE_OUTLINER, outliner);
        frame_dock_part_set(SPACE_PROPERTIES, properties);
      });
      return;
    }
  }
  if ([text hasPrefix:@"close"]) {
    /* First close Blender's own popups (the splash): the native views step aside while one is
     * open. The picture is taken on a later tick. */
    [@"1" writeToFile:request atomically:YES encoding:NSUTF8StringEncoding error:nil];
    enqueue_edit(nullptr, [](bContext *C) { close_blender_popups(C); });
    return;
  }
  [NSFileManager.defaultManager removeItemAtPath:request error:nil];
  write_screenshot([docs stringByAppendingPathComponent:@"run/sharit_screenshot.png"]);
}

void write_screenshot_png(const char *path)
{
  write_screenshot([NSString stringWithUTF8String:path]);
}

/** Blender's window and SHARiT's native views above it, as one picture at `path`. */
void touch_layout_private::write_screenshot(NSString *path)
{
  UIWindow *blender = blender_window();
  if (blender == nil) {
    return;
  }
  NSMutableArray<UIWindow *> *windows = [NSMutableArray arrayWithObject:blender];
  for (UIWindow *w in blender.windowScene.windows) {
    if (w != blender && !w.hidden && w.windowLevel >= blender.windowLevel) {
      [windows addObject:w];
    }
  }
  [windows sortUsingComparator:^NSComparisonResult(UIWindow *a, UIWindow *b) {
    return a.windowLevel < b.windowLevel ? NSOrderedAscending : NSOrderedDescending;
  }];
  UIGraphicsImageRenderer *renderer = [[UIGraphicsImageRenderer alloc] initWithBounds:blender.bounds];
  UIImage *image = [renderer imageWithActions:^(UIGraphicsImageRendererContext *) {
    for (UIWindow *w in windows) {
      /* A system alert's window (the Recover dialog's) draws only after its updates. */
      /* (Show Input's window, which takes no touch, as it is on the screen: with its fades.) */
      [w drawViewHierarchyInRect:w.frame
              afterScreenUpdates:w.windowLevel >= UIWindowLevelAlert && w.userInteractionEnabled];
    }
  }];
  [UIImagePNGRepresentation(image) writeToFile:path atomically:YES];
  trace("screenshot written (%d windows)", int(windows.count));
}

/* -------------------------------------------------------------------- */
/** \name Overlap check (development: `Documents/touch_overlap_check_request`)
 *
 * The user: "There shouldn't be any UI elements overlapping each other." For each dock state
 * (closed, Outliner only, Properties only, both) every native control's frame is compared with
 * Blender's UI in the main window: every shown region (the dock's editors, the status bar, a
 * redo panel...), and in the 3D view itself the navigation gizmo, its buttons and the view text
 * (the view's own picture runs under the native controls by design). Any intersection fails.
 * A picture of each state goes to `Documents/run/touch_overlap_<state>.png`.
 *
 * Here: the native controls' and Blender's rectangles, which the other native views read too
 * (#touch_layout_native_rects). The check itself is in `sharit_touch_layout_check.mm`.
 * \{ */


/** The frame the puck last rested in (#frames_tick; null until it has been seen): a finger
 * moving or resizing it changes its frame many times a second. */
static CGRect g_puck_rest = CGRectNull;

/** SHARiT's native controls over the main window, in window pixels. `rest`: for the other
 * native views (#touch_layout_native_rects): plain names, and the puck where it rests; else
 * for this file's checks: each name with the view's frame in points, the puck where it is. */
std::vector<NamedRect> touch_layout_private::native_rects(wmWindow *win, const bool rest)
{
  std::vector<NamedRect> out;
  UIWindow *uiwin = blender_window();
  if (g_layout == nil || uiwin == nil || win == nullptr) {
    return out;
  }
  const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / MAX(uiwin.bounds.size.width, 1.0);
  const int win_h = WM_window_native_pixel_y(win);
  for (UIView *sub in g_layout.view.subviews) {
    if (sub.hidden || sub.alpha < 0.01 || CGRectIsEmpty(sub.frame) ||
        sub == g_layout.drawerDivider || [sub isKindOfClass:SHEdgeGlow.class])
    {
      continue; /* (The divider is a hairline on the drawer's edge taking no touches.) */
    }
    CGRect f = sub.frame;
    const bool is_puck = [sub isKindOfClass:[SKPuck class]];
    if (rest && is_puck && !CGRectIsNull(g_puck_rest)) {
      f = g_puck_rest;
    }
    rcti r;
    BLI_rcti_init(&r, int(CGRectGetMinX(f) * s), int(CGRectGetMaxX(f) * s) - 1,
                  win_h - int(CGRectGetMaxY(f) * s), win_h - int(CGRectGetMinY(f) * s) - 1);
    NSString *label = sub.accessibilityLabel ?: NSStringFromClass([sub class]);
    if (is_puck) {
      label = @"puck";
    }
    else if (sub.subviews.count && sub.accessibilityLabel == nil) {
      /* A glass group: name it by its first labelled control. */
      for (UIView *v in sub.subviews) {
        if (v.accessibilityLabel) {
          label = [NSString stringWithFormat:@"%@ (group)", v.accessibilityLabel];
          break;
        }
      }
    }
    if (rest) {
      out.push_back({label.UTF8String ?: "", r});
      continue;
    }
    char buf[96];
    snprintf(buf, sizeof(buf), "native %s %d,%d %dx%d", label.UTF8String, int(CGRectGetMinX(f)),
             int(CGRectGetMinY(f)), int(f.size.width), int(f.size.height));
    out.push_back({buf, r});
  }
  return out;
}

static int g_frames_notices = 0;

/** Ten times a second at most: where the puck rests is noted (its frame unchanged for 0.3 s),
 * and when the showing views' names or resting frames differ from the last look, the other
 * native views are told (`SHTouchLayoutFramesChanged`, see #touch_layout_native_rects). */
static void frames_tick(wmWindow *win)
{
  static CFTimeInterval last_look = 0.0, puck_seen_at = 0.0;
  static CGRect puck_seen = CGRectNull;
  static std::string last_frames;
  const CFTimeInterval now = CACurrentMediaTime();
  if (now - last_look < 0.1) {
    return;
  }
  last_look = now;
  if (g_layout != nil) {
    for (UIView *sub in g_layout.view.subviews) {
      if (![sub isKindOfClass:[SKPuck class]]) {
        continue;
      }
      const CGRect f = sub.frame;
      if (!CGRectEqualToRect(f, puck_seen)) {
        puck_seen = f;
        puck_seen_at = now;
        if (CGRectIsNull(g_puck_rest)) {
          g_puck_rest = f;
        }
      }
      else if (now - puck_seen_at >= 0.3) {
        g_puck_rest = f;
      }
    }
  }
  std::string frames;
  for (const NamedRect &r : native_rects(win, true)) {
    char buf[64];
    snprintf(buf, sizeof(buf), " %d,%d,%d,%d;", r.rect.xmin, r.rect.ymin, r.rect.xmax, r.rect.ymax);
    frames += r.name + buf;
  }
  if (frames == last_frames) {
    return;
  }
  last_frames = frames;
  g_frames_notices++;
  /* (Observers do UIKit work: outside Blender's own tick.) */
  dispatch_async(dispatch_get_main_queue(), ^{
    [NSNotificationCenter.defaultCenter postNotificationName:@"SHTouchLayoutFramesChanged"
                                                      object:nil];
  });
}

/** Blender's UI in the main window (see above), in window pixels. */
std::vector<NamedRect> touch_layout_private::blender_rects(wmWindow *win)
{
  std::vector<NamedRect> out;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (screen == nullptr) {
    return out;
  }
  ScrArea *main = frame_main_area(screen);
  ED_screen_areas_iter (win, screen, area) {
    if (frame_area_hidden(area)) {
      continue;
    }
    for (ARegion &region : area->regionbase) {
      if ((region.flag & RGN_FLAG_HIDDEN) || frame_region_hidden(area, &region) ||
          BLI_rcti_is_empty(&region.winrct) || region.winx <= 1 || region.winy <= 1)
      {
        continue;
      }
      char buf[96];
      if (area == main && region.regiontype == RGN_TYPE_WINDOW) {
        /* The navigation gizmo and its buttons. */
        if (region.runtime->gizmo_map) {
          if (wmGizmoGroup *group = WM_gizmomap_group_find(region.runtime->gizmo_map,
                                                           "VIEW3D_GGT_navigate"))
          {
            for (wmGizmo &gz : group->gizmos) {
              if (gz.flag & WM_GIZMO_HIDDEN) {
                continue;
              }
              const float radius = std::max(gz.scale_final, gz.scale_basis * UI_SCALE_FAC) *
                                   1.1f;
              const int cx = region.winrct.xmin + int(gz.matrix_basis[3][0]);
              const int cy = region.winrct.ymin + int(gz.matrix_basis[3][1]);
              rcti r;
              BLI_rcti_init(&r, cx - int(radius), cx + int(radius), cy - int(radius),
                            cy + int(radius));
              snprintf(buf, sizeof(buf), "3D view gizmo %s", gz.type ? gz.type->idname : "?");
              out.push_back({buf, r});
            }
          }
        }
        /* The view text (User Perspective, the collection and object), top left: Blender's,
         * unless the native readouts show it (`sharit_view_text.mm`, a native view then). */
        if (view_text_native()) {
          continue;
        }
        const rcti *vis = ED_region_visible_rect(&region);
        rcti text;
        /* Blender draws it a little inside the visible rectangle (`view3d_draw` info text:
         * half a widget unit in, a little down). */
        BLI_rcti_init(&text, vis->xmin + int(0.4f * U.widget_unit),
                      vis->xmin + int(14.0f * U.widget_unit),
                      vis->ymax - int(3.0f * U.widget_unit), vis->ymax - int(0.3f * U.widget_unit));
        BLI_rcti_translate(&text, region.winrct.xmin, region.winrct.ymin);
        out.push_back({"3D view text", text});
        continue;
      }
      snprintf(buf, sizeof(buf), "Blender region (editor %d, region %d)", int(area->spacetype),
               int(region.regiontype));
      out.push_back({buf, region.winrct});
    }
  }
  return out;
}

/** \} */



/* -------------------------------------------------------------------- */
/** \name Anchor check (development: `Documents/touch_anchor_check_request`)
 *
 * Every native control that opens one of Blender's own popups, as far as it shows in the mode:
 * after a touch in the far corner of the screen the control is tapped; the popup must open on
 * screen beside the control (not at the corner), the control must still show, a tap inside the
 * popup must leave it open and a tap outside must close it. Lines go to
 * `run/touch_anchor_check.txt`, ending in "[anchor] done <tag>".
 *
 * Here: the events and the probes the bench's other checks call too. The check itself is in
 * `sharit_touch_layout_check.mm`.
 * \{ */

/** An event in the main window at `xy` (window pixels), as GHOST adds one. */
void touch_layout_private::overlap_event(
    wmWindow *win, const int type, const int val, const int xy[2], const int touch)
{
  WM_ios_touch_note_event(uchar(touch));
  WM_ios_script_driven_mark();
  wmEvent event = *win->runtime->eventstate;
  event.type = wmEventType(type);
  event.val = val;
  event.flag = eWM_EventFlag(0);
  event.tablet.ios_touch = uchar(touch);
  for (int k = 0; k < 2; k++) {
    event.prev_xy[k] = win->runtime->eventstate->xy[k];
    event.xy[k] = xy[k];
  }
  WM_event_add(win, &event);
  win->runtime->eventstate->xy[0] = xy[0];
  win->runtime->eventstate->xy[1] = xy[1];
}

void touch_layout_private::anchor_tap(wmWindow *win, const int xy[2])
{
  overlap_event(win, MOUSEMOVE, KM_NOTHING, xy, WM_IOS_TOUCH_FINGER | WM_IOS_TOUCH_CONTACT);
  WM_ios_touch_note_button(WM_IOS_TOUCH_FINGER, true);
  overlap_event(win, LEFTMOUSE, KM_PRESS, xy, WM_IOS_TOUCH_FINGER);
  WM_ios_touch_note_button(WM_IOS_TOUCH_FINGER, false);
  overlap_event(win, LEFTMOUSE, KM_RELEASE, xy, WM_IOS_TOUCH_FINGER);
}

bool touch_quick_menu_open()
{
  if (g_layout == nil) {
    return false;
  }
  dispatch_async(dispatch_get_main_queue(), ^{
    SHTouchLayout *layout = g_layout;
    if (layout == nil) {
      return;
    }
    [layout sk_openQuickMenu];
  });
  return true;
}

/* (editors, 12-07) Where the controller's pie was asked to open (the pie may stand elsewhere to
 * stay on screen: #touch_quick_pie_point measures the pie itself). */
static CGPoint g_quick_pie_at = CGPointZero;

void touch_pad_mirror(const bool connected,
                      const uint32_t buttons,
                      const float left_x,
                      const float left_y,
                      const float left_trigger)
{
  SKPuck *puck = g_touch_pad_puck;
  if (puck == nil) {
    return;
  }
  /* Only while the puck shows expanded: minimized or off, nothing lights (nor shows). */
  const bool show = connected && touch_puck_open(puck); /* (The Slim puck's keys too, rule 25.) */
  NSUInteger keys = 0;
  if (show) {
    /* The D-pad's places are the puck's keys (#gamepad_tick): up Shift, right Ctrl, down Alt,
     * left the Quick Menu. */
    if (buttons & GHOST_kGamepadButtonUp) {
      keys |= NSUInteger(1) << SKPuckKeyShift;
    }
    if (buttons & GHOST_kGamepadButtonRight) {
      keys |= NSUInteger(1) << SKPuckKeyCtrl;
    }
    if (buttons & GHOST_kGamepadButtonDown) {
      keys |= NSUInteger(1) << SKPuckKeyAlt;
    }
    if (buttons & GHOST_kGamepadButtonLeft) {
      keys |= NSUInteger(1) << SKPuckKeyQuickMenu;
    }
  }
  puck.padKeys = keys;
  if (SKPuckControls *pad = [puck.accessoryView isKindOfClass:SKPuckControls.class] ?
                                (SKPuckControls *)puck.accessoryView :
                                nil)
  {
    [pad mirrorStick:show ? CGPointMake(left_x, left_y) : CGPointZero
                  l1:show && (buttons & GHOST_kGamepadButtonLeftShoulder) != 0
                  l2:show && left_trigger > 0.5f
               click:show && (buttons & GHOST_kGamepadButtonLeftStick) != 0];
  }
}

void touch_transform_mirror(const bool running,
                            const int axis,
                            const int /*axes*/,
                            const char *orientation,
                            const bool /*snap_invert*/,
                            const bool /*snap_active*/,
                            const bool is_2d,
                            const float colors[3][3])
{
  /* -=S=- (editors, 12-23, rule 25) The controller kept by the layout: the Slim puck has it off
   * but for this. */
  SKPuckControls *pad = g_touch_pad_controls;
  if (pad == nil || (!running && !pad.axisPuckShown)) {
    return;
  }
  NSMutableArray<UIColor *> *cols = [NSMutableArray arrayWithCapacity:3];
  for (int i = 0; i < 3; i++) {
    [cols addObject:[UIColor colorWithRed:colors[i][0] green:colors[i][1] blue:colors[i][2] alpha:1.0]];
  }
  [pad showAxisPuck:running
         lockedAxis:axis
        orientation:(orientation && orientation[0]) ? @(orientation) : nil
                noZ:is_2d
             colors:cols];
  touch_puck_accessory_sync(); /* (The Slim puck: on while it runs, off when it ends.) */
}

bool touch_quick_pie_open()
{
  if (g_layout == nil) {
    return false;
  }
  dispatch_async(dispatch_get_main_queue(), ^{
    if (SHTouchLayout *layout = g_layout) {
      g_quick_pie_at = [layout sk_openQuickPie];
    }
  });
  return true;
}

void touch_quick_pie_point(const float x, const float y, const bool ended)
{
  dispatch_async(dispatch_get_main_queue(), ^{
    /* From the pie's own middle (it may stand elsewhere than asked, to stay on screen), a full
     * push reaching its ring of entries (they stand on an ellipse about 0.34 of its width out to
     * the sides and 0.38 of its height up and down). */
    CGPoint at = g_quick_pie_at;
    CGSize reach = CGSizeMake(210.0, 150.0);
    double r[4];
    if (popups_pie_frame(r)) {
      at = CGPointMake(r[0] + r[2] * 0.5, r[1] + r[3] * 0.5);
      reach = CGSizeMake(r[2] * 0.34, r[3] * 0.38);
    }
    popups_pie_touch(at.x + x * reach.width, at.y - y * reach.height, ended);
  });
}

void touch_quick_pie_cancel(bContext *C)
{
  popups_close_blender(C);
}

void touch_layout_raise()
{
  /* Glass shows what is behind it, bent at its edges: with the layout's views (the tab strip over
   * Properties) under a panel host in the view order, a faint second strip showed inside the
   * Outliner's lower edge. The hosts are attached after the layout, so it is raised again. */
  UIView *view = g_layout.view;
  if (view.superview != nil && view.superview.subviews.lastObject != view) {
    [view.superview bringSubviewToFront:view];
  }
}

int drawer_overlaps(bContext *C, std::string *r_list)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  rcti drawer;
  if (screen == nullptr || frame_drawer_area(screen, &drawer) == nullptr ||
      BLI_rcti_size_y(&drawer) <= 8)
  {
    return 0;
  }
  rcti inner = drawer;
  BLI_rcti_pad(&inner, -2, -2);
  std::vector<NamedRect> over = native_rects(win);
  for (const int spacetype : {int(SPACE_OUTLINER), int(SPACE_PROPERTIES)}) {
    rcti rect;
    if (frame_dock_part_open(spacetype) && frame_dock_area(spacetype, &rect) &&
        BLI_rcti_size_x(&rect) > 8)
    {
      over.push_back({spacetype == SPACE_OUTLINER ? "dock Outliner" : "dock Properties", rect});
    }
  }
  int count = 0;
  for (const NamedRect &native : over) {
    if (BLI_rcti_isect(&inner, &native.rect, nullptr)) {
      count++;
      if (r_list && r_list->size() < 400) {
        *r_list += " " + native.name + ";";
      }
    }
  }
  return count;
}

void workspace_switch(bContext *C, wmWindow *win, WorkSpace *ws)
{
  /* -=S=- (interface, 12-25) Not under a tool that is changing data: the switch may change the
   * mode and frees the editor the tool runs in. */
  if (door::tool_is_changing_data(C)) {
    trace("workspace: not switched: a tool is changing data");
    return;
  }
  /* With the window in the context: a switch closes the old screen's popups, and freeing one
   * writes the window's status bar (`popup_block_free` > `ED_workspace_status_text`), which
   * crashed with no window in the context (SHARiT's queued edits run without one; the
   * workspaces check met it with a popup left open). */
  const door::Where in_window = door::Where::given(win, nullptr, nullptr);
  if (CTX_wm_window(C) == win) {
    /* (The same window: its editor and region are not put back, the switch replaces them.) */
    door::enter(C, in_window);
    WM_window_set_active_workspace(C, win, ws);
    return;
  }
  const door::Scope scope(C, in_window);
  WM_window_set_active_workspace(C, win, ws);
}

void editors_list_bench_open()
{
  [touch_layout_private::g_layout sk_benchEditorsList];
}

bool drawer_tap_makes_one()
{
  /* (editors' rule in #touch_drawer_open: no drawer editor, and the asset shelf not picked for
   * the slot; an available shelf alone makes no drawer.) */
  bContext *C = main_context();
  if (C == nullptr) {
    return false;
  }
  const MainView mv = main_view(C);
  return mv.screen != nullptr && frame_drawer_area(mv.screen, nullptr) == nullptr &&
         !(frame_drawer_shelf() && main_shelf_available(mv));
}

void editors_list_pick(bContext *C, const std::string &id)
{
  editors_pick(C, id);
}

int editors_list_count(bContext *C, const std::string &prefix)
{
  const MainView mv = main_view(C);
  int n = 0;
  for (const FullScreenEntry &e : full_screen_entries(C, mv, other_editors(C))) {
    n += e.name.rfind(prefix, 0) == 0 ? 1 : 0;
  }
  return n;
}

bool editors_list_names_unique(bContext *C, std::string *r_text)
{
  const MainView mv = main_view(C);
  const std::vector<FullScreenEntry> entries = full_screen_entries(C, mv, other_editors(C));
  std::set<std::string> names;
  std::set<keys::Place> areas;
  bool unique = true;
  *r_text = "";
  for (const FullScreenEntry &e : entries) {
    unique = names.insert(e.name).second && unique;
    if (e.place.area_index >= 0) {
      unique = areas.insert(e.place).second && unique; /* Every editor once. */
    }
    *r_text += (r_text->empty() ? "" : ", ") + e.name;
  }
  return unique;
}

bool drawer_drag_probe(std::string *r_text)
{
  if (g_layout == nil) {
    *r_text = "no touch layout";
    return false;
  }
  BOOL ok = NO;
  NSString *text = [g_layout sk_drawerDragProbe:-60.0 ok:&ok];
  *r_text = text.UTF8String;
  return ok;
}

bool main_editor_fills_room(bContext *C, std::string *r_text)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *main = screen ? frame_main_area(screen) : nullptr;
  UIWindow *uiwin = blender_window();
  if (main == nullptr || g_layout == nil || uiwin == nil) {
    *r_text = "no main editor";
    return false;
  }
  if (main->spacetype == SPACE_VIEW3D) {
    *r_text = "a 3D view (the whole window)";
    return true;
  }
  const CGFloat s = CGFloat(WM_window_native_pixel_x(win)) / MAX(uiwin.bounds.size.width, 1.0);
  const int win_h = WM_window_native_pixel_y(win);
  const CGFloat h = CGFloat(win_h) / s;
  CGRect room = [g_layout sk_freeRoomForCheck];
  /* The open dock is the right edge while it shows. */
  for (const int spacetype : {int(SPACE_OUTLINER), int(SPACE_PROPERTIES)}) {
    rcti dock;
    if (frame_dock_part_open(spacetype) && frame_dock_area(spacetype, &dock) &&
        BLI_rcti_size_x(&dock) > 8)
    {
      room.size.width = MIN(CGRectGetMaxX(room), CGFloat(dock.xmin) / s) - room.origin.x;
    }
  }
  /* The bottom: the drawer's top while it shows (the editor ends above it, by the spacing or
   * the divider's touch zone), else the status bar's top. */
  const CGFloat drawer_top = CGFloat(frame_drawer_top_pt());
  const CGFloat base = CGFloat(frame_drawer_base_pt());
  const CGFloat x0 = CGFloat(main->totrct.xmin) / s, x1 = CGFloat(main->totrct.xmax + 1) / s;
  const CGFloat y0 = (CGFloat(win_h) - CGFloat(main->totrct.ymax + 1)) / s;
  const CGFloat y1 = (CGFloat(win_h) - CGFloat(main->totrct.ymin)) / s;
  constexpr CGFloat gap = 10.0, tol = 6.0;
  const bool lx = fabs(x0 - (CGRectGetMinX(room) + gap)) <= tol;
  const bool rx = fabs(x1 - (CGRectGetMaxX(room) - gap)) <= tol;
  const bool ty = fabs(y0 - CGRectGetMinY(room)) <= tol;
  const bool by = drawer_top > 0.0 ? fabs(y1 - (h - drawer_top)) <= 2.0 :
                                     fabs(y1 - (h - base)) <= tol;
  char buf[400];
  snprintf(buf, sizeof(buf),
           "editor %.0f..%.0f x %.0f..%.0f pt; free room %.0f..%.0f x %.0f..%.0f pt (%s)%s%s%s%s",
           x0, x1, y0, y1, CGRectGetMinX(room) + gap, CGRectGetMaxX(room) - gap,
           CGRectGetMinY(room), drawer_top > 0.0 ? h - drawer_top : h - base,
           drawer_top > 0.0 ? "above the drawer" : "to the status bar", lx ? "" : "; LEFT edge off",
           rx ? "" : "; RIGHT edge off", ty ? "" : "; TOP edge off", by ? "" : "; BOTTOM edge off");
  *r_text = buf;
  return lx && rx && ty && by;
}

int main_editor_overlaps(bContext *C, std::string *r_list)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *main = screen ? frame_main_area(screen) : nullptr;
  if (main == nullptr) {
    return 0;
  }
  /* What may not lie over Blender's own interface: the native controls and the dock's editors.
   * The puck is the user's to move and draws over everything by design: it counts against
   * nothing. */
  std::vector<NamedRect> over;
  for (const NamedRect &native : native_rects(win)) {
    if (native.name.find("native puck") == std::string::npos) {
      over.push_back(native);
    }
  }
  for (const int spacetype : {int(SPACE_OUTLINER), int(SPACE_PROPERTIES)}) {
    rcti rect;
    if (frame_dock_part_open(spacetype) && frame_dock_area(spacetype, &rect) &&
        BLI_rcti_size_x(&rect) > 8)
    {
      over.push_back({spacetype == SPACE_OUTLINER ? "dock Outliner" : "dock Properties", rect});
    }
  }
  /* A 3D view runs on under everything and only its own regions count; any other editor is
   * Blender's drawing edge to edge, so the whole of it counts. */
  std::vector<NamedRect> parts;
  if (main->spacetype != SPACE_VIEW3D) {
    parts.push_back({"the editor", main->totrct});
  }
  for (const ARegion &region : main->regionbase) {
    if (region.regiontype == RGN_TYPE_WINDOW || !region.runtime->visible || region.winx <= 8 ||
        region.winy <= 8 || (region.flag & (RGN_FLAG_HIDDEN | RGN_FLAG_TOO_SMALL)))
    {
      continue;
    }
    char name[48];
    snprintf(name, sizeof(name), "region %d", int(region.regiontype));
    parts.push_back({name, region.winrct});
  }
  int count = 0;
  for (const NamedRect &part : parts) {
    rcti inner = part.rect;
    BLI_rcti_pad(&inner, -2, -2);
    for (const NamedRect &native : over) {
      if (BLI_rcti_isect(&inner, &native.rect, nullptr)) {
        count++;
        if (r_list && r_list->size() < 400) {
          char buf[200];
          snprintf(buf, sizeof(buf), " %s (%d..%d x %d..%d) under %s;", part.name.c_str(),
                   part.rect.xmin, part.rect.xmax, part.rect.ymin, part.rect.ymax,
                   native.name.c_str());
          *r_list += buf;
        }
      }
    }
  }
  return count;
}

void check_event(wmWindow *win, const int type, const int val, const int xy[2], const int touch)
{
  if (win) {
    if (type == LEFTMOUSE) {
      WM_ios_touch_note_button(uchar(touch), val == KM_PRESS);
    }
    overlap_event(win, type, val, xy, touch);
  }
}

void check_tap(wmWindow *win, const int xy[2])
{
  if (win) {
    anchor_tap(win, xy);
  }
}

/** \} */


static void divider_probe_note(const float top, const double moved_at)
{
  if (!g_divider_probe.active || g_layout == nil || top <= 0.0f) {
    return;
  }
  UIView *divider = g_layout.drawerDivider;
  const CGFloat h = g_layout.view.bounds.size.height;
  const double off = fabs(double(divider.frame.origin.y) - double(h - CGFloat(top) - 1.0));
  const double ms = (CACurrentMediaTime() - moved_at) * 1000.0;
  g_divider_probe.moves++;
  g_divider_probe.matched += (!divider.hidden && off <= 0.5) ? 1 : 0;
  g_divider_probe.full_width += divider.frame.size.width >= g_layout.view.bounds.size.width - 1.0 ?
                                    1 :
                                    0;
  g_divider_probe.worst_px = std::max(g_divider_probe.worst_px, off);
  g_divider_probe.worst_ms = std::max(g_divider_probe.worst_ms, ms);
  const std::string modal = drag_modals_running();
  if (!modal.empty() && g_divider_probe.modal.find(modal) == std::string::npos) {
    g_divider_probe.modal += g_divider_probe.modal.empty() ? modal : "; " + modal;
  }
}

std::vector<NativeRect> touch_layout_native_rects(wmWindow *win)
{
  return native_rects(win, true);
}

int touch_layout_frames_notices()
{
  return g_frames_notices;
}

/* -------------------------------------------------------------------- */
/** \name In place of the status bar
 *
 * Touch has no status bar (#frame_status_bar_hidden). What Blender's bar said is read here five
 * times a second and given to the layout's two capsules: the last report while Blender's own
 * report timer runs (an error stays until its capsule is tapped: it must not go unread), and the
 * job Blender's bar would show (the running-jobs hook).
 * \{ */

/** The error not looked at yet (#g_error_unread): its text, and the report it was (to know a
 * new one). */
static std::string g_error_text;
static const void *g_error_seen = nullptr;
static std::string g_error_seen_text;

bool touch_layout_private::g_error_text_starts(const std::string &prefix)
{
  return !prefix.empty() && g_error_text.rfind(prefix, 0) == 0;
}

static void status_reset(bContext *C)
{
  /* The session's reports and their banner's timer, as Blender clears them itself
   * (`WM_report_banners_cancel`); and the error that waited, with what told a new one from it:
   * the next report may be at the freed one's address with its text, and is a new one. The feed
   * then finds nothing to show and hides the capsule. */
  wmWindowManager *wm = CTX_wm_manager(C);
  if (wm != nullptr) {
    BKE_reports_clear(&wm->runtime->reports);
    if (wm->runtime->reports.reporttimer != nullptr) {
      WM_event_timer_remove(wm, nullptr, wm->runtime->reports.reporttimer);
    }
  }
  g_error_unread = false;
  g_error_text.clear();
  g_error_seen = nullptr;
  g_error_seen_text.clear();
}

/** A key hint's key as text, from the name of Blender's icon for it ("EVENT_A", "EVENT_CTRL",
 * "MOUSE_LMB"): Apple's symbols for the modifier and editing keys (HIG, Keyboards), words for a
 * pointer's buttons. Empty: not a key or button. */
static std::string key_hint_text(const std::string &name)
{
  static const std::pair<const char *, const char *> keys[] = {
      {"SHIFT", "\u21e7"}, {"CTRL", "\u2303"}, {"ALT", "\u2325"}, {"OS", "\u2318"},
      {"ESC", "esc"}, {"TAB", "\u21e5"}, {"RETURN", "\u23ce"}, {"SPACEKEY", "space"},
      {"BACKSPACE", "\u232b"}, {"DEL", "\u2326"}, {"LEFT_ARROW", "\u2190"},
      {"RIGHT_ARROW", "\u2192"}, {"UP_ARROW", "\u2191"}, {"DOWN_ARROW", "\u2193"},
      {"ZEROKEY", "0"}, {"ONEKEY", "1"}, {"TWOKEY", "2"}, {"THREEKEY", "3"}, {"FOURKEY", "4"},
      {"FIVEKEY", "5"}, {"SIXKEY", "6"}, {"SEVENKEY", "7"}, {"EIGHTKEY", "8"}, {"NINEKEY", "9"},
      {"MINUS", "-"}, {"PLUS", "+"}, {"PAGEUP", "page up"}, {"PAGEDOWN", "page down"},
      {"HOME", "home"}, {"END", "end"},
  };
  static const std::pair<const char *, const char *> buttons[] = {
      {"MOUSE_LMB", "Click"}, {"MOUSE_RMB", "Secondary Click"}, {"MOUSE_MMB", "Middle Click"},
      {"MOUSE_LMB_DRAG", "Drag"}, {"MOUSE_RMB_DRAG", "Secondary Drag"},
      {"MOUSE_MMB_DRAG", "Middle Drag"}, {"MOUSE_MOVE", "Move"}, {"MOUSE_MMB_SCROLL", "Scroll"},
      {"MOUSE_LMB_2X", "Double Click"},
  };
  for (const auto &b : buttons) {
    if (name == b.first) {
      return b.second;
    }
  }
  if (name.rfind("EVENT_", 0) != 0) {
    return "";
  }
  const std::string rest = name.substr(6);
  for (const auto &k : keys) {
    if (rest == k.first) {
      return k.second;
    }
  }
  if (rest.size() == 1 || (rest[0] == 'F' && rest.size() <= 3 && isdigit(uchar(rest[1])))) {
    return rest; /* A letter, F1 to F24. */
  }
  std::string words;
  for (const char c : rest) {
    words += c == '_' ? ' ' : char(tolower(uchar(c)));
  }
  if (rest.rfind("PAD", 0) == 0) {
    return "pad " + words.substr(3); /* (The number pad's keys: "pad 0", "pad enter".) */
  }
  return words;
}

/** Blender's status bar's hints as one line: each item's key (its icon) and what it does. */
static std::string key_hints_line(const wmWindow *win)
{
  const WorkSpace *workspace = win ? WM_window_get_active_workspace(win) : nullptr;
  std::string line;
  if (workspace == nullptr || workspace->runtime == nullptr) {
    return line;
  }
  for (const bke::WorkSpaceStatusItem &item : workspace->runtime->status) {
    const std::string key = item.icon ? key_hint_text(icon_name(item.icon)) : std::string();
    if (!key.empty()) {
      line += key + " ";
    }
    if (!item.text.empty()) {
      line += item.text + "   ";
    }
  }
  while (!line.empty() && line.back() == ' ') {
    line.pop_back();
  }
  return line;
}

static int report_kind(const Report &report)
{
  return report.type == RPT_ERROR ? 2 : report.type == RPT_WARNING ? 1 : 0;
}

static void status_report_tapped()
{
  status_reports_show();
}

void touch_layout_private::status_statistics_show()
{
  /* The status bar's own string (`ED_info_statusbar_string_ex`: what its right end shows with
   * every part switched on), its parts apart on " | ". */
  enqueue_edit(nullptr, [](bContext *C) {
    wmWindowManager *wm = CTX_wm_manager(C);
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    Scene *scene = win ? WM_window_get_active_scene(win) : nullptr;
    ViewLayer *view_layer = win ? WM_window_get_active_view_layer(win) : nullptr;
    NSMutableArray<NSString *> *lines = [NSMutableArray array];
    if (scene && view_layer) {
      const char *text = ED_info_statusbar_string_ex(
          CTX_data_main(C),
          scene,
          view_layer,
          char(STATUSBAR_SHOW_STATS | STATUSBAR_SHOW_SCENE_DURATION | STATUSBAR_SHOW_MEMORY |
               STATUSBAR_SHOW_VERSION));
      NSString *all = text ? [NSString stringWithUTF8String:text] : nil;
      for (NSString *part in [all ?: @"" componentsSeparatedByString:@" | "]) {
        NSString *line = [part stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
        if (line.length) {
          [lines addObject:line];
        }
      }
    }
    if (lines.count == 0) {
      [lines addObject:@"No statistics for this scene"];
    }
    dispatch_async(dispatch_get_main_queue(), ^{
      [g_layout sk_showStatistics:lines];
    });
  });
}

static std::string report_display_text(bContext *C, const char *message);

/* -=S=- (editors, 12-15: "Fix them first") `screen.info_log_show` and `screen.userpref_show` in
 * Touch (`screen_ops.cc`): the native Reports list and Preferences sheet, not Blender's windows. */
bool touch_reports_show()
{
  if (U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active()) {
    return false;
  }
  touch_layout_private::status_reports_show();
  return true;
}

bool touch_redo_show(bContext *C, const char **r_why_not)
{
  /* -=S=- (usd, 12-25) See ED_sharit_frame.hh. A run-loop turn later: not inside the operator. */
  if (C == nullptr || U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active() ||
      g_layout == nil)
  {
    return false;
  }
  if (!redo_panel_wanted(C, nullptr, r_why_not)) {
    return true;
  }
  dispatch_async(dispatch_get_main_queue(), ^{
    SKButton *capsule = [g_layout redoButton];
    if (capsule && !capsule.hidden) {
      [capsule sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
    }
  });
  return true;
}

ScrArea *touch_drawer_editor_show(bContext *C, const char *ui_type)
{
  /* -=S=- (editors, 12-15: "Fix them first") `screen.drivers_editor_show` in Touch
   * (`screen_ops.cc`): the editor in the drawer, as the Editors list's pick puts it there, not
   * in one of Blender's temporary windows. */
  if (C == nullptr || U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active()) {
    return nullptr;
  }
  const MainView mv = main_view(C);
  if (mv.screen == nullptr || mv.win == nullptr) {
    return nullptr;
  }
  drawer_editor_set(C, mv, ui_type);
  frame_drawer_set(true);
  ScrArea *drawer = frame_drawer_area(mv.screen, nullptr);
  return (drawer && editor_type_of(C, mv.screen, drawer) == ui_type) ? drawer : nullptr;
}

/* -=S=- (editors, 12-22, rule 17) See ED_sharit_frame.hh. */
ScrArea *touch_drawer_open(bContext *C)
{
  const MainView mv = C ? main_view(C) : MainView();
  if (mv.screen == nullptr || mv.win == nullptr ||
      U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active())
  {
    frame_drawer_set(true);
    return nullptr;
  }
  ScrArea *drawer = frame_drawer_area(mv.screen, nullptr);
  if (drawer || (frame_drawer_shelf() && main_shelf_available(mv))) {
    frame_drawer_set(true);
    return drawer;
  }
  /* Nothing for a drawer in this workspace: its area is made as "Show in the Drawer" makes one,
   * with the editor last shown in a drawer this session (one that can't be made here: the
   * Timeline). */
  const std::string type = g_drawer_last_type.empty() ? "TIMELINE" : g_drawer_last_type;
  drawer_editor_set(C, mv, type);
  drawer = frame_drawer_area(mv.screen, nullptr);
  if (drawer && type != "TIMELINE" && editor_type_of(C, mv.screen, drawer) != type) {
    drawer_editor_set(C, mv, "TIMELINE");
    drawer = frame_drawer_area(mv.screen, nullptr);
  }
  return drawer;
}

/** -=S=- (editors, 12-22) Development: the Drawer icon's open from the bench (`ctypes`), until
 * the strip calls it: `SHARIT_benchDrawerOpen(forget)`, with `forget` first forgetting the
 * editor last shown in a drawer (the session starts again). */
extern "C" __attribute__((used, visibility("default"))) void SHARIT_benchDrawerOpen(const int forget)
{
  enqueue_edit(nullptr, [forget](bContext *C) {
    if (forget) {
      g_drawer_last_type.clear();
    }
    touch_drawer_open(C);
  });
}

/* -=S=- (editors, 12-15) See ED_sharit_frame.hh. */
static int g_left_out_own = 0;
static bool g_left_out_bench = false;

static bool left_out_now()
{
  return g_left_out_own == 0 && !g_left_out_bench &&
         U.interface_style.style == USER_INTERFACE_STYLE_TOUCH && frame_active();
}

bool touch_left_out_now()
{
  return left_out_now();
}

bool touch_left_out_operator(const char *idname)
{
  if (idname == nullptr || !left_out_now()) {
    return false;
  }
  for (const char *name : {"SCREEN_OT_area_close",
                           "SCREEN_OT_area_split",
                           "SCREEN_OT_area_dupli",
                           "WM_OT_window_new",
                           "WM_OT_window_new_main",
                           "OUTLINER_OT_orphans_manage"})
  {
    if (STREQ(idname, name)) {
      return true;
    }
  }
  return false;
}

void touch_left_out_own(const bool begin)
{
  g_left_out_own = std::max(0, g_left_out_own + (begin ? 1 : -1));
}

void touch_left_out_bench(const bool allow)
{
  g_left_out_bench = allow;
}

bool touch_preferences_show()
{
  /* (Read first, in any style: asked for once, it never waits for a later call.) */
  const bool blender_window = preferences_blender_window_asked();
  if (U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active()) {
    return false;
  }
  if (blender_window) {
    return false; /* (The sheet's own "open in Blender's Preferences".) */
  }
  if (preferences_sheet_show_current() || preferences_sheet_showing()) {
    return true;
  }
  /* -=S=- (interface, 12-25) The section last used, or asked for, has no rows in Touch (Keymap,
   * seen in Classic Desktop; Developer Tools): the sheet as the gear opens it. A run-loop turn
   * later, outside the operator, as `preferences_sheet_show_current` does. */
  UIWindowScene *scene = ed::sharit::blender_window().windowScene;
  if (scene == nil || scene.activationState == UISceneActivationStateBackground) {
    return false;
  }
  dispatch_async(dispatch_get_main_queue(), ^{ preferences_sheet_show(); });
  return true;
}

void touch_layout_private::status_reports_show()
{
  /* The error, if one waited, has been looked at; the recent reports show as a list. */
  g_error_unread = false;
  enqueue_edit(nullptr, [](bContext *C) {
    ReportList *reports = CTX_wm_reports(C);
    NSMutableArray<NSArray *> *rows = [NSMutableArray array];
    if (reports != nullptr) {
      std::scoped_lock lock(*reports->lock);
      for (Report &report : reports->list.items_reversed()) {
        if (!ELEM(report.type, RPT_ERROR, RPT_WARNING, RPT_INFO) || report.message == nullptr) {
          continue;
        }
        [rows addObject:@[
          @(report_kind(report)),
          [NSString stringWithUTF8String:report_display_text(C, report.message).c_str()] ?: @""
        ]];
        if (rows.count >= 30) {
          break;
        }
      }
    }
    dispatch_async(dispatch_get_main_queue(), ^{
      [g_layout sk_showReports:rows];
    });
  });
}

static void status_job_cancel()
{
  /* As the close button beside the progress bar in Blender's status bar. */
  enqueue_edit(nullptr, [](bContext *C) { ui::running_job_native_cancel(C); });
}

/** -=S=- (audio, 12-11, the master's decision): what Touch's report row and list show of a report.
 * A "Python: Traceback ..." report (an add-on's button that failed) shows as one plain sentence
 * with the add-on's name, no traceback and no path (`addon_utils._sharit_report_display`, which
 * holds the wording); any other report as it is. The report itself stays Blender's: the Info log
 * and Classic show it whole. Main thread; each new text is asked once. */
static std::string report_display_text(bContext *C, const char *message)
{
  if (message == nullptr || !STRPREFIX(message, "Python: Traceback")) {
    return message ? message : "";
  }
  static std::string asked, answer;
  if (asked == message) {
    return answer;
  }
  std::string hex;
  hex.reserve(strlen(message) * 2);
  static const char digits[] = "0123456789abcdef";
  for (const char *c = message; *c; c++) {
    hex += digits[(uchar(*c) >> 4) & 0xf];
    hex += digits[uchar(*c) & 0xf];
  }
  const std::string expr = "addon_utils._sharit_report_display(bytes.fromhex('" + hex +
                           "').decode('utf-8', 'replace'))";
  const char *imports[] = {"addon_utils", nullptr};
  char *value = nullptr;
  asked = message;
  answer = message;
  if (BPY_run_string_as_string(C, imports, expr.c_str(), nullptr, &value) && value != nullptr) {
    answer = value;
  }
  if (value != nullptr) {
    MEM_delete(value);
  }
  return answer;
}

static void status_feed(bContext *C)
{
  static double last_look = 0.0;
  static std::string told;
  const double now = CACurrentMediaTime();
  if (now - last_look < 0.2) {
    return;
  }
  last_look = now;
  std::string report_text, job_name, hints;
  int kind = 0;
  float progress = 0.0f;
  bool job = false, active = false, can_cancel = false;
  if (frame_status_bar_hidden()) {
    if (ReportList *reports = CTX_wm_reports(C)) {
      const Report *report = BKE_reports_last_displayable(reports);
      const ReportTimerInfo *rti = reports->reporttimer ?
                                       static_cast<const ReportTimerInfo *>(
                                           reports->reporttimer->customdata) :
                                       nullptr;
      if (report && report->message && report->type == RPT_ERROR &&
          (report != g_error_seen || g_error_seen_text != report->message))
      {
        g_error_seen = report;
        g_error_seen_text = report->message;
        g_error_text = report_display_text(C, report->message);
        g_error_unread = true;
      }
      if (report && report->message && rti && rti->widthfac != 0.0f) {
        /* News: as long as Blender's own banner would show it. */
        report_text = report_display_text(C, report->message);
        kind = report_kind(*report);
      }
      else if (g_error_unread) {
        report_text = g_error_text;
        kind = 2;
      }
    }
    job = ui::running_job_native(C, job_name, progress, active, can_cancel);
    /* The keys only where there are keys: with a hardware keyboard attached. */
    /* SHARiT (editors, T3): not while the running tool's bar is up; it stands in that place
     * with the same keys as controls (`sharit_tool_bar.mm`). */
    if ((g_hints_forced || SKMenuBuilder.hardwareKeyboardAttached) && !running_tool::bar_shown()) {
      wmWindowManager *hints_wm = CTX_wm_manager(C);
      hints = key_hints_line(hints_wm ? hints_wm->windows.first() : nullptr);
    }
  }
  else {
    g_error_unread = false; /* (Blender's own bar is shown: it has the say.) */
  }
  char numbers[64];
  snprintf(numbers, sizeof(numbers), "|%d|%d|%d|%d|%d", kind, job ? 1 : 0, int(progress * 1000.0f),
           active ? 1 : 0, can_cancel ? 1 : 0);
  const std::string state = report_text + numbers + job_name + "|" + hints;
  if (state == told) {
    return;
  }
  told = state;
  NSString *ns_report = report_text.empty() ? nil :
                                              [NSString stringWithUTF8String:report_text.c_str()];
  NSString *ns_job = job ? ([NSString stringWithUTF8String:job_name.c_str()] ?: @"") : nil;
  NSString *ns_hints = hints.empty() ? nil : [NSString stringWithUTF8String:hints.c_str()];
  dispatch_async(dispatch_get_main_queue(), ^{
    [g_layout sk_setReport:ns_report kind:kind];
    [g_layout sk_setJob:ns_job progress:progress active:active canCancel:can_cancel];
    [g_layout sk_setKeyHints:ns_hints];
  });
}

/** \} */

/* -=S=- (12-08): the light canvas (the user: Grease Pencil's white canvas made the glass light
 * and its white icons vanished). */
extern "C" void GHOST_iosSetLightCanvas(bool light);

static float srgb_to_linear(const float c)
{
  return c <= 0.04045f ? c / 12.92f : powf((c + 0.055f) / 1.055f, 2.4f);
}

/** Relative luminance of a linear colour (Rec. 709). */
static float linear_luminance(const float rgb[3])
{
  return 0.2126f * rgb[0] + 0.7152f * rgb[1] + 0.0722f * rgb[2];
}

/** A theme colour (sRGB bytes) as linear luminance. */
static float theme_luminance(const int spacetype, const int colorid)
{
  const unsigned char *c = ui::theme::get_color_ptr(ui::theme::theme_get(), spacetype, colorid);
  if (c == nullptr) {
    return -1.0f;
  }
  const float rgb[3] = {srgb_to_linear(c[0] / 255.0f),
                        srgb_to_linear(c[1] / 255.0f),
                        srgb_to_linear(c[2] / 255.0f)};
  return linear_luminance(rgb);
}

/** The world as the viewport draws it with the scene's world: its Background node's colour times
 * its strength (when nothing feeds them), else the world's own colour. */
static float world_luminance(const World *world)
{
  if (world == nullptr) {
    return 0.0f;
  }
  float rgb[3] = {world->horr, world->horg, world->horb};
  if (bNodeTree *ntree = world->nodetree) {
    bNode *output = ntreeShaderOutputNode(ntree, SHD_OUTPUT_EEVEE);
    bNodeSocket *surface = output ? output->inputs.first() : nullptr;
    bNode *from = (surface && surface->link) ? surface->link->fromnode : nullptr;
    if (from && from->type_legacy == SH_NODE_BACKGROUND) {
      float strength = 1.0f;
      bool known = true;
      for (bNodeSocket &sock : from->inputs) {
        if (STREQ(sock.identifier, "Color")) {
          if (sock.link) {
            known = false;
          }
          else {
            const float *value = static_cast<bNodeSocketValueRGBA *>(sock.default_value)->value;
            rgb[0] = value[0];
            rgb[1] = value[1];
            rgb[2] = value[2];
          }
        }
        else if (STREQ(sock.identifier, "Strength")) {
          if (sock.link) {
            known = false;
          }
          else {
            strength = static_cast<bNodeSocketValueFloat *>(sock.default_value)->value;
          }
        }
      }
      if (!known) {
        return 0.0f; /* (A texture or a sky: not taken as light.) */
      }
      rgb[0] *= strength;
      rgb[1] *= strength;
      rgb[2] *= strength;
    }
  }
  return linear_luminance(rgb);
}

/**
 * What the main editor draws behind the floating controls, as linear luminance (-1: unknown).
 * The 3D view as Blender's drawing decides it: with the scene's world in Material Preview or
 * Rendered, the world (Grease Pencil's 2D Animation template: Material Preview, the scene's
 * world, 0.95 white); a studio light's world is not taken as light; in Solid and Wireframe the
 * background the shading names (the theme's, its gradient's two colours averaged; the world's
 * colour; the viewport's own colour). Any other editor: its theme background.
 */
static float main_canvas_luminance(const bScreen *screen,
                                   const Scene *scene,
                                   const int object_mode)
{
  ScrArea *area = screen ? frame_main_area(screen) : nullptr;
  if (area == nullptr) {
    return -1.0f;
  }
  if (area->spacetype != SPACE_VIEW3D) {
    return theme_luminance(area->spacetype, TH_BACK);
  }
  const View3D *v3d = reinterpret_cast<const View3D *>(area->spacedata.first());
  if (v3d == nullptr) {
    return -1.0f;
  }
  if (v3d->shading.type == OB_MATERIAL || v3d->shading.type == OB_RENDER) {
    return V3D_USES_SCENE_WORLD(v3d) ? world_luminance(scene ? scene->world : nullptr) : 0.0f;
  }
  switch (v3d->shading.background_type) {
    case V3D_SHADING_BACKGROUND_WORLD:
      if (const World *world = scene ? scene->world : nullptr) {
        const float rgb[3] = {world->horr, world->horg, world->horb};
        return linear_luminance(rgb);
      }
      return 0.0f;
    case V3D_SHADING_BACKGROUND_VIEWPORT:
      return linear_luminance(v3d->shading.background_color);
    default: {
      /* The theme's, or the mode's own (Sculpt Mode's). */
      const View3DBackground background = ED_view3d_background_get(scene, v3d, object_mode);
      auto luminance = [](const float srgb[3]) {
        const float rgb[3] = {
            srgb_to_linear(srgb[0]), srgb_to_linear(srgb[1]), srgb_to_linear(srgb[2])};
        return linear_luminance(rgb);
      };
      const float back = luminance(background.color);
      if (background.type != TH_BACKGROUND_SINGLE_COLOR) {
        return 0.5f * (back + luminance(background.gradient));
      }
      return back;
    }
  }
}

/** The light canvas, decided with a margin so it never flickers: on at 0.40 linear (about
 * 170 of 255 grey on screen), off under 0.30. */
static void light_canvas_tick(bContext *C)
{
  static bool light = false;
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  if (win == nullptr) {
    return;
  }
  const Object *ob = touch_layout_private::main_active_object(C);
  const float lum = main_canvas_luminance(WM_window_get_active_screen(win),
                                          WM_window_get_active_scene(win),
                                          ob ? int(ob->mode) : int(OB_MODE_OBJECT));
  if (lum < 0.0f) {
    return;
  }
  const bool now = light ? lum >= 0.30f : lum >= 0.40f;
  if (now == light) {
    return;
  }
  light = now;
  trace("touch: the canvas behind the controls is %s (luminance %.2f)", now ? "light" : "dark",
        lum);
  dispatch_async(dispatch_get_main_queue(), ^{
    [SKTheme setLightCanvas:now];
    GHOST_iosSetLightCanvas(now);
  });
}

/** -=S=- (interface, 12-13, "Fix them first" B1) Blender's splash, open when Touch comes on: a
 * launch whose preferences were saved in Desktop style opens it before the Startup Interface
 * (Touch) applies, and a style changed to Touch without a restart leaves it up. It closes with
 * the rest of Blender's look (the close of its own buttons, `wm_block_splash_close`) and Touch's
 * native welcome sheet takes its place (#splash_native): the same choices, no Blender splash in
 * Touch. Only when Touch comes on: a Desktop launch keeps Desktop's own splash. */
static void close_blender_splash(bContext *C)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (screen == nullptr) {
    return;
  }
  for (ARegion &region : screen->regionbase) {
    for (ui::Block &block : region.runtime->uiblocks) {
      if (block.name == "splash") {
        trace("touch layout: Blender's splash closed (the style changed to Touch)");
        /* (Between events the context may name no window: the main one, through the door.) */
        const door::Scope scope(C, door::Where::window());
        ui::popup_block_close(C, win, &block);
        splash_native(C);
        return;
      }
    }
  }
}

/** Whether a paint, sculpt or Grease Pencil stroke runs now: its modal operator in a window's
 * handlers, started by the Pencil or a finger alike (Blender's `paint_stroke` operators). */
static bool stroke_running(bContext *C)
{
  static const char *const strokes[] = {
      "SCULPT_OT_brush_stroke",
      "SCULPT_CURVES_OT_brush_stroke",
      "PAINT_OT_image_paint",
      "PAINT_OT_vertex_paint",
      "PAINT_OT_weight_paint",
      "GREASE_PENCIL_OT_brush_stroke",
      "GREASE_PENCIL_OT_sculpt_paint",
      "GREASE_PENCIL_OT_vertex_brush_stroke",
      "GREASE_PENCIL_OT_weight_brush_stroke",
  };
  wmWindowManager *wm = CTX_wm_manager(C);
  if (wm == nullptr) {
    return false;
  }
  for (wmWindow &win : wm->windows) {
    for (wmEventHandler &handler : win.runtime->modalhandlers) {
      if (handler.type != WM_HANDLER_TYPE_OP) {
        continue;
      }
      const wmOperator *op = reinterpret_cast<wmEventHandler_Op &>(handler).op;
      if (op == nullptr || op->type == nullptr) {
        continue;
      }
      for (const char *name : strokes) {
        if (STREQ(op->type->idname, name)) {
          return true;
        }
      }
    }
  }
  return false;
}

/* -=S=- (sculpt, 12-23, UX rule 27) While the column's edge was dragged each part of the dock came at
 * its own time: Blender's Outliner and Properties a turn after their regions (their sync is
 * scheduled when a turn begins, the layout comes later in it), and what the layout places itself
 * at its next refresh, up to 0.2 s later. Together now, one block a turn. */
NSString *drawer_lit_bench_state()
{
  return g_layout ? [g_layout sk_drawerLitSaid] : @"";
}

static bool g_dock_moved = false;

void dock_moved()
{
  g_dock_moved = true;
  /* Not in Blender's own layout, which is still going on, nor queued for the run loop's next
   * turn: it may show a frame before that, with the dock at two places (measured: once at every
   * step of a drag). Just before Core Animation's own observer commits the frame (its order is
   * 2000000): no frame can come in between. */
  static CFRunLoopObserverRef observer = nullptr;
  if (observer == nullptr) {
    observer = CFRunLoopObserverCreateWithHandler(
        nullptr, kCFRunLoopBeforeWaiting | kCFRunLoopExit, true, 1998000,
        ^(CFRunLoopObserverRef, CFRunLoopActivity) {
          if (!g_dock_moved) {
            return;
          }
          g_dock_moved = false;
          panel_hosts_follow();
          outliner_hosts_follow();
          [g_layout sk_dockFollows];
        });
    CFRunLoopAddObserver(CFRunLoopGetMain(), observer, kCFRunLoopCommonModes);
  }
}

void touch_layout_tick(bContext *C)
{
  light_canvas_tick(C);
  status_feed(C);
  view_text_tick();
  if (wmWindowManager *frames_wm = CTX_wm_manager(C)) {
    frames_tick(frames_wm->windows.first());
  }
  /* A modal operator's header text for the main editor (transform's values as they change):
   * every tick, not with the refresh, so the values follow the drag. */
  {
    static std::string last;
    static bool had = false;
    wmWindowManager *wm = CTX_wm_manager(C);
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    /* No stale text: only areas on a window's screen keep theirs, and none while no modal
     * operator runs (one that ended without clearing it, a file load). */
    bool modal = false;
    if (win) {
      for (wmEventHandler &handler : win->runtime->modalhandlers) {
        if (handler.type == WM_HANDLER_TYPE_OP &&
            reinterpret_cast<wmEventHandler_Op &>(handler).op != nullptr)
        {
          modal = true;
          break;
        }
      }
    }
    frame_area_status_texts_prune([&](const ScrArea *area) {
      if (!modal || wm == nullptr) {
        return false;
      }
      for (wmWindow &w : wm->windows) {
        if (bScreen *s = WM_window_get_active_screen(&w)) {
          for (ScrArea &a : s->areabase) {
            if (&a == area) {
              return true;
            }
          }
        }
      }
      return false;
    });
    ScrArea *main = screen ? frame_main_area(screen) : nullptr;
    const char *text = main ? frame_area_status_text(main) : nullptr;
    /* Any other editor whose header Touch hides (the dock's Properties and Outliner): its
     * modal operator's text in the same capsule, the main editor's first. (An editor with a
     * header of Blender's shows its text there.) */
    if (text == nullptr && screen) {
      for (ScrArea &a : screen->areabase) {
        if (&a != main) {
          if (const char *t = frame_area_status_text(&a)) {
            text = t;
            break;
          }
        }
      }
    }
    if ((text != nullptr) != had || (text && last != text)) {
      had = text != nullptr;
      last = text ? text : "";
      NSString *ns_text = text ? [NSString stringWithUTF8String:text] : nil;
      dispatch_async(dispatch_get_main_queue(), ^{
        [g_layout sk_setStatusText:ns_text];
      });
    }
  }
  /* The drawer's top edge moved (its divider dragged; Blender's layout has just placed it): the
   * divider follows on this run-loop turn, with the drawer, not with the next refresh (else
   * "the white bar at the top of the timeline ... is always lagging behind"). */
  {
    static float last_top = -1.0f, last_base = -1.0f;
    const float top = frame_drawer_top_pt(), base = frame_drawer_base_pt();
    if (fabsf(top - last_top) > 0.01f || fabsf(base - last_base) > 0.01f) {
      last_top = top;
      last_base = base;
      const double moved_at = CACurrentMediaTime();
      dispatch_async(dispatch_get_main_queue(), ^{
        [g_layout sk_refreshDrawerRoom];
        divider_probe_note(top, moved_at);
      });
    }
  }
  /* (GP speed, 12-10) No refresh while a stroke runs: at five a second it took ~20 ms of the
   * main thread each time, a hitch every 200 ms in the stroke (gp-master's profile: 11.6% of
   * the main thread over a long Grease Pencil stroke). Nothing it shows changes under a stroke
   * but Undo's history and what the stroke made, so one refresh at the lift catches up, at
   * once, not up to 200 ms later. */
  static bool was_stroking = false;
  const bool stroking = stroke_running(C);
  g_stroking = stroking;
  static double last = 0.0;
  const double now = CACurrentMediaTime();
  const bool lifted = was_stroking && !stroking;
  was_stroking = stroking;
  /* -=S=- (interface, 12-23, rule 22) A pane of the dock's stack opened or closed, or given its
   * place by Blender's layout, since the last tick: refreshed at once, so the pane that waits for
   * its place shows on the next frame. (Only whether each is open and placed: its place moving,
   * the dock's width dragged, is #dock_moved's.) */
  {
    static std::array<uint8_t, DOCK_PANE_NUM> last_dock = {};
    std::array<uint8_t, DOCK_PANE_NUM> dock = {};
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      DockSlot slot = {0.0f, 0.0f, 0.0f, 0.0f};
      dock[i] = uint8_t((frame_dock_pane_open(DockPane(i)) ? 1 : 0) |
                        (frame_dock_pane_slot(DockPane(i), &slot) ? 2 : 0));
    }
    /* (rule 22b: the 3D view's sidebar too, by Blender's own switch: the N key's.) */
    static bool last_sidebar = false;
    wmWindow *win = main_view(C).win;
    const bool sidebar = win != nullptr && view3d_sidebar_open(win);
    if (dock != last_dock || sidebar != last_sidebar) {
      last_dock = dock;
      last_sidebar = sidebar;
      g_refresh_now = true;
    }
  }
  if (!lifted && !g_refresh_now && now - last < 0.2) {
    return;
  }
  g_refresh_now = false;
  last = now;
  /* Shown with the frame in every workspace: with no 3D view as the main editor, the top row,
   * the right column (dock, drawer, the Editors list), undo and the puck stay; the 3D view's
   * own groups and tools hide (see #refreshWithContext:). */
  const bool want = frame_active();
  /* UIKit work on the next run-loop turn, outside Blender's draw. */
  dispatch_async(dispatch_get_main_queue(), ^{
    bContext *C2 = main_context();
    if (C2 == nullptr) {
      return;
    }
    if (want && g_layout == nil) {
      /* The kit's Blender icons, haptics and number pad (as the first native panel sets up). */
      if (UIWindow *blender = blender_window()) {
        kit_setup((__bridge void *)blender);
      }
      if (UIView *container = native_container()) {
        g_layout = [[SHTouchLayout alloc] init];
        [g_layout buildInView:container];
        trace("touch layout: shown");
        close_blender_splash(C2);
      }
    }
    else if (!want && g_layout != nil) {
      [g_layout.view removeFromSuperview];
      g_layout = nil;
      native_container_tidy();
      trace("touch layout: removed");
    }
    /* (Read again here, on the run-loop turn the block runs on: a stroke that began since the
     * tick holds it back too.) */
    if (g_layout && !stroking && !stroke_running(C2)) {
      const double began = CACurrentMediaTime();
      [g_layout refreshWithContext:C2];
      g_refresh_seconds += CACurrentMediaTime() - began;
      g_refreshes++;
    }
    screenshot_if_asked();
    key_request_if_asked();
    overlap_check_if_asked();
    touch_nav_check_if_asked();
    touch_region_check_if_asked();
    touch_mode_check_if_asked();
    mode_measure_if_asked();
    modelist_request_if_asked(C2);
    sidebar_request_if_asked(C2);
    header_request_if_asked(C2);
    shelf_request_if_asked(C2);
    puck_request_if_asked();
    anchor_check_if_asked();
  });
}

}  // namespace blender::ed::sharit

/** \} */

namespace blender {

void ED_sharit_pencil_mode_began()
{
  /* (After the touch that did it is on its way: the stroke waits for nothing.) */
  dispatch_async(dispatch_get_main_queue(), ^{
    [g_layout sk_pencilModeBegan];
  });
}

}  // namespace blender
