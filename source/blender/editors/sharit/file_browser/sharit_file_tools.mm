/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * SHARiT's native File and Asset Browser sidebar (A9c-1): the tool region on the shared canvas
 * host, its panels (built and drawn by Blender underneath) shown as a native list.
 * - Browsing files: Blender's places as its panels show them (Volumes, System, Bookmarks, Recent,
 *   each when its panel's poll holds), read through RNA (the space's `system_folders`,
 *   `system_bookmarks`, `bookmarks`, `recent_folders`). A tap sets the list's active index
 *   through RNA, whose update opens the place, as Blender's list does. Bookmarks: Add and Remove,
 *   and on a long press Move Up, Down, to the Top or Bottom and Cleanup; Recent: Clear; all
 *   Blender's operators.
 * - Browsing assets: the catalog tree, read from the tree view Blender just built in the region
 *   (label, depth, active, collapsed); a tap is the item's own activation, the disclosure its
 *   collapse.
 * The region is native while the list is up: touches reach only the list.
 * Development switch `sharit_files_` (with the main region's), `sharit_files_log_` for checks.
 */

#import <UIKit/UIKit.h>

#include <array>
#include <optional>
#include <functional>
#include <memory>
#include <string>
#include <vector>

#include "MEM_guardedalloc.h"

#include "AS_asset_catalog.hh" /* -=S=- (interface, 12-24, rule 41) */
#include "AS_asset_library.hh" /* -=S=- (interface, 12-24, rule 41) */

#include "BKE_context.hh"
#include "BKE_global.hh" /* -=S=- (interface, 12-24, rule 41) */
#include "BKE_screen.hh"

#include "BLI_listbase_iterator.hh"

#include "BLT_translation.hh"

#include "DNA_screen_types.h"
#include "DNA_space_types.h"
#include "DNA_userdef_types.h"

#include "ED_fileselect.hh" /* -=S=- (interface, 12-24) */
#include "ED_screen.hh"
#include "ED_sharit_file_browser.hh"
#include "ED_sharit_frame.hh"

#include "GPU_framebuffer.hh"

#include "RNA_access.hh"
#include "RNA_enum_types.hh"
#include "RNA_prototypes.hh"

#include "UI_interface.hh"
#include "UI_resources.hh"
#include "UI_tree_view.hh"

#include "WM_api.hh"

#include "interface_intern.hh"

#include "BLI_sharit_dev_switch.hh"
#include "../sharit_editor_canvas.hh"
#include "../sharit_internal.hh" /* next_turn, documents_dir. */
#include "../node/sharit_node_intern.hh" /* find_region. */
#include "../sharit_panel_bind.hh" /* -=S=- (interface, 12-24) set_enum_identifier. */

#import "SKItems.h"
#import "SKMisc.h" /* -=S=- (sculpt, 12-24) SKScrollCue. */
#import "SKPullDown.h" /* -=S=- (interface, 12-24, rule 41) */


using namespace blender;
using namespace blender::ed::sharit;

namespace blender::ed::sharit {

/** One row of the sidebar: a place (of one of Blender's lists) or a catalog. */
struct ToolsRow {
  std::string label, detail, icon;
  /* A place: its list's RNA name and index. A catalog: its label path and section. */
  std::string list;
  int index = 0;
  std::vector<std::string> path;
  int depth = 0;
  bool active = false, valid = true, collapsible = false, collapsed = false;
  /* -=S=- (usd, 12-23, rule 33d) A catalog's colour, or Unassigned's; none: no dot. */
  std::optional<std::array<float, 3>> color;
};

/** -=S=- (interface, 12-24, rule 41) An asset library, as Blender's selector lists it. */
struct ToolsLibrary {
  std::string identifier, name, icon;
  bool chosen = false;
};

struct ToolsSection {
  std::string title;
  std::string list; /* "" for catalogs. */
  std::vector<ToolsRow> rows;
};

struct ToolsShared {
  __strong UITableView *table = nil;
  __strong id delegate = nil;
  const ARegion *region = nullptr;
  std::vector<ToolsSection> sections;
  /* -=S=- (interface, 12-24, rule 41) The row above the catalogs, and what it offers. */
  std::vector<ToolsLibrary> libraries;
  __strong SKPullDownButton *library = nil;
  bool assets = false;
  uint64_t stamp = 0;
  bool has_stamp = false;
  __strong UIColor *back = nil, *text = nil, *sel_back = nil;
  /* -=S=- (usd, 12-24, rule 24b, A74) The catalog whose arrow was tapped, until its rows are in,
   * and the room left under the list to keep its place. */
  std::vector<std::string> toggled;
  CGFloat room = 0.0;
};

namespace {

NSString *ns(const std::string &s)
{
  return @(s.c_str()) ?: @"";
}

UIColor *theme_color(const int id)
{
  uchar rgb[3];
  ui::theme::get_color_3ubv(id, rgb);
  return [UIColor colorWithRed:rgb[0] / 255.0 green:rgb[1] / 255.0 blue:rgb[2] / 255.0 alpha:1.0];
}

std::string icon_name(const int icon)
{
  const char *name = nullptr;
  if (icon != ICON_NONE && RNA_enum_identifier(rna_enum_icon_items, icon, &name) && name) {
    return name;
  }
  return "";
}

void in_region(const ARegion *region_ptr, std::function<void(bContext &, ScrArea &, ARegion &)> fn)
{
  next_turn([region_ptr, fn](bContext *C) {
    wmWindow *win = nullptr;
    ScrArea *area = nullptr;
    if (!node::find_region(region_ptr, &win, &area) || area->spacetype != SPACE_FILE) {
      return;
    }
    wmWindow *prev_win = CTX_wm_window(C);
    ScrArea *prev_area = CTX_wm_area(C);
    ARegion *prev_region = CTX_wm_region(C);
    ARegion *region = const_cast<ARegion *>(region_ptr);
    CTX_wm_window_set(C, win);
    CTX_wm_area_set(C, area);
    CTX_wm_region_set(C, region);
    fn(*C, *area, *region);
    ED_area_tag_redraw(area);
    CTX_wm_window_set(C, prev_win);
    CTX_wm_area_set(C, prev_area);
    CTX_wm_region_set(C, prev_region);
  });
}

PointerRNA space_ptr(const bContext &C, SpaceFile &sfile)
{
  return RNA_pointer_create_discrete(&CTX_wm_screen(&C)->id, RNA_SpaceFileBrowser, &sfile);
}

/** One of Blender's place lists, as its panel lists it (FILEBROWSER_UL_dir: the name, the icon). */
void read_places(const bContext &C, SpaceFile &sfile, const char *list, const char *title, std::vector<ToolsSection> &r)
{
  PointerRNA sp = space_ptr(C, sfile);
  PropertyRNA *prop = RNA_struct_find_property(&sp, list);
  if (prop == nullptr) {
    return;
  }
  const int active = RNA_int_get(&sp, (std::string(list) + "_active").c_str());
  ToolsSection section;
  section.title = title;
  section.list = list;
  int i = 0;
  RNA_PROP_BEGIN (&sp, item, prop) {
    ToolsRow row;
    row.list = list;
    row.index = i;
    row.label = RNA_string_get(&item, "name");
    row.detail = RNA_string_get(&item, "path");
    row.icon = icon_name(RNA_int_get(&item, "icon"));
    if (RNA_struct_find_property(&item, "is_valid")) {
      row.valid = RNA_boolean_get(&item, "is_valid");
    }
    row.active = i == active;
    section.rows.push_back(std::move(row));
    i++;
  }
  RNA_PROP_END;
  /* As the panels: Volumes and System only with entries; Bookmarks always (its Add). */
  if (!section.rows.empty() || STREQ(list, "bookmarks")) {
    r.push_back(std::move(section));
  }
}

/** -=S=- (interface, 12-24, rule 41) The asset libraries (All Libraries, Current File, Essentials
 * and the person's own), as Blender's selector lists them: it lies under this list. */
std::vector<ToolsLibrary> read_libraries(const bContext &C, SpaceFile &sfile)
{
  std::vector<ToolsLibrary> r;
  FileAssetSelectParams *params = ED_fileselect_get_asset_params(&sfile);
  if (params == nullptr) {
    return r;
  }
  PointerRNA ptr = RNA_pointer_create_discrete(
      &CTX_wm_screen(&C)->id, RNA_FileAssetSelectParams, params);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "asset_library_reference");
  const EnumPropertyItem *items = nullptr;
  int count = 0;
  bool free = false;
  RNA_property_enum_items(const_cast<bContext *>(&C), &ptr, prop, &items, &count, &free);
  const int current = RNA_property_enum_get(&ptr, prop);
  for (int i = 0; i < count; i++) {
    if (items[i].identifier == nullptr || items[i].identifier[0] == '\0') {
      continue; /* (A separator or a heading.) */
    }
    ToolsLibrary library;
    library.identifier = items[i].identifier;
    library.name = items[i].name ? items[i].name : items[i].identifier;
    library.icon = icon_name(items[i].icon);
    library.chosen = items[i].value == current;
    r.push_back(std::move(library));
  }
  if (free) {
    MEM_delete(const_cast<EnumPropertyItem *>(items));
  }
  return r;
}

/** The catalog tree (the region's tree view items in Blender's order), as A8's data set list. */
void read_catalogs(ARegion &region, std::vector<ToolsSection> &r)
{
  ToolsSection section;
  section.title = "";
  const ui::AbstractTreeView *last_view = nullptr;
  for (ui::Block &block : region.runtime->uiblocks) {
    const int64_t n = block.buttons_ptrs.size();
    for (int64_t i = 0; i < n; i++) {
      ui::Button &but = *block.buttons_ptrs[i];
      if (but.type != ui::ButtonType::ViewItem) {
        continue;
      }
      auto *item = dynamic_cast<ui::AbstractTreeViewItem *>(static_cast<ui::ButtonViewItem &>(but).view_item);
      if (item == nullptr) {
        continue;
      }
      if (&item->get_tree_view() != last_view) {
        last_view = &item->get_tree_view();
        if (section.title.empty()) {
          section.title = last_view->get_context_menu_title();
        }
      }
      ToolsRow row;
      row.label = item->label();
      for (int64_t j = i + 1; j < n; j++) {
        const ui::Button &next = *block.buttons_ptrs[j];
        if (next.type == ui::ButtonType::ViewItem) {
          break;
        }
        if (next.icon != ICON_NONE) {
          row.icon = icon_name(next.icon);
          break;
        }
      }
      row.depth = item->count_parents();
      row.active = item->is_active();
      row.collapsible = item->is_collapsible() && item->get_child() != nullptr;
      row.collapsed = row.collapsible && item->is_collapsed();
      for (ui::AbstractTreeViewItem *p = item; p != nullptr; p = p->get_parent()) {
        row.path.insert(row.path.begin(), std::string(p->label()));
      }
      section.rows.push_back(std::move(row));
    }
  }
  if (section.title.empty()) {
    section.title = "Catalogs";
  }
  r.push_back(std::move(section));
}

ui::AbstractTreeViewItem *find_catalog(ARegion &region, const std::vector<std::string> &path)
{
  for (ui::Block &block : region.runtime->uiblocks) {
    for (const std::unique_ptr<ui::Button> &but : block.buttons_ptrs) {
      if (but->type != ui::ButtonType::ViewItem) {
        continue;
      }
      auto *item = dynamic_cast<ui::AbstractTreeViewItem *>(static_cast<ui::ButtonViewItem *>(but.get())->view_item);
      if (item == nullptr) {
        continue;
      }
      std::vector<std::string> p;
      for (ui::AbstractTreeViewItem *q = item; q != nullptr; q = q->get_parent()) {
        p.insert(p.begin(), std::string(q->label()));
      }
      if (p == path) {
        return item;
      }
    }
  }
  return nullptr;
}

uint64_t sections_stamp(const std::vector<ToolsSection> &sections,
                        const std::vector<ToolsLibrary> &libraries,
                        const bool assets)
{
  uint64_t h = 1469598103934665603ull ^ uint64_t(assets);
  auto mix = [&](const std::string &s) {
    for (const char c : s) {
      h = (h ^ uint8_t(c)) * 1099511628211ull;
    }
    h = (h ^ 0xff) * 1099511628211ull;
  };
  for (const ToolsLibrary &l : libraries) { /* -=S=- (interface, 12-24, rule 41) */
    mix(l.identifier);
    mix(l.name);
    mix(l.chosen ? "chosen" : "");
  }
  for (const ToolsSection &s : sections) {
    mix(s.title);
    for (const ToolsRow &r : s.rows) {
      mix(r.label);
      mix(r.detail);
      mix(r.icon);
      h = (h ^ uint64_t(r.depth | (r.active << 8) | (r.valid << 9) | (r.collapsed << 10))) * 1099511628211ull;
      if (r.color) { /* (usd, 12-23: Catalog Colors turned on or off.) */
        for (const float v : *r.color) {
          h = (h ^ uint64_t(v * 255.0f + 1.0f)) * 1099511628211ull;
        }
      }
    }
  }
  return h;
}

void tools_dev_requests(const std::shared_ptr<ToolsShared> &shared);

/** -=S=- (usd, 12-24, A74) The row of the catalog at `path`, nil when there is none. */
NSIndexPath *catalog_row(const std::vector<ToolsSection> &sections,
                         const std::vector<std::string> &path)
{
  for (size_t s = 0; s < sections.size() && !path.empty(); s++) {
    for (size_t r = 0; r < sections[s].rows.size(); r++) {
      if (sections[s].rows[r].path == path) {
        return [NSIndexPath indexPathForRow:NSInteger(r) inSection:NSInteger(s)];
      }
    }
  }
  return nil;
}

/** The empty room under the list that its place needs at `offset`, for it to stay there. */
CGFloat room_needed(const ToolsShared &shared, const CGFloat offset)
{
  UITableView *table = shared.table;
  const CGFloat inset = table.adjustedContentInset.bottom - shared.room;
  return MAX(offset + table.bounds.size.height - inset - table.contentSize.height, 0.0);
}

void room_set(ToolsShared &shared, const CGFloat room)
{
  if (room == shared.room) {
    return;
  }
  UIEdgeInsets in = shared.table.contentInset;
  in.bottom += room - shared.room;
  shared.room = room;
  shared.table.contentInset = in;
}

/**
 * -=S=- (usd, 12-24, A74; the pane's list had it, editors' rule 24b) The new rows shown with the
 * list's place kept. A catalog opened or closed by its arrow stays where it is on screen, and what
 * is under it moves. Opened so low that no child would show, the list goes up by its first two.
 * Closed near the end, the list is shorter than its place needs: empty room stays under it, given
 * back as it is scrolled (#scrollViewDidScroll:).
 */
void rows_show(ToolsShared &shared, std::vector<ToolsSection> &&sections)
{
  UITableView *table = shared.table;
  NSIndexPath *was = table.window ? catalog_row(shared.sections, shared.toggled) : nil;
  NSIndexPath *now = catalog_row(sections, shared.toggled);
  auto row_at = [](const std::vector<ToolsSection> &all, NSIndexPath *ip) -> const ToolsRow & {
    return all[size_t(ip.section)].rows[size_t(ip.row)];
  };
  const bool turned = was && now &&
                      row_at(shared.sections, was).collapsed != row_at(sections, now).collapsed;
  const CGFloat offset = table.contentOffset.y;
  const CGFloat place = turned ? CGRectGetMinY([table rectForRowAtIndexPath:was]) - offset : 0.0;
  shared.sections = std::move(sections);
  [table reloadData];
  if (!turned) {
    if (shared.room > 0.0) {
      [table layoutIfNeeded];
      room_set(shared, MIN(shared.room, room_needed(shared, table.contentOffset.y)));
    }
    return;
  }
  shared.toggled.clear();
  [table layoutIfNeeded]; /* (The rows' places are the new ones from here.) */
  const CGRect row = [table rectForRowAtIndexPath:now];
  const CGFloat held = MAX(CGRectGetMinY(row) - place, -table.adjustedContentInset.top);
  room_set(shared, room_needed(shared, held));
  if (table.contentOffset.y != held) {
    [table setContentOffset:CGPointMake(table.contentOffset.x, held) animated:NO];
  }
  const ToolsRow &opened = row_at(shared.sections, now);
  const CGFloat step = row.size.height;
  const CGFloat under = held + table.bounds.size.height - CGRectGetMaxY(row);
  if (opened.collapsed || under >= step || table.tracking || table.decelerating) {
    return;
  }
  const std::vector<ToolsRow> &rows = shared.sections[size_t(now.section)].rows;
  int children = 0;
  for (size_t i = size_t(now.row) + 1; i < rows.size() && rows[i].depth > opened.depth; i++) {
    children++;
  }
  const CGFloat up = MIN(step * MIN(children, 2) - under, step * 2.0);
  if (up > 0.0) {
    [table setContentOffset:CGPointMake(table.contentOffset.x, held + up) animated:YES];
  }
}

}  // namespace
}  // namespace blender::ed::sharit

