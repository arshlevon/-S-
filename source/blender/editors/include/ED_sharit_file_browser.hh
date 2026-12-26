/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * SHARiT's native File Browser and Asset Browser editors: what Blender's file space calls.
 * (The file selector, Blender asking for a file, is `ED_sharit_frame.hh`'s.)
 */

#pragma once

#include <array>
#include <functional>
#include <map>
#include <string>

#include "ED_fileselect.hh" /* FileAttributeColumnType. */

namespace blender {
struct ARegion;
struct ScrArea;
struct FileAssetSelectParams;
struct FileDirEntry;
struct bContext;
struct SpaceFile;
struct rcti;
namespace asset_system {
class AssetRepresentation;
}

/** Blender's own detail column text for a file (`filelist_get_details_column_string` in
 * `file_draw.cc`, exported there for SHARiT under WITH_APPLE_CROSSPLATFORM). */
const char *sharit_file_details_column_string(FileAttributeColumnType column,
                                              FileDirEntry *file,
                                              bool compact,
                                              bool update_stat_strings);
namespace ui {
struct Button;
}
struct SpaceFile;
/** Sets `but`'s drag to the file at `file_index` as Blender's own file drag buttons set it
 * (`file_draw.cc`, exported for SHARiT under WITH_APPLE_CROSSPLATFORM). False for none. */
bool sharit_file_drag_configure(ui::Button *but, const SpaceFile *sfile, int file_index);
}  // namespace blender

namespace blender::ed::sharit {

/** Whether the native file view owns this main region (its switch on, Touch's editor); off, a
 * host left from before is removed. */
bool file_region_native(const bContext *C, ARegion *region);
/** Shows Blender's file list for this redraw natively; false: Blender draws the region itself. */
bool file_region_draw(const bContext *C, ARegion *region);
/** After Blender's panels drew the sidebar (tool region): the native places or catalogs over it,
 * when on (or its host removed when off). */
void file_tools_native(const bContext *C, ARegion *region);

/** -=S=- (sculpt, 12-24, A37, rules 35 to 35c): draws the light at the edges of the Asset
 * Browser's grid with more beyond them, as on the native scroll views (the kit's `SKScrollLight`).
 * `shown` is the grid's visible part, in the region's pixels (`file_browser/sharit_asset_scroll.mm`). */
void asset_grid_light_draw(const bContext *C, ARegion *region, const rcti *shown);

/** -=S=- (usd, 12-22): whether this main region shows iPadOS's own file browser (Touch, a File
 * Browser in Files mode that is no file selector: `file_browser/sharit_files_system.mm`). */
bool file_region_system(const bContext *C, const ARegion *region);
/** Places (`native`) or removes the system browser's host on the region; true when shown. */
bool file_region_system_draw(const bContext *C, ARegion *region, bool native);
/** The frame's system view of the region ended: it is not the system browser's (`sharit_files_system.mm`). */
void file_region_system_view_end(const ARegion *region);
/** The bench's "browser:" steps, answered by the system browser's file (`sharit_files.mm` asks). */
void files_system_dev_set(std::string (*fn)(const std::string &step));
/** The bench's "browser:off": a Touch File Browser is Blender's for the session (`sharit_files.mm`). */
bool files_system_bench_off();

/** -=S=- (interface, 12-24, rule 41) A person picked the asset library in Touch (the catalog list's
 * row, the Library menu): the chosen catalog stays if the library has it, else all assets show.
 * Not in the property's setter: a script that sets the library gets Blender's own behavior (the
 * catalog kept, and nothing listed in a library without it). */
void asset_library_picked(FileAssetSelectParams &params);

/** -=S=- (usd, 12-23, rule 33b) The Asset Browser's assets are coloured by catalog now: Touch, and
 * the person didn't turn it off (`preferences.view.show_asset_catalog_colors`). */
bool asset_catalog_colors_on();
/** How much of its catalog's colour an asset's tile has over the ground. */
constexpr float k_asset_catalog_color_alpha = 0.5f;
/** A catalog's colour (sRGB): of its dot in the lists and the mark on its assets' tiles, and of the
 * tiles' ground, a little deeper. */
struct AssetCatalogColor {
  std::array<float, 3> dot;
  std::array<float, 3> tile;
};
/** The colours of the catalogs, at every level (rule 33d), of the library an Asset Browser
 * shows, by their paths; "" is no catalog (Unassigned), grey. */
using AssetCatalogColors = std::map<std::string, AssetCatalogColor>;
AssetCatalogColors asset_catalog_colors(const SpaceFile *sfile);
/** The path of the catalog an asset is directly in ("" for none). */
std::string asset_catalog_path(const asset_system::AssetRepresentation &asset);

}  // namespace blender::ed::sharit
