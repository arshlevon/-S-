/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * -=S=- (usd, 12-23, rules 33b to 33d of notes/ux-1221-toolbar) The colours of the Asset Browser's
 * catalogs. (The dock's Asset Library pane, whose catalog button and picker were here, is gone:
 * rule 41, 12-24. The drawer's catalog list is in `sharit_file_tools.mm`.)
 */

#include <algorithm>
#include <array>
#include <cmath>
#include <functional>
#include <memory>
#include <string>
#include <vector>

#include "AS_asset_catalog.hh"
#include "AS_asset_catalog_tree.hh"
#include "AS_asset_library.hh"
#include "AS_asset_representation.hh" /* -=S=- (usd, 12-23) #asset_catalog_path */

#include "BLI_math_color_c.hh" /* -=S=- (usd, 12-23) #linearrgb_to_srgb */
#include "BLI_uuid.hh"

#include "DNA_asset_types.h"
#include "DNA_space_types.h"
#include "DNA_userdef_types.h" /* -=S=- (usd, 12-23) #asset_catalog_colors_on */

#include "ED_fileselect.hh"
#include "ED_sharit_file_browser.hh"

using namespace blender;

namespace blender::ed::sharit {

/* -------------------------------------------------------------------- */
/** \name Colours by catalog
 *
 * -=S=- (usd, 12-23, rules 33b to 33d of notes/ux-1221-toolbar; the user: "the color coordination
 * should tell me which one is part of which group", "Make the colors for the assets a gradient of
 * the whole color wheel from top to bottom, from warm to cool") Behind each asset of the Asset
 * Browser, the colour of the catalog it is directly in (`file_draw.cc`), and the same colour as a
 * dot in the drawer's catalog list (`sharit_file_tools.mm`). A catalog's
 * colour is its place in the whole list, every catalog unfolded.
 * \{ */

bool asset_catalog_colors_on()
{
  return U.interface_style.style == USER_INTERFACE_STYLE_TOUCH &&
         (U.interface_style.flag & USER_INTERFACE_STYLE_HIDE_CATALOG_COLORS) == 0;
}

/** The sRGB colour of an OKLCH one, clipped to what sRGB has. */
static std::array<float, 3> color_from_oklch(const float l, const float c, const float hue)
{
  const float a = c * std::cos(hue * float(M_PI) / 180.0f);
  const float b = c * std::sin(hue * float(M_PI) / 180.0f);
  auto cubed = [](const float v) { return v * v * v; };
  const float x = cubed(l + 0.3963377774f * a + 0.2158037573f * b);
  const float y = cubed(l - 0.1055613458f * a - 0.0638541728f * b);
  const float z = cubed(l - 0.0894841775f * a - 1.2914855480f * b);
  auto srgb = [](const float v) {
    return linearrgb_to_srgb(std::clamp(v, 0.0f, 1.0f));
  };
  return {srgb(4.0767416621f * x - 3.3077115913f * y + 0.2309699292f * z),
          srgb(-1.2684380046f * x + 2.6097574011f * y - 0.3413193965f * z),
          srgb(-0.0041960863f * x - 0.7034186147f * y + 1.7076147010f * z)};
}

/** One gradient over the catalogs \a paths, in the list's order: the first the warmest (red), the
 * last the coolest (violet), not round to red again. Even steps of OKLCH's hue, at one lightness
 * and one strength: even to the eye. */
static AssetCatalogColors colors_of_paths(const std::vector<std::string> &paths)
{
  constexpr float warmest = 25.0f, coolest = 305.0f;
  constexpr float grey = 142.0f / 255.0f;
  AssetCatalogColors colors;
  colors[""] = {{grey, grey, grey}, {grey, grey, grey}};
  for (size_t row = 0; row < paths.size(); row++) {
    const float at = paths.size() > 1 ? float(row) / float(paths.size() - 1) : 0.0f;
    const float hue = warmest + (coolest - warmest) * at;
    colors[paths[row]] = {color_from_oklch(0.76f, 0.15f, hue),
                          color_from_oklch(0.70f, 0.16f, hue)};
  }
  return colors;
}

AssetCatalogColors asset_catalog_colors(const SpaceFile *sfile)
{
  std::vector<std::string> paths;
  const asset_system::AssetLibrary *library = ED_fileselect_active_asset_library_get(sfile);
  /* (Held: the library may load its catalogs again on another thread.) */
  const std::shared_ptr<asset_system::AssetCatalogService> service =
      library ? library->catalog_service_ptr() : nullptr;
  if (const std::shared_ptr<const asset_system::AssetCatalogTree> tree =
          service ? service->catalog_tree() : nullptr)
  {
    std::function<void(const asset_system::AssetCatalogTreeItem &)> add =
        [&](const asset_system::AssetCatalogTreeItem &item) {
          paths.push_back(item.catalog_path().str());
          item.foreach_child(add);
        };
    tree->foreach_root_item(add);
  }
  /* (Asked at each redraw: made again only for other catalogs.) */
  static std::vector<std::string> last_paths;
  static AssetCatalogColors last = colors_of_paths({});
  if (paths != last_paths) {
    last = colors_of_paths(paths);
    last_paths = std::move(paths);
  }
  return last;
}

std::string asset_catalog_path(const asset_system::AssetRepresentation &asset)
{
  const bUUID id = asset.get_metadata().catalog_id;
  if (BLI_uuid_is_nil(id)) {
    return "";
  }
  const std::shared_ptr<asset_system::AssetCatalogService> service =
      asset.owner_asset_library().catalog_service_ptr();
  const asset_system::AssetCatalog *catalog = service ? service->find_catalog(id) : nullptr;
  /* (As Blender: a catalog its library doesn't have is Unassigned.) */
  return catalog ? catalog->path.str() : "";
}

/** \} */

}  // namespace blender::ed::sharit
