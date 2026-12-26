/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * Classic Touch's screen frame (see `ED_sharit_frame.hh`). Run-time rectangles only: nothing it
 * does is written to a file.
 */

#include "BKE_global.hh"
#include "BKE_idprop.hh"
#include "BKE_layer.hh"
#include "BKE_main.hh"
#include "BKE_screen.hh"
#include "BKE_wm_runtime.hh"

#include "BLI_listbase_iterator.hh"
#include "BLI_listbase.hh"
#include "BLI_rect.hh"
#include "BLI_sharit_dev_switch.hh"
#include "BLI_time.hh"
#include "BLI_vector.hh"

#include "GPU_immediate.hh"
#include "GPU_shader.hh"

#include "UI_resources.hh"

#include "DNA_layer_types.h"
#include "DNA_object_types.h"
#include "DNA_screen_types.h"
#include "DNA_space_types.h"
#include "DNA_userdef_types.h"
#include "DNA_view2d_types.h"
#include "DNA_view3d_types.h"
#include "DNA_windowmanager_types.h"
#include "DNA_workspace_types.h"

#include <map>
#include <string>
#include <set>

#include "WM_api.hh"
#include "WM_types.hh"
#include "wm_event_system.hh"

#include "BLO_readfile.hh"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

#include "DNA_theme_types.h"

#include "ED_asset_shelf.hh"
#include "ED_fileselect.hh"
#include "ED_screen.hh"
#include "ED_sharit_frame.hh"
#include "ED_view3d.hh"

#include "sharit_internal.hh"

namespace blender::ed::sharit {

/** -=S=- (editors, 12-21, U6) The dock's panes (#DockPane), each opened on its own (one toolbar
 * icon each), when each was opened (a count: the 240 pt rule closes the oldest), and each open
 * one's place in the main window now (window pixels; empty while closed). */
static bool g_pane_open[DOCK_PANE_NUM] = {};
static uint64_t g_pane_opened_at[DOCK_PANE_NUM] = {};
static uint64_t g_pane_clock = 0;
static rcti g_pane_px[DOCK_PANE_NUM] = {};
/** Closed by the 240 pt rule since last asked (#frame_dock_pane_closed_by_room). */
static bool g_pane_closed_by_room[DOCK_PANE_NUM] = {};
/** The main window's top edge (window pixels), for a pane's place in points. */
static int g_pane_window_top_px = 0;
/** The main window's dock column's height and gap now (window pixels; 0: not laid out yet): the
 * 240 pt rule asks it when a pane opens. */
static int g_dock_height_px = 0;
static int g_dock_gap_px = 0;
/** -=S=- (editors, 12-21, U6 rule 14) The dock column's width as asked (points; dragged by the
 * person), and as laid out now after the clamp. */
static float g_dock_width_pt = 340.0f;
/** -=S=- (sculpt, 12-23, UX rule 27) The width and the drawer's height the layout uses: as asked when
 * the last full layout began (#frame_layout_begin). */
static float g_dock_width_laid_pt = 340.0f;
static float g_drawer_height_laid_pt = 0.0f;
/** The tool column's right edge (points; 0: none): the viewport's 400 pt start there. */
static float g_viewport_left_pt = 0.0f;
static float g_dock_width_now_pt = 340.0f;
/** -=S=- (interface, 12-24, UX rule 28; editors' plan) The heights a person gave the dock's panes,
 * as shares of the column, kept per set of open panes (a bit each): by set, not by pair, or with
 * three open one pair's share would contradict the other's. */
struct DockShares {
  uint8_t set = 0;
  float share[DOCK_PANE_NUM] = {};
};
static std::vector<DockShares> g_dock_shares;
/** The open set's, as the last full layout began (#frame_layout_begin; set 0: none given). */
static DockShares g_dock_shares_laid;
/** The panes' shares until a person changes them. */
static const float g_dock_default_shares[DOCK_PANE_NUM] = {
    35.0f, 65.0f, 50.0f, 50.0f};

static uint8_t dock_open_set()
{
  uint8_t set = 0;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    set |= g_pane_open[i] ? uint8_t(1 << i) : uint8_t(0);
  }
  return set;
}

static bool pane_open(const DockPane pane)
{
  return g_pane_open[int(pane)];
}
/** An editor by key, never by address: its screen's `session_uid`, its type and its place among all
 * of the screen's editors (Touch adds its editors at the list's end, so a place stays). */
struct PaneAreaKey {
  uint32_t screen_uid = 0;
  short spacetype = 0;
  int index = -1;
  bool operator==(const PaneAreaKey &o) const
  {
    return screen_uid == o.screen_uid && spacetype == o.spacetype && index == o.index;
  }
};

/* -=S=- (interface, 12-24, the user's rule 37) The frame's own marks on a screen, so in the file,
 * by the editors' places in its list (Touch adds its editors at the list's end, so a place stays).
 * Each starts with how many editors there were: fewer now (joined on the desktop), and the places
 * say nothing. */
static constexpr const char *k_drawer_tabs_prop = "sharit_drawer_tabs";
/** -=S=- (usd, 12-24, rule 41) In files of the builds that had an Asset Browser's pane in the dock:
 * the editor made for it (#area_old_assets_pane). Not written any more. */
static constexpr const char *k_assets_pane_prop = "sharit_assets_pane";
/** -=S=- (usd, 12-24) The workspace's own main editor, from before Touch's first split of it. */
static constexpr const char *k_main_editor_prop = "sharit_main_editor";

/* -=S=- (usd, 12-24) A mark's place has its editor's type beside it (0: a file of a build before;
 * the whole mark -1: its editor is gone). A join and a split on the desktop leave as many editors
 * at other places, an area swap other editors at the same ones. In a file opened, the types tell:
 * do they not fit, the marks say nothing. After that the marks follow their editors (#MarksSeen),
 * so that they are right in the file whatever was done on the desktop side in between. */
static int mark_place(const int32_t mark)
{
  return mark < 0 ? -1 : (mark & 0xffff);
}
static int32_t mark_of(const bScreen *screen, const int place)
{
  const ScrArea *area = static_cast<const ScrArea *>(BLI_findlink(&screen->areabase, place));
  return place | (area ? int32_t(area->spacetype) << 16 : 0);
}
/** A screen's editor as last seen: its area and what the area showed. The addresses are only
 * compared with those in the screen's list now, never read through, and all are taken anew at each
 * reading (but none while an editor is maximized). (No key can name it: type and place are what a
 * join and a swap change.) What remains: an editor freed and another of the same type made at both
 * its addresses between two readings, which puts a mark on the wrong editor and does no other
 * harm. */
struct SeenEditor {
  const ScrArea *area = nullptr;
  const SpaceLink *space = nullptr;
  int type = 0;
};
struct MarksSeen {
  bool fit = false;
  /** All of the screen's, by place. */
  std::vector<SeenEditor> editors;
};
/** By the screen's `session_uid` and the mark's name (one of the constants above). */
static std::map<std::pair<uint32_t, const char *>, MarksSeen> g_marks_seen;

/** Whether `area` is still the one that showed `was`: an editor turned into another type stays in
 * its area's list behind the new one, a swap of two areas puts copies in both. */
static bool area_keeps(const ScrArea &area, const SeenEditor &was)
{
  if (&area != was.area) {
    return false;
  }
  for (const SpaceLink &space : area.spacedata) {
    if (&space == was.space) {
      return space.spacetype == was.type;
    }
  }
  return false;
}

/** Where the editor that was at `place` when `seen` was filled is now; -1: joined away. Swapped
 * with another, it is where that one was; but the main editor is -1 then, as the sizes say which
 * of the two is the main one now (as in a file). */
static int seen_editor_place(const bScreen *screen,
                             const MarksSeen &seen,
                             const int place,
                             const bool is_main)
{
  if (place < 0 || place >= seen.editors.size()) {
    return -1;
  }
  const SeenEditor &was = seen.editors[place];
  const int now = BLI_findindex(&screen->areabase, was.area);
  const ScrArea *area = static_cast<const ScrArea *>(BLI_findlink(&screen->areabase, now));
  if (area == nullptr || is_main || area_keeps(*area, was)) {
    return (area && area_keeps(*area, was)) ? now : -1;
  }
  int i = 0;
  for (const ScrArea &other : screen->areabase) {
    if (&other != area && other.spacetype == was.type) {
      for (const SeenEditor &before : seen.editors) {
        if (before.area == &other && before.type == area->spacetype && !area_keeps(other, before)) {
          return i;
        }
      }
    }
    i++;
  }
  return -1;
}

static bool screen_marks_fit(const bScreen *screen, const char *name, MutableSpan<int32_t> v)
{
  const auto [it, first] = g_marks_seen.try_emplace({screen->id.session_uid, name});
  MarksSeen &seen = it->second;
  const int from = name == k_drawer_tabs_prop ? 3 : 1;
  bool maximized = false;
  std::vector<SeenEditor> editors;
  for (const ScrArea &area : screen->areabase) {
    maximized |= area.full != nullptr;
    editors.push_back(
        {&area, static_cast<const SpaceLink *>(area.spacedata.first()), area.spacetype});
  }
  if (first) {
    seen.fit = editors.size() >= v[0];
    for (int i = from; i < v.size() && seen.fit; i++) {
      const ScrArea *area = static_cast<const ScrArea *>(
          BLI_findlink(&screen->areabase, mark_place(v[i])));
      const int type = v[i] >> 16;
      /* (Maximized, an editor's place holds another for the while.) */
      if (v[i] >= 0 && type != 0 &&
          (area == nullptr || (area->full == nullptr && area->spacetype != type)))
      {
        seen.fit = false;
      }
    }
  }
  if (!seen.fit || maximized) {
    return seen.fit;
  }
  v[0] = editors.size();
  for (int i = from; i < v.size(); i++) {
    int place = mark_place(v[i]);
    if (place >= 0 && !seen.editors.empty()) {
      place = seen_editor_place(screen, seen, place, name == k_main_editor_prop);
    }
    /* (The old pane's mark has no type, for the builds that know only that form.) */
    v[i] = (place < 0 || name == k_assets_pane_prop) ? place : mark_of(screen, place);
  }
  seen.editors = std::move(editors);
  return true;
}

static Span<int32_t> screen_marks(const bScreen *screen, const char *name)
{
  const IDProperty *group = screen ? IDP_GetProperties(const_cast<ID *>(&screen->id)) : nullptr;
  const IDProperty *prop = group ? IDP_GetPropertyFromGroup(group, name) : nullptr;
  if (prop == nullptr || prop->type != IDP_ARRAY || prop->subtype != IDP_INT || prop->len < 2) {
    return {};
  }
  const MutableSpan<int32_t> v(
      static_cast<int32_t *>(IDP_array_voidp_get(const_cast<IDProperty *>(prop))), prop->len);
  if (!screen_marks_fit(screen, name, v)) {
    return {};
  }
  return v;
}

static void screen_marks_set(bScreen *screen, const char *name, const Span<int32_t> v)
{
  IDP_ReplaceInGroup(IDP_EnsureProperties(&screen->id), bke::idprop::create(name, v).release());
  g_marks_seen[{screen->id.session_uid, name}] = {true, {}};
}

static int area_place(const bScreen *screen, const ScrArea *area)
{
  return (screen && area) ? BLI_findindex(&screen->areabase, area) : -1;
}

static ScrArea *area_at_place(const bScreen *screen, const int place)
{
  return place < 0 ? nullptr :
                     static_cast<ScrArea *>(BLI_findlink(&screen->areabase, place));
}

/** -=S=- (usd, 12-24, the user's rule 41: "remove the asset library icon from the right tool bar.
 * Users can use the drawer") Whether `area` is the editor that the dock's Asset Browser pane made
 * for itself, in a file saved while there was one: it stays hidden, never the frame's own choice of
 * main or drawer editor nor a tab by itself, until the person picks the Asset Browser. */
static bool area_old_assets_pane(const bScreen *screen, const ScrArea &area)
{
  if (area.spacetype != SPACE_FILE) {
    return false;
  }
  const Span<int32_t> v = screen_marks(screen, k_assets_pane_prop);
  return !v.is_empty() && area_at_place(screen, mark_place(v[1])) == &area;
}

/** The key of `area` (unset: no screen of the main database holds it). */
static PaneAreaKey pane_area_key(const ScrArea &area)
{
  PaneAreaKey key;
  if (G_MAIN == nullptr) {
    return key;
  }
  for (bScreen &screen : G_MAIN->screens) {
    int index = 0;
    for (const ScrArea &a : screen.areabase) {
      if (&a == &area) {
        key.screen_uid = screen.id.session_uid;
        key.spacetype = area.spacetype;
        key.index = index;
        return key;
      }
      index++;
    }
  }
  return key;
}

static bool dock_any()
{
  for (const bool open : g_pane_open) {
    if (open) {
      return true;
    }
  }
  return false;
}
/** The drawer: one more of the workspace's editors (the Timeline first), floating along the
 * bottom of the main editor. Which editor (the user's pick; else the first timeline-type one)
 * and the editor picked to fill the window are kept by address only and looked up in the screen
 * before use (never read through). */
static bool g_drawer_open = false;
static int g_drawer_detent = 1;
static const ScrArea *g_drawer_pick = nullptr;
static const ScrArea *g_main_pick = nullptr;
static rcti g_drawer_rect_px = {0, 0, 0, 0};
/** Folded down to its handle; the height the user dragged it to (points; 0: the detent's); the
 * status bar's top (the drawer's bottom edge), in pixels; each workspace's own state. */
static bool g_drawer_collapsed = false;
static float g_drawer_height_pt = 0.0f;
static int g_drawer_base_px = 0;
/** The drawer's edge in this workspace: the left edge where Blender has the drawer's editor
 * beside the main one (UV Editing, Texture Paint), else the bottom (#ScreenRoles); the width the
 * user dragged a side drawer to (points; 0: half the window); and where a side drawer starts
 * under the native rows at the window's top (points from the top; 0: the default). */
static bool g_drawer_left = false;
static float g_drawer_width_pt = 0.0f;
static float g_drawer_side_top_pt = 0.0f;
static float g_drawer_side_top_now_pt = 0.0f; /* Where the side drawer starts now. */
struct DrawerState {
  bool open = false;
  bool collapsed = false;
  float height_pt = 0.0f;
  int detent = 1;
  bool shelf = false; /* The slot shows the asset shelf (its rows are the 3D view's own). */
  float width_pt = 0.0f;
};
/** By the file's own workspace (its name and its number in this session): a file loaded later
 * has workspaces of its own, which open as Blender arranges them, whatever a workspace of the
 * same name in the file before was left as. */
static std::map<std::string, DrawerState> g_drawer_states;
static std::string g_drawer_workspace;
/** Blender's own regions of the main 3D view. The native controls cover Object mode: in every
 * other mode Blender's header (its menus, the selection modes), tool settings and toolbar show
 * as well, so nothing of a mode is out of reach. Each can also be shown by hand (the Editors
 * list), as can the sidebar. */
static bool g_view3d_object_mode = true;
static bool g_show_header = false;
/** The main editor's header is SHARiT's described one (#frame_main_header_native_set). */
static bool g_main_header_native = false;
static bool g_show_toolbar = false;
static bool g_show_sidebar = false;
/** -=S=- (interface, 12-09) The touch layout shows the main 3D view's sidebar natively
 * (#frame_view3d_sidebar_native_set): Blender's own region doesn't draw. */
static bool g_view3d_sidebar_native = false;
/** -=S=- (interface, 12-09) With the native panel: its category is an add-on's the reader doesn't
 * read whole, so Blender's own region draws it, open by its own flag (N, View > Sidebar, the
 * rail's tab), in the panel's place (#frame_view3d_sidebar_blender_draws_set). */
static bool g_view3d_sidebar_blender_draws = false;
/** The asset shelf (and the little handle that reopens it at the view's lower edge): off, as the
 * tool column's Brushes button is the way to the brushes; the Editors list brings it back. */
static bool g_show_asset_shelf = false;
/** The drawer's slot shows the main 3D view's asset shelf instead of an editor (its Editors list
 * choice: "exactly where the timeline is"), where the mode has a shelf
 * (else the slot's editor, as before). */
static bool g_drawer_shelf = false;
/** The shelf in the slot, SHARiT's own view over the shelf's assets (Blender's shelf
 * region stays hidden): the main area's rectangle (window pixels), whether it shows, the slot's
 * top whatever it shows (0: nothing), and a new layout wanted when that moved while the dock is
 * open. Its sizes (points) come from the native view: the bar on top (catalogs, search), one row
 * of tiles, the padding under the last row; its row count is the shelf's own (Blender's
 * `AssetShelf.preferred_row_count`, saved with the 3D view). */
static rcti g_pane_rect_px = {0, 0, 0, 0};
static bool g_shelf_shown = false;
static int g_slot_top_px = 0;
static float g_shelf_bar_pt = 52.0f;
static float g_shelf_row_pt = 150.0f;
static float g_shelf_pad_pt = 10.0f;
static bool g_slot_dirty = false;

/** The native chrome over the main 3D view (UIKit points from the window's top left): Blender's
 * overlays there (navigation gizmo, its buttons, the view text) keep inside it. */
struct Chrome {
  float top = 0.0f;     /* The top row and the floating groups end here. */
  float left = 0.0f;    /* The tool column (and undo) end here. */
  float right_x = 0.0f; /* The right column (or the tab rail beside the dock) start here. */
  bool operator!=(const Chrome &o) const
  {
    return top != o.top || left != o.left || right_x != o.right_x;
  }
};
static Chrome g_chrome;
/** Where the dock may go (UIKit points; 0: the defaults): its top just under the floating
 * groups, its right edge just left of the right column (no wasted space). */
static float g_dock_top_pt = 0.0f;
static float g_dock_right_pt = 0.0f;
/** Room kept free above the dock's Properties (UIKit points): its strip of scene tabs. */
static float g_dock_properties_top_pt = 0.0f;
/** The drawer editor's native header bar (the Timeline's), in points (0: none, Blender's own
 * header): the drawer's area starts that much lower, the bar in the room it leaves, and Blender's
 * header region of that area takes none (#frame_set_drawer_header). */
static float g_drawer_header_pt = 0.0f;
/** That bar holds the editor's native header (the Timeline's): Blender's header region of the
 * drawer's area is hidden. Without (the bar has the editor's name and Fill Screen only),
 * Blender's header stays, as content under the bar. */
static bool g_drawer_header_native = false;
/** The native bar along the top of an editor the user put full screen (its name and Exit Full
 * Screen), in points (0: none): that editor starts that much lower (#frame_set_main_bar). */
static float g_main_bar_pt = 0.0f;
/** Fill Screen (Blender's Ctrl Space, from the drawer's bar): the drawer's editor that fills the
 * screen now, and the editor that was picked as the main one before it (null: the workspace's
 * own). Leaving puts both back and opens the drawer again (#frame_drawer_fill_set). By address
 * only, as the picks. */
/** What the main 3D view keeps of the window's height above a bottom drawer, in points (0: no
 * such floor): the layout's left column there needs it (#frame_set_main_view_floor). */
static float g_main_view_floor_pt = 0.0f;
static const ScrArea *g_fill_area = nullptr;
static const ScrArea *g_fill_main_before = nullptr;
static void fill_leave(const bScreen *screen);
/** The dock's rectangle in window pixels while it is open (the 3D view's overlays keep clear). */
static rcti g_dock_rect_px = {0, 0, 0, 0};
static bool g_chrome_dirty = false;
/** The main window's main 3D view region (compared, never read) and the window's height. */
static const ARegion *g_main_region = nullptr;
static int g_main_win_ymax = 0;
/** Window pixels per UIKit point (set by the native side; the iPad Pro's is 2). */
static float g_pixels_per_point = 2.0f;

