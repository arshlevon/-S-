/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * -=S=- (12-08): the layout reader, first version (see `sharit_layout_reader.hh`). The design
 * is the 12-07 sizing note (`notes/interface-reader-python-layouts-1207.md`): read the finished
 * block, not the Python calls. A panel's draw (and its sub-panels') goes into a block no region
 * holds, laid out as Blender would, then each button becomes a row:
 *
 * - a property (bool, int, float, enum, string, an ID pointer) by its path from its data-block,
 *   in a section whose data is that data-block (rows of another one go in a sub-section of
 *   their own, no header);
 * - an operator with the properties its button set;
 * - a menu button as `wm.call_menu` with the menu's name;
 * - a label (one before a control on the same line names that control, as
 *   `use_property_split`'s left column does); separators are dropped.
 *
 * Anything else (a list, a popover, a button with a function of its own, a template's picture)
 * is not read: the panel is then not "whole", and is left to Blender's layout (the Properties'
 * "Show in Blender's Layout" row).
 */

#include <algorithm>
#include <cmath>
#include <dlfcn.h>
#include <cstdio>
#include <cstring>
#include <functional>
#include <set>
#include <string>
#include <vector>

#include "BLT_translation.hh"

#include "BKE_context.hh"
#include "BKE_lib_id.hh" /* -=S=- (interface, 12-15) #BKE_id_owner_get */
#include "BKE_node_runtime.hh" /* -=S=- (editors, 12-25, A90) #bNode::is_type */
#include "BLI_listbase.hh"
#include "BKE_screen.hh"

#include "DNA_ID.h"
#include "DNA_node_types.h"
#include "DNA_screen_types.h"

#include "RNA_access.hh"
#include "RNA_enum_types.hh"
#include "RNA_path.hh"
#include "RNA_prototypes.hh"

#include "UI_interface.hh"
#include "UI_interface_c.hh"
#include "UI_interface_layout.hh"

#include "WM_api.hh"
#include "WM_types.hh"

#include "interface_intern.hh"

#include "sharit_door.hh"
#include "sharit_internal.hh"
#include "sharit_layout_reader.hh"
#include "sharit_panel_bind.hh"

namespace blender::ed::sharit {

static std::string json_string(const std::string &s)
{
  std::string out = "\"";
  for (const char c : s) {
    switch (c) {
      case '"':
        out += "\\\"";
        break;
      case '\\':
        out += "\\\\";
        break;
      case '\n':
        out += "\\n";
        break;
      case '\t':
        out += "\\t";
        break;
      default:
        if ((unsigned char)c < 0x20) {
          char buf[8];
          snprintf(buf, sizeof(buf), "\\u%04x", c);
          out += buf;
        }
        else {
          out += c;
        }
    }
  }
  return out + "\"";
}

/** An operator's name as Python writes it (`image.new`), as the panel sets do. */
static std::string py_idname(const wmOperatorType *ot)
{
  char py[OP_MAX_TYPENAME];
  WM_operator_py_idname(py, ot->idname);
  return py;
}

static std::string reader_icon_name(const int icon)
{
  if (icon == ICON_NONE) {
    return "";
  }
  const char *id = nullptr;
  if (RNA_enum_identifier(rna_enum_icon_items, icon, &id) && id) {
    return id;
  }
  return "";
}

/** The data-block a section's rows are read from, as the engine's `id:` data. */
static std::string id_data_path(const ID *id)
{
  /* (By its type and name, `id:`, not Python: sets made at run time run no Python.) */
  return id_data_ref(id);
}

/** An operator's set properties as the engine's `props` (JSON values). */
static std::string op_props_json(PointerRNA *opptr, bool *r_ok)
{
  *r_ok = true;
  if (opptr == nullptr || opptr->data == nullptr) {
    return "{}";
  }
  std::string out = "{";
  bool first = true;
  RNA_STRUCT_BEGIN (opptr, prop) {
    if (!RNA_property_is_set(opptr, prop) || STREQ(RNA_property_identifier(prop), "rna_type")) {
      continue;
    }
    std::string value;
    const PropertyType type = RNA_property_type(prop);
    if (RNA_property_array_check(prop)) {
      *r_ok = false; /* (An array setting: not in the engine's props yet.) */
      continue;
    }
    switch (type) {
      case PROP_BOOLEAN:
        value = RNA_property_boolean_get(opptr, prop) ? "true" : "false";
        break;
      case PROP_INT:
        value = std::to_string(RNA_property_int_get(opptr, prop));
        break;
      case PROP_FLOAT: {
        char buf[64];
        snprintf(buf, sizeof(buf), "%.9g", RNA_property_float_get(opptr, prop));
        value = buf;
        if (value.find_first_of(".eE") == std::string::npos) {
          value += ".0";
        }
        break;
      }
      case PROP_STRING:
        value = json_string(RNA_property_string_get(opptr, prop));
        break;
      case PROP_ENUM: {
        const char *id = nullptr;
        const int v = RNA_property_enum_get(opptr, prop);
        if (RNA_property_enum_identifier(nullptr, opptr, prop, v, &id) && id) {
          value = json_string(id);
        }
        else {
          *r_ok = false;
          continue;
        }
        break;
      }
      default:
        *r_ok = false;
        continue;
    }
    out += std::string(first ? "" : ", ") + json_string(RNA_property_identifier(prop)) + ": " + value;
    first = false;
  }
  RNA_STRUCT_END;
  return out + "}";
}

/** One row read, before the rows are put in sections by their data. */
struct ReadRow {
  std::string data; /* (Empty: the section's own; rows with no data: labels, operators.) */
  std::string json;
  /** Its property, to read an expanded enum's several buttons as one row. */
  std::string key;
  /** An operator or a menu button, and its line (Blender's rectangle): operators side by side
   * on one line are one row of buttons, as Blender lays them out. */
  bool op = false;
  float ymin = 0.0f, ymax = 0.0f;
  /** -=S=- (interface, 12-16) Its place is known (`ymin`, `ymax`), and what a part's header
   * needs of it: its text, a setting's path, whether it is a plain label or a check box. */
  bool placed = false;
  std::string text, path;
  bool is_label = false, is_bool = false;
  /** -=S=- (interface, 12-22) A number button for one component of an array property: its
   * component, the array's length and the property's own name (#fold_vector_rows). */
  int component = -1, array_length = 0;
  std::string prop_name;
};

/** -=S=- (interface, 12-22, the user's "Properties-like grouped X/Y/Z rows") Blender draws an
 * array property in a column (`col.prop(ob, "location")`) as one number button per component,
 * with the property's label on the line above when it has one ("Location:"). Read one row per
 * component, the N Panel showed a label row and three rows named X, Y and Z, where Properties
 * shows one grouped field of X, Y and Z under one name. Here such a run becomes one row of the
 * whole array, which the host draws as Properties' grouped fields (`SKFieldStack`, 44 pt an axis).
 * Only a run that is every component of one array property, in order, with nothing between, is
 * folded, with the label right before it when that label names the property: its RNA name, or
 * Blender's own array label (the line right above the first component; in a split layout its
 * column of labels, "Location X", "Y", "Z"). Anything else stays as read. */
static void fold_vector_rows(std::vector<ReadRow> &rows)
{
  /* -=S=- (interface, 12-23) A component the panel names itself is no axis: the Graph Editor's
   * Active Keyframe draws `co_ui` as "Key Frame" and "Value" (`text=`), which folded into one
   * "X / Y" field. Only a run whose components carry Blender's own axis letter ("X", "R", "W"),
   * or no text, is folded; the first may be a split layout's "<name> <letter>" ("Location X",
   * `template_matrix`, the Empty's "Offset X"), which names the row. */
  const auto axis_text = [](const std::string &t) { return t.size() <= 1 || t == "-"; };
  const auto named_axis = [](const std::string &t) {
    return t.size() > 2 && t[t.size() - 2] == ' ' && t[t.size() - 1] != ' ';
  };
  std::vector<ReadRow> out;
  out.reserve(rows.size());
  for (size_t i = 0; i < rows.size(); i++) {
    const ReadRow &first = rows[i];
    const int n = first.array_length;
    bool run = first.component == 0 && n >= 2 && i + size_t(n) <= rows.size() &&
               (axis_text(first.text) || named_axis(first.text));
    for (int k = 1; run && k < n; k++) {
      const ReadRow &r = rows[i + size_t(k)];
      run = r.component == k && r.array_length == n && r.data == first.data &&
            r.path == first.path && axis_text(r.text);
    }
    if (!run) {
      out.push_back(rows[i]);
      continue;
    }
    std::string text = named_axis(first.text) ? first.text.substr(0, first.text.size() - 2) :
                                                "-";
    /* (A split layout, `use_property_split`: Blender adds the labels' column first, one label a
     * component, "Location X", "Y", "Z" (`Layout::prop`), then the fields. Those labels are the
     * run's name: the first's, without its axis.) */
    bool split = out.size() >= size_t(n);
    for (int k = 0; split && k < n; k++) {
      const ReadRow &l = out[out.size() - size_t(n) + size_t(k)];
      split = l.is_label && (k == 0 ? (l.text.size() == 1 ||
                                       (l.text.size() > 2 && l.text[l.text.size() - 2] == ' ')) :
                                      l.text.size() == 1);
    }
    if (split) {
      const std::string &l0 = out[out.size() - size_t(n)].text;
      text = l0.size() > 2 ? l0.substr(0, l0.size() - 2) : "-";
      out.resize(out.size() - size_t(n));
    }
    else if (!out.empty() && out.back().is_label) {
      std::string named = out.back().text;
      while (!named.empty() && (named.back() == ':' || named.back() == ' ')) {
        named.pop_back();
      }
      /* (Blender's array label: a line right above the first component, rects in pixels.) */
      const bool above = out.back().placed && first.placed &&
                         std::abs(out.back().ymin - first.ymax) <= 4.0f;
      if (!named.empty() && (named == first.prop_name || above)) {
        text = named;
        out.pop_back();
      }
    }
    ReadRow whole = first;
    whole.json = "{\"prop\": " + json_string(first.path) + ", \"text\": " + json_string(text) +
                 "}";
    whole.key = first.data + "|" + first.path + "|-1";
    whole.text = text;
    whole.component = -1;
    whole.ymin = rows[i + size_t(n) - 1].ymin;
    out.push_back(std::move(whole));
    i += size_t(n) - 1;
  }
  rows = std::move(out);
}

/** `template_ID`'s browse button (its menu Blender's `id_search_menu`, a static function: known
 * by its name the first time, by its address after). */
static bool is_id_browse(const ui::Button &but)
{
  static void *known = nullptr;
  if (but.type != ui::ButtonType::Block || but.block_create_func == nullptr ||
      but.func_argN == nullptr)
  {
    return false;
  }
  void *fn = reinterpret_cast<void *>(but.block_create_func);
  if (known) {
    return fn == known;
  }
  Dl_info info = {};
  if (dladdr(fn, &info) && info.dli_sname && strstr(info.dli_sname, "id_search_menu")) {
    known = fn;
    return true;
  }
  return false;
}

/** -=S=- (interface, 12-15) `template_search`'s browse button (an Action's Slot: its menu is
 * Blender's `template_search_menu`, a static function, known as #is_id_browse knows its own). */
static bool is_search_browse(const ui::Button &but)
{
  static void *known = nullptr;
  if (but.type != ui::ButtonType::Block || but.block_create_func == nullptr ||
      but.func_argN == nullptr)
  {
    return false;
  }
  void *fn = reinterpret_cast<void *>(but.block_create_func);
  if (known) {
    return fn == known;
  }
  Dl_info info = {};
  if (dladdr(fn, &info) && info.dli_sname && strstr(info.dli_sname, "template_search_menu")) {
    known = fn;
    return true;
  }
  return false;
}

static bool same_line(const ui::Button &a, const ui::Button &b)
{
  const float mid_a = 0.5f * (a.rect.ymin + a.rect.ymax);
  return mid_a >= b.rect.ymin && mid_a <= b.rect.ymax;
}

/* (editors, 12-09: the 3D view's Selectability & Visibility, every type twice as a switch row.)
 * A label, then on its line only icon toggles (a boolean's button with an icon, no text and no
 * emboss: Blender's restriction columns): ONE row, the label with its icon and the toggles at its
 * end, `{"label", "icon", "toggles": [{"prop", "icon", "icon_off", "invert", "active"}]}`. A line
 * holding anything else is read as before. */

/** Whether a button is an icon toggle as above. */
static bool is_icon_toggle(const ui::Button &but)
{
  if (but.rnaprop == nullptr || but.rnapoin.data == nullptr ||
      RNA_property_type(but.rnaprop) != PROP_BOOLEAN || !but.str.empty() || but.icon == ICON_NONE ||
      !ELEM(but.emboss, ui::EmbossType::None, ui::EmbossType::NoneOrStatus))
  {
    return false;
  }
  return ELEM(but.type,
              ui::ButtonType::IconToggle,
              ui::ButtonType::IconToggleN,
              ui::ButtonType::Toggle,
              ui::ButtonType::ToggleN);
}

/** An icon's other state by Blender's names (`HIDE_OFF` / `HIDE_ON`, `RESTRICT_SELECT_OFF` /
 * `_ON`); empty when it has none. */
static std::string icon_other_state(const std::string &name)
{
  std::string other;
  if (name.size() > 4 && name.compare(name.size() - 4, 4, "_OFF") == 0) {
    other = name.substr(0, name.size() - 4) + "_ON";
  }
  else if (name.size() > 3 && name.compare(name.size() - 3, 3, "_ON") == 0) {
    other = name.substr(0, name.size() - 3) + "_OFF";
  }
  int value = 0;
  return !other.empty() && RNA_enum_value_from_id(rna_enum_icon_items, other.c_str(), &value) ?
             other :
             std::string();
}

/** An icon's family without its state (`HIDE`, `RESTRICT_SELECT`). */
static std::string icon_family(const std::string &name)
{
  for (const char *end : {"_OFF", "_ON"}) {
    const size_t n = strlen(end);
    if (name.size() > n && name.compare(name.size() - n, n, end) == 0) {
      return name.substr(0, name.size() - n);
    }
  }
  return name;
}

/** The icon toggles on `label`'s line, from `from` on, as one row's JSON (empty: the line holds
 * something else, or none). `r_last`: the line's last button. */
static std::string icon_toggles_row(const ui::Block &block,
                                    const int64_t from,
                                    const ui::Button &label,
                                    std::string *r_data,
                                    std::string *r_key,
                                    int64_t *r_last)
{
  struct Toggle {
    std::string path, icon_on, icon_off, family;
    bool invert = false, value = false, shown_off_icon = false;
  };
  std::vector<Toggle> toggles;
  std::string data;
  int64_t last = from - 1;
  for (int64_t j = from; j < block.buttons_ptrs.size(); j++) {
    const ui::Button &but = *block.buttons_ptrs[j];
    if (!same_line(label, but)) {
      break;
    }
    if (ELEM(but.type, ui::ButtonType::Sepr, ui::ButtonType::SeprLine, ui::ButtonType::SeprSpacer,
             ui::ButtonType::Decorator))
    {
      last = j;
      continue;
    }
    if (!is_icon_toggle(but)) {
      return "";
    }
    PointerRNA ptr = but.rnapoin;
    const std::string d = id_data_path(ptr.owner_id);
    const std::optional<std::string> path = RNA_path_from_ID_to_property(&ptr, but.rnaprop);
    if (d.empty() || !path || path->empty() || (!data.empty() && d != data)) {
      return "";
    }
    data = d;
    Toggle t;
    t.path = *path;
    const bool array = RNA_property_array_check(but.rnaprop);
    if (array && but.rnaindex < 0) {
      return "";
    }
    if (array) {
      t.path += "[" + std::to_string(but.rnaindex) + "]";
    }
    t.value = array ? RNA_property_boolean_get_index(&ptr, but.rnaprop, but.rnaindex) :
                      RNA_property_boolean_get(&ptr, but.rnaprop);
    t.invert = ELEM(but.type, ui::ButtonType::ToggleN, ui::ButtonType::IconToggleN) ||
               (but.drawflag & ui::BUT_CHECKBOX_INVERT);
    /* The icons by the value: the one shown now is the value's, the other by its name (an RNA
     * property's own consecutive icons: the next one is on). */
    if (RNA_property_flag(but.rnaprop) & PROP_ICONS_CONSECUTIVE) {
      t.icon_off = reader_icon_name(but.icon);
      t.icon_on = reader_icon_name(but.icon + 1);
      if (RNA_property_flag(but.rnaprop) & PROP_ICONS_REVERSE) {
        std::swap(t.icon_on, t.icon_off);
      }
    }
    else {
      const std::string shown = reader_icon_name(but.icon);
      std::string other = icon_other_state(shown);
      if (other.empty()) {
        other = shown;
      }
      t.icon_on = t.value ? shown : other;
      t.icon_off = t.value ? other : shown;
    }
    if (t.icon_on.empty() || t.icon_off.empty()) {
      return "";
    }
    t.family = icon_family(t.icon_on);
    /* (`HIDE_OFF`, `RESTRICT_VIEW_OFF`: the open eye, shown while the type is visible.) */
    t.shown_off_icon = t.value ? t.icon_on.size() > 4 &&
                                     t.icon_on.compare(t.icon_on.size() - 4, 4, "_OFF") == 0 :
                                 t.icon_off.size() > 4 &&
                                     t.icon_off.compare(t.icon_off.size() - 4, 4, "_OFF") == 0;
    toggles.push_back(std::move(t));
    last = j;
  }
  if (toggles.empty()) {
    return "";
  }
  /* Blender's rule for its restriction columns (the Outliner's, this popover's `rowsub.active`):
   * selecting greys out while the eye is closed. Read by the icons, the same whatever the values
   * are now (a set that changed with them would be shown again on every tap). */
  std::string visible;
  for (const Toggle &t : toggles) {
    if (ELEM(t.family, "HIDE", "RESTRICT_VIEW")) {
      /* Visible while the value is the one its open eye (`_OFF`) is shown for. */
      const bool visible_when = t.shown_off_icon ? t.value : !t.value;
      visible = (visible_when ? "" : "not ") + t.path;
      break;
    }
  }
  std::string json = "{\"label\": " + json_string(label.str);
  const std::string label_icon = reader_icon_name(label.icon);
  if (!label_icon.empty()) {
    json += ", \"icon\": " + json_string(label_icon);
  }
  json += ", \"toggles\": [";
  for (size_t i = 0; i < toggles.size(); i++) {
    const Toggle &t = toggles[i];
    json += std::string(i ? ", " : "") + "{\"prop\": " + json_string(t.path) +
            ", \"icon\": " + json_string(t.icon_on) + ", \"icon_off\": " + json_string(t.icon_off);
    if (t.invert) {
      json += ", \"invert\": true";
    }
    if (!visible.empty() && t.family == "RESTRICT_SELECT") {
      json += ", \"active\": " + json_string(visible);
    }
    json += "}";
  }
  *r_data = data;
  *r_key = data + "|" + toggles.front().path + "|toggles";
  *r_last = last;
  return json + "]}";
}

/** `pt` laid out `width_px` wide in the context `C` has now, as Blender lays it out (nothing is
 * drawn); the caller frees it. */
/** -=S=- (interface, 12-16) `pt` and its child panels as Blender lays a popover out
 * (`paneltype_draw_impl`): every child panel is a part that opens and closes, named by the
 * panel, closed at first when the panel is (`DEFAULT_CLOSED`), with the child's header in the
 * part's header. In a block of the reader's own Blender draws the children as plain rows, and
 * nothing says where one begins. */
static void panel_tree_draw(bContext *C, PanelType *pt, ui::Layout *layout, const bool header)
{
  ui::Layout *body = layout;
  if (header) {
    ui::Block *block = layout->block();
    const size_t before = block->buttons_ptrs.size();
    ui::PanelLayout part = layout->panel(C, pt->idname, pt->flag & PANEL_TYPE_DEFAULT_CLOSED);
    const char *label = CTX_IFACE_(pt->translation_context, pt->label);
    if (pt->draw_header) {
      Panel *panel = BKE_panel_new(pt);
      panel->flag = PNL_POPOVER;
      panel->layout = part.header;
      pt->draw_header(C, panel);
      panel->layout = nullptr;
      BKE_panel_free(panel);
    }
    bool labeled = false;
    for (size_t i = before; i < block->buttons_ptrs.size(); i++) {
      labeled |= !block->buttons_ptrs[i]->str.empty();
    }
    if (!labeled && label[0]) {
      part.header->label(label, ICON_NONE);
    }
    body = part.body;
  }
  if (body == nullptr) {
    return; /* (Closed: #panel_block_make_open opens it and draws again.) */
  }
  if (pt->draw) {
    Panel *panel = BKE_panel_new(pt);
    panel->flag = PNL_POPOVER;
    panel->layout = body;
    pt->draw(C, panel);
    panel->layout = nullptr;
    BKE_panel_free(panel);
  }
  for (LinkData &link : pt->children) {
    PanelType *child = static_cast<PanelType *>(link.data);
    if (child->poll == nullptr || child->poll(C, child)) {
      panel_tree_draw(C, child, body, true);
    }
  }
}

static ui::Block *panel_block_make(bContext *C,
                                   PanelType *pt,
                                   const int width_px,
                                   Panel *panel = nullptr,
                                   const bool tree = false)
{
  ui::Block *block = ui::block_begin(
      C, CTX_data_scene(C), CTX_wm_window(C), nullptr, "sharit_layout_reader", ui::EmbossType::Emboss);
  /* (A block made without a region is tagged as a menu; cleared, its buttons are made as in
   * Blender's region blocks, as the Outliner's reader does.) */
  block->flag &= ~ui::BLOCK_LOOP;
  block->auto_open = false;
  /* -=S=- (interface, 12-11) A panel of its own for the block, as a region's panel has: a panel
   * that lays out a part that opens and closes (`layout.panel()`, Blender's layout panels) keeps
   * its open state in the block's panel, and with none the app crashed (the Node Editor's
   * sidebar, Node > Properties). Freed with the block (#panel_block_free). */
  block->panel = panel ? panel : BKE_panel_new(pt);
  const uiStyle *style = ui::style_get_dpi();
  ui::Layout &layout = ui::block_layout(block,
                                        ui::LayoutDirection::Vertical,
                                        ui::LayoutType::Panel,
                                        0,
                                        0,
                                        std::max(width_px, 200),
                                        0,
                                        0,
                                        style);
  if (tree) {
    panel_tree_draw(C, pt, &layout, false);
  }
  else {
    ui::UI_paneltype_draw(C, pt, &layout);
  }
  ui::block_layout_resolve(block);
  return block;
}

/** Frees a block of #panel_block_make and its panel. */
static void panel_block_free(bContext *C, ui::Block *block)
{
  Panel *panel = block->panel;
  block->panel = nullptr;
  ui::block_free(C, block);
  if (panel) {
    BKE_panel_free(panel);
  }
}

/** The panel laid out a part that opens and closes (`layout.panel()`): the reader shows no such
 * part yet, and a closed one's rows aren't in the block at all. */
static bool panel_block_has_layout_panels(const ui::Block &block)
{
  return block.panel && block.panel->runtime &&
         !block.panel->runtime->layout_panels.headers.is_empty();
}

/** #panel_block_make with every part that opens and closes opened (the reader's rows and
 * #layout_reader_with_panel_block's button indices are the same block's). */
static ui::Block *panel_block_make_open(bContext *C,
                                        PanelType *pt,
                                        const int width_px,
                                        bool *r_closed_data_part,
                                        const bool tree = false,
                                        std::set<std::string> *r_closed_at_first = nullptr)
{
  ui::Block *block = panel_block_make(C, pt, width_px, nullptr, tree);
  *r_closed_data_part = false;
  /* -=S=- (interface, 12-12) Its parts that open and close (`layout.panel(idname)`, the paint
   * brushes' Color Jitter, Advanced...): their open state is the reader's own panel's
   * (`LayoutPanelState`, nobody's data), so every part is opened and the panel drawn again, and a
   * part a part opens too, until none is closed (a closed part's rows aren't in the block). The
   * parts' headers are labels and settings as any row, their rows follow: the whole panel. A part
   * whose state is someone's data (`layout.panel_prop`) is not opened: not whole when closed. */
  for (int pass = 0; pass < 8 && panel_block_has_layout_panels(*block); pass++) {
    bool opened = false;
    *r_closed_data_part = false;
    for (const LayoutPanelHeader &header : block->panel->runtime->layout_panels.headers) {
      PointerRNA owner = header.open_owner_ptr;
      if (owner.data == nullptr || RNA_boolean_get(&owner, header.open_prop_name.c_str())) {
        continue;
      }
      if (owner.type == RNA_LayoutPanelState) {
        /* (The reader's own temporary panel's state, not anyone's data, and gone with the block:
         * set as Blender sets it, `BKE_panel_layout_panel_state_ensure`; no door, no undo.) */
        LayoutPanelState *state = static_cast<LayoutPanelState *>(owner.data);
        state->flag |= LAYOUT_PANEL_STATE_FLAG_OPEN;
        if (r_closed_at_first && state->idname) {
          r_closed_at_first->insert(state->idname);
        }
        opened = true;
      }
      else {
        *r_closed_data_part = true;
      }
    }
    if (!opened) {
      break;
    }
    Panel *panel = block->panel;
    block->panel = nullptr;
    ui::block_free(C, block);
    panel->runtime->layout_panels.clear(); /* (This drawing's parts only.) */
    block = panel_block_make(C, pt, width_px, panel, tree);
  }
  return block;
}

/** -=S=- (interface, 12-11) `ptr`, a button's data, as the editor's tool's stored settings for an
 * operator: "tool_op:<operator>" (#resolve_data's root), "" when it is anything else. */
static std::string tool_settings_data(const ui::Block &block, const PointerRNA &ptr)
{
  bContext *C = static_cast<bContext *>(block.evil_C);
  if (C == nullptr || ptr.data == nullptr || ptr.type == nullptr ||
      !RNA_struct_is_a(ptr.type, RNA_OperatorProperties))
  {
    return "";
  }
  const char *idname = RNA_struct_identifier(ptr.type);
  if (idname == nullptr || WM_operatortype_find(idname, true) == nullptr) {
    return "";
  }
  const std::string root = std::string("tool_op:") + idname;
  const Roots roots = roots_from_context(C);
  const PointerRNA stored = resolve_data(roots, root);
  return stored.data == ptr.data ? root : "";
}

/** -=S=- (interface, 12-14) Where `target` is under `root`, as an RNA path from it ("" for the
 * root itself, "scopes.histogram", "inputs[3]"): through its pointer settings that are not
 * data-blocks, `depth` levels down, and a node's sockets. None: not there. */
static std::optional<std::string> struct_path_under(PointerRNA &root,
                                                    const void *target,
                                                    const StructRNA *target_type,
                                                    const int depth)
{
  if (root.data == nullptr || root.type == nullptr) {
    return std::nullopt;
  }
  /* -=S=- (interface, 12-16) The same struct, not only the same address: a struct of settings
   * can live at its owner's address (the File Browser's `params.filter_asset_id` is its
   * `params`). By the address alone the Asset Browser's eight type filters were named as
   * settings of `params`, which has none of them, and none showed. */
  if (root.data == target &&
      (target_type == nullptr || RNA_struct_is_a(root.type, target_type) ||
       RNA_struct_is_a(target_type, root.type)))
  {
    return std::string();
  }
  if (depth <= 0) {
    return std::nullopt;
  }
  std::optional<std::string> found;
  RNA_STRUCT_BEGIN (&root, prop) {
    const PropertyType type = RNA_property_type(prop);
    const char *identifier = RNA_property_identifier(prop);
    if (type == PROP_POINTER) {
      StructRNA *to = RNA_property_pointer_type(&root, prop);
      if (to == nullptr || RNA_struct_is_ID(to) || STREQ(identifier, "rna_type")) {
        continue;
      }
      PointerRNA child = RNA_property_pointer_get(&root, prop);
      if (const std::optional<std::string> rest = struct_path_under(
              child, target, target_type, depth - 1)) {
        found = rest->empty() ? std::string(identifier) : std::string(identifier) + "." + *rest;
        break;
      }
    }
    else if (type == PROP_COLLECTION && RNA_struct_is_a(root.type, RNA_Node) &&
             (STREQ(identifier, "inputs") || STREQ(identifier, "outputs")))
    {
      int index = 0;
      RNA_PROP_BEGIN (&root, item, prop) {
        if (item.data == target) {
          found = std::string(identifier) + "[" + std::to_string(index) + "]";
          break;
        }
        index++;
      }
      RNA_PROP_END;
      if (found) {
        break;
      }
    }
    else if (type == PROP_COLLECTION &&
             ((RNA_struct_is_a(root.type, RNA_Driver) && STREQ(identifier, "variables")) ||
              (RNA_struct_is_a(root.type, RNA_DriverVariable) && STREQ(identifier, "targets"))))
    {
      /* -=S=- (interface, 12-16) A driver's variables and a variable's targets (the Drivers
       * editor's Driver panel): "driver.variables[1].targets[0]" under the active F-Curve. */
      int index = 0;
      RNA_PROP_BEGIN (&root, item, prop) {
        PointerRNA child = item;
        if (const std::optional<std::string> rest = struct_path_under(
              child, target, target_type, depth - 1)) {
          found = std::string(identifier) + "[" + std::to_string(index) + "]" +
                  (rest->empty() ? "" : "." + *rest);
          break;
        }
        index++;
      }
      RNA_PROP_END;
      if (found) {
        break;
      }
    }
  }
  RNA_STRUCT_END;
  return found;
}

/** -=S=- (interface, 12-14) A setting Blender gives no path from a data-block (its struct has
 * none: a keyframe, a driver, an editor's scopes, a clip's proxy; or its data-block is another's
 * own: a material's node tree), named from what the editor's panels are about instead: the
 * context's roots (`sharit_panel_bind.cc`: the active node, the active F-Curve and keyframe, the
 * editor's space, the preferences), the setting's data-block and the way down from there, or
 * the data-block that owns the setting's own (a material for its node tree).
 * Found again by that name each time it is used, so a row follows the active node or keyframe.
 * False: no name. */
static bool context_setting_name(bContext *C,
                                 const PointerRNA &ptr,
                                 PropertyRNA *prop,
                                 std::string *r_data,
                                 std::string *r_path)
{
  if (C == nullptr || ptr.data == nullptr || prop == nullptr) {
    return false;
  }
  const Roots roots = roots_from_context(C);
  const std::pair<const char *, PointerRNA> named[] = {
      {"active_node", roots.active_node},
      {"active_keyframe", roots.active_keyframe},
      {"active_fcurve", roots.active_fcurve},
      {"space", roots.space},
      {"preferences", roots.preferences},
  };
  const std::string identifier = RNA_property_identifier(prop);
  for (const auto &[name, pointer] : named) {
    PointerRNA root = pointer;
    if (const std::optional<std::string> under = struct_path_under(
            root, ptr.data, ptr.type, 3)) {
      *r_data = under->empty() ? std::string(name) : std::string(name) + "." + *under;
      *r_path = identifier;
      return true;
    }
  }
  if (ID *own = ptr.owner_id; own != nullptr && (own->flag & ID_FLAG_EMBEDDED_DATA)) {
    /* Another data-block's own (a material's node tree): from its owner, through the owner's
     * setting that holds it ("node_tree"), then Blender's path inside it. */
    ID *owner = BKE_id_owner_get(own);
    const std::string data = id_data_path(owner);
    PointerRNA inside = ptr;
    const std::optional<std::string> rest = RNA_path_from_ID_to_property(&inside, prop);
    if (owner != nullptr && !data.empty() && rest && !rest->empty()) {
      PointerRNA root = RNA_id_pointer_create(owner);
      const char *holder = nullptr;
      RNA_STRUCT_BEGIN (&root, held) {
        if (RNA_property_type(held) == PROP_POINTER &&
            RNA_property_pointer_get(&root, held).data == own)
        {
          holder = RNA_property_identifier(held);
          break;
        }
      }
      RNA_STRUCT_END;
      if (holder != nullptr) {
        *r_data = data;
        *r_path = std::string(holder) + "." + *rest;
        return true;
      }
    }
    return false;
  }
  if (const std::string data = id_data_path(ptr.owner_id); !data.empty()) {
    PointerRNA root = RNA_id_pointer_create(ptr.owner_id);
    if (const std::optional<std::string> under = struct_path_under(
            root, ptr.data, ptr.type, 3)) {
      if (!under->empty()) {
        *r_data = data;
        *r_path = *under + "." + identifier;
        return true;
      }
    }
  }
  return false;
}

std::string layout_reader_json_string(const std::string &s)
{
  return json_string(s);
}

ReadPanel layout_reader_read_panel(bContext *C, PanelType *pt, const int width_px)
{
  ReadPanel out;
  if (C == nullptr || pt == nullptr || pt->draw == nullptr) {
    out.whole = false;
    return out;
  }
  bool closed_data_part = false;
  ui::Block *block = panel_block_make_open(C, pt, width_px, &closed_data_part);
  out = layout_reader_read_block(*block,
                                 pt->idname,
                                 CTX_IFACE_(pt->translation_context, pt->label),
                                 pt->flag & PANEL_TYPE_DEFAULT_CLOSED);
  /* (A part closed on its data, `layout.panel_prop`: #layout_reader_read_block says so.) */
  panel_block_free(C, block);
  return out;
}

ReadPanel layout_reader_read_popover(bContext *C,
                                     PanelType *pt,
                                     const std::string &id,
                                     const int width_px)
{
  ReadPanel out;
  if (C == nullptr || pt == nullptr || pt->draw == nullptr) {
    out.whole = false;
    return out;
  }
  bool closed_data_part = false;
  std::set<std::string> closed_at_first;
  ui::Block *block = panel_block_make_open(
      C, pt, width_px, &closed_data_part, true, &closed_at_first);
  ReadOptions options;
  options.parts = true;
  options.closed_parts = &closed_at_first;
  out = layout_reader_read_block(*block, id, "", false, options);
  panel_block_free(C, block);
  return out;
}

bool layout_reader_with_panel_block(bContext *C,
                                    PanelType *pt,
                                    const int width_px,
                                    const FunctionRef<void(ui::Block &block)> fn)
{
  if (C == nullptr || pt == nullptr || pt->draw == nullptr) {
    return false;
  }
  bool closed_data_part = false;
  ui::Block *block = panel_block_make_open(C, pt, width_px, &closed_data_part);
  fn(*block);
  panel_block_free(C, block);
  return true;
}

/** `region`'s top-level panel type `idname` (null: none). */
static PanelType *region_panel_type(ARegion *region, const std::string &idname)
{
  if (region == nullptr || region->runtime == nullptr || region->runtime->type == nullptr) {
    return nullptr;
  }
  for (PanelType &pt : region->runtime->type->paneltypes) {
    if (pt.parent == nullptr && idname == pt.idname) {
      return &pt;
    }
  }
  return nullptr;
}

/** The width the sidebar's panels are read at (`sidebar_category_read`'s). */
static int region_read_width(const ARegion *region)
{
  return region->winx > 100 ? region->winx : 500;
}

static bool blender_button_is_number(const ui::Button &but)
{
  return ELEM(but.type, ui::ButtonType::Num, ui::ButtonType::NumSlider);
}

std::vector<BlenderButtonValue> layout_reader_button_values(bContext *C,
                                                            ARegion *region,
                                                            const std::string &panel_idname)
{
  std::vector<BlenderButtonValue> out;
  PanelType *pt = region_panel_type(region, panel_idname);
  layout_reader_with_panel_block(C, pt, pt ? region_read_width(region) : 0, [&](ui::Block &block) {
    out.resize(size_t(block.buttons_ptrs.size()));
    for (int64_t i = 0; i < block.buttons_ptrs.size(); i++) {
      ui::Button *but = block.buttons_ptrs[i].get();
      if (but->poin == nullptr || but->rnaprop != nullptr) {
        continue;
      }
      BlenderButtonValue &v = out[size_t(i)];
      v.found = true;
      v.number = blender_button_is_number(*but);
      v.value = v.number ? ui::button_value_get(but) : 0.0;
      v.pushed = v.number ? false : ui::button_is_pushed(but) != 0;
    }
  });
  return out;
}

bool layout_reader_button_apply(bContext *C,
                                ARegion *region,
                                const std::string &panel_idname,
                                const int index,
                                const bool number,
                                const double value,
                                const bool undo)
{
  PanelType *pt = region_panel_type(region, panel_idname);
  bool ran = false;
  /* (Blender's panels take their starting values from the evaluated data as they are drawn: the
   * Transform panel's Dimensions keep the evaluated size and the scale as "before". Between two
   * clicks Blender has redrawn, so evaluated again; two applies in a row here (a drag's moves, a
   * typed value's change then its end) must see the first one's result the same way.) */
  if (pt) {
    CTX_data_ensure_evaluated_depsgraph(C);
  }
  layout_reader_with_panel_block(C, pt, pt ? region_read_width(region) : 0, [&](ui::Block &block) {
    if (index < 0 || index >= block.buttons_ptrs.size()) {
      return;
    }
    ui::Button *but = block.buttons_ptrs[index].get();
    /* -=S=- (interface, 12-16) A push button with a function of its own: pressed as it is. */
    const bool press = but->type == ui::ButtonType::But && but->poin == nullptr;
    if ((but->poin == nullptr && !press) || but->rnaprop != nullptr ||
        (but->flag & ui::BUT_DISABLED) || blender_button_is_number(*but) != number ||
        door::held_by_a_tool(C, but->optype)) /* (-=S=- interface, 12-25) */
    {
      return;
    }
    if (!press && !number && (ui::button_is_pushed(but) != 0) == (value != 0.0)) {
      ran = true; /* (Pressed as asked already.) */
      return;
    }
    /* (Blender's execute wants the block in the region's list, for its time: as the Outliner's
     * and the Action editor's native rows run Blender's buttons.) */
    BLI_addtail(&region->runtime->uiblocks, &block);
    if (number) {
      ui::button_execute_value(C, region, but, value);
    }
    else {
      ui::button_execute(C, region, but);
    }
    if (undo) {
      ui::button_undo_queue(but);
    }
    BLI_remlink(&region->runtime->uiblocks, &block);
    /* Its postponed functions now, as after an event: the button's function, the block's handle
     * function (the Transform panel's `do_view3d_region_buttons`) and the undo push. */
    ui::button_funcs_after_apply(C);
    ran = true;
  });
  return ran;
}

/** -=S=- (interface, 12-16) See #read_first_unbound. */
static std::string section_first_unbound(const Roots &roots,
                                         const SectionDesc &section,
                                         const PointerRNA &parent)
{
  const PointerRNA data = section.data.empty() ? parent : resolve_data(roots, section.data);
  if (data.data == nullptr) {
    return "rows whose data is not found again [" + section.data + "]";
  }
  auto row_lost = [&](const RowDesc &rd) -> std::string {
    if (ELEM(rd.kind, RowKind::Property, RowKind::IDPicker) && !rd.prop.empty() &&
        !resolve_property(roots, data, rd.prop, -1).valid())
    {
      return "a setting not found again by its name [" +
             (section.data.empty() ? "" : section.data + ".") + rd.prop +
             (rd.text.empty() ? "" : ", '" + rd.text + "'") + "] (" +
             resolve_property_why_not(roots, data, rd.prop) + ")";
    }
    return "";
  };
  for (const RowDesc &rd : section.rows) {
    if (const std::string lost = row_lost(rd); !lost.empty()) {
      return lost;
    }
    for (const RowDesc &segment : rd.segments) {
      if (const std::string lost = row_lost(segment); !lost.empty()) {
        return lost;
      }
    }
  }
  for (const SectionDesc &child : section.children) {
    if (const std::string lost = section_first_unbound(roots, child, data); !lost.empty()) {
      return lost;
    }
  }
  return "";
}

/** -=S=- (interface, 12-16: the master's guard) The first thing of a read section that would
 * not show: a section whose data does not resolve (the host hides it without a word), a setting
 * its data does not have (the host builds no row for it). Empty: every row is found again. */
static std::string read_first_unbound(bContext *C, const std::string &section_json)
{
  const std::shared_ptr<PanelSetDesc> desc = panel_set_parse(
      "sharit_reader_guard",
      "{\"root\": \"scene\", \"needs\": \"\", \"sections\": [" + section_json + "]}");
  if (desc == nullptr) {
    return "rows the host cannot parse";
  }
  const Roots roots = roots_from_context(C);
  const PointerRNA root = resolve_data(roots, "scene");
  for (const SectionDesc &section : desc->sections) {
    if (const std::string lost = section_first_unbound(roots, section, root); !lost.empty()) {
      return lost;
    }
  }
  return "";
}

ReadPanel layout_reader_read_block(const ui::Block &block_ref,
                                   const std::string &id,
                                   const std::string &title,
                                   const bool closed,
                                   const ReadOptions &options)
{
  ReadPanel out;
  const ui::Block *block = &block_ref;
  std::vector<ReadRow> rows;
  std::string label;            /* A label waiting for the control on its line. */
  const ui::Button *label_but = nullptr;
  auto flush_label = [&]() {
    /* (A label that only says the panel's name again, as many add-ons draw at the top of their
     * box, is the section's title already.) */
    if (!label.empty() && !(rows.empty() && label == title)) {
      rows.push_back({"", "{\"label\": " + json_string(label) + "}", ""});
      rows.back().text = label;
      rows.back().is_label = true;
      if (label_but) {
        rows.back().ymin = label_but->rect.ymin;
        rows.back().ymax = label_but->rect.ymax;
        rows.back().placed = true;
      }
    }
    label.clear();
    label_but = nullptr;
  };
  std::vector<std::string> wheels; /* -=S=- (interface, 12-12) Color wheels' row keys. */
  /* -=S=- (interface, 12-12) A curve template (`template_curve_mapping`): its toolbar's buttons
   * (zoom, clipping, tools) come before its curve, held here until it is known whether a curve
   * row follows; after the curve row, the template's own buttons (the selected point's values, its
   * handle types, presets) are the native curve's. */
  std::vector<std::string> held_unread;
  bool after_curve = false;
  std::vector<PointerRNA> owners_seen; /* The structs whose settings were read, newest last. */
  auto unread_held = [&](const std::string &kind) { held_unread.push_back(kind); };
  auto unread = [&](const std::string &what) {
    out.whole = false;
    if (std::find(out.unread.begin(), out.unread.end(), what) == out.unread.end()) {
      out.unread.push_back(what);
    }
  };

  /* A `template_ID` read as one ID picker row: its browse button, then the template's other
   * buttons on its line (the name, New, Open, unlink) taken into that row. */
  const ui::Button *template_but = nullptr;
  int template_row = -1;
  int64_t but_index = -1;
  int64_t skip_through = -1; /* (editors, 12-09: an icon toggles row's buttons, read already.) */
  /* -=S=- (interface, 12-16) Every row keeps the place of the button it was read from (a part
   * that opens and closes is known by its place, below). */
  const ui::Button *placing_but = nullptr;
  auto place_rows = [&]() {
    for (auto it = rows.rbegin(); it != rows.rend() && !it->placed; ++it) {
      if (placing_but) {
        it->ymin = placing_but->rect.ymin;
        it->ymax = placing_but->rect.ymax;
      }
      it->placed = true;
    }
  };
  for (const std::unique_ptr<ui::Button> &ptr : block->buttons_ptrs) {
    const ui::Button &but = *ptr;
    place_rows();
    placing_but = &but;
    out.buttons++;
    but_index++;
    if (but_index <= skip_through) {
      continue;
    }
    if (but.type == ui::ButtonType::TextBox && but.rnaprop && but.rnapoin.data &&
        RNA_struct_is_a(but.rnapoin.type, RNA_Node) &&
        but.rnapoin.data_as<bNode>()->is_type("NodeComment"_ustr))
    {
      /* -=S=- (editors, 12-25, A90) A comment's text: a row of one line loses its line breaks. It
       * is typed in the node's own settings (`sharit_node_inspector.mm`), which keep them. */
      continue;
    }
    {
      const bool own = but.rnaprop == nullptr && but.optype == nullptr &&
                       but.type != ui::ButtonType::Label && !is_id_browse(but) &&
                       !is_search_browse(but) &&
                       !ui::button_paneltype_get(const_cast<ui::Button *>(&but)) &&
                       !ui::button_menutype_get(const_cast<ui::Button *>(&but));
      if (after_curve && own) {
        continue; /* (The curve template's own button: the native curve's.) */
      }
      after_curve = false;
      if (!own) {
        for (const std::string &kind : held_unread) {
          unread(kind);
        }
        held_unread.clear();
      }
      if (but.rnaprop && but.rnapoin.data &&
          (owners_seen.empty() || owners_seen.back().data != but.rnapoin.data))
      {
        owners_seen.push_back(but.rnapoin);
      }
    }
    if (but.type == ui::ButtonType::Curve && but.rnaprop == nullptr && but.poin != nullptr) {
      /* The curve: a CurveMapping pointer of a struct read just before (the brush's falloff,
       * `Brush.curve_distance_falloff`; a pressure curve), as a native curve row. */
      std::string cdata, cpath;
      for (auto it = owners_seen.rbegin(); it != owners_seen.rend() && cpath.empty(); ++it) {
        PointerRNA owner = *it;
        RNA_STRUCT_BEGIN (&owner, prop) {
          if (RNA_property_type(prop) == PROP_POINTER &&
              RNA_property_pointer_type(&owner, prop) == RNA_CurveMapping &&
              RNA_property_pointer_get(&owner, prop).data == but.poin)
          {
            const std::optional<std::string> path = RNA_path_from_ID_to_property(&owner, prop);
            cdata = id_data_path(owner.owner_id);
            if (path && !cdata.empty()) {
              cpath = *path;
            }
            break;
          }
        }
        RNA_STRUCT_END;
      }
      if (!cpath.empty()) {
        held_unread.clear();
        flush_label();
        rows.push_back({cdata, "{\"curve\": " + json_string(cpath) + "}", cdata + "|" + cpath});
        after_curve = true;
        continue;
      }
    }
    if (template_but && same_line(*template_but, but) && but.rect.xmin >= template_but->rect.xmin) {
      if (but.optype) {
        const StringRef op = but.optype->idname;
        const char *key = op.endswith("_new") || op.endswith(".new") ? "new" :
                          op.endswith("open")                         ? "open" :
                          op.find("unlink") != StringRef::not_found  ? "unlink" :
                                                                         nullptr;
        if (key && template_row >= 0) {
          std::string &json = rows[size_t(template_row)].json;
          json.insert(json.size() - 1, std::string(", \"") + key + "\": " + json_string(py_idname(but.optype)));
        }
      }
      continue; /* (The name field, the user count, fake user, the unlink X: the picker's own.) */
    }
    template_but = nullptr;
    if (is_search_browse(but)) {
      /* -=S=- (interface, 12-15) `template_search` (an Action's Slot under its Action): one
       * picker row, the pointer setting with the collection its choices come from (the row
       * form of Blender's `prop_search`). Read now, while the block lives, and not kept. */
      /* Blender's `TemplateSearch` (`interface_template_search.cc`, private there) begins with
       * `RNACollectionSearch` (`interface_intern.hh`): the pointer setting the menu sets and
       * its property, then the collection its choices come from and its property. */
      const char *arg = static_cast<const char *>(but.func_argN);
      const size_t pair = sizeof(PointerRNA) + sizeof(PropertyRNA *);
      PointerRNA target = *reinterpret_cast<const PointerRNA *>(arg);
      PropertyRNA *target_prop = *reinterpret_cast<PropertyRNA *const *>(arg +
                                                                         sizeof(PointerRNA));
      const void *search_data = reinterpret_cast<const PointerRNA *>(arg + pair)->data;
      PropertyRNA *search_prop = *reinterpret_cast<PropertyRNA *const *>(
          arg + pair + sizeof(PointerRNA));
      std::string data = target.data ? id_data_path(target.owner_id) : std::string();
      std::optional<std::string> path = (target.data && target_prop) ?
                                            RNA_path_from_ID_to_property(&target,
                                                                         target_prop) :
                                            std::nullopt;
      if ((data.empty() || !path || path->empty()) && target.data && target_prop) {
        std::string cdata, cpath;
        if (context_setting_name(static_cast<bContext *>(block->evil_C), target,
                                 target_prop, &cdata, &cpath))
        {
          data = cdata;
          path = cpath;
        }
      }
      /* (The choices are named beside the setting: the same struct's collection.) */
      if (data.empty() || !path || path->empty() || search_prop == nullptr ||
          search_data != target.data)
      {
        unread("a search menu with no path from its data-block");
        flush_label();
        continue;
      }
      /* (Read from the setting's own struct, which holds the collection too: the row's form
       * of a path "relative to the row's data", `picker_search_collection`.) */
      const std::string search = RNA_property_identifier(search_prop);
      std::string text = RNA_property_ui_name(target_prop);
      if (label_but && same_line(*label_but, but)) {
        text = label;
        label.clear();
        label_but = nullptr;
      }
      flush_label();
      rows.push_back({data,
                      "{\"prop\": " + json_string(*path) + ", \"search\": " +
                          json_string(search) + ", \"text\": " + json_string(text) + "}",
                      data + "|" + *path + "|-1"});
      /* (Its name field, New and unassign on its line are the picker's own, as a
       * `template_ID`'s; no key is added to a setting's row.) */
      template_but = &but;
      template_row = -1;
      continue;
    }
    if (is_id_browse(but)) {
      /* The browse button's argument is Blender's `TemplateID` (`interface_template_id.cc`,
       * private there), which starts with the owner's pointer, then its property: read now,
       * while the block lives, and not kept. */
      PointerRNA owner = *static_cast<const PointerRNA *>(but.func_argN);
      PropertyRNA *owner_prop = *reinterpret_cast<PropertyRNA *const *>(
          static_cast<const char *>(but.func_argN) + sizeof(PointerRNA));
      std::string data = id_data_path(owner.owner_id);
      std::optional<std::string> path = (owner.data && owner_prop) ?
                                            RNA_path_from_ID_to_property(&owner, owner_prop) :
                                            std::nullopt;
      if (!data.empty() && owner.data == nullptr && owner.type == RNA_AnimData && owner_prop) {
        /* -=S=- (interface, 12-15) `template_action` on a data-block with no animation data yet
         * (a typed pointer with no data, Blender's own way there): named as it will be. */
        path = std::string("animation_data.") + RNA_property_identifier(owner_prop);
      }
      if (data.empty() || !path || path->empty()) {
        /* -=S=- (interface, 12-15) Named from the context's roots or its data-block's owner (an
         * Action of animation data, which has no path; a material's node tree's annotation). */
        std::string cdata, cpath;
        if (owner_prop != nullptr &&
            context_setting_name(static_cast<bContext *>(block->evil_C), owner, owner_prop,
                                 &cdata, &cpath))
        {
          data = cdata;
          path = cpath;
        }
      }
      if (data.empty() || !path || path->empty()) {
        unread("a data-block picker with no path from its data-block");
        flush_label();
        continue;
      }
      std::string text = "-";
      if (label_but && same_line(*label_but, but)) {
        text = label;
        label.clear();
        label_but = nullptr;
      }
      flush_label();
      rows.push_back({data, "{\"id_picker\": " + json_string(*path) + ", \"text\": " + json_string(text) + "}",
                      data + "|" + *path});
      template_but = &but;
      template_row = int(rows.size()) - 1;
      continue;
    }
    switch (but.type) {
      case ui::ButtonType::Sepr:
      case ui::ButtonType::SeprLine:
      case ui::ButtonType::SeprSpacer:
      case ui::ButtonType::Decorator:
      case ui::ButtonType::Roundbox: /* (A box's outline, `layout.box()`: its rows are read.) */
        continue;
      case ui::ButtonType::Label:
        if (but.rnaprop == nullptr) {
          flush_label();
          if (!but.str.empty()) {
            /* (editors, 12-09) A label and only icon toggles on its line: one row. */
            std::string data, key;
            const std::string json = icon_toggles_row(*block, but_index + 1, but, &data, &key, &skip_through);
            if (!json.empty()) {
              rows.push_back({data, json, key});
              continue;
            }
            label = but.str;
            label_but = &but;
          }
          continue;
        }
        break;
      default:
        break;
    }
    /* A property. */
    if (but.rnaprop && but.rnapoin.data) {
      PointerRNA rnapoin = but.rnapoin;
      const PropertyType type = RNA_property_type(but.rnaprop);
      const bool pointer_to_id = type == PROP_POINTER &&
                                 RNA_struct_is_ID(RNA_property_pointer_type(&rnapoin, but.rnaprop));
      if (ELEM(but.type, ui::ButtonType::HsvCircle, ui::ButtonType::HsvCube) && type == PROP_FLOAT) {
        /* -=S=- (interface, 12-12) A color wheel (`template_color_picker`): Blender draws the
         * same color's field beside it (the paint brushes' `prop(..., "color")`), and that field's
         * row opens the system color picker. Read when that row is there (checked below). */
        const std::string wdata = id_data_path(rnapoin.owner_id);
        const std::optional<std::string> wpath = RNA_path_from_ID_to_property(&rnapoin, but.rnaprop);
        wheels.push_back(wdata.empty() || !wpath ? std::string() : wdata + "|" + *wpath + "|-1");
        flush_label();
        continue;
      }
      if (!(ELEM(type, PROP_BOOLEAN, PROP_INT, PROP_FLOAT, PROP_ENUM, PROP_STRING) || pointer_to_id) ||
          ELEM(but.type, ui::ButtonType::ListBox, ui::ButtonType::ListRow, ui::ButtonType::ColorBand,
               ui::ButtonType::Curve, ui::ButtonType::CurveProfile, ui::ButtonType::HsvCube,
               ui::ButtonType::HsvCircle))
      {
        unread(std::string("a ") + RNA_property_identifier(but.rnaprop) + " control");
        flush_label();
        continue;
      }
      std::string data = id_data_path(rnapoin.owner_id);
      std::optional<std::string> path = RNA_path_from_ID_to_property(&rnapoin, but.rnaprop);
      if (data.empty() && rnapoin.owner_id == nullptr) {
        /* -=S=- (interface, 12-11) A tool's own settings (the Active Tool panel's: Blender's
         * `tool.operator_properties(...)`, kept in the editor's tool, no data-block): the tool
         * root `tool_op:<operator>` names them (`sharit_panel_bind.cc`), when they are the ones the
         * editor's tool keeps now. */
        if (const std::string tool_data = tool_settings_data(*block, rnapoin); !tool_data.empty()) {
          data = tool_data;
          path = std::string(RNA_property_identifier(but.rnaprop));
        }
      }
      if (!data.empty() && path && !path->empty() && rnapoin.owner_id) {
        /* -=S=- (interface, 12-16) Blender's path from the data-block is checked: for a struct
         * with no path of its own (the Clip Editor's `clip_user`, the space's, owned by the
         * screen) it is the setting's name alone, which the data-block does not have; the
         * guard below refused the Clip Editor's Proxy panel for it. Named from the context
         * instead, when the path does not lead back to the setting. */
        PointerRNA id_ptr = RNA_id_pointer_create(rnapoin.owner_id);
        PointerRNA found_ptr;
        PropertyRNA *found_prop = nullptr;
        if (!RNA_path_resolve_property(&id_ptr, path->c_str(), &found_ptr, &found_prop) ||
            found_prop != but.rnaprop || found_ptr.data != rnapoin.data)
        {
          data.clear();
          path.reset();
        }
      }
      if (data.empty() || !path || path->empty()) {
        /* -=S=- (interface, 12-14) Named from the context's roots, when it is under one. */
        std::string cdata, cpath;
        if (context_setting_name(static_cast<bContext *>(block->evil_C), rnapoin, but.rnaprop,
                                 &cdata, &cpath))
        {
          data = cdata;
          path = cpath;
        }
      }
      if (data.empty() || !path || path->empty()) {
        unread("a setting with no path from its data-block");
        flush_label();
        continue;
      }
      const bool array = RNA_property_array_check(but.rnaprop);
      /* (A row is one element only for a number or a toggle with its index (below); any other
       * array button, Blender's icon-only lock toggles drawn one per element, is the whole array:
       * its elements are one row.) -=S=- 12-09 */
      const bool one_element = array && but.rnaindex >= 0 &&
                               ELEM(but.type, ui::ButtonType::Num, ui::ButtonType::NumSlider,
                                    ui::ButtonType::Toggle, ui::ButtonType::Checkbox);
      const int index = one_element ? but.rnaindex : -1;
      const std::string key = data + "|" + *path + "|" + std::to_string(index);
      if (!rows.empty() && rows.back().key == key) {
        continue; /* (An expanded enum's other items, a vector's: one row.) */
      }
      /* (An expanded enum's button says its item, not the setting; Blender draws the row of items
       * with no name of its own, so the row has none: "-".) */
      /* (An enum menu's button says its value; its name, when Blender draws one, is a label
       * beside it: `prop(..., text="")` draws the value alone.) -=S=- 12-09 */
      std::string text = ELEM(but.type, ui::ButtonType::Row, ui::ButtonType::Menu) ?
                             std::string("-") :
                             but.str;
      /* (A number button's text ends in Blender's separator, "Pass Index: ".) */
      while (!text.empty() && (text.back() == ' ' || text.back() == ':')) {
        text.pop_back();
      }
      /* -=S=- (interface, 12-16) The label on its line names it only when it has no name of its
       * own. A column's heading (`layout.column(heading="Playback")`) is a label on the line
       * of the column's first control, which keeps its own text: the Timeline's Playback showed
       * "Playback" for Limit to Frame Range and "Show" for Subframes. The heading stays a label
       * row above. */
      if (label_but && same_line(*label_but, but) && (text.empty() || text == "-")) {
        text = label;
        label.clear();
        label_but = nullptr;
      }
      flush_label();
      std::string json = "{\"prop\": " + json_string(*path);
      if (!text.empty()) {
        json += ", \"text\": " + json_string(text);
      }
      /* (`invert_checkbox=True`: shown on while the value is off.) */
      if (ELEM(but.type, ui::ButtonType::CheckboxN, ui::ButtonType::ToggleN, ui::ButtonType::IconToggleN) ||
          (but.drawflag & ui::BUT_CHECKBOX_INVERT))
      {
        json += ", \"invert\": true";
      }
      if (one_element) {
        json += ", \"index\": " + std::to_string(but.rnaindex);
      }
      json += "}";
      rows.push_back({data, json, key});
      rows.back().text = text;
      rows.back().path = *path;
      rows.back().is_bool = type == PROP_BOOLEAN && !array;
      if (one_element && ELEM(but.type, ui::ButtonType::Num, ui::ButtonType::NumSlider) &&
          !(but.drawflag & ui::BUT_CHECKBOX_INVERT))
      {
        rows.back().component = but.rnaindex;
        rows.back().array_length = RNA_property_array_length(
            const_cast<PointerRNA *>(&but.rnapoin), but.rnaprop);
        rows.back().prop_name = RNA_property_ui_name(but.rnaprop);
      }
      continue;
    }
    /* An operator. */
    if (but.optype) {
      bool props_ok = true;
      const std::string props = op_props_json(but.opptr, &props_ok);
      if (!props_ok) {
        unread("an operator setting the engine can't pass");
        flush_label();
        continue;
      }
      flush_label();
      std::string json = "{\"operator\": " + json_string(py_idname(but.optype)) +
                         ", \"props\": " + props;
      const std::string text = but.str.empty() ? "-" : but.str;
      json += ", \"text\": " + json_string(text);
      const std::string icon = reader_icon_name(but.icon);
      if (!icon.empty()) {
        json += ", \"icon\": " + json_string(icon);
      }
      rows.push_back({"", json + "}", "", true, but.rect.ymin, but.rect.ymax});
      continue;
    }
    /* A menu. */
    if (ELEM(but.type, ui::ButtonType::Pulldown, ui::ButtonType::Menu)) {
      if (MenuType *mt = ui::button_menutype_get(&but)) {
        flush_label();
        /* (`menu(..., text="", icon=...)` with a menu of no label: the icon alone, "-".)
         * -=S=- 12-09 */
        std::string text = but.str.empty() ? std::string(mt->label) : but.str;
        const std::string icon = reader_icon_name(but.icon);
        std::string extra;
        if (text.empty() && !icon.empty()) {
          text = "-";
        }
        if (!icon.empty()) {
          extra = ", \"icon\": " + json_string(icon);
        }
        rows.push_back({"",
                        "{\"operator\": \"wm.call_menu\", \"props\": {\"name\": " +
                            json_string(mt->idname) + "}, \"text\": " + json_string(text) +
                            extra + "}",
                        "",
                        true,
                        but.rect.ymin,
                        but.rect.ymax});
        continue;
      }
    }
    /* -=S=- (interface, 12-12) An asset shelf's popover (`template_asset_shelf_popover`: Paint's
     * Brush Asset): the shelf as SHARiT's built-in sets open it, `wm.call_asset_shelf_popover`
     * with the shelf's name (the button's context, `asset_shelf_idname`), which the popups hook
     * shows as the native shelf grid. The button's title is Blender's (the brush's name). */
    if (but.context != nullptr) {
      if (const PanelType *ppt = ui::button_paneltype_get(const_cast<ui::Button *>(&but));
          ppt && STREQ(ppt->idname, "ASSETSHELF_PT_popover_panel"))
      {
        if (const std::optional<StringRefNull> shelf = CTX_store_string_lookup(
                but.context, "asset_shelf_idname"))
        {
          flush_label();
          rows.push_back({"",
                          "{\"operator\": \"wm.call_asset_shelf_popover\", \"props\": {\"name\": " +
                              json_string(*shelf) + "}, \"text\": " +
                              json_string(but.str.empty() ? "-" : but.str) +
                              ", \"icon\": \"BRUSH_DATA\"}",
                          "",
                          true,
                          but.rect.ymin,
                          but.rect.ymax});
          continue;
        }
      }
    }
    /* Not read. */
    flush_label();
    /* -=S=- (interface, 12-09) Blender's own value button: a number or a toggle on a C pointer
     * (`uiDefButF`, `uiDefButBit`), applied by its function and the block's handle function as
     * Blender's click applies it (the 3D view's Transform: Dimensions, the edit modes' Median,
     * Global / Local). Read as a row the host runs through Blender
     * (`blender_button_apply`): the panel, the button's place in it, and how it shows. Its value
     * isn't in the row: the host reads it live (`blender_button_values`). */
    if (but.poin != nullptr && but.rnaprop == nullptr && but.optype == nullptr &&
        !(but.flag & ui::BUT_DISABLED) &&
        ELEM(but.type, ui::ButtonType::Num, ui::ButtonType::NumSlider, ui::ButtonType::Toggle,
             ui::ButtonType::ToggleN, ui::ButtonType::Checkbox, ui::ButtonType::CheckboxN,
             ui::ButtonType::ButToggle))
    {
      const bool number = ELEM(but.type, ui::ButtonType::Num, ui::ButtonType::NumSlider);
      std::string text = but.str;
      while (!text.empty() && (text.back() == ' ' || text.back() == ':')) {
        text.pop_back();
      }
      if (number && label_but && same_line(*label_but, but)) {
        text = label;
        label.clear();
        label_but = nullptr;
      }
      flush_label();
      char buf[512];
      if (number) {
        const float step = but.type == ui::ButtonType::Num ?
                               static_cast<const ui::ButtonNumber &>(but).step_size :
                               static_cast<const ui::ButtonNumberSlider &>(but).step_size;
        const float precision = but.type == ui::ButtonType::Num ?
                                    static_cast<const ui::ButtonNumber &>(but).precision :
                                    static_cast<const ui::ButtonNumberSlider &>(but).precision;
        const int unit = int(but.unit_type) << 16;
        snprintf(buf, sizeof(buf),
                 ", \"number\": true, \"min\": %g, \"max\": %g, \"soft_min\": %g, "
                 "\"soft_max\": %g, \"step\": %g, \"precision\": %d, \"integer\": %s, "
                 "\"slider\": %s, \"unit\": \"%s\"",
                 double(but.hardmin), double(but.hardmax), double(but.softmin),
                 double(but.softmax), double(step), int(precision),
                 ui::button_is_float(&but) ? "false" : "true",
                 but.type == ui::ButtonType::NumSlider ? "true" : "false",
                 unit == PROP_UNIT_LENGTH   ? "length" :
                 unit == PROP_UNIT_ROTATION ? "rotation" :
                                              "");
      }
      else {
        snprintf(buf, sizeof(buf), ", \"toggle\": true");
      }
      rows.push_back({"",
                      "{\"blender_button\": " + std::to_string(but_index) +
                          ", \"panel\": " + json_string(id) + ", \"text\": " +
                          json_string(text) + buf + "}",
                      ""});
      rows.back().ymin = but.rect.ymin;
      rows.back().ymax = but.rect.ymax;
      continue;
    }
    /* -=S=- (interface, 12-16) Blender's own push button: no property, no operator, a function
     * of its own (the Drivers editor's Add Input Variable, a variable's delete, Update
     * Dependencies; `graph_buttons.cc`). Read as a row that presses Blender's button
     * (`layout_reader_button_apply`), named by its text, else by its tooltip. A disabled one
     * stays unread. */
    if (but.type == ui::ButtonType::But && but.poin == nullptr && but.rnaprop == nullptr &&
        but.optype == nullptr && !(but.flag & ui::BUT_DISABLED) &&
        (but.func || but.funcN || but.apply_func) &&
        !ui::button_paneltype_get(const_cast<ui::Button *>(&but)) &&
        !ui::button_menutype_get(const_cast<ui::Button *>(&but)))
    {
      std::string text = but.str;
      if (text.empty() && !but.tip.is_empty()) {
        text = but.tip;
      }
      if (!text.empty()) {
        std::string json = "{\"blender_button\": " + std::to_string(but_index) +
                           ", \"panel\": " + json_string(id) + ", \"text\": " +
                           json_string(text) + ", \"press\": true";
        if (but.str.empty()) {
          json += ", \"icon_only\": true";
        }
        const std::string icon = reader_icon_name(but.icon);
        if (!icon.empty()) {
          json += ", \"icon\": " + json_string(icon);
        }
        /* (A row of its own: a row of buttons side by side holds operators only.) */
        rows.push_back({"", json + "}", ""});
        continue;
      }
    }
    if (ui::button_paneltype_get(const_cast<ui::Button *>(&but))) {
      unread("a popover");
    }
    else if (but.type == ui::ButtonType::ListBox || but.type == ui::ButtonType::ListRow) {
      unread("a list");
    }
    else if (but.func || but.funcN || but.apply_func) {
      unread_held("a button with a function of its own");
    }
    else {
      const char *name = but.type == ui::ButtonType::Image       ? "an image" :
                         but.type == ui::ButtonType::PreviewTile ? "a preview" :
                         but.type == ui::ButtonType::SearchMenu  ? "a search field" :
                         but.type == ui::ButtonType::Block       ? nullptr :
                         but.type == ui::ButtonType::Tab         ? "a tab" :
                                                                   nullptr;
      if (but.type == ui::ButtonType::Block) {
        Dl_info info = {};
        const char *fn = (but.block_create_func &&
                          dladdr(reinterpret_cast<void *>(but.block_create_func), &info) && info.dli_sname) ?
                             info.dli_sname :
                             "?";
        unread_held("a block menu (" + but.str + ", " + fn + ")");
      }
      else {
        unread(name ? name : "a control of kind " + std::to_string(int(but.type)));
      }
    }
  }
  place_rows();
  flush_label();
  for (const std::string &kind : held_unread) {
    unread(kind);
  }
  for (const std::string &wheel : wheels) {
    if (wheel.empty() || std::none_of(rows.begin(), rows.end(), [&](const ReadRow &r) {
          return r.key == wheel;
        }))
    {
      unread("a color wheel without its color's field");
    }
  }

  fold_vector_rows(rows);

  /* Operators on one line, one row of buttons (Blender's `row.operator(...)` calls: a preset's
   * menu with its + and -). */
  {
    std::vector<ReadRow> merged;
    std::vector<std::vector<std::string>> buttons;
    for (ReadRow &r : rows) {
      if (r.op && !merged.empty() && merged.back().op) {
        const float mid = 0.5f * (r.ymin + r.ymax);
        if (mid >= merged.back().ymin && mid <= merged.back().ymax) {
          buttons.back().push_back(r.json);
          continue;
        }
      }
      buttons.push_back(r.op ? std::vector<std::string>{r.json} : std::vector<std::string>{});
      merged.push_back(std::move(r));
    }
    for (size_t i = 0; i < merged.size(); i++) {
      if (buttons[i].size() > 1) {
        std::string json = "{\"buttons\": [";
        for (size_t k = 0; k < buttons[i].size(); k++) {
          json += (k ? ", " : "") + buttons[i][k];
        }
        merged[i].json = json + "]}";
      }
    }
    rows = std::move(merged);
  }
  /* -=S=- (interface, 12-16) The block's parts that open and close (`layout.panel()`; in a
   * popover every child panel is one too, `paneltype_draw_impl`). A closed part's rows are not
   * in the block at all, so a block with a closed part is never whole: the Outliner's Filter
   * showed without Object Contents' nine filters and the Timeline's Playback without its nine
   * Play In switches, and nothing said so. */
  struct Part {
    float h0 = 0.0f, h1 = 0.0f, b0 = 0.0f, b1 = 0.0f;
    bool body = false, closed_at_first = false;
    std::string name;
    int parent = -1;
  };
  std::vector<Part> parts;
  if (block->panel && block->panel->runtime) {
    const LayoutPanels &lp = block->panel->runtime->layout_panels;
    std::vector<bool> taken(size_t(lp.bodies.size()), false);
    int part_index = 0;
    for (const LayoutPanelHeader &header : lp.headers) {
      Part part;
      part.h0 = std::min(header.start_y, header.end_y);
      part.h1 = std::max(header.start_y, header.end_y);
      PointerRNA owner = header.open_owner_ptr;
      part.name = "part" + std::to_string(part_index++);
      if (owner.data && owner.type == RNA_LayoutPanelState) {
        const LayoutPanelState *state = static_cast<const LayoutPanelState *>(owner.data);
        if (state->idname) {
          part.name = state->idname;
        }
      }
      if (owner.data && !RNA_boolean_get(&owner, header.open_prop_name.c_str())) {
        std::string named;
        for (const std::unique_ptr<ui::Button> &ptr : block->buttons_ptrs) {
          const float mid = 0.5f * (ptr->rect.ymin + ptr->rect.ymax);
          if (!ptr->str.empty() && mid >= part.h0 && mid <= part.h1) {
            named = ptr->str;
            break;
          }
        }
        unread("a part that opens and closes, closed ['" +
               (named.empty() ? part.name : named) + "']");
        out.closed_part = true;
        continue;
      }
      /* Its body: the nearest one below its header. */
      int best = -1;
      for (int i = 0; i < int(lp.bodies.size()); i++) {
        const float top = std::max(lp.bodies[i].start_y, lp.bodies[i].end_y);
        if (taken[size_t(i)] || top > part.h0 + 0.5f * float(UI_UNIT_Y)) {
          continue;
        }
        if (best < 0 || top > std::max(lp.bodies[best].start_y, lp.bodies[best].end_y)) {
          best = i;
        }
      }
      if (best >= 0) {
        taken[size_t(best)] = true;
        part.b0 = std::min(lp.bodies[best].start_y, lp.bodies[best].end_y);
        part.b1 = std::max(lp.bodies[best].start_y, lp.bodies[best].end_y);
        part.body = true;
      }
      part.closed_at_first = options.closed_parts && options.closed_parts->count(part.name);
      parts.push_back(part);
    }
  }
  if (!options.parts) {
    parts.clear(); /* (A sidebar's panel: its parts' headers stay labels, as before.) */
  }
  if (rows.empty()) {
    return out;
  }
  /* The innermost part a place is in (its header's line, or its body), -1 for none. */
  auto part_at = [&](const float y, bool *r_header, const int skip) {
    int found = -1;
    float found_size = 0.0f;
    *r_header = false;
    for (int i = 0; i < int(parts.size()); i++) {
      const Part &part = parts[size_t(i)];
      if (i == skip) {
        continue;
      }
      if (y >= part.h0 && y <= part.h1) {
        *r_header = true;
        return i;
      }
      if (part.body && y >= part.b0 && y <= part.b1 &&
          (found < 0 || part.b1 - part.b0 < found_size))
      {
        found = i;
        found_size = part.b1 - part.b0;
      }
    }
    return found;
  };
  for (int i = 0; i < int(parts.size()); i++) {
    bool header = false;
    const int in = part_at(0.5f * (parts[size_t(i)].h0 + parts[size_t(i)].h1), &header, i);
    parts[size_t(i)].parent = header ? -1 : in;
  }
  std::vector<int> row_part(rows.size(), -1);
  std::vector<bool> row_header(rows.size(), false);
  for (size_t i = 0; i < rows.size() && !parts.empty(); i++) {
    bool header = false;
    row_part[i] = part_at(0.5f * (rows[i].ymin + rows[i].ymax), &header, -1);
    row_header[i] = header;
  }

  /* Sections by data: the first row's data is the section's; a run of rows of another goes in a
   * sub-section of its own (no header); rows with no data (labels, operators) stay where they
   * are. -=S=- (interface, 12-16) In Blender's order: the section's own rows that come after a
   * sub-section go in a sub-section too (the host shows a section's rows before its
   * sub-sections: Playback's Follow Current Frame, the screen's, stood last). */
  struct Item {
    bool is_section = false;
    std::string data, json;
  };
  int child_index = 0;
  auto make_section = [&](const std::string &sid,
                          const std::string &stitle,
                          const bool sclosed,
                          const std::string &forced_data,
                          const std::string &header_prop,
                          const std::vector<Item> &items) {
    std::string section_data = forced_data;
    for (const Item &item : items) {
      if (!section_data.empty()) {
        break;
      }
      if (!item.is_section && !item.data.empty()) {
        section_data = item.data;
      }
    }
    std::string own_rows, children;
    std::string run_data, run_rows;
    bool had_child = false;
    auto close_run = [&]() {
      if (!run_rows.empty()) {
        children += std::string(children.empty() ? "" : ", ") + "{\"id\": " +
                    json_string(id + "_" + std::to_string(child_index++)) +
                    ", \"hide_header\": true, \"data\": " + json_string(run_data) +
                    ", \"rows\": [" + run_rows + "]}";
        had_child = true;
      }
      run_rows.clear();
      run_data.clear();
    };
    for (const Item &item : items) {
      if (item.is_section) {
        close_run();
        children += std::string(children.empty() ? "" : ", ") + item.json;
        had_child = true;
        continue;
      }
      if (item.data.empty() || item.data == section_data) {
        if (!run_rows.empty() && !item.data.empty() && run_data != section_data) {
          close_run();
        }
        if (!run_rows.empty()) {
          run_rows += ", " + item.json; /* (A label or operator inside a run.) */
          continue;
        }
        if (had_child) {
          run_data = section_data;
          run_rows = item.json;
          continue;
        }
        own_rows += std::string(own_rows.empty() ? "" : ", ") + item.json;
        continue;
      }
      if (run_rows.empty() || item.data != run_data) {
        close_run();
        run_data = item.data;
      }
      run_rows += std::string(run_rows.empty() ? "" : ", ") + item.json;
    }
    close_run();
    std::string json = "{\"id\": " + json_string(sid) + ", \"title\": " + json_string(stitle) +
                       ", \"data\": " + json_string(section_data) + ", \"rows\": [" + own_rows +
                       "]";
    if (!header_prop.empty()) {
      json += ", \"header_prop\": " + json_string(header_prop);
    }
    if (!children.empty()) {
      json += ", \"children\": [" + children + "]";
    }
    if (sclosed) {
      json += ", \"closed\": true";
    }
    return json + "}";
  };
  /* The rows `from`..`to` of the part `part` (-1: the block itself), its parts as sections of
   * their own: a part's header gives its section's title (a label) or its header check box. */
  std::function<std::string(int, size_t, size_t)> build = [&](const int part,
                                                               const size_t from,
                                                               const size_t to) {
    std::vector<Item> items;
    std::vector<size_t> header_rows;
    for (size_t i = from; i < to;) {
      int child = row_part[i];
      while (child != part && child != -1 && parts[size_t(child)].parent != part) {
        child = parts[size_t(child)].parent;
      }
      if (child == part || child == -1) {
        if (part != -1 && row_part[i] == part && row_header[i]) {
          header_rows.push_back(i);
        }
        else {
          items.push_back({false, rows[i].data, rows[i].json});
        }
        i++;
        continue;
      }
      size_t end = i + 1;
      for (; end < to; end++) {
        int other = row_part[end];
        while (other != child && other != -1 && parts[size_t(other)].parent != part) {
          other = parts[size_t(other)].parent;
        }
        if (other != child) {
          break;
        }
      }
      items.push_back({true, "", build(child, i, end)});
      i = end;
    }
    if (part == -1) {
      return make_section(id, title, closed, "", "", items);
    }
    std::string part_title, forced_data, header_prop;
    std::vector<Item> kept;
    if (header_rows.size() == 1 && rows[header_rows[0]].is_bool &&
        !rows[header_rows[0]].path.empty())
    {
      const ReadRow &r = rows[header_rows[0]];
      part_title = r.text;
      forced_data = r.data;
      header_prop = r.path;
    }
    else {
      for (const size_t i : header_rows) {
        if (rows[i].is_label && part_title.empty()) {
          part_title = rows[i].text;
        }
        else {
          kept.push_back({false, rows[i].data, rows[i].json});
        }
      }
    }
    kept.insert(kept.end(), items.begin(), items.end());
    const Part &p = parts[size_t(part)];
    return make_section(id + ":" + p.name, part_title, p.closed_at_first, forced_data,
                        header_prop, kept);
  };
  out.section_json = build(-1, 0, rows.size());
  /* -=S=- (interface, 12-16: the master's guard) Nothing read may be lost on the way to the
   * screen without a word: every section's data and every setting's name are found again now,
   * as the host will find them; one that is not makes the read not whole, and says which. */
  if (out.whole) {
    if (bContext *C = static_cast<bContext *>(block->evil_C)) {
      const std::string lost = read_first_unbound(C, out.section_json);
      if (!lost.empty()) {
        out.whole = false;
        out.unread.push_back(lost);
        static std::set<std::string> traced;
        if (traced.insert(id + lost).second) {
          trace("reader guard: %s refused: %s", id.c_str(), lost.c_str());
        }
      }
    }
  }
  return out;
}

}  // namespace blender::ed::sharit
