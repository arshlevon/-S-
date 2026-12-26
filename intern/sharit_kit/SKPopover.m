/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 */

#import <objc/runtime.h>

#import "SKGlass.h"
#import "SKPopover.h"
#import "SKTheme.h"

#if !__has_feature(objc_arc)
#  error "sharit_kit must be compiled with -fobjc-arc"
#endif

/** Distance between a popover and its source, and between a popover and the screen edges. */
static const CGFloat k_gap = 8.0;
static const CGFloat k_margin = 10.0;
/** Concentric corners never go under this (Apple's popovers on iPadOS 26 are about this). */
static const CGFloat k_min_corner = 22.0;

@class SKOverlayHostView;

/** The window a view is in (a window is its own). */
static UIWindow *window_of(UIView *view)
{
  return [view isKindOfClass:UIWindow.class] ? (UIWindow *)view : view.window;
}

/* -------------------------------------------------------------------- */
/** \name The popover surface
 * \{ */

/** Holds the glass and the content; takes Escape and the VoiceOver escape gesture. */
@interface SKPopoverContainer : UIView
@property(nonatomic, copy) void (^escapeHandler)(void);
@end

@implementation SKPopoverContainer

- (BOOL)canBecomeFirstResponder
{
  return YES;
}

- (NSArray<UIKeyCommand *> *)keyCommands
{
  UIKeyCommand *escape = [UIKeyCommand keyCommandWithInput:UIKeyInputEscape
                                             modifierFlags:0
                                                    action:@selector(sk_escape:)];
  escape.wantsPriorityOverSystemBehavior = YES;
  /* -=S=- (interface, 12-24) Command-period cancels too: a Magic Keyboard may have no Esc key. */
  UIKeyCommand *period = [UIKeyCommand keyCommandWithInput:@"."
                                             modifierFlags:UIKeyModifierCommand
                                                    action:@selector(sk_escape:)];
  period.wantsPriorityOverSystemBehavior = YES;
  return @[ escape, period ];
}

- (void)sk_escape:(id)sender
{
  if (_escapeHandler) {
    _escapeHandler();
  }
}

