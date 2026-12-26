/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * Development: the test bench's two eyes and one finger (`SHARiT_TOUCH_PLAN.md`, R5 and R6).
 *
 * Real touches. `Documents/sharit_touch_request` holds a touch script: an optional first line
 * `id <token>`, then one line per sample, `<ms> <finger> <b|m|e|c> <x> <y>` (milliseconds from the
 * script's start; any small finger number; begin, move, end or cancel; a point in screen points).
 * A sixth field, a pressure from 0 to 1, makes the touch the Apple Pencil's (given on its begin
 * sample; later samples may change it): the Pencil sculpts and paints, fingers navigate.
 * Each sample becomes a `UITouch` handed to `-[UIApplication sendEvent:]`, the door every
 * finger's touch comes in by: UIKit hit-tests it, gesture recognizers see it, and the view's
 * `touchesBegan:` runs, for Blender's window and the native views alike. Nothing is called
 * directly. Samples with the same time go out as one event (two fingers). The answer,
 * `Documents/run/sharit_touch.txt`: `done <token> ...` or `error <token> <what>`.
 *
 * The view list. `Documents/sharit_views_request` (its text is a token) writes every shown view
 * of every window to `Documents/run/sharit_views.json`: class, frame and visible part in screen
 * points, accessibility label and identifier, text, control state, and whether a touch at the
 * middle of its visible part would reach it. A test finds a control by what it says and taps it
 * where it is, as a person does.
 *
 * Blender's own interface. `Documents/sharit_blender_ui_request` (a token, then optionally
 * " expand") writes every button of Blender's own blocks to `Documents/run/sharit_blender_ui.json`:
 * its panel, the property it edits, its operator, whether Blender greys or locks it, its frame.
 * A test compares the native interface with it ("the settings Blender's own panel shows").
 *
 * `UITouch` has no public way to be made, so this uses UIKit's private setters, as the testing
 * libraries (KIF, EarlGrey) do. SHARiT is side-loaded (decision 23); nothing here runs unless a
 * request file is dropped.
 */

#import <MetalKit/MetalKit.h>
#import <UIKit/UIKit.h>
#import <objc/runtime.h>

#import "SKColorViews.h" /* -=S=- (interface, 12-22) #pointer_style_request_read */
#import "SKControl.h"
#import "SKMisc.h" /* -=S=- (sculpt, 12-24) SKScrollCue. */
#import "SKImageViews.h" /* -=S=- (interface, 12-22) #pointer_style_request_read */
#import "sharit_outliner_row.hh" /* -=S=- (interface, 12-23, H1) */
#import "SKGlass.h"
#import "SKOverlayList.h"
#import "SKPopover.h"
#import "SKPuck.h"
#import "SKPullDown.h"
#import "SKTheme.h"
#import "SKTooltip.h" /* -=S=- (editors, 12-23) #SHARIT_benchTooltip */

#include <map>
#include <dlfcn.h>
#include <mach/mach_time.h>
#include <unistd.h>

#include <algorithm>
#include <cmath>
#include <cstring>
#include <dirent.h>
#include <fstream> /* -=S=- (usd, 12-25) #dev_bench_popup_refused */
#include <functional>
#include <set>
#include <optional>
#include <string>
#include <vector>

#include "BKE_global.hh"
#include "GHOST_Types.hh" /* -=S=- (editors, 12-16) #pointer_request_read */
#include "BKE_main.hh"
#include "BKE_screen.hh"
#include "BKE_wm_runtime.hh"
#include "BKE_workspace.hh" /* -=S=- (editors, 12-16) #view_turn_watch */

#include "BLI_listbase_iterator.hh"
#include "BLI_rect.hh"

#include "DNA_modifier_types.h"
#include "DNA_object_types.h"
#include "BKE_context.hh"
#include "RNA_prototypes.hh"
#include "DNA_node_types.h"
#include "DNA_screen_types.h"
#include "DNA_space_types.h" /* -=S=- (usd, 12-23) #pane_watch_drawer */
#include "DNA_userdef_types.h" /* -=S=- (usd, 12-25) #dev_bench_popup_refused */
#include "DNA_view3d_types.h" /* -=S=- (editors, 12-16) #view_turn_watch */
#include "DNA_windowmanager_types.h"
#include "wm_event_system.hh" /* -=S=- (editors, 12-16) #view_turn_watch: the modal handlers */

#include "RNA_access.hh"
#include "RNA_enum_types.hh"
#include "RNA_path.hh"

#include "ED_screen.hh"
#include "ED_sharit_dev_bench.hh"
#include "ED_sharit_frame.hh"

#include "UI_interface.hh"
#include "UI_view2d.hh"
#include "WM_api.hh"
#include "WM_types.hh"

#include "interface_intern.hh"

#include "sharit_internal.hh"
#include "sharit_pencil_gauge.hh"
#include "sharit_dock_edge.hh"

/* The pie system's own doors (`GHOST_NativeUIIOS.mm`): the Pencil's squeeze and double tap as
 * the window's Pencil delegate hands them over, iPadOS's Pencil setting made up, and a made-up
 * game controller. */
extern "C" bool GHOST_iosPencilBarrelSqueeze(CGPoint point, bool has_point, int phase);
/* F7 step 4: the main loop stopped on purpose while idle, and its wake. */
extern "C" bool GHOST_iosLoopAsleep();
extern "C" void GHOST_iosPerfWake();
extern "C" bool GHOST_iosPencilBarrelDoubleTap();
extern "C" void GHOST_iosPencilSettingBench(int ignore);
extern "C" void GHOST_iosBenchGamepadSet(int on, uint32_t buttons, const float axes[6]);
extern "C" void GHOST_iosBenchGamepadPower(int power_info);
extern "C" void GHOST_iosBenchGamepadBattery(float level, int state);
extern "C" void GHOST_iosPencilBatteryBench(int level);
extern "C" bool GHOST_iosPencilBatteryAccepts(const char *name);
extern "C" bool GHOST_iosBenchKey(
    long usage, const char *characters, const char *ignoring, long flags, bool down);
/* The sculpt rail's Objects panel (`sharit_sculpt_objects.mm`): a held row shown and let go. */
std::string sculpt_objects_dev_drop(const std::string &name, double x, double y, bool drop);

/* -------------------------------------------------------------------- */
/** \name UIKit's private touch setters
 * \{ */

@interface UITouch (SharitDevBench)
- (void)setWindow:(UIWindow *)window;
- (void)setView:(UIView *)view;
- (void)setTapCount:(NSUInteger)count;
- (void)setTimestamp:(NSTimeInterval)timestamp;
- (void)setPhase:(UITouchPhase)phase;
- (void)setIsTap:(BOOL)is_tap;
- (void)setGestureView:(UIView *)view;
- (void)_setLocationInWindow:(CGPoint)location resetPrevious:(BOOL)reset;
- (void)_setIsFirstTouchForView:(BOOL)first;
- (void)_setIsTapToClick:(BOOL)tap_to_click;
- (void)_setHidEvent:(void *)event;
- (void)_setType:(UITouchType)type;
- (void)_setPressure:(CGFloat)pressure resetPrevious:(BOOL)reset;
- (void)_setMaximumPossiblePressure:(CGFloat)pressure;
- (void)_setAltitudeAngle:(CGFloat)angle;
- (void)_setIsPointerTouch:(BOOL)pointer;
@end

@interface UIEvent (SharitDevBench)
- (void)_addTouch:(UITouch *)touch forDelayedDelivery:(BOOL)delayed;
- (void)_clearTouches;
- (void)_setHIDEvent:(void *)event;
@end

@interface UIApplication (SharitDevBench)
- (UIEvent *)_touchesEvent;
@end

/** \} */

/** -=S=- (usd, 12-24, rule 38) A display link's target (#pie_trace_request_read). */
@interface SHPieTraceTicker : NSObject
@property(nonatomic, copy) void (^frame)(CADisplayLink *link);
- (void)tick:(CADisplayLink *)link;
@end

@implementation SHPieTraceTicker
- (void)tick:(CADisplayLink *)link
{
  self.frame(link);
}
@end

/** -=S=- (interface, 12-24, rule 46) The session of a drag the script carries on itself, after
 * UIKit's own drag took the made touch at its lift: it has what our delegates ask a drag and a drop
 * session for. In the app's own views only (#dev_drag_begin). */
@interface SHDevDragSession : NSObject
@property(nonatomic) CGPoint at; /* (Screen points.) */
@property(nonatomic, copy) NSArray<UIDragItem *> *items;
@property(nonatomic, strong) id localContext;
@end

@implementation SHDevDragSession
- (CGPoint)locationInView:(UIView *)view
{
  UIWindow *window = [view isKindOfClass:UIWindow.class] ? (UIWindow *)view : view.window;
  const CGPoint in_window = [window convertPoint:_at fromWindow:nil];
  return view == window ? in_window : [view convertPoint:in_window fromView:nil];
}
- (id)localDragSession
{
  return self;
}
- (BOOL)allowsMoveOperation
{
  return YES;
}
- (BOOL)isRestrictedToDraggingApplication
{
  return NO;
}
@end

