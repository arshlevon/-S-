/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 * -=S=- (interface, 12-24, UX rule 28) The handles between the dock's open panes: a drag up or down
 * gives one pane more height and its neighbor less.
 */

#pragma once

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

/** One object for all the gaps (three panes: two handles), beside #SHDockWidthEdge. */
@interface SHDockHeightHandles
    : NSObject <UIGestureRecognizerDelegate, UIPointerInteractionDelegate>
/** `view`: Touch's view of native controls; `blender`: Blender's window (or nil). */
- (nonnull instancetype)initWithView:(nonnull UIView *)view
                       blenderWindow:(nullable UIView *)blender;
/** Follows the panes (at each refresh of the dock): none while under two are open. */
- (void)refresh;
@end
#endif
