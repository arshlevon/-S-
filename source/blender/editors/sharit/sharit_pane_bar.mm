/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * The native bar along the top of a pane in Touch: see `sharit_pane_bar.hh`.
 */

#import "sharit_pane_bar.hh"

#import "SKButton.h"
#import "SKItems.h"
#import "SKMisc.h"
#import "SKNumberField.h" /* -=S=- (interface, 12-24, A71) */
#import "SKSegmented.h"

const CGFloat SHPaneBarHeight = 46.0;

/* Floating buttons are 44 pt in every density (decision 13), as the editors' header groups. */
static const CGFloat k_button = 44.0;
static const CGFloat k_margin = 8.0;
/** What the editor's own groups keep to scroll in beside the tabs. */
static const CGFloat k_groups_room = 160.0;

@interface SHPaneBar () <UIScrollViewDelegate>
@end

/** -=S=- (interface, 12-24, A71) So much of the row hidden, less than half a button, still counts
 * as a row that fits: there is nothing to scroll to (the Timeline's row is 3.5 pt too long in a
 * drawer as wide as a 13-inch iPad). */
static const CGFloat k_row_fits_slack = 20.0;

/** -=S=- (sculpt, 12-24) The bar's row: a drag that starts on a button scrolls it too (a plain
 * scroll view leaves a touch that rested on a control with the control), unless the control
 * claims its touches; and a row that got shorter (another editor) is never left scrolled away. */
@interface SHPaneBarScrollView : UIScrollView <SKSwipedRow>
@end

@implementation SHPaneBarScrollView

- (BOOL)touchesShouldCancelInContentView:(UIView *)view
{
  for (UIView *v = view; v && v != self; v = v.superview) {
    if ([v conformsToProtocol:@protocol(SKTouchClaiming)] &&
        [(id<SKTouchClaiming>)v sk_claimsTouchesFromScrollView])
    {
      return NO;
    }
  }
  return YES;
}

/** -=S=- (interface, 12-24, A71) A row that does not fit: a swipe on a number field scrolls it. */
- (BOOL)sk_swipeScrolls
{
  return self.scrollEnabled && self.contentSize.width > self.bounds.size.width + k_row_fits_slack;
}

- (void)layoutSubviews
{
  [super layoutSubviews];
  const CGFloat end = MAX(0.0, self.contentSize.width - self.bounds.size.width);
  if (!self.tracking && !self.dragging && !self.decelerating && self.contentOffset.x > end + 0.5) {
    self.contentOffset = CGPointMake(end, self.contentOffset.y);
  }
}

@end

@implementation SHPaneBar {
  SKButton *_name;
  /** -=S=- (editors, 12-24, A67) The editor's name, which the button leaves out where the bar has
   * no room for it (#sh_foldName), and the button's width with it. */
  NSString *_name_text;
  CGFloat _name_text_width;
  UIContentSizeCategory _name_text_size; /* The text size that width was measured at. */
  /* The pane's editors to switch between, in the name's place while there is more than one. */
  SKSegmentedControl *_tabs;
  NSString *_tabs_key;       /* What the tabs were built from. */
  CGFloat _tabs_text_width;  /* Their width with icons and names. */
  UIStackView *_lead;        /* The name or the tabs, and a line of state. */
  UILabel *_detail;
  SKButton *_button;
  SKButton *_sidebar;
  NSLayoutConstraint *_sidebar_w, *_sidebar_gap; /* 0 while it is hidden. */
  /** -=S=- (editors, 12-21) The button's width: 0 while it is left out (#buttonShown). */
  NSLayoutConstraint *_button_w;
  UIScrollView *_scroll;
  /** -=S=- (sculpt, 12-24) The row in #_scroll, the editor's groups in it, and the two ways the
   * tabs' stack stands: before the row, or in a narrow drawer first in it (#sh_placeLead). */
  UIStackView *_row;
  NSArray<UIView *> *_groups;
  NSArray<NSLayoutConstraint *> *_lead_before, *_lead_within;
  BOOL _lead_in_row;
  /** -=S=- (editors, 12-21) The scroll's edge fade (#fadesScrollEdges). */
  CAGradientLayer *_fade;
  /** -=S=- (interface, 12-24, rule 37) "+": one more tab (#addAction). */
  SKButton *_add;
}