namespace blender::ed::sharit {

/* -------------------------------------------------------------------- */
/** \name The HID event under a touch event (IOKit, found at run time: iOS has no headers for it)
 * \{ */

using HidEvent = void *;
using HidCreateHand = HidEvent (*)(CFAllocatorRef, uint64_t, uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, double, double, double, double, double,
                                   Boolean, Boolean, uint32_t);
using HidCreateFinger = HidEvent (*)(CFAllocatorRef, uint64_t, uint32_t, uint32_t, uint32_t,
                                     double, double, double, double, double, Boolean, Boolean,
                                     uint32_t);
using HidAppend = void (*)(HidEvent, HidEvent, uint32_t);
/* -=S=- (sculpt, 12-20, M0) A mouse's buttons ride on its touch event as a relative pointer event
 * (UIKit reads them with `_UIEventHIDButtonMaskFromPointerEventAndChildren`): x, y, z moved, the
 * buttons held, options. */
using HidCreatePointer = HidEvent (*)(CFAllocatorRef, uint64_t, double, double, double, uint32_t,
                                      uint32_t);
using HidSetInt = void (*)(HidEvent, uint32_t, int);

static HidCreateHand hid_create_hand = nullptr;
static HidCreateFinger hid_create_finger = nullptr;
static HidAppend hid_append = nullptr;
static HidSetInt hid_set_int = nullptr;
static HidCreatePointer hid_create_pointer = nullptr;

static bool hid_load()
{
  static bool tried = false;
  if (!tried) {
    tried = true;
    hid_create_hand = HidCreateHand(dlsym(RTLD_DEFAULT, "IOHIDEventCreateDigitizerEvent"));
    hid_create_finger = HidCreateFinger(
        dlsym(RTLD_DEFAULT, "IOHIDEventCreateDigitizerFingerEvent"));
    hid_append = HidAppend(dlsym(RTLD_DEFAULT, "IOHIDEventAppendEvent"));
    hid_set_int = HidSetInt(dlsym(RTLD_DEFAULT, "IOHIDEventSetIntegerValue"));
    hid_create_pointer = HidCreatePointer(
        dlsym(RTLD_DEFAULT, "IOHIDEventCreateRelativePointerEvent"));
  }
  return hid_create_hand && hid_create_finger && hid_append && hid_set_int;
}

/* IOHIDEventTypes.h: the digitizer's transducer types, event mask bits, and the "display
 * integrated" field (digitizer event type 11, field 25). */
enum {
  HID_TRANSDUCER_HAND = 3,
  HID_MASK_RANGE = 1 << 0,
  HID_MASK_TOUCH = 1 << 1,
  HID_MASK_POSITION = 1 << 2,
  HID_FIELD_DISPLAY_INTEGRATED = (11 << 16) + 25,
};

/** -=S=- (sculpt, M0) The buttons of the mouse whose touch is being played (UIEventButtonMask);
 * -1: the touches are fingers or the Pencil. */
static int g_pointer_buttons = -1;
/** What UIKit made of the last mouse event (for the answer): its buttonMask, and the touch's type. */
static long g_pointer_seen_mask = -1;
static long g_pointer_seen_type = -1;

/** One hand event with a finger event per touch (to be released by the caller). */
static HidEvent hid_event_for(NSArray<UITouch *> *touches)
{
  const uint64_t stamp = mach_absolute_time();
  /* -=S=- (sculpt, 12-22, M0) A digitizer's touch, the hand's or a finger's, reads as the primary
   * button in the event's buttonMask: a mouse's touch without its primary button (a right or a
   * middle click) is in range, not touching, so the mask is the pointer event's alone. */
  const bool no_primary = g_pointer_buttons >= 0 && !(g_pointer_buttons & 1);
  HidEvent hand = hid_create_hand(kCFAllocatorDefault, stamp, HID_TRANSDUCER_HAND, 0, 0,
                                  no_primary ? HID_MASK_RANGE : HID_MASK_TOUCH, 0, 0, 0, 0, 0, 0,
                                  no_primary, !no_primary, 0);
  hid_set_int(hand, HID_FIELD_DISPLAY_INTEGRATED, 1);
  uint32_t index = 0;
  for (UITouch *touch in touches) {
    index++;
    const bool moved = touch.phase == UITouchPhaseMoved || touch.phase == UITouchPhaseStationary;
    const bool down = !(touch.phase == UITouchPhaseEnded || touch.phase == UITouchPhaseCancelled);
    const CGPoint at = [touch locationInView:touch.window];
    const bool touching = down && !no_primary;
    HidEvent finger = hid_create_finger(kCFAllocatorDefault, stamp, index, 2,
                                        moved ? HID_MASK_POSITION :
                                                (HID_MASK_RANGE | HID_MASK_TOUCH),
                                        at.x, at.y, 0, 0, 0, down, touching, 0);
    hid_set_int(finger, HID_FIELD_DISPLAY_INTEGRATED, 1);
    hid_append(hand, finger, 0);
    CFRelease(finger);
  }
  if (g_pointer_buttons >= 0 && hid_create_pointer) {
    /* -=S=- (sculpt, M0) A mouse's touch: the buttons it holds (none at its release). */
    const bool held = touches.count > 0 && touches.firstObject.phase != UITouchPhaseEnded &&
                      touches.firstObject.phase != UITouchPhaseCancelled;
    HidEvent pointer = hid_create_pointer(
        kCFAllocatorDefault, stamp, 0.0, 0.0, 0.0, held ? uint32_t(g_pointer_buttons) : 0u, 0);
    if (pointer) {
      hid_append(hand, pointer, 0);
      CFRelease(pointer);
    }
  }
  return hand;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Windows and answers
 * \{ */

/** Every shown window, the topmost first (as UIKit looks for a touch's window). */
static NSArray<UIWindow *> *shown_windows()
{
  NSMutableArray<UIWindow *> *out = [NSMutableArray array];
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if (![scene isKindOfClass:UIWindowScene.class]) {
      continue;
    }
    for (UIWindow *w in ((UIWindowScene *)scene).windows) {
      if (!w.hidden && w.alpha > 0.01) {
        [out addObject:w];
      }
    }
  }
  /* A stable sort: among windows of one level the later one is above. */
  NSArray<UIWindow *> *order = [out copy];
  [out sortUsingComparator:^NSComparisonResult(UIWindow *a, UIWindow *b) {
    if (a.windowLevel != b.windowLevel) {
      return a.windowLevel > b.windowLevel ? NSOrderedAscending : NSOrderedDescending;
    }
    const NSUInteger ia = [order indexOfObjectIdenticalTo:a];
    const NSUInteger ib = [order indexOfObjectIdenticalTo:b];
    return ia > ib ? NSOrderedAscending : (ia < ib ? NSOrderedDescending : NSOrderedSame);
  }];
  return out;
}

/** The view a touch at `screen_point` reaches, and its window. */
static UIView *view_at(const CGPoint screen_point, UIWindow **r_window)
{
  for (UIWindow *w in shown_windows()) {
    if (!w.userInteractionEnabled) {
      continue;
    }
    const CGPoint local = [w convertPoint:screen_point fromWindow:nil];
    if (UIView *hit = [w hitTest:local withEvent:nil]) {
      if (r_window) {
        *r_window = w;
      }
      return hit;
    }
  }
  return nil;
}

static NSString *documents()
{
  return [NSString stringWithUTF8String:documents_dir().c_str()];
}

/** What a button is, for #dev_bench_popup_refused: "" for the kinds every native view takes. */
static std::string refused_part(const ui::Button &but)
{
  const bool own = but.rnaprop != nullptr;
  switch (but.type) {
    case ui::ButtonType::Label:
    case ui::ButtonType::Sepr:
    case ui::ButtonType::SeprLine:
    case ui::ButtonType::SeprSpacer:
    case ui::ButtonType::Image:
    case ui::ButtonType::Decorator:
      return "";
    case ui::ButtonType::But:
      return but.optype ? std::string("an operator's button (") + but.optype->idname + ")" :
             own        ? "a setting as a button" :
                          "";
    case ui::ButtonType::Roundbox:
      return "a box";
    case ui::ButtonType::Checkbox:
    case ui::ButtonType::CheckboxN:
      return own ? "" : "a check box that is no setting";
    case ui::ButtonType::Text:
    case ui::ButtonType::TextBox:
      return own ? "" : "a text field that is no setting";
    case ui::ButtonType::SearchMenu:
      return own ? "a search field" : "a search field that is no setting";
    case ui::ButtonType::Block:
      return "a picker drawn by code";
    case ui::ButtonType::Popover:
    case ui::ButtonType::Pulldown:
      return "a menu or popover button";
    case ui::ButtonType::ListBox:
    case ui::ButtonType::ListRow:
    case ui::ButtonType::ViewItem:
      return "a list";
    case ui::ButtonType::PreviewTile:
      return "a preview";
    default:
      return own ? "" : "button type " + std::to_string(int(but.type));
  }
}

void dev_bench_popup_refused(const ui::Block &block)
{
  if (U.interface_style.style != USER_INTERFACE_STYLE_TOUCH) {
    return;
  }
  std::string op, title;
  std::set<std::string> parts;
  int pushes = 0;
  for (const std::unique_ptr<ui::Button> &but : block.buttons_ptrs) {
    if (title.empty() && but->type == ui::ButtonType::Label) {
      title = but->str;
    }
    if (op.empty() && but->rnaprop && but->rnapoin.type &&
        RNA_struct_is_a(but->rnapoin.type, RNA_OperatorProperties))
    {
      op = RNA_struct_identifier(but->rnapoin.type);
    }
    if (but->type == ui::ButtonType::But && but->optype == nullptr && but->rnaprop == nullptr) {
      pushes++;
    }
    const std::string part = refused_part(*but);
    if (!part.empty()) {
      parts.insert(part);
    }
  }
  if (block.flag & ui::BLOCK_MOVEMOUSE_QUIT) {
    parts.insert("closes when the pointer leaves");
  }
  std::string line = block.name + " | " + (op.empty() ? "\"" + title + "\"" : op) + " | " +
                     std::to_string(pushes) + " buttons of its own";
  for (const std::string &part : parts) {
    line += ", " + part;
  }
  std::replace(line.begin(), line.end(), '\n', ' ');
  std::ofstream(documents_dir() + "/run/sharit_popups_refused.txt", std::ios::app) << line << "\n";
}

static void write_answer(NSString *name, NSString *text)
{
  NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
  [NSFileManager.defaultManager createDirectoryAtPath:dir
                          withIntermediateDirectories:YES
                                           attributes:nil
                                                error:nil];
  [text writeToFile:[dir stringByAppendingPathComponent:name]
         atomically:YES
           encoding:NSUTF8StringEncoding
              error:nil];
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Touch scripts
 * \{ */

struct Sample {
  int ms;
  int finger;
  char phase; /* 'b', 'm', 'e', 'c' */
  CGPoint at;
  /** 0 to 1 for the Apple Pencil; negative: a finger (or, after the begin sample, unchanged). */
  double pressure = -1.0;
  /** -=S=- (sculpt, M0) A mouse's touch: the buttons held (UIEventButtonMask: 1 primary, 2
   * secondary, 4 the third); negative: not a mouse. */
  int buttons = -1;
};

/** The Pencil's full force, as iPads report it. */
static const CGFloat PENCIL_MAX_FORCE = 4.1667;

struct TouchPlay {
  std::vector<Sample> samples;
  size_t next = 0;
  std::string token;
  double started = 0.0;
  int events = 0;
  std::string first_hit;
  /** A finger's touch was taken over by UIKit's drag (the lift): the script ends there, or carries
   * the drag on itself (#dev_drag_begin). */
  bool lifted = false;
  /** (interface, 12-24) When a popover was first seen up, and when it was gone again, while the
   * script ran (ms from its start; -1: not seen). */
  int popover_up = -1, popover_gone = -1;
  /** (interface, 12-24) The view and the place each finger went down on. */
  std::map<int, std::pair<__weak UIView *, CGPoint>> began;
};

static TouchPlay g_play;
static bool g_playing = false;
static NSMutableDictionary<NSNumber *, UITouch *> *g_fingers = nil;
/* For tap counts (a double tap is two taps close in time and place). */
static double g_last_end_time = 0.0;
static CGPoint g_last_end_at = {0, 0};
static NSUInteger g_last_tap_count = 0;
/* -=S=- (editors, 12-16) #dev_bench_orbit's line: when a script's end sample was really sent
 * (the touch's own time stamp is the script's, not the clock's), the on-screen stick's lift as
 * the app handled it, and the controller orbit's last step. */
static double g_end_sent = 0.0;
static double g_stick_lift = 0.0;
static double g_orbit_last = 0.0;
static bool g_stick_lift_waits = false;
static int g_steps_after_lift = 0;
static bool g_orbit_this_turn = false;

/** -=S=- (interface, 12-24, rule 46) The drag the script carries on: the finger, the drag's
 * interaction, the drop's under the finger, and whether it has moved beyond the slop. */
struct DevDrag {
  int finger = -1;
  SHDevDragSession *session = nil;
  UIDragInteraction *drag = nil;
  UIDropInteraction *drop = nil;
  CGPoint from = {0, 0};
  bool moved = false;
  bool dropped = false;
};
static DevDrag g_dev_drag;

/** The nearest interaction of `cls` at `view` or above it whose delegate is a class of the app's
 * (UIKit's own lists have theirs, which take no made session). */
static id dev_interaction(UIView *view, Class cls, bool (^takes)(id interaction))
{
  for (UIView *v = view; v != nil; v = v.superview) {
    for (id<UIInteraction> i in v.interactions) {
      if ([(NSObject *)i isKindOfClass:cls]) {
        id delegate = [(id)i delegate];
        if (delegate != nil &&
            [NSBundle bundleForClass:[delegate class]] == NSBundle.mainBundle && takes(i))
        {
          return i;
        }
      }
    }
  }
  return nil;
}

/** The lifted finger's drag, taken on by the script. False: nothing of the app's drags there. */
static bool dev_drag_begin(const int finger)
{
  const auto began = g_play.began.find(finger);
  if (began == g_play.began.end()) {
    return false;
  }
  SHDevDragSession *session = [[SHDevDragSession alloc] init];
  session.at = began->second.second;
  __block NSArray<UIDragItem *> *items = nil;
  UIDragInteraction *drag = dev_interaction(
      began->second.first, UIDragInteraction.class, ^bool(id i) {
        items = [[i delegate] dragInteraction:i itemsForBeginningSession:(id)session];
        return items.count > 0;
      });
  if (drag == nil) {
    return false;
  }
  session.items = items;
  g_dev_drag = DevDrag();
  g_dev_drag.finger = finger;
  g_dev_drag.session = session;
  g_dev_drag.drag = drag;
  g_dev_drag.from = session.at;
  /* (UIKit's own drag of the row ends here: it has no finger to follow.) */
  drag.enabled = NO;
  drag.enabled = YES;
  return true;
}

/** The delegates' calls as UIKit makes them: the drag begins once the finger is 10 pt away, the
 * drop interaction under the finger is asked at each move, and has the drop at the lift. */
static void dev_drag_sample(const CGPoint at, const char phase)
{
  DevDrag &d = g_dev_drag;
  id<UIDragInteractionDelegate> from = d.drag.delegate;
  id<UIDragSession, UIDropSession> session = (id)d.session;
  d.session.at = at;
  if (phase == 'm') {
    if (!d.moved) {
      if (hypot(at.x - d.from.x, at.y - d.from.y) <= 10.0) {
        return;
      }
      d.moved = true;
      if ([from respondsToSelector:@selector(dragInteraction:sessionWillBegin:)]) {
        [from dragInteraction:d.drag sessionWillBegin:session];
      }
    }
    if ([from respondsToSelector:@selector(dragInteraction:sessionDidMove:)]) {
      [from dragInteraction:d.drag sessionDidMove:session];
    }
    UIDropInteraction *under = dev_interaction(
        view_at(at, nullptr), UIDropInteraction.class, ^bool(id i) {
          id<UIDropInteractionDelegate> to = [i delegate];
          return ![to respondsToSelector:@selector(dropInteraction:canHandleSession:)] ||
                 [to dropInteraction:i canHandleSession:session];
        });
    if (d.drop != nil && d.drop != under) {
      id<UIDropInteractionDelegate> to = d.drop.delegate;
      if ([to respondsToSelector:@selector(dropInteraction:sessionDidExit:)]) {
        [to dropInteraction:d.drop sessionDidExit:session];
      }
    }
    d.drop = under;
    d.dropped = false;
    if (under != nil) {
      id<UIDropInteractionDelegate> to = under.delegate;
      if ([to respondsToSelector:@selector(dropInteraction:sessionDidUpdate:)]) {
        const UIDropOperation op = [to dropInteraction:under sessionDidUpdate:session].operation;
        d.dropped = op == UIDropOperationCopy || op == UIDropOperationMove;
      }
    }
    return;
  }
  id<UIDropInteractionDelegate> to = d.drop.delegate;
  const bool drops = phase == 'e' && d.moved && d.dropped;
  if (drops && [to respondsToSelector:@selector(dropInteraction:performDrop:)]) {
    [to dropInteraction:d.drop performDrop:session];
  }
  if ([to respondsToSelector:@selector(dropInteraction:sessionDidEnd:)]) {
    [to dropInteraction:d.drop sessionDidEnd:session];
  }
  if ([from respondsToSelector:@selector(dragInteraction:session:didEndWithOperation:)]) {
    [from dragInteraction:d.drag
                    session:session
        didEndWithOperation:drops ? UIDropOperationMove : UIDropOperationCancel];
  }
  d = DevDrag();
}

static void play_finish(const std::string &error)
{
  g_playing = false;
  if (g_dev_drag.finger >= 0) {
    dev_drag_sample(g_dev_drag.session.at, 'c');
  }
  /* A script that stopped half way leaves no finger down. */
  if (g_fingers.count > 0) {
    UIEvent *event = [UIApplication.sharedApplication _touchesEvent];
    [event _clearTouches];
    NSArray<UITouch *> *touches = g_fingers.allValues;
    for (UITouch *touch in touches) {
      [touch setPhase:UITouchPhaseCancelled];
      [touch setTimestamp:NSProcessInfo.processInfo.systemUptime];
    }
    HidEvent hid = hid_event_for(touches);
    [event _setHIDEvent:hid];
    for (UITouch *touch in touches) {
      [touch _setHidEvent:hid];
      [event _addTouch:touch forDelayedDelivery:NO];
    }
    [UIApplication.sharedApplication sendEvent:event];
    CFRelease(hid);
    [g_fingers removeAllObjects];
  }
  NSString *text = error.empty() ?
                       [NSString stringWithFormat:@"done %s events=%d hit=%s%s popover=%d,%d%@\n",
                                                  g_play.token.c_str(),
                                                  g_play.events,
                                                  g_play.first_hit.c_str(),
                                                  g_play.lifted ? " lifted=1" : "",
                                                  g_play.popover_up,
                                                  g_play.popover_gone,
                                                  g_pointer_seen_type >= 0 ?
                                                      [NSString stringWithFormat:
                                                                    @" mask=%ld type=%ld",
                                                                    g_pointer_seen_mask,
                                                                    g_pointer_seen_type] :
                                                      @""] :
                       [NSString stringWithFormat:@"error %s %s\n",
                                                  g_play.token.c_str(),
                                                  error.c_str()];
  write_answer(@"sharit_touch.txt", text);
}

/** The samples of one moment, as one event. False (with `r_error`): the script cannot go on. */
static bool play_group(const size_t begin, const size_t end, std::string &r_error)
{
  if (g_fingers == nil) {
    g_fingers = [NSMutableDictionary dictionary];
  }
  /* A made touch carries the time the script gives it, as a real touch carries the time the
   * finger moved: not the time this turn of the run loop got to it (a held main thread would
   * put two taps further apart than they were made). The same clock as the system's uptime. */
  const NSTimeInterval now = g_play.started + double(g_play.samples[begin].ms) / 1000.0;
  NSMutableSet<NSNumber *> *changed = [NSMutableSet set];
  NSMutableArray<NSNumber *> *lifted = [NSMutableArray array];
  for (size_t i = begin; i < end; i++) {
    const Sample &s = g_play.samples[i];
    NSNumber *key = @(s.finger);
    if (s.finger == g_dev_drag.finger) {
      dev_drag_sample(s.at, s.phase);
      continue;
    }
    UITouch *touch = g_fingers[key];
    if (s.phase == 'b') {
      if (touch != nil) {
        r_error = "finger " + std::to_string(s.finger) + " is already down";
        return false;
      }
      UIWindow *window = nil;
      UIView *hit = view_at(s.at, &window);
      if (hit == nil) {
        r_error = "no view takes a touch at " + std::to_string(int(s.at.x)) + "," +
                  std::to_string(int(s.at.y));
        return false;
      }
      const CGPoint local = [window convertPoint:s.at fromWindow:nil];
      touch = [[UITouch alloc] init];
      [touch setWindow:window]; /* First: it clears other values. */
      [touch _setLocationInWindow:local resetPrevious:YES];
      [touch setView:hit];
      [touch setPhase:UITouchPhaseBegan];
      NSUInteger taps = 1;
      if (g_fingers.count == 0 && now - g_last_end_time < 0.35 &&
          hypot(s.at.x - g_last_end_at.x, s.at.y - g_last_end_at.y) < 30.0)
      {
        taps = g_last_tap_count + 1;
      }
      [touch setTapCount:taps];
      if (s.pressure >= 0.0 && [touch respondsToSelector:@selector(_setType:)] &&
          [touch respondsToSelector:@selector(_setPressure:resetPrevious:)])
      {
        [touch _setType:UITouchTypePencil];
        if ([touch respondsToSelector:@selector(_setMaximumPossiblePressure:)]) {
          [touch _setMaximumPossiblePressure:PENCIL_MAX_FORCE];
        }
        if ([touch respondsToSelector:@selector(_setAltitudeAngle:)]) {
          [touch _setAltitudeAngle:M_PI / 3.0];
        }
        [touch _setPressure:s.pressure * PENCIL_MAX_FORCE resetPrevious:YES];
      }
      if (s.buttons >= 0 && [touch respondsToSelector:@selector(_setType:)]) {
        /* -=S=- (sculpt, M0) A mouse's (or a trackpad's click's) touch, as UIKit makes one. */
        [touch _setType:UITouchTypeIndirectPointer];
        if ([touch respondsToSelector:@selector(_setIsPointerTouch:)]) {
          [touch _setIsPointerTouch:YES];
        }
        [touch setTapCount:1];
        g_pointer_buttons = s.buttons;
      }
      if ([touch respondsToSelector:@selector(_setIsTapToClick:)]) {
        [touch _setIsTapToClick:NO];
      }
      if ([touch respondsToSelector:@selector(_setIsFirstTouchForView:)]) {
        [touch _setIsFirstTouchForView:YES];
      }
      if ([touch respondsToSelector:@selector(setIsTap:)]) {
        [touch setIsTap:YES];
      }
      if ([touch respondsToSelector:@selector(setGestureView:)]) {
        [touch setGestureView:hit];
      }
      g_fingers[key] = touch;
      g_play.began[s.finger] = {hit, s.at};
      if (g_play.first_hit.empty()) {
        g_play.first_hit = NSStringFromClass(hit.class).UTF8String;
      }
    }
    else {
      if (touch == nil) {
        r_error = "finger " + std::to_string(s.finger) + " is not down";
        return false;
      }
      if (touch.window == nil) {
        if (touch.phase == UITouchPhaseCancelled) {
          /* UIKit's drag took the touch over (its lift): what follows is the system's own drag,
           * which no made touch can carry. The script carries it on through our own delegates, or
           * ends here, done, saying so. */
          [g_fingers removeObjectForKey:key];
          g_play.lifted = true;
          if (dev_drag_begin(s.finger)) {
            dev_drag_sample(s.at, s.phase);
            continue;
          }
          r_error = "";
          return false;
        }
        r_error = "the touched window went away";
        return false;
      }
      const CGPoint local = [touch.window convertPoint:s.at fromWindow:nil];
      [touch _setLocationInWindow:local resetPrevious:NO];
      if (s.buttons >= 0) {
        /* -=S=- (editors, 12-23) The buttons held at this moment: a press can change them (the right
         * one pressed in a left drag). They stayed as they were at the touch's start. */
        g_pointer_buttons = s.buttons;
      }
      if (touch.type == UITouchTypePencil) {
        /* The Pencil lifts with no force; else the force given, or as it was. */
        if (s.phase != 'm') {
          [touch _setPressure:0.0 resetPrevious:NO];
        }
        else if (s.pressure >= 0.0) {
          [touch _setPressure:s.pressure * PENCIL_MAX_FORCE resetPrevious:NO];
        }
      }
      [touch setPhase:(s.phase == 'm' ? UITouchPhaseMoved :
                       s.phase == 'e' ? UITouchPhaseEnded :
                                        UITouchPhaseCancelled)];
      if (s.phase != 'm') {
        [lifted addObject:key];
        g_end_sent = CACurrentMediaTime();
        if (g_fingers.count == 1) {
          g_last_end_time = now;
          g_last_end_at = s.at;
          g_last_tap_count = touch.tapCount;
        }
      }
    }
    [touch setTimestamp:now];
    [changed addObject:key];
  }
  /* The fingers that stayed where they were are part of the event too. */
  for (NSNumber *key in g_fingers) {
    if (![changed containsObject:key]) {
      [g_fingers[key] setPhase:UITouchPhaseStationary];
      [g_fingers[key] setTimestamp:now];
    }
  }
  if (g_fingers.count == 0) {
    return true; /* (Only the drag the script carries on: no touch is left to send.) */
  }
  NSArray<UITouch *> *touches = g_fingers.allValues;
  UIEvent *event = [UIApplication.sharedApplication _touchesEvent];
  [event _clearTouches];
  HidEvent hid = hid_event_for(touches);
  [event _setHIDEvent:hid];
  for (UITouch *touch in touches) {
    [touch _setHidEvent:hid];
    [event _addTouch:touch forDelayedDelivery:NO];
  }
  [UIApplication.sharedApplication sendEvent:event];
  CFRelease(hid);
  if (g_pointer_buttons >= 0 && touches.count > 0) {
    if (touches.firstObject.phase == UITouchPhaseBegan) {
      g_pointer_seen_mask = long(event.buttonMask);
      g_pointer_seen_type = long(touches.firstObject.type);
    }
  }
  g_play.events++;
  for (NSNumber *key in lifted) {
    [g_fingers removeObjectForKey:key];
  }
  return true;
}

/** One moment of the script per turn of the run loop, when its time has come. */
static void play_step()
{
  if (g_play.next >= g_play.samples.size()) {
    play_finish("");
    return;
  }
  const double elapsed_ms = (CACurrentMediaTime() - g_play.started) * 1000.0;
  if (SKPopover.currentContent != nil) {
    g_play.popover_up = g_play.popover_up < 0 ? int(elapsed_ms) : g_play.popover_up;
    g_play.popover_gone = -1;
  }
  else if (g_play.popover_up >= 0 && g_play.popover_gone < 0) {
    g_play.popover_gone = int(elapsed_ms);
  }
  const int ms = g_play.samples[g_play.next].ms;
  if (elapsed_ms < ms) {
    return;
  }
  size_t end = g_play.next;
  while (end < g_play.samples.size() && g_play.samples[end].ms == ms) {
    end++;
  }
  std::string error;
  @try {
    if (!play_group(g_play.next, end, error)) {
      play_finish(error);
      return;
    }
  }
  @catch (NSException *e) {
    play_finish(std::string("exception ") + (e.reason.UTF8String ?: "?"));
    return;
  }
  g_play.next = end;
  if (g_play.next >= g_play.samples.size()) {
    play_finish("");
  }
}

/* -------------------------------------------------------------------- */
/** \name A pane's opening, timed
 *
 * -=S=- (interface, 12-23, the user: the N Panel and Add-ons panes "fade in slowly"; "I want
 * them all to be pretty snappy") `Documents/sharit_pane_watch_request`: `id <token>`, then
 * `arm <what>` (`view:<accessibility identifier>`, a pane of ours) or `result`.
 * -=S=- (usd, 12-23) Also `class:<name>`, the
 * most shown view of an Objective-C class (the kit's popovers have no identifier); `drawer:any`,
 * the drawer's editor drawn; `drawer:changed`, the same with another editor than at the arm; and
 * `gone:<any of these>`, how much of it has gone (a close). Armed, every display frame reads the
 * pane: a view's on-screen opacity (its layers' and their parents', as drawn: the presentation
 * layers); the first touch sent after the
 * arm is the tap's time. The answer, `run/sharit_pane_watch.txt`: `done <token> armed`, or `done
 * <token> tap=<ms> first=<ms> full=<ms>` (from the arm; -1: not yet), first the first frame any
 * of it shows, full the first it shows whole.
 * \{ */

struct PaneWatch {
  bool armed = false;
  std::string what;
  double armed_at = 0.0, tap = -1.0, first = -1.0, full = -1.0;
  std::string drawer_was; /* (usd, 12-23) The drawer's editor when armed (`drawer:changed`). */
};
static PaneWatch g_pane_watch;

static UIView *pane_watch_view(UIView *v, NSString *ident)
{
  if (v.hidden) {
    return nil; /* (A kept Properties host, hidden: another one may show the same section.) */
  }
  if ([v.accessibilityIdentifier isEqualToString:ident]) {
    return v;
  }
  for (UIView *sub in v.subviews) {
    if (UIView *found = pane_watch_view(sub, ident)) {
      return found;
    }
  }
  return nil;
}

/** -=S=- (usd, 12-23) How much of `v` shows, 0 to 1: its layers' and their parents' opacity, as
 * drawn. */
static float pane_watch_opacity(UIView *v)
{
  if (v == nil || v.window == nil || v.bounds.size.width < 1.0) {
    return 0.0f;
  }
  float opacity = 1.0f;
  for (UIView *u = v; u != nil; u = u.superview) {
    /* (-=S=- interface, 12-23: none until the view's first frame is on screen. Its model layer has
     * the opacity an animation ends at, and once read as whole at the first frame.) */
    CALayer *shown = u.layer.presentationLayer;
    if (shown == nil) {
      return 0.0f;
    }
    if (u.hidden || shown.hidden) {
      return 0.0f;
    }
    opacity *= shown.opacity;
  }
  return opacity;
}

static float pane_watch_class(UIView *v, Class cls)
{
  float best = [v isKindOfClass:cls] ? pane_watch_opacity(v) : 0.0f;
  for (UIView *sub in v.subviews) {
    best = std::max(best, pane_watch_class(sub, cls));
  }
  return best;
}

/** The drawer's editor: its area, space type, `ui_type` and node tree in one string; "" with none,
 * or with \a drawn while the drawer is closed or the editor has still to draw. */
static std::string pane_watch_drawer(const bool drawn)
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  ScrArea *area = screen ? frame_drawer_area(screen, nullptr) : nullptr;
  ARegion *region = area ? BKE_area_find_region_type(area, RGN_TYPE_WINDOW) : nullptr;
  if (region == nullptr ||
      (drawn && !(frame_drawer_open() && BLI_rcti_size_x(&region->winrct) > 0 &&
                  region->runtime->visible && region->runtime->do_draw == 0)))
  {
    return "";
  }
  /* (The Timeline and the Dope Sheet share a space type, the node editors a `ui_type` group.) */
  PointerRNA ptr = RNA_pointer_create_discrete(&screen->id, RNA_Area, area);
  PropertyRNA *prop = RNA_struct_find_property(&ptr, "ui_type");
  char head[96];
  snprintf(head,
           sizeof(head),
           "%p/%d/%d/",
           static_cast<void *>(area),
           int(area->spacetype),
           prop ? RNA_property_enum_get(&ptr, prop) : -1);
  const SpaceNode *snode = area->spacetype == SPACE_NODE ?
                               reinterpret_cast<const SpaceNode *>(area->spacedata.first()) :
                               nullptr;
  return std::string(head) + (snode ? snode->tree_idname : "");
}

/** How much of `what` shows, 0 to 1. */
static float pane_watch_shown(const std::string &what)
{
  if (what.rfind("gone:", 0) == 0) {
    return 1.0f - pane_watch_shown(what.substr(5));
  }
  if (what == "drawer:any" || what == "drawer:changed") {
    const std::string now = pane_watch_drawer(true);
    return (now.empty() || (what == "drawer:changed" && now == g_pane_watch.drawer_was)) ? 0.0f :
                                                                                          1.0f;
  }
  if (what.rfind("class:", 0) == 0) {
    Class cls = NSClassFromString([NSString stringWithUTF8String:what.c_str() + 6]);
    float best = 0.0f;
    for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
      if (cls != nil && [scene isKindOfClass:UIWindowScene.class]) {
        for (UIWindow *w in ((UIWindowScene *)scene).windows) {
          best = std::max(best, pane_watch_class(w, cls));
        }
      }
    }
    return best;
  }
  if (what.rfind("view:", 0) == 0) {
    NSString *ident = [NSString stringWithUTF8String:what.c_str() + 5];
    for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
      if (![scene isKindOfClass:UIWindowScene.class]) {
        continue;
      }
      for (UIWindow *w in ((UIWindowScene *)scene).windows) {
        UIView *v = pane_watch_view(w, ident);
        if (v == nil || v.bounds.size.width < 1.0) {
          continue;
        }
        float opacity = 1.0f;
        for (UIView *u = v; u != nil; u = u.superview) {
          CALayer *shown = u.layer.presentationLayer; /* (nil: as #pane_watch_opacity.) */
          if (shown == nil || u.hidden || shown.hidden) {
            opacity = 0.0f;
            break;
          }
          opacity *= shown.opacity;
        }
        return opacity;
      }
    }
    return 0.0f;
  }
  return 0.0f;
}

}  // namespace blender::ed::sharit