- (BOOL)accessibilityPerformEscape
{
  [self sk_escape:nil];
  return YES;
}

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name One presentation
 * \{ */

@interface SKPopoverPresentation : NSObject
@property(nonatomic, strong) UIView *content;
@property(nonatomic, strong) SKPopoverContainer *container;
@property(nonatomic, strong, nullable) SKGlassView *glass;
@property(nonatomic, weak) UIView *source;
@property(nonatomic) CGRect sourceRect;     /* In the source's coordinates. */
@property(nonatomic) CGRect lastAnchor;     /* In the overlay's coordinates. */
@property(nonatomic) CGSize preferredSize;
@property(nonatomic) SKPopoverOptions options;
@property(nonatomic) CGPoint contentPoint; /* (#SKPopoverOptionUnderPoint) */
@property(nonatomic, copy, nullable) void (^onDismiss)(SKPopoverDismissReason reason);
@property(nonatomic, weak) SKOverlayHostView *host;
@property(nonatomic) BOOL dismissing;
/** A submenu: the content of the popover (or submenu) it belongs to. */
@property(nonatomic, weak, nullable) UIView *owner;
@end

@implementation SKPopoverPresentation
@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name The overlay view on a window
 * \{ */

@interface SKOverlayHostView : UIView
@property(nonatomic, strong, nullable) SKPopoverPresentation *current;
@property(nonatomic) CGRect keyboardScreenFrame;
/** -=S=- (sculpt, 12-16) The text field or text view that is being edited, if any: see
 * #sk_textDidEnd:. */
@property(nonatomic, weak, nullable) id editingText;
- (void)sk_placeCurrentAnimated:(BOOL)animated;
@end

static SKPopoverPresentation *g_current = nil;
/** The submenus shown beside the current popover, an owner before its own. */
static NSMutableArray<SKPopoverPresentation *> *g_submenus = nil;
/** Between a submenu and its menu: they overlap a little, as the system's do. */
static const CGFloat k_submenu_gap = 4.0;
static void popover_dismiss(SKPopoverPresentation *presentation,
                            SKPopoverDismissReason reason,
                            BOOL animated);

@implementation SKOverlayHostView

- (instancetype)initWithFrame:(CGRect)frame
{
  if (!(self = [super initWithFrame:frame])) {
    return nil;
  }
  self.backgroundColor = UIColor.clearColor;
  self.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  self.accessibilityIdentifier = @"SKOverlay";
  self.keyboardScreenFrame = CGRectNull;
  [NSNotificationCenter.defaultCenter addObserver:self
                                         selector:@selector(sk_keyboardWillChange:)
                                             name:UIKeyboardWillChangeFrameNotification
                                           object:nil];
  [NSNotificationCenter.defaultCenter addObserver:self
                                         selector:@selector(sk_keyboardWillHide:)
                                             name:UIKeyboardWillHideNotification
                                           object:nil];
  /* -=S=- (sculpt, 12-16) A field's end of editing: see #sk_textDidEnd:. */
  for (NSNotificationName name in
       @[ UITextFieldTextDidBeginEditingNotification, UITextViewTextDidBeginEditingNotification ])
  {
    [NSNotificationCenter.defaultCenter addObserver:self
                                           selector:@selector(sk_textDidBegin:)
                                               name:name
                                             object:nil];
  }
  for (NSNotificationName name in
       @[ UITextFieldTextDidEndEditingNotification, UITextViewTextDidEndEditingNotification ])
  {
    [NSNotificationCenter.defaultCenter addObserver:self
                                           selector:@selector(sk_textDidEnd:)
                                               name:name
                                             object:nil];
  }
  return self;
}

- (void)dealloc
{
  [NSNotificationCenter.defaultCenter removeObserver:self];
}

- (void)sk_keyboardWillChange:(NSNotification *)note
{
  NSValue *end = note.userInfo[UIKeyboardFrameEndUserInfoKey];
  self.keyboardScreenFrame = end ? end.CGRectValue : CGRectNull;
  [self sk_placeCurrentAnimated:YES];
}

- (void)sk_keyboardWillHide:(NSNotification *)note
{
  self.keyboardScreenFrame = CGRectNull;
  [self sk_placeCurrentAnimated:YES];
}

/* -=S=- (sculpt, 12-16) The keyboard's frame is not kept past the field it came for.
 *
 * With a hardware keyboard the "keyboard" is the text entry's bar along the bottom (44 points).
 * When a sheet over the edited field is closed by its close button or by a tap outside it, the
 * field ends its editing and UIKit sends no keyboard note at all, neither a hide nor a frame
 * change (measured on the bench, 12-16: only UITextFieldTextDidEndEditing arrives; after the
 * sheet's own Add a hide does come). The bar's frame was then kept for good, and every later
 * popover stood 44 points short of the window's bottom until the app was started again.
 *
 * So a field's end of editing drops the kept frame, unless another field or text view has begun
 * its editing by the next turn of the run loop (focus moving from one field to the next keeps
 * the keyboard up and may send no frame change either). A keyboard that does stay or come back
 * says so with a frame change, which is kept as before. */
- (void)sk_textDidBegin:(NSNotification *)note
{
  self.editingText = note.object;
}

- (void)sk_textDidEnd:(NSNotification *)note
{
  if (self.editingText == note.object) {
    self.editingText = nil;
  }
  if (CGRectIsNull(self.keyboardScreenFrame)) {
    return;
  }
  __weak SKOverlayHostView *weak_self = self;
  dispatch_async(dispatch_get_main_queue(), ^{
    SKOverlayHostView *host = weak_self;
    if (host == nil || host.editingText != nil || CGRectIsNull(host.keyboardScreenFrame)) {
      return;
    }
    host.keyboardScreenFrame = CGRectNull;
    [host sk_placeCurrentAnimated:YES];
  });
}

- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event
{
  UIView *hit = [super hitTest:point withEvent:event];
  if (hit && hit != self) {
    return hit;
  }
  SKPopoverPresentation *current = _current;
  /* A hit test with no event (UIKit's, the editor canvas's touch filter, the bench's view list) is
   * answered as a touch would be, and acts on nothing: a nil event's type reads as 0, which is
   * `UIEventTypeTouches`, so each such test closed a pass-through popover (SHARiT, 12-04). */
  if (current == nil || current.dismissing ||
      (event != nil && event.type != UIEventTypeTouches))
  {
    return nil;
  }
  if (current.options & SKPopoverOptionPassThrough) {
    /* Non-modal: close, and let the touch through. */
    if (event != nil) {
      dispatch_async(dispatch_get_main_queue(), ^{
        if (g_current == current) {
          popover_dismiss(current, SKPopoverDismissReasonTapOutside, YES);
        }
      });
    }
    return nil;
  }
  /* Modal: this touch only closes the popover, it does not reach what is under it. */
  return self;
}

- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
  if (_current && !_current.dismissing) {
    popover_dismiss(_current, SKPopoverDismissReasonTapOutside, YES);
  }
}

- (void)touchesMoved:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
}

- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
}

- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event
{
}

- (void)layoutSubviews
{
  [super layoutSubviews];
  [self sk_placeCurrentAnimated:NO];
}

- (void)safeAreaInsetsDidChange
{
  [super safeAreaInsetsDidChange];
  [self sk_placeCurrentAnimated:NO];
}

/** The anchor rect of a presentation in this view's coordinates. */
- (CGRect)sk_anchorFor:(SKPopoverPresentation *)p
{
  UIView *source = p.source;
  if (source && window_of(source) == self.window) {
    p.lastAnchor = [self convertRect:p.sourceRect fromView:source];
  }
  return p.lastAnchor;
}