using blender::ed::sharit::ToolsRow;
using blender::ed::sharit::ToolsSection;

@interface SHFileTools : NSObject <UITableViewDataSource, UITableViewDelegate> {
 @public
  std::shared_ptr<blender::ed::sharit::ToolsShared> shared;
}
- (void)tapSection:(NSInteger)section row:(NSInteger)row;
- (void)toggleSection:(NSInteger)section row:(NSInteger)row;
- (void)runOp:(const char *)idname direction:(const char *)direction;
@end

@implementation SHFileTools

- (NSInteger)numberOfSectionsInTableView:(UITableView *)tableView
{
  return NSInteger(shared->sections.size());
}

- (NSInteger)tableView:(UITableView *)tableView numberOfRowsInSection:(NSInteger)section
{
  return NSInteger(shared->sections[size_t(section)].rows.size());
}

- (NSString *)tableView:(UITableView *)tableView titleForHeaderInSection:(NSInteger)section
{
  return blender::ed::sharit::ns(shared->sections[size_t(section)].title);
}

- (UIView *)tableView:(UITableView *)tableView viewForHeaderInSection:(NSInteger)section
{
  const ToolsSection &s = shared->sections[size_t(section)];
  UIView *head = [[UIView alloc] initWithFrame:CGRectMake(0, 0, tableView.bounds.size.width, 44)];
  UILabel *title = [[UILabel alloc] init];
  title.text = blender::ed::sharit::ns(s.title);
  title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];
  title.textColor = shared->text;
  title.accessibilityTraits = UIAccessibilityTraitHeader;
  title.translatesAutoresizingMaskIntoConstraints = NO;
  [head addSubview:title];
  UIButton *button = nil;
  __weak SHFileTools *weak_self = self;
  if (s.list == "bookmarks") {
    /* Blender's Add (the current folder), as its panel's + button. */
    button = [UIButton systemButtonWithImage:[UIImage systemImageNamed:@"plus"] target:nil action:nil];
    [button addAction:[UIAction actionWithHandler:^(UIAction *) { [weak_self runOp:"FILE_OT_bookmark_add" direction:nullptr]; }]
        forControlEvents:UIControlEventTouchUpInside];
    button.accessibilityLabel = @"Add Bookmark";
  }
  else if (s.list == "recent_folders") {
    button = [UIButton systemButtonWithImage:[UIImage systemImageNamed:SKMoreSymbol] target:nil action:nil];
    button.menu = [UIMenu menuWithChildren:@[ [UIAction actionWithTitle:@"Clear Recent Items"
                                                                  image:[UIImage systemImageNamed:@"xmark"]
                                                             identifier:nil
                                                                handler:^(UIAction *) {
                                                                  [weak_self runOp:"FILE_OT_reset_recent" direction:nullptr];
                                                                }] ]];
    button.showsMenuAsPrimaryAction = YES;
    button.accessibilityLabel = @"Recent Items";
  }
  NSMutableArray *constraints = [NSMutableArray arrayWithArray:@[
    [title.leadingAnchor constraintEqualToAnchor:head.layoutMarginsGuide.leadingAnchor],
    [title.centerYAnchor constraintEqualToAnchor:head.centerYAnchor],
  ]];
  if (button != nil) {
    button.translatesAutoresizingMaskIntoConstraints = NO;
    [head addSubview:button];
    [constraints addObjectsFromArray:@[
      [button.trailingAnchor constraintEqualToAnchor:head.layoutMarginsGuide.trailingAnchor],
      [button.centerYAnchor constraintEqualToAnchor:head.centerYAnchor],
      [button.widthAnchor constraintGreaterThanOrEqualToConstant:44],
      [button.heightAnchor constraintGreaterThanOrEqualToConstant:44],
    ]];
  }
  [NSLayoutConstraint activateConstraints:constraints];
  return head;
}

