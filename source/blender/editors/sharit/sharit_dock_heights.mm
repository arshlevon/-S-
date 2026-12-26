/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 *
 * -=S=- (interface, 12-24, UX rule 28) With two or more panes open in the dock, the gap between two
 * of them is a handle, the sister of the column's width edge (`sharit_dock_edge.mm`):
 *
 * - A drag (finger, Pencil, mouse, trackpad) moves the gap: the pane above and the one below
 *   change, every other keeps its height, none goes under 240 pt (#frame_dock_gap_move). A double
 *   tap puts the two panes' default shares back (#frame_dock_gap_reset).
 * - What is the handle's: the gap, the last 8 pt of the pane above, and the LOWER pane's bar
 *   wherever it has no control. Properties has no bar, its panels scroll from the pane's top: there
 *   the first 16 pt, the margin over the first field, or the handle was 16 pt high in all. Never a
 *   drag that starts further in a pane's scrolling content (that is a scroll), nor one that starts
 *   on a control.
 * - -=S=- (editors, 12-24, rule 39) And, for a drag and the light, all within 22 pt of the gap's
 *   middle, whatever is under it (the user: "They both need to be easier and have a bigger touch radius"):
 *   a tap there stays the row's or the button's. The double tap keeps the places above.
 * - Nothing is drawn at rest (rule 31); touched, dragged or under a pointer, the same light as the
 *   width edge's (#SHEdgeGlow). A pointer takes an up-down resize shape.
 * - VoiceOver: an adjustable element for each gap, "Height of <the pane above>".
 */

#import <UIKit/UIGestureRecognizerSubclass.h>
#import <UIKit/UIKit.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

#include "ED_sharit_frame.hh"

#include "sharit_dock_edge.hh"
#include "sharit_dock_heights.hh"
#include "sharit_internal.hh"

using namespace blender::ed::sharit;

/** The most of the upper pane's foot, and the height of the lower pane's bar (points). */
static const CGFloat k_upper_foot = 8.0;
static const CGFloat k_lower_bar = 44.0;
/** What of the lower pane's top is the handle's where that is scrolling content. */
static const CGFloat k_lower_scroll = 16.0;
/** The column's leading points are the width edge's (half of its 44 pt zone). */
static const CGFloat k_width_edge = 22.0;
/** VoiceOver's step (points). */
static const CGFloat k_step = 40.0;
static constexpr int k_gaps = DOCK_PANE_NUM - 1;
/** The places that take touches at a gap (#sk_listenOn:). */
static constexpr int k_places = 2;

static __weak SHDockHeightHandles *g_handles = nil;

static NSString *pane_name(const DockPane pane)
{
  switch (pane) {
    case DockPane::Outliner:
      return @"Outliner";
    case DockPane::Properties:
      return @"Properties";
    case DockPane::NPanel:
      return @"N Panel";
    case DockPane::Addons:
      return @"Add-ons";
  }
  return @"";
}

namespace blender::ed::sharit {

DockUnder dock_what_is_under(UIView *hit, UIView *root)
{
  for (UIView *v = hit; v != nil && v != root; v = v.superview) {
    if ([v isKindOfClass:UIControl.class] || [v conformsToProtocol:@protocol(UITextInput)] ||
        (v.accessibilityTraits & (UIAccessibilityTraitButton | UIAccessibilityTraitAdjustable)))
    {
      return DockUnder::Control;
    }
    if ([v isKindOfClass:UIScrollView.class]) {
      return DockUnder::Scroll;
    }
  }
  return DockUnder::Bare;
}

bool dock_is_text_fields(UIGestureRecognizer *g)
{
  return [g.view conformsToProtocol:@protocol(UITextInput)];
}

bool dock_is_writing(UITouch *touch)
{
  const bool by_hand = touch.type == UITouchTypePencil && UIScribbleInteraction.pencilInputExpected;
  for (UIView *v = touch.view; v != nil; v = v.superview) {
    if ([v conformsToProtocol:@protocol(UITextInput)]) {
      return by_hand || v.isFirstResponder;
    }
  }
  /* (Until it is being edited, the kit's field takes the touches of the text field in it.) */
  for (UIView *v in by_hand ? touch.view.subviews : @[]) {
    if ([v conformsToProtocol:@protocol(UITextInput)] &&
        CGRectContainsPoint(v.bounds, [touch locationInView:v]))
    {
      return true;
    }
  }
  return false;
}

bool dock_hold_fired(UIView *hit)
{
  for (UIView *v = hit; v != nil; v = v.superview) {
    for (UIGestureRecognizer *g in v.gestureRecognizers) {
      /* (One of no duration is no hold: the edges' own watch of a finger, a mouse's press.) */
      if ([g isKindOfClass:UILongPressGestureRecognizer.class] &&
          ((UILongPressGestureRecognizer *)g).minimumPressDuration > 0.0 &&
          (g.state == UIGestureRecognizerStateBegan || g.state == UIGestureRecognizerStateChanged))
      {
        return true;
      }
    }
  }
  return false;
}

bool dock_in_popup(UIView *hit)
{
  for (UIView *v = hit; v != nil; v = v.superview) {
    if ([v isKindOfClass:NSClassFromString(@"SKPopoverContainer")] ||
        [v isKindOfClass:NSClassFromString(@"SKMenuPopover")] ||
        /* -=S=- (interface, 12-24) The puck lies over the dock wherever a person puts it. */
        [v isKindOfClass:NSClassFromString(@"SKPuck")])
    {
      return true;
    }
  }
  return false;
}

}  // namespace blender::ed::sharit

@implementation SHDockHoldGuard

+ (instancetype)guardOn:(UIView *)view delegate:(id<UIGestureRecognizerDelegate>)delegate
{
  SHDockHoldGuard *hold_guard = [[self alloc] initWithTarget:nil action:nil];
  hold_guard.cancelsTouchesInView = NO;
  hold_guard.delaysTouchesBegan = NO;
  hold_guard.delaysTouchesEnded = NO;
  hold_guard.delegate = delegate;
  [view addGestureRecognizer:hold_guard];
  return hold_guard;
}

+ (BOOL)holdsBack:(UIGestureRecognizer *)other
{
  if (![other isKindOfClass:UILongPressGestureRecognizer.class]) {
    return NO;
  }
  UILongPressGestureRecognizer *press = (UILongPressGestureRecognizer *)other;
  return press.numberOfTouchesRequired == 1 && press.minimumPressDuration > 0.0;
}

- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  self.state = UIGestureRecognizerStateFailed;
}

- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  self.state = UIGestureRecognizerStateFailed;
}

@end

/** VoiceOver's element of one gap. */
@interface SHPaneHeightElement : UIView
@property(nonatomic) DockGap gap;
@end

@implementation SHPaneHeightElement

- (void)sk_moveBy:(CGFloat)step
{
  const DockGap gap = _gap;
  const float y = gap.y + float(step);
  enqueue_edit(nullptr,
               [gap, y](blender::bContext *) { frame_dock_gap_move(gap.upper, gap.lower, y); });
}

- (void)accessibilityIncrement
{
  [self sk_moveBy:k_step];
}

- (void)accessibilityDecrement
{
  [self sk_moveBy:-k_step];
}

@end

@implementation SHDockHeightHandles {
  __weak UIView *_view;
  __weak UIView *_blender;
  /** One of each on Blender's window (the gap itself) and on the native container, a window of its
   * own, which holds every pane: the Outliner's and Properties' views beside Touch's, the others'
   * cards in Touch's. */
  NSMutableArray<UIPanGestureRecognizer *> *_pans;
  NSMutableArray<UITapGestureRecognizer *> *_doubles;
  NSMutableArray<UILongPressGestureRecognizer *> *_touches;
  NSMutableArray<UIHoverGestureRecognizer *> *_hovers;
  NSMutableArray<UIPointerInteraction *> *_pointers;
  NSMutableArray<SHEdgeGlow *> *_glows;
  NSMutableArray<SHPaneHeightElement *> *_elements;
  /** The gaps now, places in `_view`'s points. */
  DockGap _gaps[k_gaps];
  int _count;
  /** The gap (by the pane above it) a touch went down on, a drag moves, a finger or a pointer
   * rests on; -1: none. */
  int _down, _dragged;
  int _touched[k_places], _hovered[k_places];
  /** Where the touch went down, and the gap's middle there: the gap follows the finger from its
   * touch-down (the drag is recognized some 10 pt on). */
  CGFloat _down_y, _down_gap_y;
  /** -=S=- (interface, 12-24, rule 39) On each window: what a mouse's holds wait for. */
  NSMutableArray<SHDockHoldGuard *> *_guards;
  /** The view it went down on, and whether a guard has the touch. */
  __weak UIView *_down_on;
  bool _down_guarded;
}