static CGRect place_vertical(CGRect usable, CGRect anchor, CGSize size, BOOL *r_placed)
{
  const CGFloat below = CGRectGetMaxY(usable) - (CGRectGetMaxY(anchor) + k_gap);
  const CGFloat above = (CGRectGetMinY(anchor) - k_gap) - CGRectGetMinY(usable);
  CGRect frame = {CGPointZero, size};
  frame.origin.x = CGRectGetMidX(anchor) - size.width * 0.5;
  if (size.height <= below) {
    frame.origin.y = CGRectGetMaxY(anchor) + k_gap;
    *r_placed = YES;
  }
  else if (size.height <= above) {
    frame.origin.y = CGRectGetMinY(anchor) - k_gap - size.height;
    *r_placed = YES;
  }
  else {
    *r_placed = NO;
  }
  return frame;
}

static CGRect place_side(CGRect usable, CGRect anchor, CGSize size, BOOL *r_placed)
{
  const CGFloat right = CGRectGetMaxX(usable) - (CGRectGetMaxX(anchor) + k_gap);
  const CGFloat left = (CGRectGetMinX(anchor) - k_gap) - CGRectGetMinX(usable);
  CGRect frame = {CGPointZero, size};
  frame.origin.y = CGRectGetMidY(anchor) - size.height * 0.5;
  if (size.width <= right) {
    frame.origin.x = CGRectGetMaxX(anchor) + k_gap;
    *r_placed = YES;
  }
  else if (size.width <= left) {
    frame.origin.x = CGRectGetMinX(anchor) - k_gap - size.width;
    *r_placed = YES;
  }
  else {
    *r_placed = NO;
  }
  return frame;
}

static CGRect clamp_into(CGRect frame, CGRect usable)
{
  frame.origin.x = MAX(CGRectGetMinX(usable),
                       MIN(frame.origin.x, CGRectGetMaxX(usable) - frame.size.width));
  frame.origin.y = MAX(CGRectGetMinY(usable),
                       MIN(frame.origin.y, CGRectGetMaxY(usable) - frame.size.height));
  return frame;
}

/** Arrow-less placement that stays on screen. */
static CGRect place(CGRect usable, CGRect anchor, CGSize preferred, SKPopoverOptions options)
{
  CGSize size = CGSizeMake(MIN(preferred.width, usable.size.width),
                           MIN(preferred.height, usable.size.height));
  if (options & SKPopoverOptionCentered) {
    CGRect frame = CGRectMake(CGRectGetMidX(anchor) - size.width * 0.5,
                              CGRectGetMidY(anchor) - size.height * 0.5,
                              size.width,
                              size.height);
    return clamp_into(frame, usable);
  }
  BOOL placed = NO;
  CGRect frame;
  if (options & SKPopoverOptionPreferSide) {
    frame = place_side(usable, anchor, size, &placed);
    if (!placed) {
      frame = place_vertical(usable, anchor, size, &placed);
    }
  }
  else {
    frame = place_vertical(usable, anchor, size, &placed);
    if (!placed) {
      frame = place_side(usable, anchor, size, &placed);
    }
  }
  if (!placed) {
    /* Too tall for either side: use the larger space and shorten it (content scrolls). Only
     * when that space is very small does the popover cover its source. */
    const CGFloat below = CGRectGetMaxY(usable) - (CGRectGetMaxY(anchor) + k_gap);
    const CGFloat above = (CGRectGetMinY(anchor) - k_gap) - CGRectGetMinY(usable);
    const CGFloat space = MAX(below, above);
    const CGFloat min_height = MIN(size.height, 200.0);
    frame.size = size;
    frame.origin.x = CGRectGetMidX(anchor) - size.width * 0.5;
    if (space >= min_height) {
      frame.size.height = MIN(size.height, space);
      frame.origin.y = (below >= above) ? CGRectGetMaxY(anchor) + k_gap :
                                          CGRectGetMinY(anchor) - k_gap - frame.size.height;
    }
    else {
      frame.origin.y = CGRectGetMidY(anchor) - size.height * 0.5;
    }
  }
  return clamp_into(frame, usable);
}