- (CGFloat)tableView:(UITableView *)tableView heightForHeaderInSection:(NSInteger)section
{
  return 44.0;
}

- (UITableViewCell *)tableView:(UITableView *)tableView cellForRowAtIndexPath:(NSIndexPath *)ip
{
  UITableViewCell *cell = [tableView dequeueReusableCellWithIdentifier:@"place"];
  if (cell == nil) {
    cell = [[UITableViewCell alloc] initWithStyle:UITableViewCellStyleDefault reuseIdentifier:@"place"];
  }
  const ToolsRow &row = shared->sections[size_t(ip.section)].rows[size_t(ip.row)];
  UIListContentConfiguration *c = [UIListContentConfiguration cellConfiguration];
  c.text = blender::ed::sharit::ns(row.label);
  c.textProperties.color = row.valid ? shared->text : [shared->text colorWithAlphaComponent:0.5];
  /* (usd, 12-23: a long name broke onto a second line, cut to
   * "Grease Pen...".) */
  c.textProperties.numberOfLines = 1;
  c.textProperties.lineBreakMode = NSLineBreakByTruncatingMiddle;
  if (!row.icon.empty()) {
    c.image = [SKIcons icon:blender::ed::sharit::ns(row.icon) size:18];
    c.imageProperties.tintColor = shared->text;
  }
  if (row.color) {
    /* -=S=- (usd, 12-23, rule 33b) The catalog's dot, as in the pane's catalog list; in the
     * place of Blender's own small arrow (the row has its disclosure at its end). */
    c.image = [UIImage
         systemImageNamed:@"circle.fill"
        withConfiguration:[UIImageSymbolConfiguration configurationWithPointSize:11.0]];
    c.imageProperties.tintColor = [UIColor colorWithRed:(*row.color)[0]
                                                  green:(*row.color)[1]
                                                   blue:(*row.color)[2]
                                                  alpha:1.0];
  }
  /* (usd, 12-23: the names were cut at their foot, as the pane's list was: editors' A30.) */
  NSDirectionalEdgeInsets margins = c.directionalLayoutMargins;
  margins.top = margins.bottom = 4.0;
  c.directionalLayoutMargins = margins;
  cell.contentConfiguration = c;
  cell.indentationLevel = row.depth;
  cell.indentationWidth = 16;
  UIBackgroundConfiguration *bg = [UIBackgroundConfiguration listPlainCellConfiguration];
  bg.backgroundColor = row.active ? shared->sel_back : shared->back;
  cell.backgroundConfiguration = bg;
  if (row.collapsible) {
    UIButton *d = [UIButton buttonWithType:UIButtonTypeSystem];
    [d setImage:[UIImage systemImageNamed:row.collapsed ? @"chevron.right" : @"chevron.down"] forState:UIControlStateNormal];
    d.frame = CGRectMake(0, 0, 44, 44);
    d.accessibilityLabel = row.collapsed ? @"Expand" : @"Collapse";
    __weak SHFileTools *weak_self = self;
    const NSInteger s = ip.section, r = ip.row;
    [d addAction:[UIAction actionWithHandler:^(UIAction *) { [weak_self toggleSection:s row:r]; }]
        forControlEvents:UIControlEventTouchUpInside];
    cell.accessoryView = d;
  }
  else {
    cell.accessoryView = nil;
  }
  cell.accessibilityValue = row.detail.empty() ? nil : blender::ed::sharit::ns(row.detail);
  cell.accessibilityTraits = UIAccessibilityTraitButton | (row.active ? UIAccessibilityTraitSelected : 0);
  return cell;
}