- (instancetype)initWithView:(UIView *)view blenderWindow:(UIView *)blender
{
  self = [super init];
  if (self) {
    _view = view;
    _blender = blender;
    _down = _dragged = -1;
    std::fill_n(_touched, k_places, -1);
    std::fill_n(_hovered, k_places, -1);
    _pans = [NSMutableArray array];
    _doubles = [NSMutableArray array];
    _touches = [NSMutableArray array];
    _hovers = [NSMutableArray array];
    _pointers = [NSMutableArray array];
    _guards = [NSMutableArray array];
    _glows = [NSMutableArray array];
    _elements = [NSMutableArray array];
    for (int i = 0; i < k_gaps; i++) {
      SHEdgeGlow *glow = [[SHEdgeGlow alloc] initWithFrame:CGRectZero];
      [view addSubview:glow];
      [_glows addObject:glow];
      SHPaneHeightElement *e = [[SHPaneHeightElement alloc] initWithFrame:CGRectZero];
      e.backgroundColor = UIColor.clearColor;
      e.userInteractionEnabled = NO;
      e.hidden = YES;
      e.isAccessibilityElement = YES;
      e.accessibilityTraits = UIAccessibilityTraitAdjustable;
      e.accessibilityHint = @"Drag up or down to share the height between the two panes; double "
                            @"tap for the default heights";
      e.accessibilityIdentifier = [NSString stringWithFormat:@"dock.height_handle.%d", i];
      [view addSubview:e];
      [_elements addObject:e];
    }
    if (blender) {
      [self sk_listenOn:blender];
    }
    [self sk_listenOn:native_container() ?: view];
    g_handles = self;
  }
  return self;
}

- (void)sk_listenOn:(UIView *)on
{
  UIPanGestureRecognizer *pan = [[UIPanGestureRecognizer alloc] initWithTarget:self
                                                                        action:@selector(sk_pan:)];
  pan.maximumNumberOfTouches = 1;
  pan.name = @"sharit.takes_drag"; /* (Rule 27b: asked before a mouse's press is Blender's.) */
  [_pans addObject:pan];
  UITapGestureRecognizer *twice = [[UITapGestureRecognizer alloc]
      initWithTarget:self
              action:@selector(sk_double:)];
  twice.numberOfTapsRequired = 2;
  twice.cancelsTouchesInView = NO;
  twice.delaysTouchesEnded = NO;
  [_doubles addObject:twice];
  UILongPressGestureRecognizer *touch = [[UILongPressGestureRecognizer alloc]
      initWithTarget:self
              action:@selector(sk_touch:)];
  touch.minimumPressDuration = 0.0;
  touch.allowableMovement = CGFLOAT_MAX;
  touch.cancelsTouchesInView = NO;
  touch.delaysTouchesBegan = NO;
  touch.delaysTouchesEnded = NO;
  [_touches addObject:touch];
  UIHoverGestureRecognizer *hover = [[UIHoverGestureRecognizer alloc]
      initWithTarget:self
              action:@selector(sk_hover:)];
  [_hovers addObject:hover];
  for (UIGestureRecognizer *g in @[ pan, twice, touch, hover ]) {
    g.delegate = self;
    [on addGestureRecognizer:g];
  }
  UIPointerInteraction *pointer = [[UIPointerInteraction alloc] initWithDelegate:self];
  [on addInteraction:pointer];
  [_pointers addObject:pointer];
  [_guards addObject:[SHDockHoldGuard guardOn:on delegate:self]];
}