- (instancetype)initWithIdentifier:(NSString *)identifier
                           leading:(UIView *)leading
                          trailing:(UIView *)trailing
                             exits:(BOOL)exits
                            action:(void (^)(void))action
{
  self = [super initWithFrame:CGRectZero];
  if (self == nil) {
    return nil;
  }
  self.translatesAutoresizingMaskIntoConstraints = YES;
  self.backgroundColor = UIColor.clearColor;
  self.accessibilityIdentifier = identifier;
  self.hidden = YES;

  /* The editor's name: a label in the bar's glass, not a control. */
  _name = [SKButton buttonWithTitle:@"" icon:nil style:SKButtonStyleGlass];
  _name.sectionShaped = YES; /* -=S=- (12-09) A group's corners, not a capsule. */
  _name.userInteractionEnabled = NO;
  _name.accessibilityTraits = UIAccessibilityTraitHeader;
  _name.accessibilityIdentifier = [identifier stringByAppendingString:@".name"];
  _name.translatesAutoresizingMaskIntoConstraints = NO;
  [_name setContentHuggingPriority:UILayoutPriorityRequired forAxis:UILayoutConstraintAxisHorizontal];
  [_name setContentCompressionResistancePriority:UILayoutPriorityDefaultHigh
                                         forAxis:UILayoutConstraintAxisHorizontal];
  _name.contentHorizontalAlignment = UIControlContentHorizontalAlignmentLeading;
  __weak SHPaneBar *weak_bar = self;
  [_name addAction:[UIAction actionWithHandler:^(UIAction *) {
           SHPaneBar *bar = weak_bar;
           if (bar && bar.nameAction) {
             bar.nameAction(bar->_name);
           }
         }]
      forControlEvents:UIControlEventPrimaryActionTriggered];
  _add = [SKButton buttonWithTitle:nil icon:nil style:SKButtonStyleGlass];
  _add.sectionShaped = YES;
  _add.symbol = @"plus";
  _add.accessibilityLabel = @"Add drawer tab";
  _add.tooltip = @"Add drawer tab";
  _add.accessibilityIdentifier = [identifier stringByAppendingString:@".add"];
  _add.translatesAutoresizingMaskIntoConstraints = NO;
  _add.hidden = YES;
  [_add setContentHuggingPriority:UILayoutPriorityRequired
                          forAxis:UILayoutConstraintAxisHorizontal];
  [_add addAction:[UIAction actionWithHandler:^(UIAction *) {
          SHPaneBar *bar = weak_bar;
          if (bar && bar.addAction) {
            bar.addAction(bar->_add);
          }
        }]
      forControlEvents:UIControlEventPrimaryActionTriggered];

  /* The pane's editors as tabs (the user's decision 26, R-d): a segmented control in the bar's
   * glass, each editor by its icon and name, the one showing selected; one tap shows another. */
  _tabs = [[SKSegmentedControl alloc] initWithItems:@[]];
  _tabs.glassBackground = YES;
  _tabs.equalWidths = NO;
  _tabs.content = SKSegmentContentAutomatic;
  _tabs.accessibilityIdentifier = [identifier stringByAppendingString:@".tabs"];
  _tabs.accessibilityLabel = @"Editor";
  _tabs.translatesAutoresizingMaskIntoConstraints = NO;
  _tabs.hidden = YES;
  [_tabs setContentHuggingPriority:UILayoutPriorityRequired forAxis:UILayoutConstraintAxisHorizontal];
  [_tabs addTarget:self action:@selector(sh_tabPicked) forControlEvents:UIControlEventValueChanged];
  _tabs.chosenTapped = ^(UIView *segment) { /* -=S=- (interface, 12-24, rule 37) */
    SHPaneBar *bar = weak_bar;
    if (bar && bar.nameAction) {
      bar.nameAction(segment);
    }
  };
  /* (editors, 12-07) A line of state (#setDetail:). */
  _detail = [[UILabel alloc] init];
  _detail.textColor = UIColor.secondaryLabelColor;
  _detail.font = [UIFont preferredFontForTextStyle:UIFontTextStyleFootnote];
  _detail.adjustsFontForContentSizeCategory = YES;
  _detail.lineBreakMode = NSLineBreakByTruncatingMiddle; /* (A path, as the Finder shows one.) */
  _detail.accessibilityIdentifier = [identifier stringByAppendingString:@".detail"];
  _detail.hidden = YES;
  [_detail setContentCompressionResistancePriority:UILayoutPriorityDefaultLow
                                           forAxis:UILayoutConstraintAxisHorizontal];
  _lead = [[UIStackView alloc] initWithArrangedSubviews:@[ _name, _tabs, _add, _detail ]];
  _lead.spacing = k_margin;
  _lead.axis = UILayoutConstraintAxisHorizontal;
  _lead.alignment = UIStackViewAlignmentCenter;
  _lead.translatesAutoresizingMaskIntoConstraints = NO;
  [self addSubview:_lead];

  NSString *label = exits ? @"Exit Full Screen" : @"Fill Screen";
  _button = [SKButton buttonWithTitle:nil icon:nil style:SKButtonStyleGlass];
  _button.sectionShaped = YES; /* -=S=- (12-09) */
  _button.symbol = exits ? @"arrow.down.right.and.arrow.up.left" :
                           @"arrow.up.left.and.arrow.down.right";
  _button.accessibilityLabel = label;
  _button.tooltip = label;
  _button.accessibilityIdentifier = [identifier stringByAppendingString:exits ? @".exit" : @".fill"];
  _button.translatesAutoresizingMaskIntoConstraints = NO;
  [_button addAction:[UIAction actionWithHandler:^(UIAction *) {
             action();
           }]
      forControlEvents:UIControlEventPrimaryActionTriggered];
  [self addSubview:_button];

  /* (editors, 12-07) The editor's sidebar as native panels (#sidebarShown). */
  _sidebar = [SKButton buttonWithTitle:nil icon:nil style:SKButtonStyleGlass];
  _sidebar.sectionShaped = YES; /* -=S=- (12-09) */
  _sidebar.symbol = @"sidebar.right";
  _sidebar.accessibilityLabel = @"Sidebar";
  _sidebar.tooltip = @"Sidebar";
  _sidebar.accessibilityIdentifier = [identifier stringByAppendingString:@".sidebar"];
  _sidebar.translatesAutoresizingMaskIntoConstraints = NO;
  _sidebar.hidden = YES;
  __weak SHPaneBar *weak_self = self;
  [_sidebar addAction:[UIAction actionWithHandler:^(UIAction *) {
              SHPaneBar *bar = weak_self;
              if (bar && bar.sidebarAction) {
                bar.sidebarAction(bar->_sidebar);
              }
            }]
      forControlEvents:UIControlEventPrimaryActionTriggered];
  [self addSubview:_sidebar];

  _sidebar_w = [_sidebar.widthAnchor constraintEqualToConstant:0.0];
  _sidebar_gap = [_sidebar.trailingAnchor constraintEqualToAnchor:_button.leadingAnchor constant:0.0];
  NSLayoutConstraint *lead_at = [_lead.leadingAnchor constraintEqualToAnchor:self.leadingAnchor
                                                                   constant:k_margin];
  NSLayoutConstraint *lead_middle = [_lead.centerYAnchor
      constraintEqualToAnchor:self.centerYAnchor];
  NSLayoutConstraint *lead_end = [_lead.trailingAnchor
      constraintLessThanOrEqualToAnchor:_sidebar.leadingAnchor
                               constant:-k_margin];
  [NSLayoutConstraint activateConstraints:@[
    _sidebar_gap,
    [_sidebar.centerYAnchor constraintEqualToAnchor:self.centerYAnchor],
    [_sidebar.heightAnchor constraintEqualToConstant:k_button],
    _sidebar_w,
    lead_at,
    lead_middle,
    [_name.heightAnchor constraintEqualToConstant:k_button],
    [_add.heightAnchor constraintEqualToConstant:k_button],
    [_add.widthAnchor constraintEqualToConstant:k_button],
    [_tabs.heightAnchor constraintEqualToConstant:k_button],
    [_button.trailingAnchor constraintEqualToAnchor:self.trailingAnchor constant:-k_margin],
    [_button.centerYAnchor constraintEqualToAnchor:self.centerYAnchor],
    [_button.heightAnchor constraintEqualToConstant:k_button],
    _button_w = [_button.widthAnchor constraintEqualToConstant:k_button],
    lead_end,
  ]];

  if (leading != nil || trailing != nil) {
    /* The editor's own groups between the two, leading and trailing, scrolling when the pane is
     * too narrow for all of them. */
    _scroll = [[SHPaneBarScrollView alloc] init];
    _scroll.showsVerticalScrollIndicator = NO; /* -=S=- (sculpt, 12-24) Rule 35. */
    _scroll.translatesAutoresizingMaskIntoConstraints = NO;
    _scroll.showsHorizontalScrollIndicator = NO;
    _scroll.clipsToBounds = YES;
    UIView *spacer = [[UIView alloc] init];
    [spacer setContentHuggingPriority:UILayoutPriorityDefaultLow forAxis:UILayoutConstraintAxisHorizontal];
    NSMutableArray<UIView *> *items = [NSMutableArray array];
    if (leading) {
      [items addObject:leading];
    }
    [items addObject:spacer];
    if (trailing) {
      [items addObject:trailing];
    }
    UIStackView *row = [[UIStackView alloc] initWithArrangedSubviews:items];
    row.axis = UILayoutConstraintAxisHorizontal;
    row.alignment = UIStackViewAlignmentCenter;
    row.spacing = 8.0;
    row.translatesAutoresizingMaskIntoConstraints = NO;
    [_scroll addSubview:row];
    [self addSubview:_scroll];
    UILayoutGuide *content = _scroll.contentLayoutGuide;
    UILayoutGuide *frame_guide = _scroll.frameLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
      [_scroll.trailingAnchor constraintEqualToAnchor:_sidebar.leadingAnchor constant:-k_margin],
      [_scroll.topAnchor constraintEqualToAnchor:self.topAnchor],
      [_scroll.bottomAnchor constraintEqualToAnchor:self.bottomAnchor],
      [row.leadingAnchor constraintEqualToAnchor:content.leadingAnchor],
      [row.trailingAnchor constraintEqualToAnchor:content.trailingAnchor],
      [row.topAnchor constraintEqualToAnchor:content.topAnchor],
      [row.bottomAnchor constraintEqualToAnchor:content.bottomAnchor],
      [row.heightAnchor constraintEqualToAnchor:frame_guide.heightAnchor],
      [row.widthAnchor constraintGreaterThanOrEqualToAnchor:frame_guide.widthAnchor],
    ]];
    /* -=S=- (sculpt, 12-24) */
    _row = row;
    NSMutableArray<UIView *> *groups = [NSMutableArray array];
    if (leading) {
      [groups addObject:leading];
    }
    if (trailing) {
      [groups addObject:trailing];
    }
    _groups = groups;
    _lead_before = @[
      lead_at, lead_middle, lead_end,
      [_scroll.leadingAnchor constraintEqualToAnchor:_lead.trailingAnchor constant:k_margin]
    ];
    _lead_within = @[ [_scroll.leadingAnchor constraintEqualToAnchor:self.leadingAnchor
                                                            constant:k_margin] ];
    [NSLayoutConstraint activateConstraints:_lead_before];
  }
  _groupsShown = YES;
  _buttonShown = YES;
  return self;
}