@interface SHPaneWatchTicker : NSObject
@end

@implementation SHPaneWatchTicker
- (void)tick:(CADisplayLink *)link
{
  using namespace blender::ed::sharit;
  if (!g_pane_watch.armed) {
    [link invalidate];
    return;
  }
  const double ms = (CACurrentMediaTime() - g_pane_watch.armed_at) * 1000.0;
  if (g_pane_watch.tap < 0.0) {
    return; /* (Nothing counts before the tap.) */
  }
  const float shown = pane_watch_shown(g_pane_watch.what);
  if (g_pane_watch.first < 0.0 && shown > 0.01f) {
    g_pane_watch.first = ms;
  }
  if (g_pane_watch.full < 0.0 && shown > 0.99f) {
    g_pane_watch.full = ms;
  }
  if (g_pane_watch.full >= 0.0 || ms > 3000.0) {
    g_pane_watch.armed = false;
    [link invalidate];
  }
}
@end

namespace blender::ed::sharit {

static void pane_watch_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSString *answer = nil;
  NSCharacterSet *lines = NSCharacterSet.newlineCharacterSet;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:lines]) {
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"arm "]) {
      g_pane_watch = PaneWatch();
      g_pane_watch.what = [line substringFromIndex:4].UTF8String;
      g_pane_watch.armed = true;
      g_pane_watch.armed_at = CACurrentMediaTime();
      g_pane_watch.drawer_was = pane_watch_drawer(false);
      static SHPaneWatchTicker *ticker = [[SHPaneWatchTicker alloc] init];
      CADisplayLink *link = [CADisplayLink displayLinkWithTarget:ticker
                                                        selector:@selector(tick:)];
      [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
      answer = @"armed";
    }
    else if ([line isEqualToString:@"result"]) {
      answer = [NSString stringWithFormat:@"tap=%.0f first=%.0f full=%.0f",
                                          g_pane_watch.tap,
                                          g_pane_watch.first,
                                          g_pane_watch.full];
    }
  }
  write_answer(@"sharit_pane_watch.txt",
               [NSString stringWithFormat:@"done %@ %@\n", token, answer ?: @"none"]);
}

/** \} */

