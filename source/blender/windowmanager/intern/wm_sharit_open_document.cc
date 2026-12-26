/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 *
 * -=S=-: a document iPadOS hands the app (the Files app, "Open in", drag and drop) that Blender
 * imports rather than opens. A file one of Blender's file handlers imports (USD, and any other
 * format with a handler) is imported into the open file with the importer's default options,
 * as one undo step, and the Info bar names it. Apple's HIG: a document of another format is
 * imported into the user's work, never in place of it. A `.blend` file still opens as Blender
 * opens it.
 *
 * An add-on (`.zip`, `.py`: audio, 12-08, the master's decision) asks first, natively, and installs
 * as Install from Disk does (`extensions.package_install_document`, `bl_pkg`). Any other file
 * nothing reads is refused with its name only (Blender's own message named the whole path, the
 * app's container in it).
 */

#include <string>
#include <algorithm>

#include "BLI_fileops.hh"
#include "BLI_path_utils.hh"
#include "BLI_string.hh"
#include "BLI_listbase.hh"
#include "BLI_vector.hh"

#include "BKE_appdir.hh"
#include "BKE_blendfile.hh"
#include "BKE_context.hh"
#include "BKE_file_handler.hh"
#include "BKE_report.hh"
#include "DNA_screen_types.h"
#include "BKE_screen.hh"

#ifdef WITH_APPLE_CROSSPLATFORM
#  include "ED_sharit_frame.hh"
#endif

#include "RNA_access.hh"

#include "WM_api.hh"
#include "WM_types.hh"

#include "wm_window.hh"

#ifdef WITH_APPLE_CROSSPLATFORM
extern "C" void GHOST_iosDocumentAccessReturn(const char *filepath);
#endif

namespace blender {

static bool open_document_import(bContext *C, wmWindow *win, const char *path);
#ifdef WITH_APPLE_CROSSPLATFORM
static void open_document_install(bContext *C, wmWindow *win, const char *path);
#endif

/** A `.blend` file (or a backup of one: `.blend1`...), which Blender itself opens. */
static bool open_document_is_blend(const char *path)
{
  if (BKE_blendfile_extension_check(path)) {
    return true;
  }
  const char *ext = BLI_path_extension(path);
  return ext && STRPREFIX(ext, ".blend");
}

bool wm_open_document_import(bContext *C, wmWindow *win, const char *path)
{
  if (open_document_is_blend(path)) {
    return false;
  }
#ifdef WITH_APPLE_CROSSPLATFORM
  /* The app only (a desktop Blender keeps its own ways). */
  if (BLI_path_extension_check_n(path, ".zip", ".py", nullptr)) {
    open_document_install(C, win, path);
  }
  else if (ed::sharit::open_document_import_sheet(C, win, path)) {
    /* -=S=- (usd, 12-22): an importer with options asks first, in its Import sheet, as the same
     * file chosen through Import does. The import runs when the sheet's Import is tapped, so the
     * document's access is kept (as a pick keeps it). */
    return true;
  }
  else if (!open_document_import(C, win, path)) {
    WM_global_reportf(RPT_ERROR, "\u201c%s\u201d can't be opened: its format isn't supported",
                      BLI_path_basename(path));
  }
  /* A document lent in place is read by now: its access goes back (a `.blend` file's stays). */
  GHOST_iosDocumentAccessReturn(path);
  return true;
#else
  return open_document_import(C, win, path);
#endif
}

#ifdef WITH_APPLE_CROSSPLATFORM
/** An add-on: asked about first (`extensions.package_install_document`'s native question), then
 * installed. The question waits for the person, and a document lent in place is lent only until
 * this returns, so the file is copied into the session's temporary folder first. */
static void open_document_install(bContext *C, wmWindow *win, const char *path)
{
  const char *name = BLI_path_basename(path);
  wmOperatorType *ot = WM_operatortype_find("EXTENSIONS_OT_package_install_document", true);
  if (ot == nullptr) {
    WM_global_reportf(RPT_ERROR, "\u201c%s\u201d can't be installed: extensions are turned off",
                      name);
    return;
  }
  static int count = 0;
  char dir[FILE_MAX], copy[FILE_MAX];
  BLI_path_join(dir, sizeof(dir), BKE_tempdir_session(), "documents", std::to_string(++count).c_str());
  BLI_path_join(copy, sizeof(copy), dir, name);
  if (!BLI_dir_create_recursive(dir) || BLI_copy(path, copy) != 0) {
    WM_global_reportf(RPT_ERROR, "\u201c%s\u201d could not be read", name);
    return;
  }
  /* (A question asked with only a window is answered in that window: interface's
   * `dialogs-window-only` fix, `sharit_dialogs.mm`.) */
  CTX_wm_window_set(C, win);
  PointerRNA props_ptr = WM_operator_properties_create_ptr(ot);
  RNA_string_set(&props_ptr, "filepath", copy);
  RNA_string_set(&props_ptr, "name", name);
  WM_operator_name_call_ptr(C, ot, wm::OpCallContext::InvokeDefault, &props_ptr, nullptr);
  WM_operator_properties_free(&props_ptr);
  CTX_wm_window_set(C, nullptr);
}
#endif

/** -=S=- (usd, 12-22): the operator's file properties set as Blender's file drop sets them
 * (`file_handler_import_operator_write_ptr`, `io_drop_import_file.cc`): `filepath`, and
 * `directory` and `files` where the operator has them (`image.open_images` reads only those). */
static void open_document_props_set(PointerRNA &props, const char *path)
{
  if (PropertyRNA *prop = RNA_struct_find_property(&props, "filepath")) {
    RNA_property_string_set(&props, prop, path);
  }
  char dir[FILE_MAX];
  BLI_path_split_dir_part(path, dir, sizeof(dir));
  if (PropertyRNA *prop = RNA_struct_find_property(&props, "directory")) {
    RNA_property_string_set(&props, prop, dir);
  }
  PropertyRNA *files = RNA_struct_find_property(&props, "files");
  if (files && RNA_property_type(files) == PROP_COLLECTION) {
    RNA_property_collection_clear(&props, files);
    PointerRNA item{};
    RNA_property_collection_add(&props, files, &item);
    RNA_string_set(&item, "name", BLI_path_basename(path));
  }
}

/** Runs `fh`'s importer on `path` in the context `C` has now; true when it finished. */
static bool open_document_run(bContext *C, const bke::FileHandlerType &fh, const char *path)
{
  wmOperatorType *ot = WM_operatortype_find(fh.import_operator, true);
  if (ot == nullptr) {
    return false;
  }
  PointerRNA props_ptr = WM_operator_properties_create_ptr(ot);
  open_document_props_set(props_ptr, path);
  /* -=S=- (usd, 12-15, issue 39): the importer runs here, at once: its wait first. */
#ifdef WITH_APPLE_CROSSPLATFORM
  {
    const std::string line = "Importing \u201c" + std::string(BLI_path_basename(path)) + "\u201d";
    ed::sharit::work_wait_begin_now(C, line.c_str(), "Import finished");
  }
#endif
  const wmOperatorStatus status = WM_operator_name_call_ptr(
      C, ot, wm::OpCallContext::ExecDefault, &props_ptr, nullptr);
  WM_operator_properties_free(&props_ptr);
  return (status & OPERATOR_FINISHED) != 0;
}

static bool open_document_import(bContext *C, wmWindow *win, const char *path)
{
  const std::string path_str = path;
  const char *name = BLI_path_basename(path);
  CTX_wm_window_set(C, win);
  /* -=S=- (usd, 12-22): as Blender's own drop of the file onto an editor (its handlers'
   * `poll_drop` in that editor): the window's editors tried largest first (Touch's main editor
   * first), each with its main region; the first handler one of them takes imports it there. An
   * image or a movie becomes what the editor makes of it (an image empty in the 3D view, an image
   * in the Image Editor), a sound or a text a strip in a Video Sequencer. */
  bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
  Vector<ScrArea *> areas;
  if (screen) {
    for (ScrArea &area : screen->areabase) {
      areas.append(&area);
    }
    std::stable_sort(areas.begin(), areas.end(), [](const ScrArea *a, const ScrArea *b) {
      return a->winx * a->winy > b->winx * b->winy;
    });
  }
  for (ScrArea *area : areas) {
    ARegion *region = BKE_area_find_region_type(area, RGN_TYPE_WINDOW);
    if (region == nullptr) {
      continue;
    }
    CTX_wm_area_set(C, area);
    CTX_wm_region_set(C, region);
    for (bke::FileHandlerType *fh : bke::file_handlers_poll_file_drop(C, {path_str})) {
      if (WM_operatortype_find(fh->import_operator, true) == nullptr) {
        continue;
      }
      const bool done = open_document_run(C, *fh, path);
      CTX_wm_region_set(C, nullptr);
      CTX_wm_area_set(C, nullptr);
      CTX_wm_window_set(C, nullptr);
      WM_global_reportf(done ? RPT_INFO : RPT_ERROR, done ? "Imported %s" : "Could not import %s",
                        name);
      return true;
    }
  }
  CTX_wm_region_set(C, nullptr);
  CTX_wm_area_set(C, nullptr);
  /* No editor takes it as a drop: the first handler whose endings take it, in the window alone
   * (the importers that need no editor: USD, OBJ...). */
  for (const std::unique_ptr<bke::FileHandlerType> &fh : bke::file_handlers()) {
    if (fh->import_operator[0] == '\0' || fh->filter_supported_paths({path_str}).is_empty() ||
        WM_operatortype_find(fh->import_operator, true) == nullptr)
    {
      continue;
    }
    const bool done = open_document_run(C, *fh, path);
    CTX_wm_window_set(C, nullptr);
    WM_global_reportf(done ? RPT_INFO : RPT_ERROR, done ? "Imported %s" : "Could not import %s",
                      name);
    return true;
  }
  CTX_wm_window_set(C, nullptr);
  return false;
}

}  // namespace blender