/** A submenu's place: beside its owner's surface, level with the row. */
- (CGRect)sk_submenuFrameFor:(SKPopoverPresentation *)p
{
  const CGRect usable = SKOverlayUsableRect(self);
  const CGRect row = [self sk_anchorFor:p];
  CGRect owner = row;
  SKPopoverPresentation *owner_p = nil;
  if (g_current && g_current.content == p.owner) {
    owner_p = g_current;
  }
  for (SKPopoverPresentation *q in g_submenus) {
    if (q.content == p.owner) {
      owner_p = q;
    }
  }
  if (owner_p) {
    const CGSize s = owner_p.container.bounds.size;
    const CGPoint c = owner_p.container.center;
    owner = CGRectMake(c.x - s.width * 0.5, c.y - s.height * 0.5, s.width, s.height);
  }
  CGRect frame;
  frame.size = CGSizeMake(MIN(p.preferredSize.width, usable.size.width),
                          MIN(p.preferredSize.height, usable.size.height));
  const CGFloat right = CGRectGetMaxX(usable) - (CGRectGetMaxX(owner) + k_submenu_gap);
  const CGFloat left = (CGRectGetMinX(owner) - k_submenu_gap) - CGRectGetMinX(usable);
  if (frame.size.width <= right || (frame.size.width > left && right >= left)) {
    frame.origin.x = CGRectGetMaxX(owner) + k_submenu_gap;
  }
  else {
    frame.origin.x = CGRectGetMinX(owner) - k_submenu_gap - frame.size.width;
  }
  /* Its first row level with the owner's row. */
  frame.origin.y = CGRectGetMinY(row) - 6.0;
  return clamp_into(frame, usable);
}

- (void)sk_placeSubmenus
{
  for (SKPopoverPresentation *p in [g_submenus copy]) {
    if (p.host != self || p.dismissing) {
      continue;
    }
    const CGRect frame = [self sk_submenuFrameFor:p];
    p.container.bounds = (CGRect){CGPointZero, frame.size};
    p.container.center = CGPointMake(CGRectGetMidX(frame), CGRectGetMidY(frame));
    [p.container layoutIfNeeded];
  }
}

- (CGRect)sk_frameFor:(SKPopoverPresentation *)p
{
  if (p.options & SKPopoverOptionUnderPoint) {
    const CGRect usable = SKOverlayUsableRect(self);
    const CGRect anchor = [self sk_anchorFor:p];
    return clamp_into(CGRectMake(CGRectGetMidX(anchor) - p.contentPoint.x,
                                 CGRectGetMidY(anchor) - p.contentPoint.y,
                                 MIN(p.preferredSize.width, usable.size.width),
                                 MIN(p.preferredSize.height, usable.size.height)),
                      usable);
  }
  return place(SKOverlayUsableRect(self), [self sk_anchorFor:p], p.preferredSize, p.options);
}

- (void)sk_placeCurrentAnimated:(BOOL)animated
{
  SKPopoverPresentation *p = _current;
  if (p == nil || p.dismissing) {
    return;
  }
  const CGRect frame = [self sk_frameFor:p];
  void (^apply)(void) = ^{
    p.container.bounds = (CGRect){CGPointZero, frame.size};
    p.container.center = CGPointMake(CGRectGetMidX(frame), CGRectGetMidY(frame));
    [p.container layoutIfNeeded];
    [self sk_placeSubmenus];
  };
  if (animated && self.window) {
    [SKTheme animate:apply completion:nil];
  }
  else {
    apply();
  }
}

@end

/* -=S=- (interface, 12-10) The overlay lives in the window's root view controller's view, never
 * straight on the window: UIKit shows a menu (a pull-down's, `UIButton.menu`) from the view
 * controller its control is in, and a view outside every view controller has none, so the menu
 * was asked for and ended within milliseconds, never shown. Every pull-down in a popover, a
 * sheet or the redo panel opened nothing on the iPad (testers, 12-10: Grease Pencil's Stroke
 * Placement, Vector Math's Operation).
 * It stays over everything in that view: a view the app adds or brings forward there later (the
 * running tool's bar) went over the number pad's keys (the bench, 12-10, tool_numbers). That view
 * gets a subclass of its own made here (as key-value observing makes one), which puts the overlay
 * back on top after each such change; it still answers its own class's name. Made here, not in
 * each root view's class: the overlay is in four kinds of root view (SHARiT's panel window's
 * `SHPassthroughView`, GHOST's `GHOSTNativePassthroughView` and `MTKView`, the main window's
 * plain `UIView`), two of them not SHARiT's. (A child view controller whose view sits straight
 * on the window is refused by UIKit: its view must be in its parent's.) */
static char overlay_parent_host_key;

typedef void (*SKOverlayViewSetter)(id, SEL, UIView *);
typedef void (*SKOverlayViewInserter)(id, SEL, UIView *, UIView *);

static void overlay_keep_on_top(UIView *parent)
{
  UIView *host = objc_getAssociatedObject(parent, &overlay_parent_host_key);
  if (host != nil && host.superview == parent && parent.subviews.lastObject != host) {
    /* Through the original class's method (this class's would come back here). */
    Class original = class_getSuperclass(object_getClass(parent));
    void (*bring)(id, SEL, UIView *) = (void (*)(id, SEL, UIView *))class_getMethodImplementation(
        original, @selector(bringSubviewToFront:));
    bring(parent, @selector(bringSubviewToFront:), host);
  }
}

