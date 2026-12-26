/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * -=S=- (editors, 12-11: decision 40; the master's "(1)") The Image Editor in the drawer: its
 * toolbar's tools as a native column over its canvas, as the drawer's Sequencer and node
 * canvases have their tool controls (`sequencer/sharit_seq_tools.mm`). Blender's own toolbar
 * there closes (`frame_region_hidden`). The tools are Blender's list for the editor's mode
 * (`IMAGE_PT_tools_active.tools_from_context`, read in that editor, as the touch layout's tool
 * column reads the 3D view's): one button per tool or group, a group showing its tool in use, a
 * hold opening the group's tools; a tap sets the tool as Blender's toolbar button does
 * (`WM_toolsystem_ref_set_by_id` in that editor). It looks as the main tool column does: the
 * kit's bare icon buttons on one glass, 44 pt each. As the main editor the Image Editor's tools
 * are the touch layout's column, so this one shows in the drawer only.
 *
 * -=S=- (editors, 12-13: "Fix them first", A1) The Video Sequencer's Preview the same way, over
 * its canvas (the PREVIEW region) when it isn't the main editor: Blender's list for the preview
 * (`SEQUENCER_PT_tools_active`, 'PREVIEW'); its toolbar closes too. One column per editor kind,
 * each with its own state; a column runs in the editor of the region it stands on.
 */

#import <UIKit/UIKit.h>

#include <string>
#include <vector>

#include "BLI_map.hh"
#include "BLI_string.hh"

#include "BKE_context.hh"
#include "BKE_screen.hh"

#include "BPY_extern_run.hh"

#include "DNA_screen_types.h"
#include "DNA_space_types.h"
#include "DNA_workspace_types.h"

#include "ED_screen.hh"
#include "ED_sharit_frame.hh"

#include "MEM_guardedalloc.h"

#include "RNA_access.hh"

#include "WM_api.hh"
#include "WM_toolsystem.hh"

#include "sharit_editor_canvas.hh"
#include "sharit_internal.hh" /* next_turn. */
#include "sharit_door.hh"
#include "sharit_keys.hh"

#import "SKButton.h"
#import "SKGlass.h"
#import "SKItems.h"
#import "SKMenus.h"

using namespace blender;
using namespace blender::ed::sharit;

namespace {

/** A tool of the list: its id, name, Blender's toolbar icon (an icon id) and its group. */
struct ImageTool {
  std::string idname;
  std::string label;
  int icon = 0;
  int group = 0;
  bool separator = false;
};

/** What a kind's control shows now (one drawer, one preview: one control each). */
struct State {
  std::string mode;
  std::string active;
  int height = 0; /* (The region's, to fit the column again when the drawer is resized.) */
  bool shown = false;
  std::vector<ImageTool> tools;
  /** The canvas region the column is for, and the one its view stands on, by name (F2: a key,
   * not a pointer). */
  keys::Place place;
  keys::Place host;
};

/** Each kind of editor's (its space type's). */
State &state(const short spacetype)
{
  static State image, seq;
  return spacetype == SPACE_SEQ ? seq : image;
}

/** The controls (removed with their canvas hosts: then gone here too). */
__weak UIView *g_image_column = nil;
__weak UIView *g_seq_column = nil;

__weak UIView *&column_of(const short spacetype)
{
  return spacetype == SPACE_SEQ ? g_seq_column : g_image_column;
}

const char *mode_key(const SpaceImage *sima)
{
  switch (sima ? int(sima->mode) : -1) {
    case SI_MODE_UV:
      return "UV";
    case SI_MODE_PAINT:
      return "PAINT";
    case SI_MODE_MASK:
      return "MASK";
    default:
      return "VIEW";
  }
}

/** The editor of a kind's column, its canvas region, as the door's place (none: not ok). */
door::Where column_place(const short spacetype)
{
  return door::Where::at(state(spacetype).place);
}

/** -=S=- (editors, 12-14: A1) Blender's memory of each tool group's chosen tool
 * (`ToolSelectPanelHelper._tool_group_active`, space_toolsystem_common.py), written as Blender's
 * toolbar writes it when it draws a group with its tool in use (`draw_cls`: "write this every
 * time"). A tool chosen next takes its drag's fallback from that memory (`_activate_by_item`:
 * Move's drag off its gizmo runs the select group's tool). These editors' toolbars are closed
 * while the column stands for them, so the column writes it, as the touch layout's does
 * (`tool_group_memory_sync`): without it Move in the Sequencer's preview fell back to Select Box
 * after Tweak, and the Pencil's drag drew a box instead of moving the strip. */
void group_memory_sync(bContext *C, const char *panel, const std::string &active)
{
  if (active.empty()) {
    return;
  }
  std::string quoted;
  for (const char c : active) {
    if (c == '\\' || c == '\'') {
      quoted += '\\';
    }
    quoted += c;
  }
  const std::string expr = std::string(
      "(lambda T, a, ctx: str(["
      "T._tool_group_active.__setitem__(g[0].idname, i) "
      "for g in T.tools_from_context(ctx) "
      "if type(g) is tuple and g and g[0] is not None "
      "for i, t in enumerate(g) if t is not None and t.idname == a] is not None))("
      "__import__('bl_ui.space_toolsystem_toolbar').space_toolsystem_toolbar.") +
      panel + ", '" + quoted + "', __import__('bpy').context)";
  char *result = nullptr;
  if (BPY_run_string_as_string(C, nullptr, expr.c_str(), nullptr, &result) && result != nullptr) {
    MEM_delete(result);
  }
}

/** Blender's tool list for the editor's mode, read in the editor (the column's reader). */
std::vector<ImageTool> read_tools(bContext *C, const char *panel)
{
  std::vector<ImageTool> tools;
  const std::string expr = std::string(
      "(lambda T, H, ctx: '\\n'.join("
      "'-' if g is None else '\\n'.join("
      "'%d\\t%s\\t%s\\t%d' % (i, t.idname, t.label, "
      "(H._icon_value_from_icon_handle(t.icon) if t.icon else 0)) "
      "for t in (g if type(g) in (tuple, list) else (g,)) if hasattr(t, 'idname')) "
      "for i, g in enumerate(T.tools_from_context(ctx))))("
      "__import__('bl_ui.space_toolsystem_toolbar').space_toolsystem_toolbar.") +
      panel +
      ", "
      "__import__('bl_ui.space_toolsystem_common').space_toolsystem_common."
      "ToolSelectPanelHelper, __import__('bpy').context)";
  char *result = nullptr;
  if (!BPY_run_string_as_string(C, nullptr, expr.c_str(), nullptr, &result) || result == nullptr) {
    return tools;
  }
  const std::string text = result;
  MEM_delete(result);
  size_t at = 0;
  while (at < text.size()) {
    const size_t end = std::min(text.find('\n', at), text.size());
    const std::string line = text.substr(at, end - at);
    at = end + 1;
    if (line.empty()) {
      continue;
    }
    ImageTool tool;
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
  return tools;
}

void set_tool(const short spacetype, const std::string &idname)
{
  next_turn([spacetype, idname](bContext *C) {
    const door::Scope scope(C, column_place(spacetype));
    if (!scope.ok()) {
      return;
    }
    WM_toolsystem_ref_set_by_id(C, idname.c_str());
    ED_region_tag_redraw(CTX_wm_region(C));
  });
}

/** Paint mode's brushes: Blender's brush shelf of the Image Editor as its popover
 * (`IMAGE_AST_brush_paint`), as the main tool column's Brushes button opens the 3D view's. */
void open_brushes()
{
  next_turn([](bContext *C) {
    const door::Scope scope(C, column_place(SPACE_IMAGE));
    wmOperatorType *ot = WM_operatortype_find("WM_OT_call_asset_shelf_popover", false);
    if (!scope.ok() || ot == nullptr) {
      return;
    }
    door::operator_call(C, ot, true, {{"name", "'IMAGE_AST_brush_paint'"}});
  });
}

NSString *ns(const std::string &s)
{
  return [NSString stringWithUTF8String:s.c_str()] ?: @"";
}

constexpr CGFloat k_button = 44.0;
constexpr CGFloat k_pad = 4.0;
constexpr CGFloat k_gap = 8.0;

}  // namespace

/** The control: one glass with the tools' buttons, top-left over the canvas. */
@interface SHImageToolColumn : UIView <SKCanvasHitPolicy>
/** The canvas region it was added to (#canvas::overlay_view_add). */
@end

@implementation SHImageToolColumn {
  short _spacetype;
  SKGlassView *_glass;
  UIScrollView *_scroll;
  NSMutableArray<SKButton *> *_buttons;
  SKButton *_brushes;
  std::vector<ImageTool> _tools;
}

- (instancetype)initWithSpacetype:(short)spacetype
{
  self = [super initWithFrame:CGRectZero];
  if (self) {
    _spacetype = spacetype;
    _glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleRegular shape:SKGlassShapeSection];
    [self addSubview:_glass];
    _scroll = [[UIScrollView alloc] initWithFrame:CGRectZero];
    _scroll.showsHorizontalScrollIndicator = NO; /* -=S=- (sculpt, 12-24) Rule 35. */
    _scroll.showsVerticalScrollIndicator = NO;
    [_glass.contentView addSubview:_scroll];
    _buttons = [NSMutableArray array];
    self.accessibilityIdentifier = spacetype == SPACE_SEQ ? @"sequencer.tools" : @"image.tools";
  }
  return self;
}

- (void)setTools:(const std::vector<ImageTool> &)tools
           active:(const std::string &)active
          brushes:(bool)brushes
{
  _tools = tools;
  for (SKButton *b in _buttons) {
    [b removeFromSuperview];
  }
  [_buttons removeAllObjects];
  [_brushes removeFromSuperview];
  _brushes = nil;
  CGFloat y = k_pad;
  if (brushes) {
    /* Paint mode's brushes, a section of their own above the tools (as the main column). */
    _brushes = [SKButton buttonWithTitle:nil icon:@"BRUSH_DATA" style:SKButtonStyleBareIcon];
    _brushes.accessibilityIdentifier = @"brushes";
    _brushes.accessibilityLabel = @"Brushes";
    _brushes.tooltip = @"Brushes";
    _brushes.frame = CGRectMake(k_pad, y, k_button, k_button);
    __weak SHImageToolColumn *weak_self = self;
    __weak SKButton *weak_brushes = _brushes;
    [_brushes addAction:[UIAction actionWithHandler:^(UIAction *) {
                SHImageToolColumn *me = weak_self;
                if (me) {
                  popups_anchor_next(weak_brushes); /* (Its popover hangs from it.) */
                  open_brushes();
                }
              }]
        forControlEvents:UIControlEventPrimaryActionTriggered];
    [_scroll addSubview:_brushes];
    y += k_button + k_gap;
  }
  int last_group = -1;
  bool section_break = false;
  for (const ImageTool &tool : _tools) {
    if (tool.separator) {
      section_break = true;
      continue;
    }
    if (tool.group == last_group) {
      continue;
    }
    last_group = tool.group;
    if (section_break && _buttons.count > 0) {
      y += k_gap;
    }
    section_break = false;
    SKButton *b = [SKButton buttonWithTitle:nil
                                       icon:ns("tool:" + std::to_string(tool.icon))
                                      style:SKButtonStyleBareIcon];
    b.accessibilityIdentifier = ns(tool.idname);
    b.accessibilityLabel = ns(tool.label);
    b.tooltip = ns(tool.label);
    b.tag = tool.group;
    b.frame = CGRectMake(k_pad, y, k_button, k_button);
    __weak SHImageToolColumn *weak_self = self;
    __weak SKButton *weak_b = b;
    [b addAction:[UIAction actionWithHandler:^(UIAction *) {
         SHImageToolColumn *me = weak_self;
         if (me && weak_b.accessibilityIdentifier.length) {
           set_tool(me->_spacetype, weak_b.accessibilityIdentifier.UTF8String);
         }
       }]
        forControlEvents:UIControlEventPrimaryActionTriggered];
    int members = 0;
    for (const ImageTool &t : _tools) {
      members += (!t.separator && t.group == tool.group) ? 1 : 0;
    }
    if (members > 1) {
      UILongPressGestureRecognizer *hold = [[UILongPressGestureRecognizer alloc]
          initWithTarget:self
                  action:@selector(hold:)];
      [b addGestureRecognizer:hold];
      b.accessibilityHint = @"Touch and hold for the group's other tools";
    }
    [_scroll addSubview:b];
    [_buttons addObject:b];
    y += k_button;
  }
  _scroll.contentSize = CGSizeMake(k_button + 2.0 * k_pad, y + k_pad);
  [self showActive:active];
  [self setNeedsLayout];
}

/** The tool in use: its group's button shows it and is lit. */
- (void)showActive:(const std::string &)active
{
  for (SKButton *b in _buttons) {
    const ImageTool *face = nullptr;
    for (const ImageTool &t : _tools) {
      if (!t.separator && t.group == int(b.tag) && t.idname == active) {
        face = &t;
      }
    }
    if (b.selected != (face != nullptr)) {
      b.selected = face != nullptr;
      tool_button_lit((__bridge void *)b, face != nullptr); /* (The main column's light.) */
    }
    if (face && ![b.accessibilityIdentifier isEqualToString:ns(face->idname)]) {
      b.accessibilityIdentifier = ns(face->idname);
      b.accessibilityLabel = ns(face->label);
      b.tooltip = ns(face->label);
      b.icon = ns("tool:" + std::to_string(face->icon));
    }
  }
}

- (void)hold:(UILongPressGestureRecognizer *)hold
{
  if (hold.state != UIGestureRecognizerStateBegan) {
    return;
  }
  const short spacetype = _spacetype;
  NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
  for (const ImageTool &t : _tools) {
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
                        set_tool(spacetype, item.identifier.UTF8String);
                      }];
}

- (void)layoutSubviews
{
  [super layoutSubviews];
  _glass.frame = self.bounds;
  _scroll.frame = _glass.contentView.bounds;
}

/** Its place: top-left over the canvas, as tall as its buttons or the canvas's room (it scrolls
 * then). Called once it is on the canvas and whenever the region's height changes. */
- (void)fitInSuperview
{
  if (self.superview == nil) {
    return;
  }
  constexpr CGFloat margin = 12.0;
  const CGFloat width = k_button + 2.0 * k_pad;
  const CGFloat room = MAX(self.superview.bounds.size.height - 2.0 * margin, k_button + 2.0 * k_pad);
  self.frame = CGRectMake(margin, margin, width, MIN(_scroll.contentSize.height, room));
  [self setNeedsLayout];
}

- (void)didMoveToSuperview
{
  [super didMoveToSuperview];
  [self fitInSuperview];
}

/** Touches between its buttons stay its own (the glass), not the canvas's. */
- (BOOL)sk_canvasClaimsTouchAt:(CGPoint)point
{
  return CGRectContainsPoint(self.bounds, point);
}

@end

namespace blender::ed::sharit {

/** A kind's column brought up to date from its canvas's draw: shown or hidden, its list read
 * again when its mode changed, its tool in use shown. */
static void canvas_tools_update(const bContext &C,
                                const ARegion &region,
                                const short spacetype,
                                const bool shown,
                                const std::string &mode,
                                const char *panel,
                                const bool brushes)
{
  const bToolRef *tref = WM_toolsystem_ref_from_context(const_cast<bContext *>(&C));
  const std::string active = tref ? tref->idname : "";
  State &st = state(spacetype);
  const keys::Place place = keys::Place::of(CTX_wm_window(&C), CTX_wm_area(&C), &region);
  if (st.shown == shown && st.mode == mode && st.active == active && st.height == region.winy &&
      st.place == place && (!shown || column_of(spacetype) != nil))
  {
    return;
  }
  if (shown) {
    st.place = place;
  }
  const bool reread = st.mode != mode || st.tools.empty() || column_of(spacetype) == nil;
  st.shown = shown;
  st.mode = mode;
  st.active = active;
  st.height = region.winy;
  /* (Never Python or views inside Blender's draw: on the next turn, in the column's editor.) */
  next_turn([spacetype, reread, shown, active, brushes, panel](bContext *C) {
    SHImageToolColumn *column = (SHImageToolColumn *)column_of(spacetype);
    if (!shown) {
      column.hidden = YES;
      return;
    }
    const door::Scope scope(C, column_place(spacetype));
    ARegion *region = scope.ok() ? CTX_wm_region(C) : nullptr;
    if (region == nullptr) {
      return;
    }
    if (reread) {
      state(spacetype).tools = read_tools(C, panel);
    }
    group_memory_sync(C, panel, active);
    State &now = state(spacetype);
    if (column != nil && now.host != now.place) {
      /* (The column of another region of this kind: off that canvas, a new one on this.) */
      if (const std::optional<keys::PlaceFound> old = now.host.resolve(C); old && old->region) {
        canvas::overlay_view_remove(*old->region, (__bridge void *)column);
      }
      [column removeFromSuperview];
      column = nil;
    }
    if (column == nil) {
      column = [[SHImageToolColumn alloc] initWithSpacetype:spacetype];
      column.autoresizingMask = UIViewAutoresizingFlexibleRightMargin |
                                UIViewAutoresizingFlexibleBottomMargin;
      canvas::overlay_view_add(*region, (__bridge void *)column);
      now.host = now.place;
      column_of(spacetype) = column;
      [column setTools:state(spacetype).tools active:active brushes:brushes];
    }
    else if (reread) {
      [column setTools:state(spacetype).tools active:active brushes:brushes];
    }
    else {
      [column showActive:active];
    }
    column.hidden = NO;
    [column.superview layoutIfNeeded];
    [column fitInSuperview];
  });
}

void image_tools_update(const bContext &C, const ARegion &region)
{
  const ScrArea *area = CTX_wm_area(&C);
  const bScreen *screen = CTX_wm_screen(&C);
  if (area == nullptr || screen == nullptr || area->spacetype != SPACE_IMAGE) {
    return;
  }
  /* In the drawer only: as the main editor its tools are the touch layout's column. */
  const bool shown = frame_drawer_area(screen, nullptr) == area && frame_main_area(screen) != area;
  if (!shown && !state(SPACE_IMAGE).shown) {
    return; /* (Another Image Editor, not the drawer's: nothing of it here.) */
  }
  const SpaceImage *sima = reinterpret_cast<const SpaceImage *>(area->spacedata.first());
  /* (Blender's list for UV mode also follows the object's mode: Edit Mode's UV tools.) */
  const std::string mode = std::string(mode_key(sima)) + "/" +
                           CTX_data_mode_string(const_cast<bContext *>(&C));
  canvas_tools_update(C, region, SPACE_IMAGE, shown, mode, "IMAGE_PT_tools_active",
                      STREQ(mode_key(sima), "PAINT"));
}

void seq_preview_tools_update(const bContext &C, const ARegion &region)
{
  const ScrArea *area = CTX_wm_area(&C);
  const bScreen *screen = CTX_wm_screen(&C);
  if (area == nullptr || screen == nullptr || area->spacetype != SPACE_SEQ ||
      region.regiontype != RGN_TYPE_PREVIEW)
  {
    return;
  }
  /* Not as the main editor: then its tools are the touch layout's column. */
  const bool shown = frame_main_area(screen) != area;
  if (!shown && (!state(SPACE_SEQ).shown || !(state(SPACE_SEQ).place ==
                                         keys::Place::of(CTX_wm_window(&C), CTX_wm_area(&C), &region)))) {
    return;
  }
  const SpaceSeq *sseq = reinterpret_cast<const SpaceSeq *>(area->spacedata.first());
  const std::string mode = "PREVIEW/" + std::to_string(sseq ? int(sseq->view) : 0);
  canvas_tools_update(C, region, SPACE_SEQ, shown, mode, "SEQUENCER_PT_tools_active", false);
}

}  // namespace blender::ed::sharit