/** -=S=- (usd, 12-24, A74) The room under a closed catalog goes as the list is scrolled. */
- (void)scrollViewDidScroll:(UIScrollView *)scroll
{
  if (shared->room > 0.0 && (scroll.tracking || scroll.decelerating)) {
    using namespace blender::ed::sharit;
    room_set(*shared, MIN(shared->room, room_needed(*shared, scroll.contentOffset.y)));
  }
}

- (void)tableView:(UITableView *)tableView didSelectRowAtIndexPath:(NSIndexPath *)ip
{
  [tableView deselectRowAtIndexPath:ip animated:NO];
  [self tapSection:ip.section row:ip.row];
}

/** A place: its list's active index set through RNA (its update opens it, as Blender's list's
 * click does). A catalog: the item's own activation. */
- (void)tapSection:(NSInteger)section row:(NSInteger)row
{
  if (section >= NSInteger(shared->sections.size()) || row >= NSInteger(shared->sections[size_t(section)].rows.size())) {
    return;
  }
  const ToolsRow r = shared->sections[size_t(section)].rows[size_t(row)];
  blender::ed::sharit::in_region(shared->region, [r](blender::bContext &C,
                                                     blender::ScrArea &area,
                                                     blender::ARegion &region) {
    blender::SpaceFile *sfile = CTX_wm_space_file(&C);
    if (sfile == nullptr) {
      return;
    }
    if (!r.list.empty()) {
      PointerRNA sp = blender::ed::sharit::space_ptr(C, *sfile);
      PropertyRNA *prop = RNA_struct_find_property(&sp, (r.list + "_active").c_str());
      if (prop) {
        RNA_property_int_set(&sp, prop, r.index);
        RNA_property_update(&C, &sp, prop);
      }
    }
    else if (blender::ui::AbstractTreeViewItem *item = blender::ed::sharit::find_catalog(region, r.path)) {
      item->activate(C);
      /* -=S=- (editors, 12-24, A62) Picked in the list over a narrow drawer's assets. */
      if (blender::ed::sharit::frame_catalogs_over(&area)) {
        blender::ed::sharit::frame_catalogs_over_set(&C, &area, false);
      }
    }
  });
}