static void overlay_parent_adopt(UIView *parent, UIView *host)
{
  objc_setAssociatedObject(parent, &overlay_parent_host_key, host, OBJC_ASSOCIATION_ASSIGN);
  Class current = object_getClass(parent);
  if (strncmp(class_getName(current), "SKOverlayParent_", 16) == 0 ||
      strncmp(class_getName(current), "NSKVONotifying_", 15) == 0)
  {
    /* Already ours; or observed (key-value observing's own subclass: replacing it would end the
     * observing; the overlay is then raised only when it is asked for). */
    return;
  }
  NSString *name = [@"SKOverlayParent_" stringByAppendingString:NSStringFromClass(current)];
  Class sub = NSClassFromString(name);
  if (sub == nil) {
    sub = objc_allocateClassPair(current, name.UTF8String, 0);
    if (sub == nil) {
      return;
    }
    Class shown = current;
    class_addMethod(sub,
                    @selector(class),
                    imp_implementationWithBlock(^Class(id /*self*/) { return shown; }),
                    "#@:");
    class_addMethod(sub,
                    @selector(didAddSubview:),
                    imp_implementationWithBlock(^(UIView *me, UIView *view) {
                      void (*base)(id, SEL, UIView *) = (void (*)(id, SEL, UIView *))
                          class_getMethodImplementation(shown, @selector(didAddSubview:));
                      base(me, @selector(didAddSubview:), view);
                      overlay_keep_on_top(me);
                    }),
                    "v@:@");
    class_addMethod(sub,
                    @selector(bringSubviewToFront:),
                    imp_implementationWithBlock(^(UIView *me, UIView *view) {
                      void (*base)(id, SEL, UIView *) = (void (*)(id, SEL, UIView *))
                          class_getMethodImplementation(shown, @selector(bringSubviewToFront:));
                      base(me, @selector(bringSubviewToFront:), view);
                      overlay_keep_on_top(me);
                    }),
                    "v@:@");
    class_addMethod(sub,
                    @selector(insertSubview:aboveSubview:),
                    imp_implementationWithBlock(^(UIView *me, UIView *view, UIView *above) {
                      const SEL insert = @selector(insertSubview:aboveSubview:);
                      SKOverlayViewInserter base = (SKOverlayViewInserter)
                          class_getMethodImplementation(shown, insert);
                      base(me, @selector(insertSubview:aboveSubview:), view, above);
                      overlay_keep_on_top(me);
                    }),
                    "v@:@@");
    objc_registerClassPair(sub);
  }
  object_setClass(parent, sub);
}

static UIView *overlay_parent(UIWindow *window)
{
  UIView *root = window.rootViewController.view;
  return (root != nil && root.window == window) ? root : window;
}

