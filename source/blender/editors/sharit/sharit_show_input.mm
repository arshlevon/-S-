/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * -=S=- (usd, 12-25, rule 50) Show Input: every input visible on the screen, for tutorial videos
 * (Preferences > Input > Show Input, with Input Sounds under it).
 *
 * - Finger: a white mark under each fingertip, a ring that spreads on a tap, one that fills on a
 *   hold, a trail that fades. Apple Pencil: a small orange mark with a Pencil's sign and a thin
 *   trail, a faint ring while it hovers, a word for squeeze and double tap. Mouse and trackpad: a
 *   ring round the pointer, and beside it a drawn mouse whose held button is lit and whose wheel
 *   turns, with an arrow and the modifiers held. Keyboard: keycaps low in the middle.
 * - Read only. The marks are layers in a window of their own, above all of the app, which takes no
 *   touch, is never key and is not read by VoiceOver. Touches and buttons are read where every
 *   event of the app passes (GHOSTApplication's `sendEvent:`); keys where Blender's window hands
 *   them to Blender, so what a text field takes is never seen here. Hover and scroll are read by
 *   recognizers of our own on the app's windows, there only while it is on, which neither prevent
 *   another recognizer nor wait for one.
 * - Off: a null pointer looked at per event, a setting compared per turn. On: Core Animation alone
 *   moves the marks; Blender draws nothing for them.
 * - Windows iPadOS draws itself (its file browser, the share sheet, the keyboard) are outside.
 */

#import <AVFAudio/AVFAudio.h>
#import <UIKit/UIKit.h>

#include <algorithm>
#include <cmath>
#include <map>
#include <string>
#include <vector>

#include "BKE_context.hh"
#include "BKE_global.hh"
#include "BKE_layer.hh"
#include "BKE_main.hh"
#include "BKE_screen.hh"
#include "BKE_workspace.hh"

#include "BLI_listbase.hh"

#include "DNA_object_types.h"
#include "DNA_screen_types.h"
#include "DNA_space_types.h"
#include "DNA_userdef_types.h"
#include "DNA_windowmanager_types.h"

#include "WM_api.hh"
#include "WM_types.hh"

#include "ED_sharit_frame.hh"

#include "sharit_internal.hh"

#if !__has_feature(objc_arc)
#  error "This file must be compiled with ARC."
#endif

/* GHOST's three doors (`GHOST_SystemIOS.mm`): null while this is off. */
extern "C" void (*GHOST_iosShowInputEvent)(UIEvent *event);
extern "C" void (*GHOST_iosShowInputKey)(
    long usage, NSString *characters, NSString *ignoring, long flags, bool down);
extern "C" void (*GHOST_iosShowInputPencil)(int what);
/* The CoreAudio device's session (`CoreAudioSessionIOS.mm`). */
extern "C" bool AUD_coreaudio_ios_session_ambient() __attribute__((weak_import));

/* -------------------------------------------------------------------- */
/** \name Drawing
 * \{ */

static UIColor *const_color(const int kind, const CGFloat alpha)
{
  switch (kind) {
    case 1: /* Pencil. */
      return [UIColor colorWithRed:1.0 green:0.55 blue:0.1 alpha:alpha];
    case 2: /* Mouse. */
      return [UIColor colorWithRed:0.2 green:0.62 blue:1.0 alpha:alpha];
    default: /* Finger. */
      return [UIColor colorWithWhite:1.0 alpha:alpha];
  }
}

static UIColor *dark(const CGFloat alpha)
{
  return [UIColor colorWithWhite:0.06 alpha:alpha];
}

/** A circle round (0, 0), with a dark edge outside its own line: seen on light and dark. */
static CALayer *disc(const CGFloat radius, UIColor *fill, UIColor *line, const CGFloat width)
{
  CALayer *out = [CALayer layer];
  for (int i = 0; i < 2; i++) {
    CAShapeLayer *l = [CAShapeLayer layer];
    l.path = [UIBezierPath bezierPathWithArcCenter:CGPointZero
                                            radius:radius
                                        startAngle:0
                                          endAngle:2 * M_PI
                                         clockwise:YES]
                 .CGPath;
    l.fillColor = i == 0 ? UIColor.clearColor.CGColor : fill.CGColor;
    l.strokeColor = i == 0 ? dark(0.55).CGColor : line.CGColor;
    l.lineWidth = i == 0 ? width + 3.0 : width;
    [out addSublayer:l];
  }
  return out;
}

static void fade_away(CALayer *l, const double seconds, const CGFloat to_scale)
{
  if (l == nil) {
    return;
  }
  const bool still = UIAccessibilityIsReduceMotionEnabled();
  CABasicAnimation *fade = [CABasicAnimation animationWithKeyPath:@"opacity"];
  fade.fromValue = @(l.presentationLayer ? l.presentationLayer.opacity : l.opacity);
  fade.toValue = @0.0;
  CAAnimationGroup *g = [CAAnimationGroup animation];
  NSMutableArray *all = [NSMutableArray arrayWithObject:fade];
  if (to_scale != 1.0 && !still) {
    CABasicAnimation *grow = [CABasicAnimation animationWithKeyPath:@"transform.scale"];
    grow.fromValue = @1.0;
    grow.toValue = @(to_scale);
    [all addObject:grow];
  }
  g.animations = all;
  g.duration = seconds;
  g.timingFunction = [CAMediaTimingFunction functionWithName:kCAMediaTimingFunctionEaseOut];
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  [CATransaction setCompletionBlock:^{
    [l removeFromSuperlayer];
  }];
  l.opacity = 0.0;
  [l addAnimation:g forKey:@"away"];
  [CATransaction commit];
}

/** A keycap with a word on it, its origin top left. */
static CALayer *keycap(NSString *word, const CGFloat font_size)
{
  UIFont *font = [UIFont systemFontOfSize:font_size weight:UIFontWeightSemibold];
  const CGSize size = [word sizeWithAttributes:@{NSFontAttributeName : font}];
  const CGFloat h = ceil(font.lineHeight + font_size * 0.6);
  const CGFloat w = MAX(h, ceil(size.width + font_size * 1.1));
  CALayer *cap = [CALayer layer];
  cap.bounds = CGRectMake(0, 0, w, h);
  cap.anchorPoint = CGPointZero;
  cap.backgroundColor = dark(0.82).CGColor;
  cap.cornerRadius = font_size * 0.35;
  cap.borderWidth = 1.5;
  cap.borderColor = [UIColor colorWithWhite:1.0 alpha:0.75].CGColor;
  CATextLayer *text = [CATextLayer layer];
  text.string = [[NSAttributedString alloc]
      initWithString:word
          attributes:@{
            NSFontAttributeName : font,
            NSForegroundColorAttributeName : UIColor.whiteColor
          }];
  text.contentsScale = MAX(2.0, UITraitCollection.currentTraitCollection.displayScale);
  text.frame = CGRectMake((w - ceil(size.width)) / 2,
                          (h - font.lineHeight) / 2,
                          ceil(size.width) + 1,
                          ceil(font.lineHeight));
  [cap addSublayer:text];
  return cap;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The drawn mouse
 * \{ */

@interface SIMouseSign : CALayer
@end
@implementation SIMouseSign {
  CAShapeLayer *_left, *_right, *_wheel, *_notch, *_arrow;
  CALayer *_caps;
  NSString *_words;
  @public
  long buttons;
  CGSize whole;
}

static const CGFloat MW = 36.0, MH = 54.0;

- (instancetype)init
{
  self = [super init];
  self.anchorPoint = CGPointZero;
  self.bounds = CGRectMake(0, 0, MW, MH);
  UIBezierPath *body = [UIBezierPath bezierPathWithRoundedRect:CGRectMake(0, 0, MW, MH)
                                                  cornerRadius:MW / 2];
  CAShapeLayer *back = [CAShapeLayer layer];
  back.path = body.CGPath;
  back.fillColor = dark(0.85).CGColor;
  back.strokeColor = dark(0.6).CGColor;
  back.lineWidth = 5.0;
  [self addSublayer:back];
  /* The two buttons: the body's upper part, halved, cut to its shape. */
  CALayer *buttons_in = [CALayer layer];
  buttons_in.frame = self.bounds;
  CAShapeLayer *shape = [CAShapeLayer layer];
  shape.path = body.CGPath;
  buttons_in.mask = shape;
  [self addSublayer:buttons_in];
  for (int i = 0; i < 2; i++) {
    CAShapeLayer *half = [CAShapeLayer layer];
    const CGRect at = CGRectMake(i * MW / 2, 0, MW / 2, MH * 0.45);
    half.path = [UIBezierPath bezierPathWithRect:at].CGPath;
    half.fillColor = UIColor.clearColor.CGColor;
    [buttons_in addSublayer:half];
    (i == 0 ? _left : _right) = half;
  }
  CAShapeLayer *lines = [CAShapeLayer layer];
  UIBezierPath *p = [body copy];
  [p moveToPoint:CGPointMake(0, MH * 0.45)];
  [p addLineToPoint:CGPointMake(MW, MH * 0.45)];
  [p moveToPoint:CGPointMake(MW / 2, 0)];
  [p addLineToPoint:CGPointMake(MW / 2, MH * 0.45)];
  lines.path = p.CGPath;
  lines.fillColor = nil;
  lines.strokeColor = UIColor.whiteColor.CGColor;
  lines.lineWidth = 2.0;
  [self addSublayer:lines];
  _wheel = [CAShapeLayer layer];
  _wheel.path = [UIBezierPath bezierPathWithRoundedRect:CGRectMake(MW / 2 - 5, MH * 0.1, 10, 17)
                                           cornerRadius:5]
                    .CGPath;
  _wheel.fillColor = dark(1.0).CGColor;
  _wheel.strokeColor = UIColor.whiteColor.CGColor;
  _wheel.lineWidth = 2.0;
  [self addSublayer:_wheel];
  _notch = [CAShapeLayer layer];
  _notch.path = [UIBezierPath bezierPathWithRect:CGRectMake(-3, -1, 6, 2)].CGPath;
  _notch.fillColor = UIColor.whiteColor.CGColor;
  _notch.position = CGPointMake(MW / 2, MH * 0.1 + 8.5);
  [self addSublayer:_notch];
  _arrow = [CAShapeLayer layer];
  UIBezierPath *a = [UIBezierPath bezierPath]; /* Up; turned for the other three. */
  [a moveToPoint:CGPointMake(0, 11)];
  [a addLineToPoint:CGPointMake(0, -11)];
  [a moveToPoint:CGPointMake(-8, -3)];
  [a addLineToPoint:CGPointMake(0, -11)];
  [a addLineToPoint:CGPointMake(8, -3)];
  _arrow.path = a.CGPath;
  _arrow.fillColor = nil;
  _arrow.strokeColor = const_color(2, 1.0).CGColor;
  _arrow.lineWidth = 5.0;
  _arrow.lineCap = kCALineCapRound;
  _arrow.lineJoin = kCALineJoinRound;
  _arrow.shadowColor = UIColor.blackColor.CGColor;
  _arrow.shadowOpacity = 1.0;
  _arrow.shadowRadius = 2.0;
  _arrow.shadowOffset = CGSizeZero;
  _arrow.position = CGPointMake(-16, MH * 0.32); /* (Away from the pointer.) */
  _arrow.opacity = 0.0;
  [self addSublayer:_arrow];
  whole = CGSizeMake(MW + 28, MH); /* (To the left of its right edge.) */
  return self;
}

- (void)showButtons:(long)mask
{
  const long gone = buttons & ~mask;
  buttons = mask;
  UIColor *lit = const_color(2, 1.0), *off = const_color(2, 0.0);
  CAShapeLayer *parts[3] = {_left, _right, _wheel};
  for (int i = 0; i < 3; i++) {
    UIColor *rest = i == 2 ? dark(1.0) : off;
    parts[i].fillColor = ((mask & (1 << i)) ? lit : rest).CGColor;
    if (mask & (1 << i)) {
      [parts[i] removeAnimationForKey:@"gone"];
    }
    else if (gone & (1 << i)) {
      /* Let go: lit a moment longer, so that a quick click (or one whose press ends as its menu
       * opens) is seen. */
      CAKeyframeAnimation *a = [CAKeyframeAnimation animationWithKeyPath:@"fillColor"];
      a.values = @[ (id)lit.CGColor, (id)lit.CGColor, (id)rest.CGColor ];
      a.keyTimes = @[ @0.0, @0.7, @1.0 ];
      a.duration = i == 1 ? 1.2 : 0.4; /* (The right one's menu covers the moment.) */
      [parts[i] addAnimation:a forKey:@"gone"];
    }
  }
}

/** The wheel turned: 0 up, 1 right, 2 down, 3 left. */
- (void)showScroll:(int)way
{
  _arrow.transform = CATransform3DMakeRotation(way * M_PI_2, 0, 0, 1);
  _wheel.strokeColor = const_color(2, 1.0).CGColor;
  _arrow.opacity = 1.0;
  if (!UIAccessibilityIsReduceMotionEnabled() && (way == 0 || way == 2)) {
    CABasicAnimation *roll = [CABasicAnimation animationWithKeyPath:@"transform.translation.y"];
    roll.fromValue = @(way == 0 ? 6.0 : -6.0);
    roll.toValue = @(way == 0 ? -6.0 : 6.0);
    roll.duration = 0.15;
    [_notch addAnimation:roll forKey:@"roll"];
  }
  [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(endScroll) object:nil];
  [self performSelector:@selector(endScroll) withObject:nil afterDelay:0.6];
}

- (void)endScroll
{
  [CATransaction begin];
  [CATransaction setAnimationDuration:0.25];
  _arrow.opacity = 0.0;
  _wheel.strokeColor = UIColor.whiteColor.CGColor;
  [CATransaction commit];
}

- (bool)scrolls
{
  return _arrow.opacity > 0.0f;
}

- (NSString *)words
{
  return _words;
}

- (void)showModifiers:(NSArray<NSString *> *)words
{
  NSString *all = [words componentsJoinedByString:@" "];
  if ([all isEqualToString:_words ?: @""]) {
    return;
  }
  _words = all;
  [_caps removeFromSuperlayer];
  _caps = nil;
  whole = CGSizeMake(MW + 28, MH);
  if (words.count == 0) {
    return;
  }
  _caps = [CALayer layer];
  CGFloat x = 0, h = 0;
  for (NSString *w in words) {
    CALayer *cap = keycap(w, 13.0);
    cap.position = CGPointMake(x, 0);
    x += cap.bounds.size.width + 4;
    h = cap.bounds.size.height;
    [_caps addSublayer:cap];
  }
  _caps.anchorPoint = CGPointZero;
  _caps.bounds = CGRectMake(0, 0, x - 4, h);
  _caps.position = CGPointMake(MW - (x - 4), MH + 6);
  [self addSublayer:_caps];
  whole = CGSizeMake(MAX(MW + 28, x), MH + 6 + h);
}
@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name The window and the recognizers that only look
 * \{ */

/** Above everything of ours, never key, no touch. The status bar, the home indicator, the edges and
 * the pointer are asked of the controller of the window under it. */
@interface SHShowInputWindow : UIWindow
@end
@implementation SHShowInputWindow
- (BOOL)canBecomeKeyWindow
{
  return NO;
}
- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  return nil;
}
@end

@interface SIController : UIViewController
@end
@implementation SIController
- (UIViewController *)under
{
  UIWindow *w = blender::ed::sharit::blender_window();
  return w.rootViewController != self ? w.rootViewController : nil;
}
- (BOOL)prefersStatusBarHidden
{
  UIViewController *c = [self under];
  return c ? c.prefersStatusBarHidden : YES;
}
- (UIStatusBarStyle)preferredStatusBarStyle
{
  UIViewController *c = [self under];
  return c ? c.preferredStatusBarStyle : UIStatusBarStyleDefault;
}
- (BOOL)prefersHomeIndicatorAutoHidden
{
  return [self under].prefersHomeIndicatorAutoHidden;
}
- (UIRectEdge)preferredScreenEdgesDeferringSystemGestures
{
  return [self under].preferredScreenEdgesDeferringSystemGestures;
}
- (BOOL)prefersPointerLocked
{
  return [self under].prefersPointerLocked;
}
- (UIInterfaceOrientationMask)supportedInterfaceOrientations
{
  UIViewController *c = [self under];
  return c ? c.supportedInterfaceOrientations : UIInterfaceOrientationMaskAll;
}
@end

@interface SIHover : UIHoverGestureRecognizer
@end
@interface SIScroll : UIPanGestureRecognizer
@end
#define SI_ONLY_LOOKS \
  -(BOOL)canPreventGestureRecognizer : (UIGestureRecognizer *)other { return NO; } \
  -(BOOL)canBePreventedByGestureRecognizer : (UIGestureRecognizer *)other { return NO; } \
  -(BOOL)shouldRequireFailureOfGestureRecognizer : (UIGestureRecognizer *)other { return NO; } \
  -(BOOL)shouldBeRequiredToFailByGestureRecognizer : (UIGestureRecognizer *)other { return NO; }
@implementation SIHover
SI_ONLY_LOOKS
@end
@implementation SIScroll
SI_ONLY_LOOKS
@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name One touch's mark
 * \{ */

@interface SIMark : NSObject {
 @public
  int kind; /* 0 finger, 1 Pencil, 2 mouse. */
  CALayer *layer;
  CAShapeLayer *hold;
  CGPoint from, at, trail_at;
  double since;
  CGFloat travel;
  bool in_blender;
  bool brush; /* Came down on Blender in a mode of brushes. */
  long buttons; /* The mouse's, as Blender is given them. */
}
@end
@implementation SIMark
@end

/** Whether the active object is in a mode whose drags are brush strokes. */
static bool brush_mode()
{
  using namespace blender;
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  wmWindow *win = wm ? wm->windows.first() : nullptr;
  ViewLayer *layer = win && win->scene ? WM_window_get_active_view_layer(win) : nullptr;
  if (layer == nullptr) {
    return false;
  }
  BKE_view_layer_synced_ensure(*G_MAIN, win->scene, layer);
  const Object *ob = BKE_view_layer_active_object_get(layer);
  return ob && (ob->mode & OB_MODE_ALL_PAINT);
}

@interface SIShow : NSObject <UIGestureRecognizerDelegate>
@end

/** \} */

@implementation SIShow {
  SHShowInputWindow *_window;
  UIView *_view;
  NSMapTable<UITouch *, SIMark *> *_marks;
  NSHashTable<UIGestureRecognizer *> *_looks;
  /* The mouse: the ring at the pointer and the drawn mouse beside it. */
  CALayer *_ring;
  SIMouseSign *_sign;
  CGPoint _pointer;
  CALayer *_pencil_hover;
  /* The keycaps: each press a group, the last few of them. */
  NSMutableArray<CALayer *> *_keys;
  NSMutableArray<NSString *> *_key_words;
  CALayer *_word;
  dispatch_queue_t _sound_queue;
  NSArray<AVAudioPlayer *> *_players;
  uint _turn[3];
  double _last_sound;
  @public
  bool sounds;
  int taps, holds, sounds_played, trails;
}

- (instancetype)initInScene:(UIWindowScene *)scene
{
  self = [super init];
  _marks = [NSMapTable strongToStrongObjectsMapTable];
  _looks = [NSHashTable weakObjectsHashTable];
  _keys = [NSMutableArray array];
  _key_words = [NSMutableArray array];
  _window = [[SHShowInputWindow alloc] initWithWindowScene:scene];
  _window.frame = scene.coordinateSpace.bounds;
  _window.backgroundColor = UIColor.clearColor;
  _window.userInteractionEnabled = NO;
  _window.accessibilityElementsHidden = YES;
  /* (The app's other windows count the levels of windows that take touches only.) */
  _window.windowLevel = UIWindowLevelAlert + 1000.0;
  SIController *controller = [[SIController alloc] init];
  _view = [[UIView alloc] initWithFrame:_window.bounds];
  _view.backgroundColor = UIColor.clearColor;
  _view.userInteractionEnabled = NO;
  _view.accessibilityElementsHidden = YES;
  controller.view = _view;
  _window.rootViewController = controller;
  _window.hidden = NO; /* (Not made key.) */
  for (UIWindow *w in scene.windows) {
    [self lookAt:w];
  }
  NSNotificationCenter *center = NSNotificationCenter.defaultCenter;
  [center addObserver:self
             selector:@selector(windowShown:)
                 name:UIWindowDidBecomeVisibleNotification
               object:nil];
  return self;
}

- (void)end
{
  [NSNotificationCenter.defaultCenter removeObserver:self];
  [NSObject cancelPreviousPerformRequestsWithTarget:self];
  for (UIGestureRecognizer *g in _looks.allObjects) {
    [g.view removeGestureRecognizer:g];
  }
  [_marks removeAllObjects];
  _window.hidden = YES;
  _window.rootViewController = nil;
  _window = nil;
}

- (void)windowShown:(NSNotification *)note
{
  [self lookAt:(UIWindow *)note.object];
}

/** Our own hover and scroll recognizers on a window of the app's. */
- (void)lookAt:(UIWindow *)w
{
  if (w == nil || w == _window || w.windowScene != _window.windowScene) {
    return;
  }
  for (UIGestureRecognizer *g in w.gestureRecognizers) {
    if ([g isKindOfClass:SIHover.class]) {
      return;
    }
  }
  SIHover *hover = [[SIHover alloc] initWithTarget:self action:@selector(hovered:)];
  NSMutableArray<UIGestureRecognizer *> *all = [NSMutableArray arrayWithObject:hover];
  for (int i = 0; i < 2; i++) {
    SIScroll *scroll = [[SIScroll alloc] initWithTarget:self
                                                 action:i ? @selector(slid:) : @selector(wheeled:)];
    scroll.allowedTouchTypes = @[];
    scroll.allowedScrollTypesMask = i ? UIScrollTypeMaskContinuous : UIScrollTypeMaskDiscrete;
    [all addObject:scroll];
  }
  for (UIGestureRecognizer *g in all) {
    g.delegate = self;
    g.cancelsTouchesInView = NO;
    g.delaysTouchesBegan = NO;
    g.delaysTouchesEnded = NO;
    g.name = @"sharit.show_input";
    [w addGestureRecognizer:g];
    [_looks addObject:g];
  }
}

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)a
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)b
{
  return YES;
}

- (void)add:(CALayer *)l
{
  [_view.layer addSublayer:l];
}

/* Fingers, the Pencil, the mouse's buttons. */

- (void)event:(UIEvent *)event
{
  if (event.type != UIEventTypeTouches) {
    return;
  }
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  if (!CGRectEqualToRect(_window.frame, _window.windowScene.coordinateSpace.bounds)) {
    _window.frame = _window.windowScene.coordinateSpace.bounds;
  }
  for (UITouch *t in event.allTouches) {
    [self touch:t event:event];
  }
  [CATransaction commit];
}

/** UIKit's `buttonMask` has the primary button with any other: a right or a middle click is that
 * one alone; another button pressed while the left is held comes to it (as GHOST gives them to Blender,
 * its #pointer_buttons_for and #pointer_buttons_during). */
static long buttons_held(const long mask, const long held)
{
  if ((held & 1) && (mask & 1)) {
    return mask;
  }
  return (mask & 2) ? 2 : (mask & 4) ? 4 : mask & 1;
}

- (void)touch:(UITouch *)t event:(UIEvent *)event
{
  const int kind = t.type == UITouchTypePencil          ? 1 :
                   t.type == UITouchTypeIndirectPointer ? 2 :
                   t.type == UITouchTypeDirect          ? 0 :
                                                          -1;
  if (kind < 0 || t.phase == UITouchPhaseStationary) {
    return;
  }
  SIMark *m = [_marks objectForKey:t];
  const bool over = t.phase == UITouchPhaseEnded || t.phase == UITouchPhaseCancelled;
  if (t.window == nil) {
    if (m != nil && over) {
      [self lift:m cancelled:true];
      [_marks removeObjectForKey:t];
    }
    return;
  }
  const CGPoint at = [_view convertPoint:[t locationInView:nil] fromCoordinateSpace:t.window];
  if (t.phase == UITouchPhaseBegan) {
    if (m != nil) {
      [m->layer removeFromSuperlayer];
    }
    const bool in_blender = t.window == blender::ed::sharit::blender_window();
    if (kind == 0 && in_blender && [self restingHand:t]) {
      return;
    }
    if (kind == 1 && blender::U.interface_style.work_with == blender::USER_WORK_WITH_PENCIL) {
      /* The hand that came down before the tip: no input of the person's. */
      for (UITouch *other in _marks.keyEnumerator.allObjects) {
        SIMark *o = [_marks objectForKey:other];
        if (o->kind == 0 && o->in_blender) {
          fade_away(o->layer, 0.12, 1.0);
          [_marks removeObjectForKey:other];
        }
      }
    }
    m = [self land:kind at:at];
    m->in_blender = in_blender;
    m->brush = in_blender && brush_mode();
    [_marks setObject:m forKey:t];
    [self sound:kind];
  }
  if (m == nil) {
    return; /* (Down before the switch, or a resting hand.) */
  }
  if (kind == 2) {
    [self pointerAt:at];
    [self modifiers:event.modifierFlags];
    m->buttons = over ? 0 : buttons_held(long(event.buttonMask) & 7, m->buttons);
    [_sign showButtons:m->buttons];
  }
  m->travel = MAX(m->travel, hypot(at.x - m->from.x, at.y - m->from.y));
  m->at = at;
  m->layer.position = at;
  if (m->travel > 10.0 && m->hold != nil) {
    [m->hold removeFromSuperlayer];
    m->hold = nil;
  }
  if (hypot(at.x - m->trail_at.x, at.y - m->trail_at.y) >= 5.0) {
    [self trail:m to:at];
  }
  if (over) {
    [self lift:m cancelled:t.phase == UITouchPhaseCancelled];
    [_marks removeObjectForKey:t];
  }
}

/** Pencil mode: a finger on the canvas while the Pencil is down, or one as broad as a palm. */
- (bool)restingHand:(UITouch *)t
{
  if (blender::U.interface_style.work_with != blender::USER_WORK_WITH_PENCIL) {
    return false;
  }
  for (SIMark *m in _marks.objectEnumerator) {
    if (m->kind == 1) {
      return true;
    }
  }
  return t.majorRadius >= 36.0;
}

- (SIMark *)land:(int)kind at:(CGPoint)at
{
  [self hoverEnd];
  SIMark *m = [[SIMark alloc] init];
  m->kind = kind;
  m->from = m->at = m->trail_at = at;
  m->since = CACurrentMediaTime();
  if (kind == 0) {
    m->layer = disc(27.0, const_color(0, 0.38), const_color(0, 0.95), 3.0);
    /* The hold: a ring that fills until Blender's and iPadOS's long press (0.6 s). */
    CAShapeLayer *hold = [CAShapeLayer layer];
    hold.path = [UIBezierPath bezierPathWithArcCenter:CGPointZero
                                               radius:37.0
                                           startAngle:-M_PI_2
                                             endAngle:1.5 * M_PI
                                            clockwise:YES]
                    .CGPath;
    hold.fillColor = nil;
    hold.strokeColor = const_color(0, 0.95).CGColor;
    hold.lineWidth = 5.0;
    hold.lineCap = kCALineCapRound;
    hold.shadowOpacity = 0.8;
    hold.shadowRadius = 2.0;
    hold.shadowOffset = CGSizeZero;
    CABasicAnimation *fill = [CABasicAnimation animationWithKeyPath:@"strokeEnd"];
    fill.fromValue = @0.0;
    fill.toValue = @1.0;
    fill.beginTime = [hold convertTime:CACurrentMediaTime() fromLayer:nil] + 0.25;
    fill.duration = 0.35;
    fill.fillMode = kCAFillModeBackwards;
    [hold addAnimation:fill forKey:@"fill"];
    [m->layer addSublayer:hold];
    m->hold = hold;
  }
  else if (kind == 1) {
    m->layer = disc(6.0, const_color(1, 1.0), UIColor.whiteColor, 1.5);
    [m->layer addSublayer:[self pencilSign]];
  }
  else {
    m->layer = [CALayer layer]; /* (The pointer's ring and the drawn mouse show it.) */
    CALayer *ring = disc(15.0, UIColor.clearColor, const_color(2, 1.0), 4.0);
    ring.position = at;
    [self add:ring];
    fade_away(ring, 0.45, 2.4);
  }
  m->layer.position = at;
  [self add:m->layer];
  return m;
}

/** The Pencil's sign, up and right of the tip. */
- (CALayer *)pencilSign
{
  CALayer *sign = [CALayer layer];
  UIImageSymbolConfiguration *bold = [UIImageSymbolConfiguration
      configurationWithPointSize:22
                          weight:UIImageSymbolWeightBold];
  UIImage *image = [[UIImage systemImageNamed:@"applepencil" withConfiguration:bold]
      imageWithTintColor:UIColor.whiteColor
           renderingMode:UIImageRenderingModeAlwaysOriginal];
  CALayer *back = disc(18.0, const_color(1, 0.95), UIColor.whiteColor, 2.0);
  [sign addSublayer:back];
  if (image != nil) {
    UIGraphicsImageRenderer *r = [[UIGraphicsImageRenderer alloc] initWithSize:image.size];
    UIImage *drawn = [r imageWithActions:^(UIGraphicsImageRendererContext *) {
      [image drawAtPoint:CGPointZero];
    }];
    CALayer *picture = [CALayer layer];
    picture.contents = (id)drawn.CGImage;
    picture.contentsScale = drawn.scale;
    picture.bounds = CGRectMake(0, 0, image.size.width, image.size.height);
    [sign addSublayer:picture];
  }
  sign.position = CGPointMake(32, -32);
  return sign;
}

/** Whether \a m draws with a brush now: its stroke is the trail, and ours would lie over it. */
- (bool)strokes:(SIMark *)m
{
  if (!m->brush) {
    return false;
  }
  switch (m->kind) {
    case 0: /* (More fingers turn the view.) */
      return _marks.count == 1 &&
             blender::U.interface_style.work_with != blender::USER_WORK_WITH_PENCIL;
    case 1:
      return true;
    default:
      return m->buttons == 1;
  }
}

- (void)trail:(SIMark *)m to:(CGPoint)at
{
  if ([self strokes:m]) {
    m->trail_at = at;
    return;
  }
  trails++;
  UIBezierPath *p = [UIBezierPath bezierPath];
  [p moveToPoint:m->trail_at];
  [p addLineToPoint:at];
  m->trail_at = at;
  CAShapeLayer *l = [CAShapeLayer layer];
  l.path = p.CGPath;
  l.fillColor = nil;
  l.strokeColor = const_color(m->kind, 1.0).CGColor;
  l.lineWidth = m->kind == 0 ? 16.0 : 5.0;
  l.lineCap = kCALineCapButt; /* (Round ends, each over the next, made it a string of beads.) */
  l.opacity = m->kind == 0 ? 0.5 : 0.75;
  l.shadowOpacity = 0.6;
  l.shadowRadius = 1.5;
  l.shadowOffset = CGSizeZero;
  [_view.layer insertSublayer:l atIndex:0];
  fade_away(l, 0.6, 1.0);
}

- (void)lift:(SIMark *)m cancelled:(bool)cancelled
{
  const double lasted = CACurrentMediaTime() - m->since;
  [m->hold removeFromSuperlayer];
  if (m->kind == 0 && !cancelled && m->travel <= 12.0) {
    if (lasted < 0.6) {
      taps++;
      CALayer *ring = disc(27.0, UIColor.clearColor, const_color(0, 1.0), 4.0);
      ring.position = m->at;
      [self add:ring];
      fade_away(ring, 0.5, 2.1);
    }
    else {
      holds++;
    }
  }
  fade_away(m->layer, 0.22, 1.0);
}

/* The mouse. */

- (void)pointerAt:(CGPoint)at
{
  _pointer = at;
  if (_sign == nil) {
    _ring = disc(13.0, UIColor.clearColor, const_color(2, 1.0), 2.5);
    _sign = [[SIMouseSign alloc] init];
    [self add:_ring];
    [self add:_sign];
  }
  _ring.position = at;
  [self placeSign];
  [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(mouseIdle) object:nil];
  [self performSelector:@selector(mouseIdle) withObject:nil afterDelay:4.0];
}

- (void)placeSign
{
  const CGSize s = _sign->whole, all = _view.bounds.size;
  /* Left of the pointer: menus and popovers open to its right. */
  CGPoint o = CGPointMake(_pointer.x - 24 - MW, _pointer.y + 18);
  if (o.x + MW - s.width < 6) {
    o.x = _pointer.x + 24 + s.width - MW;
  }
  if (o.y + s.height > all.height - 6) {
    o.y = _pointer.y - 18 - s.height;
  }
  _sign.position = CGPointMake(o.x, MAX(4, o.y));
}

- (void)mouseIdle
{
  if (_sign != nil && _sign->buttons != 0) {
    [self performSelector:@selector(mouseIdle) withObject:nil afterDelay:4.0];
    return; /* (A button held still: it is in use.) */
  }
  fade_away(_ring, 0.3, 1.0);
  fade_away(_sign, 0.3, 1.0);
  _ring = nil;
  _sign = nil;
}

static NSArray<NSString *> *modifier_words(const long flags)
{
  NSMutableArray<NSString *> *out = [NSMutableArray array];
  if (flags & UIKeyModifierControl) {
    [out addObject:@"Ctrl"];
  }
  if (flags & UIKeyModifierAlternate) {
    [out addObject:@"Alt"];
  }
  if (flags & UIKeyModifierShift) {
    [out addObject:@"Shift"];
  }
  if (flags & UIKeyModifierCommand) {
    [out addObject:@"Cmd"];
  }
  return out;
}

- (void)modifiers:(long)flags
{
  if (_sign == nil) {
    return;
  }
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  [_sign showModifiers:modifier_words(flags)];
  [self placeSign];
  [CATransaction commit];
}

- (void)hoverAt:(CGPoint)at pencil:(bool)pencil modifiers:(long)flags
{
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  if (pencil) {
    if (_pencil_hover == nil) {
      _pencil_hover = disc(7.0, UIColor.clearColor, const_color(1, 0.9), 2.0);
      [_pencil_hover addSublayer:[self pencilSign]];
      _pencil_hover.opacity = 0.6;
      [self add:_pencil_hover];
    }
    _pencil_hover.position = at;
  }
  else {
    [self hoverEnd];
    [self pointerAt:at];
    [self modifiers:flags];
  }
  [CATransaction commit];
}

- (void)hoverEnd
{
  if (_pencil_hover == nil) {
    return;
  }
  fade_away(_pencil_hover, 0.2, 1.0);
  _pencil_hover = nil;
}

- (void)hovered:(SIHover *)g
{
  if (g.state != UIGestureRecognizerStateBegan && g.state != UIGestureRecognizerStateChanged) {
    [self hoverEnd];
    return;
  }
  bool pencil = false;
  if (@available(iOS 16.1, *)) {
    pencil = g.zOffset > 0.0;
  }
  [self hoverAt:[g locationInView:_view] pencil:pencil modifiers:g.modifierFlags];
}

- (void)scrollAt:(CGPoint)at by:(CGPoint)by wheel:(bool)wheel modifiers:(long)flags
{
  if (hypot(by.x, by.y) < 0.01) {
    return;
  }
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  [self pointerAt:at];
  [self modifiers:flags];
  /* A wheel's: as Blender takes it, content that goes down is the wheel turned up (GHOST's
   * #handleWheel). A trackpad's: the way the two fingers, and the content, went. */
  const int way = fabs(by.y) >= fabs(by.x) ? ((by.y > 0) == wheel ? 0 : 2) : (by.x > 0 ? 1 : 3);
  [_sign showScroll:way];
  [CATransaction commit];
}

- (void)scrolled:(SIScroll *)g wheel:(bool)wheel
{
  if (g.state != UIGestureRecognizerStateBegan && g.state != UIGestureRecognizerStateChanged) {
    return;
  }
  const CGPoint by = [g translationInView:_view];
  [g setTranslation:CGPointZero inView:_view];
  [self scrollAt:[g locationInView:_view] by:by wheel:wheel modifiers:g.modifierFlags];
}

- (void)wheeled:(SIScroll *)g
{
  [self scrolled:g wheel:true];
}

- (void)slid:(SIScroll *)g
{
  [self scrolled:g wheel:false];
}

/* Keys. */

/** The bars and buttons in the screen's lower part that `row` would cover: up past the topmost. */
static void rise_over(UIView *v, UIView *in, const int depth, CGRect *row)
{
  const CGSize all = in.bounds.size;
  for (UIView *sub in v.subviews) {
    if (sub.hidden || sub.alpha < 0.01 || !sub.userInteractionEnabled) {
      continue;
    }
    const CGRect f = [in convertRect:sub.bounds fromCoordinateSpace:sub];
    if (f.size.width > 0.97 * all.width || f.size.height > 0.3 * all.height) {
      if (depth < 5) {
        rise_over(sub, in, depth + 1, row); /* (A container.) */
      }
    }
    else if (f.size.width > 1.0 && CGRectIntersectsRect(CGRectInset(f, -8.0, -12.0), *row)) {
      row->origin.y = MAX(all.height * 0.25, CGRectGetMinY(f) - 12.0 - row->size.height);
    }
  }
}

/** Low in the middle, above the drawer, the tool's bar and any other row of buttons there. */
- (CGFloat)keysTop:(CGSize)size
{
  const CGSize all = _view.bounds.size;
  CGFloat y = all.height - 96.0 - size.height;
  const CGFloat drawer = CGFloat(blender::ed::sharit::frame_drawer_top_pt());
  if (drawer > 0.0) {
    y = MAX(all.height * 0.25, MIN(y, all.height - drawer - 24.0 - size.height));
  }
  CGRect row = CGRectMake((all.width - size.width) / 2, y, size.width, size.height);
  for (int turn = 0; turn < 4; turn++) {
    const CGFloat was = row.origin.y;
    for (UIWindow *w in _window.windowScene.windows) {
      if (w != _window && !w.hidden && w.userInteractionEnabled) {
        rise_over(w, _view, 0, &row);
      }
    }
    if (row.origin.y == was) {
      break;
    }
  }
  return row.origin.y;
}

/** Each turn of Blender's while keys show: a key may have opened the bar they stand over. */
- (void)keepKeysClear
{
  if (_keys.count > 0) {
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    [self layKeys];
    [CATransaction commit];
  }
}

- (void)layKeys
{
  const CGFloat gap = 10.0;
  CGFloat w = -gap;
  for (CALayer *k in _keys) {
    w += k.bounds.size.width + gap;
  }
  CGFloat x = (_view.bounds.size.width - w) / 2;
  const CGFloat top = [self keysTop:CGSizeMake(w, _keys.firstObject.bounds.size.height)];
  for (CALayer *k in _keys) {
    k.position = CGPointMake(x, top);
    x += k.bounds.size.width + gap;
  }
}

- (void)keyWords:(NSArray<NSString *> *)words
{
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  /* A modifier shown alone, then its key: one press. */
  NSString *all = [words componentsJoinedByString:@" "], *last = _key_words.lastObject;
  if (last != nil && all.length > last.length &&
      [all hasPrefix:[last stringByAppendingString:@" "]] &&
      [@[ @"Ctrl", @"Alt", @"Shift", @"Cmd" ]
          containsObject:[last componentsSeparatedByString:@" "].lastObject])
  {
    [_keys.lastObject removeFromSuperlayer];
    [_keys removeLastObject];
    [_key_words removeLastObject];
  }
  while (_keys.count >= 5) {
    [_keys.firstObject removeFromSuperlayer];
    [_keys removeObjectAtIndex:0];
    [_key_words removeObjectAtIndex:0];
  }
  CALayer *group = [CALayer layer];
  group.anchorPoint = CGPointZero;
  CGFloat x = 0, h = 0;
  for (NSString *w in words) {
    CALayer *cap = keycap(w, 26.0);
    cap.position = CGPointMake(x, 0);
    x += cap.bounds.size.width + 5;
    h = cap.bounds.size.height;
    [group addSublayer:cap];
  }
  group.bounds = CGRectMake(0, 0, x - 5, h);
  [_keys addObject:group];
  [_key_words addObject:all];
  [self add:group];
  [self layKeys];
  [CATransaction commit];
  [NSObject cancelPreviousPerformRequestsWithTarget:self selector:@selector(keysOver) object:nil];
  [self performSelector:@selector(keysOver) withObject:nil afterDelay:1.5];
}

- (void)keysOver
{
  for (CALayer *k in _keys) {
    fade_away(k, 0.3, 1.0);
  }
  [_keys removeAllObjects];
  [_key_words removeAllObjects];
}

/** The Pencil's squeeze or double tap: a word where the keys show. */
- (void)word:(NSString *)text
{
  [self keyWords:@[ text ]];
}

/* Sounds: made here, played beside whatever else sounds.
 * -=S=- (editors, 12-25) Soft and round, for a sound that comes with every stroke: plain tones low
 * enough not to be sharp and high enough for an iPad's speakers, no noise, a rise of some
 * milliseconds and a fall to nothing. Two other sets, to listen to and to put in here, are in
 * `make_sounds.py` (notes/ux-1221-toolbar/input_sounds). */

/** A tone that glides from one pitch to another, rises softly and dies away. */
struct SoundVoice {
  double start_ms, hz_first, hz, glide_ms, share, rise_ms, decay_ms;
};
struct SoundMade {
  double peak;
  std::vector<SoundVoice> voices;
};

static const SoundMade SOUNDS[3] = {
    /* A finger: low, soft and barely there. */
    {0.105, {{0, 300, 250, 20, 1.0, 8, 22}}},
    /* The Pencil: hardly a tick, the quietest of the three. */
    {0.050, {{0, 560, 540, 10, 1.0, 7, 9}}},
    /* A mouse's click: two faint taps, the press and its spring. */
    {0.085, {{0, 400, 390, 10, 1.0, 7, 9}, {50, 480, 470, 10, 0.6, 7, 9}}},
};

/** One after another, so that the same sound does not come twice, and one still sounding is not
 * cut off by the next. */
static const double SOUND_PITCH[4] = {1.0, 0.97, 1.025, 0.985};

/** From 0 to 1, without a corner at either end. */
static double soft_step(const double x)
{
  return 0.5 - 0.5 * cos(M_PI * std::max(0.0, std::min(1.0, x)));
}

static NSData *sound_make(const int kind, const double pitch)
{
  const int rate = 44100;
  const SoundMade &made = SOUNDS[kind];
  double ms = 0.0;
  for (const SoundVoice &v : made.voices) {
    ms = std::max(ms, v.start_ms + v.rise_ms + 7.0 * v.decay_ms); /* (Down 60 dB.) */
  }
  const int n = int(rate * ms / 1000.0);
  std::vector<double> wave(n, 0.0);
  double peak = 0.0;
  for (int i = 0; i < n; i++) {
    for (const SoundVoice &v : made.voices) {
      const double t = 1000.0 * i / rate - v.start_ms;
      if (t > 0.0) {
        const double turns = (v.hz * t + (v.hz_first - v.hz) * v.glide_ms *
                                             (1.0 - exp(-t / v.glide_ms))) /
                             1000.0;
        wave[i] += v.share * sin(2.0 * M_PI * pitch * turns) * soft_step(t / v.rise_ms) *
                   exp(-t / v.decay_ms);
      }
    }
    wave[i] *= soft_step((n - 1 - i) / (0.008 * rate));
    peak = std::max(peak, fabs(wave[i]));
  }
  std::vector<int16_t> pcm(n);
  for (int i = 0; i < n; i++) {
    pcm[i] = int16_t(lround(wave[i] / peak * made.peak * 32767.0));
  }
  const uint32_t bytes = uint32_t(n * 2), riff = 36 + bytes, fmt = 16, r = rate, per_s = rate * 2;
  const uint16_t one = 1, block = 2, bits = 16;
  NSMutableData *d = [NSMutableData data];
  [d appendBytes:"RIFF" length:4];
  [d appendBytes:&riff length:4];
  [d appendBytes:"WAVEfmt " length:8];
  [d appendBytes:&fmt length:4];
  [d appendBytes:&one length:2];
  [d appendBytes:&one length:2];
  [d appendBytes:&r length:4];
  [d appendBytes:&per_s length:4];
  [d appendBytes:&block length:2];
  [d appendBytes:&bits length:2];
  [d appendBytes:"data" length:4];
  [d appendBytes:&bytes length:4];
  [d appendBytes:pcm.data() length:bytes];
  return d;
}

- (void)sound:(int)kind
{
  const double now = CACurrentMediaTime();
  if (!sounds || now - _last_sound < 0.05) {
    return; /* (Two fingers landing together: one sound.) */
  }
  _last_sound = now;
  sounds_played++;
  if (_sound_queue == nil) {
    _sound_queue = dispatch_queue_create("org.sharit.show-input-sound", DISPATCH_QUEUE_SERIAL);
  }
  /* Off the main thread: the session's first change can take a while. */
  dispatch_async(_sound_queue, ^{
    if (self->_players == nil) {
      NSMutableArray<AVAudioPlayer *> *all = [NSMutableArray array];
      for (int i = 0; i < 3 * 4; i++) {
        NSData *made = sound_make(i / 4, SOUND_PITCH[i % 4]);
        AVAudioPlayer *p = [[AVAudioPlayer alloc] initWithData:made
                                                  fileTypeHint:@"com.microsoft.waveform-audio"
                                                         error:nil];
        if (p == nil) {
          return;
        }
        p.volume = 0.6;
        [all addObject:p];
      }
      self->_players = all;
    }
    /* Beside other apps' audio, and silent with the iPad's silent mode; while Blender itself
     * plays, in its session as it stands (silent mode is then not followed). */
    if (AUD_coreaudio_ios_session_ambient) {
      AUD_coreaudio_ios_session_ambient();
    }
    AVAudioPlayer *p = self->_players[kind * 4 + self->_turn[kind]++ % 4];
    p.currentTime = 0.0;
    [p play];
  });
}

- (NSString *)state
{
  int count[3] = {0, 0, 0};
  int holding = 0;
  for (SIMark *m in _marks.objectEnumerator) {
    count[m->kind]++;
    holding += m->hold != nil;
  }
  int above = 0;
  for (UIWindow *w in _window.windowScene.windows) {
    above += w != _window && !w.hidden && w.windowLevel >= _window.windowLevel;
  }
  return [NSString
      stringWithFormat:@"on;fingers:%d;pencil:%d;mouse:%d;buttons:%ld;scroll:%d;hover:%d;taps:%d;"
                       @"holds:%d;holding:%d;keys:%@;sounds:%d;key:%d;above:%d;looks:%d;mods:%@;"
                       @"ambient:%d;trails:%d;keys_at:%@;sign_at:%@",
                       count[0], count[1], _sign != nil, _sign ? _sign->buttons : 0L,
                       _sign ? int([_sign scrolls]) : 0, _pencil_hover != nil, taps, holds, holding,
                       [[_key_words componentsJoinedByString:@"|"]
                           stringByReplacingOccurrencesOfString:@" "
                                                     withString:@"+"],
                       sounds_played, _window.isKeyWindow, above, int(_looks.allObjects.count),
                       [[_sign words] stringByReplacingOccurrencesOfString:@" "
                                                                withString:@"+"] ?: @"",
                       [AVAudioSession.sharedInstance.category
                           isEqualToString:AVAudioSessionCategoryAmbient],
                       trails,
                       [self place:_keys],
                       [self place:_sign ? @[ _sign ] : @[]]];
}

/** The rectangle round `layers` as "x,y,w,h", or nothing. */
- (NSString *)place:(NSArray<CALayer *> *)layers
{
  CGRect all = CGRectNull;
  for (CALayer *l in layers) {
    all = CGRectUnion(all, l.frame);
    for (CALayer *sub in l.sublayers) {
      if (sub.opacity > 0.0f && !CGRectIsEmpty(sub.bounds)) {
        all = CGRectUnion(all, [_view.layer convertRect:sub.bounds fromLayer:sub]);
      }
    }
  }
  return CGRectIsNull(all) ? @"" :
                             [NSString stringWithFormat:@"%.0f,%.0f,%.0f,%.0f",
                                                        all.origin.x,
                                                        all.origin.y,
                                                        all.size.width,
                                                        all.size.height];
}

- (CGPoint)fromScreen:(CGPoint)p
{
  UIWindow *w = blender::ed::sharit::blender_window();
  return w ? [_view convertPoint:p fromCoordinateSpace:w] : p;
}
@end

/* -------------------------------------------------------------------- */
/** \name On and off, and the keys
 * \{ */

namespace blender::ed::sharit {

static SIShow *g_show = nil;

static void show_event(UIEvent *event)
{
  [g_show event:event];
}

/** Keys now are text in Blender itself: its Text Editor or Python Console under the pointer, or a
 * text object being edited. (A field's typing, ours or Blender's own, never comes here.) */
static bool blender_takes_text()
{
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  if (wm == nullptr) {
    return true;
  }
  for (wmWindow &win : wm->windows) {
    if (!win.active && wm->windows.first() != wm->windows.last()) {
      continue;
    }
    bScreen *screen = BKE_workspace_active_screen_get(win.workspace_hook);
    ScrArea *area = screen ? BKE_screen_find_area_xy(
                                 screen, SPACE_TYPE_ANY, win.runtime->eventstate->xy) :
                             nullptr;
    if (area && ELEM(area->spacetype, SPACE_TEXT, SPACE_CONSOLE)) {
      return true;
    }
    ViewLayer *layer = win.scene ? WM_window_get_active_view_layer(&win) : nullptr;
    if (layer) {
      BKE_view_layer_synced_ensure(*G_MAIN, win.scene, layer);
      const Object *ob = BKE_view_layer_active_object_get(layer);
      if (ob && ob->type == OB_FONT && ob->mode == OB_MODE_EDIT) {
        return true;
      }
    }
  }
  return false;
}

static NSString *key_word(const long usage, NSString *ignoring)
{
  static const std::map<long, const char *> names = {
      {UIKeyboardHIDUsageKeyboardReturnOrEnter, "Enter"},
      {UIKeyboardHIDUsageKeyboardEscape, "Esc"},
      {UIKeyboardHIDUsageKeyboardDeleteOrBackspace, "Backspace"},
      {UIKeyboardHIDUsageKeyboardDeleteForward, "Delete"},
      {UIKeyboardHIDUsageKeyboardTab, "Tab"},
      {UIKeyboardHIDUsageKeyboardSpacebar, "Space"},
      {UIKeyboardHIDUsageKeyboardCapsLock, "Caps Lock"},
      {UIKeyboardHIDUsageKeyboardHome, "Home"},
      {UIKeyboardHIDUsageKeyboardEnd, "End"},
      {UIKeyboardHIDUsageKeyboardPageUp, "Page Up"},
      {UIKeyboardHIDUsageKeyboardPageDown, "Page Down"},
      {UIKeyboardHIDUsageKeyboardInsert, "Insert"},
      {UIKeyboardHIDUsageKeyboardLeftArrow, "\u2190"},
      {UIKeyboardHIDUsageKeyboardUpArrow, "\u2191"},
      {UIKeyboardHIDUsageKeyboardRightArrow, "\u2192"},
      {UIKeyboardHIDUsageKeyboardDownArrow, "\u2193"},
      {UIKeyboardHIDUsageKeypadEnter, "Num Enter"},
      {UIKeyboardHIDUsageKeypadPeriod, "Num ."},
      {UIKeyboardHIDUsageKeypadPlus, "Num +"},
      {UIKeyboardHIDUsageKeypadHyphen, "Num -"},
      {UIKeyboardHIDUsageKeypadAsterisk, "Num *"},
      {UIKeyboardHIDUsageKeypadSlash, "Num /"},
  };
  if (usage >= UIKeyboardHIDUsageKeyboardF1 && usage <= UIKeyboardHIDUsageKeyboardF12) {
    return [NSString stringWithFormat:@"F%ld", usage - UIKeyboardHIDUsageKeyboardF1 + 1];
  }
  if (usage >= UIKeyboardHIDUsageKeypad1 && usage <= UIKeyboardHIDUsageKeypad0) {
    return [NSString stringWithFormat:@"Num %ld", (usage - UIKeyboardHIDUsageKeypad1 + 1) % 10];
  }
  if (const auto it = names.find(usage); it != names.end()) {
    return [NSString stringWithUTF8String:it->second];
  }
  /* The keyboard's own layout. Never UIKit's names of keys that type nothing. */
  if (ignoring.length == 0 || ignoring.length > 2 || [ignoring characterAtIndex:0] < 0x20) {
    return nil;
  }
  return ignoring.uppercaseString;
}

static void show_key(const long usage,
                     NSString * /*characters*/,
                     NSString *ignoring,
                     const long flags,
                     const bool down)
{
  if (g_show == nil) {
    return;
  }
  const bool modifier = usage >= UIKeyboardHIDUsageKeyboardLeftControl &&
                        usage <= UIKeyboardHIDUsageKeyboardRightGUI;
  /* Beside the drawn mouse too, which else hears of them only when it moves. */
  static const long of_usage[4] = {
      UIKeyModifierControl, UIKeyModifierShift, UIKeyModifierAlternate, UIKeyModifierCommand};
  const long own = modifier ? of_usage[(usage - UIKeyboardHIDUsageKeyboardLeftControl) % 4] : 0;
  [g_show modifiers:down ? (flags | own) : (flags & ~own)];
  if (!down) {
    return;
  }
  if (blender_takes_text() && !(flags & (UIKeyModifierCommand | UIKeyModifierControl))) {
    return; /* (A shortcut there, Ctrl or Command with a key, is still shown.) */
  }
  NSMutableArray<NSString *> *words = [modifier_words(flags | own) mutableCopy];
  if (!modifier) {
    NSString *word = key_word(usage, ignoring);
    if (word == nil) {
      return;
    }
    [words addObject:word];
  }
  if (words.count > 0) {
    [g_show keyWords:words];
  }
}

static void show_pencil(const int what)
{
  [g_show word:what == 0 ? @"Double Tap" : @"Squeeze"];
}

void show_input_sync()
{
  const bool want = U.interface_style.show_input != 0;
  if (g_show != nil) {
    g_show->sounds = U.interface_style.show_input_sounds != 0;
  }
  if (want == (g_show != nil)) {
    [g_show keepKeysClear];
    return;
  }
  if (!want) {
    GHOST_iosShowInputEvent = nullptr;
    GHOST_iosShowInputKey = nullptr;
    GHOST_iosShowInputPencil = nullptr;
    [g_show end];
    g_show = nil;
    return;
  }
  UIWindowScene *scene = blender_window().windowScene;
  if (scene == nil) {
    return; /* The next turn. */
  }
  g_show = [[SIShow alloc] initInScene:scene];
  g_show->sounds = U.interface_style.show_input_sounds != 0;
  GHOST_iosShowInputEvent = show_event;
  GHOST_iosShowInputKey = show_key;
  GHOST_iosShowInputPencil = show_pencil;
}

bool show_input_on()
{
  return g_show != nil;
}

std::string show_input_dev(const std::string &kind,
                           const float x,
                           const float y,
                           const float a,
                           const float b,
                           const long flags)
{
  if (g_show == nil) {
    return "off";
  }
  if (kind == "sound") {
    /* -=S=- (editors, 12-25) For the bench: one of the three sounds, one of its versions. */
    const int which = std::clamp(int(x), 0, 2), version = std::clamp(int(y), 0, 3);
    NSData *made = sound_make(which, SOUND_PITCH[version]);
    return [made base64EncodedStringWithOptions:0].UTF8String;
  }
  const CGPoint at = [g_show fromScreen:CGPointMake(x, y)];
  if (kind == "move") {
    [g_show hoverAt:at pencil:false modifiers:flags];
  }
  else if (kind == "pencil") {
    [g_show hoverAt:at pencil:true modifiers:flags];
  }
  else if (kind == "wheel" || kind == "scroll") {
    [g_show scrollAt:at by:CGPointMake(a, b) wheel:kind == "wheel" modifiers:flags];
  }
  return [g_show state].UTF8String;
}

}  // namespace blender::ed::sharit

/** \} */
