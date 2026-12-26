/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 *
 * The base of every interactive kit control.
 *
 * - **Hit area**: at least 44 × 44 pt whatever the visible size (design language section 3).
 * - **Property state**: the Blender state tint (animated, keyed, driven, overridden, changed,
 *   red alert), inactive dimming, mixed value, search miss.
 * - **Long press**: the per-property context menu (Blender's right-click menu) via
 *   #contextMenuProvider; its title is the tooltip text, since there is no hover by finger.
 * - **Pointer**: a resting mouse or trackpad gets Blender's tooltip (#tooltip, `SKTooltip`); that
 *   and the Pencil's hover get a hover effect.
 * - **Traits**: re-layout when density, pinch scale, Dynamic Type, Bold Text or contrast change
 *   (#sk_traitsDidChange).
 * - **Events** (UIControl): `ValueChanged` while a value changes (also during a drag),
 *   `EditingDidBegin` and `EditingDidEnd` around a drag or a typed edit (Blender pushes undo at
 *   the end), #SKControlEventEditingCancelled when an edit is cancelled and the old value is
 *   back, `PrimaryActionTriggered` for push buttons.
 */

#pragma once

#import <UIKit/UIKit.h>

#import "SKHaptics.h"
#import "SKModifiers.h"
#import "SKTheme.h"

NS_ASSUME_NONNULL_BEGIN

/** -=S=- (usd, 12-24, A47) A pointer's effect over a control (#SKControl.sk_pointerEffect). */
typedef NS_ENUM(NSInteger, SKPointerEffect) {
  SKPointerEffectNone = 0,
  SKPointerEffectHighlight = 1,
  SKPointerEffectLift = 2,
  SKPointerEffectHover = 3,
  /** The text cursor: a tap starts typing. */
  SKPointerEffectBeam = 4,
};

/** Sent when an edit or drag was cancelled and the value restored. */
static const UIControlEvents SKControlEventEditingCancelled = (UIControlEvents)(1 << 24);

@class SKControl;
typedef UIMenu *_Nullable (^SKContextMenuProvider)(__kindof SKControl *control);

@interface SKControl : UIControl

@property(nonatomic) SKPropertyState propertyState;

/** Blender's tooltip text: the property or operator description. */
@property(nonatomic, nullable, copy) NSString *tooltip;

/** Long press (and secondary click) opens this menu. */
@property(nonatomic, nullable, copy) SKContextMenuProvider contextMenuProvider;

/** Extra hit area beyond the 44 pt minimum (default zero). */
@property(nonatomic) UIEdgeInsets extraHitInsets;

/** Where the last touch went down or moved, in the control's coordinates (for haptics). */
@property(nonatomic, readonly) CGPoint lastTouchLocation;

/** The state tint for the current #propertyState (nil when none), `_sel` variant while
 * highlighted or selected. */
@property(nonatomic, readonly, nullable) UIColor *stateTint;

/** Called on trait changes (density, pinch scale, type size, Bold Text, contrast) and when
 * #propertyState changes. Subclasses re-layout here; call super. */
- (void)sk_traitsDidChange NS_REQUIRES_SUPER;

/** Plays a haptic at #lastTouchLocation (or the center when there was no touch). */
- (void)sk_playHaptic:(SKHapticEvent)event;

/** Active modifier keys (puck and hardware keyboard) for an event. */
- (SKModifierFlags)sk_modifiersForEvent:(nullable UIEvent *)event;

/** Alpha for inactive / search-miss / disabled states. */
- (CGFloat)sk_contentAlpha;

/** (editors, 12-07: F5 "cut") How wide the control would be to show all of its content, for a
 * property row that decides whether its label goes above it (#SKPropertyRow): by default the
 * intrinsic width, 0 when it has none. */
- (CGFloat)sk_fittingWidth;

/** -=S=- (usd, 12-24, A47) What a pointer (a mouse's, a trackpad's) does over the control, by
 * Apple's "Pointing devices": Highlight for controls grouped in a glass bar, Lift for a glass
 * control standing alone or a small filled one, Hover (a tint, no growing) for large ones. None
 * where the pointer works on a surface (a slider's track, a curve) and over what does nothing.
 * Here: Highlight up to 48 pt, else Hover; the controls say their own. */
- (SKPointerEffect)sk_pointerEffect;
/** What the effect takes at `point`: the control itself, or one part of it (a segment). */
- (UIView *)sk_pointerPartAt:(CGPoint)point;
/** The drawn shape's rect in the part, and its corner radius: the bounds, a field's radius. */
- (CGRect)sk_pointerRectOf:(UIView *)part;
- (CGFloat)sk_pointerCornerRadiusOf:(UIView *)part;
/** Whether the control sits in a glass group (a bar, a section), not on its own. */
- (BOOL)sk_inGlassGroup;

@end

/** The style for `effect` on `view`, whose drawn shape is `rect` with `radius`. Nil for None, and
 * for a view in no window (UIKit raises on a preview of one). */
FOUNDATION_EXTERN UIPointerStyle *_Nullable SKPointerStyleFor(UIView *view,
                                                              SKPointerEffect effect,
                                                              CGRect rect,
                                                              CGFloat radius);
/** `effect` for a view of ours that is no SKControl. `radius` < 0: half its shorter side. */
FOUNDATION_EXTERN void SKAddPointerEffect(UIView *view, SKPointerEffect effect, CGFloat radius);

/** -=S=- (interface, 12-23) A UIButton for UIKit's own pointer effect
 * (`pointerInteractionEnabled`): no effect while the button is in no window, where UIKit's raises
 * (UITargetedPreview.m:47) and ends the app. Turning the property off then is not enough: UIKit
 * keeps the interaction. */
@interface SKPointerButton : UIButton
@end

NS_ASSUME_NONNULL_END