- (void)setFadesScrollEdges:(BOOL)fades
{
  _fadesScrollEdges = fades;
  _scroll.delegate = fades ? self : nil;
  if (!fades) {
    _scroll.layer.mask = nil;
    _fade = nil;
  }
  [self sh_updateFade];
}

/** The fade's stops: an edge fades over the margin where more of the row lies beyond it. */
- (void)sh_updateFade
{
  if (!_fadesScrollEdges || _scroll == nil) {
    return;
  }
  const CGRect b = _scroll.bounds;
  const CGFloat width = MAX(b.size.width, 1.0);
  const CGFloat more_left = _scroll.contentOffset.x;
  const CGFloat more_right = _scroll.contentSize.width - (_scroll.contentOffset.x + b.size.width);
  if (more_left <= 0.5 && more_right <= 0.5) {
    _scroll.layer.mask = nil;
    return;
  }
  if (_fade == nil) {
    _fade = [CAGradientLayer layer];
    _fade.startPoint = CGPointMake(0.0, 0.5);
    _fade.endPoint = CGPointMake(1.0, 0.5);
  }
  const CGFloat edge = MIN(k_margin * 3.0, width / 4.0) / width;
  id clear = (id)UIColor.clearColor.CGColor, solid = (id)UIColor.blackColor.CGColor;
  _fade.colors = @[ more_left > 0.5 ? clear : solid, solid, solid, more_right > 0.5 ? clear : solid ];
  _fade.locations = @[ @0.0, @(edge), @(1.0 - edge), @1.0 ];
  [CATransaction begin];
  [CATransaction setDisableActions:YES];
  _fade.frame = b; /* (In the scroll's own bounds: they move with its offset.) */
  [CATransaction commit];
  _scroll.layer.mask = _fade;
}