- (void)toggleSection:(NSInteger)section row:(NSInteger)row
{
  if (section >= NSInteger(shared->sections.size()) || row >= NSInteger(shared->sections[size_t(section)].rows.size())) {
    return;
  }
  const ToolsRow r = shared->sections[size_t(section)].rows[size_t(row)];
  shared->toggled = r.path; /* -=S=- (usd, 12-24, A74) */
  blender::ed::sharit::in_region(shared->region, [r](blender::bContext &C, blender::ScrArea &, blender::ARegion &region) {
    if (blender::ui::AbstractTreeViewItem *item = blender::ed::sharit::find_catalog(region, r.path)) {
      if (item->toggle_collapsed()) {
        item->on_collapse_change(C, item->is_collapsed());
      }
      ED_region_tag_redraw(&region);
    }
  });
}

/** One of Blender's bookmark operators, in the region (they act on the active bookmark). */
- (void)runOp:(const char *)idname direction:(const char *)direction
{
  const std::string op = idname, dir = direction ? direction : "";
  blender::ed::sharit::in_region(shared->region, [op, dir](blender::bContext &C, blender::ScrArea &, blender::ARegion &) {
    wmOperatorType *ot = WM_operatortype_find(op.c_str(), false);
    if (ot == nullptr) {
      return;
    }
    PointerRNA ptr = WM_operator_properties_create_ptr(ot);
    if (!dir.empty()) {
      RNA_enum_set_identifier(&C, &ptr, "direction", dir.c_str());
    }
    WM_operator_name_call_ptr(&C, ot, blender::wm::OpCallContext::ExecDefault, &ptr, nullptr);
    WM_operator_properties_free(&ptr);
  });
}

