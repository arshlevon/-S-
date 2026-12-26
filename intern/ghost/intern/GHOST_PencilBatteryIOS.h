/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 * -=S=- (sculpt, 12-20, 1.06 C6 spike) Whether the app can read the Apple Pencil's battery.
 */

#pragma once

#ifdef __cplusplus
extern "C" {
#endif

/** Starts reading the Apple Pencil's battery: at launch and every 60 s, the peripherals the
 * system has connected that offer the Battery Service, of which only an Apple Pencil
 * (#GHOST_iosPencilBatteryAccepts) is connected to and read. Bench builds also log it to
 * `Documents/pencil_battery.log` (the Pencil's lines only); the iPad app keeps no log. */
void GHOST_iosPencilBatteryStart(void);

/** -=S=- (sculpt, 12-20, C6 step 2) The Apple Pencil's battery, 0 to 100, as last read from a
 * connected peripheral named like a Pencil; -1: unknown (no Pencil, nothing read, or it went
 * away). Main thread. */
int GHOST_iosPencilBatteryLevel(void);

/** Posted on the main thread (`NSNotificationCenter`) when #GHOST_iosPencilBatteryLevel moves to
 * another 5 % step, crosses one of the gauge's bands (50, 25, 10, 5), or goes between known and
 * unknown. */
#define GHOST_IOS_PENCIL_BATTERY_CHANGED "SHARiTPencilBatteryChanged"

/** -=S=- (sculpt, 12-21) Whether a system-connected peripheral of this name is taken for an
 * Apple Pencil, the only kind -=S=- connects to. */
bool GHOST_iosPencilBatteryAccepts(const char *name);

/** Development (the bench has no Pencil): a made-up level, 0 to 100, or -1 unknown; -2 goes back
 * to what Bluetooth reads. */
void GHOST_iosPencilBatteryBench(int level);

#ifdef __cplusplus
}
#endif