void frame_set_pixels_per_point(const float scale)
{
  if (scale > 0.5f) {
    g_pixels_per_point = scale;
  }
}

bool frame_active()
{
  return U.interface_style.style == USER_INTERFACE_STYLE_TOUCH;
}

static int vert_area(const ScrArea &area)
{
  return (area.v4->vec.x - area.v1->vec.x) * (area.v2->vec.y - area.v1->vec.y);
}

/**
 * Which of a screen's editors is which in Touch: the one place that decides it. `main` fills the
 * window, `outliner` and `properties` are the dock's, `drawer` is the one the drawer's button
 * shows; every other editor is reached from the Editors list. How Blender weights a workspace is
 * read from its own saved layout (the areas' vertices, which the frame never changes), so each
 * workspace keeps its character:
 * - the main editor: the largest 3D view, else the largest editor;
 * - the dock's: the first Outliner and the first Properties that are not the main editor;
 * - the drawer's: the largest editor left (Geometry Nodes: its node editor; Shading: the Shader
 *   Editor; Compositing: the Image Editor; Scripting: the Text Editor; Layout: the Timeline),
 *   never a 3D view (Blender's own header and tool header would show in it; a 3D view left over
 *   is one of the Editors list's full screen editors). Until 11-28 it was the first timeline-type
 *   editor, else the first left: the drawer's button then opened the Timeline in Geometry Nodes
 *   and Info in Scripting, and the workspace's own editor was two taps away.
 * With `picks`, the user's choices from the Editors list come first (the editor put full screen,
 * the editor chosen for the drawer); without, the workspace's own arrangement.
 */
struct ScreenRoles {
  ScrArea *main = nullptr;
  ScrArea *outliner = nullptr;
  ScrArea *properties = nullptr;
  ScrArea *drawer = nullptr;
  /** Where the drawer is in this workspace, "as Blender arranges" (the user's decision 26): on
   * the left edge where Blender has the workspace's drawer editor beside the main one, to its
   * left (UV Editing, Texture Paint); else along the bottom (Shading, Animation, Geometry Nodes;
   * Compositing too, where Blender has it above: a vertical pair is always main above, second
   * below, by the master's ruling). The workspace's own arrangement: an editor picked for the
   * drawer from the Editors list shows in the same place. */
  bool drawer_left = false;
  /** The workspace has two main editors and opens with the second one showing: the drawer's
   * editor has at least a quarter of Blender's window. */
  bool drawer_opens = false;
};

/** An area's rectangle in Blender's saved layout (its vertices). */
static rcti vert_rect(const ScrArea &area)
{
  rcti r;
  BLI_rcti_init(&r, area.v1->vec.x, area.v4->vec.x, area.v1->vec.y, area.v2->vec.y);
  return r;
}

/** -=S=- (editors, 12-19, the master's decision for Build 9) A Preferences or Project Settings
 * area a file already holds (made in desktop Blender) is all Blender-drawn, and Touch no longer
 * offers either as an editor: in Touch it is no editor of the frame's (not the main one, the
 * drawer's, nor any of the Editors list's rows), so the workspace's next editor shows in its
 * place. The file's data is left as it is; Preferences stays on the app menu's native sheet.
 * Desktop is unchanged. */
static bool area_left_out(const bScreen *screen, const ScrArea &area)
{
  if (!ELEM(area.spacetype, SPACE_USERPREF, SPACE_PROJECT) || !frame_active()) {
    return false;
  }
  /* A screen of nothing else (Blender's own Preferences window) keeps it: an empty screen is no
   * better. */
  for (const ScrArea &other : screen->areabase) {
    if (!ELEM(other.spacetype, SPACE_USERPREF, SPACE_PROJECT)) {
      return true;
    }
  }
  return false;
}

/** -=S=- (editors, 12-22, the user's rule 18) Blender's File Browser (not the Asset Browser) is
 * in Touch only where the person puts it: the drawer's name button. It is never the frame's own
 * choice of main or drawer editor. A file the interim build of 12-21 saved with a File Browser pane
 * has that area, made by Touch's split at the main editor's foot: it stays hidden. */
static bool area_file_browser(const ScrArea &area)
{
  if (area.spacetype != SPACE_FILE) {
    return false;
  }
  const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area.spacedata.first());
  return sfile && sfile->browse_mode == FILE_BROWSE_MODE_FILES;
}

/** -=S=- (editors, 12-22) The drawer's editor as the frame last laid it out: its screen and its
 * place among the screen's editors (not its type: an editor the person turns into a File Browser
 * in the drawer, by Blender's editor-type menu or a script, stays the drawer's). */
struct DrawerKey {
  uint32_t screen_uid = 0;
  int index = -1;
  bool operator==(const DrawerKey &o) const
  {
    return screen_uid == o.screen_uid && index == o.index;
  }
};
static DrawerKey g_drawer_last;

static DrawerKey drawer_key(const bScreen *screen, const ScrArea *area)
{
  DrawerKey key;
  if (screen != nullptr && area != nullptr) {
    const int index = BLI_findindex(&screen->areabase, area);
    if (index >= 0) {
      key.screen_uid = screen->id.session_uid;
      key.index = index;
    }
  }
  return key;
}

/** -=S=- (interface, 12-24, the user's rule 37) An Asset Browser that no mark says is a pane's or a
 * tab's: no workspace of Blender's has one, and a file saved before the marks may hold the one the
 * dock's pane made. It is not the drawer's by itself, only while nothing else is. */
static bool area_asset_browser(const ScrArea &area)
{
  return area.spacetype == SPACE_FILE && !area_file_browser(area);
}

/** The drawer's tabs once the person changed them (none before: #frame_drawer_tabs), as places in
 * the screen's list of editors. */
struct DrawerTabs {
  std::vector<int> tabs;
  int showing = 0;
  /** Tabs closed whose editors no tab took since, the last one last. */
  std::vector<int> spare;
};

static DrawerTabs drawer_tabs_read(const bScreen *screen)
{
  DrawerTabs out;
  const Span<int32_t> v = screen_marks(screen, k_drawer_tabs_prop);
  if (v.size() < 3) {
    return out;
  }
  /* The number of editors, the tab showing, the number of tabs, the tabs, the spare ones. */
  const int num = std::clamp(v[2], 0, DRAWER_TABS_MAX);
  for (int i = 3; i < v.size(); i++) {
    const int place = mark_place(v[i]);
    const ScrArea *area = area_at_place(screen, place);
    std::vector<int> &to = i < 3 + num ? out.tabs : out.spare;
    /* (Only an editor that can be the drawer's, and each once.) */
    if (area == nullptr || area->spacetype == SPACE_VIEW3D || area_left_out(screen, *area) ||
        std::find(out.tabs.begin(), out.tabs.end(), place) != out.tabs.end())
    {
      continue;
    }
    if (i - 3 == v[1]) {
      out.showing = int(to.size());
    }
    to.push_back(place);
  }
  /* -=S=- (usd, 12-24) Never past the tabs, whatever the file says. */
  out.showing = std::clamp(out.showing, 0, std::max(int(out.tabs.size()) - 1, 0));
  return out;
}

static void drawer_tabs_write(bScreen *screen, const DrawerTabs &tabs)
{
  std::vector<int32_t> v = {
      BLI_listbase_count(&screen->areabase), tabs.showing, int(tabs.tabs.size())};
  for (const int place : tabs.tabs) {
    v.push_back(mark_of(screen, place));
  }
  for (const int place : tabs.spare) {
    v.push_back(mark_of(screen, place));
  }
  screen_marks_set(screen, k_drawer_tabs_prop, Span<int32_t>(v.data(), v.size()));
}

/** The editor the drawer shows by the person's pick on `screen` (null: the workspace's own). */
static const ScrArea *drawer_pick(const bScreen *screen, const DrawerTabs &tabs)
{
  if (area_place(screen, g_drawer_pick) >= 0) {
    return g_drawer_pick;
  }
  if (tabs.tabs.empty()) {
    return nullptr;
  }
  const ScrArea *showing = area_at_place(screen, tabs.tabs[tabs.showing]);
  for (int i = 0; showing == g_main_pick && i < int(tabs.tabs.size()); i++) {
    showing = area_at_place(screen, tabs.tabs[i]); /* (Its editor fills the screen: another.) */
  }
  return showing;
}

/** -=S=- (usd, 12-24) The main editor a mark names (#frame_main_area_keep), or null. */
static ScrArea *marked_main_area(const bScreen *screen)
{
  const Span<int32_t> v = screen_marks(screen, k_main_editor_prop);
  ScrArea *area = v.is_empty() ? nullptr : area_at_place(screen, mark_place(v[1]));
  return (area && !area_left_out(screen, *area) && !area_file_browser(*area) &&
          !area_old_assets_pane(screen, *area)) ?
             area :
             nullptr;
}

/** -=S=- (usd, 12-24) The editors' sizes in Blender's layout, by place, with Touch's own splits
 * undone: each made the list's last editor of the lower quarter of another (`area_split`, 0.25).
 * Taken back from the last one, they give the sizes the workspace had, also in a file saved
 * without a mark. None of the workspaces Blender comes with has such a pair of its own; a person's
 * or an add-on's stays one, in a workspace without any of the frame's marks. */
static std::vector<int> area_sizes_unsplit(const bScreen *screen)
{
  struct Side {
    const ScrArea *area;
    rcti rect;
    bool merged;
  };
  const IDProperty *group = IDP_GetProperties(const_cast<ID *>(&screen->id));
  const bool touched = group && (IDP_GetPropertyFromGroup(group, k_drawer_tabs_prop) ||
                                 IDP_GetPropertyFromGroup(group, k_assets_pane_prop) ||
                                 IDP_GetPropertyFromGroup(group, k_main_editor_prop));
  std::vector<Side> all;
  for (const ScrArea &area : screen->areabase) {
    all.push_back({&area, vert_rect(area), false});
  }
  for (int i = touched ? int(all.size()) - 1 : 0; i > 0; i--) {
    const rcti &low = all[i].rect;
    for (int j = 0; j < i; j++) {
      rcti &high = all[j].rect;
      if (low.xmin != high.xmin || low.xmax != high.xmax || low.ymax != high.ymin) {
        continue;
      }
      const int whole = high.ymax - low.ymin;
      if (std::abs(4 * (low.ymax - low.ymin) - whole) <= whole * 3 / 100 + 8) {
        high.ymin = low.ymin;
        all[i].merged = true;
      }
      break;
    }
  }
  std::vector<int> sizes;
  for (const Side &side : all) {
    sizes.push_back(side.merged ? 0 : BLI_rcti_size_x(&side.rect) * BLI_rcti_size_y(&side.rect));
  }
  return sizes;
}

static ScreenRoles screen_roles(const bScreen *screen, const bool picks)
{
  ScreenRoles roles;
  const DrawerTabs tabs = picks ? drawer_tabs_read(screen) : DrawerTabs();
  const ScrArea *pick = picks ? drawer_pick(screen, tabs) : nullptr;
  ScrArea *best_view = nullptr, *best_any = nullptr;
  /* -=S=- (usd, 12-24) The workspace's own main editor: each editor Touch makes takes a quarter of
   * it, and by size alone another one took its place (Compositing: after one). */
  ScrArea *own_main = marked_main_area(screen);
  const std::vector<int> sizes = area_sizes_unsplit(screen);
  int best_view_size = 0, best_any_size = 0, place = -1;
  for (ScrArea &area : const_cast<bScreen *>(screen)->areabase) {
    place++;
    if (area_left_out(screen, area)) {
      continue; /* -=S=- (editors, 12-19) */
    }
    if (picks && &area == g_main_pick) {
      roles.main = &area; /* The editor the user put full screen (this workspace's). */
    }
    if (own_main) {
      continue;
    }
    const int size = sizes[place];
    if (area.spacetype == SPACE_VIEW3D && (!best_view || size > best_view_size)) {
      best_view = &area;
      best_view_size = size;
    }
    if (area_file_browser(area) || area_old_assets_pane(screen, area)) {
      continue; /* -=S=- (editors, 12-22) Full screen only as the person's pick (above). */
    }
    if (!best_any || size > best_any_size) {
      best_any = &area;
      best_any_size = size;
    }
  }
  if (roles.main == nullptr) {
    roles.main = own_main;
  }
  if (roles.main == nullptr) {
    /* The workspace's largest 3D view, unless Blender gives it less than half the room of the
     * workspace's largest editor: then that editor fills the screen (Scripting: the Text Editor
     * has half of Blender's window, the 3D view a tenth; the user's decision 26). The 3D view is
     * then one of the Editors list's Full Screen rows. */
    roles.main = (best_view && int64_t(best_view_size) * 2 >= int64_t(best_any_size)) ?
                     best_view :
                     best_any;
  }
  for (ScrArea &area : const_cast<bScreen *>(screen)->areabase) {
    if (&area == roles.main) {
      continue; /* An Outliner or Properties put full screen isn't in the dock too. */
    }
    if (&area == pick || std::find(tabs.tabs.begin(),
                                   tabs.tabs.end(),
                                   area_place(screen, &area)) != tabs.tabs.end())
    {
      /* (editors, 12-07) The drawer's editor made an Outliner or Properties from the Editors
       * list stays the drawer's: the dock keeps its own. */
      continue;
    }
    if (area.spacetype == SPACE_OUTLINER && !roles.outliner) {
      roles.outliner = &area;
    }
    if (area.spacetype == SPACE_PROPERTIES && !roles.properties) {
      roles.properties = &area;
    }
  }
  ScrArea *largest = nullptr;
  ScrArea *assets = nullptr;
  int largest_size = 0; /* -=S=- (usd, 12-24) (An editor Touch made counts as nothing.) */
  place = -1;
  for (ScrArea &area : const_cast<bScreen *>(screen)->areabase) {
    place++;
    /* -=S=- (editors, 12-19) A left-out area is never the drawer's. */
    if (ELEM(&area, roles.main, roles.outliner, roles.properties) ||
        area.spacetype == SPACE_VIEW3D || area_left_out(screen, area))
    {
      continue;
    }
    if (&area == pick) {
      roles.drawer = &area;
    }
    if (area_file_browser(area) && !(drawer_key(screen, &area) == g_drawer_last)) {
      /* -=S=- (editors, 12-22) The drawer's only as the person's pick (above), or as the drawer's
       * editor turned into one. */
      continue;
    }
    if (area_old_assets_pane(screen, area)) {
      continue; /* -=S=- (usd, 12-24, rule 41) The drawer's only as the person's pick (above). */
    }
    if (area_asset_browser(area)) {
      assets = assets ? assets : &area; /* -=S=- (interface, 12-24, rule 37) */
      continue;
    }
    if (!largest || sizes[place] > largest_size) {
      largest = &area;
      largest_size = sizes[place];
    }
  }
  if (largest == nullptr) {
    largest = assets;
  }
  if (roles.drawer == nullptr) {
    roles.drawer = largest;
  }
  if (picks && roles.drawer != nullptr) {
    g_drawer_last = drawer_key(screen, roles.drawer);
  }
  if (largest != nullptr && roles.main != nullptr) {
    int64_t total = 0;
    for (const ScrArea &area : screen->areabase) {
      total += vert_area(area);
    }
    roles.drawer_opens = int64_t(vert_area(*largest)) * 4 >= total;
    /* Beside the main editor, to its left: the two share most of their height, and the drawer's
     * editor ends where the main one begins (or before). */
    const rcti m = vert_rect(*roles.main), d = vert_rect(*largest);
    const int shared = std::min(m.ymax, d.ymax) - std::max(m.ymin, d.ymin);
    const int lower = std::min(BLI_rcti_size_y(&m), BLI_rcti_size_y(&d));
    roles.drawer_left = shared * 2 > lower && BLI_rcti_cent_x(&d) < m.xmin + 4;
  }
  return roles;
}

/* -=S=- (usd, 12-24) See the header. */
void frame_main_area_keep(bScreen *screen)
{
  if (screen == nullptr || marked_main_area(screen) != nullptr) {
    return;
  }
  const int place = area_place(screen, screen_roles(screen, false).main);
  if (place >= 0) {
    const int32_t v[2] = {BLI_listbase_count(&screen->areabase), mark_of(screen, place)};
    screen_marks_set(screen, k_main_editor_prop, Span<int32_t>(v, 2));
  }
}

ScrArea *frame_default_main_area(const bScreen *screen)
{
  return screen_roles(screen, false).main;
}

ScrArea *frame_main_area(const bScreen *screen)
{
  return screen_roles(screen, true).main;
}

enum class Role { Main, DockOutliner, DockProperties, Drawer, Hidden, Keep };

bool frame_status_bar_hidden()
{
  /* Touch has no status bar (Apple's way: no permanent strip): what it said shows natively only
   * while there is something to say (a report, a running job: the touch layout's capsules), and
   * its row goes to the main editor and the drawer. The development switch `touch_statusbar_on_`
   * brings Blender's own bar back (bench builds only, -=S=- F6). */
  return frame_active() && !SHARIT_DEV_SWITCH("touch_statusbar_on_");
}

/** What the frame does with an area of `screen` (global areas included). */
static Role area_role(const bScreen *screen, const ScrArea *area)
{
  if (ED_area_is_global(area)) {
    /* Blender's top bar gives way to the native top row, its status bar to the native report
     * and job capsules (#frame_status_bar_hidden). */
    if (area->spacetype == SPACE_STATUSBAR) {
      return frame_status_bar_hidden() ? Role::Hidden : Role::Keep;
    }
    return area->spacetype == SPACE_TOPBAR ? Role::Hidden : Role::Keep;
  }
  const ScreenRoles roles = screen_roles(screen, true);
  if (area == roles.main) {
    return Role::Main;
  }
  if (area == roles.outliner) {
    return Role::DockOutliner;
  }
  if (area == roles.properties) {
    return Role::DockProperties;
  }
  return area == roles.drawer ? Role::Drawer : Role::Hidden;
}

static const wmWindow *window_of(const bScreen *screen)
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  if (wm == nullptr) {
    return nullptr;
  }
  for (wmWindow &win : wm->windows) {
    if (WM_window_get_active_screen(&win) == screen) {
      return &win;
    }
  }
  return nullptr;
}

static void set_rect(ScrArea *area, const rcti &rect)
{
  area->totrct = rect;
  area->winx = BLI_rcti_size_x(&rect) + 1;
  area->winy = BLI_rcti_size_y(&rect) + 1;
}

/** Off the window and one pixel big: no region fits, nothing draws, no event lands in it. */
static rcti hidden_rect()
{
  rcti r;
  BLI_rcti_init(&r, -8192, -8192, -8192, -8192);
  return r;
}

/** Whether the screen has an editor for the drawer (one more editor than the main one and the
 * dock's, not a 3D view). */
static bool screen_has_drawer(const bScreen *screen)
{
  for (ScrArea &a : const_cast<bScreen *>(screen)->areabase) {
    if (area_role(screen, &a) == Role::Drawer) {
      return true;
    }
  }
  return false;
}

static bool is_main_window(const wmWindow *win)
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  return win != nullptr && wm != nullptr && win == wm->windows.first();
}

/** The main window's main 3D view's asset shelf (the shelf instance for the mode: Sculpt's and
 * the paint modes' brushes, Pose mode's poses), else null. */
