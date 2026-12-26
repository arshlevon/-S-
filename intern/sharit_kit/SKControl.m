/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 */

#import "SKControl.h"
#import "SKGlass.h"
#import "SKPanel.h"
#import "SKTooltip.h"

#import <objc/runtime.h>

#if !__has_feature(objc_arc)
#  error "sharit_kit must be compiled with -fobjc-arc"
#endif

@interface SKControl () <UIContextMenuInteractionDelegate, UIPointerInteractionDelegate>
@end

@implementation SKControl {
  UIContextMenuInteraction *_menu_interaction;
  BOOL _has_touch;
  /** The accessibility label set on the control (#accessibilityLabel). */
  NSString *_set_label;
}

/* -=S=- (interface, 12-11) The label set on the control, and for a kit control that names itself
 * (its own `accessibilityLabel`, asking here first: a button's title, a field's label) nothing
 * else. UIKit's own answer is not passed on to those: with accessibility switched on, UIKit makes
 * a label from the subviews, the icon's image name first ("WORKSPACE, Layout" for the workspace
 * button, "ADD, Add Modifier"), which VoiceOver would say in place of the title, and which hid
 * those buttons from every test that finds them by their text (run 62, on every bench copy from
 * 17:18). A control that doesn't name itself keeps UIKit's answer. */
- (void)setAccessibilityLabel:(NSString *)accessibilityLabel
{
  _set_label = [accessibilityLabel copy];
  [super setAccessibilityLabel:accessibilityLabel];
}

- (NSString *)accessibilityLabel
{
  if (_set_label.length) {
    return _set_label;
  }
  const BOOL names_itself = [self methodForSelector:@selector(accessibilityLabel)] !=
                            [SKControl instanceMethodForSelector:@selector(accessibilityLabel)];
  return names_itself ? nil : [super accessibilityLabel];
}

- (instancetype)initWithFrame:(CGRect)frame
{
  if (!(self = [super initWithFrame:frame])) {
    return nil;
  }
  self.isAccessibilityElement = YES;
  [self sk_registerForKitTraitChanges:@selector(sk_traitsDidChange)];
  [self addInteraction:[[UIPointerInteraction alloc] initWithDelegate:self]];
  return self;
}

- (void)sk_traitsDidChange
{
  [self invalidateIntrinsicContentSize];
  [self setNeedsLayout];
  [self setNeedsDisplay];
}

- (void)setPropertyState:(SKPropertyState)propertyState
{
  if (_propertyState == propertyState) {
    return;
  }
  _propertyState = propertyState;
  [self sk_traitsDidChange];
}

- (UIColor *)stateTint
{
  return [SKTheme tintForState:_propertyState selected:(self.highlighted || self.selected)];
}

- (CGFloat)sk_contentAlpha
{
  if (!self.enabled) {
    return 0.35;
  }
  if (_propertyState & (SKPropertyStateInactive | SKPropertyStateSearchMiss)) {
    return 0.5;
  }
  return 1.0;
}

- (void)setEnabled:(BOOL)enabled
{
  [super setEnabled:enabled];
  [self sk_traitsDidChange];
}

- (CGFloat)sk_fittingWidth
{
  const CGFloat w = self.intrinsicContentSize.width;
  return (w > 0.0 && w != UIViewNoIntrinsicMetric) ? ceil(w) : 0.0;
}

/** (editors, 12-07: F5 "cut") A property row lays its control out by frames and decides from the
 * control's content whether the label goes above it: when the content changes (a pull-down's
 * value, a data-block's name), the row holding it (the control, or a stack of controls) lays out
 * again. */
- (void)invalidateIntrinsicContentSize
{
  [super invalidateIntrinsicContentSize];
  UIView *v = self.superview;
  for (int depth = 0; v != nil && depth < 3; depth++, v = v.superview) {
    if ([v isKindOfClass:[SKPropertyRow class]]) {
      [v setNeedsLayout];
      break;
    }
  }
}

/* -------------------------------------------------------------------- */
/* Hit area. */

- (BOOL)pointInside:(CGPoint)point withEvent:(UIEvent *)event
{
  if (self.hidden || self.alpha < 0.01) {
    return NO;
  }
  const CGSize size = self.bounds.size;
  const CGFloat min = SKTheme.minimumHitSize;
  const CGFloat dx = MAX(0.0, (min - size.width) * 0.5);
  const CGFloat dy = MAX(0.0, (min - size.height) * 0.5);
  CGRect hit = CGRectInset(self.bounds, -dx, -dy);
  hit = UIEdgeInsetsInsetRect(hit,
                              UIEdgeInsetsMake(-_extraHitInsets.top,
                                               -_extraHitInsets.left,
                                               -_extraHitInsets.bottom,
                                               -_extraHitInsets.right));
  return CGRectContainsPoint(hit, point);
}

/* -------------------------------------------------------------------- */
/* Touch tracking (location for haptics). */

