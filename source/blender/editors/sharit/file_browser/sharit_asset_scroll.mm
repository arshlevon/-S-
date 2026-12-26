/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * -=S=- (sculpt, 12-24, A37, the user's rules 35 to 35c) The Asset Browser's grid in Touch has no
 * scroll bar: a faint light along an edge says that there is more beyond it, stronger the more
 * there is, as on the native panes. Blender draws and scrolls the grid, so its light is drawn with
 * it, in the same frame; how strong, how deep and what color is the kit's (`SKScrollLight`).
 */

#import <UIKit/UIKit.h>

#include "BKE_context.hh"

#include "BLI_rect.hh"

#include "DNA_screen_types.h"
#include "DNA_view2d_types.h"

#include "ED_sharit_file_browser.hh"

#include "UI_interface.hh"

#include "../sharit_internal.hh" /* native_region_frame. */

#import "SKMisc.h"

namespace blender::ed::sharit {

void asset_grid_light_draw(const bContext *C, ARegion *region, const rcti *shown)
{
  wmWindow *win = CTX_wm_window(C);
  UIWindow *window = blender_window();
  const float height = BLI_rcti_size_y(shown);
  if (win == nullptr || window == nil || region->winx <= 0 || height < 1.0f) {
    return;
  }
  /* Pixels to a point, as the pane stands on screen. */
  const CGRect at = native_region_frame(win, region, window);
  if (at.size.width < 1.0) {
    return;
  }
  const float scale = region->winx / float(at.size.width);
  const View2D &v2d = region->v2d;
  const float hidden[2] = {(v2d.tot.ymax - v2d.cur.ymax) / scale,
                           (v2d.cur.ymin - v2d.tot.ymin) / scale};
  const float depth = float([SKScrollLight depthForLength:height / scale]) * scale;
  CGFloat r = 1.0, g = 1.0, b = 1.0, a = 1.0;
  [SKScrollLight.color getRed:&r green:&g blue:&b alpha:&a];
  NSArray<NSArray<NSNumber *> *> *falloff = SKScrollLight.falloff;
  for (int side = 0; side < 2; side++) {
    const float strength = float([SKScrollLight strengthForHidden:hidden[side]
                                                           length:height / scale]);
    if (strength <= 0.0f) {
      continue;
    }
    for (NSUInteger i = 0; i + 1 < falloff.count; i++) {
      const float near = falloff[i][0].floatValue * depth, far = falloff[i + 1][0].floatValue * depth;
      const float outer[4] = {float(r), float(g), float(b), strength * falloff[i][1].floatValue};
      const float inner[4] = {float(r), float(g), float(b), strength * falloff[i + 1][1].floatValue};
      rctf rect{};
      rect.xmin = shown->xmin;
      rect.xmax = shown->xmax;
      const bool top = side == 0;
      rect.ymin = top ? shown->ymax - far : shown->ymin + near;
      rect.ymax = top ? shown->ymax - near : shown->ymin + far;
      ui::draw_roundbox_4fv_ex(
          &rect, top ? outer : inner, top ? inner : outer, 1.0f, nullptr, 0.0f, 0.0f);
    }
  }
}

}  // namespace blender::ed::sharit
