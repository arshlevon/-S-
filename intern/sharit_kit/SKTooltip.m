/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 */

#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>

#import "SKButton.h"
#import "SKControl.h"
#import "SKGlass.h"
#import "SKLabel.h"
#import "SKOverlayList.h"
#import "SKPopover.h"
#import "SKTheme.h"
#import "SKTooltip.h"

#if !__has_feature(objc_arc)
#  error "sharit_kit must be compiled with -fobjc-arc"
#endif

static const CGFloat k_tip_max_width = 360.0;
static const CGFloat k_tip_min_width = 120.0;
static const CGFloat k_tip_pad = 10.0;
static const CGFloat k_tip_gap = 6.0;

static NSTimeInterval g_delay = 0.5;

@implementation SKTooltipContent

+ (instancetype)contentWithTitle:(NSString *)title description:(NSString *)text
{
  SKTooltipContent *c = [[SKTooltipContent alloc] init];
  c.title = title ?: @"";
  c.text = text;
  return c;
}

@end

/* -------------------------------------------------------------------- */
/** \name The tooltip view
 * \{ */

@interface SKTooltipView : SKGlassView
@property(nonatomic, weak) UIView *owner;
- (instancetype)initWithContent:(SKTooltipContent *)content traits:(UITraitCollection *)traits;
- (CGSize)sk_fittingSize;
- (NSString *)sk_text;
@end

@implementation SKTooltipView {
  BOOL _fits_title;
  UIStackView *_stack;
  NSArray<UILabel *> *_labels;
}

static UILabel *tip_label(NSString *text, UIFont *font, UIColor *color)
{
  UILabel *l = [[UILabel alloc] init];
  l.text = text;
  l.font = font;
  l.textColor = color;
  l.numberOfLines = 0;
  return l;
}

- (instancetype)initWithContent:(SKTooltipContent *)content traits:(UITraitCollection *)traits
{
  if (!(self = [super initWithStyle:SKGlassStyleOverlay shape:SKGlassShapeConcentric])) {
    return nil;
  }
  _fits_title = content.fitsTitle;
  self.minimumCornerRadius = 12.0;
  self.userInteractionEnabled = NO; /* Never takes a touch. */
  self.isAccessibilityElement = NO;
  self.accessibilityElementsHidden = YES; /* VoiceOver reads the hint instead. */

  NSMutableArray<UILabel *> *labels = [NSMutableArray array];
  _stack = [[UIStackView alloc] init];
  _stack.axis = UILayoutConstraintAxisVertical;
  _stack.spacing = 4.0;
  _stack.alignment = UIStackViewAlignmentLeading;
  _stack.translatesAutoresizingMaskIntoConstraints = NO;
  [self.contentView addSubview:_stack];
  [NSLayoutConstraint activateConstraints:@[
    [_stack.leadingAnchor constraintEqualToAnchor:self.contentView.leadingAnchor
                                         constant:k_tip_pad],
    [_stack.trailingAnchor constraintEqualToAnchor:self.contentView.trailingAnchor
                                          constant:-k_tip_pad],
    [_stack.topAnchor constraintEqualToAnchor:self.contentView.topAnchor constant:k_tip_pad - 2],
    [_stack.bottomAnchor constraintEqualToAnchor:self.contentView.bottomAnchor
                                        constant:-(k_tip_pad - 2)],
  ]];

  if (content.title.length) {
    [labels addObject:tip_label(content.title,
                                [SKTheme titleFontForTraits:traits],
                                SKTheme.labelPrimary)];
  }
  if (content.text.length) {
    [labels addObject:tip_label(content.text,
                                [SKTheme smallFontForTraits:traits],
                                SKTheme.labelSecondary)];
  }
  for (NSString *note in content.notes) {
    [labels addObject:tip_label(note, [SKTheme smallFontForTraits:traits], SKTheme.labelSecondary)];
  }
  if (content.disabledReason.length) {
    [labels addObject:tip_label(content.disabledReason,
                                [SKTheme smallFontForTraits:traits],
                                SKTheme.statusError)];
  }
  if (content.shortcut.length && SKHardwareKeyboardAttached()) {
    NSString *s = [NSString stringWithFormat:NSLocalizedString(@"Shortcut: %@", nil),
                                             content.shortcut];
    [labels addObject:tip_label(s, [SKTheme smallFontForTraits:traits], SKTheme.labelSecondary)];
  }
  if (content.pythonPath.length) {
    UILabel *py = tip_label(content.pythonPath,
                            [SKTheme monoFontForTraits:traits],
                            SKTheme.labelTertiary);
    py.lineBreakMode = NSLineBreakByCharWrapping;
    [labels addObject:py];
  }
  for (UILabel *l in labels) {
    [_stack addArrangedSubview:l];
  }
  _labels = labels;
  if (content.image) {
    UIImageView *image = [[UIImageView alloc] initWithImage:content.image];
    image.contentMode = UIViewContentModeScaleAspectFit;
    image.layer.cornerRadius = 6.0;
    image.layer.cornerCurve = kCACornerCurveContinuous;
    image.clipsToBounds = YES;
    const CGSize s = content.image.size;
    const CGFloat side = 128.0 * [SKTheme scaleForTraits:traits];
    const CGFloat f = side / MAX(1.0, MAX(s.width, s.height));
    [NSLayoutConstraint activateConstraints:@[
      [image.widthAnchor constraintEqualToConstant:round(s.width * f)],
      [image.heightAnchor constraintEqualToConstant:round(s.height * f)],
    ]];
    [_stack addArrangedSubview:image];
  }
  return self;
}

