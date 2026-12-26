/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit_kit
 */

#import "SKItems.h"

#if !__has_feature(objc_arc)
#  error "sharit_kit must be compiled with -fobjc-arc"
#endif

@implementation SKEnumItem

- (instancetype)init
{
  if (!(self = [super init])) {
    return nil;
  }
  _identifier = @"";
  _name = @"";
  _enabled = YES;
  return self;
}

+ (instancetype)itemWithIdentifier:(NSString *)identifier
                              name:(NSString *)name
                              icon:(NSString *)icon
{
  SKEnumItem *item = [[SKEnumItem alloc] init];
  item.identifier = identifier;
  item.name = name;
  item.icon = icon;
  return item;
}

+ (instancetype)separatorWithName:(NSString *)name
{
  SKEnumItem *item = [[SKEnumItem alloc] init];
  item.separator = YES;
  item.name = name ?: @"";
  return item;
}

@end

static NSDictionary<NSString *, NSString *> *g_spoken_names = nil;

@implementation SKSpokenNames

+ (NSDictionary<NSString *, NSString *> *)names
{
  return g_spoken_names ?: @{};
}

+ (void)setNames:(NSDictionary<NSString *, NSString *> *)names
{
  g_spoken_names = [names copy];
}

@end

NSString *SKSpoken(NSString *text)
{
  if (text.length == 0 || g_spoken_names.count == 0) {
    return text;
  }
  NSString *out = text;
  for (NSString *written in g_spoken_names) {
    if ([out containsString:written]) {
      out = [out stringByReplacingOccurrencesOfString:written withString:g_spoken_names[written]];
    }
  }
  return out;
}

static SKIconProvider g_icon_provider = nil;

NSString *const SKMoreSymbol = @"ellipsis";

@implementation SKIcons

+ (SKIconProvider)provider
{
  return g_icon_provider;
}

+ (void)setProvider:(SKIconProvider)provider
{
  g_icon_provider = [provider copy];
}

+ (UIImage *)icon:(NSString *)name size:(CGFloat)point_size
{
  if (name.length == 0 || [name isEqualToString:@"NONE"]) {
    return nil;
  }
  static NSCache<NSString *, UIImage *> *cache = nil;
  static NSMutableSet<NSString *> *missing = nil;
  static dispatch_once_t once;
  dispatch_once(&once, ^{
    cache = [[NSCache alloc] init];
    missing = [NSMutableSet set];
  });
  NSString *key = [NSString stringWithFormat:@"%@@%.1f", name, point_size];
  UIImage *image = [cache objectForKey:key];
  if (image) {
    return image;
  }
  if (g_icon_provider) {
    image = g_icon_provider(name, point_size);
  }
  if (image == nil) {
    /* Asset catalog: Blender's SVGs, named in lower case as in `release/datafiles/icons_svg`. */
    UIImage *svg = [UIImage imageNamed:name.lowercaseString];
    if (svg) {
      const CGSize s = svg.size;
      const CGFloat f = point_size / MAX(1.0, MAX(s.width, s.height));
      UIGraphicsImageRendererFormat *format = [UIGraphicsImageRendererFormat preferredFormat];
      UIGraphicsImageRenderer *renderer = [[UIGraphicsImageRenderer alloc]
          initWithSize:CGSizeMake(point_size, point_size)
                format:format];
      image = [renderer imageWithActions:^(UIGraphicsImageRendererContext *ctx) {
        const CGSize d = CGSizeMake(s.width * f, s.height * f);
        [svg drawInRect:CGRectMake((point_size - d.width) * 0.5,
                                   (point_size - d.height) * 0.5,
                                   d.width,
                                   d.height)];
      }];
      image = [image imageWithRenderingMode:UIImageRenderingModeAlwaysTemplate];
    }
  }
  if (image == nil) {
    if (![missing containsObject:name]) {
      [missing addObject:name];
      NSLog(@"sharit_kit: no icon '%@'", name);
    }
    /* The stand-in is not kept: asked again (the provider installed since, as for a sheet shown
     * at the launch), the icon itself may come. */
    return [self symbol:@"questionmark.square.dashed" size:point_size];
  }
  [cache setObject:image forKey:key];
  return image;
}

+ (UIImage *)symbol:(NSString *)name size:(CGFloat)point_size
{
  if ([name hasPrefix:@"text:"]) {
    /* -=S=- (interface, 12-21, the user's U6: "you can just use the font for the system") A
     * letter as an icon (the toolbar's N Panel): the system font, heavy, the size a symbol has,
     * as a template so it takes the button's tint as symbols do. */
    NSString *text = [name substringFromIndex:5];
    UIFont *font = [UIFont systemFontOfSize:point_size * 0.95 weight:UIFontWeightHeavy];
    NSDictionary *attrs = @{
      NSFontAttributeName : font,
      NSForegroundColorAttributeName : UIColor.blackColor,
    };
    const CGSize box = [text sizeWithAttributes:attrs];
    UIGraphicsImageRenderer *renderer = [[UIGraphicsImageRenderer alloc]
        initWithSize:CGSizeMake(ceil(box.width), ceil(box.height))];
    UIImage *image = [renderer imageWithActions:^(UIGraphicsImageRendererContext *) {
      [text drawAtPoint:CGPointZero withAttributes:attrs];
    }];
    return [image imageWithRenderingMode:UIImageRenderingModeAlwaysTemplate];
  }
  /* -=S=- (editors, 12-24; the user, of the toolbar's Add-ons: "I want it thick and bold") A
   * symbol as heavy and as large as the letter above ("heavy:plus"). */
  const BOOL heavy = [name hasPrefix:@"heavy:"];
  if (heavy) {
    name = [name substringFromIndex:6];
  }
  UIImageSymbolConfiguration *config = [UIImageSymbolConfiguration
      configurationWithPointSize:point_size * (heavy ? 0.95 : 0.8)
                          weight:heavy ? UIImageSymbolWeightHeavy : UIImageSymbolWeightMedium];
  return [UIImage systemImageNamed:name withConfiguration:config];
}

@end