static void touch_request_read(NSString *path)
{
  if (g_pane_watch.armed && g_pane_watch.tap < 0.0) { /* -=S=- (interface, 12-23) */
    g_pane_watch.tap = (CACurrentMediaTime() - g_pane_watch.armed_at) * 1000.0;
  }
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  g_play = TouchPlay();
  g_pointer_buttons = -1;
  g_pointer_seen_mask = -1;
  g_pointer_seen_type = -1;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet
                                                                        .newlineCharacterSet])
  {
    NSArray<NSString *> *parts = [[line
        stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (parts.count == 2 && [parts[0] isEqualToString:@"id"]) {
      g_play.token = parts[1].UTF8String;
    }
    else if ((parts.count == 5 || parts.count == 6) && parts[2].length == 1) {
      Sample s;
      s.ms = parts[0].intValue;
      s.finger = parts[1].intValue;
      s.phase = char([parts[2] characterAtIndex:0]);
      s.at = CGPointMake(parts[3].doubleValue, parts[4].doubleValue);
      if (parts.count == 6 && [parts[5] hasPrefix:@"p"]) {
        /* -=S=- (sculpt, M0) `p<buttons>`: a mouse's touch holding those buttons. */
        s.buttons = std::max(0, [parts[5] substringFromIndex:1].intValue);
      }
      else if (parts.count == 6) {
        s.pressure = std::clamp(parts[5].doubleValue, 0.0, 1.0);
      }
      if (strchr("bmec", s.phase) == nullptr) {
        g_play.samples.clear();
        break;
      }
      g_play.samples.push_back(s);
    }
    else if (parts.count > 1) {
      g_play.samples.clear();
      break;
    }
  }
  std::stable_sort(g_play.samples.begin(), g_play.samples.end(), [](const Sample &a, const Sample &b) {
    return a.ms < b.ms;
  });
  UIApplication *app = UIApplication.sharedApplication;
  UITouch *probe = [[UITouch alloc] init];
  if (g_play.samples.empty()) {
    play_finish("the script has no samples or a line that cannot be read");
  }
  else if (!hid_load()) {
    play_finish("IOKit's touch event functions were not found");
  }
  else if (![app respondsToSelector:@selector(_touchesEvent)] ||
           ![probe respondsToSelector:@selector(_setLocationInWindow:resetPrevious:)] ||
           ![probe respondsToSelector:@selector(_setHidEvent:)] ||
           ![probe respondsToSelector:@selector(setWindow:)] ||
           ![probe respondsToSelector:@selector(setView:)] ||
           ![probe respondsToSelector:@selector(setPhase:)])
  {
    play_finish("this iOS has no way to make a touch (UIKit's private setters are gone)");
  }
  else {
    g_playing = true;
    g_play.started = CACurrentMediaTime();
  }
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The view list
 * \{ */

static NSArray *rect_list(const CGRect r)
{
  if (CGRectIsNull(r)) {
    return @[ @0, @0, @0, @0 ];
  }
  auto round1 = [](const CGFloat v) { return @(std::round(v * 10.0) / 10.0); };
  return @[ round1(r.origin.x), round1(r.origin.y), round1(r.size.width), round1(r.size.height) ];
}

static NSString *view_text(UIView *view)
{
  if ([view isKindOfClass:UILabel.class]) {
    return ((UILabel *)view).text;
  }
  if ([view isKindOfClass:UITextField.class]) {
    return ((UITextField *)view).text;
  }
  if ([view isKindOfClass:UITextView.class]) {
    return ((UITextView *)view).text;
  }
  if ([view isKindOfClass:UIButton.class]) {
    UIButton *button = (UIButton *)view;
    return button.currentTitle ?: button.configuration.title;
  }
  if ([view isKindOfClass:UISegmentedControl.class]) {
    UISegmentedControl *seg = (UISegmentedControl *)view;
    if (seg.selectedSegmentIndex >= 0) {
      return [seg titleForSegmentAtIndex:seg.selectedSegmentIndex];
    }
  }
  return nil;
}

/** `clip`: the part of the screen the view's ancestors let through (screen points). */
static void views_walk(UIView *view,
                       const int window_index,
                       const int parent,
                       const CGRect clip,
                       NSMutableArray *out)
{
  if (view.hidden || view.alpha < 0.01 || out.count >= 30000) {
    return;
  }
  const CGRect frame = [view convertRect:view.bounds toView:nil];
  const CGRect screen = view.window ? [view.window convertRect:frame toWindow:nil] : frame;
  const CGRect visible = CGRectIntersection(screen, clip);
  const int index = int(out.count);
  NSMutableDictionary *entry = [NSMutableDictionary dictionary];
  entry[@"i"] = @(index);
  entry[@"p"] = @(parent);
  entry[@"w"] = @(window_index);
  entry[@"c"] = NSStringFromClass(view.class);
  /* Which view it is ("the same view after the hover moved"): its address as a name, never
   * read as a pointer. */
  entry[@"a"] = [NSString stringWithFormat:@"%p", view];
  entry[@"f"] = rect_list(screen);
  /* -=S=- (interface, 12-11) The puck keeps the open puck's size around its dot (`SKPuck`): what
   * shows, and what a touch reaches (its `pointInside:`), is the circle or the dot, the bottom of
   * its `visibleFrame` (the accessory above it is a view of its own, listed by itself). Listed as
   * the whole box, the layout check counted the dot "over" Undo, Redo and the drawer's tabs in
   * the node editor, where nothing of it is (run 52). */
  CGRect shown = visible;
  if ([view isKindOfClass:SKPuck.class] && view.superview) {
    const CGRect vf = ((SKPuck *)view).visibleFrame;
    const CGFloat d = vf.size.width;
    const CGRect circle = CGRectMake(vf.origin.x, CGRectGetMaxY(vf) - d, d, d);
    const CGRect in_window = [view.superview convertRect:circle toView:nil];
    shown = CGRectIntersection(
        view.window ? [view.window convertRect:in_window toWindow:nil] : in_window, clip);
  }
  entry[@"vis"] = rect_list(shown);
  if (view.accessibilityIdentifier.length) {
    entry[@"id"] = view.accessibilityIdentifier;
  }
  /* (A label's own accessibility label is its text: listed once, as text.) */
  NSString *text = view_text(view);
  if (text.length) {
    entry[@"t"] = text;
  }
  NSString *label = view.accessibilityLabel;
  if (label.length && ![label isEqualToString:text ?: @""]) {
    entry[@"l"] = label;
  }
  NSString *value = view.accessibilityValue;
  if (value.length) {
    entry[@"v"] = value;
  }
  /* A control's state colour (keyed, driven, overridden, changed since its key...:
   * `SKPropertyState`): what a person sees as the field's tint. */
  if ([view isKindOfClass:SKControl.class] && ((SKControl *)view).propertyState != 0) {
    entry[@"ps"] = @(((SKControl *)view).propertyState);
  }
  if ([view isKindOfClass:UITextField.class]) {
    /* A text field whose text is wider than its room (it shows cut off): said, so a test knows
     * without a picture. */
    UITextField *text_field = (UITextField *)view;
    if (text_field.text.length && text_field.font != nil) {
      const CGFloat wide = ceil(
          [text_field.text sizeWithAttributes:@{NSFontAttributeName : text_field.font}].width);
      if (wide > [text_field textRectForBounds:text_field.bounds].size.width + 0.5) {
        entry[@"cut"] = @1;
      }
    }
  }
  if ([view isKindOfClass:UILabel.class]) {
    /* A label on more than one line: its lines as laid out. */
    UILabel *label_view = (UILabel *)view;
    /* (editors, 12-06: F5, the layout check) A one-line label whose text is wider than it: shown
     * cut off (its tail truncated or clipped), as a text field's "cut" above. */
    if (label_view.numberOfLines == 1 && label_view.text.length && label_view.font != nil &&
        label_view.bounds.size.width > 0.0 && !label_view.adjustsFontSizeToFitWidth &&
        ceil([label_view.text sizeWithAttributes:@{NSFontAttributeName : label_view.font}].width) >
            label_view.bounds.size.width + 0.5)
    {
      entry[@"cut"] = @1;
      /* -=S=- (editors, 12-11) Shown ending in an ellipsis (iOS's own tail truncation), not
       * clipped: the layout check lets a list row's name do so when the row says it whole. */
      if (label_view.lineBreakMode == NSLineBreakByTruncatingTail) {
        entry[@"tail"] = @1;
      }
    }
    if (label_view.numberOfLines != 1 && label_view.text.length &&
        label_view.bounds.size.height > label_view.font.lineHeight * 1.5)
    {
      NSTextStorage *storage = [[NSTextStorage alloc]
          initWithString:label_view.text
              attributes:@{NSFontAttributeName : label_view.font}];
      NSLayoutManager *manager = [[NSLayoutManager alloc] init];
      NSTextContainer *box = [[NSTextContainer alloc]
          initWithSize:CGSizeMake(label_view.bounds.size.width, CGFLOAT_MAX)];
      box.lineFragmentPadding = 0.0;
      box.lineBreakMode = label_view.lineBreakMode;
      box.maximumNumberOfLines = NSUInteger(MAX(label_view.numberOfLines, 0));
      [manager addTextContainer:box];
      [storage addLayoutManager:manager];
      NSMutableArray<NSString *> *lines = [NSMutableArray array];
      const NSRange all = [manager glyphRangeForTextContainer:box];
      [manager enumerateLineFragmentsForGlyphRange:all
                                        usingBlock:^(CGRect, CGRect, NSTextContainer *,
                                                     NSRange glyphs, BOOL *) {
                                          const NSRange chars = [manager
                                              characterRangeForGlyphRange:glyphs
                                                         actualGlyphRange:nullptr];
                                          [lines addObject:[label_view.text substringWithRange:chars]];
                                        }];
      if (lines.count > 1) {
        entry[@"lines"] = lines;
      }
      /* (F5) Its line limit reached before the text's end: the rest is cut off. */
      NSUInteger shown = 0;
      for (NSString *line in lines) {
        shown += line.length;
      }
      if (shown < [label_view.text stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet].length) {
        entry[@"cut"] = @1;
      }
    }
  }
  if (!view.userInteractionEnabled) {
    entry[@"ui"] = @0;
  }
  /* (What VoiceOver is told is selected: a list's row that is no control.) */
  if (view.accessibilityTraits & UIAccessibilityTraitSelected) {
    entry[@"sel"] = @1;
  }
  if ([view isKindOfClass:UIControl.class]) {
    UIControl *control = (UIControl *)view;
    entry[@"ctl"] = @1;
    /* (editors, 12-06: F5) The area a touch reaches it by, as its own `pointInside` says (the
     * kit widens a small control's to `SKTheme.minimumHitSize`, 44 pt, and its extra insets):
     * measured from its middle outwards in half points, for a control under 44 pt either way
     * (the layout check's "small" judges this, not the frame). Screen points: [w, h]. */
    const CGSize size = view.bounds.size;
    if (size.width > 0.0 && size.height > 0.0 && (size.width < 44.0 || size.height < 44.0)) {
      const CGPoint mid = CGPointMake(CGRectGetMidX(view.bounds), CGRectGetMidY(view.bounds));
      auto reach = [&](const CGFloat dx, const CGFloat dy, const CGFloat half) {
        CGFloat d = 0.0;
        while (d < half + 40.0 &&
               [view pointInside:CGPointMake(mid.x + dx * (d + 0.5), mid.y + dy * (d + 0.5))
                       withEvent:nil])
        {
          d += 0.5;
        }
        return d;
      };
      const CGFloat w = reach(-1, 0, size.width * 0.5) + reach(1, 0, size.width * 0.5);
      const CGFloat h = reach(0, -1, size.height * 0.5) + reach(0, 1, size.height * 0.5);
      /* (In the view's own points; the bench's screen is the same scale, no transform on
       * controls in Touch's groups.) */
      entry[@"hs"] = @[ @(w), @(h) ];
    }
    /* -=S=- (interface, 12-25, A82) Its tooltip, where nothing else names it. */
    if (control.toolTip.length && !entry[@"id"] && !entry[@"t"] && !entry[@"l"]) {
      entry[@"tip"] = control.toolTip;
    }
    if (!control.enabled) {
      entry[@"en"] = @0;
    }
    if (control.selected) {
      entry[@"sel"] = @1;
    }
    if ([view isKindOfClass:UISwitch.class]) {
      entry[@"on"] = @(((UISwitch *)view).on ? 1 : 0);
    }
    if ([view isKindOfClass:UISlider.class]) {
      entry[@"num"] = @(((UISlider *)view).value);
    }
  }
  /* -=S=- (12-09) A glass view's corner radius as drawn (the kit's read, the system's own). */
  if ([view isKindOfClass:SKGlassView.class]) {
    entry[@"cr"] = @(std::round(((SKGlassView *)view).effectiveCornerRadius * 10.0) / 10.0);
  }
  /* And a control's own glass (a button's lit or pressed shape), which the list does not walk
   * into. */
  if ([view isKindOfClass:UIControl.class]) {
    for (UIView *sub in view.subviews) {
      if ([sub isKindOfClass:SKGlassView.class]) {
        entry[@"gcr"] = @(std::round(((SKGlassView *)sub).effectiveCornerRadius * 10.0) / 10.0);
        break;
      }
    }
  }
  /* -=S=- (interface, 12-10) A pull-down's menu open now, as UIKit tells the button: that a
   * finger's tap opened it (UIKit shows the menu outside the app's views on the Mac). */
  if ([view isKindOfClass:SKPullDownButton.class]) {
    entry[@"mo"] = @(((SKPullDownButton *)view).isMenuOpen ? 1 : 0);
  }
  if ([view isKindOfClass:UIScrollView.class]) {
    UIScrollView *scroll = (UIScrollView *)view;
    entry[@"scroll"] = @[
      @(std::round(scroll.contentOffset.x)), @(std::round(scroll.contentOffset.y)),
      @(std::round(scroll.contentSize.width)), @(std::round(scroll.contentSize.height))
    ];
    /* -=S=- (sculpt, 12-24, rule 35) Whether it may show iPadOS's scroll indicators. */
    entry[@"bars"] = @[
      @(scroll.showsVerticalScrollIndicator ? 1 : 0), @(scroll.showsHorizontalScrollIndicator ? 1 : 0)
    ];
    /* And its edge lights as drawn (rule 35c): top, left, bottom, right, and what is hidden. */
    const UIEdgeInsets light = [SKScrollCue lightOf:scroll];
    const UIEdgeInsets hidden = [SKScrollCue hiddenBeyond:scroll];
    entry[@"light"] = @[ @(light.top), @(light.left), @(light.bottom), @(light.right) ];
    entry[@"hidden"] = @[ @(hidden.top), @(hidden.left), @(hidden.bottom), @(hidden.right) ];
  }
  /* Would a touch at the middle of what shows reach it? (It, a view inside it, or a control it is
   * part of.) */
  bool reached = false;
  if (!CGRectIsEmpty(visible)) {
    UIView *hit = view_at(CGPointMake(CGRectGetMidX(visible), CGRectGetMidY(visible)), nullptr);
    reached = hit != nil && ([hit isDescendantOfView:view] || [view isDescendantOfView:hit]);
  }
  entry[@"hit"] = @(reached ? 1 : 0);
  [out addObject:entry];
  const CGRect inner = (view.clipsToBounds || [view isKindOfClass:UIScrollView.class]) ? visible :
                                                                                         clip;
  for (UIView *sub in view.subviews) {
    views_walk(sub, window_index, index, inner, out);
  }
}

static void views_request_read(NSString *path)
{
  NSString *token = [[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil]
      stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSMutableArray *views = [NSMutableArray array];
  NSMutableArray *windows = [NSMutableArray array];
  int index = 0;
  UIWindow *blender = blender_window();
  for (UIWindow *w in shown_windows()) {
    const CGRect screen = [w convertRect:w.bounds toWindow:nil];
    [windows addObject:@{
      @"c" : NSStringFromClass(w.class),
      @"level" : @(w.windowLevel),
      @"f" : rect_list(screen),
      @"key" : @(w.isKeyWindow ? 1 : 0),
      @"blender" : @(w == blender ? 1 : 0),
      /* -=S=- (12-08): the light-canvas state as this window's views see it (the trait). */
      @"lc" : @([w.traitCollection valueForNSIntegerTrait:SKLightCanvasTrait.class]),
    }];
    views_walk(w, index, -1, screen, views);
    index++;
  }
  const CGRect bounds = blender ? [blender convertRect:blender.bounds toWindow:nil] : CGRectZero;
  /* -=S=- (12-09) A number that is not one (JSON refuses it, and the app stopped): 0 in its
   * place, the view and key named in the log. */
  for (NSMutableDictionary *entry in views) {
    for (NSString *key in entry.allKeys) {
      id v = entry[key];
      NSArray *list = [v isKindOfClass:NSArray.class] ? v : @[ v ];
      for (id n in list) {
        if ([n isKindOfClass:NSNumber.class] && !std::isfinite([n doubleValue])) {
          NSLog(@"SHARiT bench: view %@ %@ has %@ not a number", entry[@"c"], entry[@"a"], key);
          entry[key] = [v isKindOfClass:NSArray.class] ? @[ @0, @0, @0, @0 ] : @0;
          break;
        }
      }
    }
  }
  NSDictionary *root = @{
    @"token" : token ?: @"",
    @"screen" : rect_list(bounds),
    @"scale" : @(blender ? blender.screen.scale : 1.0),
    @"windows" : windows,
    @"views" : views,
  };
  NSData *data = [NSJSONSerialization dataWithJSONObject:root options:0 error:nil];
  NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
  [NSFileManager.defaultManager createDirectoryAtPath:dir
                          withIntermediateDirectories:YES
                                           attributes:nil
                                                error:nil];
  [data writeToFile:[dir stringByAppendingPathComponent:@"sharit_views.json"] atomically:YES];
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The frame recorder
 *
 * Where views are in every frame of a change, not only before and after it (a bar that jumps up
 * and comes back is in its place at both ends). `Documents/sharit_record_request`: `id <token>`,
 * `ms <how long>`, and one `watch <word>` line per kind of view: a class name, an accessibility
 * identifier or an accessibility label. From then on, each turn of the bench's own timer (120
 * times a second, in every run-loop mode: at least once per frame drawn) reads each watched
 * view's frame on screen as it is drawn now (its presentation layer's while an animation runs).
 * The answer, `Documents/run/sharit_record.json`: the samples that differ from the one before
 * (`ms` from the start, and per view its class, identifier, label, frame and position among the
 * watched views of its kind), and how many samples were taken.
 * \{ */

static bool g_recording = false;
static NSString *g_record_token = nil;
static NSArray<NSString *> *g_record_watch = nil;
static double g_record_start = 0.0, g_record_end = 0.0;
static NSMutableArray *g_record_samples = nil;
static NSArray *g_record_last = nil;
static NSUInteger g_record_count = 0;
static UIScrollView *g_record_bar = nil; /* (#record_scroll_in.) */

static void record_walk(UIView *view, NSMutableArray *out)
{
  if (view.hidden || view.alpha < 0.01 || out.count >= 400) {
    return;
  }
  NSString *cls = NSStringFromClass(view.class);
  NSString *ident = view.accessibilityIdentifier ?: @"";
  NSString *label = view.accessibilityLabel ?: @"";
  /* -=S=- (sculpt, 12-24, A37) "~Text" watches every class whose name has the text in it: iPadOS's
   * own classes differ between the iPad and the Mac. */
  bool like = false;
  for (NSString *watch in g_record_watch) {
    like = like || ([watch hasPrefix:@"~"] && [cls containsString:[watch substringFromIndex:1]]);
  }
  if (like || [g_record_watch containsObject:cls] || (ident.length && [g_record_watch containsObject:ident]) ||
      (label.length && [g_record_watch containsObject:label]))
  {
    /* As drawn now: the presentation layers up to the window (an animated ancestor moves it
     * too). */
    CALayer *layer = view.layer.presentationLayer ?: view.layer;
    CALayer *root = view.window.layer.presentationLayer ?: view.window.layer;
    const CGRect in_window = root ? [layer convertRect:layer.bounds toLayer:root] :
                                    [view convertRect:view.bounds toView:nil];
    const CGRect screen = view.window ? [view.window convertRect:in_window toWindow:nil] :
                                        in_window;
    [out addObject:@{@"c" : cls, @"id" : ident, @"label" : label, @"f" : rect_list(screen)}];
  }
  for (UIView *sub in view.subviews) {
    record_walk(sub, out);
  }
}

static void record_sample()
{
  const double now = CACurrentMediaTime();
  NSMutableArray *views = [NSMutableArray array];
  for (UIWindow *w in shown_windows()) {
    record_walk(w, views);
  }
  g_record_count++;
  if (g_record_last == nil || ![g_record_last isEqualToArray:views]) {
    g_record_last = views;
    [g_record_samples addObject:@{
      @"ms" : @(std::round((now - g_record_start) * 1000.0)),
      @"views" : views,
    }];
  }
  if (now >= g_record_end) {
    g_recording = false;
    NSDictionary *root = @{
      @"token" : g_record_token ?: @"",
      @"count" : @(g_record_count),
      @"samples" : g_record_samples,
    };
    NSData *data = [NSJSONSerialization dataWithJSONObject:root options:0 error:nil];
    NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
    [NSFileManager.defaultManager createDirectoryAtPath:dir
                            withIntermediateDirectories:YES
                                             attributes:nil
                                                  error:nil];
    [data writeToFile:[dir stringByAppendingPathComponent:@"sharit_record.json"] atomically:YES];
    g_record_samples = nil;
    g_record_last = nil;
    g_record_bar.showsVerticalScrollIndicator = NO;
    g_record_bar = nil;
  }
}

/** -=S=- (sculpt, 12-24, rule 35) Turns the vertical indicator of the first scroll view within a
 * view of class `inside` on or off: no scroll view of ours shows one, so the test's check for one
 * needs one to see. */
static UIScrollView *record_scroll_in(UIView *view, NSString *inside, bool within)
{
  within = within || [NSStringFromClass(view.class) isEqualToString:inside];
  if (within && [view isKindOfClass:UIScrollView.class]) {
    return (UIScrollView *)view;
  }
  for (UIView *sub in view.subviews) {
    if (UIScrollView *found = record_scroll_in(sub, inside, within)) {
      return found;
    }
  }
  return nil;
}

static void record_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSMutableArray<NSString *> *watch = [NSMutableArray array];
  double ms = 1000.0;
  g_record_token = @"";
  for (NSString *raw in [text ?: @"" componentsSeparatedByString:@"\n"]) {
    NSString *line = [raw stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    if ([line hasPrefix:@"id "]) {
      g_record_token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"ms "]) {
      ms = MIN(MAX([line substringFromIndex:3].doubleValue, 50.0), 20000.0);
    }
    else if ([line hasPrefix:@"watch "]) {
      [watch addObject:[line substringFromIndex:6]];
    }
    else if ([line hasPrefix:@"bar "]) {
      for (UIWindow *w in shown_windows()) {
        g_record_bar = g_record_bar ?: record_scroll_in(w, [line substringFromIndex:4], false);
      }
      g_record_bar.showsVerticalScrollIndicator = YES;
    }
  }
  g_record_watch = watch;
  g_record_samples = [NSMutableArray array];
  g_record_last = nil;
  g_record_count = 0;
  g_record_start = CACurrentMediaTime();
  g_record_end = g_record_start + ms / 1000.0;
  g_recording = true;
  write_answer(@"sharit_record_started.txt", g_record_token);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name A hover
 *
 * The bench cannot make UIKit's hover events (the Pencil above the screen, a pointer): there is
 * no `UITouch` in a hover. `Documents/sharit_hover_request` (`id <token>`, then `at <x> <y>` in
 * screen points, or `end`) gives the point to the kit's own hover handler of the list under it
 * (`-[SKOverlayListView hoverAtPoint:active:]`, the method the system's hover recognizer calls),
 * and tells the list the hover was over before that it has left. So what a hover does is
 * tested; that the Pencil's hover reaches the list is the hand test's. The answer,
 * `Documents/run/sharit_hover.txt`: `done <token> <list|none>`.
 * \{ */

static __weak SKOverlayListView *g_hover_list = nil;

static void hover_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  BOOL at = NO;
  CGPoint point = CGPointZero;
  for (NSString *raw in [text ?: @"" componentsSeparatedByString:@"\n"]) {
    NSString *line = [raw stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"at "]) {
      NSArray<NSString *> *parts = [[line substringFromIndex:3] componentsSeparatedByString:@" "];
      if (parts.count >= 2) {
        point = CGPointMake(parts[0].doubleValue, parts[1].doubleValue);
        at = YES;
      }
    }
  }
  SKOverlayListView *list = nil;
  UIWindow *window = nil;
  if (at) {
    for (UIView *v = view_at(point, &window); v != nil; v = v.superview) {
      if ([v isKindOfClass:SKOverlayListView.class]) {
        list = (SKOverlayListView *)v;
        break;
      }
    }
  }
  SKOverlayListView *before = g_hover_list;
  if (before != nil && before != list) {
    [before hoverAtPoint:CGPointZero active:NO];
  }
  g_hover_list = list;
  if (list != nil) {
    const CGPoint in_window = [window convertPoint:point fromWindow:nil];
    [list hoverAtPoint:[list convertPoint:in_window fromView:nil] active:YES];
  }
  write_answer(@"sharit_hover.txt",
               [NSString stringWithFormat:@"done %@ %@", token, list ? @"list" : @"none"]);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name A look
 *
 * `Documents/sharit_look_request` (`id <token>`, then `reduce_transparency on|off|system`): the
 * kit's Reduce Transparency look without the Mac's own setting being changed (it is the
 * user's). The answer, `Documents/run/sharit_look.txt`: `done <token>`.
 * \{ */

static void look_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  for (NSString *raw in [text ?: @"" componentsSeparatedByString:@"\n"]) {
    NSString *line = [raw stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"reduce_transparency "]) {
      NSString *how = [line substringFromIndex:20];
      [SKTheme setReduceTransparencyForBench:[how isEqualToString:@"on"] ? 1 :
                                             [how isEqualToString:@"off"] ? 0 : -1];
    }
  }
  write_answer(@"sharit_look.txt", [NSString stringWithFormat:@"done %@", token]);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name System menus
 *
 * A pull-down button's menu is UIKit's own (`UIMenu`, shown by the system). On the Mac bench the
 * system shows it as a Mac menu, outside the app's views, where no `UITouch` reaches: so the bench
 * reads the menu the control gives the system (what a finger would be offered) and runs an item's
 * own action (what the system does when a finger picks it). This is the one place a test does not
 * touch: the menu's drawing and tracking are the system's, the items and what they do are SHARiT's.
 * \{ */

static NSDictionary *menu_element_entry(UIMenuElement *element)
{
  NSMutableDictionary *entry = [NSMutableDictionary dictionary];
  entry[@"title"] = element.title ?: @"";
  if ([element isKindOfClass:UIMenu.class]) {
    NSMutableArray *children = [NSMutableArray array];
    for (UIMenuElement *child in ((UIMenu *)element).children) {
      [children addObject:menu_element_entry(child)];
    }
    entry[@"children"] = children;
  }
  else if ([element isKindOfClass:UIAction.class]) {
    UIAction *action = (UIAction *)element;
    entry[@"on"] = @(action.state == UIMenuElementStateOn ? 1 : 0);
    if (action.attributes & UIMenuElementAttributesDisabled) {
      entry[@"disabled"] = @1;
    }
    if (action.attributes & UIMenuElementAttributesDestructive) {
      entry[@"destructive"] = @1; /* (The system draws it red.) */
    }
    if (action.attributes & UIMenuElementAttributesHidden) {
      entry[@"hidden"] = @1;
    }
  }
  return entry;
}

/** The action called `title` (the first, depth first; groups without a title are looked into). */
static UIAction *menu_find_action(UIMenu *menu, NSArray<NSString *> *path, const NSUInteger depth)
{
  for (UIMenuElement *child in menu.children) {
    if ([child isKindOfClass:UIMenu.class]) {
      UIMenu *sub = (UIMenu *)child;
      const BOOL named = sub.title.length > 0 && !(sub.options & UIMenuOptionsDisplayInline);
      if (named) {
        if (depth + 1 < path.count && [sub.title isEqualToString:path[depth]]) {
          if (UIAction *found = menu_find_action(sub, path, depth + 1)) {
            return found;
          }
        }
      }
      else if (UIAction *found = menu_find_action(sub, path, depth)) {
        return found;
      }
    }
    else if ([child isKindOfClass:UIAction.class] && depth + 1 == path.count &&
             [child.title isEqualToString:path[depth]])
    {
      return (UIAction *)child;
    }
  }
  return nil;
}

/** `Documents/sharit_menu_request`: `id <token>`, `at <x> <y>` (a screen point on the control),
 * optionally `held` (the long-press menu of the view there, not a pull-down's) and
 * optionally `pick <title>` (a submenu's item: one `pick` line per level). The answer,
 * `Documents/run/sharit_menu.json`: the menu's items, and whether the pick ran. */
static void menu_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  CGPoint at = CGPointZero;
  bool held = false;
  NSMutableArray<NSString *> *pick = [NSMutableArray array];
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet
                                                                        .newlineCharacterSet])
  {
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"at "]) {
      NSArray<NSString *> *parts = [line componentsSeparatedByString:@" "];
      if (parts.count == 3) {
        at = CGPointMake(parts[1].doubleValue, parts[2].doubleValue);
      }
    }
    else if ([line hasPrefix:@"pick "]) {
      [pick addObject:[line substringFromIndex:5]];
    }
    else if ([line isEqualToString:@"held"]) {
      held = true;
    }
  }
  NSMutableDictionary *answer = [NSMutableDictionary dictionary];
  answer[@"token"] = token;
  NSString *error = nil;
  UIMenu *menu = nil;
  UIView *owner = nil;
  @try {
    UIWindow *window = nil;
    UIView *hit = view_at(at, &window);
    /* The control under the point that shows a menu as its primary action. */
    for (UIView *v = hit; v != nil && owner == nil; v = v.superview) {
      if ([v isKindOfClass:UIControl.class] && ((UIControl *)v).showsMenuAsPrimaryAction &&
          ((UIControl *)v).contextMenuInteraction != nil)
      {
        owner = v;
      }
    }
    /* `held`: the menu a long press shows, of the nearest view under the point that has a
     * context-menu interaction of its own (a property's control: Blender's property menu). */
    UIContextMenuInteraction *held_interaction = nil;
    if (held) {
      owner = nil;
      for (UIView *v = hit; v != nil && owner == nil; v = v.superview) {
        for (id<UIInteraction> interaction in v.interactions) {
          if ([(NSObject *)interaction isKindOfClass:UIContextMenuInteraction.class] &&
              v.userInteractionEnabled)
          {
            held_interaction = (UIContextMenuInteraction *)interaction;
            owner = v;
            break;
          }
        }
      }
    }
    if (owner == nil) {
      error = held ? @"no view with a long-press menu there" : @"no control with a menu there";
    }
    else if ([owner isKindOfClass:UIControl.class] && !((UIControl *)owner).enabled) {
      error = @"the control is disabled";
    }
    else {
      UIView *control = owner;
      UIContextMenuInteraction *interaction = held ? held_interaction :
                                                     ((UIControl *)owner).contextMenuInteraction;
      const CGPoint local = [control convertPoint:[window convertPoint:at fromWindow:nil]
                                         fromView:nil];
      UIContextMenuConfiguration *config = [interaction.delegate
                     contextMenuInteraction:interaction
          configurationForMenuAtLocation:local];
      UIContextMenuActionProvider provider = config ? [config valueForKey:@"actionProvider"] : nil;
      menu = provider ? provider(@[]) : nil;
      if (menu == nil) {
        error = @"the control gave no menu";
      }
    }
    if (menu != nil) {
      answer[@"title"] = menu.title ?: @"";
      answer[@"items"] = menu_element_entry(menu)[@"children"];
      if (pick.count > 0) {
        UIAction *action = menu_find_action(menu, pick, 0);
        if (action == nil) {
          error = @"no such item";
        }
        else if (action.attributes & UIMenuElementAttributesDisabled) {
          error = @"the item is disabled";
        }
        else {
          [action performWithSender:owner target:nil];
          answer[@"picked"] = @1;
        }
      }
    }
  }
  @catch (NSException *e) {
    error = [NSString stringWithFormat:@"exception %@", e.reason ?: @"?"];
  }
  if (error) {
    answer[@"error"] = error;
  }
  NSData *data = [NSJSONSerialization dataWithJSONObject:answer options:0 error:nil];
  NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
  [NSFileManager.defaultManager createDirectoryAtPath:dir
                          withIntermediateDirectories:YES
                                           attributes:nil
                                                error:nil];
  [data writeToFile:[dir stringByAppendingPathComponent:@"sharit_menu.json"] atomically:YES];
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Blender's own interface, listed
 * \{ */

static const char *button_type_name(const ui::ButtonType type)
{
  switch (type) {
    case ui::ButtonType::But:
      return "But";
    case ui::ButtonType::Row:
      return "Row";
    case ui::ButtonType::Text:
      return "Text";
    case ui::ButtonType::TextBox:
      return "TextBox";
    case ui::ButtonType::Menu:
      return "Menu";
    case ui::ButtonType::ButMenu:
      return "ButMenu";
    case ui::ButtonType::Num:
      return "Num";
    case ui::ButtonType::NumSlider:
      return "NumSlider";
    case ui::ButtonType::Toggle:
      return "Toggle";
    case ui::ButtonType::ToggleN:
      return "ToggleN";
    case ui::ButtonType::IconToggle:
      return "IconToggle";
    case ui::ButtonType::IconToggleN:
      return "IconToggleN";
    case ui::ButtonType::ButToggle:
      return "ButToggle";
    case ui::ButtonType::Checkbox:
      return "Checkbox";
    case ui::ButtonType::CheckboxN:
      return "CheckboxN";
    case ui::ButtonType::Color:
      return "Color";
    case ui::ButtonType::Tab:
      return "Tab";
    case ui::ButtonType::Popover:
      return "Popover";
    case ui::ButtonType::Block:
      return "Block";
    case ui::ButtonType::Label:
      return "Label";
    case ui::ButtonType::Pulldown:
      return "Pulldown";
    case ui::ButtonType::ColorBand:
      return "ColorBand";
    case ui::ButtonType::Unitvec:
      return "Unitvec";
    case ui::ButtonType::Curve:
      return "Curve";
    case ui::ButtonType::CurveProfile:
      return "CurveProfile";
    case ui::ButtonType::ListBox:
      return "ListBox";
    case ui::ButtonType::ListRow:
      return "ListRow";
    case ui::ButtonType::SearchMenu:
      return "SearchMenu";
    case ui::ButtonType::Sepr:
    case ui::ButtonType::SeprLine:
    case ui::ButtonType::SeprSpacer:
      return "Separator";
    case ui::ButtonType::Decorator:
      return "Decorator";
    case ui::ButtonType::Roundbox:
      return "Roundbox";
    case ui::ButtonType::Grip:
      return "Grip";
    case ui::ButtonType::ViewItem:
      return "ViewItem";
    default:
      return "Other";
  }
}

static NSString *ns_text(const std::string &text)
{
  return [NSString stringWithUTF8String:text.c_str()] ?: @"";
}

/** One region's blocks: every button with what it edits or runs, as Blender laid it out at its
 * last draw. `area` is null for a popup's region. */
static void blender_ui_region(const wmWindow &win,
                              const ScrArea *area,
                              ARegion &region,
                              const CGRect window_points,
                              const CGFloat scale,
                              NSMutableArray *out)
{
  if (region.runtime == nullptr) {
    return;
  }
  const char *area_name = nullptr;
  const char *region_name = nullptr;
  if (area) {
    RNA_enum_identifier(rna_enum_space_type_items, area->spacetype, &area_name);
  }
  RNA_enum_identifier(rna_enum_region_type_items, region.regiontype, &region_name);
  const int win_height = WM_window_native_pixel_y(&win);
  for (ui::Block &block : region.runtime->uiblocks) {
    NSMutableArray *buttons = [NSMutableArray array];
    for (const std::unique_ptr<ui::Button> &but_ptr : block.buttons_ptrs) {
      const ui::Button &but = *but_ptr;
      if (but.flag & ui::UI_HIDDEN) {
        continue;
      }
      NSMutableDictionary *b = [NSMutableDictionary dictionary];
      b[@"type"] = @(button_type_name(but.type));
      const std::string text = but.str.substr(0, but.str.find(UI_SEP_CHAR));
      if (!text.empty()) {
        b[@"text"] = ns_text(text);
      }
      if (!but.drawstr.empty() && but.drawstr != but.str) {
        b[@"draw"] = ns_text(but.drawstr.substr(0, but.drawstr.find(UI_SEP_CHAR)));
      }
      if (but.rnaprop != nullptr && but.rnapoin.data != nullptr) {
        PointerRNA ptr = but.rnapoin;
        const int index = RNA_property_array_check(but.rnaprop) ? but.rnaindex : -1;
        const std::optional<std::string> inside = RNA_path_from_ID_to_property(&ptr, but.rnaprop);
        if (inside && !inside->empty()) {
          if (const std::optional<std::string> key = RNA_path_full_property_py(
                  &ptr, but.rnaprop, index))
          {
            b[@"key"] = ns_text(*key);
          }
        }
        b[@"prop"] = @(RNA_property_identifier(but.rnaprop));
        b[@"struct"] = @(RNA_struct_identifier(ptr.type));
      }
      if (but.optype != nullptr) {
        char py_idname[OP_MAX_TYPENAME];
        WM_operator_py_idname(py_idname, but.optype->idname);
        b[@"op"] = @(py_idname);
      }
      /* A menu button: the menu it opens (Desktop's Menus button and the S have no text). */
      if (MenuType *mt = ui::button_menutype_get(&but)) {
        b[@"menu"] = @(mt->idname);
      }
      if (but.flag & ui::BUT_DISABLED) {
        b[@"disabled"] = @1;
      }
      if (but.flag & ui::BUT_INACTIVE) {
        b[@"inactive"] = @1;
      }
      /* Its frame in screen points (Blender's window pixels have y up). */
      rctf r;
      ui::block_to_window_rctf(&region, &block, &r, &but.rect);
      const CGRect frame = CGRectMake(window_points.origin.x + r.xmin / scale,
                                      window_points.origin.y + (win_height - r.ymax) / scale,
                                      (r.xmax - r.xmin) / scale,
                                      (r.ymax - r.ymin) / scale);
      b[@"f"] = rect_list(frame);
      /* Inside its region's part of the window (a panel scrolled out of view is not). */
      const int cx = int((r.xmin + r.xmax) * 0.5f), cy = int((r.ymin + r.ymax) * 0.5f);
      b[@"shown"] = @(BLI_rcti_isect_pt(&region.winrct, cx, cy) ? 1 : 0);
      [buttons addObject:b];
    }
    NSMutableDictionary *entry = [NSMutableDictionary dictionary];
    entry[@"area"] = area_name ? @(area_name) : @"";
    entry[@"region"] = region_name ? @(region_name) : @"";
    entry[@"name"] = ns_text(block.name);
    if (block.panel != nullptr) {
      if (block.panel->type != nullptr) {
        entry[@"panel"] = @(block.panel->type->idname);
        entry[@"label"] = @(block.panel->type->label);
        if (block.panel->type->parent != nullptr) {
          entry[@"parent"] = @(block.panel->type->parent->idname);
        }
      }
      if (block.panel->runtime && block.panel->runtime->custom_data_ptr) {
        if (const std::optional<std::string> data = RNA_path_full_struct_py(
                block.panel->runtime->custom_data_ptr))
        {
          entry[@"panel_data"] = ns_text(*data);
        }
      }
      entry[@"closed"] = @((block.panel->flag & PNL_CLOSED) ? 1 : 0);
    }
    entry[@"buttons"] = buttons;
    [out addObject:entry];
  }
}

/** Every panel and sub-panel open: a folded panel has no buttons to list. A modifier's panels
 * keep their fold in the modifier itself (`ui_expand_flag`, a bit per sub-panel). Blender lays
 * them out at its next draw. */
static void blender_ui_expand(bScreen *screen)
{
  if (G_MAIN != nullptr) {
    for (Object &ob : G_MAIN->objects) {
      for (ModifierData &md : ob.modifiers) {
        md.ui_expand_flag = short(0x7fff);
        md.layout_panel_open_flag = uint16_t(0xffff);
      }
    }
  }
  std::function<void(Panel &)> open = [&](Panel &panel) {
    panel.flag &= ~PNL_CLOSED;
    for (Panel &child : panel.children) {
      open(child);
    }
  };
  for (ScrArea &area : screen->areabase) {
    for (ARegion &region : area.regionbase) {
      for (Panel &panel : region.panels) {
        open(panel);
      }
      ED_region_tag_redraw(&region);
    }
  }
}

/* -------------------------------------------------------------------- */
/**
 * -=S=- (editors, 12-15) A test's set-up: the next `screen.userpref_show` opens Blender's own
 * Preferences window in Touch too (once), as the native sheet's own "Blender's Preferences"
 * does. Touch shows its sheet for that operator (`touch_preferences_show`); tests of what
 * Blender's window does (its iPad window freed when it closes, Blender's own panels in it)
 * still need the window. From Python: `ctypes.CDLL(None).SHARIT_benchPreferencesBlenderWindow()`.
 */
extern "C" __attribute__((used, visibility("default"))) void SHARIT_benchPreferencesBlenderWindow()
{
  blender::ed::sharit::preferences_blender_window_ask();
}

/**
 * -=S=- (editors, 12-15) A test's set-up: Blender's split, Close Area and the other operators
 * left out of Touch (`touch_left_out`) work in Touch while `allow` is on (a test that needs a
 * second editor beside the 3D view splits it by script). From Python:
 * `ctypes.CDLL(None).SHARIT_benchTouchLeftOut(1)`, and `(0)` after.
 */
extern "C" __attribute__((used, visibility("default"))) void SHARIT_benchTouchLeftOut(const int allow)
{
  blender::ed::sharit::touch_left_out_bench(allow != 0);
}

/** \name F5's "blender-drawn" ledger (editors, 12-06; decision 40: "touch mode should not have any
 * blender looking windows or menus")
 *
 * `Documents/sharit_blender_drawn_request` (a token) writes `run/sharit_blender_drawn.json`: in
 * Touch, every region on screen whose drawing is Blender's own and shows. A region is left out
 * when Blender hides it (`RGN_FLAG_HIDDEN`, an empty rectangle), when the frame hides it
 * (#frame_area_hidden, #frame_region_hidden) or a native host draws it (#frame_region_native),
 * and when native views cover it: it shows where, at one of nine points over it (a 3 x 3 grid)
 * or at the middle of one of its buttons, the front window a touch would reach is Blender's own
 * (#view_at: SHARiT's overlays answer for what they cover, and pass the rest through). The 3D
 * view's main region is the scene itself and is left out; its buttons (if any) are not.
 * \{ */

static void blender_drawn_region(const wmWindow &win,
                                 const ScrArea *area,
                                 const ARegion &region,
                                 UIWindow *blender,
                                 const CGRect window_points,
                                 const CGFloat scale,
                                 NSMutableArray *out)
{
  if (region.runtime == nullptr || BLI_rcti_is_empty(&region.winrct) ||
      (region.flag & RGN_FLAG_HIDDEN) || (area && ed::sharit::frame_area_hidden(area)) ||
      (area && ed::sharit::frame_region_hidden(area, &region)) ||
      ed::sharit::frame_region_native(&region))
  {
    return;
  }
  const int win_height = WM_window_native_pixel_y(&win);
  auto to_points = [&](const float x, const float y) {
    return CGPointMake(window_points.origin.x + x / scale,
                       window_points.origin.y + (win_height - y) / scale);
  };
  auto blender_in_front = [&](const CGPoint p) {
    UIWindow *front = nil;
    view_at(p, &front);
    return front == blender;
  };
  const bool scene = area && area->spacetype == SPACE_VIEW3D &&
                     region.regiontype == RGN_TYPE_WINDOW;
  int shown = 0;
  if (!scene) {
    const rcti &r = region.winrct;
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 3; j++) {
        const float x = r.xmin + (r.xmax - r.xmin) * (0.15f + 0.35f * i);
        const float y = r.ymin + (r.ymax - r.ymin) * (0.15f + 0.35f * j);
        shown += blender_in_front(to_points(x, y)) ? 1 : 0;
      }
    }
  }
  NSMutableArray<NSString *> *blocks = [NSMutableArray array];
  int buttons = 0;
  for (const ui::Block &block : region.runtime->uiblocks) {
    int block_shown = 0;
    for (const std::unique_ptr<ui::Button> &but_ptr : block.buttons_ptrs) {
      const ui::Button &but = *but_ptr;
      if (but.flag & ui::UI_HIDDEN) {
        continue;
      }
      rctf rf;
      ui::block_to_window_rctf(const_cast<ARegion *>(&region), const_cast<ui::Block *>(&block),
                               &rf, &but.rect);
      const int cx = int((rf.xmin + rf.xmax) * 0.5f), cy = int((rf.ymin + rf.ymax) * 0.5f);
      if (BLI_rcti_isect_pt(&region.winrct, cx, cy) && blender_in_front(to_points(cx, cy))) {
        block_shown++;
      }
    }
    if (block_shown) {
      buttons += block_shown;
      [blocks addObject:ns_text(block.name)];
    }
  }
  if (shown == 0 && buttons == 0) {
    return;
  }
  const char *area_name = nullptr, *region_name = nullptr;
  if (area) {
    RNA_enum_identifier(rna_enum_space_type_items, area->spacetype, &area_name);
  }
  RNA_enum_identifier(rna_enum_region_type_items, region.regiontype, &region_name);
  NSMutableDictionary *entry = [NSMutableDictionary dictionary];
  entry[@"area"] = area_name ? @(area_name) : @"";
  entry[@"region"] = region_name ? @(region_name) : @"";
  entry[@"popup"] = @(area == nullptr ? 1 : 0);
  entry[@"points"] = @(shown);
  entry[@"buttons"] = @(buttons);
  entry[@"blocks"] = blocks;
  [out addObject:entry];
}

static void blender_drawn_request_read(NSString *path)
{
  NSString *token = [[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil]
      stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSMutableArray *regions = [NSMutableArray array];
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  UIWindow *blender = blender_window();
  const bool touch = ed::sharit::frame_active();
  if (touch && screen != nullptr && blender != nil) {
    const CGRect bounds = [blender convertRect:blender.bounds toWindow:nil];
    const CGFloat scale = blender.screen.scale;
    for (ScrArea &area : screen->areabase) {
      for (ARegion &region : area.regionbase) {
        blender_drawn_region(*win, &area, region, blender, bounds, scale, regions);
      }
    }
    for (ARegion &region : screen->regionbase) {
      blender_drawn_region(*win, nullptr, region, blender, bounds, scale, regions);
    }
    /* -=S=- (editors, 12-15) Every other Blender window (a temporary window, a second main one:
     * on the iPad a floating panel over the main window): each of its regions that has a size,
     * with `window`, its screen's name. The frame and the native hosts are the first window's, so
     * what is inside is taken as Blender's own (a native host inside is not looked for). */
    for (wmWindow *other = win->next; other != nullptr; other = other->next) {
      bScreen *other_screen = WM_window_get_active_screen(other);
      if (other_screen == nullptr) {
        continue;
      }
      for (ScrArea &area : other_screen->areabase) {
        for (ARegion &region : area.regionbase) {
          if (region.runtime == nullptr || BLI_rcti_is_empty(&region.winrct) ||
              (region.flag & RGN_FLAG_HIDDEN) || region.winx <= 1 || region.winy <= 1)
          {
            continue;
          }
          const char *area_name = nullptr, *region_name = nullptr;
          RNA_enum_identifier(rna_enum_space_type_items, area.spacetype, &area_name);
          RNA_enum_identifier(rna_enum_region_type_items, region.regiontype, &region_name);
          [regions addObject:@{
            @"area" : area_name ? @(area_name) : @"",
            @"region" : region_name ? @(region_name) : @"",
            @"popup" : @0,
            @"points" : @9,
            @"buttons" : @0,
            @"blocks" : @[],
            @"window" : @(other_screen->id.name + 2),
          }];
        }
      }
    }
  }
  NSDictionary *root = @{@"token" : token ?: @"", @"touch" : @(touch ? 1 : 0), @"regions" : regions};
  NSData *data = [NSJSONSerialization dataWithJSONObject:root options:0 error:nil];
  NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
  [NSFileManager.defaultManager createDirectoryAtPath:dir
                          withIntermediateDirectories:YES
                                           attributes:nil
                                                error:nil];
  [data writeToFile:[dir stringByAppendingPathComponent:@"sharit_blender_drawn.json"] atomically:YES];
}

/** \} */

/** `Documents/sharit_blender_ui_request` (its text is a token) writes Blender's own buttons to
 * `Documents/run/sharit_blender_ui.json`: the reference a test compares the native interface
 * with ("what does Blender show here?"), and where its buttons are, for a touch in Desktop
 * style. Read from the main loop (the blocks are Blender's own, between its draws). */
static void blender_ui_request_read(NSString *path)
{
  NSString *text = [[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil]
      stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSArray<NSString *> *words = [text componentsSeparatedByString:@" "];
  NSString *token = words.firstObject;
  const bool expand = words.count > 1 && [words[1] isEqualToString:@"expand"];
  NSMutableArray *blocks = [NSMutableArray array];
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  UIWindow *blender = blender_window();
  if (screen != nullptr && expand) {
    blender_ui_expand(screen);
  }
  if (screen != nullptr && blender != nil) {
    const CGRect bounds = [blender convertRect:blender.bounds toWindow:nil];
    const CGFloat scale = blender.screen.scale;
    for (ScrArea &area : screen->areabase) {
      for (ARegion &region : area.regionbase) {
        blender_ui_region(*win, &area, region, bounds, scale, blocks);
      }
    }
    for (ARegion &region : screen->regionbase) {
      blender_ui_region(*win, nullptr, region, bounds, scale, blocks);
    }
    /* The window's global areas: the top bar (Desktop's S and Menus) and the status bar. */
    for (ScrArea &area : win->global_areas.areabase) {
      if (area.global && (area.global->flag & GLOBAL_AREA_IS_HIDDEN)) {
        continue;
      }
      for (ARegion &region : area.regionbase) {
        blender_ui_region(*win, &area, region, bounds, scale, blocks);
      }
    }
  }
  /* Blender's other windows (Preferences' panel, over the main one): their blocks too, framed
   * in the panel's own place. */
  for (wmWindow *other_ptr = win; other_ptr != nullptr; other_ptr = other_ptr->next) {
    wmWindow &other = *other_ptr;
    bScreen *other_screen = WM_window_get_active_screen(&other);
    if (&other == win || other_screen == nullptr) {
      continue;
    }
    /* Its UIWindow: GHOST's other window of the same size in pixels. */
    UIWindow *uiwin = nil;
    for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
      if (![scene isKindOfClass:UIWindowScene.class]) {
        continue;
      }
      for (UIWindow *w in ((UIWindowScene *)scene).windows) {
        if (w != blender && [NSStringFromClass(w.class) isEqualToString:@"GHOSTUIWindow"] &&
            std::abs(w.bounds.size.width * w.screen.scale - WM_window_native_pixel_x(&other)) < 2.0 &&
            std::abs(w.bounds.size.height * w.screen.scale - WM_window_native_pixel_y(&other)) < 2.0)
        {
          uiwin = w;
        }
      }
    }
    if (uiwin == nil || uiwin.bounds.size.width < 1.0) {
      continue;
    }
    const CGRect bounds = [uiwin convertRect:uiwin.bounds toWindow:nil];
    const CGFloat scale = CGFloat(WM_window_native_pixel_x(&other)) / uiwin.bounds.size.width;
    for (ScrArea &area : other_screen->areabase) {
      for (ARegion &region : area.regionbase) {
        blender_ui_region(other, &area, region, bounds, scale, blocks);
      }
    }
    for (ARegion &region : other_screen->regionbase) {
      blender_ui_region(other, nullptr, region, bounds, scale, blocks);
    }
  }
  NSDictionary *root = @{@"token" : token ?: @"", @"blocks" : blocks};
  NSData *data = [NSJSONSerialization dataWithJSONObject:root options:0 error:nil];
  NSString *dir = [documents() stringByAppendingPathComponent:@"run"];
  [NSFileManager.defaultManager createDirectoryAtPath:dir
                          withIntermediateDirectories:YES
                                           attributes:nil
                                                error:nil];
  [data writeToFile:[dir stringByAppendingPathComponent:@"sharit_blender_ui.json"] atomically:YES];
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The watcher
 * \{ */

static double g_last_request = -1.0e9;

/**
 * `Documents/sharit_pencil_request`: a token line (`id <token>`), then one line each:
 * `squeeze <phase> <x> <y>` (phase 0 began, 1 changed, 2 ended, 3 cancelled; screen points, the
 * Pencil's hover point; `squeeze <phase>` alone: no hover point), `doubletap`,
 * `setting ignore|act|system` (iPadOS's Pencil setting, made up or the system's own again).
 * They go in at the door the window's Pencil delegate uses. The answer, in
 * `run/sharit_pencil.txt`: `done <token>` and, per line, whether the pie system took it.
 */
/**
 * `Documents/sharit_objects_drop_request`: a token line (`id <token>`), then one line
 * `show|drop <x> <y> <row name>` (screen points; the name may hold spaces). The sculpt rail's
 * Objects panel holds that row at the point and shows what a drop there would do; `drop` lets it
 * go there. UIKit's lift is the bench's made touch; after it a drag session follows the system's
 * own touches only, so this stands in for carrying the row. The answer, in
 * `run/sharit_objects_drop.txt`: `done <token> <what the panel showed: line <row>|line end|into
 * <folder>|combine <object>|none|nopanel>`.
 */
static void objects_drop_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  std::string what = "nopanel";
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [line componentsSeparatedByString:@" "];
    if (w.count >= 2 && [w[0] isEqualToString:@"id"]) {
      token = w[1];
    }
    else if (w.count >= 4 && ([w[0] isEqualToString:@"show"] || [w[0] isEqualToString:@"drop"])) {
      NSString *name = [[w subarrayWithRange:NSMakeRange(3, w.count - 3)] componentsJoinedByString:@" "];
      const std::string shown = sculpt_objects_dev_drop(
          name.UTF8String, w[1].doubleValue, w[2].doubleValue, [w[0] isEqualToString:@"drop"]);
      what = shown.empty() ? "nopanel" : shown;
    }
  }
  write_answer(@"sharit_objects_drop.txt",
               [NSString stringWithFormat:@"done %@ %s\n", token, what.c_str()]);
}

static void pencil_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSMutableString *taken = [NSMutableString string];
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (w.count == 0 || w[0].length == 0) {
      continue;
    }
    if ([w[0] isEqualToString:@"id"] && w.count > 1) {
      token = w[1];
    }
    else if ([w[0] isEqualToString:@"squeeze"] && w.count > 1) {
      const bool has_point = w.count >= 4;
      const CGPoint point = has_point ? CGPointMake(w[2].doubleValue, w[3].doubleValue) :
                                        CGPointZero;
      [taken appendString:GHOST_iosPencilBarrelSqueeze(point, has_point, w[1].intValue) ? @" 1" :
                                                                                         @" 0"];
    }
    else if ([w[0] isEqualToString:@"doubletap"]) {
      [taken appendString:GHOST_iosPencilBarrelDoubleTap() ? @" 1" : @" 0"];
    }
    else if ([w[0] isEqualToString:@"setting"] && w.count > 1) {
      GHOST_iosPencilSettingBench([w[1] isEqualToString:@"ignore"] ? 1 :
                                  [w[1] isEqualToString:@"act"]    ? 0 :
                                                                     -1);
    }
  }
  write_answer(@"sharit_pencil.txt", [NSString stringWithFormat:@"done %@%@\n", token, taken]);
}

/**
 * -=S=- (editors, 12-16) `Documents/sharit_pointer_request`: `id <token>`, then
 * `hover <x> <y>`: Blender's pointer in the main window at (x, y), window pixels from the bottom
 * left, as an Apple Pencil hovering there puts it (the last input marked a hover, then a mouse
 * move): what Blender does with a hover (its tooltip timer) without the system's hover event,
 * which the bench cannot make. `ask`: the answer says whether a tooltip of Blender's is up. The
 * answer, in `run/sharit_pointer.txt`: `done <token> tooltip=<0|1> press=<0|1>` (`press`:
 * #WM_ios_touch_finger_down). -=S=- (sculpt, 12-22, M0)
 * `ghost ...` lines (below) add ` took=<1|0|->` for the last of them.
 */
static void pointer_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSString *took = nil;
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (w.count >= 2 && [w[0] isEqualToString:@"id"]) {
      token = w[1];
    }
    else if (w.count >= 8 && [w[0] isEqualToString:@"ghost"]) {
      /* -=S=- (sculpt, 12-22, M0) `ghost <kind> <x> <y> <buttons> <a> <b> <flags>`: a pointer's
       * event through GHOST's own pointer path (editors' `GHOST_iosBenchPointer`, the method
       * UIKit's pointer and scroll recognizers call), x and y in window points. Looked up at run
       * time: before editors' M1 the answer is `took=-`. */
      using BenchPointer = int (*)(const char *, float, float, int, float, float, uint32_t);
      static BenchPointer bench_pointer = BenchPointer(
          dlsym(RTLD_DEFAULT, "GHOST_iosBenchPointer"));
      const int r = bench_pointer ? bench_pointer(w[1].UTF8String,
                                                  w[2].floatValue,
                                                  w[3].floatValue,
                                                  w[4].intValue,
                                                  w[5].floatValue,
                                                  w[6].floatValue,
                                                  uint32_t(w[7].longLongValue)) :
                                    -1;
      took = r < 0 ? @"-" : (r ? @"1" : @"0");
      /* -=S=- (usd, 12-25, rule 50) What UIKit's hover and scroll bring to Show Input. */
      show_input_dev(w[1].UTF8String,
                     w[2].floatValue,
                     w[3].floatValue,
                     w[5].floatValue,
                     w[6].floatValue,
                     long(w[7].longLongValue) & 0xffffff);
    }
    else if (w.count >= 1 && [w[0] isEqualToString:@"show_input"]) {
      /* -=S=- (usd, 12-25, rule 50) `show_input [pencil <x> <y>]`: what Show Input shows. */
      const bool at = w.count >= 4;
      took = [NSString stringWithUTF8String:show_input_dev(at ? w[1].UTF8String : "",
                                                           at ? w[2].floatValue : 0.0f,
                                                           at ? w[3].floatValue : 0.0f,
                                                           0.0f,
                                                           0.0f,
                                                           0)
                                                .c_str()];
    }
    else if (w.count >= 3 && [w[0] isEqualToString:@"hover"] && win) {
      WM_ios_touch_note_event(GHOST_kIOSTouchHover);
      win->runtime->eventstate->xy[0] = w[1].intValue;
      win->runtime->eventstate->xy[1] = w[2].intValue;
      WM_event_add_mousemove(win);
    }
  }
  bScreen *screen = win ? BKE_workspace_active_screen_get(win->workspace_hook) : nullptr;
  const bool tooltip = screen && screen->tool_tip && screen->tool_tip->region;
  GHOST_iosPerfWake();
  write_answer(@"sharit_pointer.txt",
               [NSString stringWithFormat:@"done %@ tooltip=%d press=%d%@\n",
                                          token,
                                          int(tooltip),
                                          int(WM_ios_touch_finger_down()),
                                          took ? [@" took=" stringByAppendingString:took] : @""]);
}