- (void)scrollViewDidScroll:(UIScrollView *)scrollView
{
  [self sh_updateFade];
}

- (void)setBare:(BOOL)bare
{
  _bare = bare;
  const SKButtonStyle style = bare ? SKButtonStyleBareIcon : SKButtonStyleGlass;
  _name.style = style;
  _add.style = style;
  _sidebar.style = style;
  _button.style = style;
}

- (void)setAccessory:(UIView *)accessory
{
  /* -=S=- (editors, 12-23, rule 24) */
  if (_accessory == accessory) {
    return;
  }
  if (_accessory != nil) {
    [_lead removeArrangedSubview:_accessory];
    [_accessory removeFromSuperview];
  }
  _accessory = accessory;
  if (accessory != nil) {
    accessory.translatesAutoresizingMaskIntoConstraints = NO;
    [accessory setContentHuggingPriority:UILayoutPriorityRequired
                                 forAxis:UILayoutConstraintAxisHorizontal];
    /* (After the name, before the tabs; or before the line of state.) */
    [_lead insertArrangedSubview:accessory
                         atIndex:_accessoryAfterTabs ?
                                     [_lead.arrangedSubviews indexOfObject:_detail] :
                                     1];
  }
}

- (void)setButtonShown:(BOOL)buttonShown
{
  _buttonShown = buttonShown;
  _button.hidden = !buttonShown;
  _button_w.constant = buttonShown ? k_button : 0.0;
}

