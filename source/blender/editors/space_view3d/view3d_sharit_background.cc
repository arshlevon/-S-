/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup spview3d
 *
 * -=S=- (rule 48) The 3D viewport's background by mode: Sculpt Mode has its own, every other mode
 * the theme's. The theme is only read.
 */

#include <cmath>

#include "DNA_object_types.h"
#include "DNA_scene_types.h"
#include "DNA_theme_types.h"
#include "DNA_userdef_types.h"
#include "DNA_view3d_types.h"

#include "BLI_math_color_c.hh"
#include "BLI_math_vector_c.hh"

#include "BKE_context.hh"

#include "ED_view3d.hh"

#include "UI_resources.hh"

#ifdef WITH_APPLE_CROSSPLATFORM
#  include "WM_api.hh"
#endif

namespace blender {

/** The background of a mode, null for a mode without its own. (Another mode's goes here.) */
static const UserDef_ModeBackground *mode_background_find(const int object_mode)
{
  const UserDef_ModeBackground *background = nullptr;
  if (object_mode & OB_MODE_SCULPT) {
    background = &U.sculpt_background;
  }
#ifdef WITH_APPLE_CROSSPLATFORM
  /* The native iOS interface's viewport settings sheet has its own background: a person's choice
   * there stays. */
  int type;
  unsigned char primary[3], secondary[3];
  if (background && WM_ios_viewport_background(&type, primary, secondary)) {
    return nullptr;
  }
#endif
  return (background && (background->flag & USER_MODE_BACKGROUND_USE)) ? background : nullptr;
}

/** The theme's background shows here, not the World's or the view's own color (the Overlay
 * engine's test, `overlay::Background`). */
static bool theme_background_shown(const Scene *scene, const View3D *v3d)
{
  if (v3d->shading.type > OB_SOLID) {
    return true;
  }
  if (v3d->shading.background_type == V3D_SHADING_BACKGROUND_WORLD) {
    return scene == nullptr || scene->world == nullptr;
  }
  return v3d->shading.background_type != V3D_SHADING_BACKGROUND_VIEWPORT;
}

View3DBackground ED_view3d_background_get(const Scene *scene,
                                          const View3D *v3d,
                                          const int object_mode)
{
  View3DBackground result;
  const UserDef_ModeBackground *own = mode_background_find(object_mode);
  if (own && v3d && theme_background_shown(scene, v3d)) {
    result.type = own->type;
    result.from_mode = true;
    copy_v3_v3(result.color, own->color);
    copy_v3_v3(result.gradient, own->gradient);
    return result;
  }
  const bTheme *theme = ui::theme::theme_get();
  auto theme_color = [&](const int id, float r_color[3]) {
    rgb_uchar_to_float(r_color, ui::theme::get_color_ptr(theme, SPACE_VIEW3D, id));
  };
  result.type = ui::theme::get_color_ptr(theme, SPACE_VIEW3D, TH_BACKGROUND_TYPE)[0];
  theme_color(TH_BACK, result.color);
  theme_color(TH_BACK_GRAD, result.gradient);
  return result;
}

int ED_view3d_background_mode(const bContext *C)
{
  const Object *ob = CTX_data_active_object(C);
  return ob ? int(ob->mode) : int(OB_MODE_OBJECT);
}

void ED_view3d_background_border_color(const View3DBackground &background, float r_color[3])
{
  switch (background.type) {
    case TH_BACKGROUND_GRADIENT_LINEAR:
      copy_v3_v3(r_color, background.gradient);
      break;
    case TH_BACKGROUND_GRADIENT_RADIAL:
      /* Half a side from the center; the gradient color is reached at the corners. */
      interp_v3_v3v3(r_color, background.color, background.gradient, float(M_SQRT1_2));
      break;
    default:
      copy_v3_v3(r_color, background.color);
      break;
  }
}

}  // namespace blender