static AssetShelf *main_view_shelf(const bScreen *screen)
{
  if (!frame_active() || screen == nullptr || !is_main_window(window_of(screen))) {
    return nullptr;
  }
  ScrArea *area = frame_main_area(screen);
  return (area && area->spacetype == SPACE_VIEW3D) ? asset::shelf::active_shelf_from_area(area) :
                                                      nullptr;
}

static int shelf_rows(const AssetShelf *shelf)
{
  return std::clamp(int(shelf->preferred_row_count), 1, 12);
}

/**
 * -=S=- (editors, 12-21, the user's toolbar, U6) The dock's open panes stacked in its column
 * `dock` (window pixels), in the toolbar's order, `gap` apart, into `r_panes` (empty for a closed
 * one). Their heights share the column by weight, the Outliner and Properties alone as before
 * (35 % and the rest), the others even, none under 240 pt. A column made shorter by something
 * else (the drawer shown, a smaller window) closes nothing: the panes share what there is, evenly,
 * and have their room again when it comes back (the 240 pt rule closes a pane only when one more
 * is opened, #frame_dock_pane_set).
 */
static void dock_stack_layout(
    const rcti &dock, const int gap, const float s, const bool main, rcti r_panes[DOCK_PANE_NUM])
{
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    r_panes[i] = rcti{0, 0, 0, 0};
  }
  const int height = BLI_rcti_size_y(&dock);
  const int min_px = int(240.0f * s);
  if (main) {
    g_dock_height_px = height;
    g_dock_gap_px = gap;
  }
  bool open[DOCK_PANE_NUM];
  std::copy(g_pane_open, g_pane_open + DOCK_PANE_NUM, open);
  int count = 0;
  for (const bool o : open) {
    count += o ? 1 : 0;
  }
  if (count == 0) {
    return;
  }
  const bool squashed = count * min_px + (count - 1) * gap > height;
  /* -=S=- (interface, 12-24, rule 28) The heights the person gave these panes. */
  const bool given = g_dock_shares_laid.set != 0 && g_dock_shares_laid.set == dock_open_set();
  /* Today's two: the Outliner above, 35 % of the column. */
  if (!given && count == 2 && open[int(DockPane::Outliner)] && open[int(DockPane::Properties)]) {
    const int split = dock.ymax - int(float(height) * 0.35f);
    r_panes[int(DockPane::Outliner)] = dock;
    r_panes[int(DockPane::Outliner)].ymin = split + gap / 2;
    r_panes[int(DockPane::Properties)] = dock;
    r_panes[int(DockPane::Properties)].ymax = split - gap / 2;
    return;
  }
  const float *weights = given ? g_dock_shares_laid.share : g_dock_default_shares;
  const int room = height - (count - 1) * gap;
  if (squashed) {
    /* (Too short for them all at 240 pt: even shares, nothing closed.) */
    int top = dock.ymax, last = -1;
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      if (open[i]) {
        r_panes[i] = dock;
        r_panes[i].ymax = top;
        r_panes[i].ymin = top - room / count;
        top = r_panes[i].ymin - gap;
        last = i;
      }
    }
    r_panes[last].ymin = dock.ymin;
    return;
  }
  /* By weight; one that would be under the least gets the least, the rest share what is left. */
  int heights[DOCK_PANE_NUM] = {};
  bool fixed[DOCK_PANE_NUM] = {};
  for (int pass = 0; pass < DOCK_PANE_NUM; pass++) {
    float weight = 0.0f;
    int left = room;
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      if (open[i]) {
        if (fixed[i]) {
          left -= min_px;
        }
        else {
          weight += weights[i];
        }
      }
    }
    bool more = false;
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      if (open[i] && !fixed[i]) {
        const float round = given ? 0.5f : 0.0f;
        heights[i] = weight > 0.0f ? int(float(left) * weights[i] / weight + round) : 0;
        if (heights[i] < min_px) {
          fixed[i] = true;
          heights[i] = min_px;
          more = true;
        }
      }
    }
    if (!more) {
      break;
    }
  }
  int top = dock.ymax;
  int last = -1;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    if (!open[i]) {
      continue;
    }
    r_panes[i] = dock;
    r_panes[i].ymax = top;
    r_panes[i].ymin = top - heights[i];
    top = r_panes[i].ymin - gap;
    last = i;
  }
  r_panes[last].ymin = dock.ymin; /* (The last one down to the column's foot.) */
}

void frame_layout_begin(const wmWindow *win)
{
  if (is_main_window(win)) {
    g_dock_width_laid_pt = g_dock_width_pt;
    g_drawer_height_laid_pt = g_drawer_height_pt;
    /* -=S=- (interface, 12-24, rule 28) */
    g_dock_shares_laid = DockShares{};
    for (const DockShares &shares : g_dock_shares) {
      if (shares.set == dock_open_set()) {
        g_dock_shares_laid = shares;
      }
    }
  }
}

void frame_layout_end(const wmWindow *win)
{
  if (frame_active() && is_main_window(win) && dock_any()) {
    dock_moved();
  }
}

void frame_area_rect(const bScreen *screen, ScrArea *area, const rcti *window_rect)
{
  if (!frame_active() || screen == nullptr) {
    return;
  }
  const bScreen *owner = screen;
  const Role role = area_role(owner, area);
  if (role == Role::Keep) {
    return;
  }
  if (role == Role::Hidden) {
    set_rect(area, hidden_rect());
    return;
  }
  const wmWindow *win = window_of(owner);
  rcti full = *window_rect;
  if (win) {
    WM_window_rect_calc(win, &full);
  }
  /* The editor fills the window up to the top edge (the native top row floats over it) and
   * down to the bottom edge; with Blender's own status bar shown (the development switch), down
   * to that bar, which `window_rect` excludes. */
  rcti main = *window_rect;
  main.ymax = full.ymax;
  if (frame_status_bar_hidden()) {
    main.ymin = full.ymin;
  }
  /* The dock: one floating panel on the right, below the top row; Outliner above Properties. */
  const float s = g_pixels_per_point;
  /* Right of the dock: the right column of dock buttons (16 pt margin, 52 pt, 10 pt gap). */
  /* The dock fills the room between the native controls with the groups' own spacing (10 pt):
   * under the floating groups, left of the right column, above Blender's status bar. */
  const int spacing = int(10.0f * s), gap = int(8.0f * s);
  const int dock_right = g_dock_right_pt > 0.0f ? int(g_dock_right_pt * s) :
                                                  main.xmax - int(78.0f * s);
  /* -=S=- (editors, 12-21, U6 rule 14) The column's width: as dragged, from 280 pt to as wide as
   * leaves the viewport 400 pt beside the tool column (its right edge, #frame_set_chrome's left;
   * the window's left edge without one), 340 pt until dragged. */
  const int view_left = g_viewport_left_pt > 0.0f ? int(g_viewport_left_pt * s) : main.xmin;
  const int width = std::clamp(int(g_dock_width_laid_pt * s),
                               int(280.0f * s),
                               std::max(int(280.0f * s), dock_right - view_left - int(400.0f * s)));
  if (is_main_window(win)) {
    g_dock_width_now_pt = float(width) / s;
  }
  const int dock_top = g_dock_top_pt > 0.0f ? full.ymax - int(g_dock_top_pt * s) :
                                              main.ymax - int(116.0f * s);
  /* The drawer: the whole width, flush on the status bar (the user: "timeline should
   * stretch the whole length of the bottom of the interface, there should be no space under
   * it ... nothing is behind it"). A third of the height under the floating groups by default
   * (small, medium, large), or the height it was dragged to, between 120 pt and two thirds of
   * it (the user's decision 26; half until 11-29). */
  static const float detents[3] = {0.22f, 0.34f, 0.5f};
  g_drawer_base_px = main.ymin;
  /* The slot shows the asset shelf where it's the choice and the mode has one: SHARiT's
   * own view across the width, flush on the status bar, as tall as its bar and the
   * shelf's rows. */
  const bool slot_open = g_drawer_open && !g_drawer_collapsed;
  int shelf_height = 0;
  if (const AssetShelf *shelf = (slot_open && g_drawer_shelf) ? main_view_shelf(owner) : nullptr) {
    shelf_height = int((g_shelf_bar_pt + float(shelf_rows(shelf)) * g_shelf_row_pt +
                        g_shelf_pad_pt) *
                       s);
  }
  const bool shelf_shown = shelf_height > 0;
  /* An editor shown: switched on, not folded, not the shelf, and an editor to show (switched on
   * in a workspace with none, nothing is on screen and nothing keeps room for it). */
  const bool drawer_shown = slot_open && !shelf_shown && screen_has_drawer(owner);
  if (!drawer_shown) {
    g_drawer_rect_px = rcti{0, 0, 0, 0};
  }
  const int drawer_room = dock_top - main.ymin;
  int drawer_height = g_drawer_height_laid_pt > 0.0f ?
                          int(g_drawer_height_laid_pt * s) :
                          int(float(drawer_room) * detents[std::clamp(g_drawer_detent, 0, 2)]);
  int drawer_max = drawer_room * 2 / 3;
  if (g_main_view_floor_pt > 0.0f) {
    /* Above a 3D view, never so tall that the view's tool column has no whole tool left over
     * Undo, Redo and the puck's place (at two thirds of an iPad's height the column was a
     * sliver and no tool could be reached); never under half of the room, the limit until
     * 11-29. */
    const ScrArea *main_area = screen_roles(owner, true).main;
    if (main_area != nullptr && main_area->spacetype == SPACE_VIEW3D) {
      drawer_max = std::min(drawer_max,
                            std::max(drawer_room / 2,
                                     full.ymax - main.ymin - int(g_main_view_floor_pt * s)));
    }
  }
  drawer_height = std::clamp(drawer_height, int(120.0f * s), std::max(int(120.0f * s), drawer_max));
  rcti drawer_rect;
  BLI_rcti_init(&drawer_rect, main.xmin, main.xmax, main.ymin, main.ymin + drawer_height);
  /* The drawer on the left edge (#ScreenRoles::drawer_left): the same drawer on another edge,
   * from under the native rows at the window's top down to its bottom; half the window wide, or
   * as wide as it was dragged, between 320 pt and two thirds of the window, and never so wide
   * that the main editor beside it has less than 320 pt in sight left of the open dock (it
   * narrows while the dock is open and is back when the dock closes). */
  const bool drawer_left = drawer_shown && screen_roles(owner, true).drawer_left;
  if (drawer_left) {
    const int min_w = int(320.0f * s);
    const int window_w = BLI_rcti_size_x(&main) + 1;
    int w = g_drawer_width_pt > 0.0f ? int(g_drawer_width_pt * s) : window_w / 2;
    w = std::clamp(w, min_w, std::max(min_w, window_w * 2 / 3));
    /* (What is in sight of the main editor: between its tool column, 78 pt with its margins,
     * and the open dock, or the Properties' tab rail that stands left of it, 52 pt.) */
    int right_edge = main.xmax;
    if (dock_any()) {
      right_edge = dock_right - width - spacing -
                   (pane_open(DockPane::Properties) ? int(52.0f * s) : 0);
    }
    w = std::min(w, std::max(min_w, right_edge - main.xmin - min_w - int(78.0f * s)));
    const float top_pt = g_drawer_side_top_pt > 0.0f ? g_drawer_side_top_pt :
                         g_chrome.top > 0.0f         ? g_chrome.top :
                                                       104.0f;
    BLI_rcti_init(&drawer_rect, main.xmin, main.xmin + w - 1, main.ymin,
                  full.ymax - int(top_pt * s));
    if (is_main_window(win)) {
      g_drawer_side_top_now_pt = top_pt;
    }
  }
  if (is_main_window(win)) {
    g_drawer_left = drawer_left;
  }
  /* The slot's top (inclusive; 0: nothing in it). */
  const int slot_top = shelf_shown                   ? main.ymin + shelf_height - 1 :
                       (drawer_shown && !drawer_left) ? drawer_rect.ymax :
                                                        0;
  if (is_main_window(win)) {
    BLI_rcti_init(&g_pane_rect_px, main.xmin, main.xmax, main.ymin, main.ymax);
    g_shelf_shown = shelf_shown;
    if (slot_top != g_slot_top_px) {
      g_slot_top_px = slot_top;
      g_slot_dirty = g_slot_dirty || dock_any();
    }
  }
  rcti dock;
  /* The dock ends above the drawer's slot while it shows something. */
  BLI_rcti_init(&dock, dock_right - width, dock_right,
                (slot_top > 0 ? slot_top : main.ymin) + spacing, dock_top);
  /* -=S=- (editors, 12-21, U6) Its panes' places, in the toolbar's order. */
  rcti panes[DOCK_PANE_NUM];
  dock_stack_layout(dock, gap, s, is_main_window(win), panes);
  if (is_main_window(win)) {
    std::copy(panes, panes + DOCK_PANE_NUM, g_pane_px);
    g_pane_window_top_px = full.ymax;
    g_dock_rect_px = dock_any() ? dock : rcti{0, 0, 0, 0};
  }
  if (role == Role::Main) {
    /* The 3D view stays the whole window: the dock floats over it (the viewport
     * runs on behind the dock). Events over the dock go to the dock only, and the dock is drawn
     * over the view (see #frame_area_covered, #frame_area_floats). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    const bool main_window = wm && win == wm->windows.first();
    if (area->spacetype != SPACE_VIEW3D && main_window) {
      /* Another editor full screen (Blender's own drawing, with its header): under the native
       * top row and left of the right column, which would cover its controls. */
      rcti r = main;
      r.ymax = full.ymax - int((g_chrome.top > 0.0f ? g_chrome.top : 64.0f) * s);
      /* An editor the user put full screen: its native bar (its name, Exit Full Screen) has the
       * strip above it. */
      r.ymax -= int(g_main_bar_pt * s);
      r.xmax = dock_right + spacing / 2;
      /* Unlike the 3D view, this editor is Blender's own drawing with its own header, toolbar and
       * sidebar at its edges, so nothing native may float over it (in the
       * Rendering workspace the Image Editor's sidebar lay across the dock, its header behind
       * the tab strip). It ends left of the dock while the dock is open, right of the native
       * left column, and above the drawer. */
      if (dock_any()) {
        r.xmax = dock.xmin - spacing;
      }
      /* And left of the native views on the right (the dock's tab rail stands left of the dock;
       * the right column when the dock is closed). */
      if (g_chrome.right_x > 0.0f) {
        r.xmax = std::min(r.xmax, int(g_chrome.right_x * s) - spacing);
      }
      if (g_chrome.left > 0.0f) {
        r.xmin = std::max(r.xmin, int(g_chrome.left * s) + spacing);
      }
      /* Down to the drawer's top: the divider is a hairline on that edge, its touch zone
       * straddling it over both panes (Apple's split-view divider), no space kept. Beside a
       * drawer on the left edge: from its right edge. */
      if (drawer_left) {
        r.xmin = std::max(r.xmin, drawer_rect.xmax + 1);
      }
      else if (drawer_shown && drawer_rect.ymax + 1 < r.ymax - int(200.0f * s)) {
        r.ymin = std::max(r.ymin, drawer_rect.ymax + 1);
      }
      if (BLI_rcti_size_x(&r) < int(240.0f * s)) {
        r.xmin = main.xmin; /* (A window too narrow for all of it keeps a usable editor.) */
      }
      set_rect(area, r);
      g_main_region = nullptr;
      return;
    }
    /* A drawer on the left edge: the 3D view is the part beside it, as in Blender's own split
     * (its middle, its gizmo and the view text are in what is seen). */
    if (drawer_left && main_window) {
      main.xmin = drawer_rect.xmax + 1;
    }
    else if (drawer_shown && main_window && drawer_rect.ymax + 1 < main.ymax - int(200.0f * s)) {
      /* And above a drawer along the bottom, for the same reason: with the drawer over the
       * view's lower part, what the view is centred on (the cube, as Shading or Geometry Nodes
       * opens with its drawer showing) sat half behind the drawer's top edge. */
      main.ymin = drawer_rect.ymax + 1;
    }
    set_rect(area, main);
    /* The main window's 3D view: its overlays keep inside the native chrome. */
    if (main_window && area->spacetype == SPACE_VIEW3D) {
      g_main_region = BKE_area_find_region_type(area, RGN_TYPE_WINDOW);
      g_main_win_ymax = full.ymax;
    }
    return;
  }
  if (role == Role::Drawer) {
    if (!drawer_shown) {
      g_drawer_rect_px = rcti{0, 0, 0, 0};
      set_rect(area, hidden_rect());
      return;
    }
    g_drawer_rect_px = drawer_rect;
    rcti r = drawer_rect;
    if (g_drawer_header_pt > 0.0f) {
      r.ymax -= int(g_drawer_header_pt * s);
    }
    set_rect(area, r);
    return;
  }
  const DockPane pane = role == Role::DockOutliner ? DockPane::Outliner : DockPane::Properties;
  if (!pane_open(pane) || BLI_rcti_size_y(&panes[int(pane)]) <= 0) {
    set_rect(area, hidden_rect());
    return;
  }
  /* -=S=- (editors, 12-21, U6) Its place in the stack (#dock_stack_layout). */
  rcti r = panes[int(pane)];
  if (role == Role::DockProperties) {
    r.ymax -= int(g_dock_properties_top_pt * s);
  }
  set_rect(area, r);
}

/** Hidden by Blender's own switch (View > Sidebar...; a region that hides with the one before
 * it, as the asset shelf's tab bar). A region the frame lets through that Blender hides would
 * show only its reopen arrow: the frame hides it too (else "a triangle shows up
 * with an empty interface"). */
static bool blender_hides(const ARegion *region)
{
  return (region->flag & RGN_FLAG_HIDDEN) ||
         ((region->alignment & RGN_ALIGN_HIDE_WITH_PREV) && region->prev &&
          (region->prev->flag & RGN_FLAG_HIDDEN));
}

static bool native_region_registered(const ARegion *region);

bool frame_drawer_sidebar_native(const int spacetype)
{
  /* -=S=- (editors, 12-11) And the Dope Sheet's (`action_drawer_sidebar_set`). */
  return ELEM(spacetype, SPACE_CLIP, SPACE_ACTION);
}

/* -=S=- (interface, 12-16, with the master's word) See `ED_sharit_frame.hh`. */
bool frame_drawer_sidebar_read(const int spacetype)
{
  /* (The animation editors first; the Sequencer and the Text Editor follow in their own
   * patches, each with its measured list.) -=S=- (interface, 12-18, with the master's word, for
   * Build 9) And the node editors' (as the main one's, editors' run 152): the panels the reader
   * reads whole, Node > Node left out until it is. */
  return ELEM(spacetype, SPACE_NLA, SPACE_GRAPH, SPACE_NODE);
}

/* -=S=- (editors, 12-24, rule 36b) See `ED_sharit_frame.hh`. */
bool frame_catalogs_region(const ScrArea *area, const ARegion *region)
{
  if (!frame_active() || area == nullptr || region == nullptr || ED_area_is_global(area) ||
      area->spacetype != SPACE_FILE || region->regiontype != RGN_TYPE_TOOLS)
  {
    return false;
  }
  const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
  return sfile && sfile->browse_mode == FILE_BROWSE_MODE_ASSETS;
}

/* -=S=- (editors, 12-24, A62) See `ED_sharit_frame.hh`. */
bool frame_catalogs_narrow(const ScrArea *area)
{
  return area && BLI_rcti_size_x(&area->totrct) + 1 <
                     int((frame_catalogs_width_min + frame_catalogs_rest_min) * UI_SCALE_FAC);
}

/** The catalogs' region that is over its assets, by its serial (never given again); 0: none. */
static uint32_t g_catalogs_over = 0;

