/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 *
 * See `GHOST_HandIOS.h`. Main thread only. (Manual reference counting, as GHOST's other files.)
 */

#include <algorithm>
#include <memory>
#include <vector>

#include "GHOST_EventHand.hh"
#include "GHOST_HandIOS.h"
#include "GHOST_System.hh"
#include "GHOST_WindowManager.hh"

/** A hand lands this long before the tip (seconds). To be measured on the glass: the log. */
static constexpr double HAND_BEFORE_TIP_S = 0.5;
static constexpr double HOVER_S = 0.5;

namespace {

/** A finger's touch on content: one that is down, or was a moment ago. */
struct Finger {
  UITouch *touch = nil; /* Retained; nil once it is over. */
  int serial = 0;
  double began = 0.0;
  double ended = 0.0;
  float radius = 0.0f;
  /** Why it counted for nothing, for the log; null: it was a finger's. */
  const char *reason = nullptr;
};

std::vector<Finger> g_fingers;
UITouch *g_pencil = nil; /* Retained: the Pencil's touch at work on content. */
double g_pencil_began = 0.0;
double g_hover_time = -1.0;
int g_serial = 0;
/** Touches up to this one are not taken back: something else came after them. */
int g_barrier = 0;
GHOST_HandModeFn g_mode_fn = nullptr;

double now()
{
  return NSProcessInfo.processInfo.systemUptime;
}

int mode(const bool pencil_lands)
{
  return g_mode_fn ? g_mode_fn(pencil_lands) : 0;
}

bool is_down(UITouch *touch)
{
  return touch.phase == UITouchPhaseBegan || touch.phase == UITouchPhaseMoved ||
         touch.phase == UITouchPhaseStationary;
}

bool on_content(UITouch *touch)
{
  for (UIView *view = touch.view; view != nil; view = view.superview) {
    if ([view respondsToSelector:@selector(sharitTouchIsOnContent:)]) {
      return [(id<SharitHandContent>)view sharitTouchIsOnContent:touch];
    }
  }
  return false;
}

/** In order with the rest of the input: \a value is a finger's serial as it lands, or as a
 * negative number the first of the touches to take back. */
void event_push(const int value)
{
  GHOST_System *system = static_cast<GHOST_System *>(GHOST_ISystem::getSystem());
  GHOST_IWindow *window = system ? system->getWindowManager()->getActiveWindow() : nullptr;
  if (window) {
    system->pushEvent(
        std::make_unique<GHOST_EventHand>(system->getMilliSeconds(), window, value));
  }
}

/** A touch that counted for nothing, for the log. */
struct LogLine {
  NSTimeInterval date;
  const char *reason;
  float radius;
  double landed, lasted;
};

/** Not written yet: a stroke is at work. */
std::vector<LogLine> g_log;
/** The log is never larger: past this only its newest half stays. */
constexpr unsigned long long LOG_BYTES = 200 * 1024;

/** Adds the lines to `Documents/hand_touches.txt`. On the log's own queue. */
void log_write(const std::vector<LogLine> &lines)
{
  static NSString *path = nil;
  static NSDateFormatter *clock = nil;
  if (path == nil) {
    NSString *docs = NSSearchPathForDirectoriesInDomains(
                         NSDocumentDirectory, NSUserDomainMask, YES)
                         .firstObject;
    path = [[docs stringByAppendingPathComponent:@"hand_touches.txt"] retain];
    clock = [[NSDateFormatter alloc] init];
    clock.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
    clock.dateFormat = @"MM-dd HH:mm:ss.SSS";
  }
  NSMutableString *text = [NSMutableString string];
  for (const LogLine &line : lines) {
    [text appendFormat:@"%@ %s radius %.1f landed %+.2f s lasted %.2f s\n",
                       [clock stringFromDate:[NSDate dateWithTimeIntervalSince1970:line.date]],
                       line.reason,
                       line.radius,
                       line.landed,
                       line.lasted];
  }
  NSData *data = [text dataUsingEncoding:NSUTF8StringEncoding];
  NSDictionary *is = [NSFileManager.defaultManager attributesOfItemAtPath:path error:nil];
  if (is == nil || is.fileSize + data.length > LOG_BYTES) {
    NSData *old = is ? [NSData dataWithContentsOfFile:path] : nil;
    NSMutableData *kept = [NSMutableData data];
    if (old.length > LOG_BYTES / 2) {
      /* From the start of a line. */
      const NSRange newest = NSMakeRange(old.length - LOG_BYTES / 2, LOG_BYTES / 2);
      const NSRange end = [old rangeOfData:[NSData dataWithBytes:"\n" length:1]
                                   options:0
                                     range:newest];
      if (end.location != NSNotFound) {
        [kept appendData:[old subdataWithRange:NSMakeRange(NSMaxRange(end),
                                                           old.length - NSMaxRange(end))]];
      }
    }
    else if (old != nil) {
      [kept appendData:old];
    }
    [kept appendData:data];
    [kept writeToFile:path atomically:YES];
    return;
  }
  NSFileHandle *file = [NSFileHandle fileHandleForWritingAtPath:path];
  [file seekToEndOfFile];
  [file writeData:data];
  [file closeFile];
}

/** Hands the waiting lines over, off the main thread; never while the Pencil is at work. */
void log_flush()
{
  if (g_log.empty() || g_pencil != nil) {
    return;
  }
  static dispatch_queue_t queue = dispatch_queue_create(
      "sharit.hand_touches",
      dispatch_queue_attr_make_with_qos_class(DISPATCH_QUEUE_SERIAL, QOS_CLASS_UTILITY, 0));
  const std::vector<LogLine> lines = std::move(g_log);
  g_log.clear();
  dispatch_async(queue, ^{
    @autoreleasepool {
      log_write(lines);
    }
  });
}

/** One line for each touch that counted for nothing (`Documents/hand_touches.txt`): when, why, how
 * large the contact was, how long before (-) or after the Pencil's touch it landed, how long it
 * lasted. No names, no content. */
void log_touch(const Finger &finger)
{
  g_log.push_back({NSDate.date.timeIntervalSince1970,
                   finger.reason,
                   finger.radius,
                   finger.began - g_pencil_began,
                   (finger.ended > 0.0 ? finger.ended : now()) - finger.began});
  log_flush();
}

void finger_over(Finger &finger)
{
  finger.ended = now();
  [finger.touch release];
  finger.touch = nil;
  if (finger.reason) {
    log_touch(finger);
  }
}

/** The Pencil's touch at work is over. */
void pencil_over()
{
  if (g_pencil == nil) {
    return;
  }
  [g_pencil release];
  g_pencil = nil;
  log_flush();
  [NSNotificationCenter.defaultCenter postNotificationName:SHARIT_HAND_BACK object:nil];
}

/** The Pencil touches content: from here on the hand is nothing. */
void pencil_lands(UITouch *touch)
{
  if (touch == g_pencil && touch.timestamp == g_pencil_began) {
    return; /* Known from the first recognizer that asked. */
  }
  if (mode(true) == 0) {
    return;
  }
  pencil_over();
  g_pencil = [touch retain];
  g_pencil_began = touch.timestamp;
  /* From the newest back: those that are down, and those that landed just before. */
  int first = 0;
  for (auto finger = g_fingers.rbegin(); finger != g_fingers.rend(); ++finger) {
    if (finger->serial <= g_barrier ||
        (finger->touch == nil && g_pencil_began - finger->began > HAND_BEFORE_TIP_S))
    {
      break;
    }
    first = finger->serial;
  }
  for (Finger &finger : g_fingers) {
    if (first != 0 && finger.serial >= first) {
      finger.reason = "taken_back";
    }
    else if (finger.touch != nil) {
      finger.reason = "resting";
    }
    if (finger.touch == nil && finger.reason) {
      log_touch(finger);
      finger.reason = nullptr;
    }
  }
  g_barrier = g_serial;
  /* What fingers have under way ends first, then goes. */
  [NSNotificationCenter.defaultCenter postNotificationName:SHARIT_HAND_AWAY object:nil];
  if (first != 0) {
    event_push(-first);
  }
}

void finger_lands(UITouch *touch)
{
  if (!on_content(touch)) {
    g_barrier = g_serial;
    return;
  }
  if (mode(false) == 0) {
    return;
  }
  Finger finger;
  finger.touch = [touch retain];
  if (g_serial >= 30000) { /* (It travels as an event's `short`.) */
    g_serial = 0;
    g_barrier = 0;
  }
  finger.serial = ++g_serial;
  finger.began = touch.timestamp;
  finger.radius = float(touch.majorRadius);
  if (g_pencil != nil) {
    finger.reason = "refused";
    g_barrier = g_serial;
  }
  else {
    if (mode(false) == 2 && GHOST_iosHandPencilHovers()) {
      finger.reason = "hover";
    }
    event_push(finger.serial);
  }
  g_fingers.push_back(finger);
}

}  // namespace

void GHOST_iosHandEventBefore(UIEvent *event)
{
  if (event.type != UIEventTypeTouches) {
    return;
  }
  /* (A touch whose end was never told: asked of the touch itself.) */
  if (g_pencil != nil && !is_down(g_pencil) && ![event.allTouches containsObject:g_pencil]) {
    pencil_over();
  }
  const double time = now();
  std::erase_if(g_fingers, [&](Finger &finger) {
    if (finger.touch != nil && !is_down(finger.touch) &&
        ![event.allTouches containsObject:finger.touch])
    {
      finger_over(finger);
    }
    return finger.touch == nil && time - finger.began > 2.0 * HAND_BEFORE_TIP_S;
  });
  for (UITouch *touch in event.allTouches) {
    if (touch.type == UITouchTypeDirect && touch.phase == UITouchPhaseBegan) {
      finger_lands(touch);
    }
    else if (touch.type == UITouchTypeIndirectPointer && touch.phase == UITouchPhaseBegan) {
      g_barrier = g_serial;
    }
  }
  /* After the fingers: a hand can land in the same moment. */
  for (UITouch *touch in event.allTouches) {
    if (touch.type == UITouchTypePencil && touch.phase == UITouchPhaseBegan) {
      if (on_content(touch)) {
        pencil_lands(touch);
      }
      else {
        g_barrier = g_serial;
      }
    }
  }
}

void GHOST_iosHandEventAfter(UIEvent *event)
{
  if (event.type != UIEventTypeTouches) {
    return;
  }
  for (Finger &finger : g_fingers) {
    if (finger.touch == nil) {
      continue;
    }
    finger.radius = std::max(finger.radius, float(finger.touch.majorRadius));
    if (!is_down(finger.touch)) {
      finger_over(finger);
    }
  }
  if (g_pencil != nil && !is_down(g_pencil)) {
    pencil_over();
  }
}

void GHOST_iosHandPencilAsked(UITouch *touch)
{
  if (touch.type == UITouchTypePencil && touch.phase == UITouchPhaseBegan && on_content(touch)) {
    pencil_lands(touch);
  }
}

bool GHOST_iosHandRefuses(UITouch *touch)
{
  return g_pencil != nil && is_down(g_pencil) && touch.type == UITouchTypeDirect;
}

void GHOST_iosHandModeFnSet(GHOST_HandModeFn fn)
{
  g_mode_fn = fn;
}

void GHOST_iosHandPencilHover()
{
  g_hover_time = now();
}

bool GHOST_iosHandPencilHovers()
{
  return g_hover_time >= 0.0 && now() - g_hover_time < HOVER_S;
}

void GHOST_iosHandOtherInput()
{
  g_barrier = g_serial;
}