/**
 * -=S=- (interface, 12-22) `Documents/sharit_pointer_style_request`: `id <token>`. A pointer's
 * hover over a control asks it for its style (`pointerInteraction:styleForRegion:`), and a drag's
 * lift for its preview; both build a `UITargetedPreview` of a view, and UIKit raises
 * (UITargetedPreview.m:47) when that view is in no window, which ends the app. The bench cannot
 * make a pointer's hover, so here the kit's own methods are asked directly, as UIKit asks them,
 * for views in no window, and for one control in the key window (it must still have a style).
 * The answer, `run/sharit_pointer_style.txt`: `done <token> <name>=<style|nil|raised> ...`.
 */
static NSString *pointer_style_try(id (^ask)(void))
{
  @try {
    return ask() ? @"style" : @"nil";
  }
  @catch (NSException *e) {
    NSLog(@"SHARiT bench: pointer style raised %@: %@", e.name, e.reason);
    return @"raised";
  }
}

/** (H1, 12-23) The first view of `cls` shown in the app's windows (not hidden, alpha over 0, in
 * a window), inside a view of `inside` when that is given. */
static UIView *pointer_style_shown_view(Class cls, Class inside)
{
  NSMutableArray<UIView *> *todo = [NSMutableArray array];
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if ([scene isKindOfClass:UIWindowScene.class]) {
      [todo addObjectsFromArray:((UIWindowScene *)scene).windows];
    }
  }
  while (todo.count) {
    UIView *v = todo.firstObject;
    [todo removeObjectAtIndex:0];
    if (v.hidden || v.alpha <= 0.01) {
      continue;
    }
    if ([v isKindOfClass:cls] && v.window != nil) {
      bool in = inside == nil;
      for (UIView *up = v.superview; !in && up; up = up.superview) {
        in = [up isKindOfClass:inside];
      }
      if (in) {
        return v;
      }
    }
    [todo addObjectsFromArray:v.subviews];
  }
  return nil;
}