bool frame_catalogs_over(const ScrArea *area)
{
  const ARegion *region = (area && g_catalogs_over && frame_active()) ?
                              BKE_area_find_region_type(area, RGN_TYPE_TOOLS) :
                              nullptr;
  if (region == nullptr || region->runtime->serial != g_catalogs_over) {
    return false;
  }
  if (!frame_catalogs_narrow(area)) {
    g_catalogs_over = 0; /* (Wide again: narrow the next time, it starts closed.) */
    return false;
  }
  return true;
}

void frame_catalogs_over_set(bContext *C, ScrArea *area, const bool over)
{
  ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_TOOLS) : nullptr;
  g_catalogs_over = (over && region) ? region->runtime->serial : 0;
  if (frame_catalogs_region(area, region)) {
    ED_region_visibility_change_update_ex(C, area, region, !over, true);
  }
}

/* -=S=- (editors, 12-24) See `ED_sharit_frame.hh`. */
void frame_file_unlight(ScrArea *area, const ARegion *region)
{
  if (!frame_active() || area == nullptr || area->spacetype != SPACE_FILE ||
      (region && region->regiontype != RGN_TYPE_WINDOW))
  {
    return;
  }
  const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
  FileSelectParams *params = sfile ? ED_fileselect_get_active_params(sfile) : nullptr;
  if (params && params->highlight_file != -1) {
    params->highlight_file = -1;
    ED_area_tag_redraw(area);
  }
}

/* -=S=- (editors, 12-24, A75) See `ED_sharit_frame.hh`. */
bool frame_file_lit()
{
  if (!frame_active() || WM_ios_touch_last_is_hover() || WM_ios_touch_finger_down()) {
    return true;
  }
  /* A mouse or trackpad comes as neither: not a finger, and no tablet, which the Pencil has. */
  const wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) :
                                       nullptr;
  const wmWindow *win = wm ? static_cast<const wmWindow *>(wm->windows.first()) : nullptr;
  return win && win->runtime->eventstate && !WM_ios_touch_last_is_finger() &&
         !win->runtime->eventstate->tablet.is_motion_absolute;
}

bool frame_region_hidden(const ScrArea *area, const ARegion *region)
{
  if (!frame_active() || area == nullptr || region == nullptr || ED_area_is_global(area)) {
    return false;
  }
  const int type = region->regiontype;
  if (type != RGN_TYPE_WINDOW && frame_area_system_view(area)) {
    /* -=S=- (editors, 12-22, rule 19) A system view over the editor (usd's browser): nothing else
     * of the editor's shows, its header included (the bar over it has no groups for it). */
    return true;
  }
  if (frame_catalogs_region(area, region)) {
    /* -=S=- (editors, 12-24, rule 36b) No reopen arrow. (A62) Nor a list too narrow to read. */
    return frame_catalogs_narrow(area) ? !frame_catalogs_over(area) : blender_hides(region);
  }
  if (type == RGN_TYPE_HUD) {
    /* Blender's redo panel ("Adjust Last Operation"), in whichever editor the operator ran: the
     * touch layout's capsule and its native popover stand in for it (`redo_panel_wanted`). */
    return true;
  }
  if (ELEM(type, RGN_TYPE_TOOLS, RGN_TYPE_UI) && frame_drawer_sidebar_native(area->spacetype)) {
    /* (editors, 12-07: decision 40) The drawer's editor whose sidebar and tool region show
     * natively from the drawer's bar (its Sidebar button): Blender's own go there. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
  }
  if (type == RGN_TYPE_UI && frame_drawer_sidebar_read(area->spacetype)) {
    /* -=S=- (interface, 12-16, with the master's word: the user's rule of 12-14) The drawer's
     * editor whose sidebar the bar's Sidebar button shows natively, read by the layout reader
     * (a panel not read whole is left out of Touch): Blender's own sidebar is not drawn there.
     * Desktop style keeps it (#frame_active above). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
  }
  if (ELEM(type, RGN_TYPE_ASSET_SHELF, RGN_TYPE_ASSET_SHELF_HEADER) &&
      !ELEM(area->spacetype, SPACE_IMAGE, SPACE_VIEW3D))
  {
    /* -=S=- (interface, 12-18, with the master's word, for Build 9) The drawer's editor's asset
     * shelf and its header (the Compositor's node groups): left out of Touch for 1.05, until a
     * native shelf stands in for them. Desktop style keeps them (#frame_active above). The
     * Image Editor's and the 3D view's have their own rules (below). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
  }
  if (type == RGN_TYPE_TOOLS && area->spacetype == SPACE_FILE) {
    /* -=S=- (interface, 12-18, with the master's word, for Build 9) The drawer's File Browser's
     * bookmarks (System, Favorites, Recent): Blender-drawn, nothing native stands in for them
     * yet, so left out of Touch for 1.05 (the folder is the header's path). Not the Asset
     * Browser's catalogs: a native list. */
    const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && sfile && sfile->browse_mode == FILE_BROWSE_MODE_FILES &&
        area_role(screen, area) == Role::Drawer)
    {
      return true;
    }
  }
  if (type == RGN_TYPE_TOOL_HEADER && area->spacetype == SPACE_IMAGE) {
    /* -=S=- (editors, 12-12: decision 40, Image piece 2) The drawer's Image Editor's tool header
     * (the active tool's and the brush's settings), while its canvas is native: the drawer bar's
     * Sidebar button shows them (its sidebar's Tool tab, interface's area sidebar set). The main
     * Image Editor's (piece 2b): the dock's Tool tab shows them (`panel_set_for_tab`). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    const Role role = screen ? area_role(screen, area) : Role::Hidden;
    if (role == Role::Main ||
        (role == Role::Drawer &&
         native_region_registered(BKE_area_find_region_type(area, RGN_TYPE_WINDOW))))
    {
      return true;
    }
  }
  if (ELEM(type, RGN_TYPE_ASSET_SHELF, RGN_TYPE_ASSET_SHELF_HEADER) &&
      area->spacetype == SPACE_IMAGE)
  {
    /* -=S=- (editors, 12-11: decision 40) The drawer's Image Editor in Paint mode, while its
     * canvas is native: its brushes are its tool column's Brushes button (`sharit_image_tools.mm`),
     * as the 3D view's shelf is the tool column's and SHARiT's own view. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer &&
        native_region_registered(BKE_area_find_region_type(area, RGN_TYPE_WINDOW)))
    {
      return true;
    }
  }
  if (ELEM(type, RGN_TYPE_ASSET_SHELF, RGN_TYPE_ASSET_SHELF_HEADER) &&
      !ELEM(area->spacetype, SPACE_VIEW3D, SPACE_PROPERTIES, SPACE_OUTLINER))
  {
    /* Another editor as the main one (the node editor in Compositing): its asset shelf goes, as
     * the 3D view's does, until the Editors list brings it back (it lay under the puck). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    /* -=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") Never back: the
     * Editors list offers no "Blender's Asset Shelf" in Touch. */
    return screen && frame_main_area(screen) == area;
  }
  if (type == RGN_TYPE_HEADER && g_main_header_native &&
      !ELEM(area->spacetype, SPACE_VIEW3D, SPACE_PROPERTIES, SPACE_OUTLINER))
  {
    /* Another editor as the main one, its header described (the Image Editor's): the native
     * groups in the floating row stand in for it. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && frame_main_area(screen) == area) {
      return true;
    }
  }
  if (type == RGN_TYPE_HEADER && g_drawer_header_pt > 0.0f && g_drawer_header_native) {
    /* The drawer's editor with a native header in its bar (the Timeline's): the bar stands in
     * for it. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
  }
  if (type == RGN_TYPE_TOOL_PROPS && area->spacetype == SPACE_FILE) {
    /* -=S=- (editors, 12-14: "Fix them first", A3; the master: out of Touch for 1.05, Desktop
     * keeps it) The Asset Browser's Asset Details (an asset's name, description, tags and
     * preview): Blender-drawn, and nothing native stands in for it yet, so it is closed and the
     * native header has no button for it. Not the File Browser's operator options. */
    const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
    if (sfile && sfile->browse_mode == FILE_BROWSE_MODE_ASSETS) {
      return true;
    }
  }
  if (type == RGN_TYPE_TOOLS && area->spacetype == SPACE_FILE) {
    /* -=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") The main File
     * Browser's bookmarks (System, Favorites, Recent), full screen: Blender-drawn and nothing
     * native stands in for them yet, so left out of Touch for 1.05, as in the drawer (interface,
     * 12-18); the folder is the native header's path. Not the Asset Browser's catalogs. */
    const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && sfile && sfile->browse_mode == FILE_BROWSE_MODE_FILES &&
        frame_main_area(screen) == area)
    {
      return true;
    }
  }
  if (type == RGN_TYPE_UI && area->spacetype == SPACE_FILE) {
    /* -=S=- (interface, 12-10: decision 40) The File Browser's Directory Path bar (Back, Forward,
     * Parent, the folder, search, display, filter): its header's `path` and `file_view` groups,
     * where that header stands in for Blender's (`k_header_file_browser`). Not the Asset
     * Browser's. */
    const SpaceFile *sfile = reinterpret_cast<const SpaceFile *>(area->spacedata.first());
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && sfile && sfile->browse_mode == FILE_BROWSE_MODE_FILES &&
        ((g_main_header_native && frame_main_area(screen) == area) ||
         (g_drawer_header_pt > 0.0f && g_drawer_header_native &&
          area_role(screen, area) == Role::Drawer)))
    {
      return true;
    }
  }
  /* -=S=- (editors, 12-14: "Fix them first") The Spreadsheet's data-set region is no longer
   * closed here or below: it is the native list (`spreadsheet_dataset_native`), shown and hidden
   * by Blender's own switch for it (View > Toolbar; the bar's "Data Sets"). */
  if (type == RGN_TYPE_UI && ELEM(area->spacetype, SPACE_ACTION, SPACE_GRAPH, SPACE_NLA)) {
    /* -=S=- (editors, 12-11: decision 40) The Graph Editor's and the NLA's sidebars, the same: a
     * new editor of Blender's has its sidebar open, so one put in the drawer showed Blender's
     * tab strip ("F-Curve", "Modifiers", "View") at the drawer's right edge
     * (`test_anim_sidebars_drawer`). */
    /* -=S=- (interface, 12-10: decision 40) In the drawer, the Dope Sheet's sidebar and the
     * Spreadsheet's dataset tree (its header's pickers choose the dataset): closed. Full screen,
     * the Editors list's "Blender's Sidebar" and "Blender's Toolbar" open them, by the main
     * editor's rules below. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
  }
  if (type == RGN_TYPE_UI &&
      !ELEM(area->spacetype, SPACE_VIEW3D, SPACE_PROPERTIES, SPACE_OUTLINER))
  {
    /* Another editor as the main one (the Image Editor in Rendering, a node editor in Shading):
     * its header and toolbar are its interface and stay. -=S=- (editors, 12-18; the master:
     * "nothing Blender-drawn in Touch") Its sidebar is never Blender's: the Editors list's
     * Sidebar shows it natively (`area_sidebar_set_if_any`). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    return screen && frame_main_area(screen) == area;
  }
  if (type == RGN_TYPE_TOOLS &&
      (ELEM(area->spacetype, SPACE_CLIP, SPACE_IMAGE) ||
       (ELEM(area->spacetype, SPACE_SEQ, SPACE_NODE) &&
        native_region_registered(BKE_area_find_region_type(area, RGN_TYPE_WINDOW))) ||
       /* -=S=- (editors, 12-13: "Fix them first", A1) The Sequencer's Preview view: its canvas
        * is the PREVIEW region (the WINDOW one hidden), and the tool column holds its tools as
        * the main editor. */
       (area->spacetype == SPACE_SEQ &&
        native_region_registered(BKE_area_find_region_type(area, RGN_TYPE_PREVIEW)))))
  {
    /* The Movie Clip editor as the main one: its tool region holds panels, not tools (Track,
     * Solve, Mask), and the dock's Tool tab shows them natively with its sidebar's
     * (`tooltab_clip_editor`); closed as its sidebar is. The Video Sequencer and the node editors as the main one: while their
     * native canvas draws, its tool control holds their toolbar's tools, so the toolbar closes
     * the same way; with the canvas off (not the Touch style), Blender's toolbar stays. -=S=-
     * (interface, 12-10: decision 40) The Spreadsheet as the main one: its dataset tree, chosen
     * by its header's pickers, the same way. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    /* -=S=- (editors, 12-11: decision 40) The Image Editor as the main one: the touch layout's
     * tool column holds its toolbar's tools (`IMAGE_PT_tools_active`), as the 3D view's. In the
     * drawer, while its native canvas draws: its canvas's own tool column holds them
     * (`sharit_image_tools.mm`), as the Sequencer's and the node editors' tool controls. */
    if (area->spacetype == SPACE_IMAGE) {
      if (screen && area_role(screen, area) == Role::Drawer) {
        return native_region_registered(BKE_area_find_region_type(area, RGN_TYPE_WINDOW));
      }
      /* -=S=- (editors, 12-18) Never back: no "Blender's Toolbar" in Touch. */
      return screen && frame_main_area(screen) == area;
    }
    /* (editors, 12-07: decision 40) The Video Sequencer and the node editors in the drawer: their
     * canvas's tool control holds the toolbar's tools there too (the clip editor's, its bar's
     * Sidebar button: #frame_drawer_sidebar_native, above). */
    if (screen && area_role(screen, area) == Role::Drawer) {
      return true;
    }
    /* -=S=- (editors, 12-18; the master: "nothing Blender-drawn in Touch") Never back: the
     * Editors list offers no "Blender's Toolbar" in Touch. */
    return screen && frame_main_area(screen) == area;
  }
  if (type == RGN_TYPE_FOOTER && ELEM(area->spacetype, SPACE_TEXT, SPACE_SPREADSHEET)) {
    /* (editors, 12-07: decision 40) The Text Editor's footer (its file and whether it is saved),
     * in the drawer and full screen. -=S=- (interface, 12-10) Its header says that line
     * (`k_header_text`'s `file` group), so it goes as the main editor with a native header as
     * well. The Spreadsheet's (its rows and columns): the pane's bar says it (`footer_detail`). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && ((g_drawer_header_pt > 0.0f && area_role(screen, area) == Role::Drawer) ||
                   (frame_main_area_picked(screen) && frame_main_area(screen) == area) ||
                   (area->spacetype == SPACE_TEXT && g_main_header_native &&
                    frame_main_area(screen) == area)))
    {
      return true;
    }
  }
  if (type == RGN_TYPE_FOOTER && ELEM(area->spacetype, SPACE_SEQ, SPACE_ACTION)) {
    /* (editors, 12-07: decision 40) The Video Sequencer's playback footer: its native header
     * holds the same controls (`header_sequence_editor`'s playback, transport and frame groups),
     * where that header stands in for Blender's (the main editor's row, the drawer's bar). -=S=-
     * (interface, 12-10) The Dope Sheet's, the same: its header's playback groups (the
     * Timeline's, and the `ds_` ones in its other modes, `k_header_dopesheet`). */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen && ((g_main_header_native && frame_main_area(screen) == area) ||
                   (g_drawer_header_pt > 0.0f && g_drawer_header_native &&
                    area_role(screen, area) == Role::Drawer)))
    {
      return true;
    }
  }
  switch (area->spacetype) {
    case SPACE_VIEW3D: {
      /* Native floating groups, the tool column and the dock replace these in the main
       * window's main 3D view (any other 3D view, in the drawer or another window, keeps
       * Blender's own). */
      wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
      wmWindow *win = wm ? wm->windows.first() : nullptr;
      const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
      if (screen == nullptr || frame_main_area(screen) != area) {
        return false;
      }
      /* A switch stays where what it opens has content of its own,
       * and goes where it would be empty or the native controls already have it. The header and
       * its tool settings (the top row's mode, menus and popovers; the dock's Tool tab) and the
       * toolbar (the tool column's own tools) are always hidden, in every mode. The sidebar
       * (Item, Tool, View) shows by its Editors list switch. Hidden by the frame, a region gets
       * no reopen arrow (`area.cc`), and takes no part in Blender's overlap fixing. */
      switch (type) {
        case RGN_TYPE_HEADER:
        case RGN_TYPE_TOOL_HEADER:
        case RGN_TYPE_TOOLS:
          return g_view3d_object_mode;
        case RGN_TYPE_UI:
          /* -=S=- (interface, 12-09) Native, the touch layout's glass panel is the sidebar. */
          if (g_view3d_sidebar_native) {
            return !g_view3d_sidebar_blender_draws || blender_hides(region);
          }
          return !g_show_sidebar || blender_hides(region);
        case RGN_TYPE_ASSET_SHELF:
        case RGN_TYPE_ASSET_SHELF_HEADER:
          /* SHARiT's own view shows the shelf, in the drawer's slot. */
          return true;
        default:
          return false;
      }
    }
    case SPACE_PROPERTIES:
      /* The native tab rail replaces the tab bar. */
      return ELEM(type, RGN_TYPE_HEADER, RGN_TYPE_NAV_BAR);
    case SPACE_OUTLINER:
      /* Its header, unless the display mode isn't native yet (sharit_outliner.mm): then Blender's
       * Outliner, header and all, so the mode can be switched back. */
      return type == RGN_TYPE_HEADER && outliner_area_mode_native(area);
    default:
      return false;
  }
}

bool frame_area_hidden(const ScrArea *area)
{
  if (!frame_active() || area == nullptr) {
    return false;
  }
  /* A hidden area's rectangle is the off-window one. */
  return area->totrct.xmin == -8192 && area->totrct.xmax == -8192;
}

/** Only the main window's screen (the dock, its strip and the chrome are the main window's):
 * other windows (Preferences, with a popup being built) are left alone. */
static void refresh_main_screen()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  if (bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr) {
    screen->do_refresh = true;
    ED_screen_areas_iter (win, screen, area) {
      ED_area_tag_redraw(area);
    }
  }
}

static void refresh_all_screens()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  if (wm == nullptr) {
    return;
  }
  for (wmWindow &win : wm->windows) {
    if (bScreen *screen = WM_window_get_active_screen(&win)) {
      screen->do_refresh = true;
      ED_screen_areas_iter (&win, screen, area) {
        ED_area_tag_redraw(area);
      }
    }
  }
}

ScrArea *frame_dock_area(const int spacetype, rcti *r_rect)
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (!frame_active() || !frame_dock_part_open(spacetype) || screen == nullptr) {
    return nullptr;
  }
  for (ScrArea &area : screen->areabase) {
    const Role role = area_role(screen, &area);
    if ((role == Role::DockOutliner && spacetype == SPACE_OUTLINER) ||
        (role == Role::DockProperties && spacetype == SPACE_PROPERTIES))
    {
      if (r_rect) {
        *r_rect = area.totrct;
      }
      return &area;
    }
  }
  return nullptr;
}

bool frame_dock_open()
{
  return dock_any();
}

void frame_dock_set(const bool open)
{
  /* (The Outliner's and Properties' panes, as the dock's two parts were; closed, every pane.) */
  if (!open) {
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      frame_dock_pane_set(DockPane(i), false);
    }
    return;
  }
  frame_dock_pane_set(DockPane::Outliner, true);
  frame_dock_pane_set(DockPane::Properties, true);
}

bool frame_dock_part_open(const int spacetype)
{
  return spacetype == SPACE_OUTLINER    ? pane_open(DockPane::Outliner) :
         spacetype == SPACE_PROPERTIES ? pane_open(DockPane::Properties) :
                                         false;
}

