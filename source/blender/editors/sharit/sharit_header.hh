/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * Described headers of editors other than the 3D view (`sharit_header.mm`).
 */

#pragma once

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

namespace blender {
struct bContext;
struct ScrArea;
struct wmWindow;
}  // namespace blender

/** The described header of the main editor: its glass groups, in two stacks the touch layout
 * places in the floating row (leading from the left, trailing from the right). */
@interface SHEditorHeader : NSObject

@property(nonatomic, readonly) UIStackView *leading;
@property(nonatomic, readonly) UIStackView *trailing;
/** -=S=- (editors, 12-21, with interface; the user's rule 16) The groups without their glass, the
 * same rows on whatever is under them (a dock pane's bar on its card, as the Outliner's header
 * row). NO by default; set before the first refresh. */
@property(nonatomic) BOOL bare;
/** -=S=- (editors, 12-24, rule 42) The editor's own mode switch (the Dope Sheet's, the Image
 * Editor's, the Movie Clip Editor's) is left out: the drawer's tab has the modes in its menu and,
 * where Blender names the editor by them, in its title. NO by default. */
@property(nonatomic) BOOL modeInTab;

/** Builds (when the description changed) and updates the groups for `area`; NO when the area's
 * editor has no described header (or its switch is off) or none of its groups shows: Blender's
 * own header then. */
- (BOOL)refreshWithContext:(blender::bContext *)C
                    window:(blender::wmWindow *)win
                      area:(blender::ScrArea *)area;

/** -=S=- (interface, 12-24, A79) Ends typing in the header's text fields: the header goes out of
 * sight (its drawer closed, its editor replaced), and a field kept out of sight would keep the
 * hardware keyboard from Blender. */
- (void)endTyping;

/** -=S=- (interface, 12-19, the master's word for 1.05) Fits the groups in `room` points (both
 * stacks and the gap between them): where they don't fit whole, a titled button with an icon
 * (the Scene's, the view type's, a data-block's) folds to its icon, the data-block pickers (the
 * Scene) first, then the widest first, and only as many as needed; never a name cut short. NO
 * when they don't fit even so (the row scrolls). */
- (BOOL)foldTitlesToFit:(CGFloat)room gap:(CGFloat)gap;

/** Development: one line per shown item (group/row, kind, property, state, frame). */
- (NSString *)checkSummary;
/** Development: the control of an item ("<group>/<row>", "<group>/<row>/chevron",
 * "<group>/<row>/<segment>"), for a check's tap. */
- (UIControl *)controlForItem:(NSString *)key;
/** Development: an enum item ("<group>/<row>") set to the choice with this identifier, by the
 * same edit its menu's pick makes; NO when there is no such shown enum item or choice. */
- (BOOL)devPickEnum:(NSString *)key identifier:(NSString *)identifier;

@end
#endif