/** A long press on a bookmark: Blender's bookmark operators on it (made the active one first,
 * as Blender's list needs; that opens it, as a click in Blender's list does). */
- (UIContextMenuConfiguration *)tableView:(UITableView *)tableView
    contextMenuConfigurationForRowAtIndexPath:(NSIndexPath *)ip
                                        point:(CGPoint)point
{
  const ToolsRow r = shared->sections[size_t(ip.section)].rows[size_t(ip.row)];
  if (r.list != "bookmarks") {
    return nil;
  }
  if (!r.active) {
    [self tapSection:ip.section row:ip.row];
  }
  __weak SHFileTools *weak_self = self;
  auto act = ^UIAction *(NSString *title, NSString *symbol, const char *op, const char *dir) {
    return [UIAction actionWithTitle:title
                               image:[UIImage systemImageNamed:symbol]
                          identifier:nil
                             handler:^(UIAction *) { [weak_self runOp:op direction:dir]; }];
  };
  return [UIContextMenuConfiguration configurationWithIdentifier:nil previewProvider:nil actionProvider:^UIMenu *(NSArray<UIMenuElement *> *) {
    UIAction *remove = act(@"Remove Bookmark", @"minus.circle", "FILE_OT_bookmark_delete", nullptr);
    remove.attributes = UIMenuElementAttributesDestructive;
    UIMenu *move = [UIMenu menuWithTitle:@""
                                   image:nil
                              identifier:nil
                                 options:UIMenuOptionsDisplayInline
                                children:@[ act(@"Move Up", @"arrow.up", "FILE_OT_bookmark_move", "UP"),
                                            act(@"Move Down", @"arrow.down", "FILE_OT_bookmark_move", "DOWN"),
                                            act(@"Move to Top", @"arrow.up.to.line", "FILE_OT_bookmark_move", "TOP"),
                                            act(@"Move to Bottom", @"arrow.down.to.line", "FILE_OT_bookmark_move", "BOTTOM") ]];
    return [UIMenu menuWithChildren:@[ move, act(@"Cleanup", @"sparkles", "FILE_OT_bookmark_cleanup", nullptr), remove ]];
  }];
}

@end