void frame_dock_part_set(const int spacetype, const bool open)
{
  if (ELEM(spacetype, SPACE_OUTLINER, SPACE_PROPERTIES)) {
    frame_dock_pane_set(spacetype == SPACE_OUTLINER ? DockPane::Outliner : DockPane::Properties,
                        open);
  }
}

void frame_dock_pane_set(const DockPane pane, const bool open)
{
  const int i = int(pane);
  if (i < 0 || i >= DOCK_PANE_NUM || g_pane_open[i] == open) {
    return;
  }
  g_pane_open[i] = open;
  g_pane_closed_by_room[i] = false;
  if (open) {
    g_pane_opened_at[i] = ++g_pane_clock;
    /* The 240 pt rule: one more that would not fit closes the one opened longest ago. */
    const int min_px = int(240.0f * g_pixels_per_point);
    for (;;) {
      int count = 0, oldest = -1;
      for (int j = 0; j < DOCK_PANE_NUM; j++) {
        if (g_pane_open[j]) {
          count++;
          if (j != i && (oldest < 0 || g_pane_opened_at[j] < g_pane_opened_at[oldest])) {
            oldest = j;
          }
        }
      }
      if (g_dock_height_px <= 0 || oldest < 0 ||
          count * min_px + (count - 1) * g_dock_gap_px <= g_dock_height_px)
      {
        break;
      }
      g_pane_open[oldest] = false; /* (Its icon reads it: off.) */
      g_pane_closed_by_room[oldest] = true;
      g_pane_px[oldest] = rcti{0, 0, 0, 0};
    }
  }
  else {
    g_pane_px[i] = rcti{0, 0, 0, 0};
  }
  refresh_main_screen();
}

bool frame_dock_pane_closed_by_room(const DockPane pane)
{
  const int i = int(pane);
  if (i < 0 || i >= DOCK_PANE_NUM || !g_pane_closed_by_room[i]) {
    return false;
  }
  g_pane_closed_by_room[i] = false;
  return true;
}

void frame_set_dock_width(const float width_pt)
{
  if (width_pt != g_dock_width_pt && width_pt > 0.0f) {
    g_dock_width_pt = width_pt;
    refresh_main_screen();
  }
}

void frame_set_viewport_left(const float left_pt)
{
  if (fabsf(left_pt - g_viewport_left_pt) > 0.25f) {
    g_viewport_left_pt = left_pt;
    refresh_main_screen();
  }
}

float frame_dock_width()
{
  return g_dock_width_now_pt;
}

float frame_dock_default_width()
{
  return 340.0f;
}

bool frame_dock_pane_open(const DockPane pane)
{
  const int i = int(pane);
  return i >= 0 && i < DOCK_PANE_NUM && g_pane_open[i];
}

bool frame_dock_pane_slot(const DockPane pane, DockSlot *r_slot)
{
  const int i = int(pane);
  if (!frame_active() || i < 0 || i >= DOCK_PANE_NUM || !g_pane_open[i] ||
      BLI_rcti_size_y(&g_pane_px[i]) <= 0 || r_slot == nullptr)
  {
    return false;
  }
  const float s = g_pixels_per_point > 0.0f ? g_pixels_per_point : 2.0f;
  const rcti &r = g_pane_px[i];
  r_slot->x = float(r.xmin) / s;
  r_slot->width = float(r.xmax - r.xmin + 1) / s;
  r_slot->y = float(g_pane_window_top_px - r.ymax) / s;
  r_slot->height = float(r.ymax - r.ymin + 1) / s;
  return true;
}

/* -------------------------------------------------------------------- */
/** \name -=S=- (interface, 12-24, UX rule 28) The heights of the dock's panes, given by hand
 * \{ */

int frame_dock_gaps(DockGap r_gaps[DOCK_PANE_NUM - 1])
{
  const float s = g_pixels_per_point > 0.0f ? g_pixels_per_point : 2.0f;
  const int min_px = int(240.0f * s);
  int count = 0, above = -1;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    if (!g_pane_open[i]) {
      continue;
    }
    DockSlot upper, lower;
    if (!frame_dock_pane_slot(DockPane(i), &lower)) {
      return -1;
    }
    if (above >= 0 && frame_dock_pane_slot(DockPane(above), &upper)) {
      DockGap &gap = r_gaps[count++];
      gap.upper = DockPane(above);
      gap.lower = DockPane(i);
      gap.x = lower.x;
      gap.width = lower.width;
      gap.upper_foot = upper.y + upper.height;
      gap.lower_top = lower.y;
      gap.y = (gap.upper_foot + gap.lower_top) / 2.0f;
      gap.upper_height = upper.height;
      gap.lower_height = lower.height;
      gap.movable = (g_pane_px[above].ymax - g_pane_px[above].ymin) +
                        (g_pane_px[i].ymax - g_pane_px[i].ymin) >
                    2 * min_px;
    }
    above = i;
  }
  return count;
}

/** The pane above given `upper_px` of the two neighbors' height, the pane below the rest, neither
 * under 240 pt; every open pane's height kept as a share for this set of panes. */
static void dock_gap_set(const int upper, const int lower, const int upper_px)
{
  const uint8_t set = dock_open_set();
  int heights[DOCK_PANE_NUM] = {};
  int room = 0, between = 0;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    if (g_pane_open[i]) {
      heights[i] = g_pane_px[i].ymax - g_pane_px[i].ymin;
      if (heights[i] <= 0) {
        return; /* (Not placed yet.) */
      }
      room += heights[i];
      between += (i > upper && i < lower) ? 1 : 0;
    }
  }
  if (upper < 0 || lower <= upper || lower >= DOCK_PANE_NUM || heights[upper] == 0 ||
      heights[lower] == 0 || between > 0)
  {
    return; /* (A pane was opened or closed during the drag.) */
  }
  const int min_px = int(240.0f * g_pixels_per_point);
  const int both = heights[upper] + heights[lower];
  if (both <= 2 * min_px) {
    return;
  }
  heights[upper] = std::clamp(upper_px, min_px, both - min_px);
  heights[lower] = both - heights[upper];
  DockShares shares;
  shares.set = set;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    shares.share[i] = float(heights[i]) / float(room);
  }
  std::erase_if(g_dock_shares, [set](const DockShares &s) { return s.set == set; });
  g_dock_shares.push_back(shares);
  refresh_main_screen();
}

void frame_dock_gap_move(const DockPane upper, const DockPane lower, const float y_pt)
{
  const int i = int(upper);
  if (i >= 0 && i < DOCK_PANE_NUM && g_pane_open[i]) {
    const int y_px = g_pane_window_top_px - int(y_pt * g_pixels_per_point);
    dock_gap_set(i, int(lower), g_pane_px[i].ymax - y_px - g_dock_gap_px / 2);
  }
}

void frame_dock_gap_reset(const DockPane upper, const DockPane lower)
{
  const uint8_t set = dock_open_set();
  const int i = int(upper), j = int(lower);
  if (i < 0 || j <= i || j >= DOCK_PANE_NUM || !g_pane_open[i] || !g_pane_open[j]) {
    return;
  }
  if (set == uint8_t((1 << i) | (1 << j))) {
    /* The only two: as if never changed. */
    if (std::erase_if(g_dock_shares, [set](const DockShares &s) { return s.set == set; }) > 0) {
      refresh_main_screen();
    }
    return;
  }
  const int both = (g_pane_px[i].ymax - g_pane_px[i].ymin) +
                   (g_pane_px[j].ymax - g_pane_px[j].ymin);
  dock_gap_set(i, j,
               int(float(both) * g_dock_default_shares[i] /
                       (g_dock_default_shares[i] + g_dock_default_shares[j]) +
                   0.5f));
}

void frame_dock_heights_forget()
{
  if (!g_dock_shares.empty()) {
    g_dock_shares.clear();
    refresh_main_screen();
  }
}

/** \} */

/** Development (the bench's dock tests): a pane by its name ("Outliner", "Properties",
 * "NPanel", "Addons") opened (1) or closed (0), or only read (-1);
 * returns whether it is open now, -1 for an unknown name. */
static int bench_dock_pane(const char *name)
{
  static const char *names[DOCK_PANE_NUM] = {
      "Outliner", "Properties", "NPanel", "Addons"};
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    if (name && STREQ(name, names[i])) {
      return i;
    }
  }
  return -1;
}

void frame_set_dock_bounds(const float top_pt, const float right_pt)
{
  if (top_pt != g_dock_top_pt || right_pt != g_dock_right_pt) {
    g_dock_top_pt = top_pt;
    g_dock_right_pt = right_pt;
    refresh_main_screen();
  }
}

bool frame_drawer_open()
{
  return g_drawer_open;
}

void frame_drawer_set(const bool open)
{
  if (open != g_drawer_open) {
    g_drawer_open = open;
    g_drawer_collapsed = false; /* Shown by its button: unfolded. */
    if (!open) {
      g_catalogs_over = 0; /* -=S=- (editors, 12-24, A68) Opened again, the assets show. */
      g_drawer_rect_px = rcti{0, 0, 0, 0};
    }
    refresh_main_screen();
  }
}

bool frame_drawer_collapsed()
{
  return g_drawer_open && g_drawer_collapsed;
}

void frame_drawer_collapsed_set(const bool collapsed)
{
  if (collapsed != g_drawer_collapsed) {
    g_drawer_collapsed = collapsed;
    if (collapsed) {
      g_catalogs_over = 0; /* -=S=- (editors, 12-24, A68) */
      g_drawer_rect_px = rcti{0, 0, 0, 0};
    }
    refresh_main_screen();
  }
}

float frame_drawer_side_pt()
{
  return (g_drawer_left && g_drawer_open && !g_drawer_collapsed && !frame_shelf_shown() &&
          BLI_rcti_size_x(&g_drawer_rect_px) > 0) ?
             float(g_drawer_rect_px.xmax + 1) / g_pixels_per_point :
             0.0f;
}

float frame_drawer_side_top_pt()
{
  return frame_drawer_side_pt() > 0.0f ? g_drawer_side_top_now_pt : 0.0f;
}

void frame_drawer_width_set(const float width_pt)
{
  const float width = std::max(width_pt, 0.0f);
  if (fabsf(width - g_drawer_width_pt) > 0.25f) {
    g_drawer_width_pt = width;
    refresh_main_screen();
  }
}

void frame_set_drawer_side_top(const float top_pt)
{
  if (fabsf(top_pt - g_drawer_side_top_pt) > 0.25f) {
    g_drawer_side_top_pt = top_pt;
    refresh_main_screen();
  }
}

float frame_drawer_height_pt()
{
  if (frame_shelf_shown()) {
    return frame_shelf_height_pt();
  }
  if (g_drawer_left) {
    return 0.0f; /* On the left edge: nothing along the bottom (#frame_drawer_side_pt). */
  }
  return (g_drawer_open && !g_drawer_collapsed && BLI_rcti_size_y(&g_drawer_rect_px) > 0) ?
             float(BLI_rcti_size_y(&g_drawer_rect_px) + 1) / g_pixels_per_point :
             0.0f;
}

static void shelf_height_set(float height_pt);

void frame_drawer_height_set(const float height_pt)
{
  if (frame_shelf_shown()) {
    shelf_height_set(height_pt);
    return;
  }
  const float height = std::max(height_pt, 0.0f);
  if (fabsf(height - g_drawer_height_pt) > 0.25f) {
    g_drawer_height_pt = height;
    refresh_main_screen();
  }
}

float frame_drawer_top_pt()
{
  if (frame_shelf_shown()) {
    return float(g_slot_top_px + 1) / g_pixels_per_point;
  }
  if (g_drawer_left) {
    return 0.0f; /* On the left edge: nothing along the bottom (#frame_drawer_side_pt). */
  }
  return (g_drawer_open && !g_drawer_collapsed && BLI_rcti_size_y(&g_drawer_rect_px) > 0) ?
             float(g_drawer_rect_px.ymax + 1) / g_pixels_per_point :
             0.0f;
}

float frame_drawer_base_pt()
{
  return float(g_drawer_base_px) / g_pixels_per_point;
}

float frame_drawer_divider_pt()
{
  return frame_drawer_top_pt();
}

float frame_drawer_hide_pt()
{
  return frame_shelf_shown() ? frame_shelf_row_pt() * 0.5f : 70.0f;
}

bool frame_drawer_shelf()
{
  return g_drawer_shelf;
}

void frame_drawer_shelf_set(const bool shelf)
{
  if (shelf != g_drawer_shelf) {
    g_drawer_shelf = shelf;
    refresh_main_screen();
  }
}

bool frame_shelf_shown()
{
  return frame_active() && g_shelf_shown;
}

static AssetShelf *main_shelf()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  return main_view_shelf(win ? WM_window_get_active_screen(win) : nullptr);
}

float frame_shelf_height_pt()
{
  const AssetShelf *shelf = frame_shelf_shown() ? main_shelf() : nullptr;
  return shelf ? g_shelf_bar_pt + float(shelf_rows(shelf)) * g_shelf_row_pt + g_shelf_pad_pt :
                 0.0f;
}

float frame_shelf_row_pt()
{
  return frame_shelf_shown() ? g_shelf_row_pt : 0.0f;
}

void frame_shelf_metrics_set(const float bar_pt, const float row_pt, const float pad_pt)
{
  if (bar_pt <= 0.0f || row_pt <= 0.0f) {
    return;
  }
  if (fabsf(bar_pt - g_shelf_bar_pt) > 0.25f || fabsf(row_pt - g_shelf_row_pt) > 0.25f ||
      fabsf(pad_pt - g_shelf_pad_pt) > 0.25f)
  {
    g_shelf_bar_pt = bar_pt;
    g_shelf_row_pt = row_pt;
    g_shelf_pad_pt = pad_pt;
    refresh_main_screen();
  }
}

/** The shelf's height: the whole rows nearest `height_pt`, between one row and half of the room
 * under the top row (as the editors'), kept as the shelf's own row count (as its edge sets it in
 * Blender; saved with the 3D view, so each workspace has its own). */
static void shelf_height_set(const float height_pt)
{
  AssetShelf *shelf = frame_shelf_shown() ? main_shelf() : nullptr;
  if (shelf == nullptr) {
    return;
  }
  int rows = std::max(
      1, int(std::lround((height_pt - g_shelf_bar_pt - g_shelf_pad_pt) / g_shelf_row_pt)));
  const float room_pt = float(g_pane_rect_px.ymax - g_pane_rect_px.ymin) / g_pixels_per_point -
                        std::max(g_chrome.top, 64.0f);
  const int rows_max = std::max(
      1, int((room_pt * 0.5f - g_shelf_bar_pt - g_shelf_pad_pt) / g_shelf_row_pt));
  rows = std::min(rows, rows_max);
  if (rows == shelf->preferred_row_count) {
    return;
  }
  shelf->preferred_row_count = short(rows);
  refresh_main_screen();
}

void frame_drawer_workspace(const char *name)
{
  /* The main window's workspace and screen (the name alone would be the same workspace in every
   * file loaded this session). */
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  const WorkSpace *workspace = win ? WM_window_get_active_workspace(win) : nullptr;
  const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  const std::string now = std::string(name ? name : "") + "#" +
                          std::to_string(workspace ? workspace->id.session_uid : 0);
  if (now == g_drawer_workspace) {
    return;
  }
  if (g_fill_area != nullptr) {
    /* Left while its drawer's editor filled the screen: the workspace keeps its drawer as it was
     * before Fill Screen, open (the picks go with the screen). */
    g_fill_area = nullptr;
    g_fill_main_before = nullptr;
    g_drawer_open = true;
  }
  if (!g_drawer_workspace.empty()) {
    g_drawer_states[g_drawer_workspace] = {g_drawer_open,   g_drawer_collapsed, g_drawer_height_pt,
                                           g_drawer_detent, g_drawer_shelf,     g_drawer_width_pt};
  }
  g_drawer_workspace = now;
  DrawerState state;
  if (g_drawer_states.count(now)) {
    state = g_drawer_states[now]; /* As the user left it this session. */
  }
  else if (screen != nullptr && screen_roles(screen, false).drawer_opens) {
    /* Its first showing: a workspace with two main editors opens with the second one in sight,
     * at the drawer's large size (the user's decision 26, "as Blender arranges"). */
    state.open = true;
    state.detent = 2;
  }
  g_drawer_open = state.open;
  g_drawer_collapsed = state.collapsed;
  g_drawer_height_pt = state.height_pt;
  g_drawer_detent = state.detent;
  g_drawer_shelf = state.shelf;
  g_drawer_width_pt = state.width_pt;
  if (!g_drawer_open || g_drawer_collapsed) {
    g_drawer_rect_px = rcti{0, 0, 0, 0};
  }
  refresh_main_screen();
}

int frame_drawer_detent()
{
  return g_drawer_detent;
}

void frame_drawer_detent_set(const int detent)
{
  const int d = std::clamp(detent, 0, 2);
  if (d != g_drawer_detent || g_drawer_height_pt > 0.0f) {
    g_drawer_detent = d;
    g_drawer_height_pt = 0.0f; /* A size picked from the list replaces a dragged height. */
    refresh_main_screen();
  }
}

/** The main window's screen. */
static bScreen *drawer_screen()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  return win ? WM_window_get_active_screen(win) : nullptr;
}

/** The tabs as the bar shows them now, to be changed. */
static DrawerTabs drawer_tabs_now(const bScreen *screen)
{
  DrawerTabs out = drawer_tabs_read(screen);
  ScrArea *areas[DRAWER_TABS_MAX];
  const int num = frame_drawer_tabs(screen, areas);
  if (out.tabs.empty()) {
    for (int i = 0; i < num; i++) {
      out.tabs.push_back(area_place(screen, areas[i]));
    }
  }
  const int drawer = area_place(screen, frame_drawer_area(screen, nullptr));
  const auto at = std::find(out.tabs.begin(), out.tabs.end(), drawer);
  if (at != out.tabs.end()) {
    out.showing = int(at - out.tabs.begin());
  }
  return out;
}

void frame_drawer_area_set(const ScrArea *area)
{
  bScreen *screen = drawer_screen();
  if (screen != nullptr && area == nullptr) {
    /* -=S=- (interface, 12-24, rule 37) The workspace's own drawer again. */
    if (IDProperty *group = IDP_GetProperties(&screen->id)) {
      if (IDProperty *prop = IDP_GetPropertyFromGroup(group, k_drawer_tabs_prop)) {
        IDP_FreeFromGroup(group, prop);
      }
    }
  }
  else if (const int place = area_place(screen, area); place >= 0) {
    /* The tab showing: another of them, or this editor in the showing one's place. */
    DrawerTabs tabs = drawer_tabs_now(screen);
    const auto at = std::find(tabs.tabs.begin(), tabs.tabs.end(), place);
    if (at != tabs.tabs.end()) {
      tabs.showing = int(at - tabs.tabs.begin());
    }
    else if (tabs.tabs.empty()) {
      tabs.tabs.push_back(place);
      tabs.showing = 0;
    }
    else {
      tabs.tabs[tabs.showing] = place;
    }
    std::erase(tabs.spare, place);
    drawer_tabs_write(screen, tabs);
  }
  if (area != g_drawer_pick) {
    g_drawer_pick = area;
    refresh_main_screen();
  }
}

/** -=S=- (editors, 12-24, rule 42) Whether two editors' tabs would read the same (#tab_editor_of
 * in `sharit_touch_layout.mm`): one editor, and one mode where the mode names it. */