/** (H1, 12-23) How many pointer interactions `v` has (UIKit asks their delegates). */
static NSUInteger pointer_interactions(UIView *v)
{
  NSUInteger n = 0;
  for (id<UIInteraction> i in v.interactions) {
    n += [(NSObject *)i isKindOfClass:UIPointerInteraction.class] ? 1 : 0;
  }
  return n;
}

/** (12-23) The app's windows' pointer interactions whose delegate is gone. */
static int pointer_orphans()
{
  int n = 0;
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if (![scene isKindOfClass:UIWindowScene.class]) {
      continue;
    }
    for (UIWindow *w in ((UIWindowScene *)scene).windows) {
      for (id<UIInteraction> i in w.interactions) {
        if ([(NSObject *)i isKindOfClass:UIPointerInteraction.class] &&
            ((UIPointerInteraction *)i).delegate == nil)
        {
          n++;
        }
      }
    }
  }
  return n;
}

static void pointer_style_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSCharacterSet *lines = NSCharacterSet.newlineCharacterSet;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:lines]) {
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
  }
  const CGRect frame = CGRectMake(0, 0, 44, 44);
  SKControl *control = [[SKControl alloc] initWithFrame:frame];
  SKPuck *puck = [[SKPuck alloc] initWithFrame:frame];
  SKColorSwatch *swatch = [[SKColorSwatch alloc] initWithFrame:frame];
  SKPreviewTile *tile = [[SKPreviewTile alloc] initWithFrame:frame];
  UIPointerInteraction *hover = [[UIPointerInteraction alloc] initWithDelegate:nil];
  UIPointerRegion *region = [UIPointerRegion regionWithRect:frame identifier:nil];
  UIDragInteraction *drag = [[UIDragInteraction alloc]
      initWithDelegate:(id<UIDragInteractionDelegate>)swatch];
  UIDragItem *item = [[UIDragItem alloc] initWithItemProvider:[[NSItemProvider alloc] init]];
  id<UIDragSession> session = nil; /* (Neither kit method reads it.) */
  NSMutableString *out = [NSMutableString stringWithFormat:@"done %@", token];
  [out appendFormat:@" control=%@", pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)control pointerInteraction:hover
                                                                styleForRegion:region];
       })];
  [out appendFormat:@" puck=%@", pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)puck pointerInteraction:hover
                                                             styleForRegion:region];
       })];
  [out appendFormat:@" swatch=%@", pointer_style_try(^id {
         return [(id<UIDragInteractionDelegate>)swatch dragInteraction:drag
                                                  previewForLiftingItem:item
                                                                session:session];
       })];
  [out appendFormat:@" tile=%@", pointer_style_try(^id {
         return [(id<UIDragInteractionDelegate>)tile dragInteraction:drag
                                                previewForLiftingItem:item
                                                              session:session];
       })];
  UIWindow *key = nil;
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if ([scene isKindOfClass:UIWindowScene.class]) {
      for (UIWindow *w in ((UIWindowScene *)scene).windows) {
        if (w.isKeyWindow) {
          key = w;
        }
      }
    }
  }
  SKControl *shown = [[SKControl alloc] initWithFrame:frame];
  [key addSubview:shown];
  [out appendFormat:@" windowed=%@", key == nil ? @"nowindow" : pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)shown pointerInteraction:hover
                                                               styleForRegion:region];
       })];
  [shown removeFromSuperview];
  /* -=S=- (interface, 12-23, H1) An Outliner row: one in no window (nil, the guard) and the
   * first shown in the app's windows (a style: the hover); a control in a Properties host. */
  SHOutlinerRowView *row_alone = [[SHOutlinerRowView alloc]
      initWithFrame:CGRectMake(0, 0, 300, 44)];
  [out appendFormat:@" row_alone=%@", pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)row_alone pointerInteraction:hover
                                                                  styleForRegion:region];
       })];
  UIView *row = pointer_style_shown_view(SHOutlinerRowView.class, nil);
  [out appendFormat:@" row=%@", row == nil ? @"none" : pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)row pointerInteraction:hover
                                                            styleForRegion:region];
       })];
  [out appendFormat:@" row_interactions=%d", row ? int(pointer_interactions(row)) : -1];
  UIView *prop = pointer_style_shown_view(SKControl.class, NSClassFromString(@"SHPanelHost"));
  [out appendFormat:@" properties=%@", prop == nil ? @"none" : pointer_style_try(^id {
         return [(id<UIPointerInteractionDelegate>)prop pointerInteraction:hover
                                                             styleForRegion:region];
       })];
  /* -=S=- (interface, 12-23) What makes UIKit itself raise, with no method of ours asked: an
   * interaction with no delegate on a view with no superview (a window), and a button's own effect
   * in no window. */
  [out appendFormat:@" orphans=%d", pointer_orphans()];
  SKPointerButton *button = [SKPointerButton buttonWithType:UIButtonTypeSystem];
  button.frame = frame;
  button.pointerInteractionEnabled = YES;
  /* (With its own interaction, as UIKit asks: a UIButton answers nil for any other.) */
  UIPointerInteraction *own = hover;
  for (id<UIInteraction> i in button.interactions) {
    if ([(NSObject *)i isKindOfClass:UIPointerInteraction.class]) {
      own = (UIPointerInteraction *)i;
    }
  }
  id (^ask_button)(void) = ^id {
    return [(id<UIPointerInteractionDelegate>)button pointerInteraction:own styleForRegion:region];
  };
  [out appendFormat:@" button_alone=%@", pointer_style_try(ask_button)];
  [key addSubview:button];
  [out appendFormat:@" button=%@", key == nil ? @"nowindow" : pointer_style_try(ask_button)];
  [button removeFromSuperview];
  [out appendFormat:@" button_removed=%@", pointer_style_try(ask_button)];
  write_answer(@"sharit_pointer_style.txt", [out stringByAppendingString:@"\n"]);
}

/**
 * -=S=- (usd, 12-24, A47) `Documents/sharit_pointer_kinds_request`: `id <token>`. Every SKControl
 * and UIButton shown in the app's windows, asked for its pointer style as UIKit asks: in the
 * middle of its bounds, first for the region (a part of it, a segment), then for the style. The
 * answer, `run/sharit_pointer_kinds.json`: `{"token", "views": [{"c": its class, "l": its label,
 * "a": its address as the view list has it, "e": the effect's class ("beam" for a shape alone,
 * "" for none, "raised"), "r": the region, "p": the part's drawn rect in the control, "cr": its
 * corner radius, "n": how many pointer interactions it has}]}`.
 */
static void pointer_kinds_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  for (NSString *line in
       [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
  }
  auto numbers = [](const CGRect r) {
    return @[ @(r.origin.x), @(r.origin.y), @(r.size.width), @(r.size.height) ];
  };
  NSMutableArray *views = [NSMutableArray array];
  NSMutableArray<UIView *> *todo = [NSMutableArray array];
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if ([scene isKindOfClass:UIWindowScene.class]) {
      [todo addObjectsFromArray:((UIWindowScene *)scene).windows];
    }
  }
  while (todo.count) {
    UIView *v = todo.lastObject;
    [todo removeLastObject];
    if (v.hidden || v.alpha <= 0.01) {
      continue;
    }
    [todo addObjectsFromArray:v.subviews];
    const bool kit = [v isKindOfClass:SKControl.class];
    if (!kit && ![v isKindOfClass:UIButton.class] &&
        ![NSStringFromClass(v.class) isEqualToString:@"SKSectionHeader"] &&
        ![NSStringFromClass(v.class) isEqualToString:@"SKPuckShoulder"])
    {
      continue;
    }
    if (CGRectIsEmpty(v.bounds)) {
      continue;
    }
    NSMutableDictionary *entry = [NSMutableDictionary dictionary];
    entry[@"c"] = NSStringFromClass(v.class);
    entry[@"l"] = v.accessibilityLabel ?: @"";
    entry[@"a"] = [NSString stringWithFormat:@"%p", (__bridge void *)v];
    entry[@"b"] = numbers(v.bounds);
    entry[@"on"] = @([v isKindOfClass:UIControl.class] ? ((UIControl *)v).enabled : true);
    UIPointerInteraction *own = nil;
    int count = 0;
    for (id<UIInteraction> i in v.interactions) {
      if ([(NSObject *)i isKindOfClass:UIPointerInteraction.class]) {
        own = (UIPointerInteraction *)i;
        count++;
      }
    }
    entry[@"n"] = @(count);
    entry[@"e"] = @"";
    id<UIPointerInteractionDelegate> d = own.delegate;
    if (d != nil) {
      @try {
        /* (UIKit's own request class can't be made here: the kit's part is asked for by itself.) */
        UIPointerRegion *region = [UIPointerRegion regionWithRect:v.bounds identifier:nil];
        if (kit) {
          SKControl *control = (SKControl *)v;
          const CGPoint first = CGPointMake(CGRectGetMinX(v.bounds) + 4.0,
                                            CGRectGetMidY(v.bounds));
          UIView *part = [control sk_pointerPartAt:first];
          region = [UIPointerRegion regionWithRect:[v convertRect:part.bounds fromView:part]
                                        identifier:nil];
          entry[@"p"] = numbers([v convertRect:[control sk_pointerRectOf:part] fromView:part]);
          entry[@"cr"] = @([control sk_pointerCornerRadiusOf:part]);
        }
        entry[@"r"] = numbers(region.rect);
        UIPointerStyle *style = [d pointerInteraction:own styleForRegion:region];
        if (style != nil) {
          entry[@"e"] = style.effect ? NSStringFromClass([(NSObject *)style.effect class]) :
                                       @"beam";
        }
      }
      @catch (NSException *e) {
        NSLog(@"SHARiT bench: pointer kind raised %@: %@", e.name, e.reason);
        entry[@"e"] = @"raised";
      }
    }
    [views addObject:entry];
  }
  NSData *data = [NSJSONSerialization dataWithJSONObject:@{@"token" : token, @"views" : views}
                                                 options:0
                                                   error:nil];
  write_answer(@"sharit_pointer_kinds.json",
               [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding]);
}

/**
 * -=S=- (usd, 12-24, rule 38) `Documents/sharit_pie_trace_request`: `id <token>`, then `arm
 * <seconds>` or `result`. Armed, every display frame reads the open pie's rings as drawn (the
 * presentation layers). The answer, `run/sharit_pie_trace.json`: `{"token",
 * "frames": [[ms, [[leaving, sideways points, scale, the discs' highest opacity, discs], ...]],
 * ...]}`, ms since the arm.
 */
static NSMutableArray *g_pie_trace = nil;
static double g_pie_trace_from = 0.0, g_pie_trace_until = 0.0;

static UIView *pie_trace_pie()
{
  NSMutableArray<UIView *> *todo = [NSMutableArray array];
  for (UIScene *scene in UIApplication.sharedApplication.connectedScenes) {
    if ([scene isKindOfClass:UIWindowScene.class]) {
      [todo addObjectsFromArray:((UIWindowScene *)scene).windows];
    }
  }
  Class cls = NSClassFromString(@"GHOSTSculptPieView");
  while (todo.count) {
    UIView *v = todo.lastObject;
    [todo removeLastObject];
    if ([v isKindOfClass:cls]) {
      return v;
    }
    [todo addObjectsFromArray:v.subviews];
  }
  return nil;
}

static void pie_trace_frame(UIView *pie)
{
  NSMutableArray *rings = [NSMutableArray array];
  Class disc_class = NSClassFromString(@"GHOSTPieElement");
  for (UIView *ring in pie.subviews) {
    UIVisualEffectView *glass = (UIVisualEffectView *)ring.subviews.firstObject;
    if (![ring.accessibilityIdentifier hasPrefix:@"pie.ring"] ||
        ![glass isKindOfClass:UIVisualEffectView.class])
    {
      continue;
    }
    CALayer *shown = ring.layer.presentationLayer ?: ring.layer;
    const CGAffineTransform t = shown.affineTransform;
    /* (Where the pie's centre is drawn: the name's button is centred on it.) */
    CGPoint centre = CGPointZero;
    for (UIView *sub in pie.subviews) {
      if ([sub isKindOfClass:UIButton.class]) {
        centre = sub.center;
      }
    }
    const CGFloat ax = centre.x - CGRectGetMidX(pie.bounds);
    float opacity = 0.0f;
    int discs = 0;
    for (UIView *disc in glass.contentView.subviews) {
      if (![disc isKindOfClass:disc_class] || disc.hidden) {
        continue;
      }
      discs++;
      for (UIView *part in disc.subviews) {
        if ([part isKindOfClass:UIImageView.class]) {
          opacity = std::max(opacity, (part.layer.presentationLayer ?: part.layer).opacity);
        }
      }
    }
    [rings addObject:@[
      @([ring.accessibilityIdentifier hasSuffix:@"leaving"]),
      @(t.tx - ax * (1.0 - t.a)),
      @(t.a),
      @(opacity),
      @(discs)
    ]];
  }
  [g_pie_trace addObject:@[ @((CACurrentMediaTime() - g_pie_trace_from) * 1000.0), rings ]];
}

static void pie_trace_tick(CADisplayLink *link)
{
  if (CACurrentMediaTime() > g_pie_trace_until) {
    [link invalidate];
    return;
  }
  if (UIView *pie = pie_trace_pie()) {
    pie_trace_frame(pie);
  }
}

static void pie_trace_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  id frames = @[];
  for (NSString *line in
       [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    if ([line hasPrefix:@"id "]) {
      token = [line substringFromIndex:3];
    }
    else if ([line hasPrefix:@"arm "]) {
      g_pie_trace = [NSMutableArray array];
      g_pie_trace_from = CACurrentMediaTime();
      g_pie_trace_until = g_pie_trace_from + [line substringFromIndex:4].doubleValue;
      SHPieTraceTicker *ticker = [[SHPieTraceTicker alloc] init];
      ticker.frame = ^(CADisplayLink *l) {
        pie_trace_tick(l);
      };
      CADisplayLink *link = [CADisplayLink displayLinkWithTarget:ticker selector:@selector(tick:)];
      [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    }
    else if ([line isEqualToString:@"result"]) {
      frames = g_pie_trace ?: @[];
    }
  }
  NSData *data = [NSJSONSerialization dataWithJSONObject:@{@"token" : token, @"frames" : frames}
                                                 options:0
                                                   error:nil];
  write_answer(@"sharit_pie_trace.json",
               [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding]);
}

/**
 * `Documents/sharit_gamepad_request`: `id <token>`, then `off` (no made-up controller: the real
 * one, if any) or `pad <buttons> <lx> <ly> <rx> <ry> <lt> <rt>` (the #GHOST_TGamepadButton bits
 * held, the sticks -1..1 with up and right positive, the triggers 0..1), and `power <byte>` its
 * battery as a Switch 2 Joy-Con's "Power Info" byte (-1: none read; it stays across `pad`). The
 * state stays until the next request. The answer, in `run/sharit_gamepad.txt`: `done <token>`.
 */
static void gamepad_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (w.count == 0 || w[0].length == 0) {
      continue;
    }
    float axes[6] = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f};
    if ([w[0] isEqualToString:@"id"] && w.count > 1) {
      token = w[1];
    }
    else if ([w[0] isEqualToString:@"off"]) {
      GHOST_iosBenchGamepadSet(0, 0, axes);
      GHOST_iosBenchGamepadPower(-1);
      GHOST_iosBenchGamepadBattery(-1.0f, -1);
    }
    else if ([w[0] isEqualToString:@"battery"] && w.count >= 3) {
      /* A controller iPadOS knows: its battery level 0..1 (-1: it reports none) and state (-1
       * unknown, 0 on battery, 1 charging, 2 full). */
      GHOST_iosBenchGamepadBattery(w[1].floatValue, w[2].intValue);
    }
    else if ([w[0] isEqualToString:@"power"] && w.count >= 2) {
      GHOST_iosBenchGamepadPower(w[1].intValue);
    }
    else if ([w[0] isEqualToString:@"pad"] && w.count >= 8) {
      for (int i = 0; i < 6; i++) {
        axes[i] = w[2 + i].floatValue;
      }
      GHOST_iosBenchGamepadSet(1, uint32_t(w[1].longLongValue), axes);
    }
  }
  /* -=S=- (editors, 12-15) A connected controller keeps the main loop turning (`WM_ios_loop_busy`,
   * "gamepad"), and its buttons are read once per turn. The made-up one, set while the loop was
   * stopped (the idle stop), woke nothing: the next heartbeat found it up to a second later, and
   * a short press before that was never seen (`test_gamepad_wake.py`). */
  GHOST_iosPerfWake();
  write_answer(@"sharit_gamepad.txt", [NSString stringWithFormat:@"done %@\n", token]);
}

/**
 * `Documents/sharit_keyboard_request` (editors, 12-08): hardware keys, as UIKit gives them
 * (`GHOST_iosBenchKey`): `id <token>`, then lines `down|up <usage> <flags> <text> <ignoring>`, the
 * key's HID usage and #UIKeyModifierFlags in decimal, its text with and without the modifiers in
 * UTF-8 hex (`-`: none). All lines at once, in order (the bench waits between requests for a held
 * key). The answer, in `run/sharit_keyboard.txt`: `done <token>` and per line 1 (Blender took it)
 * or 0 (a text field typed it, or not Blender's keys).
 */
static NSString *hex_text(NSString *hex)
{
  if ([hex isEqualToString:@"-"]) {
    return @"";
  }
  NSMutableData *data = [NSMutableData data];
  for (NSUInteger i = 0; i + 1 < hex.length; i += 2) {
    const uint8_t byte = uint8_t(strtol([hex substringWithRange:NSMakeRange(i, 2)].UTF8String,
                                        nullptr, 16));
    [data appendBytes:&byte length:1];
  }
  return [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding] ?: @"";
}

static void keyboard_request_read(NSString *path)
{
  if (g_pane_watch.armed && g_pane_watch.tap < 0.0) { /* -=S=- (interface, 12-23, rule 22b) */
    g_pane_watch.tap = (CACurrentMediaTime() - g_pane_watch.armed_at) * 1000.0;
  }
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSMutableString *taken = [NSMutableString string];
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (w.count == 0 || w[0].length == 0) {
      continue;
    }
    if ([w[0] isEqualToString:@"id"] && w.count > 1) {
      token = w[1];
    }
    else if (([w[0] isEqualToString:@"down"] || [w[0] isEqualToString:@"up"]) && w.count >= 5) {
      const bool took = GHOST_iosBenchKey(w[1].integerValue,
                                          hex_text(w[3]).UTF8String,
                                          hex_text(w[4]).UTF8String,
                                          w[2].integerValue,
                                          [w[0] isEqualToString:@"down"]);
      [taken appendString:took ? @" 1" : @" 0"];
    }
  }
  write_answer(@"sharit_keyboard.txt", [NSString stringWithFormat:@"done %@%@\n", token, taken]);
}

/**
 * -=S=- (sculpt, 12-20, 1.06 C6) `Documents/sharit_pencil_battery_request`: `id <token>`, then
 * `level <0..100>`, `level unknown` (no level read) or `level off` (back to what Bluetooth reads):
 * a made-up Apple Pencil battery level (`GHOST_iosPencilBatteryBench`; the Mac has no Pencil), or
 * none to only ask. The answer, in `run/sharit_pencil_battery.txt` a moment later (the gauge
 * follows a notification): `done <token>` and the gauge's state (#pencil_gauge_bench_state).
 * (12-21) `accepts <name>` (the rest of the line, maybe empty), any number of them: whether a
 * system-connected peripheral of that name would be connected to (#GHOST_iosPencilBatteryAccepts),
 * answered after the state as `accept0=1 accept1=0 ...` in their order.
 */
