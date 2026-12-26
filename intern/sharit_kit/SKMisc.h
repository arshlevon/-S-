/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 *
 * Part A, small pieces: separators (`Sepr`, `SeprLine`, `SeprSpacer`), the list resize grip
 * (`Grip`), progress bars and rings (`Progress`), a scroll view that lets a scroll start on a
 * control, and the field drawing helpers the other Part A controls share.
 */

#pragma once

#import <UIKit/UIKit.h>

#import "SKControl.h"

NS_ASSUME_NONNULL_BEGIN

/* -------------------------------------------------------------------- */
/** \name Shared helpers
 * \{ */

/** A content-layer field shape: rounded rect with `corners` rounded by
 * #SKTheme.fieldCornerRadius (all corners for a lone field, outer ones in a grouped stack). */
UIBezierPath *SKFieldPath(CGRect rect, UIRectCorner corners);

/** Fills a field shape and adds the 1 pt light border under Increase Contrast. Call inside
 * `drawRect:`. */
void SKDrawFieldBackground(CGRect rect, UIRectCorner corners, UIColor *fill);

/** White or black, whichever reads better on `background` (state tints are bright yellow,
 * green, teal and dark purple). */
UIColor *SKTextColorOnColor(UIColor *background);

/** The puck's keys and the hardware keyboard's modifiers for a gesture in progress. */
SKModifierFlags SKModifiersForGesture(UIGestureRecognizer *_Nullable gesture);

/** Closes any context menu a control's long press opened (used when a hold turns into a
 * drag-toggle or multi-edit drag). */
void SKDismissContextMenus(UIView *view);

/** \} */

/* -------------------------------------------------------------------- */
/** \name Scroll view
 * \{ */

/** Kit controls that must keep a touch once it started on them (grips, the colour wheel and
 * value bar) implement this. */
@protocol SKTouchClaiming <NSObject>
- (BOOL)sk_claimsTouchesFromScrollView;
@optional
/** -=S=- (12-09) Whether a touch that began at `point` (in the view's own space) is the view's:
 * the scroll view then does not scroll for it at all, even for a drag that moves at once. Without
 * this, every touch on the view is. */
- (BOOL)sk_claimsTouchAtPoint:(CGPoint)point;
@end

/**
 * Use for any scroll view that holds kit controls. Like `UITableView` it lets a vertical scroll
 * start on a control (a plain `UIScrollView` refuses once a `UIControl` has the touch), except on
 * controls that claim the touch (#SKTouchClaiming). Number fields, segmented controls and
 * toggles decide their own horizontal and hold gestures before the scroll starts.
 */
@interface SKScrollView : UIScrollView
@end

/**
 * -=S=- (sculpt, 12-24, the user's rules 35 to 35c) How a scroll view says that it goes on: no
 * scroll indicator, but a faint light along each edge with something hidden beyond it, stronger
 * the more is hidden, none when nothing is. #SKScrollView does this for itself; any other scroll
 * view, table, collection or text view gets it with `[SKScrollCue attachTo:view]`
 * (`tools/sharit/checks/check_scroll_indicators.py` names one that does not turn its indicators
 * off). It only reads the scroll position; #SKScrollLight draws.
 */
@interface SKScrollCue : NSObject
/** Turns both indicators off and shows the light from now on, following the view. */
+ (void)attachTo:(UIScrollView *)scroll;
/** What is hidden beyond each edge now, in points (0: nothing). */
+ (UIEdgeInsets)hiddenBeyond:(UIScrollView *)scroll;
/** The light's opacity at each edge now, 0 to 1 (zero without a light). */
+ (UIEdgeInsets)lightOf:(UIScrollView *)scroll;
/** The scroll moved or changed size (#SKScrollView's own layout). */
+ (void)update:(UIScrollView *)scroll;
@end

/** The light's look, and nothing else: a trial (the user, 12-24), so it can be changed for
 * another in this one place. */
@interface SKScrollLight : NSObject
/** Opacity for `hidden` points beyond an edge of a view `length` long that way: 0 at 0, rising
 * to its full, still faint, strength at a view's length or more. */
+ (CGFloat)strengthForHidden:(CGFloat)hidden length:(CGFloat)length;
/** How far the light reaches in from the edge of a view `length` long that way, in points. */
+ (CGFloat)depthForLength:(CGFloat)length;
/** The falloff: (part of the depth, part of the strength), from the edge inwards. */
+ (NSArray<NSArray<NSNumber *> *> *)falloff;
/** #SKTheme.scrollLight. */
+ (UIColor *)color;
@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name Separators: `Sepr`, `SeprLine`, `SeprSpacer`
 * \{ */

typedef NS_ENUM(NSInteger, SKSeparatorKind) {
  /** `Sepr`: an empty gap, #SKTheme padding wide (or `length` when set). */
  SKSeparatorKindSpace = 0,
  /** `SeprLine`: a hairline (menus and panels). */
  SKSeparatorKindLine = 1,
  /** `SeprSpacer`: a flexible gap that takes the free space in a header row. */
  SKSeparatorKindFlexible = 2,
};

@interface SKSeparator : UIView

+ (instancetype)separatorWithKind:(SKSeparatorKind)kind axis:(UILayoutConstraintAxis)axis;

@property(nonatomic) SKSeparatorKind kind;
/** The axis of the row or column the separator sits in: a line in a horizontal row is
 * vertical. */
@property(nonatomic) UILayoutConstraintAxis axis;
/** Gap length for #SKSeparatorKindSpace in points at scale 1 (0 = the density's padding). */
@property(nonatomic) CGFloat length;

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name Grip: UI list resize handle
 * \{ */

typedef NS_ENUM(NSInteger, SKGripStyle) {
  /** Under a UI list: a short bar, the whole width is the hit area. */
  SKGripStyleBar = 0,
  /** A text box's bottom-right corner: diagonal lines. */
  SKGripStyleCorner = 1,
};

/**
 * `Grip`: a drag handle with a 44 pt hit area. A vertical drag sends `ValueChanged` with
 * #delta (points since the last event) and #translation (since the drag began), between
 * `EditingDidBegin` and `EditingDidEnd`; pick-up and drop haptics. VoiceOver adjusts it by one
 * row height ("Resize list").
 */
@interface SKGrip : SKControl <SKTouchClaiming>

@property(nonatomic) SKGripStyle style;
@property(nonatomic, readonly) CGFloat delta;
@property(nonatomic, readonly) CGFloat translation;
@property(nonatomic, readonly, getter=isDragging) BOOL dragging;

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name Progress
 * \{ */

typedef NS_ENUM(NSInteger, SKProgressStyle) {
  SKProgressStyleBar = 0,
  /** Blender's status-bar ring. */
  SKProgressStyleRing = 1,
};

/** `Progress`: a bar or ring, determinate or indeterminate, with an optional label beside it. */
@interface SKProgressView : UIView

- (instancetype)initWithStyle:(SKProgressStyle)style;

@property(nonatomic) SKProgressStyle style;
/** 0–1. */
@property(nonatomic) double progress;
@property(nonatomic, getter=isIndeterminate) BOOL indeterminate;
/** "Rendering 12/64", shown after the bar or ring. */
@property(nonatomic, nullable, copy) NSString *label;
/** Defaults to the accent. */
@property(nonatomic, null_resettable, copy) UIColor *progressColor;

@end

/** \} */

NS_ASSUME_NONNULL_END
