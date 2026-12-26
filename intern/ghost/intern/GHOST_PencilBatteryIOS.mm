/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 *
 * -=S=- (sculpt, 12-20, 1.06 C6, step 1: a spike) Can the app read the Apple Pencil's battery?
 * Apple has no API for it (UIDevice's battery is the iPad's). The one allowed route is
 * CoreBluetooth, which the app already uses (#GHOST_Switch2ControllerIOS.mm): a peripheral the
 * system has connected, asked for by service (`retrieveConnectedPeripheralsWithServices:`), may
 * offer the standard Battery Service (0x180F) with its Battery Level (0x2A19, one byte, 0 to
 * 100). Nobody has confirmed the Pencil does. This writes what the iPad shows to
 * `Documents/pencil_battery.log` at launch and every 60 s, and has no interface:
 * - every connected peripheral offering 0x180F: its name, and the level read (and each change
 *   notified) or the error;
 * - as clues, the connected peripherals offering Human Interface Device (0x1812) or Device
 *   Information (0x180A), with the services they show once connected.
 * Written with ARC.
 *
 * Step 2 (12-20, the gauge): the level of a peripheral whose name says "Pencil" is kept
 * (#GHOST_iosPencilBatteryLevel) and a change of a 5 % step is posted
 * (#GHOST_IOS_PENCIL_BATTERY_CHANGED). Another device's battery (a keyboard's) is never taken
 * for the Pencil's: no Pencil named, no level.
 *
 * Step 3 (12-21, after the iPad's log: the Apple Pencil Pro gives its level through 0x180F, read
 * every minute and on each change). -=S=- connects to nothing but an Apple Pencil: a peripheral
 * only when the system has already connected it (`retrieveConnectedPeripherals...`, which lists
 * nothing else), it offers the Battery Service, and its name is an Apple Pencil's
 * (#GHOST_iosPencilBatteryAccepts). The spike's clues (Human Interface Device and Device
 * Information, which connected to earphones) are gone, and only the battery service is
 * discovered. The log is written in bench builds only (none in the iPad app, `WITH_SHARIT_IPAD`)
 * and names no other device: the Pencil's lines, and a count of the others.
 */

#import <CoreBluetooth/CoreBluetooth.h>
#import <Foundation/Foundation.h>

#include <algorithm>

#include "GHOST_PencilBatteryIOS.h"

static NSString *const BATTERY_SERVICE = @"180F";
static NSString *const BATTERY_LEVEL = @"2A19";
/** The log stops growing here (a week of minutes is far less). */
static const unsigned long long LOG_LIMIT = 512 * 1024;

/** The Pencil's level as read (-1 unknown), the bench's made-up one (-2: none), and the level
 * last posted. */
static int g_read_level = -1;
static int g_bench_level = -2;
static int g_posted_level = -1;
static NSUUID *g_pencil_id = nil;

static int level_now()
{
  return g_bench_level != -2 ? g_bench_level : g_read_level;
}

/** The gauge's bands (green above 50, yellow to 25, red below, outline at 10 and under, the
 * last banner at 5 and under): a crossing posts even inside a 5 % step. */
static int band(int level)
{
  return level > 50 ? 0 : level >= 25 ? 1 : level > 10 ? 2 : level > 5 ? 3 : 4;
}

/** Posts when the level moved to another 5 % step or band, or between known and unknown. */
static void level_changed()
{
  const int now = level_now();
  const bool known_changed = (now < 0) != (g_posted_level < 0);
  if (!known_changed &&
      (now < 0 || ((now + 4) / 5 == (g_posted_level + 4) / 5 && band(now) == band(g_posted_level))))
  {
    return;
  }
  g_posted_level = now;
  [NSNotificationCenter.defaultCenter postNotificationName:@GHOST_IOS_PENCIL_BATTERY_CHANGED
                                                    object:nil];
}

/** An Apple Pencil by its name: "Apple Pencil", "Apple Pencil Pro", "Apple Pencil (USB-C)" and
 * the like (the system names it so, whatever the owner calls the iPad). A stylus of another make,
 * a keyboard or earphones never are. */
static bool is_apple_pencil(NSString *name)
{
  NSString *trimmed = [name stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
  if (trimmed.length < 12) {
    return false;
  }
  if ([trimmed compare:@"Apple Pencil"
               options:NSCaseInsensitiveSearch
                 range:NSMakeRange(0, 12)] != NSOrderedSame)
  {
    return false;
  }
  /* "Apple Pencil" alone or followed by a word break, never "Apple Pencils Case". */
  return trimmed.length == 12 ||
         ![NSCharacterSet.alphanumericCharacterSet characterIsMember:[trimmed characterAtIndex:12]];
}

@interface GHOSTPencilBatteryLog : NSObject <CBCentralManagerDelegate, CBPeripheralDelegate>
@end

@implementation GHOSTPencilBatteryLog {
  CBCentralManager *_central;
  NSTimer *_timer;
  /** The peripherals asked about (kept: CoreBluetooth drops one nobody holds). */
  NSMutableDictionary<NSUUID *, CBPeripheral *> *_held;
  /** The peripherals whose services were logged once. */
  NSMutableSet<NSUUID *> *_described;
  NSString *_path;
}

- (instancetype)init
{
  self = [super init];
  if (self) {
    _held = [NSMutableDictionary dictionary];
    _described = [NSMutableSet set];
    NSString *docs = NSSearchPathForDirectoriesInDomains(
                         NSDocumentDirectory, NSUserDomainMask, YES)
                         .firstObject;
    _path = [docs stringByAppendingPathComponent:@"pencil_battery.log"];
    [self log:[NSString stringWithFormat:@"start (Bluetooth permission %ld)",
                                         long(CBManager.authorization)]];
    _central = [[CBCentralManager alloc]
        initWithDelegate:self
                   queue:dispatch_get_main_queue()
                 options:@{CBCentralManagerOptionShowPowerAlertKey : @NO}];
  }
  return self;
}

- (void)log:(NSString *)line
{
#ifdef WITH_SHARIT_IPAD
  /* The iPad app keeps no log (the gauge needs none, and Documents is the user's). */
  (void)line;
  return;
#endif
  NSFileManager *fm = NSFileManager.defaultManager;
  if (![fm fileExistsAtPath:_path]) {
    [fm createFileAtPath:_path contents:nil attributes:nil];
  }
  if ([[fm attributesOfItemAtPath:_path error:nil] fileSize] > LOG_LIMIT) {
    return;
  }
  NSISO8601DateFormatter *time = [[NSISO8601DateFormatter alloc] init];
  time.timeZone = NSTimeZone.localTimeZone;
  NSString *text = [NSString stringWithFormat:@"%@ %@\n", [time stringFromDate:NSDate.date], line];
  NSFileHandle *file = [NSFileHandle fileHandleForWritingAtPath:_path];
  [file seekToEndOfFile];
  [file writeData:[text dataUsingEncoding:NSUTF8StringEncoding]];
  [file closeFile];
}

static NSString *name_of(CBPeripheral *p)
{
  return [NSString stringWithFormat:@"\"%@\" %@", p.name ?: @"(no name)",
                                    [p.identifier.UUIDString substringToIndex:8]];
}

- (void)centralManagerDidUpdateState:(CBCentralManager *)central
{
  [self log:[NSString stringWithFormat:@"Bluetooth state %ld", long(central.state)]];
  if (central.state != CBManagerStatePoweredOn) {
    return;
  }
  [self check];
  if (_timer == nil) {
    _timer = [NSTimer scheduledTimerWithTimeInterval:60.0
                                              target:self
                                            selector:@selector(check)
                                            userInfo:nil
                                             repeats:YES];
    _timer.tolerance = 5.0;
  }
}

- (void)check
{
  if (_central.state != CBManagerStatePoweredOn) {
    return;
  }
  /* Only what the system has connected already, and only with the battery service. */
  NSArray<CBPeripheral *> *battery = [_central
      retrieveConnectedPeripheralsWithServices:@[ [CBUUID UUIDWithString:BATTERY_SERVICE] ]];
  NSMutableArray<CBPeripheral *> *pencils = [NSMutableArray array];
  for (CBPeripheral *p in battery) {
    if (is_apple_pencil(p.name)) {
      [pencils addObject:p];
    }
  }
  NSMutableArray<NSString *> *names = [NSMutableArray array];
  for (CBPeripheral *p in pencils) {
    [names addObject:name_of(p)];
  }
  [self log:[NSString stringWithFormat:@"check: Apple Pencil %@; other devices with a battery "
                                       @"service %lu (not asked)",
                                       names.count ? [names componentsJoinedByString:@", "] :
                                                     @"none",
                                       (unsigned long)(battery.count - pencils.count)]];
  if (g_pencil_id != nil && g_read_level >= 0) {
    bool listed = false;
    for (CBPeripheral *p in pencils) {
      listed |= [p.identifier isEqual:g_pencil_id];
    }
    if (!listed) {
      g_read_level = -1;
      level_changed();
    }
  }
  /* Another device is never held, given a delegate or connected. */
  for (NSUUID *held in _held.allKeys) {
    bool listed = false;
    for (CBPeripheral *p in pencils) {
      listed |= [p.identifier isEqual:held];
    }
    if (!listed) {
      [_held removeObjectForKey:held];
    }
  }
  for (CBPeripheral *p in pencils) {
    _held[p.identifier] = p;
    p.delegate = self;
    if (p.state == CBPeripheralStateConnected) {
      [self readBattery:p];
    }
    else if (p.state == CBPeripheralStateDisconnected) {
      /* The system holds the link already; this only lets the app read through it. */
      [_central connectPeripheral:p options:nil];
    }
  }
}

- (void)readBattery:(CBPeripheral *)p
{
  CBService *service = nil;
  for (CBService *s in p.services) {
    if ([s.UUID isEqual:[CBUUID UUIDWithString:BATTERY_SERVICE]]) {
      service = s;
    }
  }
  if (service == nil) {
    [p discoverServices:@[ [CBUUID UUIDWithString:BATTERY_SERVICE] ]];
    return;
  }
  for (CBCharacteristic *c in service.characteristics) {
    if ([c.UUID isEqual:[CBUUID UUIDWithString:BATTERY_LEVEL]]) {
      [p readValueForCharacteristic:c];
      return;
    }
  }
  [p discoverCharacteristics:@[ [CBUUID UUIDWithString:BATTERY_LEVEL] ] forService:service];
}

- (void)centralManager:(CBCentralManager *)central didConnectPeripheral:(CBPeripheral *)p
{
  [self log:[NSString stringWithFormat:@"connected %@", name_of(p)]];
  [self readBattery:p];
}

- (void)centralManager:(CBCentralManager *)central
    didFailToConnectPeripheral:(CBPeripheral *)p
                         error:(NSError *)error
{
  [self log:[NSString stringWithFormat:@"connect failed %@: %@", name_of(p),
                                       error.localizedDescription]];
}

- (void)centralManager:(CBCentralManager *)central
    didDisconnectPeripheral:(CBPeripheral *)p
                      error:(NSError *)error
{
  if (g_pencil_id != nil && [p.identifier isEqual:g_pencil_id]) {
    g_read_level = -1;
    level_changed();
  }
  [self log:[NSString stringWithFormat:@"disconnected %@%@", name_of(p),
                                       error ? [@": " stringByAppendingString:
                                                          error.localizedDescription] :
                                               @""]];
}

- (void)peripheral:(CBPeripheral *)p didDiscoverServices:(NSError *)error
{
  if (error) {
    [self log:[NSString stringWithFormat:@"services of %@: error %@", name_of(p),
                                         error.localizedDescription]];
    return;
  }
  if (![_described containsObject:p.identifier]) {
    [_described addObject:p.identifier];
    NSMutableArray<NSString *> *ids = [NSMutableArray array];
    for (CBService *s in p.services) {
      [ids addObject:s.UUID.UUIDString];
    }
    [self log:[NSString stringWithFormat:@"services of %@: %@", name_of(p),
                                         [ids componentsJoinedByString:@" "]]];
  }
  for (CBService *s in p.services) {
    if ([s.UUID isEqual:[CBUUID UUIDWithString:BATTERY_SERVICE]]) {
      [p discoverCharacteristics:@[ [CBUUID UUIDWithString:BATTERY_LEVEL] ] forService:s];
    }
  }
}

- (void)peripheral:(CBPeripheral *)p
    didDiscoverCharacteristicsForService:(CBService *)service
                                   error:(NSError *)error
{
  if (error) {
    [self log:[NSString stringWithFormat:@"battery level of %@: error %@", name_of(p),
                                         error.localizedDescription]];
    return;
  }
  for (CBCharacteristic *c in service.characteristics) {
    if ([c.UUID isEqual:[CBUUID UUIDWithString:BATTERY_LEVEL]]) {
      [p readValueForCharacteristic:c];
      if (c.properties & CBCharacteristicPropertyNotify) {
        [p setNotifyValue:YES forCharacteristic:c];
      }
      return;
    }
  }
  [self log:[NSString stringWithFormat:@"battery level of %@: no 2A19 in its battery service",
                                       name_of(p)]];
}

- (void)peripheral:(CBPeripheral *)p
    didUpdateValueForCharacteristic:(CBCharacteristic *)c
                              error:(NSError *)error
{
  if (error) {
    [self log:[NSString stringWithFormat:@"battery level of %@: error %@", name_of(p),
                                         error.localizedDescription]];
    return;
  }
  const uint8_t *bytes = (const uint8_t *)c.value.bytes;
  if (c.value.length < 1) {
    [self log:[NSString stringWithFormat:@"battery level of %@: empty", name_of(p)]];
    return;
  }
  [self log:[NSString stringWithFormat:@"battery level of %@: %d%%", name_of(p), int(bytes[0])]];
  if (is_apple_pencil(p.name)) {
    g_pencil_id = p.identifier;
    g_read_level = std::min(100, int(bytes[0]));
    level_changed();
  }
}

- (void)peripheral:(CBPeripheral *)p
    didUpdateNotificationStateForCharacteristic:(CBCharacteristic *)c
                                          error:(NSError *)error
{
  if (error) {
    [self log:[NSString stringWithFormat:@"battery notify of %@: error %@", name_of(p),
                                         error.localizedDescription]];
  }
}

@end

static GHOSTPencilBatteryLog *g_pencil_battery_log = nil;

void GHOST_iosPencilBatteryStart(void)
{
  dispatch_async(dispatch_get_main_queue(), ^{
    if (g_pencil_battery_log == nil) {
      g_pencil_battery_log = [[GHOSTPencilBatteryLog alloc] init];
    }
  });
}

int GHOST_iosPencilBatteryLevel(void)
{
  return level_now();
}

bool GHOST_iosPencilBatteryAccepts(const char *name)
{
  return name != nullptr && is_apple_pencil([NSString stringWithUTF8String:name]);
}

void GHOST_iosPencilBatteryBench(int level)
{
  g_bench_level = level < -2 ? -2 : std::min(level, 100);
  level_changed();
}
