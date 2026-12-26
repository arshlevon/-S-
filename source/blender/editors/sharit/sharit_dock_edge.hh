/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 * -=S=- (sculpt, 12-21, UX rule 14) The panes' column dragged wider and narrower at its leading
 * edge.
 */

#pragma once

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

/**
 * -=S=- (sculpt, 12-23, UX rule 31) The light of a handle between two areas (the dock's width edge,
 * the drawer's divider, the handle between two panes), in place of a grab line (the user: "Can we
 * get rid of that? ... some sort of light effect ... like we do for the toolbar on the left, when we
 * scroll"). Nothing at rest; lit, the tool column's own light (#SHToolScrollGlow: its image, colour,
 * strength and times) spills from behind the area's edge along its length. Takes no touches.
 */
@interface SHEdgeGlow : UIView
/** The area `rim` (this view's superview's points) whose `side` is the handle: the light shows
 * outside that side only. */
- (void)setRim:(CGRect)rim side:(CGRectEdge)side;
@property(nonatomic) BOOL lit;
/** -=S=- (editors, 12-24, rule 39) About twice the light's usual strength (the dock's
 * width edge: over the viewport it was barely seen). Set once, before #setRim:side:. */
@property(nonatomic) BOOL strong;
/** Glass beside the area's edge that the light is cut away over (a sibling view), or nil. */
@property(nonatomic, weak, nullable) UIView *cutOver;
@end

/** The edge of the dock's column toward the viewport: a drag there (finger, Pencil, mouse,
 * trackpad) sets the column's one width (#frame_set_dock_width), a double tap puts the default
 * back. Its grabber is the drawer's divider, upright, in the gap beside the cards. */
@interface SHDockWidthEdge : NSObject <UIGestureRecognizerDelegate, UIPointerInteractionDelegate>
/** `view`: Touch's view of native controls; `blender`: Blender's window (or nil). */
- (instancetype)initWithView:(UIView *)view blenderWindow:(nullable UIView *)blender;
/** The viewport's left edge beside the column, in the view's points (the tool column's right):
 * a drag never asks the column wider than leaves 400 pt from there (rule 14; the frame clamps
 * too, #frame_set_dock_width). Nil: only the frame's clamp. */
@property(nonatomic, copy, nullable) CGFloat (^viewportLeft)(void);
/** The edge's light (UX rule 31). */
@property(nonatomic, readonly, nonnull) SHEdgeGlow *glow;
/** Follows the column (at each refresh of the dock): hidden while no pane is open. */
- (void)refresh;
/** Development: `shown=<0|1> x=<edge> top=<pt> bottom=<pt> width=<pt> lit=<0|1>`. */
- (NSString *)benchState;
@end

/** -=S=- (interface, 12-24, rule 39) What the holds under a resize handle wait for, in the few
 * places where they still have to: it never begins, and fails when its touches end. Which touches
 * it takes is its delegate's to say (`shouldReceiveTouch`); where it takes none, no hold waits. */
@interface SHDockHoldGuard : UIGestureRecognizer
/** A guard on `view`, asking `delegate`. */
+ (instancetype)guardOn:(UIView *)view delegate:(id<UIGestureRecognizerDelegate>)delegate;
/** Whether `other` is a one-finger hold: what waits for a guard. */
+ (BOOL)holdsBack:(UIGestureRecognizer *)other;
@end

namespace blender::ed::sharit {
/** -=S=- (editors, 12-24, rule 39) How far to either side of its middle an edge or handle of the
 * dock takes a drag and lights up: 44 pt across. */
constexpr CGFloat dock_edge_reach = 22.0;
/** What a touch on `hit` (in `root`) is on. */
enum class DockUnder { Bare, Scroll, Control };
DockUnder dock_what_is_under(UIView *hit, UIView *root);
/** Whether `hit` is in a popover, a menu or the puck, which may stand over the dock. */
bool dock_in_popup(UIView *hit);
/** Whether `g` is a text field's own recognizer (its tap that starts typing): it waits for a
 * resize drag to fail, or the first drag begun on a field at an edge starts typing instead. */
bool dock_is_text_fields(UIGestureRecognizer *g);
/** -=S=- (interface, 12-24, rule 39) Whether a touch that lands on `touch.view` is a text field's
 * alone: the field is being edited (the drag moves the caret or selects), or the Pencil may write
 * in it by hand (Scribble, which starts in a field not edited yet). */
bool dock_is_writing(UITouch *touch);
/** -=S=- (interface, 12-24, rule 39) Whether a hold has fired on `hit` or a view around it, for the
 * finger still down: the drag that follows is that hold's (a row or an asset picked up, number
 * fields marked), never a resize. Not to be asked where a guard has the touch: a hold held back
 * says it has begun as well. */
bool dock_hold_fired(UIView *hit);
/** Development: the dock edge's state (#SHDockWidthEdge.benchState), or "" with no layout. */
NSString *dock_edge_bench_state();
/** Development: as `SHARIT_benchDockHover` (`sharit_dock_heights.mm`), the width edge's part. */
bool dock_edge_bench_hover(CGPoint at, UIView *hit, NSArray<UIView *> *chain);
/** Development: why the drawer's divider is lit (`sharit_touch_layout.mm`). */
NSString *drawer_lit_bench_state();
}  // namespace blender::ed::sharit
#endif