static bool area_same_tab_title(const ScrArea &a, const ScrArea &b)
{
  if (a.spacetype != b.spacetype) {
    return false;
  }
  const SpaceLink *sa = a.spacedata.first(), *sb = b.spacedata.first();
  if (sa == nullptr || sb == nullptr) {
    return true;
  }
  switch (a.spacetype) {
    case SPACE_ACTION:
      return reinterpret_cast<const SpaceAction *>(sa)->mode ==
             reinterpret_cast<const SpaceAction *>(sb)->mode;
    case SPACE_SEQ:
      return reinterpret_cast<const SpaceSeq *>(sa)->view ==
             reinterpret_cast<const SpaceSeq *>(sb)->view;
    case SPACE_GRAPH:
      return reinterpret_cast<const SpaceGraph *>(sa)->mode ==
             reinterpret_cast<const SpaceGraph *>(sb)->mode;
    case SPACE_FILE:
      return reinterpret_cast<const SpaceFile *>(sa)->browse_mode ==
             reinterpret_cast<const SpaceFile *>(sb)->browse_mode;
    case SPACE_NODE:
      return STREQ(reinterpret_cast<const SpaceNode *>(sa)->tree_idname,
                   reinterpret_cast<const SpaceNode *>(sb)->tree_idname);
    case SPACE_IMAGE:
      return (reinterpret_cast<const SpaceImage *>(sa)->mode == SI_MODE_UV) ==
             (reinterpret_cast<const SpaceImage *>(sb)->mode == SI_MODE_UV);
  }
  return true;
}

int frame_drawer_tabs(const bScreen *screen, ScrArea *r_tabs[DRAWER_TABS_MAX])
{
  ScrArea *drawer = frame_drawer_area(screen, nullptr);
  if (drawer == nullptr) {
    return 0;
  }
  const ScrArea *main = frame_main_area(screen);
  int num = 0;
  bool has_drawer = false;
  auto add = [&](ScrArea *area) {
    if (area == nullptr || area == main || num == DRAWER_TABS_MAX) {
      return;
    }
    has_drawer |= area == drawer;
    r_tabs[num++] = area;
  };
  const DrawerTabs tabs = drawer_tabs_read(screen);
  if (tabs.tabs.empty()) {
    /* The workspace's own editors for the drawer. */
    ScrArea *all[64];
    const int all_num = frame_drawer_areas(screen, all, 64);
    for (int i = 0; i < all_num; i++) {
      /* -=S=- (editors, 12-24, rule 42) No title twice: the drawer's own editor, else the first,
       * stands for all of its name; another is a "+" away. */
      bool again = all[i] != drawer && area_same_tab_title(*all[i], *drawer);
      for (int j = 0; j < num && !again; j++) {
        again = all[i] != drawer && area_same_tab_title(*all[i], *r_tabs[j]);
      }
      if (all[i] == drawer || !(again || area_asset_browser(*all[i]) ||
                                area_old_assets_pane(screen, *all[i])))
      {
        add(all[i]);
      }
    }
    if (!has_drawer) {
      r_tabs[num == DRAWER_TABS_MAX ? num - 1 : num++] = drawer;
    }
    return num;
  }
  for (const int place : tabs.tabs) {
    add(area_at_place(screen, place));
  }
  if (!has_drawer) {
    r_tabs[0] = drawer;
    return 1;
  }
  return num;
}

/* -=S=- (editors, 12-24, A78) See `ED_sharit_frame.hh`. */
void frame_drawer_tabs_keep(const ScrArea *area)
{
  const bScreen *screen = frame_active() ? drawer_screen() : nullptr;
  ScrArea *tabs[DRAWER_TABS_MAX];
  if (screen && area && area == frame_drawer_area(screen, nullptr) &&
      drawer_tabs_read(screen).tabs.empty() && frame_drawer_tabs(screen, tabs) > 1)
  {
    frame_drawer_area_set(area);
  }
}

void frame_drawer_tab_add(bScreen *screen, ScrArea *area)
{
  DrawerTabs tabs = drawer_tabs_now(screen);
  const int place = area_place(screen, area);
  /* -=S=- (usd, 12-24) A tab whose editor fills the window is not in the bar, whose "+" then
   * stands beside two: it gives the new one its place (it took the showing tab's). */
  const int main = area_place(screen, frame_main_area(screen));
  if (const auto full = std::find(tabs.tabs.begin(), tabs.tabs.end(), main);
      tabs.tabs.size() >= DRAWER_TABS_MAX && full != tabs.tabs.end())
  {
    tabs.spare.push_back(main);
    tabs.tabs.erase(full);
  }
  if (tabs.tabs.empty() || tabs.tabs.size() >= DRAWER_TABS_MAX || place < 0 ||
      std::find(tabs.tabs.begin(), tabs.tabs.end(), place) != tabs.tabs.end())
  {
    frame_drawer_area_set(area);
    return;
  }
  tabs.showing = int(tabs.tabs.size());
  tabs.tabs.push_back(place);
  std::erase(tabs.spare, place);
  drawer_tabs_write(screen, tabs);
  g_drawer_pick = area;
  refresh_main_screen();
}

void frame_drawer_tab_close(bScreen *screen)
{
  DrawerTabs tabs = drawer_tabs_now(screen);
  if (tabs.tabs.size() < 2) {
    return;
  }
  tabs.spare.push_back(tabs.tabs[tabs.showing]);
  tabs.tabs.erase(tabs.tabs.begin() + tabs.showing);
  tabs.showing = std::max(tabs.showing - 1, 0);
  drawer_tabs_write(screen, tabs);
  g_drawer_pick = area_at_place(screen, tabs.tabs[tabs.showing]);
  refresh_main_screen();
}

ScrArea *frame_drawer_tab_spare(const bScreen *screen)
{
  const DrawerTabs tabs = drawer_tabs_read(screen);
  for (int i = int(tabs.spare.size()) - 1; i >= 0; i--) {
    ScrArea *area = area_at_place(screen, tabs.spare[i]);
    if (area && area_role(screen, area) == Role::Hidden) {
      return area;
    }
  }
  return nullptr;
}

void frame_main_area_set(const ScrArea *area)
{
  if (area == nullptr && frame_drawer_filled()) {
    /* The Editors list's way back while the drawer's editor fills the screen: as Exit Full
     * Screen, everything as it was. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    fill_leave(win ? WM_window_get_active_screen(win) : nullptr);
    refresh_main_screen();
    return;
  }
  if (area != g_main_pick) {
    g_fill_area = nullptr; /* Another editor full screen: Fill Screen is over, the drawer stays shut. */
    g_main_pick = area;
    if (area != nullptr && area == g_drawer_pick) {
      g_drawer_pick = nullptr;
    }
    refresh_main_screen();
  }
}

bool frame_main_area_picked(const bScreen *screen)
{
  if (screen == nullptr || g_main_pick == nullptr) {
    return false;
  }
  for (const ScrArea &area : screen->areabase) {
    if (&area == g_main_pick) {
      /* The workspace's own main editor picked is no pick (it was listed twice). */
      return &area != frame_default_main_area(screen);
    }
  }
  return false;
}

ScrArea *frame_drawer_area(const bScreen *screen, rcti *r_rect)
{
  if (!frame_active() || screen == nullptr) {
    return nullptr;
  }
  for (ScrArea &area : const_cast<bScreen *>(screen)->areabase) {
    if (area_role(screen, &area) == Role::Drawer) {
      if (r_rect) {
        *r_rect = g_drawer_open ? area.totrct : rcti{0, 0, 0, 0};
      }
      return &area;
    }
  }
  return nullptr;
}

int frame_drawer_areas(const bScreen *screen, ScrArea **r_areas, const int areas_num)
{
  ScrArea *all[64];
  const int n = frame_other_areas(screen, all, 64);
  int out = 0;
  for (int i = 0; i < n && out < areas_num; i++) {
    if (all[i]->spacetype != SPACE_VIEW3D) {
      r_areas[out++] = all[i];
    }
  }
  return out;
}

int frame_other_areas(const bScreen *screen, ScrArea **r_areas, const int areas_num)
{
  int n = 0;
  if (!frame_active() || screen == nullptr) {
    return 0;
  }
  for (ScrArea &area : const_cast<bScreen *>(screen)->areabase) {
    const Role role = area_role(screen, &area);
    if (area_left_out(screen, area)) {
      /* -=S=- (editors, 12-19) No row of the Editors list, no drawer tab. */
      continue;
    }
    if (ELEM(role, Role::Drawer, Role::Hidden) && n < areas_num) {
      r_areas[n++] = &area;
    }
  }
  return n;
}

void frame_set_drawer_header(const float height_pt, const bool native_header)
{
  if (height_pt != g_drawer_header_pt || native_header != g_drawer_header_native) {
    g_drawer_header_pt = height_pt;
    g_drawer_header_native = native_header;
    refresh_main_screen();
  }
}

void frame_set_main_view_floor(const float height_pt)
{
  if (fabsf(height_pt - g_main_view_floor_pt) > 0.5f) {
    g_main_view_floor_pt = height_pt;
    refresh_main_screen();
  }
}

void frame_set_main_bar(const float height_pt)
{
  if (height_pt != g_main_bar_pt) {
    g_main_bar_pt = height_pt;
    refresh_main_screen();
  }
}

/** `area` is still one of `screen`'s editors (a pick is kept by address only). */
static bool screen_has_area(const bScreen *screen, const ScrArea *area)
{
  if (screen == nullptr || area == nullptr) {
    return false;
  }
  for (const ScrArea &a : screen->areabase) {
    if (&a == area) {
      return true;
    }
  }
  return false;
}

bool frame_drawer_filled()
{
  return g_fill_area != nullptr && g_main_pick == g_fill_area;
}

/** Leaves Fill Screen as it was entered: the main editor of before, the drawer's editor back in
 * the drawer, the drawer open (its size was never touched). */
static void fill_leave(const bScreen *screen)
{
  const ScrArea *filled = g_fill_area;
  g_fill_area = nullptr;
  g_main_pick = screen_has_area(screen, g_fill_main_before) ? g_fill_main_before : nullptr;
  g_fill_main_before = nullptr;
  g_drawer_pick = filled;
  g_drawer_open = true;
  g_drawer_collapsed = false;
}

void frame_drawer_fill_set(const bScreen *screen, const bool fill)
{
  if (screen == nullptr) {
    return;
  }
  if (fill) {
    ScrArea *drawer = screen_roles(screen, true).drawer;
    if (drawer == nullptr || !g_drawer_open || g_drawer_collapsed || g_drawer_shelf) {
      return; /* Nothing in the drawer to fill the screen with. */
    }
    g_fill_main_before = g_main_pick;
    g_fill_area = drawer;
    g_main_pick = drawer;
    g_drawer_pick = drawer; /* (Its place when it comes back; as the main editor it is no drawer editor.) */
    g_drawer_open = false;
    refresh_main_screen();
    return;
  }
  if (frame_drawer_filled()) {
    fill_leave(screen);
  }
  else {
    /* An editor put full screen from the Editors list: the workspace's own main editor again. */
    g_fill_area = nullptr;
    g_main_pick = nullptr;
  }
  refresh_main_screen();
}

bool frame_drawer_rect(rcti *r_rect)
{
  if (BLI_rcti_size_y(&g_drawer_rect_px) <= 0 || !g_drawer_open || g_drawer_collapsed) {
    return false;
  }
  *r_rect = g_drawer_rect_px;
  return true;
}

void frame_set_dock_properties_top(const float top_pt)
{
  if (top_pt != g_dock_properties_top_pt) {
    g_dock_properties_top_pt = top_pt;
    refresh_main_screen();
  }
}

/* The glass dock: the regions shown natively. The address is a number to compare, never read
 * through: Blender may have freed the region before its owner says it is no longer native (an
 * Outliner whose screen went). What the list needs of a region is noted when it is registered,
 * while it exists. */
struct NativeRegion {
  short regiontype = 0;
};
static std::map<const ARegion *, NativeRegion> g_native_regions;

static bool native_region_registered(const ARegion *region)
{
  return region != nullptr && g_native_regions.count(region) != 0;
}

/** Every region that exists in the file (its address): the areas' regions of every screen, the
 * regions kept by an area's editors that are not shown, and the screens' own (popups).
 * Development only (#frame_native_regions_count); see #region_exists for the tick. */
static std::set<const ARegion *> regions_that_exist()
{
  std::set<const ARegion *> regions;
  if (G_MAIN == nullptr) {
    return regions;
  }
  for (bScreen &screen : G_MAIN->screens) {
    for (ARegion &region : screen.regionbase) {
      regions.insert(&region);
    }
    for (ScrArea &area : screen.areabase) {
      for (ARegion &region : area.regionbase) {
        regions.insert(&region);
      }
      for (SpaceLink &link : area.spacedata) {
        for (ARegion &region : link.regionbase) {
          regions.insert(&region);
        }
      }
    }
  }
  return regions;
}

/** A region the TOOLS rule reads: a Sequencer's or a node editor's WINDOW region (in any window).
 * An area changed from the Sequencer (or a node editor) to another editor unregisters its region
 * after it stopped being one, so this is false then and nothing is refreshed: none is needed, the
 * area's new editor is laid out by Blender's own editor change (`ED_area_newspace` re-inits it) and
 * follows its own rules, and the TOOLS rule no longer reads that area. */
static bool tools_rule_reads(const ARegion *region, const short regiontype)
{
  /* (\a region may be gone: it is only compared with the regions that exist.) */
  if (region == nullptr || regiontype != RGN_TYPE_WINDOW) {
    return false;
  }
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  for (wmWindow *win = wm ? wm->windows.first() : nullptr; win; win = win->next) {
    bScreen *screen = WM_window_get_active_screen(win);
    if (screen == nullptr) {
      continue;
    }
    for (ScrArea &area : screen->areabase) {
      if (ELEM(area.spacetype, SPACE_SEQ, SPACE_NODE) &&
          BKE_area_find_region_type(&area, RGN_TYPE_WINDOW) == region)
      {
        return true;
      }
    }
  }
  return false;
}
static bool g_native_hidden = false;

/** The window is put together again (the dock's regions are drawn another way). */
static void native_regions_changed()
{
  if (frame_active() && dock_any()) {
    WM_main_add_notifier(NC_WINDOW, nullptr);
  }
}

bool frame_region_native(const ARegion *region)
{
  return !g_native_hidden && g_native_regions.count(region) != 0;
}

/** Drops the entries of regions that no longer exist (every tick, #frame_tick), so that a new
 * region Blender makes at the same address is not taken for the old one. */
/** Whether a region at that address exists in the file (the address only compared). */
static bool region_exists(const ARegion *region)
{
  if (G_MAIN == nullptr) {
    return false;
  }
  for (bScreen &screen : G_MAIN->screens) {
    for (ARegion &other : screen.regionbase) {
      if (&other == region) {
        return true;
      }
    }
    for (ScrArea &area : screen.areabase) {
      for (ARegion &other : area.regionbase) {
        if (&other == region) {
          return true;
        }
      }
      for (SpaceLink &link : area.spacedata) {
        for (ARegion &other : link.regionbase) {
          if (&other == region) {
            return true;
          }
        }
      }
    }
  }
  return false;
}

/** -=S=- (editors, 12-22, rule 19) The editors a system view covers
 * (#frame_region_system_view_set), by key: a screen of a new file, or an editor become another
 * type, is another key, so a key outlives nothing it named. */
static std::vector<PaneAreaKey> g_system_views;

/** The key of the editor `region` is a region of (index -1: none found). */
static PaneAreaKey region_area_key(const ARegion *region)
{
  if (region != nullptr && G_MAIN != nullptr) {
    for (bScreen &screen : G_MAIN->screens) {
      for (ScrArea &area : screen.areabase) {
        for (ARegion &r : area.regionbase) {
          if (&r == region) {
            return pane_area_key(area);
          }
        }
      }
    }
  }
  return PaneAreaKey{};
}

void frame_region_system_view_set(const ARegion *region, const bool on)
{
  const PaneAreaKey key = region_area_key(region);
  if (key.index < 0 || region->regiontype != RGN_TYPE_WINDOW) {
    return;
  }
  const auto found = std::find(g_system_views.begin(), g_system_views.end(), key);
  if ((found != g_system_views.end()) == on) {
    return;
  }
  if (on) {
    g_system_views.push_back(key);
  }
  else {
    g_system_views.erase(found);
  }
  refresh_main_screen();
}

bool frame_area_system_view(const ScrArea *area)
{
  if (area == nullptr || g_system_views.empty() || !frame_active()) {
    return false;
  }
  const PaneAreaKey key = pane_area_key(*area);
  return key.index >= 0 &&
         std::find(g_system_views.begin(), g_system_views.end(), key) != g_system_views.end();
}

static void native_regions_prune()
{
  /* (Every tick: a walk for each entry, a handful, and nothing allocated.) */
  bool dropped = false;
  for (auto it = g_native_regions.begin(); it != g_native_regions.end();) {
    if (!region_exists(it->first)) {
      it = g_native_regions.erase(it);
      dropped = true;
    }
    else {
      ++it;
    }
  }
  if (dropped) {
    native_regions_changed();
  }
}

void frame_native_regions_count(int *r_regions, int *r_gone)
{
  const std::set<const ARegion *> exist = regions_that_exist();
  *r_regions = int(g_native_regions.size());
  *r_gone = 0;
  for (const auto &item : g_native_regions) {
    *r_gone += exist.count(item.first) == 0 ? 1 : 0;
  }
}

void frame_region_native_set(const ARegion *region, const bool native)
{
  /* (With \a native false the region may be freed already: nothing here reads through it.) */
  const auto found = g_native_regions.find(region);
  if ((found != g_native_regions.end()) == native) {
    return;
  }
  short regiontype = 0;
  if (native) {
    regiontype = region->regiontype;
    g_native_regions[region] = {regiontype};
  }
  else {
    regiontype = found->second.regiontype;
    g_native_regions.erase(found);
  }
  native_regions_changed();
  if (tools_rule_reads(region, regiontype)) {
    /* The TOOLS rule reads the registration (S5a, C6): the layout asks again, only for the regions
     * it reads (any other editor's layout left as it is: a whole refresh moved the Dope Sheet's view
     * a pixel when its canvas went). */
    refresh_main_screen();
  }
}

void frame_native_hidden_set(const bool hidden)
{
  if (hidden != g_native_hidden) {
    g_native_hidden = hidden;
    if (!g_native_regions.empty()) {
      native_regions_changed();
    }
  }
}

bool frame_dock_bottom_check(char *r_text, const int text_size)
{
  rcti dock;
  if (!frame_dock_part_open(SPACE_PROPERTIES) || !frame_dock_area(SPACE_PROPERTIES, &dock)) {
    if (!frame_dock_part_open(SPACE_OUTLINER) || !frame_dock_area(SPACE_OUTLINER, &dock)) {
      snprintf(r_text, size_t(text_size), "the dock is closed");
      return true;
    }
  }
  const float s = g_pixels_per_point;
  const bool drawer = BLI_rcti_size_y(&g_drawer_rect_px) > 0;
  const bool shelf = g_shelf_shown && g_slot_top_px > 0;
  const int want = (shelf  ? g_slot_top_px :
                    drawer ? g_drawer_rect_px.ymax :
                             g_drawer_base_px) +
                   int(10.0f * s);
  snprintf(r_text, size_t(text_size), "the dock's bottom %.1f pt, %s's top + 10 pt %.1f pt",
           float(dock.ymin) / s,
           shelf  ? "the asset shelf" :
           drawer ? "the drawer" :
                    "the status bar",
           float(want) / s);
  return abs(dock.ymin - want) <= 2;
}