/** What was added to the two windows goes with the handles: Touch's layout goes when the style
 * turns to Desktop, the windows stay, and a pointer interaction left on it ends the app at the
 * mouse's next move (see #SHDockWidthEdge's). */
- (void)dealloc
{
  for (UIPointerInteraction *p in _pointers) {
    [p.view removeInteraction:p];
  }
  for (NSArray<UIGestureRecognizer *> *list in @[ _pans, _doubles, _touches, _hovers, _guards ]) {
    for (UIGestureRecognizer *g in list) {
      [g.view removeGestureRecognizer:g];
    }
  }
}

/* -------------------------------------------------------------------- */
/** \name Where the handles are
 * \{ */

- (void)refresh
{
  UIView *view = _view;
  DockGap gaps[k_gaps];
  const int count = view.window ? frame_dock_gaps(gaps) : 0;
  if (count >= 0) { /* (Under 0: a pane just opened isn't placed yet; the last ones stay.) */
    _count = 0;
    for (int i = 0; i < count; i++) {
      if (!gaps[i].movable) {
        continue; /* (No room to give: no handle.) */
      }
      DockGap gap = gaps[i];
      const CGPoint from = [view convertPoint:CGPointMake(gap.x, gap.upper_foot) fromView:nil];
      const CGFloat shift = from.y - gap.upper_foot;
      gap.x = float(from.x);
      gap.y += float(shift);
      gap.upper_foot += float(shift);
      gap.lower_top += float(shift);
      _gaps[_count++] = gap;
    }
  }
  [self sk_light];
}

- (bool)sk_isLit:(int)upper
{
  bool lit = _dragged == upper;
  for (int i = 0; i < k_places && _dragged < 0; i++) {
    lit |= _touched[i] == upper || _hovered[i] == upper;
  }
  return lit;
}

- (void)sk_light
{
  for (int i = 0; i < k_gaps; i++) {
    SHPaneHeightElement *e = _elements[i];
    SHEdgeGlow *glow = _glows[i];
    e.hidden = i >= _count;
    if (i >= _count) {
      glow.lit = NO;
      continue;
    }
    const DockGap gap = _gaps[i];
    e.gap = gap;
    e.frame = CGRectMake(gap.x + k_width_edge, gap.upper_foot - k_upper_foot,
                         MAX(0.0, gap.width - k_width_edge),
                         k_upper_foot + gap.lower_top - gap.upper_foot);
    e.accessibilityLabel = [NSString stringWithFormat:@"Height of %@", pane_name(gap.upper)];
    e.accessibilityValue = [NSString stringWithFormat:@"%.0f points", gap.upper_height];
    /* The light spills up from behind the lower pane's top edge, as from the drawer's. */
    [glow setRim:CGRectMake(gap.x, gap.lower_top, gap.width, k_lower_bar)
            side:CGRectMinYEdge];
    glow.lit = [self sk_isLit:int(gap.upper)];
  }
}

/** -=S=- (editors, 12-24, rule 39) The gap whose handle takes a drag from `at` and lights under a
 * pointer there: within #dock_edge_reach of the gap's middle over the column's whole width, and
 * #sk_gapAt:hit:'s places. */