- (NSString *)sk_text
{
  return [[_labels valueForKey:@"text"] componentsJoinedByString:@"\n"];
}

- (CGSize)sk_fittingSize
{
  /* As wide as the longest line needs, up to the maximum; then as tall as the wrapped text. */
  CGFloat width = _fits_title ? 0.0 : k_tip_min_width;
  for (UILabel *l in _labels) {
    const CGFloat w = [l.text sizeWithAttributes:@{NSFontAttributeName : l.font}].width;
    width = MAX(width, ceil(w) + 2.0 * k_tip_pad);
  }
  for (UIView *v in _stack.arrangedSubviews) {
    if ([v isKindOfClass:UIImageView.class]) {
      width = MAX(width, [v systemLayoutSizeFittingSize:UILayoutFittingCompressedSize].width +
                             2.0 * k_tip_pad);
    }
  }
  width = MIN(width, k_tip_max_width);
  for (UILabel *l in _labels) {
    l.preferredMaxLayoutWidth = width - 2.0 * k_tip_pad;
  }
  const CGSize fit = [self systemLayoutSizeFittingSize:CGSizeMake(width, 0)
                         withHorizontalFittingPriority:UILayoutPriorityRequired
                               verticalFittingPriority:UILayoutPriorityFittingSizeLevel];
  return CGSizeMake(width, ceil(fit.height));
}

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name Hover
 * \{ */

@interface SKTooltipHover : UIHoverGestureRecognizer <UIGestureRecognizerDelegate>
@property(nonatomic, copy) SKTooltipProvider provider;
@property(nonatomic, strong) UILongPressGestureRecognizer *touchWatcher;
@property(nonatomic, strong) NSTimer *timer;
@end

@implementation SKTooltipHover

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)a
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)b
{
  return YES;
}

@end

static SKTooltipView *g_tip = nil;
static char k_hover_key;

/* -------------------------------------------------------------------- */
/** \name The window's watcher (-=S=- editors, 12-23, 1.06 M8)
 * \{ */

/** A window's pointer: its hovers, presses and scrolls. It never takes any of them. */
@interface SKTooltipWatcher : NSObject <UIGestureRecognizerDelegate>
@end