bool frame_area_floats(const ScrArea *area)
{
  if (!frame_active() || area == nullptr || frame_area_hidden(area)) {
    return false;
  }
  if (g_drawer_open && BLI_rcti_size_x(&g_drawer_rect_px) > 0 &&
      BLI_rcti_inside_rcti(&g_drawer_rect_px, &area->totrct))
  {
    return true; /* The drawer's editor. */
  }
  return ELEM(area->spacetype, SPACE_OUTLINER, SPACE_PROPERTIES) &&
         frame_dock_part_open(area->spacetype) &&
         BLI_rcti_inside_rcti(&g_dock_rect_px, &area->totrct);
}

/** The radius of SHARiT's cards and the dock (points); Blender's editors in Touch match it. */
static constexpr float k_card_radius_pt = 14.0f;

bool frame_area_rounded(const ScrArea *area)
{
  if (!frame_active() || area == nullptr || frame_area_hidden(area)) {
    return false;
  }
  if (frame_area_floats(area)) {
    return true;
  }
  /* Another editor as the main one (the main window's; a 3D view fills the window). */
  if (area->spacetype == SPACE_VIEW3D || ED_area_is_global(area)) {
    return false;
  }
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  return screen && frame_main_area(screen) == area;
}

void frame_area_corner_radii(const ScrArea *area, float r_radii[4])
{
  const float r = k_card_radius_pt * g_pixels_per_point;
  r_radii[0] = r_radii[1] = r_radii[2] = r_radii[3] = r;
  const bool drawer = g_drawer_open && BLI_rcti_size_x(&g_drawer_rect_px) > 0 &&
                      BLI_rcti_inside_rcti(&g_drawer_rect_px, &area->totrct);
  if (drawer) {
    /* On the status bar: the bottom corners square (the bar continues the surface). */
    r_radii[2] = r_radii[3] = 0.0f;
  }
}

bool frame_area_covered(const ScrArea *area, const int xy[2])
{
  if (!frame_active() || area == nullptr || !(dock_any() || g_drawer_open) ||
      frame_area_floats(area))
  {
    return false;
  }
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (screen == nullptr || BLI_findindex(&screen->areabase, area) == -1) {
    return false; /* Another window's area (Preferences...). */
  }
  for (const ScrArea &a : screen->areabase) {
    if (&a != area && frame_area_floats(&a) && BLI_rcti_isect_pt_v(&a.totrct, xy)) {
      return true;
    }
  }
  return false;
}

void frame_set_chrome(const float top_pt, const float left_pt, const float right_x_pt)
{
  Chrome c;
  c.top = top_pt;
  c.left = left_pt;
  c.right_x = right_x_pt;
  if (c != g_chrome) {
    g_chrome = c;
    g_chrome_dirty = true;
  }
}

void frame_view3d_object_mode_set(const bool object_mode)
{
  if (object_mode != g_view3d_object_mode) {
    g_view3d_object_mode = object_mode;
    if (frame_active()) {
      refresh_main_screen();
    }
  }
}

bool frame_blender_region_shown(const int regiontype)
{
  switch (regiontype) {
    case RGN_TYPE_HEADER:
    case RGN_TYPE_TOOL_HEADER:
      return g_show_header || !g_view3d_object_mode;
    case RGN_TYPE_TOOLS:
      return g_show_toolbar || !g_view3d_object_mode;
    case RGN_TYPE_UI:
      return g_show_sidebar;
    case RGN_TYPE_ASSET_SHELF:
    case RGN_TYPE_ASSET_SHELF_HEADER:
      return g_show_asset_shelf;
    default:
      return false;
  }
}

static std::map<const ScrArea *, std::string> &status_texts()
{
  static std::map<const ScrArea *, std::string> map;
  return map;
}

void frame_area_status_text_set(const ScrArea *area, const char *str)
{
  if (area == nullptr) {
    return;
  }
  if (str) {
    status_texts()[area] = str;
  }
  else {
    status_texts().erase(area);
  }
}

void frame_area_status_texts_prune(const std::function<bool(const ScrArea *)> &keep)
{
  for (auto it = status_texts().begin(); it != status_texts().end();) {
    if (keep(it->first)) {
      ++it;
    }
    else {
      it = status_texts().erase(it);
    }
  }
}

const char *frame_area_status_text(const ScrArea *area)
{
  auto found = status_texts().find(area);
  return found != status_texts().end() ? found->second.c_str() : nullptr;
}

bool frame_area_header_native(const bScreen *screen, const ScrArea *area)
{
  /* (editors, 12-09) As the Video Sequencer's footer above asks it. */
  return screen != nullptr && area != nullptr &&
         ((g_main_header_native && frame_main_area(screen) == area) ||
          (g_drawer_header_pt > 0.0f && g_drawer_header_native &&
           area_role(screen, area) == Role::Drawer));
}

void frame_main_header_native_set(const bool native)
{
  if (native != g_main_header_native) {
    g_main_header_native = native;
    if (frame_active()) {
      refresh_main_screen();
    }
  }
}

void frame_view3d_sidebar_native_set(const bool native)
{
  if (native != g_view3d_sidebar_native) {
    g_view3d_sidebar_native = native;
    if (frame_active()) {
      refresh_main_screen();
    }
  }
}

void frame_view3d_sidebar_blender_draws_set(const bool blender_draws)
{
  if (blender_draws != g_view3d_sidebar_blender_draws) {
    g_view3d_sidebar_blender_draws = blender_draws;
    if (frame_active()) {
      refresh_main_screen();
    }
  }
}

void frame_blender_region_set(const int regiontype, const bool show)
{
  bool *flag = ELEM(regiontype, RGN_TYPE_HEADER, RGN_TYPE_TOOL_HEADER) ? &g_show_header :
               regiontype == RGN_TYPE_TOOLS                              ? &g_show_toolbar :
               regiontype == RGN_TYPE_UI                                 ? &g_show_sidebar :
               ELEM(regiontype, RGN_TYPE_ASSET_SHELF, RGN_TYPE_ASSET_SHELF_HEADER) ?
                                                                           &g_show_asset_shelf :
                                                                           nullptr;
  if (flag && *flag != show) {
    *flag = show;
    refresh_main_screen();
  }
}

static void chrome_room(rcti *rect);

void frame_overlap_rect(const ScrArea *area, rcti *rect)
{
  if (!frame_active() || area == nullptr || area->spacetype != SPACE_VIEW3D ||
      g_main_region == nullptr || g_chrome.top <= 0.0f ||
      BKE_area_find_region_type(area, RGN_TYPE_WINDOW) != g_main_region)
  {
    return;
  }
  /* The room the native controls leave free: Blender's own regions over the view (toolbar,
   * sidebar, header, tool settings, asset shelf) are laid out in it. */
  chrome_room(rect);
  /* A little under the floating groups (not edge to edge with them), and the native spacing
   * (10 pt) from the tool column and the dock or right column: the sidebar opened from the
   * Editors list stands beside the dock as a group does. */
  rect->ymax -= int(8.0f * g_pixels_per_point);
  if (BLI_rcti_size_x(rect) > int(440.0f * g_pixels_per_point)) {
    rect->xmin += int(10.0f * g_pixels_per_point);
    rect->xmax -= int(10.0f * g_pixels_per_point);
  }
  /* And right of the puck's home (bottom left), as the drawer is: the asset shelf and the redo
   * panel sit along the bottom and would go under it. */
  const int left = int(192.0f * g_pixels_per_point);
  if (BLI_rcti_size_x(rect) > left + int(400.0f * g_pixels_per_point)) {
    rect->xmin = std::max(rect->xmin, left);
  }
}

void frame_visible_rect(const ARegion *region, rcti *rect)
{
  if (!frame_active() || region == nullptr || region != g_main_region || g_chrome.top <= 0.0f) {
    return;
  }
  chrome_room(rect);
  /* Blender's own regions over the view (toolbar, header, sidebar, asset shelf): they sit inside
   * the native controls, not at the view's edges, so Blender's own test (a region at the very
   * edge) doesn't take them off the visible rectangle. Done here by their side. */
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *area = screen ? frame_main_area(screen) : nullptr;
  if (area == nullptr || BKE_area_find_region_type(area, RGN_TYPE_WINDOW) != region) {
    return;
  }
  rcti r = *rect;
  for (const ARegion &other : area->regionbase) {
    if (&other == region || !other.overlap || other.winx <= 8 || other.winy <= 8 ||
        (other.flag & (RGN_FLAG_HIDDEN | RGN_FLAG_TOO_SMALL)) ||
        !BLI_rcti_isect(&r, &other.winrct, nullptr))
    {
      continue;
    }
    switch (RGN_ALIGN_ENUM_FROM_MASK(other.alignment)) {
      case RGN_ALIGN_LEFT:
        r.xmin = std::max(r.xmin, other.winrct.xmax + 1);
        break;
      case RGN_ALIGN_RIGHT:
        r.xmax = std::min(r.xmax, other.winrct.xmin - 1);
        break;
      case RGN_ALIGN_TOP:
        r.ymax = std::min(r.ymax, other.winrct.ymin - 1);
        break;
      case RGN_ALIGN_BOTTOM:
        r.ymin = std::max(r.ymin, other.winrct.ymax + 1);
        break;
      default:
        break;
    }
  }
  if (BLI_rcti_size_x(&r) > int(200.0f * g_pixels_per_point) &&
      BLI_rcti_size_y(&r) > int(200.0f * g_pixels_per_point))
  {
    *rect = r;
  }
}

/** The room the native controls leave free in the main 3D view. */
static void chrome_room(rcti *rect)
{
  const float s = g_pixels_per_point;
  rcti r = *rect;
  r.ymax = std::min(r.ymax, g_main_win_ymax - int(g_chrome.top * s));
  r.xmin = std::max(r.xmin, int(g_chrome.left * s));
  if (g_chrome.right_x > 0.0f) {
    r.xmax = std::min(r.xmax, int(g_chrome.right_x * s));
  }
  if (dock_any() && BLI_rcti_size_x(&g_dock_rect_px) > 0) {
    /* The dock floats over the view: the overlays stay left of it (Blender's own offsets keep
     * them clear of its edge). */
    r.xmax = std::min(r.xmax, g_dock_rect_px.xmin);
  }
  if (g_drawer_open && BLI_rcti_size_y(&g_drawer_rect_px) > 0) {
    /* And above the drawer, while this workspace shows one. */
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    rcti drawer;
    if (screen && !g_drawer_left && frame_drawer_area(screen, &drawer) &&
        BLI_rcti_size_y(&drawer) > 0)
    {
      r.ymin = std::max(r.ymin, drawer.ymax);
    }
  }
  if (g_shelf_shown && g_slot_top_px > 0) {
    /* And above the asset shelf in the slot. */
    r.ymin = std::max(r.ymin, g_slot_top_px);
  }
  /* Never less than a usable view (a narrow window keeps Blender's own rectangle). */
  if (BLI_rcti_size_x(&r) > int(200.0f * s) && BLI_rcti_size_y(&r) > int(200.0f * s)) {
    *rect = r;
  }
}

/** `a` less `b`, as up to four rectangles (inclusive pixel bounds). */
static void rect_subtract(const rcti &a, const rcti &b, Vector<rcti> &r_out)
{
  rcti isect;
  if (!BLI_rcti_isect(&a, &b, &isect)) {
    r_out.append(a);
    return;
  }
  if (isect.ymax < a.ymax) { /* Above. */
    r_out.append(rcti{a.xmin, a.xmax, isect.ymax + 1, a.ymax});
  }
  if (isect.ymin > a.ymin) { /* Below. */
    r_out.append(rcti{a.xmin, a.xmax, a.ymin, isect.ymin - 1});
  }
  if (isect.xmin > a.xmin) { /* Left, beside the intersection. */
    r_out.append(rcti{a.xmin, isect.xmin - 1, isect.ymin, isect.ymax});
  }
  if (isect.xmax < a.xmax) { /* Right. */
    r_out.append(rcti{isect.xmax + 1, a.xmax, isect.ymin, isect.ymax});
  }
}

void frame_draw_gaps(wmWindow *win)
{
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (screen == nullptr) {
    return;
  }
  rcti window;
  BLI_rcti_init(&window, 0, WM_window_native_pixel_x(win) - 1, 0,
                WM_window_native_pixel_y(win) - 1);
  Vector<rcti> free_rects = {window};
  auto cover = [&](const ScrArea &area) {
    if (frame_area_hidden(&area) || BLI_rcti_is_empty(&area.totrct)) {
      return;
    }
    Vector<rcti> next;
    for (const rcti &r : free_rects) {
      rect_subtract(r, area.totrct, next);
    }
    free_rects = std::move(next);
  };
  ED_screen_areas_iter (win, screen, area) {
    cover(*area);
  }
  {
    /* Development trace, when it changes: what the fill covers. */
    static std::string last;
    std::string list;
    for (const rcti &r : free_rects) {
      char buf[64];
      snprintf(buf, sizeof(buf), " %d..%d x %d..%d", r.xmin, r.xmax, r.ymin, r.ymax);
      list += buf;
    }
    if (list != last) {
      last = list;
      trace("frame gaps: %d rects:%s", int(free_rects.size()), list.c_str());
    }
  }
  if (free_rects.is_empty()) {
    return;
  }
  /* The 3D view's own background: the view seems to run on under the dock (the editors' border
   * color read as a black band). -=S=- (editors, 12-16) With another editor as the main one
   * (inset beside the tool column and the dock: a render, Compositing's node editor, an editor put
   * full screen), that editor's own background: it runs on under the glass columns, as the 3D
   * view does (the 3D view's gray was a frame around it). */
  float color[4];
  const ScrArea *main = frame_main_area(screen);
  ui::theme::get_color_type_4fv(
      TH_BACK, (main && frame_area_rounded(main)) ? int(main->spacetype) : SPACE_VIEW3D, color);
  if (main && main->spacetype == SPACE_VIEW3D && main->spacedata.first()) {
    /* A mode's own background (Sculpt Mode's) runs on too. */
    ViewLayer *view_layer = WM_window_get_active_view_layer(win);
    const Object *ob = view_layer ? BKE_view_layer_active_object_get(view_layer) : nullptr;
    const View3DBackground background = ED_view3d_background_get(
        WM_window_get_active_scene(win),
        reinterpret_cast<const View3D *>(main->spacedata.first()),
        ob ? int(ob->mode) : int(OB_MODE_OBJECT));
    if (background.from_mode) {
      ED_view3d_background_border_color(background, color);
    }
  }
  color[3] = 1.0f;
  GPUVertFormat *format = immVertexFormat();
  const uint pos = GPU_vertformat_attr_add(
      format, "pos", blender::gpu::VertAttrType::SFLOAT_32_32);
  immBindBuiltinProgram(GPU_SHADER_3D_UNIFORM_COLOR);
  immUniformColor4fv(color);
  for (const rcti &r : free_rects) {
    immRectf(pos, float(r.xmin), float(r.ymin), float(r.xmax + 1), float(r.ymax + 1));
  }
  immUnbindProgram();
}

/** Each main-loop tick: the frame turning on or off (style change, development switch) lays the
 * screens out again. */
extern "C" void GHOST_iosSetEditorPickUp(bool on);

void frame_tick()
{
  native_regions_prune();
  /* Editors are picked up (a finger held, then dragged) only where the frame is off: in Classic
   * Touch a drag is never "held" (it orbits, scrolls or runs the tool). */
  {
    static int told = -1;
    const int pick_up = frame_active() ? 0 : 1;
    if (pick_up != told) {
      told = pick_up;
      GHOST_iosSetEditorPickUp(pick_up != 0);
    }
  }
  if (g_chrome_dirty) {
    /* The native chrome moved (built, rotated, the dock opened): the overlays follow. */
    g_chrome_dirty = false;
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    ScrArea *area = screen ? frame_main_area(screen) : nullptr;
    ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_WINDOW) : nullptr;
    if (region && region == g_main_region) {
      region->runtime->visible_rect = rcti{};
      ED_region_tag_redraw(region);
      if (g_show_sidebar || (g_view3d_sidebar_native && g_view3d_sidebar_blender_draws)) {
        /* Blender's sidebar is laid out in the room the chrome leaves: it follows (the dock's
         * tab rail comes after the dock opens, and the sidebar stayed under it). */
        refresh_main_screen();
      }
    }
    else if (area && area->spacetype != SPACE_VIEW3D) {
      refresh_main_screen(); /* Another editor full screen sits under the native top row. */
    }
  }
  if (g_slot_dirty) {
    /* The slot's top moved after the dock was placed (the shelf sizes itself as it draws): the
     * dock follows. */
    g_slot_dirty = false;
    refresh_main_screen();
  }
  {
    /* Another workspace (another screen): the picks were the old screen's editors. */
    static const bScreen *last_screen = nullptr;
    wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
    wmWindow *win = wm ? wm->windows.first() : nullptr;
    const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    if (screen != last_screen) {
      last_screen = screen;
      g_main_pick = nullptr;
      g_drawer_pick = nullptr;
      if (g_fill_area != nullptr) {
        /* Left while its drawer's editor filled the screen (and before the layout named the new
         * workspace, #frame_drawer_workspace): its drawer is kept as it was before, open. */
        g_fill_area = nullptr;
        g_fill_main_before = nullptr;
        g_drawer_open = true;
      }
    }
  }
  static bool was_active = false;
  const bool active = frame_active();
  if (active != was_active) {
    was_active = active;
    trace("frame: %s", active ? "Classic Touch's frame on" : "off");
    refresh_all_screens();
  }
}

/** `BKE_screen_area_map_find_area_xy` in the frame: by run-time rectangle, the smallest one
 * that holds the point (a dock editor over the main one), never a hidden area. */
static bool area_find_cb(const ScrAreaMap *areamap,
                         const int spacetype,
                         const int xy[2],
                         ScrArea **r_area)
{
  if (!frame_active()) {
    return false;
  }
  ScrArea *best = nullptr;
  for (ScrArea &area : const_cast<ScrAreaMap *>(areamap)->areabase) {
    if (frame_area_hidden(&area) || !BLI_rcti_isect_pt_v(&area.totrct, xy)) {
      continue;
    }
    if (!best || BLI_rcti_size_x(&area.totrct) * BLI_rcti_size_y(&area.totrct) <
                     BLI_rcti_size_x(&best->totrct) * BLI_rcti_size_y(&best->totrct))
    {
      best = &area;
    }
  }
  *r_area = (best && ELEM(spacetype, SPACE_TYPE_ANY, best->spacetype)) ? best : nullptr;
  return true;
}

void frame_register()
{
  static bool done = false;
  if (!done) {
    done = true;
    BKE_screen_area_frame_find_cb = area_find_cb;
  }
}

/* -------------------------------------------------------------------- */
/** \name Frame check (development: `Documents/touch_frame_check_request`)
 *
 * The land check for the frame: what it shows, and that nothing it does is saved. "report"
 * writes the frame's state and the layout's signature; "compare <file>" compares the signature
 * of the layout in memory and of the screens saved in `<file>` with the last report's.
 * \{ */

/** Everything a file keeps of a screen's layout (verts, areas, regions), Blender's run-time
 * region flags left out. */
/**
 * `normalized`: verts as fractions of the screen's extent (3 decimals) and View2D left out, for
 * comparing layouts made under different preferences (Blender scales verts to the screen's size,
 * which the top and status bars' height changes). Region sizes are in UI units either way.
 */