static void pencil_battery_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSMutableString *accepts = [NSMutableString string];
  int accepts_count = 0;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if ([line isEqualToString:@"accepts"] || [line hasPrefix:@"accepts "]) {
      NSString *name = line.length > 8 ? [line substringFromIndex:8] : @"";
      [accepts appendFormat:@" accept%d=%d",
                            accepts_count++,
                            GHOST_iosPencilBatteryAccepts(name.UTF8String) ? 1 : 0];
    }
    else if (w.count >= 2 && [w[0] isEqualToString:@"id"]) {
      token = w[1];
    }
    else if (w.count >= 2 && [w[0] isEqualToString:@"level"]) {
      GHOST_iosPencilBatteryBench([w[1] isEqualToString:@"unknown"] ? -1 :
                                  [w[1] isEqualToString:@"off"]     ? -2 :
                                                                      w[1].intValue);
    }
  }
  GHOST_iosPerfWake();
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(0.4 * NSEC_PER_SEC)),
                 dispatch_get_main_queue(),
                 ^{
                   write_answer(@"sharit_pencil_battery.txt",
                                [NSString stringWithFormat:@"done %@ %@%@\n",
                                                           token,
                                                           blender::ed::sharit::pencil_gauge_bench_state(),
                                                           accepts]);
                 });
}

/* -=S=- (sculpt, 12-23, UX rule 27) What follows the dock's width edge, frame by frame. */
struct DockWatched {
  __weak UIView *view;
  std::string name;
  /** Its left edge less the column's when the watch began. */
  CGFloat base = 0.0;
  int off = 0;
  CGFloat worst = 0.0;
};
static std::vector<DockWatched> g_dock_watched;
static CFRunLoopObserverRef g_dock_observer = nullptr;
static int g_dock_frames = 0, g_dock_moves = 0;
/** (Rule 32) The drawer's divider, and how far a dock view's bottom was below it (frames, worst). */
static __weak UIView *g_drawer_divider = nil;
static int g_below_frames = 0;
static CGFloat g_below_worst = 0.0;
static std::string g_below_name;
/** Frames with a dock view below it before UIKit laid the views out for this frame. */
static int g_below_unlaid = 0;
/** (Rule 31) The brightest a handle's light was: an upright one's, a level one's. */
static CGFloat g_glow_upright = 0.0, g_glow_level = 0.0;
static CGFloat g_dock_last_left = -1.0;

/** The column's left edge as the frame has laid it out now (-1: no pane open). */
static CGFloat dock_left_now()
{
  CGFloat left = CGFLOAT_MAX;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    DockSlot slot;
    if (frame_dock_pane_slot(DockPane(i), &slot) && slot.width > 0) {
      left = MIN(left, CGFloat(slot.x));
    }
  }
  return left == CGFLOAT_MAX ? -1.0 : left;
}

/** The column's foot (points from the window's top). */
static CGFloat dock_foot_now()
{
  CGFloat foot = 0.0;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    DockSlot slot;
    if (frame_dock_pane_slot(DockPane(i), &slot)) {
      foot = MAX(foot, CGFloat(slot.y + slot.height));
    }
  }
  return foot;
}

/** The watched views' lowest foot below the drawer's divider now (points; under 0: none is), and
 * which. */
static CGFloat dock_below_divider(UIView *in, const std::string **r_name)
{
  UIView *d = g_drawer_divider;
  CGFloat worst = -1.0;
  if (d == nil || d.hidden || d.window == nil || d.bounds.size.width <= d.bounds.size.height) {
    return worst;
  }
  const CGFloat line = CGRectGetMidY([d convertRect:d.bounds toView:in]);
  for (const DockWatched &w : g_dock_watched) {
    UIView *v = w.view;
    if (v == nil || v.window == nil || v.hidden) {
      continue;
    }
    const CGFloat over = CGRectGetMaxY([v convertRect:v.bounds toView:in]) - line;
    if (over > worst) {
      worst = over;
      *r_name = &w.name;
    }
  }
  return worst;
}

/** Every native view that stands at the column's left side (from 90 pt left of it to 1 pt right),
 * below the top row: the panes' own views, and what is placed beside them. */
static void dock_watch_collect(UIView *v, UIView *root, const CGFloat left, const int depth)
{
  for (UIView *sub in v.subviews) {
    if (sub.hidden || sub.alpha < 0.01) {
      continue;
    }
    const CGRect f = [sub convertRect:sub.bounds toView:root];
    const bool beside = f.origin.x >= left - 90.0 && f.origin.x <= left + 1.0 &&
                        CGRectGetMaxY(f) > 120.0 && f.size.height > 20.0 && f.size.width > 0.5;
    if (beside) {
      NSString *said = sub.accessibilityIdentifier ?: sub.accessibilityLabel;
      std::string name = NSStringFromClass(sub.class).UTF8String;
      if (said.length > 0) {
        name += std::string("(") + said.UTF8String + ")";
      }
      for (char &c : name) {
        c = (c == ' ' || c == '|') ? '_' : c;
      }
      g_dock_watched.push_back({sub, name, f.origin.x - left});
    }
    if (depth < 3 && ![sub isKindOfClass:UIScrollView.class]) { /* (Its content is clipped.) */
      dock_watch_collect(sub, root, left, depth + 1);
    }
  }
}

static UIView *drawer_divider_find(UIView *v, const int depth)
{
  for (UIView *sub in v.subviews) {
    if ([sub.accessibilityLabel isEqualToString:@"Drawer divider"]) {
      return sub;
    }
    if (UIView *found = depth < 2 ? drawer_divider_find(sub, depth + 1) : nil) {
      return found;
    }
  }
  return nil;
}

static void glow_note(UIView *v, const int depth)
{
  for (UIView *sub in v.subviews) {
    if ([sub isKindOfClass:SHEdgeGlow.class]) {
      const CGFloat shown = sub.hidden ? 0.0 : (sub.layer.presentationLayer ?: sub.layer).opacity;
      CGFloat &most = sub.bounds.size.height > sub.bounds.size.width ? g_glow_upright : g_glow_level;
      most = MAX(most, shown);
    }
    else if (depth < 2) {
      glow_note(sub, depth + 1);
    }
  }
}

static void dock_watch_stop()
{
  if (g_dock_observer) {
    CFRunLoopRemoveObserver(CFRunLoopGetMain(), g_dock_observer, kCFRunLoopCommonModes);
    CFRelease(g_dock_observer);
    g_dock_observer = nullptr;
  }
}

static void dock_watch_start()
{
  dock_watch_stop();
  g_dock_watched.clear();
  g_dock_frames = g_dock_moves = 0;
  g_glow_upright = g_glow_level = 0.0;
  g_below_frames = 0;
  g_below_worst = 0.0;
  g_below_name.clear();
  g_below_unlaid = 0;
  UIView *root = native_container();
  g_drawer_divider = drawer_divider_find(root, 0);
  g_dock_last_left = dock_left_now();
  if (root == nil) {
    return;
  }
  if (g_dock_last_left >= 0.0) {
    dock_watch_collect(root, root, g_dock_last_left, 0);
  }
  /* Just before Core Animation's own observer (order 2000000) commits: what is read here is what
   * this frame shows. */
  g_dock_observer = CFRunLoopObserverCreateWithHandler(
      nullptr, kCFRunLoopBeforeWaiting | kCFRunLoopExit, true, 1999000,
      ^(CFRunLoopObserverRef, CFRunLoopActivity) {
        const CGFloat left = dock_left_now();
        UIView *in = native_container();
        glow_note(in, 0);
        if (left < 0.0 || in == nil) {
          return;
        }
        g_dock_frames++;
        static CGFloat last_foot = 0.0;
        const CGFloat foot = dock_foot_now();
        g_dock_moves += fabs(left - g_dock_last_left) > 0.01 || fabs(foot - last_foot) > 0.01;
        g_dock_last_left = left;
        last_foot = foot;
        /* A pane's place is set; the views in it (its scroll, its glass) get theirs when Core
         * Animation lays the frame out, in the commit that follows: read after that layout, or a
         * pane made more than the gap shorter seems to stand over the drawer. */
        const std::string *name = nullptr;
        g_below_unlaid += dock_below_divider(in, &name) > 1.0 ? 1 : 0;
        [in layoutIfNeeded];
        for (const DockWatched &w : g_dock_watched) {
          [w.view layoutIfNeeded];
        }
        const CGFloat over = dock_below_divider(in, &name);
        g_below_frames += over > 1.0 ? 1 : 0;
        if (over > g_below_worst) {
          g_below_worst = over;
          g_below_name = *name;
        }
        for (DockWatched &w : g_dock_watched) {
          UIView *v = w.view;
          if (v == nil || v.window == nil || v.hidden) {
            continue;
          }
          const CGRect at = [v convertRect:v.bounds toView:in];
          const CGFloat x = at.origin.x;
          const CGFloat off = fabs(x - left - w.base);
          w.off += off > 1.0 ? 1 : 0;
          w.worst = MAX(w.worst, off);
        }
      });
  CFRunLoopAddObserver(CFRunLoopGetMain(), g_dock_observer, kCFRunLoopCommonModes);
}

/** `frames=<n> moves=<n> |<name>:<frames more than 1 pt off>:<the worst, pt>|...` */
static NSString *dock_watch_said()
{
  NSMutableString *s = [NSMutableString
      stringWithFormat:@"frames=%d moves=%d glow_upright=%d glow_level=%d below=%d "
                       @"below_worst=%d below_unlaid=%d below_name=%s ", g_dock_frames, g_dock_moves,
                       int(round(g_glow_upright * 100.0)), int(round(g_glow_level * 100.0)),
                       g_below_frames, int(round(g_below_worst)), g_below_unlaid,
                       g_below_name.empty() ? "-" : g_below_name.c_str()];
  [s appendFormat:@"%@ ", drawer_lit_bench_state()];
  for (const DockWatched &w : g_dock_watched) {
    [s appendFormat:@"|%s:%d:%.1f", w.name.c_str(), w.off, w.worst];
  }
  return s;
}

/**
 * -=S=- (sculpt, 12-21, UX rule 14) `Documents/sharit_dock_edge_request`: `id <token>`, then
 * `default` (the column back to its default width, a test's set-up) or nothing to only ask. -=S=-
 * (12-23, rule 27) `watch` starts a frame by frame watch of what stands at the column's left side,
 * `seen` ends it: the answer is then what it saw (#dock_watch_said). The answer, in `run/sharit_dock_edge.txt` a moment later: `done <token>` and the edge's state
 * (#dock_edge_bench_state).
 */
static void dock_edge_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  NSString *seen = nil;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [[line stringByTrimmingCharactersInSet:NSCharacterSet
                                                                        .whitespaceCharacterSet]
        componentsSeparatedByString:@" "];
    if (w.count >= 2 && [w[0] isEqualToString:@"id"]) {
      token = w[1];
    }
    else if (w.count >= 1 && [w[0] isEqualToString:@"default"]) {
      enqueue_edit(nullptr, [](bContext *) { frame_set_dock_width(frame_dock_default_width()); });
    }
    else if (w.count >= 1 && [w[0] isEqualToString:@"watch"]) {
      dock_watch_start();
    }
    else if (w.count >= 1 && [w[0] isEqualToString:@"seen"]) {
      dock_watch_stop();
      seen = dock_watch_said();
    }
  }
  GHOST_iosPerfWake();
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(0.5 * NSEC_PER_SEC)),
                 dispatch_get_main_queue(),
                 ^{
                   write_answer(@"sharit_dock_edge.txt",
                                [NSString stringWithFormat:@"done %@ %@\n",
                                                           token,
                                                           seen ?: blender::ed::sharit::dock_edge_bench_state()]);
                 });
}

/**
 * -=S=- (sculpt, 12-22, UX rule 17) `Documents/sharit_editors_list_request`: `id <token>`, then
 * `open`: opens the Editors list (#editors_list_bench_open), which Touch has no way to now; the
 * tests that set editors up through it keep running. Without `open` it only asks. The answer, in
 * `run/sharit_editors_list.txt`: `done <token> makes=<0|1>` (#drawer_tap_makes_one: a tap on the
 * Drawer icon would make a drawer). An opened list then animates in: wait for its rows.
 */
static void editors_list_request_read(NSString *path)
{
  NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:nil];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSString *token = @"";
  bool open = false;
  for (NSString *line in [text componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet])
  {
    NSArray<NSString *> *w = [line componentsSeparatedByString:@" "];
    if (w.count >= 2 && [w[0] isEqualToString:@"id"]) {
      token = w[1];
    }
    open |= [w[0] isEqualToString:@"open"];
  }
  const bool makes = blender::ed::sharit::drawer_tap_makes_one();
  if (open) {
    blender::ed::sharit::editors_list_bench_open();
  }
  GHOST_iosPerfWake();
  write_answer(@"sharit_editors_list.txt",
               [NSString stringWithFormat:@"done %@ makes=%d\n", token, makes ? 1 : 0]);
}

static MTKView *metal_view_in(UIView *view)
{
  if ([view isKindOfClass:MTKView.class]) {
    return (MTKView *)view;
  }
  for (UIView *sub in view.subviews) {
    if (MTKView *found = metal_view_in(sub)) {
      return found;
    }
  }
  return nil;
}

/** When Blender's loop last ran (#dev_bench_tick is called in it), and how many of its turns
 * were not started by #mac_background_frames. */
static double g_loop_time = 0.0;
static uint64_t g_loop_turns_own = 0;
static bool g_driven_frame = false;

/**
 * On the Mac the bench app is an iPad app in a window. When that window is out of sight (another
 * desktop, a full-screen app before it, minimized, the app hidden) macOS can make it a background
 * app: the Metal view pauses itself, and Blender's main loop, which runs in that view's frames,
 * stops. The app is alive and answers nothing: every test "hangs" for as long as somebody uses
 * the Mac that way (11-29: two integration runs lost, and very likely the one "freeze" of that
 * morning; `hang_backtrace.log` said "view paused 1, app state 2"). So when the loop has not run
 * for a quarter of a second, the frames are run from the bench's own timer, 60 a second at most,
 * until the view's own frames come again; and macOS is told the process does work somebody
 * waits for, so it does not slow the timer down (App Nap). Never on an iPad, where an app in the
 * background must stop.
 */
/**
 * The three bench copies (master, interface, editors: bundle ids ending in "", "bench2",
 * "bench3") run at the same time, each in a window of the iPad's size, larger than the Mac's
 * screen. Opened at the same place, the last one launched covers the others whole; macOS then
 * makes those background apps and UIKit holds their sheets back (11-30: the Save test failed
 * that way in two integration runs). So each copy puts its window a step down and right of the
 * one before: a strip of every window stays in sight (the window of copy n is the only one
 * reaching right of copy n-1's and above copy n+1's). Once, a few seconds after launch.
 */
static void mac_place_window()
{
  static bool placed = false;
  static double first_look = 0.0;
  if (placed) {
    return;
  }
  const double now = CACurrentMediaTime();
  if (first_look == 0.0) {
    first_look = now;
  }
  if (now - first_look < 1.0) {
    return; /* (The scene settles first.) */
  }
  placed = true;
  NSString *bundle = NSBundle.mainBundle.bundleIdentifier ?: @"";
  const int copy = [bundle hasSuffix:@"bench3"] ? 2 : [bundle hasSuffix:@"bench2"] ? 1 : 0;
  UIWindowScene *scene = nil;
  for (UIWindow *w in shown_windows()) {
    if (metal_view_in(w) != nil) {
      scene = w.windowScene;
      break;
    }
  }
  if (scene == nil) {
    placed = false;
    return;
  }
  const CGSize size = scene.coordinateSpace.bounds.size;
  UIWindowSceneGeometryPreferencesMac *prefs = [[UIWindowSceneGeometryPreferencesMac alloc]
      initWithSystemFrame:CGRectMake(80.0 * copy, 40.0 + 40.0 * copy, size.width, size.height)];
  [scene requestGeometryUpdateWithPreferences:prefs
                                 errorHandler:^(NSError *error) {
                                   NSLog(@"SHARiT bench: window not placed: %@", error);
                                 }];
}

static void mac_background_frames()
{
  if (!NSProcessInfo.processInfo.isiOSAppOnMac) {
    return;
  }
  mac_place_window();
  static id<NSObject> activity = nil;
  if (activity == nil) {
    activity = [NSProcessInfo.processInfo
        beginActivityWithOptions:(NSActivityUserInitiatedAllowingIdleSystemSleep |
                                  NSActivityLatencyCritical)
                          reason:@"SHARiT test bench"];
  }
  if (g_driven_frame || g_loop_time == 0.0) {
    return; /* (Inside a frame of ours, a run loop turned; or the loop has not started yet.) */
  }
  if (GHOST_iosLoopAsleep()) {
    return; /* (Stopped on purpose, F7 step 4: not a stalled view.) */
  }
  static bool driving = false;
  static int stale = 0;
  static uint64_t turns_at_start = 0;
  const double since = CACurrentMediaTime() - g_loop_time;
  if (!driving) {
    /* (Three looks in a row: one long turn of the loop alone is not a stop.) */
    stale = since > 0.25 ? stale + 1 : 0;
    if (stale < 3) {
      return;
    }
    stale = 0;
    driving = true;
    turns_at_start = g_loop_turns_own;
  }
  else if (g_loop_turns_own != turns_at_start) {
    driving = false; /* The view's own frames are back. */
    return;
  }
  if (since < 1.0 / 60.0) {
    return;
  }
  static __weak MTKView *view = nil;
  if (view == nil) {
    for (UIWindow *w in shown_windows()) {
      if (MTKView *found = metal_view_in(w)) {
        view = found;
        break;
      }
    }
  }
  MTKView *v = view;
  if (v == nil) {
    return;
  }
  g_driven_frame = true;
  [v draw];
  g_driven_frame = false;
}

/** F7 step 4: while the main loop is stopped, a test's Python request (`Documents/run/*.py`, run
 * by a turn of the loop) wakes it. (Touch scripts and the other requests are read here, on this
 * timer, and their touches wake the loop themselves.) */
static void wake_for_python_requests()
{
  static double next_look = 0.0;
  const double now = CACurrentMediaTime();
  /* -=S=- (usd, 12-23) A test's script marks the bench as in use too, as its touches and views
   * requests do: otherwise, after a fresh launch, the loop looked for scripts only every two
   * seconds (#dev_bench_tick) and every `b.py` of a reset took about two seconds. Looked for here
   * four times a second while the bench is not in use and the loop runs (in use, the loop itself
   * looks ten times a second); sixty while the loop is stopped, which it also wakes. */
  const bool asleep = GHOST_iosLoopAsleep();
  const bool in_use = now - g_last_request < 60.0;
  if (now < next_look || (!asleep && in_use)) {
    return;
  }
  next_look = now + (asleep ? 1.0 / 60.0 : 0.25);
  const std::string dir = documents_dir() + "/run";
  if (DIR *d = opendir(dir.c_str())) {
    bool found = false;
    while (dirent *entry = readdir(d)) {
      const size_t n = strlen(entry->d_name);
      if (entry->d_type == DT_REG && n > 3 && strcmp(entry->d_name + n - 3, ".py") == 0) {
        found = true;
        break;
      }
    }
    closedir(d);
    if (found) {
      g_last_request = now;
      if (asleep) {
        GHOST_iosPerfWake();
      }
    }
  }
}

