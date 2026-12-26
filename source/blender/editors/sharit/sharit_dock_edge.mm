/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 *
 * -=S=- (sculpt, 12-21, UX rule 14; the user: "use your finger and touch, or your pencil or your
 * mouse or whatever, and click, tap, and drag to make it wider ... start the size that it is now
 * ... the same way you do the drawer") The panes' column has ONE width, dragged at its leading
 * edge (toward the viewport).
 *
 * - The edge's touch zone is 44 pt wide along the whole column (Apple's minimum, the user's rule
 *   of 12-20), straddling the edge: half over the viewport, half over the cards.
 * - -=S=- (editors, 12-24, rule 39) It listens on Blender's window and on the native container, a
 *   window of its own that holds EVERY pane. Until then it listened on Touch's view there, and the Outliner
 *   and Properties stand beside that view: over them the zone's inner half took nothing (measured:
 *   no drag begun 4 to 21 pt in moved the edge, by finger, Pencil or mouse), and a pointer lit
 *   the edge only from the viewport's side.
 * - It works as the drawer's top edge does (`sharit_touch_layout.mm`, #sk_buildDrawerHandle):
 *   recognizers on Blender's window and on Touch's views that begin only for a mostly sideways
 *   drag that went down in the zone, so a tap there stays Blender's or the card's; Blender's own
 *   one-finger drags wait for it. A finger, the Pencil, a mouse or a trackpad alike.
 * - Nothing is drawn at rest (rule 31); touched, dragged or under a pointer, the tool column's own
 *   light shows along the edge (#SHEdgeGlow). A pointer over the zone takes a left-right resize
 *   shape.
 * - The width goes to the frame (#frame_set_dock_width, editors'), which keeps it between 280 pt
 *   and as wide as leaves the viewport 400 pt, lays the panes out again, and keeps it as the
 *   panes are kept. A double tap in the zone puts the default back.
 */

#import <UIKit/UIKit.h>

#include <algorithm>
#include <cmath>

#include "ED_sharit_frame.hh"

#include "sharit_dock_edge.hh"
#include "sharit_dock_heights.hh"
#include "sharit_internal.hh"

using namespace blender::ed::sharit;

/** The zone's width (44 pt) and the grabber's thickness at rest and lit. */
static const CGFloat k_zone = 2.0 * dock_edge_reach;
static const CGFloat k_line = 2.0; /* (Drawn clear: rule 31; VoiceOver's element.) */
/** What the viewport keeps beside the tool column at the widest (rule 14). */
static const CGFloat k_viewport_least = 400.0;

static __weak SHDockWidthEdge *g_edge = nil;

@implementation SHDockWidthEdge {
  __weak UIView *_view;
  __weak UIView *_blender;
  /** (interface, 12-23) What the pointer's shape is added to (Blender's window), and it. */
  __weak UIView *_pointer_on;
  UIPointerInteraction *_pointer;
  UIView *_line;
  SHEdgeGlow *_glow;
  UIPanGestureRecognizer *_pan;
  UIPanGestureRecognizer *_pan_over;
  UITapGestureRecognizer *_double;
  UITapGestureRecognizer *_double_over;
  UILongPressGestureRecognizer *_touch;
  UIHoverGestureRecognizer *_hover;
  /** -=S=- (editors, 12-24, rule 39) The same over the panes, in the native container's window. */
  UILongPressGestureRecognizer *_touch_over;
  UIHoverGestureRecognizer *_hover_over;
  UIPointerInteraction *_pointer_over;
  __weak UIView *_over;
  /** The column now, in `_view`'s points: its leading edge and its top and bottom (null: no pane
   * is open). */
  CGRect _column;
  CGFloat _start_width;
  /** Where the drag's touch went down (the pan is recognized some 10 pt on: the edge follows the
   * finger from its touch-down, not from there). */
  CGFloat _down_x;
  /** -=S=- (interface, 12-24, rule 39) What a mouse's holds wait for. */
  SHDockHoldGuard *_guard, *_guard_over;
  /** The view it went down on, and whether a guard has the touch. */
  __weak UIView *_down_on;
  bool _down_guarded;
  /** The column's right edge when the drag began (it doesn't move with the width; the column's
   * rectangle, read again at each refresh, can be mid-layout during a drag). */
  CGFloat _start_right;
  /** Refreshes that read no whole column while a pane was open (development). */
  int _flickers;
  /** The last width asked, the down x and the pan's last x (development). */
  float _asked;
  CGFloat _last_x;
  BOOL _lit_touch, _lit_hover, _lit_touch_over, _lit_hover_over, _dragging;
}

- (instancetype)initWithView:(UIView *)view blenderWindow:(UIView *)blender
{
  self = [super init];
  if (self) {
    _view = view;
    _blender = blender;
    _column = CGRectNull;
    _line = [[UIView alloc] initWithFrame:CGRectZero];
    _line.backgroundColor = UIColor.clearColor; /* -=S=- (12-23, rule 31) No grab line. */
    _glow = [[SHEdgeGlow alloc] initWithFrame:CGRectZero];
    _glow.strong = YES; /* -=S=- (editors, 12-24, rule 39) */
    [view addSubview:_glow];
    _line.userInteractionEnabled = NO;
    _line.hidden = YES;
    _line.isAccessibilityElement = YES;
    _line.accessibilityLabel = @"Panes divider";
    _line.accessibilityHint = @"Drag sideways to make the panes wider or narrower; double tap "
                              @"for the default width";
    _line.accessibilityIdentifier = @"dock.width_edge";
    [view addSubview:_line];
    UIView *on = blender ?: view;
    _pan = [[UIPanGestureRecognizer alloc] initWithTarget:self action:@selector(sk_pan:)];
    _pan.delegate = self;
    _pan.name = @"sharit.takes_drag"; /* (12-23, rule 27b: before a mouse's press is Blender's.) */
    [on addGestureRecognizer:_pan];
    _guard = [SHDockHoldGuard guardOn:on delegate:self];
    _double = [[UITapGestureRecognizer alloc] initWithTarget:self action:@selector(sk_double:)];
    _double.numberOfTapsRequired = 2;
    _double.cancelsTouchesInView = NO;
    _double.delaysTouchesEnded = NO;
    _double.delegate = self;
    [on addGestureRecognizer:_double];
    if (blender) {
      /* The zone's half over the cards: their views take the touch in the native window. */
      /* -=S=- (editors, 12-24, rule 39) (Was `view`.) */
      UIView *over = native_container() ?: view;
      _over = over;
      _pan_over = [[UIPanGestureRecognizer alloc] initWithTarget:self action:@selector(sk_pan:)];
      _pan_over.maximumNumberOfTouches = 1;
      _pan_over.delegate = self;
      _pan_over.name = @"sharit.takes_drag";
      [over addGestureRecognizer:_pan_over];
      _guard_over = [SHDockHoldGuard guardOn:over delegate:self];
      _double_over = [[UITapGestureRecognizer alloc] initWithTarget:self
                                                             action:@selector(sk_double:)];
      _double_over.numberOfTapsRequired = 2;
      _double_over.cancelsTouchesInView = NO;
      _double_over.delaysTouchesEnded = NO;
      _double_over.delegate = self;
      [over addGestureRecognizer:_double_over];
      _touch_over = [self sk_touchOn:over];
      _hover_over = [[UIHoverGestureRecognizer alloc] initWithTarget:self
                                                              action:@selector(sk_hover:)];
      _hover_over.delegate = self;
      [over addGestureRecognizer:_hover_over];
      _pointer_over = [[UIPointerInteraction alloc] initWithDelegate:self];
      [over addInteraction:_pointer_over];
    }
    _touch = [self sk_touchOn:on];
    _hover = [[UIHoverGestureRecognizer alloc] initWithTarget:self action:@selector(sk_hover:)];
    _hover.delegate = self;
    [on addGestureRecognizer:_hover];
    _pointer = [[UIPointerInteraction alloc] initWithDelegate:self];
    [on addInteraction:_pointer];
    _pointer_on = on;
    g_edge = self;
  }
  return self;
}

/** A watch of the resting finger, for the light. */
- (UILongPressGestureRecognizer *)sk_touchOn:(UIView *)on
{
  UILongPressGestureRecognizer *touch = [[UILongPressGestureRecognizer alloc]
      initWithTarget:self
              action:@selector(sk_touch:)];
  touch.minimumPressDuration = 0.0;
  touch.allowableMovement = CGFLOAT_MAX;
  touch.cancelsTouchesInView = NO;
  touch.delaysTouchesBegan = NO;
  touch.delaysTouchesEnded = NO;
  touch.delegate = self;
  [on addGestureRecognizer:touch];
  return touch;
}

/** -=S=- (interface, 12-23) What the edge added to Blender's window goes with it. Touch's layout
 * goes when the style turns to Desktop; the window stays. A pointer interaction left on it has
 * no delegate, UIKit then previews the interaction's own view for a default style, and a window
 * has no superview: "The preview target must have a valid container", which ends the app at the
 * mouse's next move. */
- (void)dealloc
{
  UIView *on = _pointer_on;
  [on removeInteraction:_pointer];
  for (UIGestureRecognizer *g in @[ _pan, _double, _touch, _hover, _guard ]) {
    [on removeGestureRecognizer:g];
  }
  /* -=S=- (editors, 12-24, rule 39) The native container stays too. */
  if (_pointer_over) {
    [_pointer_over.view removeInteraction:_pointer_over];
    for (UIGestureRecognizer *g in
         @[ _pan_over, _double_over, _touch_over, _hover_over, _guard_over ]) {
      [g.view removeGestureRecognizer:g];
    }
  }
}

/** The column's open panes, joined, in `_view`'s points (null: none open). */
- (CGRect)sk_columnNow
{
  UIView *view = _view;
  CGRect all = CGRectNull;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    DockSlot slot;
    if (frame_dock_pane_open(DockPane(i)) && frame_dock_pane_slot(DockPane(i), &slot) &&
        slot.width > 0 && slot.height > 0)
    {
      all = CGRectUnion(all, CGRectMake(slot.x, slot.y, slot.width, slot.height));
    }
  }
  if (CGRectIsNull(all) || view.window == nil) {
    return CGRectNull;
  }
  return [view convertRect:all fromView:nil];
}

- (CGRect)sk_zone
{
  if (CGRectIsNull(_column)) {
    return CGRectNull;
  }
  return CGRectMake(CGRectGetMinX(_column) - k_zone / 2.0, CGRectGetMinY(_column), k_zone,
                    _column.size.height);
}

- (void)refresh
{
  /* A refresh can come while the frame lays the panes out again (a pane's slot not placed yet):
   * while any pane is open, the last column read stays the edge until a whole one is read. */
  bool any_open = false;
  for (int i = 0; i < DOCK_PANE_NUM; i++) {
    any_open |= frame_dock_pane_open(DockPane(i));
  }
  const CGRect now = [self sk_columnNow];
  if (!any_open) {
    _column = CGRectNull;
  }
  else if (!CGRectIsNull(now) && now.size.width >= 100.0) {
    _column = now;
  }
  else {
    _flickers++;
  }
  _line.hidden = CGRectIsNull(_column);
  [self sk_light];
}

- (BOOL)sk_isLit
{
  return _lit_touch || _lit_hover || _lit_touch_over || _lit_hover_over || _dragging;
}

- (void)sk_light
{
  const BOOL lit = [self sk_isLit];
  if (_line.hidden) {
    _glow.lit = NO;
    return;
  }
  /* In the gap left of the cards (rule 16: no card's corner covered), as tall as the column less
   * the cards' rounded corners. */
  const CGFloat x = CGRectGetMinX(_column) - 4.0;
  _line.frame = CGRectMake(round(x - k_line / 2.0), CGRectGetMinY(_column) + 16.0, k_line,
                           MAX(0.0, _column.size.height - 32.0));
  [_glow setRim:_column side:CGRectMinXEdge];
  _glow.lit = lit;
}

- (void)sk_pan:(UIPanGestureRecognizer *)pan
{
  UIView *view = _view;
  if (pan.state == UIGestureRecognizerStateBegan) {
    _start_width = CGFloat(frame_dock_width());
    _start_right = CGRectIsNull(_column) ? 0.0 : CGRectGetMaxX(_column);
    _dragging = YES;
    [self sk_light];
    return;
  }
  const bool done = pan.state != UIGestureRecognizerStateChanged;
  if (pan.state == UIGestureRecognizerStateChanged || pan.state == UIGestureRecognizerStateEnded)
  {
    /* The edge follows the finger: leftward makes the column wider. */
    float wanted = float(_start_width - ([pan locationInView:view].x - _down_x));
    /* Never wider than leaves the viewport its 400 pt beside the tool column (the frame clamps
     * too; this holds the rule whatever the frame was last told of the chrome). */
    if (_viewportLeft && _start_right > 0.0) {
      const CGFloat widest = _start_right - (_viewportLeft() + k_viewport_least);
      if (widest > 0.0) {
        wanted = std::min(wanted, float(widest));
      }
    }
    _asked = wanted;
    _last_x = [pan locationInView:view].x;
    enqueue_edit(&g_edge, [wanted](blender::bContext *) { frame_set_dock_width(wanted); });
  }
  if (done) {
    _dragging = NO;
    [self sk_light];
  }
}

- (void)sk_double:(UITapGestureRecognizer *)tap
{
  if (tap.state == UIGestureRecognizerStateRecognized) {
    enqueue_edit(nullptr,
                 [](blender::bContext *) { frame_set_dock_width(frame_dock_default_width()); });
  }
}

- (void)sk_touch:(UILongPressGestureRecognizer *)touch
{
  BOOL &lit = touch == _touch_over ? _lit_touch_over : _lit_touch;
  lit = (touch.state == UIGestureRecognizerStateBegan ||
         touch.state == UIGestureRecognizerStateChanged) &&
        CGRectContainsPoint([self sk_zone], [touch locationInView:_view]);
  [self sk_light];
}

- (void)sk_hover:(UIHoverGestureRecognizer *)hover
{
  UIView *on = hover.view;
  BOOL &lit = hover == _hover_over ? _lit_hover_over : _lit_hover;
  lit = (hover.state == UIGestureRecognizerStateBegan ||
         hover.state == UIGestureRecognizerStateChanged) &&
        [self sk_takes:[hover locationInView:_view]
                   hit:[on hitTest:[hover locationInView:on] withEvent:nil]];
  [self sk_light];
}

/* -------------------------------------------------------------------- */
/** \name Which touches are the edge's
 * \{ */

/** The zone holds `at` (the view's points), and no popover over it has the view there, `hit`. */
- (BOOL)sk_takes:(CGPoint)at hit:(UIView *)hit
{
  return CGRectContainsPoint([self sk_zone], at) && !dock_in_popup(hit);
}

- (BOOL)sk_isMine:(UIGestureRecognizer *)g
{
  if (g == _touch_over || g == _hover_over ||
      [g.delegate isKindOfClass:SHDockHeightHandles.class])
  {
    return YES; /* (The height handles': where the two cross, the drag's direction says whose.) */
  }
  return g == _pan || g == _pan_over || g == _double || g == _double_over || g == _touch ||
         g == _hover || g == _guard || g == _guard_over;
}

/** -=S=- (sculpt, 12-24, A65) Blender's hold asks (`GHOST_WindowIOS.mm`): the touch of `drag` went
 * down on the bare strip between the viewport and the panes, not only within the edge's reach. */
- (BOOL)sk_isOnOwnGap:(UIGestureRecognizer *)drag
{
  const CGFloat own = 8.0;
  const CGFloat before = CGRectGetMinX(_column) - _down_x;
  return (drag == _pan || drag == _pan_over) && drag.numberOfTouches == 1 && before >= 0.0 &&
         before <= own;
}

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture shouldReceiveTouch:(UITouch *)touch
{
  if (gesture == _touch || gesture == _hover || gesture == _hover_over) {
    return YES;
  }
  const bool drag = gesture == _pan || gesture == _pan_over;
  if (drag && (_dragging || dock_is_writing(touch))) {
    return NO; /* -=S=- (interface, 12-24, rule 39) A second finger; a field's own drag. */
  }
  /* Where the touch went down decides (as the drawer's: a drag is recognized some 10 pt on). */
  const CGPoint at = [touch locationInView:_view];
  const bool in_zone = [self sk_takes:at hit:touch.view];
  const bool guarded = in_zone && touch.type == UITouchTypeIndirectPointer;
  if (gesture == _guard || gesture == _guard_over) {
    return guarded; /* (A mouse picks a row up at once, without a rest.) */
  }
  if (gesture == _double_over &&
      dock_what_is_under(touch.view, _over) != DockUnder::Bare)
  {
    return NO; /* (Two taps on a row's arrow or a button are its own.) */
  }
  /* (interface, 12-24: the first finger's alone.) */
  if (in_zone && drag && _pan.numberOfTouches + _pan_over.numberOfTouches == 0) {
    _down_on = touch.view;
    _down_guarded = guarded;
    _down_x = at.x;
  }
  return in_zone;
}

- (BOOL)gestureRecognizerShouldBegin:(UIGestureRecognizer *)gesture
{
  if (gesture == _touch || gesture == _touch_over) {
    return CGRectContainsPoint([self sk_zone], [gesture locationInView:_view]);
  }
  if (gesture == _hover || gesture == _hover_over) {
    return YES;
  }
  if (CGRectIsNull(_column)) {
    return NO;
  }
  if (gesture == _pan || gesture == _pan_over) {
    const CGPoint v = [(UIPanGestureRecognizer *)gesture velocityInView:_view];
    return fabs(v.x) > fabs(v.y) && (_down_guarded || !dock_hold_fired(_down_on));
  }
  return YES;
}

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)other
{
  /* The lights and the double tap watch alongside everything; the drags are the edge's own. */
  return gesture == _touch || gesture == _hover || gesture == _double ||
         gesture == _double_over || gesture == _touch_over || gesture == _hover_over;
}