- (BOOL)beginTrackingWithTouch:(UITouch *)touch withEvent:(UIEvent *)event
{
  /* -=S=- (editors, 12-22, 1.06 M4/M6; the checklist's line 7) A mouse's right or middle button
   * is no click on a control: it is the control's context menu (its interaction takes the
   * secondary click), or nothing. The master's rule as Blender's window has it: the secondary or
   * the third held is never the primary as well (UIKit sets the primary with them). */
  if (touch.type == UITouchTypeIndirectPointer &&
      (event.buttonMask & (UIEventButtonMaskSecondary | UIEventButtonMaskForButtonNumber(3))))
  {
    return NO;
  }
  _lastTouchLocation = [touch locationInView:self];
  _has_touch = YES;
  return [super beginTrackingWithTouch:touch withEvent:event];
}

- (BOOL)continueTrackingWithTouch:(UITouch *)touch withEvent:(UIEvent *)event
{
  _lastTouchLocation = [touch locationInView:self];
  return [super continueTrackingWithTouch:touch withEvent:event];
}

- (void)sk_playHaptic:(SKHapticEvent)event
{
  const CGPoint p = _has_touch ? _lastTouchLocation :
                                 CGPointMake(CGRectGetMidX(self.bounds),
                                             CGRectGetMidY(self.bounds));
  [SKHaptics play:event inView:self at:p];
}

- (SKModifierFlags)sk_modifiersForEvent:(UIEvent *)event
{
  return [SKModifiers.shared flagsForEvent:event];
}

/* -------------------------------------------------------------------- */
/* Tooltip and context menu. */

- (void)setTooltip:(NSString *)tooltip
{
  _tooltip = [tooltip copy];
  /* -=S=- (editors, 12-23, 1.06 M8) Shown by the kit's own tooltip when a pointer rests here
   * (`SKTooltip`, #watchWindow:). Apple's interaction, used until now, is for macOS and visionOS. */
  if (_tooltip.length) {
    [SKTooltip watchWindow:self.window];
  }
  self.accessibilityHint = _tooltip;
}

- (void)didMoveToWindow
{
  [super didMoveToWindow];
  if (_tooltip.length) { /* -=S=- (editors, 12-23, M8) */
    [SKTooltip watchWindow:self.window];
  }
}

- (void)setContextMenuProvider:(SKContextMenuProvider)provider
{
  _contextMenuProvider = [provider copy];
  if (_contextMenuProvider && _menu_interaction == nil) {
    _menu_interaction = [[UIContextMenuInteraction alloc] initWithDelegate:self];
    [self addInteraction:_menu_interaction];
  }
  else if (_contextMenuProvider == nil && _menu_interaction) {
    [self removeInteraction:_menu_interaction];
    _menu_interaction = nil;
  }
}

- (UIContextMenuConfiguration *)contextMenuInteraction:(UIContextMenuInteraction *)interaction
                        configurationForMenuAtLocation:(CGPoint)location
{
  if (_contextMenuProvider == nil) {
    return nil;
  }
  /* Built now, so a provider that returns nil means no menu at all (a hold on an empty color
   * ramp track adds a stop instead). The tooltip text heads the menu, since a finger can't
   * hover. */
  UIMenu *menu = _contextMenuProvider(self);
  if (menu == nil) {
    return nil;
  }
  if (_tooltip.length && menu.title.length == 0) {
    menu = [UIMenu menuWithTitle:_tooltip
                           image:nil
                      identifier:nil
                         options:UIMenuOptionsDisplayInline
                        children:menu.children];
  }
  return [UIContextMenuConfiguration
      configurationWithIdentifier:nil
                  previewProvider:nil
                   actionProvider:^UIMenu *(NSArray<UIMenuElement *> *suggested) {
                     return menu;
                   }];
}

/* -------------------------------------------------------------------- */
/* Pointer (trackpad, Pencil hover). */

/* -=S=- (usd, 12-24, A47) The region is what a touch would take (#pointInside:withEvent:), so
 * neighbours in a bar leave no gap where the highlight goes out; a control in parts has one for
 * each part. */
- (UIPointerRegion *)pointerInteraction:(UIPointerInteraction *)interaction
                       regionForRequest:(UIPointerRegionRequest *)request
                          defaultRegion:(UIPointerRegion *)defaultRegion
{
  UIView *part = [self sk_pointerPartAt:request.location];
  if (part != self) {
    return [UIPointerRegion regionWithRect:[self convertRect:part.bounds fromView:part]
                                identifier:nil];
  }
  const CGSize size = self.bounds.size;
  const CGFloat min = SKTheme.minimumHitSize;
  return [UIPointerRegion
      regionWithRect:CGRectInset(self.bounds,
                                 -MAX(0.0, (min - size.width) * 0.5),
                                 -MAX(0.0, (min - size.height) * 0.5))
          identifier:nil];
}