- (int)sk_gapNear:(CGPoint)at hit:(UIView *)hit
{
  int nearest = -1;
  CGFloat best = dock_edge_reach + 0.5;
  for (int i = 0; i < _count; i++) {
    const DockGap &gap = _gaps[i];
    const CGFloat off = fabs(at.y - (gap.upper_foot + gap.lower_top) * 0.5);
    if (at.x >= gap.x && at.x <= gap.x + gap.width && off < best) {
      nearest = i;
      best = off;
    }
  }
  if (nearest >= 0) {
    return dock_in_popup(hit) ? -1 : nearest;
  }
  return [self sk_gapAt:at hit:hit];
}

/** The gap whose handle `at` (in the view) is on, `hit` the view there: its index, or -1. */
- (int)sk_gapAt:(CGPoint)at hit:(UIView *)hit
{
  for (int i = 0; i < _count; i++) {
    const DockGap &gap = _gaps[i];
    if (at.x < gap.x + k_width_edge || at.x > gap.x + gap.width ||
        at.y < gap.upper_foot - k_upper_foot || at.y > gap.lower_top + k_lower_bar ||
        dock_in_popup(hit))
    {
      continue;
    }
    if (at.y <= gap.lower_top) {
      return i;
    }
    const DockUnder under = dock_what_is_under(hit, _view);
    return (under == DockUnder::Bare ||
            (under == DockUnder::Scroll && at.y <= gap.lower_top + k_lower_scroll)) ?
               i :
               -1;
  }
  return -1;
}

/** As #sk_gapNear:hit:, where a pointer or a resting finger is now; in the column's first points,
 * which are the width edge's too, only that one lights. */
- (int)sk_upperUnder:(UIGestureRecognizer *)g
{
  UIView *on = g.view;
  return [self sk_upperAt:[g locationInView:_view]
                      hit:[on hitTest:[g locationInView:on] withEvent:nil]];
}