namespace blender::ed::sharit {

namespace {

NSString *json_string(id obj)
{
  NSData *data = [NSJSONSerialization dataWithJSONObject:obj options:0 error:nil];
  return data ? [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding] : @"{}";
}

/** Development (`sharit_files_log_`): Documents/sharit_tools_request, answered in
 * run/sharit_tools_answer.txt. Steps: "read" (JSON sections and rows), "tap:<section>:<row>",
 * "toggle:<section>:<row>", "op:<FILE_OT_...>[:<direction>]", "hit:<section>:<row>" (the hit
 * test at the row: the list's view or another), "state". */
void tools_dev_requests(const std::shared_ptr<ToolsShared> &shared)
{
  if (!SHARIT_DEV_SWITCH("sharit_files_log_")) {
    return;
  }
  const std::string path = documents_dir() + "/sharit_tools_request";
  NSString *req = [NSString stringWithContentsOfFile:@(path.c_str()) encoding:NSUTF8StringEncoding error:nil];
  if (req == nil) {
    return;
  }
  [[NSFileManager defaultManager] removeItemAtPath:@(path.c_str()) error:nil];
  req = [req stringByTrimmingCharactersInSet:NSCharacterSet.newlineCharacterSet];
  const NSRange bar = [req rangeOfString:@"|"];
  NSString *tag = bar.location == NSNotFound ? @"" : [req substringToIndex:bar.location];
  NSString *step = bar.location == NSNotFound ? req : [req substringFromIndex:bar.location + 1];
  NSArray<NSString *> *f = [step componentsSeparatedByString:@":"];
  SHFileTools *list = shared->delegate;
  UITableView *table = shared->table;
  NSString *answer = @"no list";
  if (list != nil && table != nil) {
    if ([f[0] isEqualToString:@"read"]) {
      NSMutableArray *sections = [NSMutableArray array];
      for (const ToolsSection &s : shared->sections) {
        NSMutableArray *rows = [NSMutableArray array];
        for (const ToolsRow &r : s.rows) {
          [rows addObject:@{@"label" : ns(r.label), @"detail" : ns(r.detail), @"icon" : ns(r.icon), @"active" : @(r.active),
                            @"valid" : @(r.valid), @"depth" : @(r.depth), @"collapsed" : @(r.collapsed)}];
        }
        [sections addObject:@{@"title" : ns(s.title), @"list" : ns(s.list), @"rows" : rows}];
      }
      answer = json_string(@{@"assets" : @(shared->assets), @"sections" : sections});
    }
    else if (([f[0] isEqualToString:@"tap"] || [f[0] isEqualToString:@"toggle"] || [f[0] isEqualToString:@"hit"]) && f.count == 3) {
      const NSInteger s = f[1].integerValue, r = f[2].integerValue;
      if (s >= 0 && s < NSInteger(shared->sections.size()) && r >= 0 && r < NSInteger(shared->sections[size_t(s)].rows.size())) {
        NSIndexPath *ip = [NSIndexPath indexPathForRow:r inSection:s];
        [table scrollToRowAtIndexPath:ip atScrollPosition:UITableViewScrollPositionNone animated:NO];
        [table layoutIfNeeded];
        const CGRect rect = [table rectForRowAtIndexPath:ip];
        UIView *hit = [table.window hitTest:[table convertPoint:CGPointMake(CGRectGetMidX(rect), CGRectGetMidY(rect)) toView:nil]
                                  withEvent:nil];
        const bool ours = hit != nil && [hit isDescendantOfView:table];
        if ([f[0] isEqualToString:@"tap"] && ours) {
          [list tapSection:s row:r];
        }
        else if ([f[0] isEqualToString:@"toggle"] && ours) {
          [list toggleSection:s row:r];
        }
        answer = [NSString stringWithFormat:@"hit %@", ours ? @"list" : NSStringFromClass([hit class])];
      }
    }
    else if ([f[0] isEqualToString:@"op"] && f.count >= 2) {
      [list runOp:f[1].UTF8String direction:(f.count >= 3 ? f[2].UTF8String : nullptr)];
      answer = @"ran";
    }
    else if ([f[0] isEqualToString:@"state"]) {
      answer = [NSString stringWithFormat:@"list %@ rows visible %lu", table.window ? @"shown" : @"detached",
                                          (unsigned long)table.indexPathsForVisibleRows.count];
    }
  }
  NSString *line = [NSString stringWithFormat:@"%@ %@: %@\n", tag, step, answer];
  [line writeToFile:@((documents_dir() + "/run/sharit_tools_answer.txt").c_str()) atomically:YES encoding:NSUTF8StringEncoding error:nil];
}

/** -=S=- (interface, 12-24, rule 41) The library in use in one row on top of the list, 44 pt: its
 * name with a pull-down's arrows, a tap opens the menu of the libraries. It goes up with the list.
 * The File Browser's places have none. */
void library_row_show(const std::shared_ptr<ToolsShared> &shared,
                      const std::vector<ToolsLibrary> &libraries)
{
  shared->libraries = libraries;
  if (libraries.empty()) {
    shared->table.tableHeaderView = nil;
    shared->library = nil;
    return;
  }
  if (shared->library == nil) {
    SKPullDownButton *button = [SKPullDownButton menuButtonWithItems:@[]];
    button.style = SKPullDownStyleField;
    button.menuTitle = @"Asset Library";
    button.accessibilityLabel = @"Asset Library";
    button.accessibilityIdentifier = @"catalogs.library";
    std::weak_ptr<ToolsShared> weak_shared = shared;
    __weak SKPullDownButton *weak_button = button;
    [button addAction:[UIAction actionWithHandler:^(UIAction *) {
              const std::shared_ptr<ToolsShared> now = weak_shared.lock();
              NSString *picked = weak_button.selectedIdentifier;
              if (!now || picked == nil) {
                return;
              }
              const std::string identifier = picked.UTF8String;
              in_region(now->region, [identifier](bContext &C, ScrArea &, ARegion &) {
                SpaceFile *sfile = CTX_wm_space_file(&C);
                FileAssetSelectParams *params = sfile ? ED_fileselect_get_asset_params(sfile) :
                                                        nullptr;
                if (params != nullptr) {
                  PointerRNA ptr = RNA_pointer_create_discrete(
                      &CTX_wm_screen(&C)->id, RNA_FileAssetSelectParams, params);
                  set_enum_identifier(&C, ptr, "asset_library_reference", identifier.c_str());
                  asset_library_picked(*params);
                }
              });
            }]
        forControlEvents:UIControlEventValueChanged];
    /* (The table sets its header view's width; at its sides the inset group's 20 pt.) */
    UIView *head = [[UIView alloc]
        initWithFrame:CGRectMake(0.0, 0.0, shared->table.bounds.size.width, 44.0)];
    button.translatesAutoresizingMaskIntoConstraints = NO;
    [head addSubview:button];
    [NSLayoutConstraint activateConstraints:@[
      [button.leadingAnchor constraintEqualToAnchor:head.leadingAnchor constant:20.0],
      [button.trailingAnchor constraintEqualToAnchor:head.trailingAnchor constant:-20.0],
      [button.topAnchor constraintEqualToAnchor:head.topAnchor],
      [button.bottomAnchor constraintEqualToAnchor:head.bottomAnchor],
    ]];
    shared->library = button;
    shared->table.tableHeaderView = head;
  }
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  NSString *chosen = nil;
  for (const ToolsLibrary &l : libraries) {
    [items addObject:[SKEnumItem itemWithIdentifier:ns(l.identifier)
                                               name:ns(l.name)
                                               icon:l.icon.empty() ? nil : ns(l.icon)]];
    if (l.chosen) {
      chosen = ns(l.identifier);
      /* (Blender gives its libraries no icon: the Asset Browser's own.) */
      shared->library.icon = l.icon.empty() ? @"ASSET_MANAGER" : nil;
    }
  }
  shared->library.items = items;
  shared->library.selectedIdentifier = chosen;
}

class ToolsDrawer final : public canvas::ContentDrawer {
 public:
  std::shared_ptr<ToolsShared> shared;

  ~ToolsDrawer() override
  {
    UIView *view = shared ? shared->table : nil;
    if (view != nil) {
      dispatch_async(dispatch_get_main_queue(), ^{
        [view removeFromSuperview];
      });
    }
  }