/** Blender's one-finger drags wait for the edge's drag (as for the drawer's divider): a drag
 * starting in the zone is the edge's.
 * -=S=- (interface, 12-24, rule 39) A finger's hold does not wait (#SHDockHeightHandles says why);
 * a mouse's does (#SHDockHoldGuard), and Blender's press of no duration. */
- (BOOL)gestureRecognizer:(UIGestureRecognizer *)gesture
    shouldBeRequiredToFailByGestureRecognizer:(UIGestureRecognizer *)other
{
  if (gesture == _guard || gesture == _guard_over) {
    return [SHDockHoldGuard holdsBack:other] && ![self sk_isMine:other];
  }
  if (gesture != _pan && gesture != _pan_over) {
    return NO;
  }
  if ([self sk_isMine:other]) {
    return NO;
  }
  if ([other isKindOfClass:UILongPressGestureRecognizer.class]) {
    UILongPressGestureRecognizer *press = (UILongPressGestureRecognizer *)other;
    return gesture == _pan && press.numberOfTouchesRequired == 1 &&
           press.minimumPressDuration <= 0.0;
  }
  if (dock_is_text_fields(other)) {
    return YES;
  }
  if ([other isKindOfClass:UIPanGestureRecognizer.class]) {
    /* -=S=- (editors, 12-24, rule 39) A pane's scroll too: a drag along the edge stays its. */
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
  const CGRect zone = [self sk_zone];
  if (CGRectIsNull(zone)) {
    return nil;
  }
  UIView *on = interaction.view;
  const CGRect in_on = [on convertRect:zone fromView:_view];
  if (![self sk_takes:[_view convertPoint:request.location fromView:on]
                  hit:[on hitTest:request.location withEvent:nil]])
  {
    return nil;
  }
  return [UIPointerRegion regionWithRect:in_on identifier:@"dock.width_edge"];
}

- (UIPointerStyle *)pointerInteraction:(UIPointerInteraction *)interaction
                        styleForRegion:(UIPointerRegion *)region
{
  /* A left-right arrow, the shape of a sideways resize. */
  UIBezierPath *p = [UIBezierPath bezierPath];
  [p moveToPoint:CGPointMake(0, 6)];
  [p addLineToPoint:CGPointMake(6, 0)];
  [p addLineToPoint:CGPointMake(6, 4)];
  [p addLineToPoint:CGPointMake(16, 4)];
  [p addLineToPoint:CGPointMake(16, 0)];
  [p addLineToPoint:CGPointMake(22, 6)];
  [p addLineToPoint:CGPointMake(16, 12)];
  [p addLineToPoint:CGPointMake(16, 8)];
  [p addLineToPoint:CGPointMake(6, 8)];
  [p addLineToPoint:CGPointMake(6, 12)];
  [p closePath];
  [p applyTransform:CGAffineTransformMakeTranslation(-11, -6)];
  return [UIPointerStyle styleWithShape:[UIPointerShape shapeWithPath:p] constrainedAxes:0];
}

/** \} */

/** Development: see #dock_edge_bench_hover. */
- (BOOL)benchHoverAt:(CGPoint)at hit:(UIView *)hit chain:(NSArray<UIView *> *)chain
{
  const BOOL takes = [self sk_takes:at hit:hit];
  _lit_hover = takes && [chain containsObject:_hover.view];
  _lit_hover_over = takes && _hover_over && [chain containsObject:_hover_over.view];
  [self sk_light];
  return [self sk_isLit];
}

- (NSString *)benchState
{
  const bool shown = !_line.hidden && !CGRectIsNull(_column);
  return [NSString stringWithFormat:@"shown=%d x=%.1f top=%.1f bottom=%.1f width=%.1f "
                                    @"default=%.1f line=%.1f lit=%d vleft=%.1f flickers=%d asked=%.1f down=%.1f last=%.1f "
                                    @"drawn=%.2f glow=%.2f",
                                    int(shown),
                                    shown ? CGRectGetMinX(_column) : 0.0,
                                    shown ? CGRectGetMinY(_column) : 0.0,
                                    shown ? CGRectGetMaxY(_column) : 0.0,
                                    frame_dock_width(),
                                    frame_dock_default_width(),
                                    shown ? CGRectGetMidX(_line.frame) : 0.0,
                                    int([self sk_isLit]),
                                    _viewportLeft ? _viewportLeft() : -1.0,
                                    _flickers, _asked, _down_x, _last_x,
                                    CGColorGetAlpha(_line.backgroundColor.CGColor),
                                    _glow.hidden ? 0.0 : _glow.alpha];
}

@end

bool blender::ed::sharit::dock_edge_bench_hover(CGPoint at,
                                                UIView *hit,
                                                NSArray<UIView *> *chain)
{
  SHDockWidthEdge *edge = g_edge;
  return edge && [edge benchHoverAt:at hit:hit chain:chain];
}

NSString *blender::ed::sharit::dock_edge_bench_state()
{
  SHDockWidthEdge *edge = g_edge;
  return edge ? [edge benchState] : @"";
}
