/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 *
 * -=S=- (sculpt, 12-20, 1.06 C6; the user: "if the pencil icon itself was green and along the
 * length of the pencil somehow could show the battery amount left ... it'll turn black, and
 * you'll get a warning that it's about to die") The Apple Pencil's battery on the top row's mode
 * button (decision 44's button; the master's step 2, 12-20).
 *
 * - The level is the one GHOST reads over Bluetooth (`GHOST_PencilBatteryIOS.mm`), told by a
 *   notification on a change of a 5 % step or band: nothing is looked at per frame.
 * - Unknown (no Pencil, nothing read, or Apple's Pencil doesn't offer it) shows nothing: the
 *   button is as it was. Never a made-up level.
 * - The gauge: the `applepencil` symbol twice, the button's size. Under it a tertiary-gray copy is
 *   the empty pencil; over it a copy in the level's color, masked to a band along the pencil's
 *   axis, centered, `level / 100` of its length (it shrinks from both ends toward the center, as
 *   the user asked). Green above 50 %, yellow from 50 to 25, red below 25; at 10 % and under no
 *   fill and the outline in the label color (black, or white in dark mode). In Pencil mode it
 *   is the glyph; in Touch mode a small one sits at the hand's lower right.
 * - Not color alone: the length says it too, and the button's VoiceOver value and tooltip get
 *   "Apple Pencil battery 40 percent".
 * - The warning: once at 10 % and once at 5 %, Touch's own tip "Apple Pencil battery 10%" under
 *   the button (it never takes a touch), shown when no stroke or other modal tool is running
 *   (looked at every half second while one waits), gone after 3 s. Each comes again only after
 *   the level has been above it by 5 (charged).
 */

#import <QuartzCore/QuartzCore.h>
#import <UIKit/UIKit.h>
#import <objc/runtime.h>

#include <algorithm>
#include <cmath>
#include <vector>

#include "BLI_listbase.hh"

#include "BKE_global.hh"
#include "BKE_main.hh"
#include "BKE_wm_runtime.hh"
#include "DNA_windowmanager_types.h"
#include "WM_api.hh"
#include "wm_event_system.hh"

#import "SKButton.h"
#import "SKItems.h"
#import "SKTheme.h"
#import "SKTooltip.h"

#include "sharit_pencil_gauge.hh"

extern "C" int GHOST_iosPencilBatteryLevel(void);
static NSString *const k_changed = @"SHARiTPencilBatteryChanged";
static NSString *const k_pencil_symbol = @"applepencil";

/** The two warnings' levels (a banner says the level read). */
static const int k_warn_levels[2] = {10, 5};

/* -------------------------------------------------------------------- */
/** \name The gauge view
 * \{ */

/** The symbol's long axis in its image (points from the image's top left), found once from the
 * image's ink: the mean and the main direction of its opaque pixels, and how far it reaches. */
struct PencilAxis {
  CGPoint center = {0, 0};
  CGFloat angle = 0;
  CGFloat half_length = 0;
};

static PencilAxis pencil_axis(UIImage *image)
{
  PencilAxis axis;
  CGImageRef cg = image.CGImage;
  if (cg == nullptr) {
    return axis;
  }
  const size_t w = CGImageGetWidth(cg), h = CGImageGetHeight(cg);
  if (w == 0 || h == 0) {
    return axis;
  }
  std::vector<uint8_t> alpha(w * h, 0);
  CGContextRef ctx = CGBitmapContextCreate(alpha.data(), w, h, 8, w, nullptr, kCGImageAlphaOnly);
  if (ctx == nullptr) {
    return axis;
  }
  CGContextDrawImage(ctx, CGRectMake(0, 0, w, h), cg);
  CGContextRelease(ctx);
  double n = 0, mx = 0, my = 0;
  for (size_t y = 0; y < h; y++) {
    for (size_t x = 0; x < w; x++) {
      if (alpha[y * w + x] > 127) {
        n++, mx += x, my += y;
      }
    }
  }
  if (n == 0) {
    return axis;
  }
  mx /= n, my /= n;
  double sxx = 0, syy = 0, sxy = 0;
  for (size_t y = 0; y < h; y++) {
    for (size_t x = 0; x < w; x++) {
      if (alpha[y * w + x] > 127) {
        sxx += (x - mx) * (x - mx), syy += (y - my) * (y - my), sxy += (x - mx) * (y - my);
      }
    }
  }
  const double angle = 0.5 * atan2(2.0 * sxy, sxx - syy);
  double lo = 0, hi = 0;
  for (size_t y = 0; y < h; y++) {
    for (size_t x = 0; x < w; x++) {
      if (alpha[y * w + x] > 127) {
        const double t = (x - mx) * cos(angle) + (y - my) * sin(angle);
        lo = std::min(lo, t), hi = std::max(hi, t);
      }
    }
  }
  /* The bitmap's rows are as drawn (top first); pixels to points. */
  const CGFloat scale = image.scale > 0 ? image.scale : 1.0;
  axis.angle = CGFloat(angle);
  axis.center = CGPointMake(CGFloat(mx + 0.5 * (lo + hi) * cos(angle)) / scale,
                            CGFloat(my + 0.5 * (lo + hi) * sin(angle)) / scale);
  axis.half_length = CGFloat(0.5 * (hi - lo)) / scale;
  return axis;
}

/** The symbol's outline: a ring a little over a point wide just outside its ink, the inside
 * left clear (the symbol is solid, so its own glyph in the label color would read as full). */
static UIImage *outline_of(UIImage *image)
{
  const CGSize size = image.size;
  const CGFloat w = 1.2;
  UIGraphicsImageRendererFormat *format = [UIGraphicsImageRendererFormat preferredFormat];
  format.scale = image.scale;
  UIGraphicsImageRenderer *r = [[UIGraphicsImageRenderer alloc]
      initWithSize:CGSizeMake(size.width + 2 * w, size.height + 2 * w)
            format:format];
  UIImage *ring = [r imageWithActions:^(UIGraphicsImageRendererContext *) {
    UIImage *tmpl = [image imageWithTintColor:UIColor.blackColor
                                renderingMode:UIImageRenderingModeAlwaysOriginal];
    for (int i = 0; i < 16; i++) {
      const CGFloat a = i * M_PI / 8.0;
      [tmpl drawAtPoint:CGPointMake(w + w * cos(a), w + w * sin(a))];
    }
    [tmpl drawAtPoint:CGPointMake(w, w) blendMode:kCGBlendModeDestinationOut alpha:1.0];
  }];
  return [ring imageWithRenderingMode:UIImageRenderingModeAlwaysTemplate];
}

@interface SHPencilGaugeView : UIView
@property(nonatomic) int level;
@property(nonatomic, readonly) CGFloat fillFraction;
@property(nonatomic, readonly, copy) NSString *colorName;
- (instancetype)initWithSize:(CGFloat)size;
@end

@implementation SHPencilGaugeView {
  UIImageView *_empty;
  UIImageView *_fill;
  UIImageView *_outline;
  CAShapeLayer *_mask;
  PencilAxis _axis;
  CGFloat _size;
}

- (instancetype)initWithSize:(CGFloat)size
{
  UIImage *image = [SKIcons symbol:k_pencil_symbol size:size];
  self = [super initWithFrame:CGRectMake(0, 0, image.size.width, image.size.height)];
  if (self) {
    _size = size;
    _level = -1;
    _colorName = @"-";
    self.userInteractionEnabled = NO;
    self.isAccessibilityElement = NO;
    UIImage *tmpl = [image imageWithRenderingMode:UIImageRenderingModeAlwaysTemplate];
    _empty = [[UIImageView alloc] initWithImage:tmpl];
    _fill = [[UIImageView alloc] initWithImage:tmpl];
    _mask = [CAShapeLayer layer];
    _mask.frame = _fill.bounds;
    _fill.layer.mask = _mask;
    _outline = [[UIImageView alloc] initWithImage:outline_of(image)];
    _outline.center = _empty.center;
    _outline.tintColor = UIColor.labelColor;
    _outline.hidden = YES;
    [self addSubview:_empty];
    [self addSubview:_fill];
    [self addSubview:_outline];
    _axis = pencil_axis(image);
  }
  return self;
}

- (CGSize)intrinsicContentSize
{
  return _empty.image.size;
}

- (void)setLevel:(int)level
{
  _level = level;
  [self sk_apply];
}

- (void)sk_apply
{
  const int l = _level;
  if (l < 0) {
    _fillFraction = 0.0;
    _colorName = @"-";
    return;
  }
  UIColor *color;
  if (l > 50) {
    color = UIColor.systemGreenColor, _colorName = @"green";
  }
  else if (l >= 25) {
    color = UIColor.systemYellowColor, _colorName = @"yellow";
  }
  else if (l > 10) {
    color = UIColor.systemRedColor, _colorName = @"red";
  }
  else {
    color = nil, _colorName = @"outline";
  }
  _fillFraction = color ? std::clamp(l / 100.0, 0.0, 1.0) : 0.0;
  /* The empty pencil, faint, under a fill; when nothing is left only its outline, in the label
   * color (black, or white in dark mode). */
  _empty.tintColor = UIColor.tertiaryLabelColor;
  _empty.hidden = color == nil;
  _outline.hidden = color != nil;
  _fill.tintColor = color ?: UIColor.clearColor;
  _fill.hidden = color == nil;
  /* A band across the pencil, `fraction` of its length, centered on its middle. */
  const CGFloat half = _axis.half_length * _fillFraction;
  const CGFloat across = 2.0 * std::max(self.bounds.size.width, self.bounds.size.height);
  CGAffineTransform t = CGAffineTransformMakeTranslation(_axis.center.x, _axis.center.y);
  t = CGAffineTransformRotate(t, _axis.angle);
  UIBezierPath *band = [UIBezierPath bezierPathWithRect:CGRectMake(-half, -across, 2.0 * half,
                                                                    2.0 * across)];
  [band applyTransform:t];
  [CATransaction begin];
  [CATransaction setAnimationDuration:0.2];
  _mask.path = band.CGPath;
  [CATransaction commit];
}

@end

/** \} */

/* -------------------------------------------------------------------- */
/** \name On the button
 * \{ */

/** What the button was given for its mode, and its gauges. */
@interface SHPencilGaugeState : NSObject
@property(nonatomic) bool fingers;
@property(nonatomic, copy) NSString *symbol;
@property(nonatomic, copy) NSString *value;
@property(nonatomic, copy) NSString *tooltip;
@property(nonatomic, strong) SHPencilGaugeView *big;
@property(nonatomic, strong) SHPencilGaugeView *small;
/** The 10 % and 5 % warnings given (until a charge above them). */
@property(nonatomic) bool warned10;
@property(nonatomic) bool warned5;
@property(nonatomic) int pending;
@property(nonatomic) int banners;
@property(nonatomic, copy) NSString *lastBanner;
@end
@implementation SHPencilGaugeState
@end

static const void *k_state_key = &k_state_key;
static __weak SKButton *g_button = nil;

static SHPencilGaugeState *state_of(SKButton *b)
{
  return b ? objc_getAssociatedObject(b, k_state_key) : nil;
}

/** A stroke, a transform or another modal tool runs in a window of Blender's. */
static bool modal_tool_running()
{
  using namespace blender;
  wmWindowManager *wm = G_MAIN ? static_cast<wmWindowManager *>(G_MAIN->wm.first()) : nullptr;
  if (wm == nullptr) {
    return false;
  }
  for (wmWindow &win : wm->windows) {
    for (wmEventHandler &handler : win.runtime->modalhandlers) {
      if (handler.type == WM_HANDLER_TYPE_OP &&
          reinterpret_cast<wmEventHandler_Op *>(&handler)->op != nullptr)
      {
        return true;
      }
    }
  }
  return false;
}

static void show_pending_banner(SKButton *b);

static void refresh(SKButton *b)
{
  SHPencilGaugeState *s = state_of(b);
  if (s == nil) {
    return;
  }
  const int level = GHOST_iosPencilBatteryLevel();
  const bool known = level >= 0;
  s.big.level = level;
  s.small.level = level;
  s.big.hidden = !known || s.fingers;
  s.small.hidden = !known || !s.fingers;
  /* In Pencil mode the gauge is the glyph: the button's own goes while a level shows. */
  b.symbol = (known && !s.fingers) ? nil : s.symbol;
  NSString *battery = known ? [NSString stringWithFormat:@"Apple Pencil battery %d percent",
                                                         level] :
                              nil;
  b.accessibilityValue = battery ? [NSString stringWithFormat:@"%@, %@", s.value, battery] :
                                   s.value;
  b.tooltip = battery ? [NSString stringWithFormat:@"%@ · Apple Pencil battery %d%%", s.tooltip,
                                                   level] :
                        s.tooltip;
  /* The warnings: each once, again only after a charge above it. */
  if (known) {
    bool warned[2] = {s.warned10, s.warned5};
    for (int i = 0; i < 2; i++) {
      if (level > k_warn_levels[i] + 5) {
        warned[i] = false;
      }
      else if (level <= k_warn_levels[i] && !warned[i]) {
        warned[i] = true;
        s.pending = std::max(level, 0) + 1; /* (+1: 0 % is a level too.) */
      }
    }
    /* Both crossed at once (a first read of 4): the lower one only. */
    s.warned10 = warned[0], s.warned5 = warned[1];
    if (s.pending > 0) {
      show_pending_banner(b);
    }
  }
}

static void show_pending_banner(SKButton *b)
{
  SHPencilGaugeState *s = state_of(b);
  if (s == nil || s.pending <= 0) {
    return;
  }
  if (b.window == nil || modal_tool_running()) {
    /* Not during a stroke: look again in half a second. */
    __weak SKButton *weak_b = b;
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(0.5 * NSEC_PER_SEC)),
                   dispatch_get_main_queue(),
                   ^{
                     show_pending_banner(weak_b);
                   });
    return;
  }
  /* The level now, as the gauge shows it (a first read can be under both). */
  NSString *text = [NSString stringWithFormat:@"Apple Pencil battery %d%%", s.pending - 1];
  s.pending = 0;
  s.banners++;
  s.lastBanner = text;
  [SKTooltip showContent:[SKTooltipContent contentWithTitle:text description:nil] forView:b];
  UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, text);
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, int64_t(3.0 * NSEC_PER_SEC)),
                 dispatch_get_main_queue(),
                 ^{
                   [SKTooltip hideAnimated:YES];
                 });
}

