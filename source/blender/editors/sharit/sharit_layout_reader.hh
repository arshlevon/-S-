/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * -=S=- (12-08): the layout reader, first version. A panel's own drawing (an add-on's Python
 * `draw()`, its sub-panels) read from the block Blender makes of it, as a native panel set's
 * section: the same JSON an add-on's description file holds (`sharit_panel_desc.cc`), so the
 * panel engine builds its rows with everything it has (bindings by name, number fields, enums).
 */

#pragma once

#include <string>
#include <vector>

namespace blender {
struct bContext;
struct PanelType;
}  // namespace blender

namespace blender::ui {
struct Block;
}  // namespace blender::ui

namespace blender::ed::sharit {

struct ReadPanel {
  /** One section of a panel set, as JSON (empty: nothing to show). */
  std::string section_json;
  /** Every button the panel drew has a native row: the panel can be shown natively whole. */
  bool whole = true;
  int buttons = 0;
  /** What could not be read, by kind ("ListBox", "a button with a function of its own"...). */
  std::vector<std::string> unread;
};

/** Reads `pt` (and its sub-panels whose poll passes) as Blender lays it out `width_px` wide, in
 * the context `C` has now (an editor's region: its object, its tab). Nothing is drawn. */
ReadPanel layout_reader_read_panel(bContext *C, PanelType *pt, int width_px);

/** -=S=- (12-08): reads a block Blender made already (a popover's, an operator's own popup's) the
 * same way, as a section named `id` with `title`. */
ReadPanel layout_reader_read_block(const ui::Block &block,
                                   const std::string &id,
                                   const std::string &title,
                                   bool closed);

}  // namespace blender::ed::sharit