/* (The drawer's divider, whose touch zone straddles the bar's top edge, is dragged from on the
 * bar too: the layout's second resize recogniser on the native views takes a drag across the
 * line and leaves a tap to the bar's buttons, `_drawer_pan_over` in `sharit_touch_layout.mm`.) */

/* -=S=- (sculpt, 12-24) Another editor's groups are read from their start, never from where the
 * last editor's row was left. -=S=- (editors, 12-24, A68) By the editor, not by its name: a mode
 * changes the name. */
- (void)setEditor:(NSString *)editor
{
  if ([_editor isEqualToString:editor]) {
    return;
  }
  _editor = [editor copy];
  if (!_fadesScrollEdges) {
    [_scroll setContentOffset:CGPointZero animated:NO];
  }
}

- (void)setName:(NSString *)name icon:(NSString *)icon
{
  if (![_name_text isEqualToString:name]) {
    _name_text = [name copy];
    _name.title = name; /* (Whole: #sh_foldName measures it, and leaves it out again.) */
    _name.contentHorizontalAlignment = UIControlContentHorizontalAlignmentLeading;
    _name_text_width = 0.0;
    [self setNeedsLayout];
  }
  [self sh_nameSay];
  if (icon != _name.icon && ![icon isEqualToString:_name.icon]) {
    _name.icon = icon;
    _name_text_width = 0.0;
    [self setNeedsLayout];
  }
}

/** -=S=- (editors, 12-24, A67) The drawer's one tab by its icon and name where they fit whole with
 * "+" and Catalogs beside the bar's own buttons, and by its icon alone where not (a side drawer
 * at 320 pt cut the Catalogs button in half): as #layoutSubviews does for several tabs. VoiceOver
 * reads the name either way. */
- (void)sh_foldName
{
  if (_scroll == nil || _fadesScrollEdges || _name.hidden || _name.icon.length == 0 ||
      _name_text.length == 0 || self.bounds.size.width <= 0.0)
  {
    return;
  }
  const CGSize least = UILayoutFittingCompressedSize;
  UIContentSizeCategory size = self.traitCollection.preferredContentSizeCategory;
  if (_name_text_width <= 0.0 || ![size isEqualToString:_name_text_size ?: @""]) {
    if (_name.title.length == 0) {
      _name.title = _name_text;
      _name.contentHorizontalAlignment = UIControlContentHorizontalAlignmentLeading;
    }
    _name_text_width = [_name systemLayoutSizeFittingSize:least].width;
    _name_text_size = size;
  }
  CGFloat lead = _name_text_width;
  for (UIView *view in _lead.arrangedSubviews) {
    if (!view.hidden && view != _name && view != _detail) {
      lead += k_margin + [view systemLayoutSizeFittingSize:least].width;
    }
  }
  const CGFloat room = self.bounds.size.width - 3.0 * k_margin - (_buttonShown ? k_button : 0.0) -
                       (_sidebarShown ? k_button + k_margin : 0.0);
  NSString *title = lead <= room ? _name_text : @"";
  if (![_name.title ?: @"" isEqualToString:title]) {
    _name.title = title;
    _name.contentHorizontalAlignment = title.length ? UIControlContentHorizontalAlignmentLeading :
                                                      UIControlContentHorizontalAlignmentCenter;
    [self sh_nameSay];
  }
}