- (UIPointerStyle *)pointerInteraction:(UIPointerInteraction *)interaction
                        styleForRegion:(UIPointerRegion *)region
{
  if (!self.enabled) {
    return nil;
  }
  UIView *part = [self sk_pointerPartAt:CGPointMake(CGRectGetMidX(region.rect),
                                                    CGRectGetMidY(region.rect))];
  return SKPointerStyleFor(part,
                           [self sk_pointerEffect],
                           [self sk_pointerRectOf:part],
                           [self sk_pointerCornerRadiusOf:part]);
}

- (SKPointerEffect)sk_pointerEffect
{
  const CGSize size = self.bounds.size;
  return (size.width <= 48.0 && size.height <= 48.0) ? SKPointerEffectHighlight :
                                                       SKPointerEffectHover;
}

- (UIView *)sk_pointerPartAt:(CGPoint)point
{
  return self;
}

- (CGRect)sk_pointerRectOf:(UIView *)part
{
  return part.bounds;
}

- (CGFloat)sk_pointerCornerRadiusOf:(UIView *)part
{
  return SKTheme.fieldCornerRadius;
}

- (BOOL)sk_inGlassGroup
{
  for (UIView *v = self.superview; v != nil; v = v.superview) {
    if ([v isKindOfClass:SKGlassView.class]) {
      return YES;
    }
  }
  return NO;
}

@end

UIPointerStyle *SKPointerStyleFor(UIView *view, SKPointerEffect effect, CGRect rect, CGFloat radius)
{
  /* -=S=- (interface, 12-22) UIKit raises on a preview of a view in no window
   * (UITargetedPreview.m:47), which ends the app: no style then, the system's plain pointer. */
  if (effect == SKPointerEffectNone || view.window == nil || view.superview == nil ||
      CGRectIsEmpty(rect))
  {
    return nil;
  }
  if (effect == SKPointerEffectBeam) {
    UIPointerShape *beam = [UIPointerShape beamWithPreferredLength:MIN(rect.size.height * 0.7, 24.0)
                                                              axis:UIAxisVertical];
    return [UIPointerStyle styleWithShape:beam constrainedAxes:UIAxisVertical];
  }
  radius = MAX(0.0, MIN(radius, MIN(rect.size.width, rect.size.height) * 0.5));
  UIPreviewParameters *params = [[UIPreviewParameters alloc] init];
  params.backgroundColor = UIColor.clearColor;
  params.visiblePath = [UIBezierPath bezierPathWithRoundedRect:rect cornerRadius:radius];
  UITargetedPreview *preview = [[UITargetedPreview alloc] initWithView:view parameters:params];
  if (effect == SKPointerEffectHover) {
    UIPointerHoverEffect *hover = [UIPointerHoverEffect effectWithPreview:preview];
    hover.preferredTintMode = UIPointerEffectTintModeOverlay;
    hover.prefersShadow = NO;
    hover.prefersScaledContent = NO;
    return [UIPointerStyle styleWithEffect:hover shape:nil];
  }
  UIPointerEffect *own = effect == SKPointerEffectLift ?
                             [UIPointerLiftEffect effectWithPreview:preview] :
                             [UIPointerHighlightEffect effectWithPreview:preview];
  /* (With an effect the shape is in the coordinates of the preview's container, the superview.) */
  UIPointerShape *shape = [UIPointerShape
      shapeWithRoundedRect:[view convertRect:rect toView:view.superview]
              cornerRadius:radius];
  return [UIPointerStyle styleWithEffect:own shape:shape];
}

/** The delegate of a pointer interaction on a view that is no SKControl; the view keeps it. */
@interface SKPointerSource : NSObject <UIPointerInteractionDelegate>
@property(nonatomic) SKPointerEffect effect;
@property(nonatomic) CGFloat radius;
@end

@implementation SKPointerSource

- (UIPointerStyle *)pointerInteraction:(UIPointerInteraction *)interaction
                        styleForRegion:(UIPointerRegion *)region
{
  UIView *view = interaction.view;
  if (view == nil || view.hidden ||
      ([view isKindOfClass:UIControl.class] && !((UIControl *)view).enabled))
  {
    return nil;
  }
  return SKPointerStyleFor(view, _effect, view.bounds, _radius < 0.0 ? CGFLOAT_MAX : _radius);
}

@end

void SKAddPointerEffect(UIView *view, SKPointerEffect effect, CGFloat radius)
{
  static char key;
  SKPointerSource *source = objc_getAssociatedObject(view, &key);
  if (source == nil) {
    source = [[SKPointerSource alloc] init];
    objc_setAssociatedObject(view, &key, source, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [view addInteraction:[[UIPointerInteraction alloc] initWithDelegate:source]];
  }
  source.effect = effect;
  source.radius = radius;
}

/** (UIButton is its own pointer interaction's delegate; its header doesn't say so.) */
@interface UIButton (SKPointerStyle) <UIPointerInteractionDelegate>
@end

@implementation SKPointerButton

- (UIPointerStyle *)pointerInteraction:(UIPointerInteraction *)interaction
                        styleForRegion:(UIPointerRegion *)region
{
  return self.window == nil ? nil : [super pointerInteraction:interaction styleForRegion:region];
}

@end