  void draw(const bContext &C, const ARegion &region, const canvas::DrawInfo & /*info*/) override
  {
    ui::theme::theme_set(SPACE_FILE, RGN_TYPE_TOOLS);
    float back[4];
    ui::theme::get_color_4fv(TH_BACK, back);
    GPU_framebuffer_clear_color(GPU_framebuffer_active_get(), double4(back[0], back[1], back[2], 1.0));
    SpaceFile *sfile = CTX_wm_space_file(&C);
    if (!shared || sfile == nullptr) {
      return;
    }
    shared->region = &region;
    auto sections = std::make_shared<std::vector<ToolsSection>>();
    auto libraries = std::make_shared<std::vector<ToolsLibrary>>();
    const bool assets = sfile->browse_mode == FILE_BROWSE_MODE_ASSETS;
    /* As the panels poll: the upper (left or right aligned) region only. */
    const bool upper = ELEM(region.alignment & ~RGN_SPLIT_PREV, RGN_ALIGN_LEFT, RGN_ALIGN_RIGHT);
    if (assets) {
      *libraries = read_libraries(C, *sfile); /* -=S=- (interface, 12-24, rule 41) */
      read_catalogs(*const_cast<ARegion *>(&region), *sections);
      if (asset_catalog_colors_on()) { /* -=S=- (usd, 12-23, rule 33d) The colours' legend. */
        const AssetCatalogColors colors = asset_catalog_colors(sfile);
        for (ToolsRow &row : sections->back().rows) {
          const bool unassigned = row.depth == 0 && row.label == IFACE_("Unassigned");
          if (row.depth == 0 && !unassigned) {
            continue; /* ("All": the tree's root here, the catalogs in it.) */
          }
          std::string path;
          for (size_t i = 1; i < row.path.size(); i++) {
            path += (i > 1 ? "/" : "") + row.path[i];
          }
          if (const auto found = colors.find(path); found != colors.end()) {
            row.color = found->second.dot;
          }
        }
      }
    }
    else if (upper && sfile->params != nullptr) {
      read_places(C, *sfile, "system_folders", IFACE_("Volumes"), *sections);
      read_places(C, *sfile, "system_bookmarks", IFACE_("System"), *sections);
      read_places(C, *sfile, "bookmarks", IFACE_("Bookmarks"), *sections);
      if (!(U.uiflag & USER_HIDE_RECENT)) {
        read_places(C, *sfile, "recent_folders", IFACE_("Recent"), *sections);
      }
    }
    const uint64_t stamp = sections_stamp(*sections, *libraries, assets);
    std::shared_ptr<ToolsShared> keep = shared;
    if (shared->has_stamp && stamp == shared->stamp && shared->table != nil) {
      dispatch_async(dispatch_get_main_queue(), ^{
        tools_dev_requests(keep);
      });
      return;
    }
    shared->has_stamp = true;
    shared->stamp = stamp;
    UIColor *back_c = theme_color(TH_BACK), *text = theme_color(TH_TEXT), *sel = theme_color(TH_SELECT_HIGHLIGHT);
    ARegion *key = const_cast<ARegion *>(&region);
    dispatch_async(dispatch_get_main_queue(), ^{
      keep->assets = assets;
      keep->back = back_c;
      keep->text = text;
      keep->sel_back = sel;
      if (keep->table == nil) {
        UITableView *table = [[UITableView alloc] initWithFrame:CGRectZero style:UITableViewStyleInsetGrouped];
        [SKScrollCue attachTo:table]; /* -=S=- (sculpt, 12-24) Rules 35, 35c. */
        table.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
        table.rowHeight = 44.0;
        table.accessibilityLabel = assets ? @"Catalogs" : @"Places";
        SHFileTools *list = [[SHFileTools alloc] init];
        list->shared = keep;
        table.dataSource = list;
        table.delegate = list;
        keep->delegate = list;
        keep->table = table;
        canvas::overlay_view_add(*key, (__bridge void *)table);
        /* The host attaches it on the next turn (`overlay_view_add`): its frame set once it has its
         * superview (set at once, it had none and kept 0x0 until the rows changed). Queued after the
         * host's attach. */
        dispatch_async(dispatch_get_main_queue(), ^{
          if (table.superview != nil) {
            table.frame = table.superview.bounds;
          }
        });
      }
      UITableView *table = keep->table;
      library_row_show(keep, *libraries); /* -=S=- (interface, 12-24, rule 41) */
      if (table.superview != nil) {
        table.frame = table.superview.bounds;
      }
      table.backgroundColor = back_c;
      rows_show(*keep, std::move(*sections)); /* -=S=- (usd, 12-24, A74) */
      tools_dev_requests(keep);
    });
  }
};

std::unique_ptr<canvas::CanvasClient> make_tools_client(ScrArea & /*area*/, ARegion & /*region*/)
{
  auto client = std::make_unique<canvas::CanvasClient>();
  client->accessibility_name = "Places";
  auto drawer = std::make_unique<ToolsDrawer>();
  drawer->shared = std::make_shared<ToolsShared>();
  client->drawer = std::move(drawer);
  return client;
}

}  // namespace

void asset_library_picked(FileAssetSelectParams &params)
{
  if (params.asset_catalog_visibility != FILE_SHOW_ASSETS_FROM_CATALOG) {
    return;
  }
  /* (This reads the library's catalogs before it returns; its assets come later, by a job.) */
  const asset_system::AssetLibrary *library = AS_asset_library_load(G_MAIN,
                                                                    params.asset_library_ref);
  if (library != nullptr && library->catalog_service().find_catalog(params.catalog_id) == nullptr) {
    params.asset_catalog_visibility = FILE_SHOW_ASSETS_ALL_CATALOGS;
    WM_main_add_notifier(NC_SPACE | ND_SPACE_ASSET_PARAMS, nullptr);
  }
}

void file_tools_native(const bContext *C, ARegion *region)
{
  if (C == nullptr || region == nullptr) {
    return;
  }
  /* -=S=- (editors, 12-14: "Fix them first", A3) The Asset Browser's catalogs: native in Touch
   * always (Blender's tool region showed Blender-drawn in the drawer). The File Browser's places
   * stay behind the development switch, with its main region's list. */
  const SpaceFile *sfile = CTX_wm_space_file(C);
  const bool on = sfile != nullptr &&
                  (sfile->browse_mode == FILE_BROWSE_MODE_ASSETS || SHARIT_DEV_SWITCH("sharit_files_")) &&
                  U.interface_style.style == USER_INTERFACE_STYLE_TOUCH && frame_active();
  canvas::region_draw(*C, *region, on, make_tools_client);
}

}  // namespace blender::ed::sharit
