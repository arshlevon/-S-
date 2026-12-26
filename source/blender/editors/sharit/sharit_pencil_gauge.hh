/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup sharit
 * -=S=- (sculpt, 12-20, 1.06 C6) The Apple Pencil's battery on the top row's mode button.
 */

#pragma once

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

@class SKButton;

namespace blender::ed::sharit {

/** Puts the gauge on the mode button (once, at its creation): it follows the Pencil's level
 * (`GHOST_iosPencilBatteryLevel`) from then on, and warns once at 10 % and once at 5 %. */
void pencil_gauge_attach(SKButton *button);

/** The mode button shows `fingers`' mode: `symbol` is its glyph, `value` and `tooltip` its
 * VoiceOver value and tooltip without the battery. With a level known the gauge is the glyph
 * (Pencil mode) or a small pencil at the hand's lower right (Touch mode), and the battery is
 * added to the value and the tooltip; with none the button is exactly as given. */
void pencil_gauge_show_mode(SKButton *button,
                            bool fingers,
                            NSString *symbol,
                            NSString *value,
                            NSString *tooltip);

/** Development: what the gauge shows now, one line (`sharit_dev_bench.mm`'s Pencil battery
 * request): `shown=<0|1> small=<0|1> fraction=<0..1> color=<green|yellow|red|outline|-> value="..."
 * banners=<n> last="..."`. */
NSString *pencil_gauge_bench_state();

}  // namespace blender::ed::sharit
#endif