namespace blender::ed::sharit {

void pencil_gauge_attach(SKButton *button)
{
  if (button == nil || state_of(button) != nil) {
    return;
  }
  SHPencilGaugeState *s = [[SHPencilGaugeState alloc] init];
  const CGFloat size = [SKTheme iconSizeForTraits:button.traitCollection];
  s.big = [[SHPencilGaugeView alloc] initWithSize:size];
  s.small = [[SHPencilGaugeView alloc] initWithSize:size * 0.75];
  s.symbol = k_pencil_symbol;
  s.value = @"";
  s.tooltip = @"";
  s.lastBanner = @"";
  for (SHPencilGaugeView *g in @[ s.big, s.small ]) {
    g.translatesAutoresizingMaskIntoConstraints = NO;
    g.hidden = YES;
    [button addSubview:g];
  }
  [NSLayoutConstraint activateConstraints:@[
    [s.big.centerXAnchor constraintEqualToAnchor:button.centerXAnchor],
    [s.big.centerYAnchor constraintEqualToAnchor:button.centerYAnchor],
    [s.small.centerXAnchor constraintEqualToAnchor:button.centerXAnchor constant:size * 0.5],
    [s.small.centerYAnchor constraintEqualToAnchor:button.centerYAnchor constant:size * 0.42],
  ]];
  objc_setAssociatedObject(button, k_state_key, s, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
  g_button = button;
  __weak SKButton *weak_b = button;
  [NSNotificationCenter.defaultCenter addObserverForName:k_changed
                                                  object:nil
                                                   queue:NSOperationQueue.mainQueue
                                              usingBlock:^(NSNotification *) {
                                                refresh(weak_b);
                                              }];
}

void pencil_gauge_show_mode(
    SKButton *button, bool fingers, NSString *symbol, NSString *value, NSString *tooltip)
{
  SHPencilGaugeState *s = state_of(button);
  if (s == nil) {
    button.symbol = symbol;
    button.accessibilityValue = value;
    button.tooltip = tooltip;
    return;
  }
  s.fingers = fingers;
  s.symbol = symbol;
  s.value = value;
  s.tooltip = tooltip;
  refresh(button);
}

NSString *pencil_gauge_bench_state()
{
  SKButton *b = g_button;
  SHPencilGaugeState *s = state_of(b);
  if (s == nil) {
    return @"shown=0 small=0 fraction=0 color=- value=\"\" banners=0 last=\"\"";
  }
  SHPencilGaugeView *g = s.big.hidden ? s.small : s.big;
  const bool shown = !s.big.hidden || !s.small.hidden;
  return [NSString stringWithFormat:@"shown=%d small=%d fraction=%.2f color=%@ symbol=%@ "
                                    @"value=\"%@\" banners=%d last=\"%@\"",
                                    int(shown),
                                    int(!s.small.hidden),
                                    shown ? g.fillFraction : 0.0,
                                    shown ? g.colorName : @"-",
                                    b.symbol.length ? b.symbol : @"-",
                                    b.accessibilityValue ?: @"",
                                    s.banners,
                                    s.lastBanner];
}

}  // namespace blender::ed::sharit