static BOOL g_enabled = YES;
static char k_watcher_key;
/** The control the pointer is on and where, the wait for its tooltip, the look whether the shown one
 * still has its control under the pointer, and when the last one went. */
static __weak UIControl *g_under = nil;
static __weak UIWindow *g_window = nil;
static CGPoint g_point;
static NSTimer *g_rest = nil, *g_look = nil;
static NSTimeInterval g_last_shown = 0.0;
/** The tooltip a resting pointer brought up (not a hint the app shows itself, which is left alone). */
static __weak SKTooltipView *g_pointer_tip = nil;

@implementation SKTooltipWatcher

- (BOOL)gestureRecognizer:(UIGestureRecognizer *)a
    shouldRecognizeSimultaneouslyWithGestureRecognizer:(UIGestureRecognizer *)b
{
  return YES;
}

- (void)hovered:(UIHoverGestureRecognizer *)hover
{
  UIWindow *window = (UIWindow *)hover.view;
  if (hover.state == UIGestureRecognizerStateBegan ||
      hover.state == UIGestureRecognizerStateChanged)
  {
    /* (Its `allowedTouchTypes` lets a pointer's hover through only; the height is the second
     * look, as GHOST tells a hovering Pencil.) */
    [SKTooltip pointerAt:[hover locationInView:window]
                inWindow:window
                    type:UITouchTypeIndirectPointer
                  height:hover.zOffset];
  }
  else {
    [SKTooltip pointerGone];
  }
}

- (void)pressed:(UIGestureRecognizer *)press
{
  if (press.state == UIGestureRecognizerStateBegan) {
    [SKTooltip pointerGone];
  }
}

@end

/** Whether `text` can be read on `view` already. */
static BOOL shows_text(UIView *view, NSString *text)
{
  for (UIView *v in view.subviews) {
    if (v.hidden || v.alpha < 0.05) {
      continue;
    }
    if ([v isKindOfClass:UILabel.class] && v.bounds.size.width > 1.0 &&
        [((UILabel *)v).text isEqualToString:text])
    {
      return YES;
    }
    if (shows_text(v, text)) {
      return YES;
    }
  }
  return NO;
}

/** A control's tooltip text: the kit's `tooltip`, or a UIKit control's `toolTip` (the list's
 * toggles, the color picker's eyedropper), whose own interaction gives way so none shows twice. */
static NSString *tooltip_of(UIControl *control)
{
  if ([control isKindOfClass:SKControl.class]) {
    NSString *text = ((SKControl *)control).tooltip;
    if (text.length > 0) {
      return text;
    }
    /* An icon with no text of its own (the eye, a lock, a keyframe dot): the name VoiceOver
     * reads, when the control doesn't show it. */
    const BOOL icon = [control isKindOfClass:SKButton.class] ||
                      [control isKindOfClass:SKDecorator.class];
    NSString *name = icon ? control.accessibilityLabel : nil;
    return name.length > 0 && !shows_text(control, name) ? name : nil;
  }
  if (control.toolTip.length > 0) {
    control.toolTipInteraction.enabled = NO;
  }
  return control.toolTip;
}

/** The control with a tooltip at `point`: the one that would take a press there. */
static UIControl *control_at(UIWindow *window, CGPoint point)
{
  for (UIView *v = [window hitTest:point withEvent:nil]; v != nil; v = v.superview) {
    if ([v isKindOfClass:UIControl.class] && tooltip_of((UIControl *)v).length > 0) {
      return (UIControl *)v;
    }
  }
  return nil;
}

/** What a control's tooltip says: its name, and Blender's description when that is more. Nil when
 * the control shows its name itself and there is no more to say. */
static SKTooltipContent *content_of(UIControl *control)
{
  NSString *name = control.accessibilityLabel, *text = tooltip_of(control);
  if (name.length == 0 || [name isEqualToString:text]) {
    if (shows_text(control, text)) {
      return nil;
    }
    SKTooltipContent *alone = [SKTooltipContent contentWithTitle:text description:nil];
    alone.fitsTitle = YES;
    return alone;
  }
  return [SKTooltipContent contentWithTitle:name description:text];
}