/** -=S=- (editors, 12-22) The name a button that opens the pane's menu of editor types (the
 * drawer's), or a label (a dock pane's). */
- (void)setNameAction:(void (^)(UIView *))nameAction
{
  _nameAction = [nameAction copy];
  const BOOL picks = _nameAction != nil;
  _name.userInteractionEnabled = picks;
  _name.accessibilityTraits = picks ? UIAccessibilityTraitButton : UIAccessibilityTraitHeader;
  _name.tooltip = picks ? @"Editor Type" : nil;
  /* -=S=- (interface, 12-23, the user's rule 30: "I want you to delete this arrow from where I
   * pick what's in the drawer") No chevron after the name. The button is as wide as its icon and
   * name, its own size, which follows each of them; the name is never cut. */
  [_name setContentCompressionResistancePriority:picks ? UILayoutPriorityRequired :
                                                         UILayoutPriorityDefaultHigh
                                         forAxis:UILayoutConstraintAxisHorizontal];
  [self sh_nameSay];
}

- (void)setAddAction:(void (^)(UIView *))addAction
{
  _addAction = [addAction copy];
  [self sh_showAdd];
}

- (void)setAddShown:(BOOL)addShown
{
  _addShown = addShown;
  [self sh_showAdd];
}

- (void)sh_showAdd
{
  const BOOL shown = _addAction != nil && _addShown;
  if (_add.hidden != !shown) {
    _add.hidden = !shown;
    [self setNeedsLayout]; /* (The tabs' room.) */
  }
}

/** VoiceOver: "<editor name>, editor, button" while the name picks (its value "editor"); the
 * name alone, a heading, while it does not. (The label stays the name: what checks read.) */
- (void)sh_nameSay
{
  NSString *name = _name_text ?: @""; /* -=S=- (editors, 12-24: also as an icon alone.) */
  if (![_name.accessibilityLabel isEqualToString:name]) {
    _name.accessibilityLabel = name;
  }
  NSString *value = _nameAction ? @"editor" : nil;
  if (value != _name.accessibilityValue && ![value isEqualToString:_name.accessibilityValue ?: @""]) {
    _name.accessibilityValue = value;
  }
}

- (void)setDetail:(NSString *)detail
{
  if (_detail.hidden != (detail == nil)) {
    _detail.hidden = detail == nil;
  }
  if (detail != nil && ![_detail.text isEqualToString:detail]) {
    _detail.text = detail;
  }
}

- (void)setSidebarShown:(BOOL)sidebarShown
{
  _sidebarShown = sidebarShown;
  if (_sidebar.hidden == sidebarShown) {
    _sidebar.hidden = !sidebarShown;
    _sidebar_w.constant = sidebarShown ? k_button : 0.0;
    _sidebar_gap.constant = sidebarShown ? -k_margin : 0.0;
    [self setNeedsLayout];
  }
}

- (void)setTabs:(NSArray<SKEnumItem *> *)items selected:(NSString *)identifier
{
  /* (Called on every refresh: built again only when the editors changed.) */
  NSMutableString *key = [NSMutableString string];
  for (SKEnumItem *item in items) {
    [key appendFormat:@"%@|%@|%@\n", item.identifier, item.name, item.icon ?: @""];
  }
  const BOOL several = items.count > 1;
  if (![key isEqualToString:_tabs_key ?: @""]) {
    _tabs_key = [key copy];
    _tabs.content = SKSegmentContentAutomatic;
    _tabs.items = several ? items : @[];
    _tabs_text_width = several ? _tabs.intrinsicContentSize.width : 0.0;
    [self setNeedsLayout];
  }
  if (_tabs.hidden != !several) {
    _tabs.hidden = !several;
    _name.hidden = several;
  }
  if (several && identifier != nil && ![_tabs.selectedIdentifier isEqualToString:identifier]) {
    _tabs.selectedIdentifier = identifier; /* (Sends no event.) */
  }
  [self sh_tabsSay];
}