static void watcher_tick()
{
  /* -=S=- (interface, 12-11, gp-master's profile: 9.4 % of the bench's main thread under a
   * played Pencil stroke) While a recording plays, its next step and the wake for a script (a
   * test samples the app under a held stroke), not the record request's look, so the bench's
   * stroke timings come closer to the iPad's. */
  wake_for_python_requests();
  if (g_playing && !g_recording) {
    g_last_request = CACurrentMediaTime();
    play_step();
    return;
  }
  if (g_recording) {
    g_last_request = CACurrentMediaTime();
    record_sample();
  }
  else {
    static double next_record_look = 0.0;
    const double now = CACurrentMediaTime();
    if (now >= next_record_look) {
      next_record_look = now + (now - g_last_request < 60.0 ? 0.02 : 0.5);
      const std::string record = documents_dir() + "/sharit_record_request";
      if (access(record.c_str(), F_OK) == 0) {
        g_last_request = now;
        record_request_read([NSString stringWithUTF8String:record.c_str()]);
      }
    }
  }
  if (g_playing) {
    g_last_request = CACurrentMediaTime();
    play_step();
    return;
  }
  /* Two `access` calls a twentieth of a second while the bench is in use, twice a second
   * otherwise. */
  static double next_look = 0.0;
  const double now = CACurrentMediaTime();
  if (now < next_look) {
    return;
  }
  next_look = now + (now - g_last_request < 60.0 ? 0.02 : 0.5);
  const std::string docs = documents_dir();
  const std::string touch = docs + "/sharit_touch_request";
  const std::string views = docs + "/sharit_views_request";
  if (access(views.c_str(), F_OK) == 0) {
    g_last_request = now;
    views_request_read([NSString stringWithUTF8String:views.c_str()]);
  }
  if (access(touch.c_str(), F_OK) == 0) {
    g_last_request = now;
    touch_request_read([NSString stringWithUTF8String:touch.c_str()]);
  }
  const std::string hover = docs + "/sharit_hover_request";
  if (access(hover.c_str(), F_OK) == 0) {
    g_last_request = now;
    hover_request_read([NSString stringWithUTF8String:hover.c_str()]);
  }
  const std::string look = docs + "/sharit_look_request";
  if (access(look.c_str(), F_OK) == 0) {
    g_last_request = now;
    look_request_read([NSString stringWithUTF8String:look.c_str()]);
  }
  const std::string menu = docs + "/sharit_menu_request";
  if (access(menu.c_str(), F_OK) == 0) {
    g_last_request = now;
    menu_request_read([NSString stringWithUTF8String:menu.c_str()]);
  }
  const std::string objects_drop = docs + "/sharit_objects_drop_request";
  if (access(objects_drop.c_str(), F_OK) == 0) {
    g_last_request = now;
    objects_drop_request_read([NSString stringWithUTF8String:objects_drop.c_str()]);
  }
  const std::string pencil = docs + "/sharit_pencil_request";
  if (access(pencil.c_str(), F_OK) == 0) {
    g_last_request = now;
    pencil_request_read([NSString stringWithUTF8String:pencil.c_str()]);
  }
  const std::string pointer = docs + "/sharit_pointer_request"; /* -=S=- (editors, 12-16) */
  if (access(pointer.c_str(), F_OK) == 0) {
    g_last_request = now;
    pointer_request_read([NSString stringWithUTF8String:pointer.c_str()]);
  }
  const std::string pane_watch = docs + "/sharit_pane_watch_request"; /* -=S=- (interface) */
  if (access(pane_watch.c_str(), F_OK) == 0) {
    g_last_request = now;
    pane_watch_request_read([NSString stringWithUTF8String:pane_watch.c_str()]);
  }
  const std::string pointer_style = docs + "/sharit_pointer_style_request"; /* -=S=- (interface) */
  if (access(pointer_style.c_str(), F_OK) == 0) {
    g_last_request = now;
    pointer_style_request_read([NSString stringWithUTF8String:pointer_style.c_str()]);
  }
  const std::string pointer_kinds = docs + "/sharit_pointer_kinds_request"; /* -=S=- (usd, A47) */
  if (access(pointer_kinds.c_str(), F_OK) == 0) {
    g_last_request = now;
    pointer_kinds_request_read([NSString stringWithUTF8String:pointer_kinds.c_str()]);
  }
  const std::string pie_trace = docs + "/sharit_pie_trace_request"; /* -=S=- (usd, rule 38) */
  if (access(pie_trace.c_str(), F_OK) == 0) {
    g_last_request = now;
    pie_trace_request_read([NSString stringWithUTF8String:pie_trace.c_str()]);
  }
  const std::string gamepad = docs + "/sharit_gamepad_request";
  if (access(gamepad.c_str(), F_OK) == 0) {
    g_last_request = now;
    gamepad_request_read([NSString stringWithUTF8String:gamepad.c_str()]);
  }
  const std::string keyboard = docs + "/sharit_keyboard_request";
  if (access(keyboard.c_str(), F_OK) == 0) {
    g_last_request = now;
    keyboard_request_read([NSString stringWithUTF8String:keyboard.c_str()]);
  }
  const std::string dock_edge = docs + "/sharit_dock_edge_request";
  if (access(dock_edge.c_str(), F_OK) == 0) {
    g_last_request = now;
    dock_edge_request_read([NSString stringWithUTF8String:dock_edge.c_str()]);
  }
  const std::string editors_list = docs + "/sharit_editors_list_request";
  if (access(editors_list.c_str(), F_OK) == 0) {
    g_last_request = now;
    editors_list_request_read([NSString stringWithUTF8String:editors_list.c_str()]);
  }
  const std::string pencil_battery = docs + "/sharit_pencil_battery_request";
  if (access(pencil_battery.c_str(), F_OK) == 0) {
    g_last_request = now;
    pencil_battery_request_read([NSString stringWithUTF8String:pencil_battery.c_str()]);
  }
}

static void row_alone_request_read(NSString *path)
{
  NSString *text = [[NSString stringWithContentsOfFile:path
                                             encoding:NSUTF8StringEncoding
                                                error:nil]
      stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
  [NSFileManager.defaultManager removeItemAtPath:path error:nil];
  NSArray<NSString *> *parts = [text componentsSeparatedByString:@"|"];
  const std::string prop_id = parts.firstObject.UTF8String ?: "";
  const std::string label = parts.count > 1 ? parts[1].UTF8String : "";
  next_turn([prop_id, label](bContext *C) {
    std::string answer = "refused: no node editor";
    wmWindowManager *wm = CTX_wm_manager(C);
    for (wmWindow &win : wm->windows) {
      bScreen *screen = WM_window_get_active_screen(&win);
      ED_screen_areas_iter (&win, screen, area) {
        if (area->spacetype != SPACE_NODE) {
          continue;
        }
        ARegion *region = BKE_area_find_region_type(area, RGN_TYPE_WINDOW);
        if (region == nullptr) {
          continue;
        }
        answer = "refused: no button " + prop_id + " '" + label + "'";
        for (ui::Block &block : region->runtime->uiblocks) {
          for (ui::Button &but : block.buttons()) {
            if (but.rnaprop == nullptr || prop_id != RNA_property_identifier(but.rnaprop) ||
                but.str.find(label) == std::string::npos)
            {
              continue;
            }
            /* The button's middle in region pixels, as a finger's tap gives it (a node block is
             * laid out in the editor's 2D view). */
            float px = 0.0f, py = 0.0f;
            ui::view2d_view_to_region_fl(
                &region->v2d, BLI_rctf_cent_x(&but.rect), BLI_rctf_cent_y(&but.rect), &px, &py);
            const int xy[2] = {int(px), int(py)};
            answer = panel_row_open_alone(C, region, xy) ? "opened" : "refused: not alone";
            goto done;
          }
        }
      }
    }
  done:;
    const std::string out = documents_dir() + "/run/sharit_row_alone.txt";
    [[NSString stringWithUTF8String:answer.c_str()]
        writeToFile:[NSString stringWithUTF8String:out.c_str()]
         atomically:YES
           encoding:NSUTF8StringEncoding
              error:nil];
  });
}

void dev_bench_stick_lift()
{
  g_stick_lift = CACurrentMediaTime();
  g_stick_lift_waits = true;
  g_steps_after_lift = 0;
}

void dev_bench_orbit(const bool stepped)
{
  if (stepped) {
    g_orbit_last = CACurrentMediaTime();
    g_orbit_this_turn = true;
    /* A step after the lift, the stick or a controller turning the view again: each one said
     * (the first few), so a view that moves after the lift is not put down to the lift. */
    if (g_stick_lift > 0.0 && g_orbit_last > g_stick_lift && g_steps_after_lift < 4) {
      g_steps_after_lift++;
      trace("stick: an orbit step %.3f s after the lift", g_orbit_last - g_stick_lift);
    }
    return;
  }
  if (!g_stick_lift_waits) {
    return;
  }
  /* The first turn without a step after the stick's lift: the orbit it ended has stopped. */
  g_stick_lift_waits = false;
  if (g_orbit_last > g_stick_lift - 5.0) {
    trace("stick: end sample sent %.3f, lift handled %.3f, last orbit step %.3f",
          g_end_sent,
          g_stick_lift,
          g_orbit_last);
  }
}

/**
 * -=S=- (editors, 12-16) The slow turn after the stick's lift (once in 15 runs: 0.00027 rad every
 * 0.2 s, no controller orbit step): each turn, the largest 3D view's rotation against the last
 * turn's. When it changed with no orbit step of the controller in that turn, one trace line says
 * what could have written it: a smooth view running, the window's modal operators, the view's
 * camera and lock state. At most one line a second, so a long turn stays readable.
 */
static void view_turn_watch()
{
  static float last[4] = {0.0f, 0.0f, 0.0f, 0.0f};
  static const void *last_rv3d = nullptr;
  static double last_said = 0.0;
  const bool orbit = g_orbit_this_turn;
  g_orbit_this_turn = false;
  Main *bmain = G_MAIN;
  wmWindowManager *wm = bmain ? static_cast<wmWindowManager *>(bmain->wm.first()) : nullptr;
  wmWindow *win = wm ? static_cast<wmWindow *>(wm->windows.first()) : nullptr;
  bScreen *screen = win ? BKE_workspace_active_screen_get(win->workspace_hook) : nullptr;
  if (screen == nullptr) {
    return;
  }
  ScrArea *best = nullptr;
  for (ScrArea &area : screen->areabase) {
    if (area.spacetype == SPACE_VIEW3D &&
        (best == nullptr || area.winx * area.winy > best->winx * best->winy))
    {
      best = &area;
    }
  }
  ARegion *region = best ? BKE_area_find_region_type(best, RGN_TYPE_WINDOW) : nullptr;
  RegionView3D *rv3d = region ? static_cast<RegionView3D *>(region->regiondata) : nullptr;
  if (rv3d == nullptr) {
    last_rv3d = nullptr;
    return;
  }
  const bool same_view = last_rv3d == rv3d;
  const float dot = std::fabs(last[0] * rv3d->viewquat[0] + last[1] * rv3d->viewquat[1] +
                              last[2] * rv3d->viewquat[2] + last[3] * rv3d->viewquat[3]);
  const bool changed = same_view && memcmp(last, rv3d->viewquat, sizeof(last)) != 0;
  memcpy(last, rv3d->viewquat, sizeof(last));
  last_rv3d = rv3d;
  /* For 3 s after the stick's lift: every turn counted, every change said (no filter). */
  static int turns_after_lift = 0;
  static double counted_lift = 0.0;
  if (g_stick_lift > 0.0) {
    const double since = CACurrentMediaTime() - g_stick_lift;
    if (counted_lift != g_stick_lift) {
      counted_lift = g_stick_lift;
      turns_after_lift = 0;
    }
    if (since < 3.0) {
      turns_after_lift++;
      if (changed) {
        trace("view: after the lift %.3f s (turn %d): rotation now %.7f %.7f %.7f %.7f, "
              "orbit step this turn %d",
              since,
              turns_after_lift,
              rv3d->viewquat[0],
              rv3d->viewquat[1],
              rv3d->viewquat[2],
              rv3d->viewquat[3],
              int(orbit));
      }
    }
    else if (turns_after_lift > 0) {
      trace("view: %d turns of the loop in the 3 s after the lift", turns_after_lift);
      turns_after_lift = 0;
    }
  }
  if (!changed || orbit) {
    return;
  }
  const double now = CACurrentMediaTime();
  if (now - last_said < 1.0) {
    return;
  }
  last_said = now;
  std::string modal;
  for (wmEventHandler &handler : win->runtime->modalhandlers) {
    if (handler.type == WM_HANDLER_TYPE_OP) {
      if (const wmOperator *op = reinterpret_cast<wmEventHandler_Op *>(&handler)->op) {
        modal += std::string(" ") + op->type->idname;
      }
    }
  }
  const View3D *v3d = reinterpret_cast<const View3D *>(best->spacedata.first());
  trace("view: turned %.6f rad with no controller orbit step; smooth view %s; modal [%s ]; "
        "persp %d view %d; lock camera %d, object %s, cursor %d; %.3f s after the stick's lift",
        2.0 * std::acos(std::min(1.0f, dot)),
        rv3d->smooth_timer ? "running" : "no",
        modal.c_str(),
        int(rv3d->persp),
        int(rv3d->view),
        int((v3d->flag2 & V3D_LOCK_CAMERA) != 0),
        v3d->ob_center ? v3d->ob_center->id.name + 2 : "-",
        int(v3d->ob_center_cursor),
        g_stick_lift > 0.0 ? now - g_stick_lift : -1.0);
}

bool dev_bench_tick()
{
  view_turn_watch();
  g_loop_time = CACurrentMediaTime();
  if (!g_driven_frame) {
    g_loop_turns_own++;
  }
  /* Blender's own interface is read here, in Blender's turn of the loop (not from the timer:
   * its blocks are Blender's own). */
  static double next_look = 0.0;
  const double now = CACurrentMediaTime();
  if (now >= next_look) {
    next_look = now + (now - g_last_request < 60.0 ? 0.02 : 0.5);
    const std::string request = documents_dir() + "/sharit_blender_ui_request";
    if (access(request.c_str(), F_OK) == 0) {
      g_last_request = now;
      blender_ui_request_read([NSString stringWithUTF8String:request.c_str()]);
    }
    /* -=S=- (interface, 12-10) One of a node's buttons tapped alone (#panel_row_open_alone):
     * "<property identifier>|<label>" (the first button of the node editor's with that property
     * whose label holds <label>; "" for any), answered in
     * `run/sharit_row_alone.txt` with "opened" or "refused <why>". */
    const std::string alone = documents_dir() + "/sharit_row_alone_request";
    if (access(alone.c_str(), F_OK) == 0) {
      g_last_request = now;
      row_alone_request_read([NSString stringWithUTF8String:alone.c_str()]);
    }
    /* (F5, 12-06) The blender-drawn ledger: what of Blender's own drawing shows in Touch. */
    const std::string drawn = documents_dir() + "/sharit_blender_drawn_request";
    if (access(drawn.c_str(), F_OK) == 0) {
      g_last_request = now;
      blender_drawn_request_read([NSString stringWithUTF8String:drawn.c_str()]);
    }
  }
  static bool started = false;
  if (!started) {
    started = true;
    /* Its own timer, in every run-loop mode: a script's timing does not hang on Blender's
     * redraws, and a touch being tracked does not stop the next sample. */
    NSTimer *timer = [NSTimer timerWithTimeInterval:1.0 / 120.0
                                            repeats:YES
                                              block:^(NSTimer *) {
                                                mac_background_frames();
                                                watcher_tick();
                                              }];
    [NSRunLoop.mainRunLoop addTimer:timer forMode:NSRunLoopCommonModes];
  }
  return CACurrentMediaTime() - g_last_request < 60.0;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name A link opened, recorded (`_sharit_frame.open_url_record`)
 *
 * A test of a link (Preferences > Donate, `wm.url_open`) checks that the link reaches
 * `-[UIApplication openURL:options:completionHandler:]` without leaving the app: while the
 * recorder is on, that method only records the link and answers "not opened". A native block
 * (`imp_implementationWithBlock`): a Python callback (ctypes) cannot be called in the app.
 * \{ */

static IMP g_open_url_original = nullptr;
static NSMutableArray<NSString *> *g_open_url_seen = nil;

}  // namespace blender::ed::sharit

extern "C" void SHARIT_bench_open_url_record(const bool on)
{
  using namespace blender::ed::sharit;
  Method method = class_getInstanceMethod(UIApplication.class,
                                          @selector(openURL:options:completionHandler:));
  if (method == nullptr) {
    return;
  }
  if (on) {
    g_open_url_seen = [NSMutableArray array];
    if (g_open_url_original == nullptr) {
      IMP recorder = imp_implementationWithBlock(
          ^(UIApplication * /*app*/, NSURL *url, NSDictionary * /*options*/,
            void (^completion)(BOOL)) {
            [g_open_url_seen addObject:url.absoluteString ?: @""];
            if (completion) {
              completion(NO);
            }
          });
      g_open_url_original = method_setImplementation(method, recorder);
    }
  }
  else if (g_open_url_original != nullptr) {
    IMP recorder = method_setImplementation(method, g_open_url_original);
    imp_removeBlock(recorder);
    g_open_url_original = nullptr;
  }
}

extern "C" void SHARIT_bench_open_url_recorded(void (*each)(const char *url, void *user),
                                               void *user)
{
  for (NSString *url in blender::ed::sharit::g_open_url_seen) {
    each(url.UTF8String, user);
  }
}

namespace blender::ed::sharit {

/** \} */

}  // namespace blender::ed::sharit

/** -=S=- (editors, 12-23, 1.06 M8) A pointer's hover at (x, y) in points of the native window, given
 * to the tooltips' own handler: the bench can't make UIKit's hover. \a type: a `UITouchType` (3 the
 * mouse's pointer, 2 the Pencil, 0 a finger), -1 the pointer gone, -2 only asks. \a height: the
 * hover's height (above 0 a Pencil's). Returns the text of the tooltip that shows, "" for none. */
extern "C" __attribute__((used, visibility("default"))) const char *SHARIT_benchTooltip(
    const float x, const float y, const int type, const float height)
{
  static std::string text;
  if (type == -1) {
    [SKTooltip pointerGone];
  }
  else if (type >= 0) {
    [SKTooltip pointerAt:CGPointMake(x, y)
                inWindow:blender::ed::sharit::native_container().window
                    type:UITouchType(type)
                  height:height];
  }
  NSString *shown = SKTooltip.shownTextForCheck;
  text = shown.UTF8String ? shown.UTF8String : "";
  return text.c_str();
}

/* -=S=- (interface, 12-24, UX rule 28) What stands at a dock pane's top or foot, frame by frame,
 * while a handle between two panes is dragged. */
struct HeightWatched {
  __weak UIView *view;
  std::string name;
  int pane = 0;
  bool foot = false;
  CGFloat base = 0.0;
  int off = 0;
  CGFloat worst = 0.0;
};
static std::vector<HeightWatched> g_height_watched;
static CFRunLoopObserverRef g_height_observer = nullptr;
static int g_height_frames = 0, g_height_moves = 0;

static void height_watch_collect(UIView *v, UIView *root, const int depth)
{
  using namespace blender::ed::sharit;
  for (UIView *sub in v.subviews) {
    if (sub.hidden || sub.alpha < 0.01) {
      continue;
    }
    const CGRect f = [sub convertRect:sub.bounds toView:nil];
    for (int i = 0; i < DOCK_PANE_NUM; i++) {
      DockSlot slot;
      if (!frame_dock_pane_slot(DockPane(i), &slot) || CGRectGetMinX(f) < slot.x - 1.0 ||
          CGRectGetMaxX(f) > slot.x + slot.width + 1.0 || f.size.width < 20.0 ||
          f.size.height < 20.0)
      {
        continue;
      }
      NSString *said = sub.accessibilityIdentifier ?: sub.accessibilityLabel;
      std::string name = std::string(NSStringFromClass(sub.class).UTF8String) + "(" +
                         (said.UTF8String ? said.UTF8String : "") + ")";
      const CGFloat top = CGRectGetMinY(f) - slot.y;
      const CGFloat foot = CGRectGetMaxY(f) - (slot.y + slot.height);
      if (top >= -2.0 && top <= 60.0) {
        g_height_watched.push_back({sub, name, i, false, top});
      }
      if (f.size.width > slot.width * 0.8 && fabs(foot) <= 12.0 && top >= -2.0) {
        g_height_watched.push_back({sub, name, i, true, foot});
      }
    }
    if (depth < 3 && ![sub isKindOfClass:UIScrollView.class]) {
      height_watch_collect(sub, root, depth + 1);
    }
  }
}

/** Development: `start` 1 begins the watch, 0 ends it and returns what it saw: `frames=<n>
 * moves=<n>` and, a line each, `<pane>|<top or foot>|<view>|<frames more than
 * 1 pt off>|<the worst, pt>`. */
extern "C" __attribute__((used, visibility("default"))) const char *SHARIT_benchDockHeightsWatch(
    const int start)
{
  using namespace blender::ed::sharit;
  static std::string said;
  if (g_height_observer) {
    CFRunLoopRemoveObserver(CFRunLoopGetMain(), g_height_observer, kCFRunLoopCommonModes);
    CFRelease(g_height_observer);
    g_height_observer = nullptr;
  }
  if (!start) {
    said = "frames=" + std::to_string(g_height_frames) + " moves=" + std::to_string(g_height_moves);
    for (const HeightWatched &w : g_height_watched) {
      said += "\n" + std::to_string(w.pane) + "|" + (w.foot ? "foot" : "top") + "|" + w.name + "|" +
              std::to_string(w.off) + "|" + std::to_string(w.worst);
    }
    return said.c_str();
  }
  g_height_watched.clear();
  g_height_frames = g_height_moves = 0;
  UIView *root = native_container();
  height_watch_collect(root, root, 0);
  /* (Just before Core Animation commits the frame, after its layout: as #dock_watch_start.) */
  g_height_observer = CFRunLoopObserverCreateWithHandler(
      nullptr, kCFRunLoopBeforeWaiting | kCFRunLoopExit, true, 1999000,
      ^(CFRunLoopObserverRef, CFRunLoopActivity) {
        static CGFloat last = 0.0;
        CGFloat sum = 0.0;
        for (int i = 0; i < DOCK_PANE_NUM; i++) {
          DockSlot slot;
          sum += frame_dock_pane_slot(DockPane(i), &slot) ? CGFloat(slot.y) : 0.0;
        }
        g_height_frames++;
        g_height_moves += fabs(sum - last) > 0.01 ? 1 : 0;
        last = sum;
        [native_container() layoutIfNeeded];
        for (HeightWatched &w : g_height_watched) {
          UIView *v = w.view;
          DockSlot slot;
          if (v == nil || v.window == nil || v.hidden ||
              !frame_dock_pane_slot(DockPane(w.pane), &slot))
          {
            continue;
          }
          [v layoutIfNeeded];
          const CGRect f = [v convertRect:v.bounds toView:nil];
          const CGFloat at = w.foot ? CGRectGetMaxY(f) - (slot.y + slot.height) :
                                      CGRectGetMinY(f) - slot.y;
          const CGFloat off = fabs(at - w.base);
          w.off += off > 1.0 ? 1 : 0;
          w.worst = MAX(w.worst, off);
        }
      });
  CFRunLoopAddObserver(CFRunLoopGetMain(), g_height_observer, kCFRunLoopCommonModes);
  said = std::to_string(g_height_watched.size());
  return said.c_str();
}