/** \} */

@implementation SKTooltip

+ (NSTimeInterval)delay
{
  return g_delay;
}

+ (void)setDelay:(NSTimeInterval)delay
{
  g_delay = MAX(0.0, delay);
}

+ (void)attachToView:(UIView *)view provider:(SKTooltipProvider)provider
{
  [self detachFromView:view];
  for (id<UIInteraction> interaction in view.interactions) {
    if ([(NSObject *)interaction isKindOfClass:UIToolTipInteraction.class]) {
      ((UIToolTipInteraction *)interaction).enabled = NO;
    }
  }
  SKTooltipHover *hover = [[SKTooltipHover alloc] initWithTarget:self
                                                          action:@selector(sk_hover:)];
  hover.provider = provider;
  hover.delegate = hover;
  [view addGestureRecognizer:hover];

  /* Any touch on the view (a click, a Pencil tap) hides the tooltip, as in Blender. It never
   * blocks the touch. */
  UILongPressGestureRecognizer *watcher = [[UILongPressGestureRecognizer alloc]
      initWithTarget:self
              action:@selector(sk_touched:)];
  watcher.minimumPressDuration = 0.0;
  watcher.cancelsTouchesInView = NO;
  watcher.delaysTouchesBegan = NO;
  watcher.delaysTouchesEnded = NO;
  watcher.delegate = hover;
  [view addGestureRecognizer:watcher];
  hover.touchWatcher = watcher;
  objc_setAssociatedObject(view, &k_hover_key, hover, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
}

+ (void)detachFromView:(UIView *)view
{
  SKTooltipHover *hover = objc_getAssociatedObject(view, &k_hover_key);
  if (hover == nil) {
    return;
  }
  [hover.timer invalidate];
  [view removeGestureRecognizer:hover.touchWatcher];
  [view removeGestureRecognizer:hover];
  objc_setAssociatedObject(view, &k_hover_key, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
  if (g_tip.owner == view) {
    [self hideAnimated:NO];
  }
}

+ (void)sk_hover:(SKTooltipHover *)hover
{
  UIView *view = hover.view;
  switch (hover.state) {
    case UIGestureRecognizerStateBegan: {
      [hover.timer invalidate];
      __weak SKTooltipHover *weak_hover = hover;
      hover.timer = [NSTimer scheduledTimerWithTimeInterval:g_delay
                                                    repeats:NO
                                                      block:^(NSTimer *timer) {
                                                        SKTooltipHover *h = weak_hover;
                                                        UIView *v = h.view;
                                                        SKTooltipContent *c = h.provider ?
                                                                                  h.provider() :
                                                                                  nil;
                                                        if (v.window && c) {
                                                          [SKTooltip showContent:c forView:v];
                                                        }
                                                      }];
      break;
    }
    case UIGestureRecognizerStateChanged:
      break;
    default:
      [hover.timer invalidate];
      hover.timer = nil;
      if (g_tip.owner == view) {
        [self hideAnimated:YES];
      }
      break;
  }
}

+ (void)sk_touched:(UILongPressGestureRecognizer *)watcher
{
  if (watcher.state != UIGestureRecognizerStateBegan) {
    return;
  }
  SKTooltipHover *hover = objc_getAssociatedObject(watcher.view, &k_hover_key);
  [hover.timer invalidate];
  hover.timer = nil;
  [self hideAnimated:YES];
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Show and hide
 * \{ */

+ (void)watchWindow:(UIWindow *)window
{
  if (window == nil || objc_getAssociatedObject(window, &k_watcher_key) != nil) {
    return;
  }
  SKTooltipWatcher *watcher = [[SKTooltipWatcher alloc] init];
  objc_setAssociatedObject(window, &k_watcher_key, watcher, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
  static dispatch_once_t once;
  dispatch_once(&once, ^{
    /* A hardware key, any: Blender's window says so (`GHOST_WindowIOS.mm`, `ghostKey:`). */
    [NSNotificationCenter.defaultCenter addObserverForName:@"SharitKeyPressed"
                                                    object:nil
                                                     queue:nil
                                                usingBlock:^(NSNotification *) {
                                                  [SKTooltip pointerGone];
                                                }];
  });
  UIHoverGestureRecognizer *hover = [[UIHoverGestureRecognizer alloc]
      initWithTarget:watcher
              action:@selector(hovered:)];
  hover.allowedTouchTypes = @[ @(UITouchTypeIndirectPointer) ];
  UILongPressGestureRecognizer *press = [[UILongPressGestureRecognizer alloc]
      initWithTarget:watcher
              action:@selector(pressed:)];
  press.minimumPressDuration = 0.0;
  UIPanGestureRecognizer *scroll = [[UIPanGestureRecognizer alloc]
      initWithTarget:watcher
              action:@selector(pressed:)];
  scroll.allowedTouchTypes = @[];
  scroll.allowedScrollTypesMask = UIScrollTypeMaskAll;
  for (UIGestureRecognizer *g in @[ hover, press, scroll ]) {
    g.delegate = watcher;
    g.cancelsTouchesInView = NO;
    g.delaysTouchesBegan = NO;
    g.delaysTouchesEnded = NO;
    [window addGestureRecognizer:g];
  }
}

+ (BOOL)enabled
{
  return g_enabled;
}

+ (void)setEnabled:(BOOL)enabled
{
  if (g_enabled != enabled) {
    g_enabled = enabled;
    if (!enabled) {
      [self pointerGone];
    }
  }
}

+ (void)pointerAt:(CGPoint)point
         inWindow:(UIWindow *)window
             type:(UITouchType)type
           height:(CGFloat)height
{
  if (type != UITouchTypeIndirectPointer || height > 0.0) {
    return;
  }
  g_window = window;
  g_point = point;
  UIControl *control = g_enabled ? control_at(window, point) : nil;
  if (control != nil && g_tip != nil && g_tip.owner == control) {
    return; /* (Still on it: the tooltip stays.) */
  }
  const NSTimeInterval now = CACurrentMediaTime();
  if (g_tip != nil && g_tip == g_pointer_tip) {
    g_last_shown = now;
    [self hideAnimated:YES];
  }
  g_under = control;
  [g_rest invalidate];
  g_rest = nil;
  if (control == nil) {
    return;
  }
  /* The next control's comes quickly after one was just read, as Blender's do (0.1 s). */
  const NSTimeInterval wait = now - g_last_shown < 0.3 ? MIN(0.1, g_delay) : g_delay;
  g_rest = [NSTimer
      scheduledTimerWithTimeInterval:wait
                             repeats:NO
                               block:^(NSTimer *) {
                                 g_rest = nil;
                                 UIControl *c = g_under;
                                 SKTooltipContent *tip = (c.window && g_enabled) ? content_of(c) :
                                                                                   nil;
                                 if (tip && control_at(g_window, g_point) == c) {
                                   [SKTooltip showContent:tip forView:c];
                                   g_pointer_tip = g_tip;
                                   [SKTooltip sk_lookAgain];
                                 }
                               }];
}

/** While a tooltip shows: gone when its control isn't under the pointer any more though the pointer
 * rests (a popover or a menu opened over it by a key, the list scrolled, the control went). */
+ (void)sk_lookAgain
{
  [g_look invalidate];
  g_look = [NSTimer scheduledTimerWithTimeInterval:0.1
                                           repeats:YES
                                             block:^(NSTimer *timer) {
                                               UIView *owner = g_tip.owner;
                                               if (g_tip == nil || g_tip != g_pointer_tip) {
                                                 [timer invalidate];
                                               }
                                               else if (owner == nil || g_window == nil ||
                                                        control_at(g_window, g_point) != owner)
                                               {
                                                 [SKTooltip pointerGone];
                                               }
                                             }];
}

+ (void)pointerGone
{
  [g_rest invalidate];
  g_rest = nil;
  [g_look invalidate];
  g_look = nil;
  g_under = nil;
  g_last_shown = 0.0;
  if (g_tip != nil && g_tip == g_pointer_tip) {
    [self hideAnimated:YES];
  }
}

+ (NSString *)shownTextForCheck
{
  return g_tip ? [g_tip sk_text] : @"";
}

+ (void)showContent:(SKTooltipContent *)content forView:(UIView *)view
{
  if (view.window == nil) {
    return;
  }
  [self hideAnimated:NO];
  UIView *overlay = SKOverlayViewForWindow(view.window);
  UITraitCollection *traits = view.traitCollection;
  SKTooltipView *tip = [[SKTooltipView alloc] initWithContent:content traits:traits];
  tip.owner = view;
  [tip sk_setDensity:[SKTheme densityForTraits:traits]];
  [tip sk_setScale:[SKTheme scaleForTraits:traits]];
  const CGSize size = [tip sk_fittingSize];

  /* Below the view, left edges lined up (Blender's placement), else above; kept on screen. */
  const CGRect usable = SKOverlayUsableRect(overlay);
  const CGRect anchor = [overlay convertRect:view.bounds fromView:view];
  CGRect frame = CGRectMake(CGRectGetMinX(anchor), CGRectGetMaxY(anchor) + k_tip_gap,
                            MIN(size.width, usable.size.width), size.height);
  if (CGRectGetMaxY(frame) > CGRectGetMaxY(usable)) {
    frame.origin.y = CGRectGetMinY(anchor) - k_tip_gap - size.height;
  }
  frame.origin.x = MAX(CGRectGetMinX(usable),
                       MIN(frame.origin.x, CGRectGetMaxX(usable) - frame.size.width));
  frame.origin.y = MAX(CGRectGetMinY(usable),
                       MIN(frame.origin.y, CGRectGetMaxY(usable) - frame.size.height));
  tip.frame = frame;
  tip.alpha = 0.0;
  [overlay addSubview:tip];
  g_tip = tip;
  [UIView animateWithDuration:0.15
                   animations:^{
                     tip.alpha = 1.0;
                   }];
}

+ (void)hideAnimated:(BOOL)animated
{
  SKTooltipView *tip = g_tip;
  g_tip = nil;
  if (tip == nil) {
    return;
  }
  if (!animated) {
    [tip removeFromSuperview];
    return;
  }
  [UIView animateWithDuration:0.12
      animations:^{
        tip.alpha = 0.0;
      }
      completion:^(BOOL finished) {
        [tip removeFromSuperview];
      }];
}

+ (NSString *)headerTextForContent:(SKTooltipContent *)content
{
  NSMutableArray<NSString *> *lines = [NSMutableArray array];
  if (content.title.length) {
    [lines addObject:content.title];
  }
  NSString *rest = [self sk_subtitleForContent:content];
  if (rest.length) {
    [lines addObject:rest];
  }
  return [lines componentsJoinedByString:@"\n"];
}

+ (NSString *)sk_subtitleForContent:(SKTooltipContent *)content
{
  NSMutableArray<NSString *> *lines = [NSMutableArray array];
  if (content.text.length) {
    [lines addObject:content.text];
  }
  if (content.disabledReason.length) {
    [lines addObject:content.disabledReason];
  }
  if (content.pythonPath.length) {
    [lines addObject:content.pythonPath];
  }
  return [lines componentsJoinedByString:@"\n"];
}

+ (UIMenu *)menuWithContent:(SKTooltipContent *)content
                   children:(NSArray<UIMenuElement *> *)children
{
  UIMenu *menu = [UIMenu menuWithTitle:content.title ?: @""
                                 image:nil
                            identifier:nil
                               options:0
                              children:children];
  menu.subtitle = [self sk_subtitleForContent:content];
  return menu;
}

@end

/** \} */
