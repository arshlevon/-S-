/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 *
 * Blender's rich tooltips (`tooltip.cc`) for trackpad and Pencil hover, where
 * `UIToolTipInteraction` (plain text only) is not enough: a title, the description, the Python
 * path in a mono font, the shortcut, an optional image (image and brush previews). Shown as a
 * small glass overlay below (or above) the hovered view after Blender's delay, hidden when the
 * pointer leaves or any touch begins. It never takes touches and never closes a popover.
 *
 * A finger has no hover: the same text becomes the header of the long-press context menu
 * (#menuWithContent:children:).
 */

#pragma once

#import <UIKit/UIKit.h>

NS_ASSUME_NONNULL_BEGIN

@interface SKTooltipContent : NSObject

+ (instancetype)contentWithTitle:(NSString *)title description:(nullable NSString *)text;

/** "Location", "Add Cube". */
@property(nonatomic, copy) NSString *title;
/** The property or operator description. */
@property(nonatomic, nullable, copy) NSString *text;
/** Extra lines Blender adds (enum item description, "Disabled: …" reasons, units). */
@property(nonatomic, nullable, copy) NSArray<NSString *> *notes;
/** "bpy.context.object.location" or "bpy.ops.mesh.primitive_cube_add()". */
@property(nonatomic, nullable, copy) NSString *pythonPath;
/** "G", "Shift A"; shown only with a hardware keyboard. */
@property(nonatomic, nullable, copy) NSString *shortcut;
/** Preview image (images, brushes, materials). */
@property(nonatomic, nullable, strong) UIImage *image;
/** -=S=- (editors, 12-23) A title alone, the label no wider than it (an icon's name). */
@property(nonatomic) BOOL fitsTitle;
/** Shown in red ("Disabled: object is linked"). */
@property(nonatomic, nullable, copy) NSString *disabledReason;

@end

typedef SKTooltipContent *_Nullable (^SKTooltipProvider)(void);

@interface SKTooltip : NSObject

/** Hover support for `view`: the provider is asked each time the pointer rests on it. Turns
 * off any plain `UIToolTipInteraction` on the view so only one tooltip shows. */
+ (void)attachToView:(UIView *)view provider:(SKTooltipProvider)provider;
+ (void)detachFromView:(UIView *)view;

/** Shows `content` for `view` now (below it, or above when there is no room). */
+ (void)showContent:(SKTooltipContent *)content forView:(UIView *)view;
+ (void)hideAnimated:(BOOL)animated;

/** -=S=- (editors, 12-23, 1.06 M8) A mouse's or trackpad's pointer resting on a control of
 * `window` that has a `tooltip` (`SKControl`) shows it: its name, and the text below. One watcher
 * a window, made at the first call (each control asks as it comes into a window). Never for the
 * Pencil's hover or a finger; gone at a press, a scroll or a move off the control. */
+ (void)watchWindow:(UIWindow *)window;
/** Whether resting shows tooltips (Blender's Preferences > Interface > User Tooltips). YES by
 * default; NO also hides the one that shows. */
@property(class, nonatomic) BOOL enabled;
/** What the watcher does with the pointer at `point` of `window`, the bench's way in too (it can't
 * make UIKit's hover): `type` the touch's type, `height` the hover's `zOffset` (above 0: a Pencil
 * over the screen). */
+ (void)pointerAt:(CGPoint)point
         inWindow:(UIWindow *)window
             type:(UITouchType)type
           height:(CGFloat)height;
/** The pointer pressed, scrolled or left: no tooltip, and none until it moves again. */
+ (void)pointerGone;
/** Development: the shown tooltip's lines ("" for none). */
+ (NSString *)shownTextForCheck;

/** Seconds of rest before a tooltip shows (Blender's default 0.5). */
@property(class, nonatomic) NSTimeInterval delay;

/** The context-menu header text from the same content: title, then description and Python
 * path. */
+ (NSString *)headerTextForContent:(SKTooltipContent *)content;

/** A long-press menu whose header is the tooltip (for #SKControl's context menus). */
+ (UIMenu *)menuWithContent:(SKTooltipContent *)content
                   children:(NSArray<UIMenuElement *> *)children;

@end

NS_ASSUME_NONNULL_END