static std::string layout_signature(const Main *bmain, const bool normalized = false)
{
  std::ostringstream out;
  out.setf(std::ios::fixed);
  for (const bScreen &screen : const_cast<Main *>(bmain)->screens) {
    out << screen.id.name << ":";
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    for (const ScrVert &v : const_cast<bScreen &>(screen).vertbase) {
      x0 = std::min(x0, float(v.vec.x));
      y0 = std::min(y0, float(v.vec.y));
      x1 = std::max(x1, float(v.vec.x));
      y1 = std::max(y1, float(v.vec.y));
    }
    auto vx = [&](const short x) -> std::string {
      std::ostringstream o;
      if (normalized) {
        o.setf(std::ios::fixed);
        o.precision(3);
        o << (x1 > x0 ? (x - x0) / (x1 - x0) : 0.0f);
      }
      else {
        o << x;
      }
      return o.str();
    };
    auto vy = [&](const short y) -> std::string {
      std::ostringstream o;
      if (normalized) {
        o.setf(std::ios::fixed);
        o.precision(3);
        o << (y1 > y0 ? (y - y0) / (y1 - y0) : 0.0f);
      }
      else {
        o << y;
      }
      return o.str();
    };
    for (const ScrVert &v : const_cast<bScreen &>(screen).vertbase) {
      out << vx(v.vec.x) << "," << vy(v.vec.y) << ";";
    }
    for (const ScrArea &area : const_cast<bScreen &>(screen).areabase) {
      out << "[" << int(area.spacetype) << " " << vx(area.v1->vec.x) << " " << vy(area.v1->vec.y)
          << " " << vx(area.v3->vec.x) << " " << vy(area.v3->vec.y) << " "
          /* Blender's run-time update tags left out. */
          << (area.flag & ~(AREA_FLAG_REGION_SIZE_UPDATE | AREA_FLAG_ACTIONZONES_UPDATE |
                            AREA_FLAG_ACTIVE_TOOL_UPDATE));
      for (const ARegion &region : const_cast<ScrArea &>(area).regionbase) {
        /* Blender's run-time flags left out (set again on every layout or poll). */
        const int flag = region.flag & ~(RGN_FLAG_TOO_SMALL | RGN_FLAG_SIZE_CLAMP_X |
                                         RGN_FLAG_SIZE_CLAMP_Y | RGN_FLAG_POLL_FAILED);
        const View2D &v2d = region.v2d;
        /* Only a region's own size is a setting (a sidebar's width, a timeline's height): the
         * dimension it is aligned along. The other one, and both of a region that fills its area,
         * follow the area and are rewritten by Blender on every layout (`region_rect_recursive`). */
        const int align = RGN_ALIGN_ENUM_FROM_MASK(region.alignment);
        const bool is_header = ELEM(region.regiontype,
                                    RGN_TYPE_HEADER,
                                    RGN_TYPE_TOOL_HEADER,
                                    RGN_TYPE_FOOTER,
                                    RGN_TYPE_ASSET_SHELF_HEADER);
        int size = -1;
        if (ELEM(align, RGN_ALIGN_TOP, RGN_ALIGN_BOTTOM)) {
          size = region.sizey;
        }
        else if (ELEM(align, RGN_ALIGN_LEFT, RGN_ALIGN_RIGHT)) {
          size = region.sizex;
        }
        if (normalized && is_header) {
          size = -1; /* A header's height comes from the preferences (each style has its own). */
        }
        out << " r" << int(region.regiontype) << "/" << int(region.alignment) << "/" << flag
            << "/" << size;
        if (normalized) {
          continue; /* View2D is in pixels, so it follows the preferences' scale too. */
        }
        out << " v2d " << v2d.cur.xmin << "," << v2d.cur.xmax << "," << v2d.cur.ymin << ","
            << v2d.cur.ymax;
        /* A header's `tot` is its content's width, set again by its layout on every redraw
         * (`UI_view2d_totRect_set`); every other region's is compared. */
        if (!ELEM(region.regiontype,
                  RGN_TYPE_HEADER,
                  RGN_TYPE_TOOL_HEADER,
                  RGN_TYPE_FOOTER,
                  RGN_TYPE_ASSET_SHELF_HEADER))
        {
          out << " " << v2d.tot.xmin << "," << v2d.tot.xmax << "," << v2d.tot.ymin << ","
              << v2d.tot.ymax;
        }
      }
      out << "]";
    }
    out << "\n";
  }
  return out.str();
}

static std::string g_reported_signature;

/**
 * Two normalized layout signatures are the same layout: equal text, except that a vertex's
 * fraction of the screen's extent (the only numbers with a decimal point in a normalized
 * signature) may differ by one thousandth. Blender rescales a screen's vertices at every change
 * of the screen's size, each to a whole pixel (`screen_geom_vertices_scale_pass`), and the styles
 * have different bar heights: after a few style switches and file loads a vertex sits a pixel
 * from where one direct scaling would put it, about 0.0005 of a 2,000 px screen, and the third
 * decimal can fall either way (found 11-24: 0.123 against 0.124 for one edge, on main, after the
 * health check had run in two styles). Area kinds, counts, the pairing of their corners, region
 * types, alignments, flags and sizes stay exact; a real fault is ten times this allowance.
 */
static bool normalized_layouts_match(const std::string &a, const std::string &b)
{
  size_t i = 0, j = 0;
  auto number_end = [](const std::string &text, size_t at) {
    while (at < text.size() && (isdigit(uchar(text[at])) || text[at] == '.')) {
      at++;
    }
    return at;
  };
  while (i < a.size() && j < b.size()) {
    if (isdigit(uchar(a[i])) && isdigit(uchar(b[j]))) {
      const size_t ie = number_end(a, i), je = number_end(b, j);
      const std::string na = a.substr(i, ie - i), nb = b.substr(j, je - j);
      const bool fraction = na.find('.') != std::string::npos && nb.find('.') != std::string::npos;
      if (fraction ? fabs(atof(na.c_str()) - atof(nb.c_str())) > 0.0011 : na != nb) {
        return false;
      }
      i = ie;
      j = je;
      continue;
    }
    if (a[i] != b[j]) {
      return false;
    }
    i++;
    j++;
  }
  return i == a.size() && j == b.size();
}

static void check_report(bContext *C, FILE *f)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  if (screen == nullptr) {
    fprintf(f, "[FAIL] no screen\n");
    return;
  }
  rcti full;
  WM_window_rect_calc(win, &full);
  ScrArea *main = frame_main_area(screen);
  int hidden = 0, shown = 0;
  for (ScrArea &area : screen->areabase) {
    (frame_area_hidden(&area) ? hidden : shown)++;
  }
  bool header_hidden = false;
  if (main) {
    for (ARegion &region : main->regionbase) {
      if (region.regiontype == RGN_TYPE_HEADER) {
        header_hidden = (region.flag & RGN_FLAG_TOO_SMALL) || BLI_rcti_size_y(&region.winrct) <= 1;
      }
    }
  }
  const bool fills = main && main->totrct.xmin == full.xmin && main->totrct.xmax == full.xmax &&
                     main->totrct.ymax == full.ymax &&
                     (!frame_status_bar_hidden() || main->totrct.ymin == full.ymin);
  fprintf(f,
          "[info] frame %s; main area %d (%d x %d px of a %d x %d window); %d shown, %d off "
          "screen\n",
          frame_active() ? "on" : "off",
          main ? int(main->spacetype) : -1,
          main ? main->winx : 0,
          main ? main->winy : 0,
          BLI_rcti_size_x(&full) + 1,
          BLI_rcti_size_y(&full) + 1,
          shown,
          hidden);
  fprintf(f, "[%s] the largest 3D view fills the window (%s)\n",
          fills && main->spacetype == SPACE_VIEW3D ? "ok" : "FAIL",
          frame_status_bar_hidden() ? "to its bottom edge: no status bar" :
                                      "down to Blender's status bar");
  fprintf(f, "[%s] every other editor is off screen (the dock is closed)\n",
          shown == 1 ? "ok" : "FAIL");
  fprintf(f, "[%s] the 3D view's own header is hidden (native groups replace it)\n",
          header_hidden ? "ok" : "FAIL");
}

static bool file_signature(const std::string &path, std::string &r_sig)
{
  BlendFileReadReport reports{};
  BlendFileData *bfd = BLO_read_from_file(path.c_str(), BLO_READ_SKIP_USERDEF, &reports);
  if (bfd == nullptr) {
    return false;
  }
  r_sig = layout_signature(bfd->main);
  BLO_blendfiledata_free(bfd);
  return true;
}

/** The first difference between two signatures, for the log (screen name and context). */
static void log_difference(FILE *f, const char *what, const std::string &a, const std::string &b)
{
  std::istringstream sa(a), sb(b);
  std::string la, lb;
  while (std::getline(sa, la) && std::getline(sb, lb)) {
    if (la == lb) {
      continue;
    }
    size_t at = 0;
    while (at < la.size() && at < lb.size() && la[at] == lb[at]) {
      at++;
    }
    const size_t from = at > 120 ? at - 120 : 0;
    fprintf(f, "[info]   %s differs in screen %s at character %zu:\n", what,
            la.substr(0, la.find(':')).c_str(), at);
    fprintf(f, "[info]     ...%.240s\n[info]     ...%.240s\n", la.c_str() + from,
            lb.c_str() + std::min(from, lb.size()));
    return;
  }
}

/** "compare <Touch, frame on> <Touch, frame off> <Classic>": memory against the reference taken
 * with the frame off; the frame's own effect on a saved file (on against off, same preferences:
 * exact); and a Classic Touch file against a Classic one (proportional: each style has its own
 * preferences, so its bars and hence Blender's vert scale differ). All files read back from disk,
 * as a later session or desktop Blender would read them. */
static void check_compare(bContext *C, FILE *f, const std::string &args)
{
  std::istringstream in(args);
  std::string on_path, off_path, classic_path;
  in >> on_path >> off_path >> classic_path;
  const std::string now = layout_signature(CTX_data_main(C));
  fprintf(f, "[%s] with the frame off again, the layout in memory is as before it was on\n",
          now == g_reported_signature ? "ok" : "FAIL");
  if (now != g_reported_signature) {
    log_difference(f, "memory", now, g_reported_signature);
  }
  std::string on_sig, off_sig;
  if (!file_signature(on_path, on_sig) || !file_signature(off_path, off_sig)) {
    fprintf(f, "[FAIL] could not read the saved copies\n");
    return;
  }
  fprintf(f,
          "[%s] a file saved with the frame on is the file saved with it off (verts, areas, "
          "region sizes, View2D)\n",
          on_sig == off_sig ? "ok" : "FAIL");
  if (on_sig != off_sig) {
    log_difference(f, "the frame-on file", on_sig, off_sig);
  }
  BlendFileReadReport reports{};
  BlendFileData *on_bfd = BLO_read_from_file(on_path.c_str(), BLO_READ_SKIP_USERDEF, &reports);
  BlendFileData *classic_bfd = BLO_read_from_file(
      classic_path.c_str(), BLO_READ_SKIP_USERDEF, &reports);
  if (on_bfd && classic_bfd) {
    const std::string a = layout_signature(on_bfd->main, true);
    const std::string b = layout_signature(classic_bfd->main, true);
    const bool same = normalized_layouts_match(a, b);
    fprintf(f,
            "[%s] opened in Classic, a Classic Touch file has Classic's layout (proportions to "
            "a thousandth, areas, regions)%s\n",
            same ? "ok" : "FAIL",
            same && a != b ? ": a vertex a rounding step apart" : "");
    if (a != b) {
      log_difference(f, "the Classic Touch file", a, b);
    }
  }
  else {
    fprintf(f, "[FAIL] could not read the copies for the proportional comparison\n");
  }
  if (on_bfd) {
    BLO_blendfiledata_free(on_bfd);
  }
  if (classic_bfd) {
    BLO_blendfiledata_free(classic_bfd);
  }
}

/** A synthetic finger, as GHOST makes one, at the main 3D view's centre: a long press, then a
 * drag. Classic's finger paths would pick the editor up (dock-only move) or move an edge; in the
 * frame neither may start. */
static int g_gesture_xy[2];
static std::string g_gesture_signature;

static void finger_event(wmWindow *win, const int type, const int val, const int xy[2], uchar touch)
{
  wmEvent event = *win->runtime->eventstate;
  event.type = wmEventType(type);
  event.val = val;
  event.flag = eWM_EventFlag(0);
  event.xy[0] = event.prev_xy[0] = xy[0];
  event.xy[1] = event.prev_xy[1] = xy[1];
  event.tablet.ios_touch = touch;
  WM_event_add(win, &event);
  win->runtime->eventstate->xy[0] = xy[0];
  win->runtime->eventstate->xy[1] = xy[1];
}

static void check_gesture(bContext *C, FILE *f)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *main = screen ? frame_main_area(screen) : nullptr;
  if (!main) {
    fprintf(f, "[FAIL] no main area for the gesture\n");
    return;
  }
  g_gesture_signature = layout_signature(CTX_data_main(C));
  const int xy[2] = {BLI_rcti_cent_x(&main->totrct), BLI_rcti_cent_y(&main->totrct)};
  const int to[2] = {xy[0] + 200, xy[1] - 120};
  g_gesture_xy[0] = xy[0];
  g_gesture_xy[1] = xy[1];
  finger_event(win, MOUSEMOVE, KM_NOTHING, xy, WM_IOS_TOUCH_FINGER);
  finger_event(win, LEFTMOUSE, KM_PRESS, xy, WM_IOS_TOUCH_FINGER | WM_IOS_TOUCH_HELD);
  finger_event(win, MOUSEMOVE, KM_NOTHING, to,
               WM_IOS_TOUCH_FINGER | WM_IOS_TOUCH_HELD | WM_IOS_TOUCH_DRAG);
  fprintf(f, "[info] finger long press at (%d, %d) and a drag to (%d, %d) sent\n", xy[0], xy[1],
          to[0], to[1]);
}

static void check_gesture_result(bContext *C, FILE *f)
{
  wmWindowManager *wm = CTX_wm_manager(C);
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bool area_op = false;
  if (win) {
    for (wmEventHandler &handler : win->runtime->modalhandlers) {
      if (handler.type == WM_HANDLER_TYPE_OP) {
        const wmOperator *op = reinterpret_cast<wmEventHandler_Op &>(handler).op;
        if (op && (STREQ(op->type->idname, "SCREEN_OT_area_move") ||
                   STREQ(op->type->idname, "SCREEN_OT_area_join") ||
                   STREQ(op->type->idname, "SCREEN_OT_actionzone")))
        {
          area_op = true;
        }
      }
    }
  }
  const bool moving = ED_screen_ios_moving_area() != nullptr;
  if (win) {
    const int to[2] = {g_gesture_xy[0] + 200, g_gesture_xy[1] - 120};
    finger_event(win, LEFTMOUSE, KM_RELEASE, to, WM_IOS_TOUCH_FINGER | WM_IOS_TOUCH_DRAG);
  }
  fprintf(f,
          "[%s] a finger long press and drag in the 3D view starts no area move or join (area "
          "operator %s, editor lifted %s)\n",
          !area_op && !moving ? "ok" : "FAIL", area_op ? "running" : "none", moving ? "yes" : "no");
  const std::string now = layout_signature(CTX_data_main(C));
  /* Region View2D may scroll with a drag; the screen's verts and areas must not move. */
  auto verts = [](const std::string &sig) {
    std::string out;
    std::istringstream in(sig);
    std::string line;
    while (std::getline(in, line)) {
      out += line.substr(0, line.find('[')) + "\n";
    }
    return out;
  };
  fprintf(f, "[%s] and the screen's layout did not change\n",
          verts(now) == verts(g_gesture_signature) ? "ok" : "FAIL");
}

void frame_check_tick(bContext *C)
{
  static double last = 0.0;
  const double now = double(clock()) / CLOCKS_PER_SEC;
  if (now - last < 0.5) {
    return;
  }
  last = now;
  const std::string request = documents_dir() + "/touch_frame_check_request";
  struct stat st;
  if (stat(request.c_str(), &st) != 0) {
    return;
  }
  std::string text;
  {
    std::ifstream in(request);
    std::getline(in, text);
  }
  unlink(request.c_str());
  const std::string out_path = documents_dir() + "/run/sharit_frame_check.txt";
  FILE *f = fopen(out_path.c_str(), "a");
  if (f == nullptr) {
    return;
  }
  if (text == "baseline") {
    g_reported_signature = layout_signature(CTX_data_main(C));
    fprintf(f, "[info] layout before Classic Touch: %zu bytes over %d screens\n",
            g_reported_signature.size(), BLI_listbase_count(&CTX_data_main(C)->screens));
  }
  else if (text == "report") {
    check_report(C, f);
  }
  else if (text == "gesture") {
    check_gesture(C, f);
  }
  else if (text == "gesture_check") {
    check_gesture_result(C, f);
  }
  else if (text.rfind("compare ", 0) == 0) {
    check_compare(C, f, text.substr(8));
  }
  fprintf(f, "[step] %s done\n", text.substr(0, text.find(' ')).c_str());
  fclose(f);
}

/** \} */

}  // namespace blender::ed::sharit

/** -=S=- (editors, 12-21, U6) Development: the dock's panes from the bench (`ctypes`), until their
 * toolbar icons are made: `SHARIT_benchDockPane(name, 1|0|-1)` opens, closes or reads one;
 * `SHARIT_benchDockSlot(name, out[4])` gives its place (x, y, width, height in points). */
extern "C" __attribute__((used, visibility("default"))) int SHARIT_benchDockPane(const char *name,
                                                                                const int open)
{
  using namespace blender::ed::sharit;
  const int i = bench_dock_pane(name);
  if (i < 0) {
    return -1;
  }
  if (open >= 0) {
    frame_dock_pane_set(DockPane(i), open != 0);
  }
  return frame_dock_pane_open(DockPane(i)) ? 1 : 0;
}

extern "C" __attribute__((used, visibility("default"))) int SHARIT_benchDockSlot(const char *name,
                                                                                float *r_out)
{
  using namespace blender::ed::sharit;
  const int i = bench_dock_pane(name);
  DockSlot slot;
  if (i < 0 || r_out == nullptr || !frame_dock_pane_slot(DockPane(i), &slot)) {
    return 0;
  }
  r_out[0] = slot.x;
  r_out[1] = slot.y;
  r_out[2] = slot.width;
  r_out[3] = slot.height;
  return 1;
}

/** -=S=- (editors, 12-21, U6 rule 14) Development: the dock column's width asked (points), as the
 * drag will; returns the width laid out at the last pass. */
extern "C" __attribute__((used, visibility("default"))) float SHARIT_benchDockWidth(const float width_pt)
{
  using namespace blender::ed::sharit;
  if (width_pt > 0.0f) {
    frame_set_dock_width(width_pt);
  }
  return frame_dock_width();
}

/** -=S=- (editors, 12-22, rule 19) Development: a system view over the drawer's editor (or, with
 * no drawer editor, the main one) set on (1) or off (0) as usd's browser will set it, from the
 * bench (`ctypes`): `SHARIT_benchSystemView(on)`; returns the editor's `spacetype` (-1: none). */
extern "C" __attribute__((used, visibility("default"))) int SHARIT_benchSystemView(const int on)
{
  using namespace blender;
  using namespace blender::ed::sharit;
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  const bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *area = screen ? frame_drawer_area(screen, nullptr) : nullptr;
  area = area ? area : (screen ? frame_main_area(screen) : nullptr);
  const ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_WINDOW) : nullptr;
  if (region == nullptr) {
    return -1;
  }
  frame_region_system_view_set(region, on != 0);
  return area->spacetype;
}
