/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 *
 * -=S=- (render, 12-25, UX rule 49) The hand beside the Apple Pencil. The app's own event door
 * (`-[GHOSTApplication sendEvent:]`) shows every touch here before any view or recognizer has it.
 *
 * When the Pencil touches content (the 3D view, a native canvas), Touch mode becomes Pencil mode at
 * once (#GHOST_HandModeFn; the person's setting), what a finger began just before is taken back
 * (#GHOST_kEventHand, in order with the other input), and until the Pencil lifts no finger's
 * recognizer of a content view works: a hand that rests stays nothing until it lifts.
 */

#pragma once

#include <stdint.h>

#ifdef __OBJC__
#  import <UIKit/UIKit.h>

/** A view of content (or its window) says whether \a touch, which lands on it, is on content. */
@protocol SharitHandContent <NSObject>
- (BOOL)sharitTouchIsOnContent:(UITouch *)touch;
@end

extern "C" {
/** Around the app's own handling of a touch event. */
void GHOST_iosHandEventBefore(UIEvent *event);
void GHOST_iosHandEventAfter(UIEvent *event);
/** From a view's `gestureRecognizer:shouldReceiveTouch:`, first: UIKit asks there before the app's
 * `sendEvent:` sees the touch (sculpt, 12-25), and what the hand has under way must be let go before
 * a recognizer it shares with the Pencil is given the Pencil's touch. */
void GHOST_iosHandPencilAsked(UITouch *touch);
/** A finger's touch while the Pencil is at work: nobody's. */
bool GHOST_iosHandRefuses(UITouch *touch);
}
#endif

/** Posted as the Pencil comes to work (let go of what fingers do, and take none of their touches)
 * and as it lifts. */
#define SHARIT_HAND_AWAY @"SharitHandAway"
#define SHARIT_HAND_BACK @"SharitHandBack"

/** What Blender says of the hand: 0 leave it alone; 1 the Pencil turns it away; 2 the same, once
 * the Pencil draws (Touch mode, which that switches). \a pencil_lands: the Pencil touches content
 * now: switch if that is how it is set. */
typedef int (*GHOST_HandModeFn)(bool pencil_lands);

extern "C" {
void GHOST_iosHandModeFnSet(GHOST_HandModeFn fn);
/** The Pencil hovers above the glass now (told by whoever hears a hover). */
void GHOST_iosHandPencilHover();
/** It did within the last half second (a hover's end is not always told). */
bool GHOST_iosHandPencilHovers();
/** A key: what a finger did before it is not taken back. */
void GHOST_iosHandOtherInput();
}