- (int)sk_upperAt:(CGPoint)at hit:(UIView *)hit
{
  const int i = [self sk_gapNear:at hit:hit];
  return (i < 0 || at.x < _gaps[i].x + k_width_edge) ? -1 : int(_gaps[i].upper);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The gestures
 * \{ */

- (void)sk_pan:(UIPanGestureRecognizer *)pan
{
  if (pan.state == UIGestureRecognizerStateBegan) {
    _dragged = _down;
  }
  if (_dragged >= 0 && pan.state != UIGestureRecognizerStateCancelled &&
      pan.state != UIGestureRecognizerStateFailed)
  {
    const int upper = _dragged;
    for (int i = 0; i < _count; i++) {
      if (int(_gaps[i].upper) != upper) {
        continue;
      }
      const DockGap gap = _gaps[i];
      const CGFloat in_view = _down_gap_y + [pan locationInView:_view].y - _down_y;
      const float y = float([_view convertPoint:CGPointMake(0.0, in_view) toView:nil].y);
      enqueue_edit(&g_handles, [gap, y](blender::bContext *) {
        frame_dock_gap_move(gap.upper, gap.lower, y);
      });
    }
  }
  if (pan.state != UIGestureRecognizerStateBegan && pan.state != UIGestureRecognizerStateChanged) {
    _dragged = -1;
  }
  [self sk_light];
}

- (void)sk_double:(UITapGestureRecognizer *)tap
{
  UIView *on = tap.view;
  const int at = [self sk_gapAt:[tap locationInView:_view]
                            hit:[on hitTest:[tap locationInView:on] withEvent:nil]];
  for (int i = 0; i < _count && tap.state == UIGestureRecognizerStateRecognized; i++) {
    if (i == at) {
      const DockGap gap = _gaps[i];
      enqueue_edit(nullptr,
                   [gap](blender::bContext *) { frame_dock_gap_reset(gap.upper, gap.lower); });
    }
  }
}

- (void)sk_touch:(UILongPressGestureRecognizer *)touch
{
  const NSUInteger i = [_touches indexOfObjectIdenticalTo:touch];
  if (i == NSNotFound) {
    return;
  }
  if (touch.state == UIGestureRecognizerStateBegan) {
    _touched[i] = [self sk_upperUnder:touch];
  }
  else if (touch.state != UIGestureRecognizerStateChanged) {
    _touched[i] = -1;
  }
  [self sk_light];
}

- (void)sk_hover:(UIHoverGestureRecognizer *)hover
{
  const NSUInteger i = [_hovers indexOfObjectIdenticalTo:hover];
  if (i == NSNotFound) {
    return;
  }
  const bool over = hover.state == UIGestureRecognizerStateBegan ||
                    hover.state == UIGestureRecognizerStateChanged;
  _hovered[i] = over ? [self sk_upperUnder:hover] : -1;
  [self sk_light];
}

/** -=S=- (sculpt, 12-24, A65) Blender's hold asks (`GHOST_WindowIOS.mm`): the touch of `drag` went
 * down between the two panes, not only within the handle's reach. */
- (BOOL)sk_isOnOwnGap:(UIGestureRecognizer *)drag
{
  if (![_pans containsObject:(UIPanGestureRecognizer *)drag] || drag.numberOfTouches != 1) {
    return NO;
  }
  for (int i = 0; i < _count; i++) {
    if (int(_gaps[i].upper) == _down) {
      return _down_y >= _gaps[i].upper_foot && _down_y <= _gaps[i].lower_top;
    }
  }
  return NO;
}

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture shouldReceiveTouch:(UITouch *)touch
{
  if ([_hovers containsObject:(UIHoverGestureRecognizer *)gesture]) {
    return YES;
  }
  const bool drag = [_pans containsObject:(UIPanGestureRecognizer *)gesture];
  if (drag && (_dragged >= 0 || dock_is_writing(touch))) {
    return NO; /* -=S=- (interface, 12-24, rule 39) A second finger; a field's own drag. */
  }
  /* Where the touch went down decides. */
  const CGPoint at = [touch locationInView:_view];
  const int i = [_doubles containsObject:(UITapGestureRecognizer *)gesture] ?
                    [self sk_gapAt:at hit:touch.view] :
                    [self sk_gapNear:at hit:touch.view];
  /* (A mouse picks a row up at once, without a rest.) */
  const bool guarded = i >= 0 && touch.type == UITouchTypeIndirectPointer;
  if ([gesture isKindOfClass:SHDockHoldGuard.class]) {
    return guarded;
  }
  /* (interface, 12-24: the first finger's alone.) */
  if (i >= 0 && drag && _pans[0].numberOfTouches + _pans.lastObject.numberOfTouches == 0) {
    _down_on = touch.view;
    _down_guarded = guarded;
    _down = int(_gaps[i].upper);
    _down_y = at.y;
    _down_gap_y = _gaps[i].y;
  }
  return i >= 0;
}

- (BOOL)gestureRecognizerShouldBegin:(UIGestureRecognizer *)gesture
{
  if ([_pans containsObject:(UIPanGestureRecognizer *)gesture]) {
    const CGPoint v = [(UIPanGestureRecognizer *)gesture velocityInView:_view];
    return _down >= 0 && fabs(v.y) > fabs(v.x) &&
           (_down_guarded || !dock_hold_fired(_down_on));
  }
  return YES;
}

/** (The width edge's too: where the two cross, the drag's direction says whose it is.) */
- (BOOL)sk_isMine:(UIGestureRecognizer *)g
{
  return g.delegate == self || [g.delegate isKindOfClass:SHDockWidthEdge.class];
}

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)other
{
  /* The lights and the double tap watch alongside everything; the drags are the handle's own. */
  return ![_pans containsObject:(UIPanGestureRecognizer *)gesture];
}

/** Blender's one-finger drags, and a pane's scroll, wait for the handle's drag: it takes a touch
 * only on the handle, so elsewhere nothing waits.
 * -=S=- (interface, 12-24, rule 39) A hold does not wait: the drag fails only at the lift, so in
 * the whole reach no hold ever fired (a row's menu, its pick-up, number fields marked together).
 * The drag gives way to a hold that has fired instead (#dock_hold_fired); in the gap itself that is
 * Blender's own, so a finger that rests there has to lift and start again. A mouse's holds wait as
 * before (#SHDockHoldGuard). */
- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldBeRequiredToFailByGestureRecognizer:(UIGestureRecognizer *)other
{
  if ([gesture isKindOfClass:SHDockHoldGuard.class]) {
    return [SHDockHoldGuard holdsBack:other] && ![self sk_isMine:other];
  }
  if (![_pans containsObject:(UIPanGestureRecognizer *)gesture] || [self sk_isMine:other]) {
    return NO;
  }
  if ([other isKindOfClass:UILongPressGestureRecognizer.class]) {
    return NO;
  }
  if (dock_is_text_fields(other)) {
    return YES; /* -=S=- (editors, 12-24, rule 39) */
  }
  if ([other isKindOfClass:UIPanGestureRecognizer.class]) {
    return ((UIPanGestureRecognizer *)other).maximumNumberOfTouches == 1 ||
           [other.view isKindOfClass:UIScrollView.class];
  }
  return NO;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The pointer's resize shape
 * \{ */

- (UIPointerRegion *)pointerInteraction:(UIPointerInteraction *)interaction
                       regionForRequest:(UIPointerRegionRequest *)request
                          defaultRegion:(UIPointerRegion *)defaultRegion
{
  UIView *view = _view, *on = interaction.view;
  if (view.window == nil || on == nil) {
    return nil;
  }
  const CGPoint at = [view convertPoint:request.location fromView:on];
  const int upper = [self sk_upperAt:at hit:[on hitTest:request.location withEvent:nil]];
  int i = -1;
  for (int j = 0; j < _count && upper >= 0; j++) {
    i = int(_gaps[j].upper) == upper ? j : i;
  }
  if (i < 0) {
    return nil;
  }
  /* (On the bar, a small region around the pointer: its buttons keep their own shapes.) */
  const DockGap &gap = _gaps[i];
  const CGRect zone = (at.y <= gap.lower_top && at.y >= gap.upper_foot - k_upper_foot) ?
                          CGRectMake(gap.x + k_width_edge, gap.upper_foot - k_upper_foot,
                                     gap.width - k_width_edge,
                                     k_upper_foot + gap.lower_top - gap.upper_foot) :
                          CGRectMake(at.x - 2.0, at.y - 2.0, 4.0, 4.0);
  return [UIPointerRegion regionWithRect:[on convertRect:zone fromView:view]
                              identifier:@"dock.height_handle"];
}

- (UIPointerStyle *)pointerInteraction:(UIPointerInteraction *)interaction
                        styleForRegion:(UIPointerRegion *)region
{
  /* An up-down arrow: the width edge's left-right one, turned. */
  static const CGPoint points[] = {
      {6, 0}, {12, 6}, {8, 6}, {8, 16}, {12, 16}, {6, 22}, {0, 16}, {4, 16}, {4, 6}, {0, 6}};
  UIBezierPath *p = [UIBezierPath bezierPath];
  [p moveToPoint:points[0]];
  for (int i = 1; i < int(sizeof(points) / sizeof(points[0])); i++) {
    [p addLineToPoint:points[i]];
  }
  [p closePath];
  [p applyTransform:CGAffineTransformMakeTranslation(-6, -11)];
  return [UIPointerStyle styleWithShape:[UIPointerShape shapeWithPath:p] constrainedAxes:0];
}

/** \} */

/** Development: a place on the screen in the view's points. */
- (CGPoint)benchPoint:(CGPoint)on_screen
{
  return [_view convertPoint:on_screen fromView:nil];
}

/** Development: a pointer at `at` (the view's points) over `hit`, heard by the hover recognizers
 * whose views are in `chain`. Returns whether a handle is lit. */
- (BOOL)benchHoverAt:(CGPoint)at hit:(UIView *)hit chain:(NSArray<UIView *> *)chain
{
  for (NSUInteger i = 0; i < _hovers.count; i++) {
    _hovered[i] = [chain containsObject:_hovers[i].view] ? [self sk_upperAt:at hit:hit] : -1;
  }
  [self sk_light];
  BOOL lit = NO;
  for (int i = 0; i < _count; i++) {
    lit |= _glows[i].lit;
  }
  return lit;
}

/** Development: `n=<handles>`, then for each `<upper>:<gap y>:<upper pt>:<lower pt>:<glow>`. */
- (std::string)sk_benchState
{
  std::string s = "n=" + std::to_string(_count);
  for (int i = 0; i < _count; i++) {
    char text[128];
    snprintf(text, sizeof(text), " %d:%.1f:%.1f:%.1f:%.2f:%d", int(_gaps[i].upper), _gaps[i].y,
             _gaps[i].upper_height, _gaps[i].lower_height,
             _glows[i].hidden ? 0.0 : _glows[i].alpha, int(_glows[i].lit));
    s += text;
  }
  return s;
}

/** Development: how many of the handles' recognizers and pointer interactions `on` holds. */
+ (int)sk_benchLeftOn:(UIView *)on
{
  int n = 0;
  for (UIGestureRecognizer *g in on.gestureRecognizers) {
    n += [g.delegate isKindOfClass:SHDockHeightHandles.class] ? 1 : 0;
  }
  for (id<UIInteraction> i in on.interactions) {
    if ([i isKindOfClass:UIPointerInteraction.class]) {
      id<UIPointerInteractionDelegate> d = ((UIPointerInteraction *)i).delegate;
      n += (d == nil || [d isKindOfClass:SHDockHeightHandles.class]) ? 1 : 0;
    }
  }
  return n;
}

@end

/** Development (from the bench by `ctypes`, on the main thread): the handles' state
 * (#sk_benchState); `forget` first drops every height given by hand (a test's set-up). */
extern "C" __attribute__((used, visibility("default"))) const char *SHARIT_benchDockHeights(
    const int forget)
{
  static std::string said;
  if (forget) {
    frame_dock_heights_forget();
  }
  SHDockHeightHandles *handles = g_handles;
  said = handles ? [handles sk_benchState] : "";
  return said.c_str();
}

/** -=S=- (editors, 12-24, rule 39) Development: a pointer at (`x`, `y`), the screen's points, given
 * to the hover handlers of the dock's edges as UIKit would: only to those whose view holds the
 * view there (the bench can't make UIKit's hover). Outside the screen: gone. Returns 1 when the
 * width edge is lit, 2 when a height handle is, 3 for both. */
extern "C" __attribute__((used, visibility("default"))) int SHARIT_benchDockHover(const float x,
                                                                                  const float y)
{
  UIView *container = native_container();
  UIView *hit = nil;
  for (UIWindow *w in @[ container.window ?: blender_window(), blender_window() ]) {
    hit = hit ?: [w hitTest:[w convertPoint:CGPointMake(x, y) fromWindow:nil] withEvent:nil];
  }
  NSMutableArray<UIView *> *chain = [NSMutableArray array];
  for (UIView *v = hit; v != nil; v = v.superview) {
    [chain addObject:v];
  }
  SHDockHeightHandles *handles = g_handles;
  const CGPoint at = handles ? [handles benchPoint:CGPointMake(x, y)] : CGPointZero;
  return (dock_edge_bench_hover(at, hit, chain) ? 1 : 0) |
         ([handles benchHoverAt:at hit:hit chain:chain] ? 2 : 0);
}

/** Development: what of the handles is on the two windows (0 once Touch is left). */
extern "C" __attribute__((used, visibility("default"))) int SHARIT_benchDockHeightsOnWindow()
{
  return [SHDockHeightHandles sk_benchLeftOn:blender_window()] +
         [SHDockHeightHandles sk_benchLeftOn:native_container()];
}
