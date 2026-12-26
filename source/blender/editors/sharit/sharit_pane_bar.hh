/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * The native bar along the top of a pane in Touch (`sharit_pane_bar.mm`): the drawer's editor,
 * and an editor the user put full screen.
 */

#pragma once

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

@class SKEnumItem;

/** A pane's frame (the user's decision 26, R-e): the editor's name leading, the editor's native
 * header groups between (where it has them: they scroll when the pane is too narrow for all of
 * them), and the pane's one button trailing, always in reach: Fill Screen (the drawer's editor
 * fills the screen: Blender's Ctrl Space), or Exit Full Screen on an editor that does.
 *
 * Found by a check through its identifiers: the bar is `<identifier>`, the name
 * `<identifier>.name`, the button `<identifier>.fill` or `<identifier>.exit`. */
@interface SHPaneBar : UIView

/** `leading` and `trailing`: the editor's header groups (an #SHEditorHeader's two stacks), or
 * nil for a bar with the name and the button alone. `exits`: the button leaves full screen
 * (the collapsing symbol, "Exit Full Screen": the state is not told by colour alone). */
- (instancetype)initWithIdentifier:(NSString *)identifier
                           leading:(nullable UIView *)leading
                          trailing:(nullable UIView *)trailing
                             exits:(BOOL)exits
                            action:(void (^)(void))action;

/** The pane's editor: its name and its Blender icon ("TIME"; nil: none). -=S=- (editors, 12-24,
 * A67) In a drawer too narrow for the name beside "+" and #accessory, the icon alone. */
- (void)setName:(NSString *)name icon:(nullable NSString *)icon;

/** -=S=- (editors, 12-24, A68) Which editor the pane shows, whatever its mode: with another one,
 * its groups start at the start of their row. */
@property(nonatomic, nullable, copy) NSString *editor;

/** The pane's editors to switch between (R-d): with more than one, they stand in the name's
 * place as tabs (`<identifier>.tabs`: a segmented control, each by its icon and name, by icon
 * alone in a narrow pane), `identifier` selected; with one or none, the name as set. A tap on
 * another calls #tabPicked with its item's identifier; on the one showing, #nameAction (rule 37).
 * Cheap to call on every refresh. */
- (void)setTabs:(NSArray<SKEnumItem *> *)items selected:(nullable NSString *)identifier;
@property(nonatomic, nullable, copy) void (^tabPicked)(NSString *identifier);

/** -=S=- (editors, 12-22, the user: "the green circled thing should be a button and a menu to
 * select drawer type should pop up") Set: the name is a button (no chevron, rule 30;
 * VoiceOver "<name>, editor, button") that calls this with itself, to open the pane's menu of
 * editor types; while the tabs stand in the name's place, a tap on the tab showing does (no
 * chevron there either, rule 37). nil (the default): the name is a label. */
@property(nonatomic, nullable, copy) void (^nameAction)(UIView *from);

/** -=S=- (interface, 12-24, the user's rule 37: "Make a + symbol some where by the names to add
 * another drawer") Set: a "+" right after the name or the last tab (`<identifier>.add`, "Add drawer
 * tab") calls this with itself, while #addShown. nil (the default): none. */
@property(nonatomic, nullable, copy) void (^addAction)(UIView *from);
@property(nonatomic) BOOL addShown;

/** (editors, 12-07: decision 40) A line of state after the name (`<identifier>.detail`): the
 * Text Editor's file and whether it is saved, in place of Blender's footer. nil hides it. */
- (void)setDetail:(nullable NSString *)detail;

/** (editors, 12-07: decision 40) The editor's sidebar (and tool region) as native panels: a
 * button before the pane's own (`<identifier>.sidebar`, "Sidebar") that calls #sidebarAction,
 * shown while the editor has them described (Blender's own regions are hidden in the pane then). */
@property(nonatomic) BOOL sidebarShown;
@property(nonatomic, nullable, copy) void (^sidebarAction)(UIView *from);

/** The editor's header groups show (NO: an editor without a native header; the name and the
 * button alone). */
@property(nonatomic) BOOL groupsShown;

/** -=S=- (editors, 12-21, the user: "I only want that for the drawer") The bar's own button
 * (Fill Screen / Exit Full Screen): YES by default; NO leaves it out, its room to the editor's
 * groups (a dock pane's bar). */
@property(nonatomic) BOOL buttonShown;

/** -=S=- (editors, 12-21, the user's rule 16) The bar's own controls (the name, the sidebar's and
 * its button) as bare icons, for a bar on a pane's card (the Outliner's header row's look); NO by
 * default (the drawer's bar: glass). */
@property(nonatomic) BOOL bare;

/** -=S=- (editors, 12-21, the master: a cut control must read as "more this way") The groups'
 * scroll fades at an edge where there is more to scroll to (trailing, and leading once
 * scrolled), so a control cut there reads as more of the row; NO by default (the drawer's bar
 * as it was). */
@property(nonatomic) BOOL fadesScrollEdges;

/** -=S=- (editors, 12-23, rule 24 of notes/ux-1221-toolbar) A control of the pane's own at the
 * bar's leading end, right after the name: the Asset Library pane's catalog button. It keeps its
 * own size (44 pt high, its width capped by itself); nil (the default) leaves none. */
@property(nonatomic, nullable, strong) UIView *accessory;
/** -=S=- (editors, 12-24, rule 36b) YES: it stands after the tabs, before the editor's own groups
 * (the drawer's Catalogs button). Set before #accessory. */
@property(nonatomic) BOOL accessoryAfterTabs;

@end

/** The bar's height in points. */
extern const CGFloat SHPaneBarHeight;

#endif
