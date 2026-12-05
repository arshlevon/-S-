/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 *
 * SHARiT's own frame (plan step F2), the window manager's half: per frame, whether a window is
 * drawn by SHARiT's one pass straight into the drawable (`draw/engines/sharit_sculpt/
 * sharit_frame.hh`) or by Blender's path, and why not.
 *
 * SHARiT's frame draws the 3D Viewport region only, so it is refused whenever anything else
 * would be drawn: another visible area or region, a menu or popup, draw handlers (add-ons draw
 * through them), a selected gizmo, and everything the sculpt renderer refuses
 * (#engine_refusal_for_view). The first Blender frame after SHARiT frames redraws the whole
 * window (its image is stale by then).
 */

#ifdef WITH_APPLE_CROSSPLATFORM

#  include <cstdio>
#  include <cstdlib>

#  include "BLI_listbase.hh"
#  include "BLI_set.hh"
#  include "BLI_time.hh"

#  include "DNA_screen_types.h"
#  include "DNA_space_types.h"
#  include "DNA_userdef_types.h"
#  include "DNA_view3d_types.h"
#  include "DNA_windowmanager_types.h"

#  include "BKE_compositor.hh"
#  include "BKE_context.hh"
#  include "BKE_global.hh"
#  include "BKE_main.hh"
#  include "BKE_screen.hh"

#  include "BLF_api.hh"

#  include "ED_info.hh"
#  include "ED_screen.hh"
#  include "ED_sharit_frame.hh"
#  include "ED_view3d.hh"

#  include "GPU_matrix.hh"

#  include "UI_interface.hh"
#  include "UI_interface_c.hh"

#  include "GPU_context.hh"
#  include "GPU_framebuffer.hh"
#  include "GPU_state.hh"
#  include "GPU_texture.hh"
#  include "GPU_sharit_frame.hh"

#  include "WM_api.hh"
#  include "WM_sharit_frame.hh"
#  include "WM_types.hh"
#  include "gizmo/WM_gizmo_api.hh"
#  include "gizmo/WM_gizmo_types.hh"

#  include "DNA_scene_types.h"

#  include "../../draw/engines/sharit_sculpt/sharit_frame.hh"

#  include "wm_draw.hh"
#  include "wm_sharit_frame.hh"

extern "C" void *GHOST_iosSharitFrameDrawableTexture();
extern "C" void GHOST_iosSharitFrameBenchSet(bool on);
extern "C" void GHOST_iosSharitFrameSkipPresent();
extern "C" void GHOST_iosSharitFrameInputBeginFnSet(void (*fn)());
extern "C" bool GPU_ios_dev_switch(const char *prefix);

namespace blender {

/** Diagnostic (test only, `sharit_frame_trace_` "on"): one line per step of a frame's decision and
 * draw into `Documents/sharit_frame_trace.log`, the file closed after each line, so a hang leaves
 * its last step. Main thread. */
static bool g_trace = false;
static void frame_trace(const char *step, const char *detail = nullptr)
{
  if (!g_trace) {
    return;
  }
  const char *home = getenv("HOME");
  if (home == nullptr) {
    return;
  }
  char path[1024];
  snprintf(path, sizeof(path), "%s/Documents/sharit_frame_trace.log", home);
  if (FILE *f = fopen(path, "a")) {
    fprintf(f, "%.4f %s%s%s\n", BLI_time_now_seconds(), step, detail ? " " : "", detail ? detail : "");
    fclose(f);
  }
}

/** Region draw callbacks SHARiT's frame may skip (#WM_sharit_frame_safe_callback_add). */
static Set<const void *> &safe_callbacks()
{
  static Set<const void *> callbacks;
  return callbacks;
}

void WM_sharit_frame_safe_callback_add(void *handle)
{
  safe_callbacks().add(handle);
}

/**
 * What Blender's path draws in the 3D Viewport after the scene and SHARiT's frame doesn't
 * (`drw_callbacks_post_scene_view3d`, `view3d_draw_region_info`): any of it gives the frame to
 * Blender's path. The paint cursors are drawn in the frame; draw handlers are refused above.
 */
static const char *post_scene_refusal(bContext *C,
                                      const Scene *scene,
                                      const View3D *v3d,
                                      const RegionView3D *rv3d,
                                      ScrArea *area,
                                      ARegion *region)
{
  if (rv3d->persp == RV3D_CAMOB) {
    return "camera view";
  }
  /* The viewport's render region, drawn as a dashed box by Blender's path (`view3d_draw_border`,
   * with or without overlays). */
  if (v3d->flag2 & V3D_RENDER_BORDER) {
    return "render border";
  }
  if ((v3d->flag2 & V3D_SHOW_ANNOTATION) && scene->gpd) {
    return "annotations";
  }
  const bool overlays = (v3d->flag2 & V3D_HIDE_OVERLAYS) == 0;
  /* Touch: the view's info text (name, selection, grid unit, performance, statistics) is shown
   * by Touch's native readouts, read from Blender's own text calls
   * (#ED_view3d_region_info_native), never drawn by Blender: none of it is the frame's to draw
   * (the master's choice of 12-03). */
  if (overlays && !ed::sharit::view3d_info_native_takes(region)) {
    if ((v3d->overlay.flag & V3D_OVERLAY_HIDE_TEXT) == 0) {
      if (U.uiflag & (USER_SHOW_VIEWPORTNAME | USER_DRAWVIEWINFO | USER_SHOW_FPS)) {
        return "viewport text";
      }
      if (!rv3d->is_persp && RV3D_VIEW_IS_AXIS(rv3d->view) &&
          (v3d->gridflag & (V3D_SHOW_FLOOR | V3D_SHOW_X | V3D_SHOW_Y | V3D_SHOW_Z)))
      {
        return "viewport text (grid unit)";
      }
    }
    if (v3d->overlay.flag & V3D_OVERLAY_PERFORMANCE) {
      return "statistics (performance)";
    }
    /* The statistics are drawn in the frame (#frame_region_info); `sharit_frame_stats_off_` "on"
     * is the control (Blender's path, as before). */
    if ((v3d->overlay.flag & V3D_OVERLAY_STATS) && GPU_ios_dev_switch("sharit_frame_stats_off_")) {
      return "statistics";
    }
  }
  if (v3d->gizmo_flag & V3D_GIZMO_HIDE) {
    return nullptr;
  }
  if ((v3d->gizmo_flag & V3D_GIZMO_HIDE_NAVIGATE) == 0 &&
      U.mini_axis_type == USER_MINI_AXIS_TYPE_MINIMAL)
  {
    return "view axis";
  }
  /* The gizmo groups as the last frame Blender's path drew left them (refreshed when it draws).
   * Their polls read the area and region from the context. */
  const char *reason = nullptr;
  if (wmGizmoMap *gzmap = region->runtime->gizmo_map) {
    ScrArea *prev_area = CTX_wm_area(C);
    ARegion *prev_region = CTX_wm_region(C);
    CTX_wm_area_set(C, area);
    CTX_wm_region_set(C, region);
    for (const wmGizmoGroup &group : *WM_gizmomap_group_list(gzmap)) {
      if (reason) {
        continue;
      }
      frame_trace("gizmo poll", group.type->idname);
      if (!WM_gizmo_group_type_poll(C, group.type)) {
        continue;
      }
      for (const wmGizmo &gz : group.gizmos) {
        if ((gz.flag & WM_GIZMO_HIDDEN) == 0) {
          reason = "gizmos";
          break;
        }
      }
    }
    CTX_wm_region_set(C, prev_region);
    CTX_wm_area_set(C, prev_area);
  }
  return reason;
}

/** Why \a win isn't drawn by SHARiT's frame (nullptr: it is), and its 3D Viewport region. */
static const char *window_refusal(bContext *C, wmWindow *win, ScrArea **r_area, ARegion **r_region)
{
  /* On by default (F2 step 6). The control, `sharit_direct_frame_off_` "on", gives every frame
   * to Blender's path. (Not `sharit_frame_off_`: the Classic Touch redesign's former switch, whose
   * files may still be in Documents.) */
  if (GPU_ios_dev_switch("sharit_direct_frame_off_")) {
    return "SHARiT's frame switched off";
  }
  /* The SHARiT style, and Touch (step 5b, 12-03): Classic Desktop keeps Blender's path. */
  if (!ELEM(U.interface_style.style,
            USER_INTERFACE_STYLE_NATIVE_IOS,
            USER_INTERFACE_STYLE_TOUCH))
  {
    return "Classic interface";
  }
  bScreen *screen = WM_window_get_active_screen(win);
  if (screen == nullptr) {
    return "no screen";
  }
  if (!BLI_listbase_is_empty(&screen->regionbase)) {
    return "menu or popup";
  }
  /* What the window's draw puts over the regions (`wm_draw_window_onscreen`), other than the
   * paint cursors (drawn in the frame: #frame_paint_cursors) and the regions refused below
   * (popups above, overlapping regions, other areas): each hands the frame back while it shows.
   * A gesture (box, lasso, line) and a drag draw with text or a texture made on the spot, which
   * the frame's pass can't take (an upload ends it, its attachments in tile memory only). */
  if (win->runtime->gesture.first_) {
    return "gesture";
  }
  wmWindowManager *wm = CTX_wm_manager(C);
  if (wm->runtime->drags.first_) {
    return "drag and drop";
  }
  if (win->runtime->drawcalls.first_) {
    return "window draw callbacks";
  }
  if (wm_draw_software_cursor_shown(win)) {
    return "software cursor";
  }
  ScrArea *view_area = nullptr;
  int areas = 0;
  bool floating_tagged = false;
  ED_screen_areas_iter (win, screen, area) {
    if (area->winx > 1 && area->winy > 1 && ed::sharit::frame_area_floats(area)) {
      /* Step 5c (Touch): an editor floating over the view (the dock's, the drawer's) whose
       * shown regions are all native views draws nothing of Blender's: the view under it stays
       * the frame's, under the native glass (as `wm_sharit_dock_glass_draw` leaves it; a native
       * region's overlay draws nothing either, e.g. `action_main_region_draw_overlay`). One
       * region Blender draws there gives the frame back. So does a native region tagged for a
       * redraw (checked last, below). */
      for (ARegion &other : area->regionbase) {
        if (other.runtime->visible && other.winx > 1 && other.winy > 1) {
          if (!ed::sharit::frame_region_native(&other)) {
            return "a floating editor drawn by Blender";
          }
          if (other.runtime->do_draw) {
            floating_tagged = true;
          }
        }
      }
      continue;
    }
    if (area->winx > 1 && area->winy > 1) {
      areas++;
      if (area->spacetype == SPACE_VIEW3D) {
        view_area = area;
      }
    }
  }
  if (areas != 1 || view_area == nullptr) {
    return "other areas visible";
  }
  ARegion *region = BKE_area_find_region_type(view_area, RGN_TYPE_WINDOW);
  if (region == nullptr || region->regiondata == nullptr) {
    return "no 3D Viewport region";
  }
  {
    /* The frame draws the view as the whole window. With a floating editor left out the view
     * may be less: the drawer's editor takes the window's bottom from it (5c: Blender's path
     * until the frame draws the view at its own size). Blender's rectangles may run a pixel past
     * the window (Touch's view does). */
    const int2 win_size = WM_window_native_pixel_size(win);
    if (region->winrct.xmin > 0 || region->winrct.ymin > 0 || region->winx < win_size.x ||
        region->winy < win_size.y)
    {
      return "the view isn't the whole window";
    }
  }
  if (region->runtime->type && region->runtime->type->draw_overlay) {
    return "region overlay";
  }
  for (ARegion &other : view_area->regionbase) {
    if (&other != region && other.runtime->visible && other.winx > 1 && other.winy > 1) {
      return "other regions visible";
    }
  }
  if (region->runtime->type) {
    for (const RegionDrawCB &cb : region->runtime->type->drawcalls) {
      if (!safe_callbacks().contains(&cb)) {
        return "draw handlers (add-ons)";
      }
    }
  }
  if (region->runtime->gizmo_map && WM_gizmomap_is_any_selected(region->runtime->gizmo_map)) {
    return "gizmo";
  }
  View3D *v3d = view_area->spacedata.first_as<View3D>();
  RegionView3D *rv3d = static_cast<RegionView3D *>(region->regiondata);
  Scene *scene = CTX_data_scene(C);
  Depsgraph *depsgraph = CTX_data_depsgraph_pointer(C);
  if (scene == nullptr || depsgraph == nullptr) {
    return "no scene";
  }
  frame_trace("post-scene checks");
  if (const char *reason = post_scene_refusal(C, scene, v3d, rv3d, view_area, region)) {
    return reason;
  }
  frame_trace("engine checks");
  const bool compositor = bke::compositor::is_viewport_compositor_enabled(*v3d, *rv3d) &&
                          bke::compositor::is_enabled(*scene,
                                                      bke::compositor::ExecutionMode::Preview);
  if (const char *reason = draw::sharit_sculpt::engine_refusal_for_view(
          depsgraph, scene, CTX_data_active_object(C), v3d, rv3d, compositor))
  {
    return reason;
  }
  /* A native region of a floating editor tagged for a redraw: its native views are built by
   * Blender's region draw (the layout), which only Blender's path runs, and #frame_untag_others
   * would drop the tag (12-04: a Multires card added under the open dock never showed). One
   * frame of Blender's path lays it out and clears the tag; the next is the frame's. Last, so
   * the reason of any other refusal is the one given. */
  if (floating_tagged) {
    return "a floating editor to lay out";
  }
  *r_area = view_area;
  *r_region = region;
  return nullptr;
}

/** The frame in progress, for #frame_paint_cursors (main thread). */
static struct {
  bContext *C = nullptr;
  wmWindow *win = nullptr;
  ScrArea *area = nullptr;
  ARegion *region = nullptr;
} g_frame;

/**
 * The statistics overlay in SHARiT's frame, as Blender's path draws it after the scene
 * (`view3d_draw_region_info`): the same text, font, colors and place, in the region's pixel space
 * (its offset in the window added). Everything else that function draws is refused before
 * (#post_scene_refusal: viewport name, object info, FPS, grid unit, the minimal view axis,
 * annotations, the camera border, performance), so the statistics start at the first line. Not
 * drawn: the engines' own info lines (shader compilation messages), which Blender's path would
 * put above them while shaders compile. Drawn on every frame SHARiT's frame presents, never into
 * the kept image, like the paint cursors.
 *
 * \a warm: the same text into a tiny target before the frame's pass (#frame_region_info_warm).
 */
static void frame_region_info(const bool warm = false)
{
  bContext *C = g_frame.C;
  ARegion *region = g_frame.region;
  View3D *v3d = CTX_wm_view3d(C);
  if (v3d == nullptr || (v3d->flag2 & V3D_HIDE_OVERLAYS) ||
      (v3d->overlay.flag & V3D_OVERLAY_STATS) == 0 ||
      ed::sharit::view3d_info_native_takes(region))
  {
    return;
  }
  Main *bmain = CTX_data_main(C);
  Scene *scene = CTX_data_scene(C);
  ViewLayer *view_layer = CTX_data_view_layer(C);
  if (bmain == nullptr || scene == nullptr || view_layer == nullptr) {
    return;
  }
  if (warm) {
    /* Where the text lands doesn't matter: only the glyphs' upload. */
    GPU_viewport(0, 0, 4, 4);
    GPU_scissor(0, 0, 4, 4);
    wmOrtho2(0.0f, 4.0f, 0.0f, 4.0f);
    GPU_matrix_identity_set();
  }
  else {
    /* The region's pixel space (`ED_region_pixelspace`: its 0.01 offset), at its place in the
     * window. */
    const int2 win_size = WM_window_native_pixel_size(g_frame.win);
    wmWindowViewport(g_frame.win);
    wmOrtho2(-0.01f, float(win_size.x) - 0.01f, -0.01f, float(win_size.y) - 0.01f);
    GPU_matrix_identity_set();
    GPU_matrix_translate_2f(float(region->winrct.xmin), float(region->winrct.ymin));
  }

  const rcti *rect = ED_region_visible_rect(region);
  BLF_batch_draw_begin();
  const int xoffset = rect->xmin + (0.5f * U.widget_unit);
  int yoffset = rect->ymax - (0.1f * U.widget_unit);
  const uiFontStyle *fstyle = UI_FSTYLE_WIDGET;
  ui::fontstyle_set(fstyle);
  BLF_default_size(fstyle->points);
  BLF_set_default();
  const int font_id = BLF_default();
  float text_color[4], shadow_color[4];
  ED_view3d_text_colors_get(scene, v3d, text_color, shadow_color);
  BLF_color4fv(font_id, text_color);
  BLF_enable(font_id, BLF_SHADOW);
  BLF_shadow_offset(font_id, 0, 0);
  BLF_shadow(font_id, FontShadowType::Outline, shadow_color);
  /* `VIEW3D_OVERLAY_LINEHEIGHT`. */
  const int line_height = int(ui::style_get()->widget.points * UI_SCALE_FAC * 1.6f);
  View3D *v3d_local = v3d->localvd ? v3d : nullptr;
  ED_info_draw_stats(bmain, scene, view_layer, v3d_local, xoffset, &yoffset, line_height);
  BLF_default_size(UI_DEFAULT_TEXT_POINTS);
  BLF_disable(font_id, BLF_SHADOW);
  BLF_batch_draw_end();
}

/**
 * Before the frame's pass: the statistics' glyphs into the font's texture. A glyph drawn for the
 * first time (or after the font's glyph texture grew) is uploaded when the text is drawn, with a
 * blit that ends the GPU's render pass (Metal); inside the frame's pass that would end it with its
 * attachments in tile memory only (memoryless). So the same text is drawn first into a 4x4 target
 * outside any pass: its uploads happen there, and the frame's draw finds every glyph in place.
 * Also computes the statistics if they were cleared. One tiny pass per frame with statistics on.
 */
static void frame_region_info_warm()
{
  View3D *v3d = CTX_wm_view3d(g_frame.C);
  if (v3d == nullptr || (v3d->flag2 & V3D_HIDE_OVERLAYS) ||
      (v3d->overlay.flag & V3D_OVERLAY_STATS) == 0 ||
      ed::sharit::view3d_info_native_takes(g_frame.region))
  {
    return;
  }
  static GPUOffScreen *offscreen = nullptr;
  if (offscreen == nullptr) {
    offscreen = GPU_offscreen_create(4,
                                     4,
                                     false,
                                     gpu::TextureFormat::UNORM_8_8_8_8,
                                     GPU_TEXTURE_USAGE_ATTACHMENT,
                                     false,
                                     nullptr);
    if (offscreen == nullptr) {
      return;
    }
  }
  GPU_matrix_push_projection();
  GPU_matrix_push();
  GPU_offscreen_bind(offscreen, true);
  frame_region_info(true);
  GPU_offscreen_unbind(offscreen, true);
  GPU_matrix_pop();
  GPU_matrix_pop_projection();
}

/**
 * Blender's paint cursors in SHARiT's frame: called by the sculpt renderer inside the frame's
 * pass (`draw::sharit_frame::paint_cursor_draw_set`), in window space as the window's draw has
 * them after the regions (the renderer flips Y for the drawable). The region's statistics first
 * (#frame_region_info), as Blender's path draws them with the region, before the cursors.
 */
static void frame_paint_cursors()
{
  if (g_frame.C == nullptr) {
    return;
  }
  frame_region_info();
  wmWindowViewport(g_frame.win);
  wm_draw_region_paint_cursors(g_frame.C, g_frame.area, g_frame.region);
}

/** The window whose regions lost a redraw tag to #frame_untag_others (nullptr: none). */
static const wmWindow *g_untagged_window = nullptr;

void wm_sharit_frame_window_tag_full_redraw(wmWindow *win)
{
  bScreen *screen = WM_window_get_active_screen(win);
  if (screen == nullptr) {
    return;
  }
  /* Tags #frame_untag_others dropped asked for more than a redraw of what the region holds:
   * every region is built again, and the screen drawn. */
  const bool rebuild = g_untagged_window == win;
  if (rebuild) {
    g_untagged_window = nullptr;
    screen->do_draw = true;
  }
  ED_screen_areas_iter (win, screen, area) {
    for (ARegion &region : area->regionbase) {
      rebuild ? ED_region_tag_redraw(&region) : ED_region_tag_redraw_no_rebuild(&region);
    }
  }
  for (ARegion &region : screen->regionbase) {
    rebuild ? ED_region_tag_redraw(&region) : ED_region_tag_redraw_no_rebuild(&region);
  }
}

/**
 * After a frame of SHARiT's: the redraw tags of everything it doesn't draw are dropped. The
 * frame draws one region; the others have no size (else the frame is refused,
 * #window_refusal), and no draw of the window's ever clears their tags or the screen's, so the
 * window's redraw test stayed true and the same frame was drawn again every tick (2026-11-21:
 * 120 kept frames a second from the first notifier that tagged a collapsed region, until the
 * frame was left). Leaving SHARiT's frame tags the whole window again
 * (#wm_sharit_frame_window_tag_full_redraw), with a rebuild when a tag was dropped here.
 * `sharit_frame_untag_off_` "on": the tags stay (the control).
 */
static void frame_untag_others(wmWindow *win, const ARegion *drawn)
{
  bScreen *screen = WM_window_get_active_screen(win);
  if (screen == nullptr || GPU_ios_dev_switch("sharit_frame_untag_off_")) {
    return;
  }
  bool dropped = false;
  ED_screen_areas_iter (win, screen, area) {
    for (ARegion &region : area->regionbase) {
      if (&region != drawn && region.runtime->do_draw) {
        if (g_trace) {
          char detail[96];
          snprintf(detail,
                   sizeof(detail),
                   "space %d region type %d, %dx%d, visible %d",
                   int(area->spacetype),
                   int(region.regiontype),
                   int(region.winx),
                   int(region.winy),
                   int(region.runtime->visible));
          frame_trace("redraw tag dropped:", detail);
        }
        region.runtime->do_draw = 0;
        region.runtime->drawrct = rcti{};
        dropped = true;
      }
    }
  }
  if (screen->do_draw) {
    frame_trace("redraw tag dropped: the screen's");
    screen->do_draw = false;
    dropped = true;
  }
  if (dropped) {
    g_untagged_window = win;
  }
}

/**
 * Bench mode's target (`_sharit_frame.bench(True)`): a persistent offscreen texture shaped like
 * the drawable (window pixels, the drawable's format); freed when bench mode is off. Main thread,
 * with the window's GPU context active.
 */
static gpu::Texture *bench_target(const wmWindow *win, const bool bench)
{
  static gpu::Texture *texture = nullptr;
  const int2 size = WM_window_native_pixel_size(win);
  if (texture && (!bench || GPU_texture_width(texture) != size.x ||
                  GPU_texture_height(texture) != size.y))
  {
    GPU_texture_free(texture);
    texture = nullptr;
  }
  if (bench && texture == nullptr && size.x > 0 && size.y > 0) {
    texture = GPU_texture_create_2d("sharit_frame_bench",
                                    size.x,
                                    size.y,
                                    1,
                                    gpu::TextureFormat::SFLOAT_16_16_16_16,
                                    GPU_TEXTURE_USAGE_ATTACHMENT | GPU_TEXTURE_USAGE_SHADER_READ,
                                    nullptr);
  }
  return texture;
}

/** The window whose last frame SHARiT's frame drew (nullptr: none). */
static const wmWindow *g_last_sharit_window = nullptr;

bool wm_sharit_frame_front_buffer_stale(const wmWindow *win)
{
  return win != nullptr && g_last_sharit_window == win;
}

/** SHARiT's frame has drawn a region (#draw::sharit_frame::region_frame_drawn): only then does
 * Blender's path clear the regions' flags (never in styles 0 and 1). */
static bool g_region_frames_kept = false;

/** The region and the time of the last window frame SHARiT's frame drew (the wake frame). */
static const ARegion *g_last_sharit_region = nullptr;
static double g_last_sharit_frame_time = 0.0;

/**
 * The wake frame: input began (GHOST: a finger or the Pencil down, the Pencil starting to hover).
 * After a second or more without a frame, while SHARiT's frame is what the window shows, ask for
 * one frame that draws the scene again (see the engine's `frame_plan`), so the GPU is awake when
 * the stroke or orbit starts. `sharit_frame_wake_off_` "on": never (the control).
 */
static void frame_input_begin()
{
  if (g_last_sharit_window == nullptr || g_last_sharit_region == nullptr ||
      BLI_time_now_seconds() - g_last_sharit_frame_time < 1.0 ||
      draw::sharit_frame::bench_get() || GPU_ios_dev_switch("sharit_frame_wake_off_"))
  {
    return;
  }
  /* The window and the region may be gone since: find them again. */
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  if (wm == nullptr) {
    return;
  }
  for (wmWindow &win : wm->windows) {
    if (&win != g_last_sharit_window) {
      continue;
    }
    bScreen *screen = WM_window_get_active_screen(&win);
    if (screen == nullptr) {
      return;
    }
    for (ScrArea &area : screen->areabase) {
      for (ARegion &region : area.regionbase) {
        if (&region == g_last_sharit_region) {
          if (draw::sharit_frame::wake_request()) {
            ED_region_tag_redraw_no_rebuild(&region);
            frame_trace("wake requested");
          }
          return;
        }
      }
    }
    return;
  }
}

/**
 * A frame of \a win by SHARiT's frame if it applies. \a bench_region: a benchmark's redraw of that
 * region alone (#wm_sharit_frame_bench_draw_region), outside the window's draw: no swap follows,
 * and a refusal leaves the window's own state alone.
 */
static bool frame_draw(bContext *C, wmWindow *win, const ARegion *bench_region)
{
  ScrArea *area = nullptr;
  ARegion *region = nullptr;
  g_trace = GPU_ios_dev_switch("sharit_frame_trace_");
  frame_trace(bench_region ? "frame start (bench region)" : "frame start");
  const char *reason = window_refusal(C, win, &area, &region);
  if (bench_region && reason == nullptr && region != bench_region) {
    reason = "not the frame's region";
  }
  frame_trace("decision", reason ? reason : "SHARiT's frame");
  if (bench_region && reason) {
    draw::sharit_frame::last_frame_set(false, reason);
    draw::sharit_frame::other_path_frame();
    return false;
  }
  /* Bench mode: no drawable taken, the same pass into an offscreen texture, nothing presented. */
  const bool bench = draw::sharit_frame::bench_get();
  GHOST_iosSharitFrameBenchSet(bench);
  gpu::Texture *bench_texture = bench_target(win, bench && reason == nullptr);
  if (!reason && !bench) {
    frame_trace("take drawable");
  }
  void *drawable = (reason || bench) ? nullptr : GHOST_iosSharitFrameDrawableTexture();
  if (!reason && !bench) {
    frame_trace("drawable", drawable ? "taken" : "none");
  }
  gpu::Texture *target = reason ? nullptr :
                         bench  ? bench_texture :
                         drawable ? GPU_sharit_frame_wrap_drawable(drawable) :
                                    nullptr;
  if (reason == nullptr && target == nullptr) {
    reason = bench ? "no bench texture" : "no drawable";
  }

  if (target) {
    draw::sharit_frame::target_set(target);
    GPU_context_begin_frame(static_cast<GPUContext *>(win->runtime->gpuctx));
    CTX_wm_area_set(C, area);
    CTX_wm_region_set(C, region);
    g_frame = {C, win, area, region};
    /* Touch: the info text Blender's path would have written, read for the native readouts
     * (nothing drawn; their own update when it changed). */
    ED_view3d_region_info_native(C, region);
    frame_region_info_warm();
    draw::sharit_frame::paint_cursor_draw_set(frame_paint_cursors);
    draw::sharit_frame::region_set(region);
    frame_trace("draw region");
    wm_draw_region_test(C, area, region);
    frame_trace("region drawn");
    draw::sharit_frame::region_set(nullptr);
    draw::sharit_frame::paint_cursor_draw_set(nullptr);
    g_frame = {};
    CTX_wm_region_set(C, nullptr);
    CTX_wm_area_set(C, nullptr);
    GPU_context_end_frame(static_cast<GPUContext *>(win->runtime->gpuctx));
    const bool drawn = draw::sharit_frame::drawn_get();
    const char *engine_reason = draw::sharit_frame::engine_refusal_get();
    draw::sharit_frame::target_set(nullptr);
    if (drawn) {
      /* F3 measurement (test only, `sharit_frame_copy_test_`): copy the whole frame into a kept
       * image of the same shape, the copy a partial frame's kept image would pay each frame.
       * Bench mode only (the drawable may be framebuffer-only: no copies from it). */
      static gpu::Texture *copy_test = nullptr;
      if (bench && GPU_ios_dev_switch("sharit_frame_copy_test_")) {
        if (copy_test && (GPU_texture_width(copy_test) != GPU_texture_width(target) ||
                          GPU_texture_height(copy_test) != GPU_texture_height(target)))
        {
          GPU_TEXTURE_FREE_SAFE(copy_test);
        }
        if (copy_test == nullptr) {
          copy_test = GPU_texture_create_2d("sharit_frame_copy_test",
                                            GPU_texture_width(target),
                                            GPU_texture_height(target),
                                            1,
                                            GPU_texture_format(target),
                                            GPU_TEXTURE_USAGE_ATTACHMENT |
                                                GPU_TEXTURE_USAGE_SHADER_READ,
                                            nullptr);
        }
        if (copy_test) {
          GPU_texture_copy(copy_test, target);
        }
      }
      else if (copy_test) {
        GPU_TEXTURE_FREE_SAFE(copy_test);
      }
      if (bench) {
        /* Commit the frame's work now: the window's swap then neither takes a drawable nor
         * presents (finish() waits for it like any frame). A region's redraw has no swap. */
        GPU_flush();
        if (bench_region == nullptr) {
          GHOST_iosSharitFrameSkipPresent();
        }
      }
      else {
        frame_trace("present");
        GPU_sharit_frame_drawn(drawable);
      }
      frame_trace("frame done");
      draw::sharit_frame::last_frame_set(true, nullptr);
      /* Its depth wasn't written (memoryless): Blender's readers of the depth ask. */
      draw::sharit_frame::region_frame_drawn(region, true);
      g_region_frames_kept = true;
      g_last_sharit_window = win;
      if (bench_region == nullptr) {
        g_last_sharit_region = region;
        g_last_sharit_frame_time = BLI_time_now_seconds();
        GHOST_iosSharitFrameInputBeginFnSet(frame_input_begin);
        frame_untag_others(win, region);
      }
      return true;
    }
    reason = engine_reason ? engine_reason : "the sculpt renderer didn't draw";
  }

  frame_trace("Blender's path", reason);
  draw::sharit_frame::last_frame_set(false, reason);
  /* Blender's path draws the regions with their depth: a benchmark's region, else the whole
   * window (the refusal may come before the region is found, so every region of it). */
  if (bench_region) {
    draw::sharit_frame::region_frame_drawn(bench_region, false);
  }
  else if (bScreen *screen = g_region_frames_kept ? WM_window_get_active_screen(win) : nullptr) {
    for (ScrArea &other_area : screen->areabase) {
      for (ARegion &other_region : other_area.regionbase) {
        draw::sharit_frame::region_frame_drawn(&other_region, false);
      }
    }
  }
  /* F3: whatever SHARiT's frame kept is compared with nothing after this frame. */
  draw::sharit_frame::other_path_frame();
  if (bench_region) {
    return false;
  }
  if (g_last_sharit_window == win) {
    wm_sharit_frame_window_tag_full_redraw(win);
    g_last_sharit_window = nullptr;
  }
  return false;
}

bool wm_sharit_frame_draw_window(bContext *C, wmWindow *win)
{
  return frame_draw(C, win, nullptr);
}

bool wm_sharit_frame_bench_draw_region(bContext *C, wmWindow *win, ARegion *region)
{
  if (!draw::sharit_frame::bench_get()) {
    /* A region redraw outside bench mode is Blender's path: say so to `_sharit_frame.finish()`
     * (it reported the last window frame's path before: a comparison's "Blender's path" rows
     * read "sharit"), and the region's depth is Blender's again. SHARiT's interface only. */
    if (region != nullptr && region->regiontype == RGN_TYPE_WINDOW &&
        ELEM(U.interface_style.style,
             USER_INTERFACE_STYLE_NATIVE_IOS,
             USER_INTERFACE_STYLE_TOUCH))
    {
      draw::sharit_frame::last_frame_set(false, "region redraw outside bench mode");
      draw::sharit_frame::region_frame_drawn(region, false);
    }
    return false;
  }
  if (win == nullptr || region == nullptr ||
      region->regiontype != RGN_TYPE_WINDOW || win->runtime->gpuctx == nullptr ||
      GPU_context_active_get() != static_cast<GPUContext *>(win->runtime->gpuctx))
  {
    return false;
  }
  ScrArea *prev_area = CTX_wm_area(C);
  ARegion *prev_region = CTX_wm_region(C);
  /* As the window's draw has it around its frames (`wm_draw_update`). */
  GPU_render_begin();
  const bool drawn = frame_draw(C, win, region);
  GPU_render_end();
  CTX_wm_area_set(C, prev_area);
  CTX_wm_region_set(C, prev_region);
  return drawn;
}

}  // namespace blender

#endif /* WITH_APPLE_CROSSPLATFORM */