/** The tabs' value for VoiceOver (and a check): the name of the editor showing. */
- (void)sh_tabsSay
{
  NSString *name = nil;
  for (SKEnumItem *item in _tabs.items) {
    if ([item.identifier isEqualToString:_tabs.selectedIdentifier ?: @""]) {
      name = item.name;
    }
  }
  if (name != _tabs.accessibilityValue && ![name isEqualToString:_tabs.accessibilityValue ?: @""]) {
    _tabs.accessibilityValue = name;
  }
}

- (void)sh_tabPicked
{
  NSString *identifier = _tabs.selectedIdentifier;
  [self sh_tabsSay];
  if (identifier != nil && self.tabPicked) {
    self.tabPicked(identifier);
  }
}

/** The tabs by icon and name where the pane has the width for them, by icon alone where it has
 * not (a side drawer; beside the editor's own groups, which keep 160 pt to scroll in): the
 * names are still what VoiceOver reads. */
- (void)layoutSubviews
{
  [self sh_updateFade]; /* -=S=- (editors, 12-21: #fadesScrollEdges) */
  if (!_tabs.hidden && _tabs_text_width > 0.0) {
    const CGFloat room = self.bounds.size.width - k_button - 3.0 * k_margin -
                         (_add.hidden ? 0.0 : k_button + k_margin) -
                         ((_scroll && !_scroll.hidden) ? k_groups_room + k_margin : 0.0) -
                         ((_accessoryAfterTabs && !_accessory.hidden) ? k_button + k_margin : 0.0);
    const SKSegmentContent content = _tabs_text_width <= room ? SKSegmentContentAutomatic :
                                                                SKSegmentContentIcon;
    if (_tabs.content != content) {
      _tabs.content = content;
    }
  }
  [self sh_foldName]; /* -=S=- (editors, 12-24, A67) Before the lead's width is asked. */
  [self sh_placeLead];
  [super layoutSubviews];
}

/** -=S=- (sculpt, 12-24, the master: "nothing in the drawer's bar is ever cut") The editor's groups
 * scroll sideways, and the scroll light says that they go on. In a narrow drawer the tabs, "+"
 * and Catalogs leave them no room to scroll in (60 pt of 320, 8 beside a sidebar's button): then
 * those stand first in the same row and scroll with it, so each control comes whole into the
 * bar. The sidebar's and the bar's own button never move. */
- (void)sh_placeLead
{
  if (_scroll == nil || _fadesScrollEdges) {
    return; /* (A dock pane's bar stays as it is: its fade, its name in place.) */
  }
  [SKScrollCue attachTo:_scroll]; /* (Once.) */
  BOOL within = NO;
  if (!_scroll.hidden) {
    const CGSize least = UILayoutFittingCompressedSize;
    CGFloat lead = k_margin, groups = 0.0;
    for (UIView *view in _lead.arrangedSubviews) {
      if (!view.hidden && view != _detail) { /* (The line of state gives way: it truncates.) */
        lead += [view systemLayoutSizeFittingSize:least].width + k_margin;
      }
    }
    for (UIView *group in _groups) {
      groups += [group systemLayoutSizeFittingSize:least].width + k_margin;
    }
    const CGFloat room = self.bounds.size.width - lead - k_margin -
                         (_buttonShown ? k_button : 0.0) - k_margin -
                         (_sidebarShown ? k_button + k_margin : 0.0);
    within = room < k_groups_room && groups > room;
  }
  if (within == _lead_in_row) {
    return;
  }
  _lead_in_row = within;
  [NSLayoutConstraint deactivateConstraints:within ? _lead_before : _lead_within];
  [_lead removeFromSuperview];
  if (within) {
    [_row insertArrangedSubview:_lead atIndex:0];
  }
  else {
    [self addSubview:_lead];
  }
  [NSLayoutConstraint activateConstraints:within ? _lead_within : _lead_before];
  _scroll.contentOffset = CGPointZero;
}

- (void)setGroupsShown:(BOOL)shown
{
  _groupsShown = shown;
  if (_scroll && _scroll.hidden != !shown) {
    _scroll.hidden = !shown;
    [self setNeedsLayout]; /* -=S=- (sculpt, 12-24: #sh_placeLead) */
  }
}

@end
