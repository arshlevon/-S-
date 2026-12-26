/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * Classic Touch's screen frame (decision 13): with interface style 1, the largest 3D
 * view fills the window and the other editors live in the dock (right) or the drawer (bottom),
 * shown and hidden by SHARiT. Only the areas' run-time rectangles change: the screen's verts,
 * edges, areas and regions as saved in a file stay exactly as Blender keeps them, so a file
 * saved in Classic Touch opens the same in Classic Desktop or desktop Blender.
 *
 * The hooks in Blender's screen code call these and do nothing unless #frame_active().
 */

#pragma once

#include <cstdint>
#include <functional>
#include <string>

namespace blender {
struct rcti;
struct ARegion;
struct ScrArea;
struct bScreen;
struct wmWindow;
struct bContext;
struct Scene; /* -=S=- (usd, 12-16) */
struct ReportList; /* -=S=- (usd, 12-16) */
struct wmOperator;
struct wmDrag;
}  // namespace blender

namespace blender::ed::sharit {

/** Classic Touch (interface style 1) with its screen frame on (development: `touch_frame_off_`
 * turns it off). */
bool frame_active();

/** `area_calc_totrct`: replaces `area->totrct` (and `winx`/`winy`) with the frame's rectangle
 * for that area. `window_rect` is the screen's rectangle (the window less its global areas). */
void frame_area_rect(const bScreen *screen, ScrArea *area, const rcti *window_rect);
/** -=S=- (sculpt, 12-23, UX rule 27) Around Blender's full layout of a window's areas
 * (#ED_screen_refresh). Begin: the dock's width and the drawer's height as asked are taken for this
 * layout. (Blender also measures one area alone, #ED_area_update_region_sizes: taken there, that
 * area stood at the new place and the others at the old one.) End: every area is placed, and the
 * native views on the dock go with them (#dock_moved). */
void frame_layout_begin(const wmWindow *win);
void frame_layout_end(const wmWindow *win);

/** `region_rect_recursive`: regions the frame replaces with native controls take no room (the
 * 3D view's header and toolbar, the dock editors' headers and Properties' tab bar). */
bool frame_region_hidden(const ScrArea *area, const ARegion *region);
/** -=S=- (editors, 12-24, rule 36b) The Asset Browser's catalogs' region (`RGN_TYPE_TOOLS`) in
 * Touch, in the drawer or as the main editor; not in the dock's narrow pane, whose bar has them
 * behind a button. The bar's Catalogs button is the one way to hide the list and to restore it:
 * #RGN_FLAG_HIDDEN_BY_USER, which stays in the file. The layout makes #RGN_FLAG_HIDDEN follow it,
 * whatever else set that (Shading's File Browser in the startup file, a dock pane's editor, T, a
 * script). */
bool frame_catalogs_region(const ScrArea *area, const ARegion *region);
/** Its narrowest width, and the room it leaves the grid in a narrow window (`ARegion.sizex`'s unit). */
constexpr int frame_catalogs_width_min = 164; /* (-=S=- 12-24, A62: names of 8 letters fit.) */
constexpr int frame_catalogs_rest_min = 100;
/** -=S=- (editors, 12-24, A62) `area` is too narrow for the list and the assets beside it (a side
 * drawer at 320 points): the list is not shown, and the Catalogs button opens it over the assets,
 * the whole width, until a catalog is picked or the button is tapped again. What the person chose
 * (#RGN_FLAG_HIDDEN_BY_USER) is not touched: a wide area has it again. */
bool frame_catalogs_narrow(const ScrArea *area);
/** The list is open over the assets of `area`, a narrow one; and opens or closes it there (with no
 * area: forgets it). */
bool frame_catalogs_over(const ScrArea *area);
void frame_catalogs_over_set(bContext *C, ScrArea *area, bool over);
/** -=S=- (editors, 12-24) The pointer left `region`, or (null) went onto a native control: the
 * file or asset under it is not lit any more. (Blender's `FILE_OT_highlight` clears that only
 * while the pointer moves inside the list.) Touch only. */
void frame_file_unlight(ScrArea *area, const ARegion *region);
/** -=S=- (editors, 12-24, A75) Whether a file or asset may show as under the pointer: in Touch
 * only under a mouse, a trackpad's pointer or a hovering Pencil, and (A80) while a finger or the
 * Pencil presses, not in a scroll (lifted, it leaves the pointer's place behind with nothing on
 * it); in Desktop style always. */
bool frame_file_lit();
/** -=S=- (interface, 12-09) The touch layout shows the main 3D view's sidebar natively (a glass
 * panel; Blender keeps it open or closed): its region is hidden from Blender's layout. */
void frame_view3d_sidebar_native_set(bool native);
/** -=S=- (interface, 12-09) With the native panel, Blender's own sidebar draws (open by its own
 * flag) while the panel's category holds an add-on's panel the reader doesn't read whole. */
void frame_view3d_sidebar_blender_draws_set(bool blender_draws);

/** `region_rect_recursive`, for an area's first region: the rectangle Blender lays the area's
 * overlapping regions out in. For the main 3D view it becomes the room the native controls
 * leave free, so Blender's own toolbar, sidebar, header and asset shelf (where shown) don't go
 * under them. */
void frame_overlap_rect(const ScrArea *area, rcti *rect);

/** Blender's own regions of the main 3D view. The native controls cover Object mode; told
 * another mode, the frame shows Blender's header, tool settings and toolbar too. Each can be
 * shown by hand as well (`regiontype`: RGN_TYPE_HEADER with the tool settings, RGN_TYPE_TOOLS,
 * RGN_TYPE_UI the sidebar). */
void frame_view3d_object_mode_set(bool object_mode);
bool frame_blender_region_shown(int regiontype);
void frame_blender_region_set(int regiontype, bool show);
/** A described header (`sharit_header.mm`) stands in for the main editor's own header (an
 * editor other than a 3D view): its header region is hidden while this is on. */
void frame_main_header_native_set(bool native);
/** (editors, 12-09) Whether `area`'s header is described and native just now: the main editor's
 * (#frame_main_header_native_set) or the drawer's editor's (#frame_set_drawer_header's
 * `native_header`). Its native header then holds what Blender draws elsewhere in the editor (the
 * animation editors' channel search). */
bool frame_area_header_native(const bScreen *screen, const ScrArea *area);
/** A modal operator's header text (`ED_area_status_text`: transform's "D: 0.5 | ...", stitch,
 * rip) for an area whose header Blender hides in Touch: kept here for the native header to show
 * (null clears it). */
void frame_area_status_text_set(const ScrArea *area, const char *str);
/** That text for `area`, or null. */
const char *frame_area_status_text(const ScrArea *area);
/** The main 3D view's info text (`view3d_draw_region_info`): true when `region` is the main
 * view's in Touch, and Blender's text between this and #view3d_info_native_end is read for the
 * native readouts instead of drawn (`BLF_draw_default_capture_set`). */
bool view3d_info_native_begin(const ARegion *region);
void view3d_info_native_end(const ARegion *region);
/** Whether #view3d_info_native_begin would take `region` (Touch's main view, its readouts on):
 * its info text is then Touch's native readouts', not Blender's to draw. */
bool view3d_info_native_takes(const ARegion *region);
/** Drops the texts of areas `keep` refuses (no longer on a window's screen; every one while no
 * modal operator runs), so a stale text can't stay after a freed area, a file load, or a modal
 * operator that ended without clearing its text. */
void frame_area_status_texts_prune(const std::function<bool(const ScrArea *)> &keep);

/** Areas the frame keeps off screen now (closed dock or drawer, and the others). */
bool frame_area_hidden(const ScrArea *area);

/** The area that fills the window: the largest 3D view (else the largest area). */
ScrArea *frame_main_area(const bScreen *screen);
/** The main editor without the user's pick: the largest 3D view (else the largest editor). */
ScrArea *frame_default_main_area(const bScreen *screen);

/** The dock (Outliner above Properties), closed by default. Changing it lays the screen out
 * again. */
bool frame_dock_open();
void frame_dock_set(bool open);

/** The dock's two editors on their own (SPACE_OUTLINER, SPACE_PROPERTIES): one open has the
 * whole dock, both stack (Outliner above). #frame_dock_set sets both. */
bool frame_dock_part_open(int spacetype);
void frame_dock_part_set(int spacetype, bool open);

/**
 * -=S=- (editors, 12-21, the user's toolbar, U6) The dock is a stack of panes, one per toolbar
 * icon, in the toolbar's order (top to bottom). An editor pane is one of Blender's editors under
 * SHARiT's native views (Outliner, Properties); a native pane is a place only, for SHARiT's own
 * views (the N Panel, the Add-ons list).
 * - A pane opens in the dock's column, left of the toolbar (#frame_set_dock_bounds).
 * - Open panes stack in this order, sharing the column's height (Outliner and Properties alone
 *   as before: 35 % and the rest).
 * - A pane is never under 240 pt: when one more would not fit, the pane opened longest ago
 *   closes.
 * - Open panes are kept for the session, across workspaces and full screen.
 * #frame_dock_part_set and #frame_dock_set are the Outliner's and Properties' panes.
 */
/* -=S=- (editors, 12-22, the user's rule 18) No File Browser pane: Blender's File Browser is an
 * editor for the drawer only. -=S=- (usd, 12-24, rules 26 and 41) Nor a Spreadsheet's or an Asset
 * Browser's: the drawer's too. */
enum class DockPane { Outliner, Properties, NPanel, Addons };
constexpr int DOCK_PANE_NUM = int(DockPane::Addons) + 1;
void frame_dock_pane_set(DockPane pane, bool open);
bool frame_dock_pane_open(DockPane pane);
/** True once after the 240 pt rule closed `pane` (cleared when read, and when the pane is set):
 * a pane that follows a flag of Blender's (the 3D view's sidebar) tells that close from its own. */
bool frame_dock_pane_closed_by_room(DockPane pane);
/** A pane's place, in UIKit points from the window's top left. */
struct DockSlot {
  float x, y, width, height;
};
/** The pane's place now (false: closed, or not laid out yet). */
bool frame_dock_pane_slot(DockPane pane, DockSlot *r_slot);
/** -=S=- (interface, 12-24, UX rule 28) The gap between two open panes, one above the other (UIKit
 * points from the window's top left): a handle that moves height from one to the other. */
struct DockGap {
  DockPane upper = DockPane::Outliner, lower = DockPane::Outliner;
  float x = 0.0f, width = 0.0f;
  /** Its middle, the upper pane's foot and the lower one's top. */
  float y = 0.0f, upper_foot = 0.0f, lower_top = 0.0f;
  float upper_height = 0.0f, lower_height = 0.0f;
  /** The two have more than the least height (240 pt each) between them. */
  bool movable = false;
};
/** The gaps now, top to bottom; returns how many, -1 while an open pane isn't placed yet. */
int frame_dock_gaps(DockGap r_gaps[DOCK_PANE_NUM - 1]);
/** The gap between `upper` and `lower` moved to `y_pt`, no pane under 240 pt; the others keep their
 * heights. The heights are kept, for the session as the width, for this set of open panes: the
 * same ones opened again have them, any other set the defaults. */
void frame_dock_gap_move(DockPane upper, DockPane lower, float y_pt);
/** The default shares (Outliner 35, Properties 65, the others even) of the two panes' height. */
void frame_dock_gap_reset(DockPane upper, DockPane lower);
/** Development: no heights given by hand any more. */
void frame_dock_heights_forget();
/** -=S=- (editors, 12-21, rule 14) The tool column's right edge (points from the window's left;
 * 0: none, the window's edge): the widest dock column leaves the viewport 400 pt from there. */
void frame_set_viewport_left(float left_pt);
/** -=S=- (editors, 12-21, U6 rule 14) The dock column's width (points) as the person drags it:
 * clamped to 280 pt up to as wide as leaves the viewport 400 pt left of it; 340 until set. Kept
 * for the session. #frame_dock_width: the width laid out now. */
void frame_set_dock_width(float width_pt);
float frame_dock_width();
/** The column's width before any drag (340 pt): a double tap's way back. */
float frame_dock_default_width();

/** The native chrome over the main 3D view, in UIKit points from the window's top left: the
 * top row and groups end at `top_pt`, the tool column at `left_pt`, the right-hand controls
 * start at `right_x_pt` (0: none over the view). */
void frame_set_chrome(float top_pt, float left_pt, float right_x_pt);

/** Where the dock goes, from the native controls (UIKit points from the window's top left): its
 * top just under the floating groups, its right edge just left of the right column. */
void frame_set_dock_bounds(float top_pt, float right_pt);
/** The drawer: one more of the workspace's editors (the Timeline first, or the user's pick)
 * floating along the bottom of the main editor; closed by default. Detents: 0 small, 1 medium,
 * 2 large. */
/** -=S=- (editors, 12-15: "Fix them first") In Touch nothing opens one of Blender's temporary
 * windows for these: Touch's own Preferences sheet at Blender's active section (the sheet the
 * gear opens; at a section Touch has no rows for, as the gear opens it), and the Reports list
 * (what Blender's Info log window is for). False when Touch can't show it (not the Touch style),
 * or the sheet itself asked for Blender's window: Blender's own window then. */
bool touch_preferences_show();
bool touch_reports_show();
/** -=S=- (usd, 12-25; the user's rule that nothing in Touch looks like Blender) Adjust Last
 * Operation (F9, the Edit menu; `screen.redo_last`): the settings Touch's own capsule for it
 * opens. False outside Touch: Blender's popup. `r_why_not`: set when Touch shows no capsule for
 * it now, the reason to report; nothing opens then. */
bool touch_redo_show(bContext *C, const char **r_why_not);
/** -=S=- (editors, 12-15) In Touch: the drawer shows the editor of `ui_type` (Blender's
 * `area.ui_type`: "DRIVERS"), opened; its area, or null when Touch can't (Blender's window then). */
ScrArea *touch_drawer_editor_show(bContext *C, const char *ui_type);
/** -=S=- (editors, 12-22, the user's rule 17) The Drawer icon: the drawer opens, always. With an
 * editor for it in the workspace (or the asset shelf picked for it), as #frame_drawer_set; in a
 * workspace with none (Modeling, Sculpting) its area is made as "Show in the Drawer" makes one
 * (Blender's split of the main editor along its foot, a quarter of it), showing the editor last
 * shown in a drawer this session, else the Timeline. The area is the screen's own, so a file saved
 * after keeps it. Returns the drawer's area (null: the asset shelf, or not Touch). */
ScrArea *touch_drawer_open(bContext *C);
/** -=S=- (editors, 12-15, the user's decision of that day) Left out of Touch for 1.05: Close Area,
 * Horizontal and Vertical Split, Duplicate Area into New Window, New Window, New Main Window and
 * Manage Unused Data. Touch lays out its own areas (a main editor and the drawer), so a closed
 * or split area left a person no way back by touch, and the windows are Blender-drawn. True in
 * Touch: the operator's poll then fails with "Not available in Touch" (a shortcut, a script and
 * an add-on end there); Blender's menu scripts leave the rows out. False in Desktop style, and
 * for Touch's own split, which makes the drawer (#touch_left_out_own). The poll sets the message
 * itself (#touch_left_out_message), from Blender's side of the door. */
bool touch_left_out_now();
inline constexpr const char *touch_left_out_message = "Not available in Touch";
/** The same for a menu built in C: whether the rows of the operator `idname` (one of the six
 * behind those rows) are left out now. No poll message. */
bool touch_left_out_operator(const char *idname);
/** Touch's own use of one of those operators, around the call (nests). */
void touch_left_out_own(bool begin);
/** The test bench's set-up (an area split by script to have a second editor): on until turned
 * off (`sharit_dev_bench.mm`). */
void touch_left_out_bench(bool allow);
bool frame_drawer_open();
void frame_drawer_set(bool open);
int frame_drawer_detent();
void frame_drawer_detent_set(int detent);
/** Open but folded down to its handle: its editor is off screen and everything that made room
 * for it is back. Opening the drawer unfolds it. */
bool frame_drawer_collapsed();
void frame_drawer_collapsed_set(bool collapsed);
/** The drawer's height as dragged (UIKit points; 0: its detent's), kept between a minimum and
 * two thirds of the room under the native rows. The getter gives the height in use while the drawer shows, else 0. */
float frame_drawer_height_pt();
void frame_drawer_height_set(float height_pt);
/** The drawer on the left edge (UV Editing, Texture Paint: where Blender has the workspace's
 * second editor beside the main one): its right edge from the window's left while it shows
 * (UIKit points; 0: no drawer there, and then #frame_drawer_top_pt and #frame_drawer_height_pt
 * tell of the one along the bottom; with a side drawer those two are 0). Its width as dragged
 * (0: half the window), kept between 320 pt and two thirds of the window. Where it starts under
 * the native rows at the window's top (points from the top; 0: under the floating groups). */
float frame_drawer_side_pt();
/** Its top edge from the window's top while it shows (points). */
float frame_drawer_side_top_pt();
void frame_drawer_width_set(float width_pt);
void frame_set_drawer_side_top(float top_pt);
/** Touch shows no status bar (Blender's own area is off screen, its row the main editor's and
 * the drawer's); false with the development switch `touch_statusbar_on_` and outside Touch. */
bool frame_status_bar_hidden();
/** How far the drawer's top edge is above the window's bottom while it shows (UIKit points; 0:
 * closed or collapsed), and where its bottom edge is (the status bar's top). */
float frame_drawer_top_pt();
float frame_drawer_base_pt();
/** Where the drawer's divider is (UIKit points from the window's bottom): its top edge, or the
 * top of the asset shelf's rows when the slot shows the shelf (its tab bar above them); and the
 * height under which a drag on it hides it (70 pt; half a row for the shelf). */
float frame_drawer_divider_pt();
float frame_drawer_hide_pt();

/* The drawer's slot can show the main 3D view's asset shelf instead of an editor (where the
 * timeline is): the same place, width and divider; its height in the shelf's own rows. */

/** The slot's choice: the asset shelf (where the mode has one; else the slot's editor). */
bool frame_drawer_shelf();
void frame_drawer_shelf_set(bool shelf);
/** `wm_draw`: an area the frame draws with rounded corners ("no sharp corners"):
 * the dock's editors, the drawer's editor, another editor as the main one. Its
 * corners' radii in window pixels, counter-clockwise from the top right (0: square: the drawer's
 * bottom ones, on the status bar). */
bool frame_area_rounded(const ScrArea *area);
void frame_area_corner_radii(const ScrArea *area, float r_radii[4]);

/** The shelf in the slot (SHARiT's own view; Blender's shelf region stays hidden): shown; its
 * height and one row's, in points. */
bool frame_shelf_shown();
float frame_shelf_height_pt();
float frame_shelf_row_pt();
/** From the native shelf view: its bar's height (catalogs, search), one row of tiles and the
 * padding under the last row (points); the slot is sized from them and the shelf's row count. */
void frame_shelf_metrics_set(float bar_pt, float row_pt, float pad_pt);
/** The workspace on screen: the drawer's open, collapsed and height state is kept per workspace
 * for the session. */
void frame_drawer_workspace(const char *name);
/** The drawer's editor on `screen` (shown or not), with its run-time rectangle while open. */
ScrArea *frame_drawer_area(const bScreen *screen, rcti *r_rect);
/** (editors, 12-07: decision 40) The editors whose sidebar and tool region show natively from
 * the drawer's bar (a popover of their described panels): in the drawer their own regions are
 * hidden. The Movie Clip editor. */
bool frame_drawer_sidebar_native(int spacetype);
/** -=S=- (interface, 12-16, with the master's word: the user's rule of 12-14) The editors whose
 * sidebar the drawer's bar shows natively as the layout reader reads it (every category, the
 * panels read whole; `area_sidebar_set_if_any`): in the drawer, in Touch, Blender's own sidebar
 * region is hidden. The NLA, the Graph Editor and Drivers (the node editors, the Video Sequencer
 * and the Text Editor follow). Their tool regions are not under this rule. */
bool frame_drawer_sidebar_read(int spacetype);
/** Picks the drawer's editor, or the editor that fills the window (null: back to the largest
 * 3D view). Kept until the workspace changes; nothing is saved. -=S=- (interface, 12-24, rule 37)
 * But the drawer's: the pick is the tab showing (one of the tabs, or in the showing one's place),
 * and the tabs are saved (#frame_drawer_tabs); null forgets them. */
void frame_drawer_area_set(const ScrArea *area);
void frame_main_area_set(const ScrArea *area);
/** -=S=- (usd, 12-24) Before Touch splits an editor off the main one: marks the workspace's own
 * main editor on the screen (in the file), so that it stays the main one however small it gets. */
void frame_main_area_keep(bScreen *screen);
/** Whether `screen` has an editor the user put full screen. */
bool frame_main_area_picked(const bScreen *screen);
/** -=S=- (interface, 12-24, the user's rule 37) The drawer's tabs: the workspace's own
 * editors for it (Layout's one, Shading's three) until the person adds one with the bar's "+" or
 * closes one; never by themselves, and never the editor of a dock's pane. Changed, they are kept
 * with the workspace's screen (a mark of its own on it, by the editors' places), so in the file.
 * Returns how many (0: no editor for a drawer), in the bar's order. */
constexpr int DRAWER_TABS_MAX = 3;
int frame_drawer_tabs(const bScreen *screen, ScrArea *r_tabs[DRAWER_TABS_MAX]);
/** -=S=- (editors, 12-24, A78) Before the type of `area` changes (Shift and a function key over
 * the drawer, a script) or its Sequencer's view (A83: Ctrl Tab, the View menu, a script): if it is
 * the drawer's, the tabs as they stand are kept, so that no other goes because it reads the same,
 * nor comes. */
void frame_drawer_tabs_keep(const ScrArea *area);
/** `area` as one more tab, the last, showing. */
void frame_drawer_tab_add(bScreen *screen, ScrArea *area);
/** Closes the tab showing, of several; the one before it shows. Its editor stays, hidden. */
void frame_drawer_tab_close(bScreen *screen);
/** The editor of a tab closed, for the next "+" (null: none): no editor is made then. */
ScrArea *frame_drawer_tab_spare(const bScreen *screen);

/** The workspace's editors that are neither the main one nor in the dock: the drawer shows one
 * of them, and any can be put full screen. Returns how many were written to `r_areas`. */
int frame_other_areas(const bScreen *screen, ScrArea **r_areas, int areas_num);
/** The other editors that can go in the drawer (every one but a 3D view). */
int frame_drawer_areas(const bScreen *screen, ScrArea **r_areas, int areas_num);
/** Development: the open dock's bottom is the status bar's top + 10 pt with no drawer on screen,
 * the drawer's top + 10 pt with one. */
bool frame_dock_bottom_check(char *r_text, int text_size);
/** Room kept free above the dock's Properties for the native strip of scene tabs (0: none). */
void frame_set_dock_properties_top(float top_pt);
/** The drawer's native bar (its editor's name, the editor's native header where it has one,
 * Fill Screen) is `height_pt` tall (0: none): the drawer's area starts that much lower. With
 * `native_header` (the Timeline's) Blender's header of that area takes no room; without, it
 * stays under the bar. */
void frame_set_drawer_header(float height_pt, bool native_header);
/** The native bar of an editor the user put full screen (its name, Exit Full Screen) is
 * `height_pt` tall (0: none): that editor starts that much lower. Not for a 3D view, which
 * stays the whole window under its floating row. */
void frame_set_main_bar(float height_pt);
/** What the main 3D view keeps of the window's height above a bottom drawer (points from the
 * window's top; 0: nothing asked): the layout's tool column needs it for one whole tool and the
 * cue of the next over Undo, Redo and the puck's place. The drawer's tallest is two thirds of
 * the room or what this leaves, whichever is less, and never under half of the room. */
void frame_set_main_view_floor(float height_pt);
/** Fill Screen (Blender's Ctrl Space). True: the open drawer's editor fills the screen and the
 * drawer closes. False: back; after Fill Screen everything is as it was (the main editor, the
 * drawer's editor, its size, open); for an editor put full screen from the Editors list, the
 * workspace's own main editor again. */
void frame_drawer_fill_set(const bScreen *screen, bool fill);
/** The drawer's editor fills the screen now (#frame_drawer_fill_set). */
bool frame_drawer_filled();
/** The drawer's whole rectangle in the window's pixels, its header bar's room included (false:
 * the drawer is closed). */
bool frame_drawer_rect(rcti *r_rect);

/** The dock's editors float over the 3D view (it stays the whole window): `area` is one of them,
 * shown now (drawn after the view, over it). */
bool frame_area_floats(const ScrArea *area);
/** The glass dock: `region` is shown with SHARiT's native views now (told by their hosts), so
 * Blender leaves the 3D view visible under it for the host's own glass. False while the native
 * views are hidden (stepped aside for one of Blender's popups). */
bool frame_region_native(const ARegion *region);
void frame_region_native_set(const ARegion *region, bool native);
/** Development: how many regions are registered as native, and how many of those no longer
 * exist (none, one tick after they went). */
void frame_native_regions_count(int *r_regions, int *r_gone);
/** -=S=- (editors, 12-22, the user's rule 19, for usd's browser) `region` (an editor's WINDOW
 * region) shows one of the system's own views over all of it now (the File Browser's: iPadOS's
 * document browser): every other region of its area is hidden, the WINDOW region has the whole
 * editor, and the bar over it shows none of the editor's header groups (the drawer's: its name or
 * tabs, full screen; the main editor's: Exit Full Screen). Off: as before. Kept by the editor's
 * key (its screen, type and place among them) until set off: a new file's screens, or the editor
 * become another type, are not covered. */
void frame_region_system_view_set(const ARegion *region, bool on);
/** Whether `area`'s WINDOW region shows a system view now (#frame_region_system_view_set). */
bool frame_area_system_view(const ScrArea *area);
void frame_native_hidden_set(bool hidden);
/** `area` (the main window's 3D view) is under a shown dock editor at `xy` (window pixels): the
 * event there is the dock's, not this area's. */
bool frame_area_covered(const ScrArea *area, const int xy[2]);

/** `region_visible_rect_calc` (window pixels): the main 3D view's visible rectangle keeps inside
 * the native chrome, so Blender's navigation gizmo, its buttons and the view text draw in the
 * free area, never under a native control. */
void frame_visible_rect(const ARegion *region, rcti *rect);

/** The dock's area of `spacetype` (SPACE_OUTLINER, SPACE_PROPERTIES) on the main window while
 * the dock is open: its run-time rectangle (window pixels). */
ScrArea *frame_dock_area(int spacetype, rcti *r_rect);

/** `ED_screen_draw_edges`: fills the window outside every shown editor (beside the narrowed 3D
 * view, around the dock) with the editors' border color, so nothing drawn there before (the
 * wider 3D view's gizmo) stays on screen. */
void frame_draw_gaps(wmWindow *win);

/** Registers the frame's callbacks with Blender's kernel (`BKE_screen_area_frame_hidden_cb`),
 * once at start. */
void frame_register();

/** Touch: Blender's file selector for `op` (#WM_event_add_fileselect) as the system's document
 * picker instead of the File Browser; true when it is shown natively. Its answer comes back for
 * the operator as Blender's own #EVT_FILESELECT_EXEC (the operator's `filepath`, `directory` and
 * `files` set first) or #EVT_FILESELECT_CANCEL. In every interface style (-=S=- usd, 12-14). False
 * (Blender's File Browser) in the background, for a selector the picker can't stand in for, and
 * with the development switch `touch_files_off_`. */
bool fileselect_native(bContext *C, wmOperator *op);
/** True, once, for an operator whose selector was shown natively: it opened no File Browser for
 * Blender to leave when the operator runs or is cancelled. */
bool fileselect_native_take(const wmOperator *op);
/** -=S=- (editors, 12-09): `SHARIT_OT_import_any`, the top row's one Import (`sharit_files.mm`). */
void files_operatortypes();
/** Before Blender reads `filepath` (#WM_file_read): a file outside the app's folders that the
 * user picked before (it has or had a bookmark, or is in Recent Files) and that can't be read
 * now, where the native file selector is on: asked natively ("... can't be opened": Choose File
 * opens the system's picker at the file's folder for Open; Cancel leaves the work as it is), and
 * true: the read ends there, with no report. False for every other path: Blender reads, and
 * reports what it finds. Not twice in a row: a file chosen from that picker that can't be read
 * either gets Blender's report. */
bool file_unreadable_ask(bContext *C, const char *filepath);
/** -=S=- (usd, 12-15, issue 6) `RENDER_OT_save_to_photos`, the Render menu's Save to Photos
 * (`sharit_photos_save.mm`): registered with Blender's render operators. */
void render_operatortypes();
/** A render was started from a button (`screen_render_invoke`), as an animation or not: what
 * Save to Photos saves. */
void render_started_note(bool animation);
/** -=S=- (usd, 12-16) The wait while a render on the GPU runs (EEVEE, Workbench: such a render
 * holds Blender's draw lock for the whole of a frame, so the window can't be drawn meanwhile).
 * Called where the render job is about to be started (`screen_render_invoke`), before its thread
 * exists: the card is with the system's render server by then. "Rendering", or for an animation
 * "Rendering frame 3 of 10"; it comes down when the render job has ended, however it ended.
 * Nothing for an engine that renders on the CPU (Cycles: it has its progress and its stop). */
void render_wait_begin(
    bContext *C, const Scene *scene, bool animation, int frame_start, int frame_end);
/** Where the render job ends (`render_endjob`), with the render's own reports (the operator's;
 * they reach the window's only after it): whether it ended with an error, so that VoiceOver is
 * not told "Render finished" after a render that failed. */
void render_wait_ended(const ReportList *reports);
/** -=S=- (usd, 12-15, issue 39) The wait for an importer run at once, with no file selector (a
 * document handed over by another app, `wm_sharit_open_document.cc`): `line` is what it says
 * ("Importing “name”"), `done` what VoiceOver hears after. It goes on the next main-loop turn. */
void work_wait_begin_now(bContext *C, const char *line, const char *done);
/** -=S=- (usd, 12-22): a document iPadOS hands the app (`wm_sharit_open_document.cc`) whose
 * importer has options: its Import sheet, as the top row's Import shows it. False: not taken
 * (no importer with options, or not Touch's frame). */
bool open_document_import_sheet(bContext *C, wmWindow *win, const char *path);
/** -=S=- (usd, 12-16) A path as a label shows it (the Sequencer's strip text): a file inside the
 * app's own Documents folder is shown from the folder inside it on ("Photos/IMG_0042.mov"), not
 * with the container's long path before it, which says nothing and pushes the name out of the
 * strip. Any other path (a relative one, a provider's, a drive's) is left as it is. The path a
 * strip stores is not touched. */
void path_label_shorten(char *path, size_t path_maxncpy);
/** After a file's data was read (#WM_ios_native_ui_file_loaded): the Brushes popover's shelf
 * opens on All with no search, as the file's own shelves do. */
void asset_shelf_file_loaded();

/** `wm_drags_draw` (SHARiT: Touch's drag feedback, `sharit_drag_feedback.mm`): true when a native
 * view shows the drag's picture, name and drop tip, so Blender draws neither its droptip nor its
 * default feedback for it; false (Blender's own) outside Touch's frame, outside the main window,
 * for a dropbox's own droptip other than the item name, or with `touch_drag_feedback_off_`. */
bool drag_feedback(bContext *C, wmWindow *win, wmDrag *drag, const int xy[2]);
/** Development (checks): what the native drag feedback shows ("drag feedback shown: picture ...,
 * name '...', tip '...'"), or "no drag feedback"; a Blender drag started ("id": the active object;
 * "paths": two file paths), Blender's cursor moved without a press, all drags cancelled. */
std::string dev_drag_feedback_state();
bool dev_drag_start(bContext *C, const char *kind);
bool dev_drag_move(float x_px, float y_px);
bool dev_drag_cancel(bContext *C);

/** (editors, 12-06) Touch's Quick Menu (Quick Favorites), opened as the puck's key opens it:
 * native, from the puck while it shows. False when Touch's layout isn't there (another style):
 * the caller opens Blender's own then. A game controller's left button calls it. */
bool touch_quick_menu_open();
/** (editors, 12-07) The mode's pie, as the puck's Quick Menu key held opens it: where the puck
 * is (the view's middle when it's hidden). False outside Touch. A game controller's held left
 * button calls it; #touch_quick_pie_point then points in it as the finger would. */
bool touch_quick_pie_open();
/** (editors, 12-07) The controller's state as Blender reads it, each turn: the puck's keys and its
 * on-screen controller (stick, L1, L2) light up what it holds while they show (D-pad up / right /
 * down / left: Shift / Ctrl / Alt / Quick Menu; L1; L2 past half way; the left stick moves the
 * on-screen thumb, its click lights it). `connected` false: nothing lit. */
void touch_pad_mirror(bool connected, uint32_t buttons, float left_x, float left_y,
                      float left_trigger);
/** (editors, 12-10) Each turn: a transform that takes axis locks is running (`running`), so
 * Touch's on-screen stick shows as the axis puck (up Z, right Y, down X, left Snap); `axis` the
 * one axis locked (0..2, -1 none), `axes` the locked axes' bits, `orientation` the lock's
 * orientation's name, `snap_invert` Snap held, `snap_active` snapping on now, `is_2d` no Z,
 * `colors` the theme's X, Y and Z axis colors. Not running: the stick again. */
void touch_transform_mirror(bool running,
                            int axis,
                            int axes,
                            const char *orientation,
                            bool snap_invert,
                            bool snap_active,
                            bool is_2d,
                            const float colors[3][3]);
/** The pie opened by #touch_quick_pie_open, pointed at from its middle by a stick (`x`, `y` in
 * -1..1, up positive) as a finger dragging from it; `ended`: let go there (the entry pointed at
 * runs; at the middle, none). */
void touch_quick_pie_point(float x, float y, bool ended);
/** The pie opened by #touch_quick_pie_open closed with nothing picked (the stick let go at its
 * middle). */
void touch_quick_pie_cancel(bContext *C);

/** -=S=- (usd, 12-25, rule 50) Show Input (`sharit_show_input.mm`): on or off as the preferences
 * say; called each turn of the event loop. */
void show_input_sync();
bool show_input_on();

}  // namespace blender::ed::sharit