UIView *SKOverlayViewForWindow(UIWindow *window)
{
  static char key;
  SKOverlayHostView *host = objc_getAssociatedObject(window, &key);
  UIView *parent = overlay_parent(window);
  if (host == nil) {
    host = [[SKOverlayHostView alloc] initWithFrame:parent.bounds];
    objc_setAssociatedObject(window, &key, host, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
  }
  if (host.superview != parent) {
    host.frame = parent.bounds;
    [parent addSubview:host];
  }
  else if (parent.subviews.lastObject != host) {
    [parent bringSubviewToFront:host];
  }
  if (parent != window) {
    overlay_parent_adopt(parent, host);
  }
  return host;
}

CGRect SKOverlayUsableRect(UIView *overlay)
{
  CGRect usable = UIEdgeInsetsInsetRect(overlay.bounds, overlay.safeAreaInsets);
  if ([overlay isKindOfClass:SKOverlayHostView.class]) {
    const CGRect kb_screen = ((SKOverlayHostView *)overlay).keyboardScreenFrame;
    UIScreen *screen = overlay.window.windowScene.screen;
    if (!CGRectIsNull(kb_screen) && screen) {
      const CGRect kb = [overlay convertRect:kb_screen fromCoordinateSpace:screen.coordinateSpace];
      /* Only a docked keyboard (touching the bottom) takes space; a floating one doesn't. */
      if (CGRectIntersectsRect(kb, overlay.bounds) &&
          CGRectGetMaxY(kb) >= CGRectGetMaxY(overlay.bounds) - 1.0)
      {
        usable.size.height = MAX(0.0, MIN(CGRectGetMaxY(usable), CGRectGetMinY(kb)) -
                                          CGRectGetMinY(usable));
      }
    }
  }
  return CGRectInset(usable, k_margin, k_margin);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Present and dismiss
 * \{ */

/** The transform that puts a view of `frame` over `anchor` (the morph's start and end). */
static CGAffineTransform morph_transform(CGRect frame, CGRect anchor)
{
  const CGFloat sx = MAX(0.04, anchor.size.width / MAX(1.0, frame.size.width));
  const CGFloat sy = MAX(0.04, anchor.size.height / MAX(1.0, frame.size.height));
  CGAffineTransform t = CGAffineTransformMakeTranslation(CGRectGetMidX(anchor) -
                                                             CGRectGetMidX(frame),
                                                         CGRectGetMidY(anchor) -
                                                             CGRectGetMidY(frame));
  return CGAffineTransformScale(t, MIN(sx, 1.0), MIN(sy, 1.0));
}

static UIView *find_first_responder(UIView *view)
{
  if (view.isFirstResponder) {
    return view;
  }
  for (UIView *sub in view.subviews) {
    UIView *found = find_first_responder(sub);
    if (found) {
      return found;
    }
  }
  return nil;
}

/** -=S=- (editors, 12-23, A40) The keyboard goes back to Blender, if nothing else takes it (Blender's
 * window, `GHOST_WindowIOS.mm`, listens by this name). */
static void popover_let_go_of_keys(void)
{
  [[NSNotificationCenter defaultCenter] postNotificationName:@"SharitPopoverLetGoOfKeys" object:nil];
}

static void popover_dismiss(SKPopoverPresentation *p, SKPopoverDismissReason reason, BOOL animated)
{
  if (p.dismissing) {
    return;
  }
  /* Its submenus go first (a submenu belongs to its menu). */
  for (SKPopoverPresentation *q in [g_submenus copy]) {
    if (q.owner == p.content && !q.dismissing) {
      popover_dismiss(q, reason, animated);
    }
  }
  p.dismissing = YES;
  [g_submenus removeObjectIdenticalTo:p];
  if (g_current == p) {
    g_current = nil;
  }
  SKOverlayHostView *host = p.host;
  if (host.current == p) {
    host.current = nil;
  }
  SKPopoverContainer *container = p.container;
  container.userInteractionEnabled = NO;
  container.accessibilityViewIsModal = NO;
  [find_first_responder(container) resignFirstResponder];
  popover_let_go_of_keys();

  /* Tell the owner first: it may present the next popover from its callback. */
  void (^on_dismiss)(SKPopoverDismissReason) = p.onDismiss;
  p.onDismiss = nil;
  if (on_dismiss) {
    on_dismiss(reason);
  }

  UIView *source = p.source;
  if (source && reason != SKPopoverDismissReasonReplaced) {
    UIAccessibilityPostNotification(UIAccessibilityScreenChangedNotification, source);
  }
  if (!animated || window_of(container) == nil) {
    [container removeFromSuperview];
    popover_let_go_of_keys();
    return;
  }
  /* Shrink back into the source (or just fade under Reduce Motion). */
  CGRect anchor = [host sk_anchorFor:p];
  const CGRect frame = CGRectMake(container.center.x - container.bounds.size.width * 0.5,
                                  container.center.y - container.bounds.size.height * 0.5,
                                  container.bounds.size.width,
                                  container.bounds.size.height);
  const BOOL morph = !SKTheme.reduceMotion;
  [UIView animateWithDuration:SKTheme.reduceMotion ? 0.15 : 0.25
                        delay:0.0
       usingSpringWithDamping:1.0
        initialSpringVelocity:0.0
                      options:UIViewAnimationOptionBeginFromCurrentState
                   animations:^{
                     container.alpha = 0.0;
                     if (morph) {
                       container.transform = morph_transform(frame, anchor);
                     }
                   }
                   completion:^(BOOL finished) {
                     [container removeFromSuperview];
                     popover_let_go_of_keys(); /* (The container can hold them until now.) */
                   }];
}

static BOOL (^g_escape_elsewhere)(void) = nil;

/** -=S=- (interface, 12-24) Esc (or Command-period) came to Blender's window with a popover shown:
 * the popover holds the keyboard in its own window only, which is not the key window.
 * `GHOST_WindowIOS.mm` asks by this name before Blender gets the key; the topmost popover closes
 * and says so. */
static void popover_listen_for_escape(void)
{
  static dispatch_once_t once;
  dispatch_once(&once, ^{
    [[NSNotificationCenter defaultCenter]
        addObserverForName:@"SharitEscapePressed"
                    object:nil
                     queue:nil
                usingBlock:^(NSNotification *note) {
                  SKPopoverPresentation *top = g_current;
                  for (SKPopoverPresentation *q in g_submenus) {
                    top = q.dismissing ? top : q; /* (The one opened last.) */
                  }
                  if (top == nil || top.dismissing || top.container.window == nil ||
                      (g_escape_elsewhere && g_escape_elsewhere()))
                  {
                    return;
                  }
                  ((NSMutableDictionary *)note.object)[@"taken"] = @YES;
                  top.container.escapeHandler();
                }];
  });
}

@implementation SKPopover

+ (BOOL (^)(void))escapeElsewhere
{
  return g_escape_elsewhere;
}

+ (void)setEscapeElsewhere:(BOOL (^)(void))elsewhere
{
  g_escape_elsewhere = [elsewhere copy];
}

+ (void)presentContent:(UIView *)content
         preferredSize:(CGSize)size
              fromView:(UIView *)source
             onDismiss:(void (^)(void))on_dismiss
{
  void (^block)(void) = [on_dismiss copy];
  [self presentContent:content
         preferredSize:size
              fromRect:source.bounds
                inView:source
               options:SKPopoverOptionNone
             onDismiss:block ? ^(SKPopoverDismissReason reason) {
               block();
             } :
                               nil];
}

+ (void)presentContent:(UIView *)content
         preferredSize:(CGSize)size
              fromRect:(CGRect)rect
                inView:(UIView *)view
               options:(SKPopoverOptions)options
             onDismiss:(void (^)(SKPopoverDismissReason))on_dismiss
{
  [self sk_presentContent:content
            preferredSize:size
                 fromRect:rect
                   inView:view
                  options:options
             contentPoint:CGPointZero
                onDismiss:on_dismiss];
}

+ (void)presentContent:(UIView *)content
         preferredSize:(CGSize)size
          contentPoint:(CGPoint)content_point
               atPoint:(CGPoint)point
                inView:(UIView *)view
             onDismiss:(void (^)(SKPopoverDismissReason))on_dismiss
{
  [self sk_presentContent:content
            preferredSize:size
                 fromRect:CGRectMake(point.x - 1.0, point.y - 1.0, 2.0, 2.0)
                   inView:view
                  options:SKPopoverOptionUnderPoint
             contentPoint:content_point
                onDismiss:on_dismiss];
}

+ (void)sk_presentContent:(UIView *)content
            preferredSize:(CGSize)size
                 fromRect:(CGRect)rect
                   inView:(UIView *)view
                  options:(SKPopoverOptions)options
             contentPoint:(CGPoint)content_point
                onDismiss:(void (^)(SKPopoverDismissReason))on_dismiss
{
  UIWindow *window = window_of(view);
  if (window == nil) {
    return;
  }
  /* One at a time: a new popover closes the old. */
  if (g_current) {
    popover_dismiss(g_current, SKPopoverDismissReasonReplaced, YES);
  }
  SKOverlayHostView *host = (SKOverlayHostView *)SKOverlayViewForWindow(window);

  SKPopoverPresentation *p = [[SKPopoverPresentation alloc] init];
  p.content = content;
  p.source = view;
  p.sourceRect = rect;
  p.preferredSize = size;
  p.options = options;
  p.contentPoint = content_point;
  p.onDismiss = on_dismiss;
  p.host = host;

  SKPopoverContainer *container = [[SKPopoverContainer alloc] initWithFrame:CGRectZero];
  container.backgroundColor = UIColor.clearColor;
  container.accessibilityViewIsModal = !(options & SKPopoverOptionPassThrough);
  __weak SKPopoverPresentation *weak_p = p;
  container.escapeHandler = ^{
    SKPopoverPresentation *strong_p = weak_p;
    if (strong_p) {
      popover_dismiss(strong_p, SKPopoverDismissReasonEscape, YES);
    }
  };
  p.container = container;

  UIView *holder = container;
  if (!(options & SKPopoverOptionNoGlass)) {
    SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleOverlay
                                                      shape:SKGlassShapeConcentric];
    glass.minimumCornerRadius = k_min_corner;
    glass.frame = container.bounds;
    glass.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
    [container addSubview:glass];
    p.glass = glass;
    holder = glass.contentView;
  }
  [content removeFromSuperview];
  content.frame = holder.bounds;
  content.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  content.transform = CGAffineTransformIdentity;
  [holder addSubview:content];

  host.current = p;
  g_current = p;
  popover_listen_for_escape();
  [host addSubview:container];
  [host layoutIfNeeded];

  const CGRect frame = [host sk_frameFor:p];
  const CGRect anchor = [host sk_anchorFor:p];
  container.bounds = (CGRect){CGPointZero, frame.size};
  container.center = CGPointMake(CGRectGetMidX(frame), CGRectGetMidY(frame));
  [container layoutIfNeeded];

  /* Grow out of the source; under Reduce Motion, cross-fade. */
  container.alpha = 0.0;
  if (!SKTheme.reduceMotion) {
    container.transform = morph_transform(frame, anchor);
  }
  [SKTheme animateArrival:^{ /* (-=S=- interface, 12-23, A8) */
    container.alpha = 1.0;
    container.transform = CGAffineTransformIdentity;
  }
               completion:nil];

  /* Keyboard focus: the content's own field if it took it, else the content, else the
   * container (so Escape works). */
  if (find_first_responder(content) == nil) {
    if (!(content.canBecomeFirstResponder && [content becomeFirstResponder])) {
      [container becomeFirstResponder];
    }
  }
  UIAccessibilityPostNotification(UIAccessibilityScreenChangedNotification, content);
}

+ (void)presentSubmenuContent:(UIView *)content
                preferredSize:(CGSize)size
                   besideRect:(CGRect)rect
                       inView:(UIView *)view
                      ofOwner:(UIView *)owner
                    onDismiss:(void (^)(SKPopoverDismissReason))on_dismiss
{
  UIWindow *window = window_of(view);
  SKPopoverPresentation *owner_p = (g_current && g_current.content == owner) ? g_current : nil;
  for (SKPopoverPresentation *q in g_submenus) {
    if (q.content == owner && !q.dismissing) {
      owner_p = q;
    }
  }
  if (window == nil || owner_p == nil || owner_p.dismissing) {
    if (on_dismiss) {
      on_dismiss(SKPopoverDismissReasonProgrammatic);
    }
    return;
  }
  /* One submenu for an owner: a new one closes the old. */
  for (SKPopoverPresentation *q in [g_submenus copy]) {
    if (q.owner == owner && !q.dismissing) {
      popover_dismiss(q, SKPopoverDismissReasonReplaced, YES);
    }
  }
  if (g_submenus == nil) {
    g_submenus = [NSMutableArray array];
  }
  SKOverlayHostView *host = (SKOverlayHostView *)SKOverlayViewForWindow(window);
  SKPopoverPresentation *p = [[SKPopoverPresentation alloc] init];
  p.content = content;
  p.source = view;
  p.sourceRect = rect;
  p.preferredSize = size;
  p.options = SKPopoverOptionNone;
  p.onDismiss = on_dismiss;
  p.host = host;
  p.owner = owner;
  SKPopoverContainer *container = [[SKPopoverContainer alloc] initWithFrame:CGRectZero];
  container.backgroundColor = UIColor.clearColor;
  container.accessibilityIdentifier = @"menu.submenu";
  __weak SKPopoverPresentation *weak_p = p;
  container.escapeHandler = ^{
    SKPopoverPresentation *strong_p = weak_p;
    if (strong_p) {
      popover_dismiss(strong_p, SKPopoverDismissReasonEscape, YES);
    }
  };
  p.container = container;
  SKGlassView *glass = [[SKGlassView alloc] initWithStyle:SKGlassStyleOverlay
                                                    shape:SKGlassShapeConcentric];
  glass.minimumCornerRadius = k_min_corner;
  glass.frame = container.bounds;
  glass.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  [container addSubview:glass];
  p.glass = glass;
  [content removeFromSuperview];
  content.frame = glass.contentView.bounds;
  content.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  content.transform = CGAffineTransformIdentity;
  [glass.contentView addSubview:content];
  [g_submenus addObject:p];
  [host addSubview:container];
  [host layoutIfNeeded];
  const CGRect frame = [host sk_submenuFrameFor:p];
  const CGRect anchor = [host sk_anchorFor:p];
  container.bounds = (CGRect){CGPointZero, frame.size};
  container.center = CGPointMake(CGRectGetMidX(frame), CGRectGetMidY(frame));
  [container layoutIfNeeded];
  /* It grows out of its row; under Reduce Motion, a cross-fade. */
  container.alpha = 0.0;
  if (!SKTheme.reduceMotion) {
    container.transform = morph_transform(frame, anchor);
  }
  [SKTheme animateArrival:^{ /* (-=S=- interface, 12-23, A8) */
    container.alpha = 1.0;
    container.transform = CGAffineTransformIdentity;
  }
               completion:nil];
  UIAccessibilityPostNotification(UIAccessibilityLayoutChangedNotification, content);
}

+ (void)dismissContent:(UIView *)content animated:(BOOL)animated
{
  if (g_current && g_current.content == content) {
    popover_dismiss(g_current, SKPopoverDismissReasonProgrammatic, animated);
    return;
  }
  for (SKPopoverPresentation *q in [g_submenus copy]) {
    if (q.content == content && !q.dismissing) {
      popover_dismiss(q, SKPopoverDismissReasonProgrammatic, animated);
    }
  }
}

+ (NSArray<UIView *> *)submenuContents
{
  NSMutableArray<UIView *> *out = [NSMutableArray array];
  for (SKPopoverPresentation *q in g_submenus) {
    if (!q.dismissing && q.content) {
      [out addObject:q.content];
    }
  }
  return out;
}

+ (void)dismissCurrentAnimated:(BOOL)animated
{
  if (g_current) {
    popover_dismiss(g_current, SKPopoverDismissReasonProgrammatic, animated);
  }
}

+ (void)setCurrentPreferredSize:(CGSize)size animated:(BOOL)animated
{
  SKPopoverPresentation *p = g_current;
  if (p == nil || CGSizeEqualToSize(p.preferredSize, size)) {
    return;
  }
  p.preferredSize = size;
  [p.host sk_placeCurrentAnimated:animated];
}

+ (CGSize)currentPreferredSize
{
  return g_current ? g_current.preferredSize : CGSizeZero;
}

+ (UIView *)currentContent
{
  return g_current.content;
}

+ (UIView *)currentSurface
{
  return g_current.glass;
}

@end

/** \} */
