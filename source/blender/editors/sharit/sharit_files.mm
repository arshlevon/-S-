/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * Touch: Blender's file selector as the system's document picker.
 *
 * Blender asks for a file through #WM_event_add_fileselect: the operator gets a handler in its
 * window and the File Browser opens for it. In Touch the hook in `wm_handler_fileselect_do` asks
 * #fileselect_native first, and what the operator wants (read from its own properties, as the
 * File Browser reads them) is shown the iPad's way:
 *  - a file, several files or a folder to open: `UIDocumentPickerViewController`, in place;
 *    for an importer with options, then the Import sheet: the file's name above the operator's
 *    own options as rows (-=S=- usd U4, #import_sheet_wanted);
 *  - a file to save (Save, Save As, an exporter): the Save sheet (`sharit_settings_sheet.mm`)
 *    with the name and the place (the folder picker behind its Choose Folder), and below them
 *    the operator's own options as rows of the panel engine (its properties, the File Path,
 *    Directory and File Name left out, as the File Browser leaves them out);
 *  - Link / Append (a library's contents): the picker for the .blend, then what it holds as a
 *    native list (one kind at a time), then a sheet with what is linked or appended and the
 *    operator's own options as rows, its button Link or Append.
 * The answer goes back as the File Browser's does: the operator's `filepath`, `directory`,
 * `filename` and `files` set, then Blender's own #EVT_FILESELECT_EXEC (or #EVT_FILESELECT_CANCEL),
 * so the operator runs in Blender's code and context. A File Browser opened as an editor is, in
 * Touch, iPadOS's own browser (-=S=- usd 12-22, `file_browser/sharit_files_system.mm`); elsewhere
 * it stays Blender's.
 *
 * A file or folder picked outside the app's container is security-scoped: its access is taken
 * and kept for the session.
 *
 * Compiled with ARC.
 */

#import <ImageIO/ImageIO.h>
#import <PhotosUI/PhotosUI.h>
#import <UIKit/UIKit.h>

#import "SKMisc.h" /* -=S=- (sculpt, 12-24) SKScrollCue. */
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cstdio>
#include <functional>
#include <memory>
#include <set>
#include <string>
#include <sys/stat.h>
#include <vector>

#include "BLI_fileops.hh"
#include "BLI_listbase.hh"
#include "BLI_path_utils.hh"
#include "BLI_sharit_dev_switch.hh"
#include "BLI_string.hh"
#include "BLI_string_ref.hh"

#include "BKE_context.hh"
#include "BKE_file_handler.hh"
#include "BKE_idtype.hh"
#include "BLI_linklist.hh"
#include "BLO_readfile.hh"
#include "BKE_global.hh"
#include "BKE_main.hh"
#include "BKE_report.hh"
#include "BKE_screen.hh"

#include "DNA_space_types.h"
#include "DNA_windowmanager_types.h"

#include "RNA_access.hh"
#include "RNA_prototypes.hh"

#include "ED_sharit_file_browser.hh" /* -=S=- (usd, 12-22) */
#include "ED_sharit_frame.hh"

#include "GHOST_ISystem.hh"

#include "UI_interface.hh"
#include "UI_interface_layout.hh"

#include "WM_api.hh"
#include "WM_types.hh"
#include "wm_event_system.hh"

#include "interface_intern.hh"

#include "sharit_door.hh"
#include "sharit_internal.hh"
#include "sharit_panel_bind.hh"
#include "sharit_panel_desc.hh"

#import "SKButton.h"
#import "SKLabel.h"
#import "SKItems.h"
#import "SKPanel.h"
#import "SKPullDown.h"
#import "SKTextField.h"
#import "SKTheme.h"

/* GHOST (`GHOST_SystemIOS.mm`): the access to picked files and folders, taken once per path and
 * kept, and their bookmarks. */
extern "C" void GHOST_iosFileAccessKeep(void *nsurl);
extern "C" bool GHOST_iosFileAccessKnown(const char *filepath);
extern "C" void GHOST_iosFileAccessCounts(int *r_held, int *r_bookmarks);
extern "C" void GHOST_iosFileAccessForget(const char *filepath);
extern "C" void GHOST_iosFileAccessDevOutside(const char *filepath);

namespace blender::ed::sharit {

namespace {

enum class Kind { OpenFile, OpenFiles, OpenFolder, Save, Library };

/** The selector shown natively now (one at a time, as Blender allows one per window). */
struct Pending {
  bool active = false;
  /** Identity only: looked up among the windows' handlers before every use (#op_alive). */
  wmOperator *op = nullptr;
  Kind kind = Kind::OpenFile;
  std::string idname;
  /** The file name extensions the operator's filters allow (empty: any file). */
  std::vector<std::string> extensions;
  bool picker_shown = false;
  /* -=S=- (usd, 12-14, issue 30): an image is asked for and "Photos" or "Files" was answered
   * (Files; or a wrong file's "Choose Another"): the document picker comes without the choice. */
  bool source_chosen = false;
  /* Save: */
  std::string name, folder, extension;
  bool check_existing = false;
  /* Link / Append, once names are picked: the library, the kind, the names. */
  std::string lib_path, lib_group;
  std::vector<std::string> lib_names;
  /* -=S=- (usd U4): an importer's picked files, while its Import sheet shows. */
  bool import_sheet = false;
  std::vector<std::string> import_paths;
  /* -=S=- (editors, 12-09, one Import): the Import sheet has the Type row. */
  bool one_import = false;
};
Pending g_pending;
/** -=S=- (editors, 12-09): one Import, from the top row's Import (#SHARIT_OT_import_any): the files
 * picked once, carried from importer to importer while the sheet's Type changes. `next`: the
 * importer invoked for them and not yet asking for its file (#fileselect_native then shows its
 * sheet, no picker); `by_hand`: its Type was chosen, so it gets every file, not only those its
 * file handler takes; `cancelled`: the sheet went while the next importer was on its way. */
struct OneImport {
  std::vector<std::string> paths;
  std::string next;
  bool by_hand = false;
  bool cancelled = false;
};
OneImport g_one;
const char *const k_import_any = "SHARIT_OT_import_any";
/** Operators whose selector was native, until Blender runs or cancels them
 * (#fileselect_native_take). */
std::set<const wmOperator *> g_native_ops;

/** The picker's own window, above every window the scene shows (the touch layout's views are
 * in one above Blender's), and what it was presented from. */
UIWindow *g_window = nil;
UIWindow *g_key_before = nil;
id g_delegate = nil;
/** -=S=- (usd, 12-14, issue 30): the "Photos or Files" choice while it is up: what its buttons do
 * (development: pressed by a step as by a finger); and the system's photo picker being up. */
void (^g_source_photos)(void) = nil;
void (^g_source_files)(void) = nil;
bool g_photos_shown = false;
/** How many pickers were presented (development: a replaced selector shows a new one). */
int g_pickers_shown = 0;
/** -=S=- (usd, 12-21, GitHub issue 47): whether the last picker shown took several files. */
bool g_picker_multiple = false;
/** The overwrite question while it is up: what its two buttons do (development: pressed by a
 * step as by a finger). */
void (^g_overwrite_replace)(void) = nil;
void (^g_overwrite_cancel)(void) = nil;
/** The picker's next start folder, whatever the operator names (the folder of a file that can't
 * be opened any more: it may not be readable from here, so it is not tested). */
std::string g_start_folder_next;
/** The picker now up was opened from the "can't be opened" question: a file chosen there that
 * can't be read either gets Blender's report, not the question again. */
bool g_unreadable_chain = false;
/** Development: paths under Documents treated as outside the app's folders (a check can't put a
 * file outside them). */
std::set<std::string> g_dev_outside;
/** -=S=- (usd, 12-15, GitHub issue 39): the wait shown while a file is brought here (an iCloud or
 * other provider's file not downloaded yet): the name it shows, what its Cancel does (development:
 * pressed by a step as by a finger), how many were shown; a path whose wait ended, read next
 * without one; and development's switch that holds every such read until it is let go. */
NSString *g_wait_name = nil;
void (^g_wait_cancel)(void) = nil;
UIWindow *g_wait_window = nil;
int g_waits_shown = 0;
std::set<std::string> g_read_ready;
std::atomic<bool> g_dev_hold{false};
/* -=S=- (usd, 12-18): the bench holds a Photos copy under way ("holdcopy:on"). */
std::atomic<bool> g_dev_hold_copy{false};
NSString *const k_last_folder = @"sharit.files.last_folder";
NSString *const k_save_folder = @"sharit.files.save_folder";

NSString *ns(const std::string &s)
{
  return [NSString stringWithUTF8String:s.c_str()] ?: @"";
}

const char *kind_name(const Kind kind)
{
  switch (kind) {
    case Kind::OpenFile:
      return "open file";
    case Kind::OpenFiles:
      return "open files";
    case Kind::OpenFolder:
      return "open folder";
    case Kind::Save:
      return "save";
    case Kind::Library:
      return "library";
  }
  return "?";
}

/** The operator still waits for its file: its handler is still one of a window's. (A second
 * selector, a file load or a closed window ends the first in Blender's own code, and the
 * operator is freed there.) */
bool op_alive(bContext *C, const wmOperator *op)
{
  wmWindowManager *wm = C ? CTX_wm_manager(C) : nullptr;
  if (wm == nullptr || op == nullptr) {
    return false;
  }
  for (wmWindow &win : wm->windows) {
    for (wmEventHandler &handler : win.runtime->modalhandlers) {
      if (handler.type == WM_HANDLER_TYPE_OP) {
        const wmEventHandler_Op &op_handler = reinterpret_cast<wmEventHandler_Op &>(handler);
        if (op_handler.is_fileselect && op_handler.op == op) {
          return true;
        }
      }
    }
  }
  return false;
}

/** Operators no longer waiting are forgotten (an address may be used again). */
void prune(bContext *C)
{
  for (auto it = g_native_ops.begin(); it != g_native_ops.end();) {
    it = op_alive(C, *it) ? std::next(it) : g_native_ops.erase(it);
  }
}

bool flag(wmOperator *op, const char *name)
{
  PropertyRNA *prop = RNA_struct_find_property(op->ptr, name);
  return prop && RNA_property_type(prop) == PROP_BOOLEAN && RNA_property_boolean_get(op->ptr, prop);
}

void add_extensions(std::vector<std::string> &r, std::initializer_list<const char *> list)
{
  for (const char *e : list) {
    r.emplace_back(e);
  }
}

/** What the operator's filters allow, as file name extensions (the File Browser's own reading
 * of `filter_*` and `filter_glob`, `filesel.cc`). Empty: no filter, any file. */
std::vector<std::string> extensions_of(wmOperator *op)
{
  std::vector<std::string> r;
  if (flag(op, "filter_blender")) {
    add_extensions(r, {"blend"});
  }
  if (flag(op, "filter_backup")) {
    add_extensions(r, {"blend1", "blend2"});
  }
  if (flag(op, "filter_image")) {
    add_extensions(r, {"png", "jpg", "jpeg", "exr", "hdr", "tif", "tiff", "tga", "bmp", "webp",
                       "jp2", "j2c", "dpx", "cin", "psd", "dds", "sgi", "rgb", "rgba", "heic",
                       "gif", "svg"});
  }
  if (flag(op, "filter_movie")) {
    add_extensions(r, {"mov", "mp4", "m4v", "avi", "mkv", "webm", "mpg", "mpeg", "mxf", "ogv",
                       "mts", "m2ts", "wmv", "flv"});
  }
  if (flag(op, "filter_sound")) {
    add_extensions(r, {"wav", "mp3", "aac", "m4a", "flac", "ogg", "oga", "aif", "aiff", "opus"});
  }
  if (flag(op, "filter_font")) {
    add_extensions(r, {"ttf", "otf", "ttc", "woff", "woff2", "pfb", "pfm"});
  }
  if (flag(op, "filter_text")) {
    add_extensions(r, {"txt", "glsl", "osl", "json", "xml", "csv", "md", "data", "pov", "inc",
                       "mcr", "ini", "cfg", "toml", "yaml", "yml"});
  }
  if (flag(op, "filter_python")) {
    add_extensions(r, {"py"});
  }
  if (flag(op, "filter_archive")) {
    add_extensions(r, {"zip"});
  }
  if (flag(op, "filter_btx")) {
    add_extensions(r, {"btx"});
  }
  if (flag(op, "filter_alembic")) {
    add_extensions(r, {"abc"});
  }
  if (flag(op, "filter_usd")) {
    add_extensions(r, {"usd", "usda", "usdc", "usdz"});
  }
  if (flag(op, "filter_obj")) {
    add_extensions(r, {"obj", "mtl", "ply", "stl", "fbx", "gltf", "glb"});
  }
  if (flag(op, "filter_volume")) {
    add_extensions(r, {"vdb"});
  }
  /* `filter_glob`: "*.fbx;*.obj". A pattern that isn't a plain extension lifts the filter. */
  if (PropertyRNA *prop = RNA_struct_find_property(op->ptr, "filter_glob")) {
    if (RNA_property_type(prop) == PROP_STRING) {
      const std::string glob = RNA_property_string_get(op->ptr, prop);
      size_t at = 0;
      while (at < glob.size()) {
        size_t end = glob.find(';', at);
        end = end == std::string::npos ? glob.size() : end;
        const std::string one = glob.substr(at, end - at);
        at = end + 1;
        if (one.empty()) {
          continue;
        }
        if (one.rfind("*.", 0) != 0 || one.find_first_of("*?[", 2) != std::string::npos) {
          return {};
        }
        r.push_back(one.substr(2));
      }
    }
  }
  return r;
}

/** What the operator asks for; false for a selector the picker doesn't stand in for (a
 * library's contents: Link / Append; asset libraries). */
bool classify(wmOperator *op, Pending &r)
{
  const bool is_files = RNA_struct_find_property(op->ptr, "files") != nullptr;
  const bool is_filepath = RNA_struct_find_property(op->ptr, "filepath") != nullptr;
  const bool is_filename = RNA_struct_find_property(op->ptr, "filename") != nullptr;
  const bool is_directory = RNA_struct_find_property(op->ptr, "directory") != nullptr;
  int type = FILE_SPECIAL;
  if (PropertyRNA *prop = RNA_struct_find_property(op->ptr, "filemode")) {
    type = RNA_property_int_get(op->ptr, prop);
  }
  if (type == FILE_LOADLIB && is_directory && is_filename) {
    /* Link and Append: a .blend picked, then what it holds as a native list (`library_show`). */
    r.kind = Kind::Library;
    r.extensions = {"blend"};
    return true;
  }
  if (!ELEM(type, FILE_BLENDER, FILE_SPECIAL, FILE_UNIX)) {
    return false;
  }
  if (!(is_files || is_filepath || is_filename || is_directory)) {
    return false;
  }
  /* A file to save: `check_existing` on. Every file operator has the property
   * (#WM_operator_properties_filesel defines it, on for a save and off for an open; Python's
   * exporters define it on), and it is all Blender itself has to tell the two apart. */
  PropertyRNA *check_existing = RNA_struct_find_property(op->ptr, "check_existing");
  if (check_existing && RNA_property_type(check_existing) == PROP_BOOLEAN &&
      RNA_property_boolean_get(op->ptr, check_existing))
  {
    r.kind = Kind::Save;
    r.check_existing = true;
  }
  else if (is_directory && !is_filename && !is_filepath && !is_files) {
    /* (The File Browser's own rule for a folder alone: `FILE_DIRSEL_ONLY`.) */
    r.kind = Kind::OpenFolder;
  }
  else {
    r.kind = is_files ? Kind::OpenFiles : Kind::OpenFile;
  }
  r.extensions = r.kind == Kind::OpenFolder ? std::vector<std::string>() : extensions_of(op);
  return true;
}

/* -------------------------------------------------------------------- */
/** \name The answer, as the File Browser gives it
 * \{ */

void set_string(bContext *C, wmOperator *op, const char *name, const std::string &value)
{
  set_operator_string(C, op, name, value);
}

/** The operator's properties from what was picked (`file_sfile_to_operator_ex`, `file_ops.cc`):
 * `paths` absolute, all in one folder; a folder alone for #Kind::OpenFolder. */
void answer_set(bContext *C, wmOperator *op, const Kind kind, const std::vector<std::string> &paths)
{
  Main *bmain = CTX_data_main(C);
  char dir[FILE_MAX] = "", file[FILE_MAX] = "", filepath[FILE_MAX] = "";
  if (kind == Kind::OpenFolder) {
    STRNCPY(dir, paths[0].c_str());
  }
  else {
    BLI_path_split_dir_file(paths[0].c_str(), dir, sizeof(dir), file, sizeof(file));
  }
  BLI_path_slash_ensure(dir, sizeof(dir));
  if (file[0]) {
    BLI_path_join(filepath, sizeof(filepath), dir, file);
  }
  else {
    STRNCPY(filepath, dir);
  }
  if (flag(op, "relative_path")) {
    BLI_path_rel(filepath, BKE_main_blendfile_path(bmain));
    BLI_path_rel(dir, BKE_main_blendfile_path(bmain));
  }
  set_string(C, op, "filename", file);
  set_string(C, op, "directory", dir);
  set_string(C, op, "filepath", filepath);
  std::vector<std::string> file_names;
  for (const std::string &path : paths) {
    file_names.push_back(kind == Kind::OpenFolder ? "" : BLI_path_basename(path.c_str()));
  }
  set_operator_names(op, "files", file_names);
  set_operator_names(op, "dirs", {std::string(dir)});
}

void window_close();
void library_show(bContext *C, const std::string &path);
void picked(bContext *C, const std::vector<std::string> &paths);
void answer_picked(bContext *C, const std::vector<std::string> &paths);
void open_show();
void one_import_begin(bContext *C, const std::vector<std::string> &paths);
void one_import_sheet(bContext *C);

/** The selector's end: Blender's own event for the operator, which runs or cancels it. */
void finish(bContext *C, const bool execute, const std::vector<std::string> &paths)
{
  if (!g_pending.active) {
    return;
  }
  const Pending pending = g_pending;
  g_pending = Pending();
  /* The record holds a bare pointer and the picker answers frames later: the operator may have
   * been freed meanwhile without passing #fileselect_native_take (a second selector's
   * #EVT_FILESELECT_EXTERNAL_CANCEL, a file load, a window closing). Nothing is read from it or
   * written to it unless a file-select handler with exactly this operator is still in a window's
   * modal handlers; else the answer and the record are dropped. */
  if (!op_alive(C, pending.op)) {
    g_native_ops.erase(pending.op);
    trace("files: %s for %s: the operator is gone, nothing done", kind_name(pending.kind),
          pending.idname.c_str());
    return;
  }
  wmWindowManager *wm = CTX_wm_manager(C);
  if (execute && !paths.empty()) {
    answer_set(C, pending.op, pending.kind, paths);
    /* (As the File Browser after a change of its file name: the operator's own check, which
     * adds a missing extension.) */
    if (pending.op->type->check) {
      pending.op->type->check(C, pending.op);
    }
    trace("files: %s for %s: %d picked, \"%s\"", kind_name(pending.kind), pending.idname.c_str(),
          int(paths.size()), paths[0].c_str());
    /* -=S=- (usd, 12-15, issue 39): an importer or an exporter runs on the main thread, for as
     * long as its file takes: the wait is put up before it starts (`sharit_work_wait.mm`). */
    {
      const bool is_import = BLI_strcasestr(pending.idname.c_str(), "import") != nullptr;
      const bool is_export = BLI_strcasestr(pending.idname.c_str(), "export") != nullptr;
      if (is_import || is_export) {
        const std::string what = paths.size() == 1 ?
                                     "\u201c" + std::string(BLI_path_basename(paths[0].c_str())) +
                                         "\u201d" :
                                     std::to_string(paths.size()) + " files";
        work_wait_begin(C, pending.op, (is_import ? "Importing " : "Exporting ") + what,
                        is_import ? "Import finished" : "Export finished");
      }
    }
    WM_event_fileselect_event(wm, pending.op, EVT_FILESELECT_EXEC);
  }
  else {
    trace("files: %s for %s: cancelled", kind_name(pending.kind), pending.idname.c_str());
    g_unreadable_chain = false;
    WM_event_fileselect_event(wm, pending.op, EVT_FILESELECT_CANCEL);
  }
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name The system's picker
 * \{ */

/** A picked file's or folder's access taken (once per path) and kept for the session, and its
 * bookmark kept for Recent Files: GHOST's, which Blender's file read asks too. */
void access_take(NSURL *url)
{
  if (url != nil) {
    GHOST_iosFileAccessKeep((__bridge void *)url);
  }
}

void window_close()
{
  UIWindow *window = g_window;
  g_window = nil;
  g_delegate = nil;
  g_overwrite_cancel = g_overwrite_replace = nil;
  g_source_photos = g_source_files = nil; /* -=S=- (usd, 12-14) */
  g_photos_shown = false;
  g_wait_name = nil; /* -=S=- (usd, 12-15) */
  g_wait_cancel = nil;
  g_wait_window = nil;
  if (window == nil) {
    return;
  }
  [window.rootViewController dismissViewControllerAnimated:NO completion:nil];
  window.hidden = YES;
  if (g_key_before && !g_key_before.hidden) {
    [g_key_before makeKeyWindow];
  }
  g_key_before = nil;
}

/** A window of the picker's own above every window the scene shows; null when it can't be. */
UIViewController *window_open()
{
  UIWindowScene *scene = blender_window().windowScene;
  if (scene == nil || g_window != nil) {
    return nil;
  }
  UIWindow *window = [[UIWindow alloc] initWithWindowScene:scene];
  window.frame = scene.coordinateSpace.bounds;
  window.backgroundColor = UIColor.clearColor;
  CGFloat level = UIWindowLevelAlert;
  for (UIWindow *w in scene.windows) {
    if (!w.hidden && w.userInteractionEnabled) { /* (Not Show Input's.) */
      level = MAX(level, w.windowLevel + 1.0);
    }
    if (w.isKeyWindow) {
      g_key_before = w;
    }
  }
  window.windowLevel = level;
  window.tintColor = SKTheme.accent;
  UIViewController *root = [[UIViewController alloc] init];
  root.view.backgroundColor = UIColor.clearColor;
  window.rootViewController = root;
  [window makeKeyAndVisible];
  g_window = window;
  return root;
}

/** The types the picker is asked for: a folder for a folder, otherwise any file (-=S=-, 12-09).
 * A picker given the operator's types greys out every file whose type AS ITS FILE PROVIDER
 * REPORTS IT conforms to none of them: Apple's providers type a file by its name's extension,
 * a third-party one (Google Drive, Dropbox, OneDrive) by its own (a MIME type), so every file
 * there was dimmed. The operator's extensions are checked after the pick instead, on the file's
 * name (#answer_picked). */
NSArray<UTType *> *picker_types(const Kind kind)
{
  return kind == Kind::OpenFolder ? @[ UTTypeFolder ] : @[ UTTypeItem ];
}

/** `path`'s name ends in one of `extensions` ("obj": ".obj", ".OBJ"); any name when there are
 * none (no filter). */
bool name_has_extension(const std::string &path, const std::vector<std::string> &extensions)
{
  if (extensions.empty()) {
    return true;
  }
  std::string name = BLI_path_basename(path.c_str());
  std::transform(name.begin(), name.end(), name.begin(), [](unsigned char c) { return std::tolower(c); });
  for (std::string e : extensions) {
    std::transform(e.begin(), e.end(), e.begin(), [](unsigned char c) { return std::tolower(c); });
    if (name.size() > e.size() + 1 && StringRef(name).endswith("." + e)) {
      return true;
    }
  }
  return false;
}

/** "a .obj or .mtl file": the endings `extensions` allow, for the wrong file's alert. */
std::string extensions_phrase(const std::vector<std::string> &extensions)
{
  std::string r;
  for (size_t i = 0; i < extensions.size(); i++) {
    r += (i == 0 ? "" : i + 1 == extensions.size() ? " or " : ", ") + std::string(".") + extensions[i];
  }
  return r;
}

}  // namespace

namespace {
/** The library's contents let go of (`g_library`, defined with them below). */
void library_forget();

/** The settings sheet up is the pending selector's own: Save's, an importer's Import sheet, or
 * Link and Append's options. */
bool own_sheet_showing()
{
  return settings_sheet_showing() &&
         (g_pending.kind == Kind::Save || g_pending.kind == Kind::Library ||
          g_pending.import_sheet);
}
}  // namespace

/** -=S=-: a selector whose operator stopped waiting some other way than by its own buttons (a
 * second selector, a file load, a closed window, a script) goes at once: an Import or Save sheet,
 * its rows first (they read the operator's properties, #import_rows_build, #save_rows_build, which
 * Blender has freed); and (editors, 12-09) whatever stands in the selector's own window, above
 * every other: the system's picker, a library's contents, the Replace alert. Left up, the picker
 * still took a person's pick after a file was opened under it ("Open in" from Files, an add-on's
 * load) and dropped it without a word, as nothing waited for it any more (#finish); and it covered
 * every touch of the bench's next test. Run at every main-loop turn. */
void files_sheet_watch(bContext *C)
{
  work_wait_tick(C); /* -=S=- (usd, 12-15, issue 39) */
  if (!g_pending.active || !(own_sheet_showing() || g_window != nil)) {
    return;
  }
  if (op_alive(C, g_pending.op)) {
    return;
  }
  trace("files: the %s for %s outlived its operator: closed",
        own_sheet_showing() ? (g_pending.import_sheet       ? "Import sheet" :
                               g_pending.kind == Kind::Save ? "Save sheet" :
                                                              "options sheet") :
                              "selector's window",
        g_pending.idname.c_str());
  if (own_sheet_showing()) {
    settings_sheet_close();
  }
  library_forget();
  window_close();
  g_pending.import_sheet = false;
  g_pending.import_paths.clear();
  finish(C, false, {});
}

}  // namespace blender::ed::sharit

/** The document picker's answer. */
@interface SHFilesPickerDelegate : NSObject <UIDocumentPickerDelegate>
@property(nonatomic, copy) void (^onPick)(NSArray<NSURL *> *urls);
@property(nonatomic, copy) void (^onCancel)(void);
@end

@implementation SHFilesPickerDelegate
- (void)documentPicker:(UIDocumentPickerViewController *)controller
    didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls
{
  /* -=S=- (usd, 12-21, GitHub issue 47): a tester's log says whether the pick ever arrived. */
  blender::ed::sharit::trace("files: the picker answered %lu file(s), first \"%s\"",
                             (unsigned long)urls.count,
                             urls.firstObject.lastPathComponent.UTF8String ?: "");
  if (urls.count && self.onPick) {
    self.onPick(urls);
  }
  else if (self.onCancel) {
    self.onCancel();
  }
}
- (void)documentPickerWasCancelled:(UIDocumentPickerViewController *)controller
{
  /* -=S=- (usd, 12-21, GitHub issue 47) */
  blender::ed::sharit::trace("files: the picker was cancelled");
  if (self.onCancel) {
    self.onCancel();
  }
}
@end

/** -=S=- (usd, 12-14, issue 30): the system photo picker's answer. */
@interface SHPhotosPickerDelegate : NSObject <PHPickerViewControllerDelegate>
@property(nonatomic, copy) void (^onPick)(NSArray<PHPickerResult *> *results);
@end

@implementation SHPhotosPickerDelegate
- (void)picker:(PHPickerViewController *)picker
    didFinishPicking:(NSArray<PHPickerResult *> *)results
{
  if (self.onPick) {
    self.onPick(results);
  }
}
@end

/** Link and Append: what a .blend holds, as Apple lists things to pick from: a search field, the
 * kinds as grouped sections, a checkmark per picked name; picking in one kind clears another's
 * (Blender links from one kind at a time), which the footer under the kind with picks says. Every
 * row stays at full strength: a dimmed row reads as disabled, and these stay tappable. */
@interface SHLibraryListController : UITableViewController <UISearchResultsUpdating>
@property(nonatomic, copy) NSString *confirmTitle;
@property(nonatomic, copy) void (^onConfirm)(NSString *group, NSArray<NSString *> *names);
@property(nonatomic, copy) void (^onCancel)(void);
- (instancetype)initWithGroups:(NSArray<NSString *> *)groups names:(NSArray<NSArray<NSString *> *> *)names;
- (NSString *)sk_state;
- (BOOL)sk_pickGroup:(NSString *)group name:(NSString *)name;
- (void)sk_search:(NSString *)text;
- (BOOL)sk_confirm;
@end

@implementation SHLibraryListController {
  NSArray<NSString *> *_groups;
  NSArray<NSArray<NSString *> *> *_names;
  NSArray<NSArray<NSString *> *> *_shown;
  NSString *_picked_group;
  NSMutableOrderedSet<NSString *> *_picked;
  NSString *_query;
  BOOL _done;
}

- (instancetype)initWithGroups:(NSArray<NSString *> *)groups names:(NSArray<NSArray<NSString *> *> *)names
{
  self = [super initWithStyle:UITableViewStyleInsetGrouped];
  if (self) {
    _groups = [groups copy];
    _names = [names copy];
    _shown = _names;
    _picked = [NSMutableOrderedSet orderedSet];
    _query = @"";
  }
  return self;
}

- (void)viewDidLoad
{
  [super viewDidLoad];
  [SKScrollCue attachTo:self.tableView]; /* -=S=- (sculpt, 12-24) Rules 35, 35c. */
  [self.tableView registerClass:UITableViewCell.class forCellReuseIdentifier:@"name"];
  UISearchController *search = [[UISearchController alloc] initWithSearchResultsController:nil];
  search.searchResultsUpdater = self;
  search.obscuresBackgroundDuringPresentation = NO;
  self.navigationItem.searchController = search;
  self.navigationItem.hidesSearchBarWhenScrolling = NO;
  self.navigationItem.leftBarButtonItem = [[UIBarButtonItem alloc]
      initWithBarButtonSystemItem:UIBarButtonSystemItemCancel
                           target:self
                           action:@selector(sk_cancelTapped)];
  self.navigationItem.rightBarButtonItem = [[UIBarButtonItem alloc]
      initWithTitle:self.confirmTitle ?: @"Link"
              style:UIBarButtonItemStyleDone
             target:self
             action:@selector(sk_confirmTapped)];
  self.navigationItem.rightBarButtonItem.enabled = NO;
}

- (void)sk_filter
{
  NSMutableArray *shown = [NSMutableArray array];
  for (NSArray<NSString *> *list in _names) {
    if (_query.length == 0) {
      [shown addObject:list];
      continue;
    }
    NSPredicate *p = [NSPredicate predicateWithFormat:@"SELF CONTAINS[cd] %@", _query];
    [shown addObject:[list filteredArrayUsingPredicate:p]];
  }
  _shown = shown;
  [self.tableView reloadData];
}

- (void)updateSearchResultsForSearchController:(UISearchController *)searchController
{
  _query = searchController.searchBar.text ?: @"";
  [self sk_filter];
}

- (NSInteger)numberOfSectionsInTableView:(UITableView *)tableView
{
  return NSInteger(_groups.count);
}

- (NSString *)tableView:(UITableView *)tableView titleForHeaderInSection:(NSInteger)section
{
  return _shown[NSUInteger(section)].count ? _groups[NSUInteger(section)] : nil;
}

- (NSInteger)tableView:(UITableView *)tableView numberOfRowsInSection:(NSInteger)section
{
  return NSInteger(_shown[NSUInteger(section)].count);
}

- (UITableViewCell *)tableView:(UITableView *)tableView cellForRowAtIndexPath:(NSIndexPath *)indexPath
{
  UITableViewCell *cell = [tableView dequeueReusableCellWithIdentifier:@"name" forIndexPath:indexPath];
  NSString *group = _groups[NSUInteger(indexPath.section)];
  NSString *name = _shown[NSUInteger(indexPath.section)][NSUInteger(indexPath.row)];
  UIListContentConfiguration *content = cell.defaultContentConfiguration;
  content.text = name;
  cell.contentConfiguration = content;
  cell.accessoryType = ([group isEqualToString:_picked_group] && [_picked containsObject:name]) ?
                           UITableViewCellAccessoryCheckmark :
                           UITableViewCellAccessoryNone;
  return cell;
}

- (NSString *)tableView:(UITableView *)tableView titleForFooterInSection:(NSInteger)section
{
  return [self sk_footerSection] == section ?
             [NSString stringWithFormat:@"%@ one kind at a time.", self.confirmTitle ?: @"Link"] :
             nil;
}

/** The section the rule is shown under: the kind with picks (none while nothing is picked, or
 * when the file holds one kind only). */
- (NSInteger)sk_footerSection
{
  if (_groups.count < 2 || _picked.count == 0 || _picked_group == nil) {
    return -1;
  }
  const NSUInteger g = [_groups indexOfObject:_picked_group];
  return g == NSNotFound ? -1 : NSInteger(g);
}

- (void)tableView:(UITableView *)tableView didSelectRowAtIndexPath:(NSIndexPath *)indexPath
{
  [tableView deselectRowAtIndexPath:indexPath animated:YES];
  [self sk_pickGroup:_groups[NSUInteger(indexPath.section)]
                name:_shown[NSUInteger(indexPath.section)][NSUInteger(indexPath.row)]];
}

/** A name picked or unpicked (as a tap on its row). */
- (BOOL)sk_pickGroup:(NSString *)group name:(NSString *)name
{
  const NSUInteger g = [_groups indexOfObject:group];
  if (g == NSNotFound || ![_names[g] containsObject:name]) {
    return NO;
  }
  if (![group isEqualToString:_picked_group]) {
    _picked_group = group;
    [_picked removeAllObjects];
  }
  if ([_picked containsObject:name]) {
    [_picked removeObject:name];
  }
  else {
    [_picked addObject:name];
  }
  self.navigationItem.rightBarButtonItem.enabled = _picked.count > 0;
  [self.tableView reloadData];
  return YES;
}

- (void)sk_search:(NSString *)text
{
  _query = text ?: @"";
  [self sk_filter];
}

- (NSString *)sk_state
{
  NSMutableArray *kinds = [NSMutableArray array];
  for (NSUInteger g = 0; g < _groups.count; g++) {
    [kinds addObject:[NSString stringWithFormat:@"%@ %lu/%lu", _groups[g], (unsigned long)_shown[g].count,
                                                (unsigned long)_names[g].count]];
  }
  const NSInteger footer = [self sk_footerSection];
  return [NSString stringWithFormat:@"kinds %@; picked %@: %@; confirm %@ %@; footer under %@",
                                    [kinds componentsJoinedByString:@", "], _picked_group ?: @"-",
                                    [_picked.array componentsJoinedByString:@"+"], self.confirmTitle,
                                    self.navigationItem.rightBarButtonItem.enabled ? @"enabled" : @"disabled",
                                    footer >= 0 ? _groups[NSUInteger(footer)] : @"-"];
}

- (BOOL)sk_confirm
{
  if (_done || _picked.count == 0 || _picked_group == nil) {
    return NO;
  }
  _done = YES;
  if (self.onConfirm) {
    self.onConfirm(_picked_group, _picked.array);
  }
  return YES;
}

- (void)sk_confirmTapped
{
  [self sk_confirm];
}

- (void)sk_cancelTapped
{
  if (_done) {
    return;
  }
  _done = YES;
  if (self.onCancel) {
    self.onCancel();
  }
}
@end

namespace blender::ed::sharit {

namespace {

/* -=S=- (usd, 12-15, GitHub issue 39) BEGIN: the wait while a file is brought here. */

/** How long a read may take before its wait is shown: a file that is here already never shows
 * one. */
const double k_wait_delay = 0.6;

/** -=S=- (usd, 12-21, GitHub issue 47): the file coordinator's errors, by the picked file's path
 * (main thread). */
NSMutableDictionary<NSString *, NSString *> *g_read_errors = [NSMutableDictionary dictionary];

/** -=S=- (usd, 12-21, GitHub issue 47): the one sentence for the first picked file that can't be
 * read after its read ("" when every one can): a file its place in Files could not bring here, or
 * one the app may not open. A failed pick says why instead of ending with nothing. */
std::string read_failure(const std::vector<std::string> &paths)
{
  for (const std::string &path : paths) {
    NSString *p = [NSString stringWithUTF8String:path.c_str()];
    if (p == nil || [NSFileManager.defaultManager isReadableFileAtPath:p]) {
      continue;
    }
    NSString *why = g_read_errors[p];
    std::string reason =
        why.length ? why.UTF8String :
        ![NSFileManager.defaultManager fileExistsAtPath:p] ?
                     "it is not on this iPad, and its place in Files did not bring it here" :
                     "the app is not allowed to open it";
    while (!reason.empty() && (reason.back() == '.' || reason.back() == ' ')) {
      reason.pop_back();
    }
    return std::string("\u201c") + (p.lastPathComponent.UTF8String ?: "") +
           "\u201d could not be read: " + reason + ".";
  }
  return "";
}

/** `urls` read once each through a file coordinator, off the main thread (an iCloud or other
 * provider's file still in its cloud is downloaded by that); then `then` on the main thread with
 * the paths to read, or `cancelled`. A read not done after #k_wait_delay shows a native alert with
 * the file's name and Cancel, on the picker's own window, in every interface style; it goes when
 * the read ends. Cancel stops the read (the coordinator's own cancel) and nothing is opened. */
void coordinated_read(NSArray<NSURL *> *urls, void (^then)(NSArray<NSString *> *found, bool cancelled))
{
  NSMutableArray<NSFileCoordinator *> *coordinators = [NSMutableArray array];
  for (NSUInteger i = 0; i < urls.count; i++) {
    [coordinators addObject:[[NSFileCoordinator alloc] init]];
  }
  std::shared_ptr<std::atomic<bool>> stop = std::make_shared<std::atomic<bool>>(false);
  /* (Main thread only.) */
  __block bool ended = false;
  __block UIWindow *shown = nil;
  void (^cancel)(void) = ^{
    if (ended) {
      return;
    }
    ended = true;
    stop->store(true);
    for (NSFileCoordinator *coordinator in coordinators) {
      [coordinator cancel];
    }
    if (shown != nil && g_window == shown) {
      window_close();
    }
    trace("files: the wait for %lu file(s) was cancelled", (unsigned long)urls.count);
    then(@[], true);
  };
  dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
    NSMutableArray<NSString *> *found = [NSMutableArray array];
    NSMutableDictionary<NSString *, NSString *> *errors = [NSMutableDictionary dictionary];
    for (NSUInteger i = 0; i < urls.count && !stop->load(); i++) {
      /* (Development: held as a download holds it.) */
      while (g_dev_hold.load() && !stop->load()) {
        usleep(50000);
      }
      NSURL *url = urls[i];
      __block NSString *path = nil;
      NSError *error = nil;
      [coordinators[i] coordinateReadingItemAtURL:url
                                          options:NSFileCoordinatorReadingWithoutChanges
                                            error:&error
                                       byAccessor:^(NSURL *readable) {
                                         path = readable.path;
                                       }];
      [found addObject:path ?: url.path];
      /* -=S=- (usd, 12-21, GitHub issue 47): why a file could not be brought here, for
       * #read_failure. */
      if (error != nil && url.path != nil) {
        errors[url.path] = error.localizedDescription ?: @"";
      }
    }
    dispatch_async(dispatch_get_main_queue(), ^{
      if (ended) {
        return;
      }
      ended = true;
      [g_read_errors addEntriesFromDictionary:errors];
      if (shown != nil && g_window == shown) {
        window_close();
      }
      then(found, false);
    });
  });
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(k_wait_delay * NSEC_PER_SEC)),
                 dispatch_get_main_queue(), ^{
                   if (ended) {
                     return;
                   }
                   UIViewController *root = window_open();
                   if (root == nil) {
                     /* (Something else stands in the picker's window: the read goes on unseen.) */
                     return;
                   }
                   NSString *name = urls.count == 1 ?
                                        [NSString stringWithFormat:@"\u201c%@\u201d",
                                                                   urls.firstObject.lastPathComponent] :
                                        [NSString stringWithFormat:@"%lu Files",
                                                                   (unsigned long)urls.count];
                   UIAlertController *alert = [UIAlertController
                       alertControllerWithTitle:[@"Downloading " stringByAppendingString:name]
                                        message:@"Waiting for the file to arrive from its place in Files."
                                 preferredStyle:UIAlertControllerStyleAlert];
                   [alert addAction:[UIAlertAction actionWithTitle:@"Cancel"
                                                             style:UIAlertActionStyleCancel
                                                           handler:^(UIAlertAction *) {
                                                             cancel();
                                                           }]];
                   shown = g_window;
                   g_wait_window = g_window;
                   g_wait_name = urls.count == 1 ? urls.firstObject.lastPathComponent : name;
                   g_wait_cancel = cancel;
                   g_waits_shown++;
                   trace("files: waiting for %s", name.UTF8String ?: "?");
                   UIWindow *window = g_window;
                   dispatch_async(dispatch_get_main_queue(), ^{
                     if (g_window == window) {
                       [root presentViewController:alert animated:YES completion:nil];
                     }
                   });
                 });
}

/** The picked URLs as paths in one folder, read through #coordinated_read, then `then` on the
 * main thread (`cancelled`: the wait's Cancel). */
void urls_to_paths(NSArray<NSURL *> *urls,
                   void (^then)(std::vector<std::string> paths, bool cancelled))
{
  for (NSURL *url in urls) {
    access_take(url);
  }
  coordinated_read(urls, ^(NSArray<NSString *> *found, const bool cancelled) {
    std::vector<std::string> paths;
    NSString *folder = found.firstObject.stringByDeletingLastPathComponent;
    for (NSString *path in found) {
      /* (One folder, as the File Browser's selection is: `directory` and names.) */
      if ([path.stringByDeletingLastPathComponent isEqualToString:folder]) {
        paths.emplace_back(path.UTF8String ?: "");
      }
    }
    then(paths, cancelled);
  });
}

/** A file to be read by its path (Recent Files, a script, Revert) that is not here yet: a
 * provider's file with no data on this device (`SF_DATALESS`: reading it would block the main
 * thread until the download ends). */
bool path_not_here(const std::string &path)
{
  if (g_dev_hold.load()) {
    return true;
  }
  struct stat st;
  return stat(path.c_str(), &st) == 0 && (st.st_flags & SF_DATALESS) != 0;
}
/* -=S=- (usd, 12-15) END */

/** Shows the picker for `types` (folders: `UTTypeFolder`); `picked` with the URLs, `cancelled`
 * otherwise, each after the picker's window is gone. */
bool picker_show(NSArray<UTType *> *types,
                 const bool multiple,
                 const std::string &start_folder,
                 void (^picked)(NSArray<NSURL *> *urls),
                 void (^cancelled)(void))
{
  UIViewController *root = window_open();
  if (root == nil) {
    return false;
  }
  UIDocumentPickerViewController *picker = [[UIDocumentPickerViewController alloc]
      initForOpeningContentTypes:types
                          asCopy:NO];
  picker.allowsMultipleSelection = multiple;
  picker.shouldShowFileExtensions = YES;
  /* Where it opens: the folder the operator starts in (Recover Auto Save's own folder), else the
   * last one used. */
  NSString *last = start_folder.empty() ?
                       [NSUserDefaults.standardUserDefaults stringForKey:k_last_folder] :
                       ns(start_folder);
  if (last.length && [NSFileManager.defaultManager fileExistsAtPath:last]) {
    picker.directoryURL = [NSURL fileURLWithPath:last isDirectory:YES];
  }
  SHFilesPickerDelegate *delegate = [[SHFilesPickerDelegate alloc] init];
  delegate.onPick = ^(NSArray<NSURL *> *urls) {
    window_close();
    picked(urls);
  };
  delegate.onCancel = ^{
    window_close();
    cancelled();
  };
  picker.delegate = delegate;
  g_delegate = delegate;
  g_pickers_shown++;
  UIWindow *window = g_window;
  /* A turn of the run loop later: the new window's view is in place by then. */
  dispatch_async(dispatch_get_main_queue(), ^{
    if (g_window == window) {
      [root presentViewController:picker animated:YES completion:nil];
    }
  });
  return true;
}

/* -------------------------------------------------------------------- */
/** \name -=S=- (usd, 12-14; GitHub issue 30): a picture from Photos
 *
 * An operator that asks for an image is first asked "Photos" or "Files". Photos is the system's
 * photo picker (`PHPickerViewController`): it runs outside the app, so it needs no permission and
 * the app sees only what is picked. A picked picture is lent as a file for a moment only: it is
 * copied into `Documents/Photos` (shown in Files under the app), and that copy is the answer, as a
 * file from the document picker is.
 * \{ */

static bool extensions_have(const char *extension)
{
  return std::find(g_pending.extensions.begin(), g_pending.extensions.end(), extension) !=
         g_pending.extensions.end();
}

/** The operator takes pictures (its filter has the common image endings). */
static bool pictures_wanted()
{
  return extensions_have("png") && extensions_have("jpg");
}

/** -=S=- (usd, 12-16, issues 12 and 30) The operator takes movies (Add > Movie, a Movie Clip's
 * Open, an image's Open): not one that takes sound files too (Add > Sound reads a movie's sound,
 * but nobody looks for a sound in Photos). */
static bool movies_wanted()
{
  return extensions_have("mp4") && extensions_have("mov") && !extensions_have("wav") &&
         !extensions_have("mp3");
}

/** The operator is first asked "Photos" or "Files". */
static bool image_source_wanted()
{
  return ELEM(g_pending.kind, Kind::OpenFile, Kind::OpenFiles) &&
         (pictures_wanted() || movies_wanted());
}

/** Above this size the same-file check reads the two ends only. */
static const unsigned long long k_photo_big = 8ull << 20;

/** `held` is `base`, or `base` with the number a taken name gets ("IMG_0042 2"). */
static bool photo_name_is(NSString *held, NSString *base)
{
  if ([held isEqualToString:base]) {
    return true;
  }
  if (![held hasPrefix:[base stringByAppendingString:@" "]]) {
    return false;
  }
  NSString *rest = [held substringFromIndex:base.length + 1];
  return rest.length > 0 &&
         [rest rangeOfCharacterFromSet:NSCharacterSet.decimalDigitCharacterSet.invertedSet].location ==
             NSNotFound;
}

/** The first and the last megabyte of two files of `size` bytes are the same. */
static bool photo_ends_equal(NSString *a, NSString *b, const unsigned long long size)
{
  NSFileHandle *fa = [NSFileHandle fileHandleForReadingAtPath:a];
  NSFileHandle *fb = [NSFileHandle fileHandleForReadingAtPath:b];
  if (fa == nil || fb == nil) {
    return false;
  }
  const unsigned long long part = 1ull << 20;
  bool same = true;
  for (const unsigned long long at : {0ull, size > part ? size - part : 0ull}) {
    @try {
      [fa seekToFileOffset:at];
      [fb seekToFileOffset:at];
      NSData *da = [fa readDataOfLength:NSUInteger(part)];
      NSData *db = [fb readDataOfLength:NSUInteger(part)];
      same = same && da.length > 0 && [da isEqualToData:db];
    }
    @catch (NSException *) {
      same = false;
    }
  }
  [fa closeFile];
  [fb closeFile];
  return same;
}

/** `source` copied into `Documents/Photos` under `name`, a number added to a name that is taken;
 * the copy's path (an identical file already there: its path, nothing copied), empty when it
 * could not be made. Any thread. */
static NSString *photo_copy_in(NSURL *source, NSString *name, bool *r_made = nullptr)
{
  if (r_made) {
    *r_made = false;
  }
  NSFileManager *files = NSFileManager.defaultManager;
  NSString *folder = [ns(documents_dir()) stringByAppendingPathComponent:@"Photos"];
  if (![files createDirectoryAtPath:folder withIntermediateDirectories:YES attributes:nil error:nil])
  {
    return nil;
  }
  NSString *base = name.stringByDeletingPathExtension;
  NSString *extension = name.pathExtension.lowercaseString;
  if (base.length == 0) {
    base = @"Photo";
  }
  /* -=S=- (usd, 12-15) The same picture taken in before (picked twice, or converted to the same
   * bytes): that file again, no "name 2". By content, whatever its name: same ending, same size,
   * then the bytes. */
  NSNumber *size = [files attributesOfItemAtPath:source.path error:nil][NSFileSize];
  /* -=S=- (usd, 12-16) A big file (a video: comparing a gigabyte byte by byte took 5 s, measured)
   * is the same when its name, its size and its first and last megabyte are. */
  const bool big = size.unsignedLongLongValue > k_photo_big;
  for (NSString *there in [files contentsOfDirectoryAtPath:folder error:nil]) {
    NSString *held = [folder stringByAppendingPathComponent:there];
    if (size == nil || ![there.pathExtension.lowercaseString isEqualToString:extension] ||
        ![[files attributesOfItemAtPath:held error:nil][NSFileSize] isEqual:size])
    {
      continue;
    }
    if (big ? (photo_name_is(there.stringByDeletingPathExtension, base) &&
               photo_ends_equal(source.path, held, size.unsignedLongLongValue)) :
              [files contentsEqualAtPath:source.path andPath:held])
    {
      return held;
    }
  }
  NSString *path = nil;
  for (int n = 1; n < 10000; n++) {
    NSString *file = n == 1 ? base : [NSString stringWithFormat:@"%@ %d", base, n];
    path = [folder stringByAppendingPathComponent:extension.length ?
                                                      [file stringByAppendingPathExtension:extension] :
                                                      file];
    if (![files fileExistsAtPath:path]) {
      break;
    }
  }
  if (![files copyItemAtURL:source toURL:[NSURL fileURLWithPath:path] error:nil]) {
    return nil;
  }
  if (r_made) {
    *r_made = true;
  }
  return path;
}

/** A picture Blender can't read (HEIC, what an iPad's camera saves: this build's image library
 * has no HEVC decoder; a RAW file) written into `Documents/Photos` as one it can: a JPEG, or a
 * PNG when it has transparency, with its color profile kept and its orientation baked in. Null
 * when the system can't read `source` as a picture either. */
static NSString *photo_convert_in(NSURL *source, NSString *name, bool *r_made = nullptr)
{
  if (r_made) {
    *r_made = false;
  }
  CGImageSourceRef reader = CGImageSourceCreateWithURL((__bridge CFURLRef)source, nullptr);
  if (reader == nullptr) {
    return nil;
  }
  NSDictionary *properties = CFBridgingRelease(
      CGImageSourceCopyPropertiesAtIndex(reader, 0, nullptr));
  const double width = [properties[(__bridge NSString *)kCGImagePropertyPixelWidth] doubleValue];
  const double height = [properties[(__bridge NSString *)kCGImagePropertyPixelHeight] doubleValue];
  /* (The whole picture, turned as its orientation says: the "thumbnail" at its full size.) */
  NSDictionary *whole = @{
    (__bridge NSString *)kCGImageSourceCreateThumbnailFromImageAlways : @YES,
    (__bridge NSString *)kCGImageSourceCreateThumbnailWithTransform : @YES,
    (__bridge NSString *)kCGImageSourceThumbnailMaxPixelSize : @(MAX(MAX(width, height), 1.0)),
  };
  CGImageRef image = CGImageSourceCreateThumbnailAtIndex(reader, 0, (__bridge CFDictionaryRef)whole);
  CFRelease(reader);
  if (image == nullptr) {
    return nil;
  }
  /* (As the file says: the picture drawn for the turn may carry an alpha channel it never had.) */
  const bool transparent = [properties[(__bridge NSString *)kCGImagePropertyHasAlpha] boolValue];
  NSString *converted = [name.stringByDeletingPathExtension
      stringByAppendingPathExtension:transparent ? @"png" : @"jpg"];
  /* (Written beside the app's temporary files first, then copied in under a free name.) */
  NSURL *temporary = [NSURL fileURLWithPath:[NSTemporaryDirectory()
                                                stringByAppendingPathComponent:NSUUID.UUID.UUIDString]];
  CGImageDestinationRef writer = CGImageDestinationCreateWithURL(
      (__bridge CFURLRef)temporary,
      (__bridge CFStringRef)(transparent ? UTTypePNG : UTTypeJPEG).identifier, 1, nullptr);
  bool written = false;
  if (writer != nullptr) {
    NSDictionary *options = @{(__bridge NSString *)kCGImageDestinationLossyCompressionQuality : @0.92};
    CGImageDestinationAddImage(writer, image, (__bridge CFDictionaryRef)options);
    written = CGImageDestinationFinalize(writer);
    CFRelease(writer);
  }
  CGImageRelease(image);
  NSString *path = written ? photo_copy_in(temporary, converted, r_made) : nil;
  [NSFileManager.defaultManager removeItemAtURL:temporary error:nil];
  return path;
}

/** -=S=- (usd, 12-15) A picture stored turned, with a tag saying how to show it (a phone held
 * upright stores the picture on its side): Blender does not read the tag, so the picture came in
 * lying on its side (measured: a JPEG tagged "a quarter turn" opened 16 x 8, not 8 x 16). */
static bool photo_is_turned(NSURL *source)
{
  CGImageSourceRef reader = CGImageSourceCreateWithURL((__bridge CFURLRef)source, nullptr);
  if (reader == nullptr) {
    return false;
  }
  NSDictionary *properties = CFBridgingRelease(
      CGImageSourceCopyPropertiesAtIndex(reader, 0, nullptr));
  CFRelease(reader);
  NSNumber *orientation = properties[(__bridge NSString *)kCGImagePropertyOrientation];
  return orientation != nil && orientation.intValue > 1;
}

/** A picture or movie from Photos taken into `Documents/Photos`: as it is when the operator
 * reads its kind of file (by its name's ending) and it is stored upright; converted when it does
 * not, or when it is stored turned (#photo_convert_in bakes the turn in). */
static NSString *photo_take_in(NSURL *source,
                               const std::vector<std::string> &extensions,
                               bool *r_made = nullptr)
{
  NSString *name = source.lastPathComponent;
  /* (Blender lists .heic and .heif among its pictures' endings, but this build decodes neither:
   * an image loaded from one has no size, measured 12-15.) */
  NSString *ending = name.pathExtension.lowercaseString;
  const bool unread = [@[ @"heic", @"heif", @"heics", @"heifs" ] containsObject:ending];
  if (!unread && name_has_extension(name.UTF8String ?: "", extensions) && !photo_is_turned(source))
  {
    return photo_copy_in(source, name, r_made);
  }
  NSString *converted = photo_convert_in(source, name, r_made);
  return converted ?: photo_copy_in(source, name, r_made);
}

/** The pictures copied in, as the document picker's answer for the operator still waiting. */
static void photos_answer(const wmOperator *op, NSArray<NSString *> *copies)
{
  std::vector<std::string> paths;
  for (NSString *path in copies) {
    paths.emplace_back(path.UTF8String ?: "");
  }
  enqueue_edit(nullptr, [op, paths](bContext *C) {
    if (!(g_pending.active && g_pending.op == op)) {
      return;
    }
    if (paths.empty()) {
      WM_global_report(RPT_ERROR, "The picture could not be copied from Photos");
      finish(C, false, {});
      return;
    }
    trace("files: %s for %s: %d from Photos", kind_name(g_pending.kind), g_pending.idname.c_str(),
          int(paths.size()));
    answer_picked(C, paths);
  });
}

/** -=S=- (usd, 12-16, issues 12 and 30) What Photos hands over, taken in off the main thread and
 * answered. `load(i, got)` starts item `i` and calls `got` once, on any thread, with the lent file
 * (there only until `got` returns) or nil; its progress, when it has one, is what Cancel stops.
 * A hand-over not done after #k_wait_delay (a video still in iCloud, a long clip being prepared)
 * shows a native alert with the item's name and Cancel, as a file being downloaded does
 * (#coordinated_read). Cancel: the selector ends as the picker's own Cancel ends it, and no copy
 * this hand-over made stays in `Documents/Photos`. */
static void photos_hand_over(const wmOperator *op,
                             NSString *name,
                             const NSUInteger count,
                             const std::vector<std::string> &extensions,
                             NSProgress * (^load)(NSUInteger index, void (^got)(NSURL *url)))
{
  NSMutableArray<NSString *> *copies = [NSMutableArray array];
  NSMutableArray<NSString *> *made = [NSMutableArray array];
  NSMutableArray<NSProgress *> *running = [NSMutableArray array];
  std::shared_ptr<std::atomic<bool>> stop = std::make_shared<std::atomic<bool>>(false);
  dispatch_group_t group = dispatch_group_create();
  /* (Main thread only.) */
  __block bool ended = false;
  __block UIWindow *shown = nil;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  void (^cancel)(void) = ^{
    if (ended) {
      return;
    }
    ended = true;
    stop->store(true);
    for (NSProgress *progress in running) {
      [progress cancel];
    }
    if (shown != nil && g_window == shown) {
      window_close();
    }
    trace("files: the hand-over from Photos was cancelled");
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, false, {});
      }
    });
  };
  for (NSUInteger i = 0; i < count; i++) {
    dispatch_group_enter(group);
    NSProgress *progress = load(i, ^(NSURL *url) {
      bool was_made = false;
      const bool take = url != nil && !stop->load();
      /* -=S=- (usd, 12-18): the bench holds a copy under way here, as a long copy is, so that a
       * Cancel can come while it runs ("holdcopy:on"). */
      while (take && g_dev_hold_copy.load()) {
        usleep(50000);
      }
      NSString *copy = take ? photo_take_in(url, extensions, &was_made) : nil;
      @synchronized(copies) {
        if (copy) {
          [copies addObject:copy];
          if (was_made) {
            [made addObject:copy];
          }
        }
      }
      dispatch_group_leave(group);
    });
    if (progress) {
      [running addObject:progress];
    }
  }
  dispatch_group_notify(group, dispatch_get_main_queue(), ^{
    if (ended) {
      /* (Cancelled: what was copied before the Cancel, or in spite of it, goes again.) */
      for (NSString *path in made) {
        [NSFileManager.defaultManager removeItemAtPath:path error:nil];
      }
      return;
    }
    ended = true;
    if (shown != nil && g_window == shown) {
      window_close();
    }
    photos_answer(op, copies);
  });
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(k_wait_delay * NSEC_PER_SEC)),
                 dispatch_get_main_queue(), ^{
                   if (ended) {
                     return;
                   }
                   UIViewController *root = window_open();
                   if (root == nil) {
                     return;
                   }
                   NSString *what = count == 1 && name.length ?
                                        [NSString stringWithFormat:@"\u201c%@\u201d", name] :
                                        [NSString stringWithFormat:@"%lu Items",
                                                                   (unsigned long)count];
                   UIAlertController *alert = [UIAlertController
                       alertControllerWithTitle:[NSString
                                                    stringWithFormat:@"Getting %@ from Photos", what]
                                        message:@"Waiting for Photos to hand it over."
                                 preferredStyle:UIAlertControllerStyleAlert];
                   [alert addAction:[UIAlertAction actionWithTitle:@"Cancel"
                                                             style:UIAlertActionStyleCancel
                                                           handler:^(UIAlertAction *) {
                                                             cancel();
                                                           }]];
                   shown = g_window;
                   g_wait_window = g_window;
                   g_wait_name = count == 1 && name.length ? name : what;
                   g_wait_cancel = cancel;
                   g_waits_shown++;
                   trace("files: waiting for Photos to hand over %s", what.UTF8String ?: "?");
                   UIWindow *window = g_window;
                   dispatch_async(dispatch_get_main_queue(), ^{
                     if (g_window == window) {
                       [root presentViewController:alert animated:YES completion:nil];
                     }
                   });
                 });
}

static void photos_show()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  auto cancel = [=]() {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, false, {});
      }
    });
  };
  UIViewController *root = window_open();
  if (root == nil) {
    cancel();
    return;
  }
  /* (No photo library named: the picker runs out of process and asks for no permission.) */
  PHPickerConfiguration *config = [[PHPickerConfiguration alloc] init];
  config.selectionLimit = g_pending.kind == Kind::OpenFiles ? 0 : 1;
  /* -=S=- (usd, 12-16, issues 12 and 30): videos where the operator takes movies, and only
   * videos where it takes no pictures (Add > Movie). */
  const bool pictures = pictures_wanted();
  const bool movies = movies_wanted();
  config.filter = (pictures && movies) ? [PHPickerFilter anyFilterMatchingSubfilters:@[
    PHPickerFilter.imagesFilter, PHPickerFilter.videosFilter
  ]] :
                  movies ? PHPickerFilter.videosFilter :
                           PHPickerFilter.imagesFilter;
  /* (Pictures only: a kind every app reads, so the picker hands a HEIC over as a JPEG. This
   * build's Blender reads no HEIC, measured 12-15; what still arrives in a kind it can't read is
   * converted on the way in, #photo_take_in. With movies: the file as it is. This build decodes
   * what a camera records, HEVC, 10-bit HLG, 4K 60 and ProRes, picture and sound (measured
   * 12-16), and the compatible kind would make the system convert a whole clip to H.264 first,
   * about twice its length on a Mac.) */
  config.preferredAssetRepresentationMode = movies ?
                                                PHPickerConfigurationAssetRepresentationModeCurrent :
                                                PHPickerConfigurationAssetRepresentationModeCompatible;
  const std::vector<std::string> extensions = g_pending.extensions;
  PHPickerViewController *picker = [[PHPickerViewController alloc] initWithConfiguration:config];
  SHPhotosPickerDelegate *delegate = [[SHPhotosPickerDelegate alloc] init];
  delegate.onPick = ^(NSArray<PHPickerResult *> *results) {
    window_close();
    if (!still_this() || results.count == 0) {
      cancel();
      return;
    }
    NSMutableArray<NSItemProvider *> *providers = [NSMutableArray array];
    NSMutableArray<NSString *> *types = [NSMutableArray array];
    for (PHPickerResult *result in results) {
      NSItemProvider *provider = result.itemProvider;
      for (NSString *identifier in provider.registeredTypeIdentifiers) {
        UTType *found = [UTType typeWithIdentifier:identifier];
        if ((pictures && [found conformsToType:UTTypeImage]) ||
            (movies && [found conformsToType:UTTypeMovie]))
        {
          [providers addObject:provider];
          [types addObject:identifier];
          break;
        }
      }
    }
    photos_hand_over(op, providers.firstObject.suggestedName, providers.count, extensions,
                     ^NSProgress *(const NSUInteger index, void (^got)(NSURL *url)) {
                       return [providers[index]
                           loadFileRepresentationForTypeIdentifier:types[index]
                                                 completionHandler:^(NSURL *url, NSError *) {
                                                   /* (The file is there only until this
                                                    * returns.) */
                                                   got(url);
                                                 }];
                     });
  };
  picker.delegate = delegate;
  g_delegate = delegate;
  g_photos_shown = true;
  g_pickers_shown++;
  UIWindow *window = g_window;
  dispatch_async(dispatch_get_main_queue(), ^{
    if (g_window == window) {
      [root presentViewController:picker animated:YES completion:nil];
    }
  });
}

/** "Photos" or "Files", on the picker's own window; false when it can't be shown. */
static bool source_choice_show()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  UIViewController *root = window_open();
  if (root == nil) {
    return false;
  }
  g_source_photos = ^{
    window_close();
    if (still_this()) {
      photos_show();
    }
  };
  g_source_files = ^{
    window_close();
    if (still_this()) {
      g_pending.source_chosen = true;
      open_show();
    }
  };
  /* (The operator's own name as Blender shows it: "Open Image", "Replace Image", "Open Clip".) */
  const wmOperatorType *ot = WM_operatortype_find(g_pending.idname.c_str(), true);
  NSString *title = ot && ot->name ? ns(ot->name) : @"Open Image";
  UIAlertController *alert = [UIAlertController
      alertControllerWithTitle:title
                       message:nil
                preferredStyle:UIAlertControllerStyleAlert];
  [alert addAction:[UIAlertAction actionWithTitle:@"Photos"
                                            style:UIAlertActionStyleDefault
                                          handler:^(UIAlertAction *) {
                                            /* -=S=- (usd, 12-23, the testers' T4) Held here:
                                             * the block's first step (#window_close) lets go of
                                             * the global, which freed it while it ran, and then
                                             * nothing was shown. */
                                            void (^press)(void) = g_source_photos;
                                            if (press) {
                                              press();
                                            }
                                          }]];
  [alert addAction:[UIAlertAction actionWithTitle:@"Files"
                                            style:UIAlertActionStyleDefault
                                          handler:^(UIAlertAction *) {
                                            void (^press)(void) = g_source_files; /* (As Photos.) */
                                            if (press) {
                                              press();
                                            }
                                          }]];
  [alert addAction:[UIAlertAction actionWithTitle:@"Cancel"
                                            style:UIAlertActionStyleCancel
                                          handler:^(UIAlertAction *) {
                                            window_close();
                                            enqueue_edit(nullptr, [=](bContext *C) {
                                              if (still_this()) {
                                                finish(C, false, {});
                                              }
                                            });
                                          }]];
  UIWindow *window = g_window;
  dispatch_async(dispatch_get_main_queue(), ^{
    if (g_window == window) {
      [root presentViewController:alert animated:YES completion:nil];
    }
  });
  return true;
}

/** \} */

/** The picker's URLs for the selector of `op`: read (-=S=- usd, 12-15: with the wait's Cancel
 * ending the selector as the picker's own Cancel does), then answered. */
void picked_urls(const wmOperator *op, NSArray<NSURL *> *urls)
{
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  urls_to_paths(urls, ^(std::vector<std::string> paths, const bool cancelled) {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (!still_this()) {
        return;
      }
      if (cancelled) {
        finish(C, false, {});
        return;
      }
      /* -=S=- (usd, 12-21, GitHub issue 47): a file that could not be read says so. */
      const std::string failure = read_failure(paths);
      if (!failure.empty()) {
        trace("files: %s", failure.c_str());
        WM_global_report(RPT_ERROR, failure.c_str());
        finish(C, false, {});
        return;
      }
      /* (The names checked against the operator's endings first, then a library's
       * contents or an importer's options: #answer_picked, as the bench's pick: does.) */
      answer_picked(C, paths);
    });
  });
}

void open_show()
{
  const Kind kind = g_pending.kind;
  const wmOperator *op = g_pending.op;
  /* -=S=- (usd, 12-14, issue 30): a picture can come from Photos. */
  if (image_source_wanted() && !g_pending.source_chosen && source_choice_show()) {
    g_pending.picker_shown = true;
    return;
  }
  NSArray<UTType *> *types = picker_types(kind);
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  /* -=S=- (usd, 12-21, GitHub issue 47): Install from Disk asks for one file. Its operator takes
   * a list (`files`), which made its picker the only common one in multiple selection: "1 item
   * selected" and an Open button that, for a .zip in iCloud Drive, did nothing. One file picks at
   * the tap, as everywhere else, and still fills the list. */
  const bool multiple = kind == Kind::OpenFiles &&
                        g_pending.idname != "EXTENSIONS_OT_package_install_files";
  g_picker_multiple = multiple;
  g_pending.picker_shown = picker_show(
      types, multiple, g_pending.folder,
      ^(NSArray<NSURL *> *urls) {
        if (!still_this()) {
          return;
        }
        NSURL *first = urls.firstObject;
        NSString *folder = kind == Kind::OpenFolder ? first.path :
                                                      first.path.stringByDeletingLastPathComponent;
        if (folder.length) {
          [NSUserDefaults.standardUserDefaults setObject:folder forKey:k_last_folder];
        }
        picked_urls(op, urls);
      },
      ^{
        enqueue_edit(nullptr, [=](bContext *C) {
          if (still_this()) {
            finish(C, false, {});
          }
        });
      });
  if (!g_pending.picker_shown) {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, false, {});
      }
    });
  }
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Saving: the name, the place, the operator's options
 * \{ */

std::string save_folder_default()
{
  NSString *kept = [NSUserDefaults.standardUserDefaults stringForKey:k_save_folder];
  if (kept.length && [NSFileManager.defaultManager isWritableFileAtPath:kept]) {
    return kept.UTF8String;
  }
  return documents_dir();
}

/** The place as the Files app names it: "On My iPad" for the app's own Documents. */
NSString *folder_title(const std::string &folder)
{
  if (folder == documents_dir()) {
    return @"On My iPad";
  }
  NSString *path = ns(folder);
  if ([path containsString:@"/Mobile Documents/com~apple~CloudDocs"]) {
    NSString *rest = [path componentsSeparatedByString:@"/com~apple~CloudDocs"].lastObject;
    return rest.length > 1 ? [@"iCloud Drive" stringByAppendingString:rest] : @"iCloud Drive";
  }
  return path.lastPathComponent;
}

std::string save_path()
{
  std::string name = g_pending.name;
  /* -=S=- hook (usd U4): a name that already ends in one of the operator's own extensions keeps
   * it, as the File Browser keeps it (USD's exporter writes .usd, .usda, .usdc or .usdz by the
   * name: "scene.usdz" stays that, not "scene.usdz.usdc"). */
  bool own_extension = false;
  for (const std::string &e : g_pending.extensions) {
    own_extension = own_extension || BLI_path_extension_check(name.c_str(), ("." + e).c_str());
  }
  if (!g_pending.extension.empty() && !own_extension &&
      !StringRef(name).endswith(StringRef(g_pending.extension)))
  {
    name += g_pending.extension;
  }
  char path[FILE_MAX];
  BLI_path_join(path, sizeof(path), g_pending.folder.c_str(), name.c_str());
  return path;
}

void save_sheet_show();
void library_sheet_show();
void library_finish(bContext *C, const std::string &path, const std::string &group,
                    const std::vector<std::string> &names);

void save_confirmed()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  const std::string path = save_path();
  auto run = [=]() {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, true, {path});
      }
    });
  };
  if (g_pending.name.empty()) {
    save_sheet_show();
    return;
  }
  if (g_pending.check_existing && BLI_exists(path.c_str())) {
    /* Blender's own question before it overwrites (`FILE_OT_execute`'s check). */
    UIViewController *root = window_open();
    if (root == nil) {
      run();
      return;
    }
    UIAlertController *alert = [UIAlertController
        alertControllerWithTitle:[NSString stringWithFormat:@"Replace \"%@\"?",
                                                            ns(path).lastPathComponent]
                         message:@"A file with this name is already there. Replacing it can't "
                                 @"be undone."
                  preferredStyle:UIAlertControllerStyleAlert];
    g_overwrite_cancel = ^{
      g_overwrite_cancel = g_overwrite_replace = nil;
      window_close();
      if (still_this()) {
        save_sheet_show();
      }
    };
    g_overwrite_replace = ^{
      g_overwrite_cancel = g_overwrite_replace = nil;
      window_close();
      run();
    };
    [alert addAction:[UIAlertAction actionWithTitle:@"Cancel"
                                              style:UIAlertActionStyleCancel
                                            handler:^(UIAlertAction *) {
                                              /* (Held here: the block lets go of
                                               * itself as its first step.) */
                                              void (^press)(void) = g_overwrite_cancel;
                                              if (press) {
                                                press();
                                              }
                                            }]];
    [alert addAction:[UIAlertAction actionWithTitle:@"Replace"
                                              style:UIAlertActionStyleDestructive
                                            handler:^(UIAlertAction *) {
                                              /* (Held here: the block lets go of
                                               * itself as its first step.) */
                                              void (^press)(void) = g_overwrite_replace;
                                              if (press) {
                                                press();
                                              }
                                            }]];
    UIWindow *window = g_window;
    dispatch_async(dispatch_get_main_queue(), ^{
      if (g_window == window) {
        [root presentViewController:alert animated:YES completion:nil];
      }
    });
    return;
  }
  run();
}

/** The sheet's body: the name, the place with Choose Folder, then the operator's own options
 * as rows of the panel engine on its properties. */
void save_rows_build(const float width)
{
  const wmOperator *op = g_pending.op;
  enqueue_edit(nullptr, [=](bContext *C) {
    if (!(g_pending.active && g_pending.op == op) || !op_alive(C, op)) {
      dispatch_async(dispatch_get_main_queue(), ^{
        settings_sheet_set_rows(nullptr, width);
      });
      return;
    }
    wmWindowManager *wm = CTX_wm_manager(C);
    wmWindow *win = CTX_wm_window(C) ? CTX_wm_window(C) : wm->windows.first();
    static const char *k_set = R"JSON({
  "root": "node", "needs": "",
  "sections": [
    {"id": "SHARIT_PT_file_save_options", "hide_header": true, "rows": [{"auto": ""}]}
  ]
})JSON";
    panel_set_register("sharit_file_save_options", k_set);
    const PointerRNA op_ptr = RNA_pointer_create_discrete(&wm->id, op->ptr->type, op->ptr->data);
    /* The rows' editor: the frame's main one (a queued edit runs with no area or region in the
     * context, and with none the rows view isn't built: the sheet would show no options). */
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    ScrArea *rows_area = screen ? frame_main_area(screen) : nullptr;
    if (rows_area == nullptr && screen) {
      rows_area = screen->areabase.first();
    }
    ARegion *rows_region = rows_area ? BKE_area_find_region_type(rows_area, RGN_TYPE_WINDOW) :
                                       nullptr;
    UIView *options = (__bridge_transfer UIView *)panel_rows_view(
        "sharit_file_save_options", op_ptr, win, rows_area, rows_region, width);

    SKTextField *name = [[SKTextField alloc] init];
    name.text = ns(g_pending.name);
    name.placeholder = @"Name";
    name.continuous = YES;
    name.accessibilityIdentifier = @"files.name";
    __weak SKTextField *weak_name = name;
    [name addAction:[UIAction actionWithHandler:^(UIAction *) {
            if (g_pending.active && g_pending.op == op) {
              g_pending.name = weak_name.text.UTF8String ?: "";
            }
          }]
        forControlEvents:UIControlEventValueChanged | UIControlEventEditingChanged];
    SKPropertyRow *name_row = [[SKPropertyRow alloc] initWithLabel:@"Name" control:name decorator:nil];

    SKButton *place = [SKButton buttonWithTitle:folder_title(g_pending.folder)
                                           icon:@"FILE_FOLDER"
                                          style:SKButtonStyleField];
    place.accessibilityIdentifier = @"files.place";
    [place addAction:[UIAction actionWithHandler:^(UIAction *) {
             /* The sheet steps aside for the folder picker and comes back with the answer. */
             settings_sheet_close();
             const bool shown = picker_show(
                 @[ UTTypeFolder ], false, g_pending.folder,
                 ^(NSArray<NSURL *> *urls) {
                   NSURL *folder = urls.firstObject;
                   access_take(folder);
                   if (g_pending.active && g_pending.op == op) {
                     if (folder.path.length) {
                       g_pending.folder = folder.path.UTF8String;
                       [NSUserDefaults.standardUserDefaults setObject:folder.path
                                                               forKey:k_save_folder];
                     }
                     save_sheet_show();
                   }
                 },
                 ^{
                   if (g_pending.active && g_pending.op == op) {
                     save_sheet_show();
                   }
                 });
             if (!shown && g_pending.active && g_pending.op == op) {
               save_sheet_show();
             }
           }]
        forControlEvents:UIControlEventPrimaryActionTriggered];
    SKPropertyRow *place_row = [[SKPropertyRow alloc] initWithLabel:@"Where" control:place decorator:nil];

    UIStackView *stack = [[UIStackView alloc] init];
    stack.axis = UILayoutConstraintAxisVertical;
    stack.spacing = 8.0;
    [stack addArrangedSubview:name_row];
    [stack addArrangedSubview:place_row];
    if (options) {
      [stack addArrangedSubview:options];
      [options.heightAnchor constraintEqualToConstant:options.frame.size.height].active = YES;
    }
    const CGSize fit = [stack systemLayoutSizeFittingSize:CGSizeMake(width, 0.0)
                            withHorizontalFittingPriority:UILayoutPriorityRequired
                                  verticalFittingPriority:UILayoutPriorityFittingSizeLevel];
    stack.frame = CGRectMake(0.0, 0.0, width, fit.height);
    void *retained = (__bridge_retained void *)stack;
    dispatch_async(dispatch_get_main_queue(), ^{
      settings_sheet_set_rows(retained, width);
    });
  });
}

void save_sheet_show()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  const std::string title = g_pending.idname == "WM_OT_save_as_mainfile" ? "Save As" :
                            g_pending.idname == "WM_OT_save_mainfile"    ? "Save" :
                                                                           "Save File";
  const bool shown = settings_sheet_show(
      title, "Save", "file save for " + g_pending.idname,
      [](const float width) { save_rows_build(width); },
      [=]() {
        if (still_this()) {
          save_confirmed();
        }
      },
      [=]() {
        enqueue_edit(nullptr, [=](bContext *C) {
          if (still_this()) {
            finish(C, false, {});
          }
        });
      });
  if (!shown) {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, false, {});
      }
    });
  }
}

/** Link / Append's sheet, once names are picked: what is linked or appended (From, the kind's
 * names) above the operator's own options as rows (the Save sheet's options rows), its button
 * Link or Append; Cancel ends the selector with nothing done. */
static void library_rows_build(const float width)
{
  const wmOperator *op = g_pending.op;
  enqueue_edit(nullptr, [=](bContext *C) {
    if (!(g_pending.active && g_pending.op == op) || !op_alive(C, op)) {
      dispatch_async(dispatch_get_main_queue(), ^{
        settings_sheet_set_rows(nullptr, width);
      });
      return;
    }
    wmWindowManager *wm = CTX_wm_manager(C);
    wmWindow *win = CTX_wm_window(C) ? CTX_wm_window(C) : wm->windows.first();
    static const char *k_set = R"JSON({
  "root": "node", "needs": "",
  "sections": [
    {"id": "SHARIT_PT_file_library_options", "hide_header": true, "rows": [{"auto": ""}]}
  ]
})JSON";
    panel_set_register("sharit_file_library_options", k_set);
    const PointerRNA op_ptr = RNA_pointer_create_discrete(&wm->id, op->ptr->type, op->ptr->data);
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    ScrArea *rows_area = screen ? frame_main_area(screen) : nullptr;
    if (rows_area == nullptr && screen) {
      rows_area = screen->areabase.first();
    }
    ARegion *rows_region = rows_area ? BKE_area_find_region_type(rows_area, RGN_TYPE_WINDOW) :
                                       nullptr;
    UIView *options = (__bridge_transfer UIView *)panel_rows_view(
        "sharit_file_library_options", op_ptr, win, rows_area, rows_region, width);
    SKLabel *from = [SKLabel labelWithText:ns(g_pending.lib_path).lastPathComponent icon:@"FILE_BLEND"];
    SKPropertyRow *from_row = [[SKPropertyRow alloc] initWithLabel:@"From" control:from decorator:nil];
    NSString *what = g_pending.lib_names.size() == 1 ?
                         ns(g_pending.lib_names[0]) :
                         [NSString stringWithFormat:@"%lu %@", (unsigned long)g_pending.lib_names.size(),
                                                    ns(g_pending.lib_group)];
    SKLabel *items = [SKLabel labelWithText:what icon:nil];
    SKPropertyRow *items_row = [[SKPropertyRow alloc] initWithLabel:ns(g_pending.lib_group)
                                                            control:items
                                                          decorator:nil];
    UIStackView *stack = [[UIStackView alloc] init];
    stack.axis = UILayoutConstraintAxisVertical;
    stack.spacing = 8.0;
    [stack addArrangedSubview:from_row];
    [stack addArrangedSubview:items_row];
    if (options) {
      [stack addArrangedSubview:options];
      [options.heightAnchor constraintEqualToConstant:options.frame.size.height].active = YES;
    }
    const CGSize fit = [stack systemLayoutSizeFittingSize:CGSizeMake(width, 0.0)
                            withHorizontalFittingPriority:UILayoutPriorityRequired
                                  verticalFittingPriority:UILayoutPriorityFittingSizeLevel];
    stack.frame = CGRectMake(0.0, 0.0, width, fit.height);
    void *retained = (__bridge_retained void *)stack;
    dispatch_async(dispatch_get_main_queue(), ^{
      settings_sheet_set_rows(retained, width);
    });
  });
}

void library_sheet_show()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  const bool link = g_pending.idname == "WM_OT_link";
  const bool shown = settings_sheet_show(
      link ? "Link" : "Append", link ? "Link" : "Append", "file library for " + g_pending.idname,
      [](const float width) { library_rows_build(width); },
      [=]() {
        enqueue_edit(nullptr, [=](bContext *C) {
          if (still_this()) {
            const std::string path = g_pending.lib_path, group = g_pending.lib_group;
            const std::vector<std::string> names = g_pending.lib_names;
            library_finish(C, path, group, names);
          }
        });
      },
      [=]() {
        enqueue_edit(nullptr, [=](bContext *C) {
          if (still_this()) {
            finish(C, false, {});
          }
        });
      });
  if (!shown) {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        finish(C, false, {});
      }
    });
  }
}

/* -------------------------------------------------------------------- */
/** \name -=S=- (usd U4): an importer's options, after the picker
 *
 * The picker answers, then the Import sheet: the picked file's name above the operator's own
 * options as rows (the Save sheet's options rows), the operator's name as its title, Cancel and
 * Import (the HIG's Sheets page). Import runs the operator on the picked files as the File
 * Browser's Import button does; Cancel ends the selector with nothing done. For every importer
 * with options (USD, OBJ, STL, PLY, FBX...); Open and Link / Append keep their own ways.
 * \{ */

/** An importer (its idname says so: `WM_OT_usd_import`, `IMPORT_SCENE_OT_fbx`) with options a
 * person sets: a property that isn't hidden and isn't the File Browser's own. */
static bool import_options_in(PointerRNA *ptr);

static bool import_sheet_wanted(const wmOperator *op)
{
  if (op == nullptr || op->type == nullptr || !BLI_strcasestr(op->type->idname, "import")) {
    return false;
  }
  return import_options_in(op->ptr);
}

/** -=S=- (usd, 12-22): #import_sheet_wanted's check on an operator's properties, so a type can be
 * asked before any operator exists (#open_document_import_sheet). */
static bool import_options_in(PointerRNA *ptr)
{
  static const char *k_file_browser[] = {"filepath", "directory", "filename", "files",
                                         "check_existing", "display_type", "sort_method",
                                         "hide_props_region", "relative_path"};
  bool any = false;
  RNA_STRUCT_BEGIN (ptr, prop) {
    const char *id = RNA_property_identifier(prop);
    if (any || STREQ(id, "rna_type") || (RNA_property_flag(prop) & PROP_HIDDEN) ||
        StringRef(id).startswith("filter_"))
    {
      continue;
    }
    bool own = false;
    for (const char *name : k_file_browser) {
      own = own || STREQ(id, name);
    }
    any = !own;
  }
  RNA_STRUCT_END;
  return any;
}

static void import_sheet_show();

/* One Import (-=S=-, editors, 12-09).
 *
 * The top row's Import: the picker at once (any file), the importer found from the files' endings
 * through Blender's own file handlers, as Blender's drop finds it (`io_drop_import_file.cc`), then
 * that importer's Import sheet with a Type row on top: every importer of Blender's Import menu,
 * so a file no handler takes, or one several take (.svg), is imported by choosing. A Type changed
 * ends the importer under the sheet and invokes the chosen one with the same files (#g_one): its
 * rows come in place of the old ones, the sheet stays. */

struct Importer {
  std::string idname;
  std::string label;
};

/** Blender's Import menu (`TOPBAR_MT_file_import`, the add-ons' rows too), its importers in order
 * with its labels: the menu drawn as the menu search draws one, into a block never shown. */
static std::vector<Importer> import_menu_importers(bContext *C)
{
  std::vector<Importer> r;
  MenuType *mt = WM_menutype_find("TOPBAR_MT_file_import", false);
  if (mt == nullptr || CTX_wm_window(C) == nullptr || !WM_menutype_poll(C, mt)) {
    return r;
  }
  ui::Block *block = ui::block_begin(
      C, CTX_data_scene(C), CTX_wm_window(C), nullptr, "sharit_import_types", ui::EmbossType::Emboss);
  ui::Layout &layout = ui::block_layout(block,
                                        ui::LayoutDirection::Vertical,
                                        ui::LayoutType::Menu,
                                        0,
                                        0,
                                        200,
                                        0,
                                        UI_MENU_PADDING,
                                        ui::style_get_dpi());
  layout.operator_context_set(wm::OpCallContext::InvokeRegionWin);
  ui::menutype_draw(C, mt, &layout);
  ui::block_end(C, block);
  for (const std::unique_ptr<ui::Button> &but : block->buttons_ptrs) {
    if (but->optype == nullptr) {
      continue;
    }
    std::string label = but->drawstr.empty() ? but->str : but->drawstr;
    const size_t sep = label.find(UI_SEP_CHAR);
    if (sep != std::string::npos) {
      label = label.substr(0, sep);
    }
    if (label.empty()) {
      label = WM_operatortype_name(but->optype, but->opptr);
    }
    const std::string idname = but->optype->idname;
    if (std::none_of(r.begin(), r.end(), [&](const Importer &i) { return i.idname == idname; })) {
      r.push_back({idname, label});
    }
  }
  ui::block_free(C, block);
  return r;
}

/** A file handler's importer as an operator idname ("WM_OT_obj_import"; a Python handler names
 * it "import_scene.gltf"); "" when it isn't registered. */
static std::string handler_importer(const bke::FileHandlerType &handler)
{
  wmOperatorType *ot = WM_operatortype_find(handler.import_operator, true);
  return ot ? ot->idname : "";
}

/** The importer Blender's drop would offer first for `paths` (`file_handlers_poll_file_drop`: the
 * first handler, in Blender's order, that takes the ending of any of them, any case), one of
 * `importers`; "" when none. (Its editor poll is not asked: nothing is dropped anywhere.) */
static std::string import_detect(const std::vector<std::string> &paths,
                                 const std::vector<Importer> &importers)
{
  const Span<std::string> span(paths.data(), int64_t(paths.size()));
  for (const std::unique_ptr<bke::FileHandlerType> &handler : bke::file_handlers()) {
    const std::string idname = handler_importer(*handler);
    if (idname.empty() || std::none_of(importers.begin(), importers.end(), [&](const Importer &i) {
          return i.idname == idname;
        }))
    {
      continue;
    }
    if (!handler->filter_supported_paths(span).is_empty()) {
      return idname;
    }
  }
  return "";
}

/** Of `paths`, those the file handler of `idname` takes (`filter_supported_paths`, as the drop
 * hands them over); every one when it has no handler. The others in `left`. */
static std::vector<std::string> import_paths_for(const std::string &idname,
                                                 const std::vector<std::string> &paths,
                                                 std::vector<std::string> &left)
{
  const Span<std::string> span(paths.data(), int64_t(paths.size()));
  for (const std::unique_ptr<bke::FileHandlerType> &handler : bke::file_handlers()) {
    if (handler_importer(*handler) != idname) {
      continue;
    }
    std::vector<std::string> taken;
    std::vector<bool> in(paths.size(), false);
    for (const int64_t i : handler->filter_supported_paths(span)) {
      in[size_t(i)] = true;
    }
    for (size_t i = 0; i < paths.size(); i++) {
      (in[i] ? taken : left).push_back(paths[i]);
    }
    return taken;
  }
  return paths;
}

static void one_import_sheet_show();
static void one_import_switch(bContext *C, const std::string &idname, bool by_hand);

void picked(bContext *C, const std::vector<std::string> &paths)
{
  wmOperator *op = g_pending.op;
  if (!paths.empty() && op_alive(C, op) && import_sheet_wanted(op)) {
    g_pending.import_sheet = true;
    g_pending.import_paths = paths;
    import_sheet_show();
    return;
  }
  finish(C, true, paths);
}

/** The picker's answer (the system's, or the bench's `pick:`): the files whose names end in one
 * of the operator's extensions go on (a library's contents, or #picked: an importer's sheet, or
 * the operator), and those left out are named in one report. None does: an alert names the file
 * and the endings this operator takes, "Choose Another" shows the picker again in that folder
 * for the same operator, "Cancel" ends the operator as the picker's own Cancel does. */
void answer_picked(bContext *C, const std::vector<std::string> &paths)
{
  const Kind kind = g_pending.kind;
  std::vector<std::string> taken, left;
  for (const std::string &path : paths) {
    (kind == Kind::OpenFolder || name_has_extension(path, g_pending.extensions) ? taken : left)
        .push_back(path);
  }
  if (!taken.empty()) {
    if (!left.empty()) {
      std::string names;
      for (const std::string &path : left) {
        names += std::string(names.empty() ? "" : ", ") + BLI_path_basename(path.c_str());
      }
      WM_global_reportf(RPT_WARNING, "Left out, not %s: %s",
                        extensions_phrase(g_pending.extensions).c_str(), names.c_str());
      trace("files: %s for %s: left out %s", kind_name(kind), g_pending.idname.c_str(),
            names.c_str());
    }
    if (kind == Kind::Library) {
      library_show(C, taken[0]);
      return;
    }
    if (g_pending.idname == k_import_any) {
      /* One Import: the importer from the files' endings, its sheet with the Type row. */
      one_import_begin(C, taken);
      return;
    }
    /* -=S=- hook (usd U4): an importer's options come first. */
    picked(C, taken);
    return;
  }
  if (paths.empty()) {
    finish(C, false, {});
    return;
  }
  const wmOperator *op = g_pending.op;
  char dir[FILE_MAX] = "";
  BLI_path_split_dir_part(paths[0].c_str(), dir, sizeof(dir));
  BLI_path_slash_rstrip(dir);
  const std::string folder = dir;
  const std::string phrase = extensions_phrase(g_pending.extensions);
  const std::string name = paths.size() == 1 ? "\u201c" + std::string(BLI_path_basename(paths[0].c_str())) +
                                                   "\u201d isn\u2019t a " + phrase + " file" :
                                               "None of the " + std::to_string(paths.size()) +
                                                   " files is a " + phrase + " file";
  const std::string message = "This opens only " + phrase + " files. Choose another file.";
  /* (Run through the door, #enqueue_edit, both routes: the context has its window.) */
  const bool asked = alert_native(
      C, name, message,
      {{"Choose Another\u2026", 1, true, false, false}, {"Cancel", 0, false, true, false}},
      [op, folder](bContext *C, const int id) {
        if (!(g_pending.active && g_pending.op == op) || !op_alive(C, op)) {
          return;
        }
        if (id != 1) {
          trace("files: a wrong file for %s: cancelled", g_pending.idname.c_str());
          finish(C, false, {});
          return;
        }
        if (!folder.empty()) {
          g_pending.folder = folder;
        }
        g_pending.source_chosen = true; /* -=S=- (usd, 12-14): another file, from Files. */
        /* UIKit work outside Blender's event handling, as the first picker. */
        dispatch_async(dispatch_get_main_queue(), ^{
          if (g_pending.active && g_pending.op == op) {
            open_show();
          }
        });
      });
  trace("files: %s for %s: %s, not %s: %s", kind_name(kind), g_pending.idname.c_str(),
        paths[0].c_str(), phrase.c_str(), asked ? "asked natively" : "cancelled with a report");
  if (!asked) {
    WM_global_reportf(RPT_ERROR, "%s. %s", name.c_str(), message.c_str());
    finish(C, false, {});
  }
}

static void import_rows_build(const float width)
{
  const wmOperator *op = g_pending.op;
  enqueue_edit(nullptr, [=](bContext *C) {
    if (!(g_pending.active && g_pending.op == op) || !op_alive(C, op)) {
      dispatch_async(dispatch_get_main_queue(), ^{
        settings_sheet_set_rows(nullptr, width);
      });
      return;
    }
    wmWindowManager *wm = CTX_wm_manager(C);
    wmWindow *win = CTX_wm_window(C) ? CTX_wm_window(C) : wm->windows.first();
    static const char *k_set = R"JSON({
  "root": "node", "needs": "",
  "sections": [
    {"id": "SHARIT_PT_file_import_options", "hide_header": true, "rows": [{"auto": ""}]}
  ]
})JSON";
    panel_set_register("sharit_file_import_options", k_set);
    const PointerRNA op_ptr = RNA_pointer_create_discrete(&wm->id, op->ptr->type, op->ptr->data);
    bScreen *screen = win ? WM_window_get_active_screen(win) : nullptr;
    ScrArea *rows_area = screen ? frame_main_area(screen) : nullptr;
    if (rows_area == nullptr && screen) {
      rows_area = screen->areabase.first();
    }
    ARegion *rows_region = rows_area ? BKE_area_find_region_type(rows_area, RGN_TYPE_WINDOW) :
                                       nullptr;
    UIView *options = (__bridge_transfer UIView *)panel_rows_view(
        "sharit_file_import_options", op_ptr, win, rows_area, rows_region, width);
    const std::vector<std::string> &paths = g_pending.import_paths;
    NSString *what = paths.size() == 1 ?
                         ns(paths[0]).lastPathComponent :
                         [NSString stringWithFormat:@"%lu files", (unsigned long)paths.size()];
    SKLabel *file = [SKLabel labelWithText:what icon:@"FILE"];
    file.accessibilityIdentifier = @"files.import_file";
    SKPropertyRow *file_row = [[SKPropertyRow alloc] initWithLabel:paths.size() == 1 ? @"File" :
                                                                                        @"Files"
                                                           control:file
                                                         decorator:nil];
    UIStackView *stack = [[UIStackView alloc] init];
    stack.axis = UILayoutConstraintAxisVertical;
    stack.spacing = 8.0;
    if (g_pending.one_import) {
      /* -=S=- (editors, 12-09): one Import's Type, every importer of Blender's Import menu. */
      NSMutableArray<SKEnumItem *> *items = [NSMutableArray array];
      for (const Importer &importer : import_menu_importers(C)) {
        [items addObject:[SKEnumItem itemWithIdentifier:ns(importer.idname)
                                                   name:ns(importer.label)
                                                   icon:nil]];
      }
      SKPullDownButton *type = [SKPullDownButton menuButtonWithItems:items];
      type.menuTitle = @"Type";
      type.accessibilityLabel = @"Type";
      type.accessibilityIdentifier = @"files.import_type";
      if (g_pending.idname == k_import_any) {
        type.title = @"Choose\u2026";
      }
      else {
        type.selectedIdentifier = ns(g_pending.idname);
      }
      __weak SKPullDownButton *weak_type = type;
      [type addAction:[UIAction actionWithHandler:^(UIAction *) {
              NSString *chosen = weak_type.selectedIdentifier;
              if (chosen.length == 0) {
                return;
              }
              const std::string idname = chosen.UTF8String;
              enqueue_edit(nullptr, [idname](bContext *C) {
                if (g_pending.active && g_pending.one_import && g_pending.idname != idname) {
                  one_import_switch(C, idname, true);
                }
              });
            }]
          forControlEvents:UIControlEventValueChanged];
      [stack addArrangedSubview:[[SKPropertyRow alloc] initWithLabel:@"Type"
                                                             control:type
                                                           decorator:nil]];
    }
    [stack addArrangedSubview:file_row];
    if (options) {
      [stack addArrangedSubview:options];
      [options.heightAnchor constraintEqualToConstant:options.frame.size.height].active = YES;
    }
    const CGSize fit = [stack systemLayoutSizeFittingSize:CGSizeMake(width, 0.0)
                            withHorizontalFittingPriority:UILayoutPriorityRequired
                                  verticalFittingPriority:UILayoutPriorityFittingSizeLevel];
    stack.frame = CGRectMake(0.0, 0.0, width, fit.height);
    void *retained = (__bridge_retained void *)stack;
    dispatch_async(dispatch_get_main_queue(), ^{
      settings_sheet_set_rows(retained, width);
    });
  });
}

static void import_sheet_show()
{
  const wmOperator *op = g_pending.op;
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  const std::string title = op && op->type && op->type->name ? op->type->name : "Import";
  auto end = [=](const bool execute) {
    enqueue_edit(nullptr, [=](bContext *C) {
      if (still_this()) {
        const std::vector<std::string> paths = g_pending.import_paths;
        g_pending.import_sheet = false;
        g_pending.import_paths.clear();
        finish(C, execute, execute ? paths : std::vector<std::string>());
      }
    });
  };
  const bool shown = settings_sheet_show(
      title, "Import", "file import for " + g_pending.idname,
      [](const float width) { import_rows_build(width); },
      [=]() { end(true); },
      [=]() { end(false); });
  if (!shown) {
    end(false);
  }
}

/** One Import's sheet: the current importer's (or, with no Type yet, #SHARIT_OT_import_any's,
 * Import off). Its answers go to whichever importer is under it when they come. */
static void one_import_sheet_show()
{
  const wmOperator *op = g_pending.op;
  const std::string title = op && op->type && op->type->name ? op->type->name : "Import";
  auto end = [](const bool execute) {
    enqueue_edit(nullptr, [execute](bContext *C) {
      if (g_pending.active && g_pending.import_sheet && g_pending.one_import &&
          op_alive(C, g_pending.op))
      {
        const std::vector<std::string> paths = g_pending.import_paths;
        g_pending.import_sheet = false;
        g_pending.import_paths.clear();
        const bool run = execute && g_pending.idname != k_import_any;
        g_one = OneImport();
        finish(C, run, run ? paths : std::vector<std::string>());
      }
      else if (!g_one.next.empty()) {
        /* (Closed while the next importer was on its way: it ends when it asks.) */
        g_one.cancelled = true;
      }
    });
  };
  const bool shown = settings_sheet_show(
      title, "Import", "file import for " + g_pending.idname + "; type " +
                           (g_pending.idname == k_import_any ? "none" : g_pending.idname),
      [](const float width) { import_rows_build(width); },
      [=]() { end(true); },
      [=]() { end(false); });
  if (!shown) {
    end(false);
    return;
  }
  settings_sheet_set_confirm_enabled(g_pending.idname != k_import_any);
}

/** The importer under one Import's sheet changed to `idname`: the rows go (they read the old
 * operator), the old operator ends as a Cancel ends it, the new one is invoked and asks for its
 * file (#fileselect_native answers with the files picked, #one_import_sheet). */
static void one_import_switch(bContext *C, const std::string &idname, const bool by_hand)
{
  wmOperatorType *ot = WM_operatortype_find(idname.c_str(), true);
  if (ot == nullptr) {
    return;
  }
  if (settings_sheet_showing()) {
    settings_sheet_rows_clear();
  }
  if (g_pending.active) {
    g_pending.import_sheet = false;
    g_pending.import_paths.clear();
    finish(C, false, {});
  }
  g_one.next = ot->idname;
  g_one.by_hand = by_hand;
  g_one.cancelled = false;
  trace("files: one Import: %s%s for %d files", ot->idname, by_hand ? " (chosen)" : "",
        int(g_one.paths.size()));
  const wmOperatorStatus status = door::operator_call(C, ot, true);
  if (!(status & OPERATOR_RUNNING_MODAL) && !g_one.next.empty()) {
    /* (It didn't ask for a file: its poll failed here, or it runs at once.) */
    g_one = OneImport();
    settings_sheet_close();
    WM_global_reportf(RPT_ERROR, "%s can\u2019t import here", WM_operatortype_name(ot, nullptr).c_str());
  }
}

void one_import_begin(bContext *C, const std::vector<std::string> &paths)
{
  g_one = OneImport();
  g_one.paths = paths;
  const std::string detected = import_detect(paths, import_menu_importers(C));
  trace("files: one Import: %d files, %s", int(paths.size()),
        detected.empty() ? "no importer takes them" : detected.c_str());
  if (detected.empty()) {
    /* No handler takes them: the sheet with Type unset, Import off until one is chosen. */
    g_pending.one_import = true;
    g_pending.import_sheet = true;
    g_pending.import_paths = paths;
    one_import_sheet_show();
    return;
  }
  one_import_switch(C, detected, false);
}

/** The chosen importer asked for its file: its sheet, with the files its handler takes (every one
 * when its Type was chosen by hand); the others named in one report. */
void one_import_sheet(bContext *C)
{
  if (g_one.cancelled) {
    g_one = OneImport();
    finish(C, false, {});
    return;
  }
  std::vector<std::string> left;
  std::vector<std::string> paths = g_one.by_hand ?
                                       g_one.paths :
                                       import_paths_for(g_pending.idname, g_one.paths, left);
  if (paths.empty()) {
    paths = g_one.paths;
    left.clear();
  }
  if (!left.empty()) {
    std::string names;
    for (const std::string &path : left) {
      names += std::string(names.empty() ? "" : ", ") + BLI_path_basename(path.c_str());
    }
    WM_global_reportf(RPT_WARNING, "Left out of this import: %s", names.c_str());
  }
  g_pending.one_import = true;
  g_pending.import_sheet = true;
  g_pending.import_paths = paths;
  const wmOperator *op = g_pending.op;
  if (settings_sheet_showing()) {
    settings_sheet_reload(op->type->name ? op->type->name : "Import",
                          "file import for " + g_pending.idname + "; type " + g_pending.idname);
    settings_sheet_set_confirm_enabled(true);
  }
  else {
    one_import_sheet_show();
  }
}

/** The top row's Import (#one_import_begin): a file of any type asked for. Run without the
 * native picker (Blender's own File Browser, outside Touch) it has no importer: it says so. */
static wmOperatorStatus import_any_exec(bContext * /*C*/, wmOperator *op)
{
  BKE_report(op->reports, RPT_ERROR, "Choose the file\u2019s type: File > Import");
  return OPERATOR_CANCELLED;
}

static void SHARIT_OT_import_any(wmOperatorType *ot)
{
  ot->name = "Import";
  ot->idname = k_import_any;
  ot->description = "Import a file: its importer found from its name, its settings in one sheet";
  ot->invoke = WM_operator_filesel;
  ot->exec = import_any_exec;
  ot->poll = WM_operator_winactive;
  WM_operator_properties_filesel(ot,
                                 0,
                                 FILE_SPECIAL,
                                 FILE_OPENFILE,
                                 WM_FILESEL_FILEPATH | WM_FILESEL_DIRECTORY | WM_FILESEL_FILES,
                                 FILE_DEFAULTDISPLAY,
                                 FILE_SORT_DEFAULT);
}

/** \} */

/** What the operator starts with (its `filepath`, as its invoke set it): the name without its
 * extension, the extension, and the folder when it can be written in. */
void save_begin(wmOperator *op)
{
  std::string path;
  if (PropertyRNA *prop = RNA_struct_find_property(op->ptr, "filepath")) {
    path = RNA_property_string_get(op->ptr, prop);
  }
  char dir[FILE_MAX] = "", file[FILE_MAX] = "";
  BLI_path_split_dir_file(path.c_str(), dir, sizeof(dir), file, sizeof(file));
  const char *ext = BLI_path_extension(file);
  g_pending.extension = ext ? ext : "";
  g_pending.name = std::string(file).substr(0, strlen(file) - g_pending.extension.size());
  if (g_pending.name.empty()) {
    g_pending.name = "untitled";
  }
  BLI_path_slash_rstrip(dir);
  g_pending.folder = (dir[0] && [NSFileManager.defaultManager isWritableFileAtPath:ns(dir)]) ?
                         std::string(dir) :
                         save_folder_default();
}

/** \} */


/* -------------------------------------------------------------------- */
/** \name Link and Append: a library's contents
 * \{ */

SHLibraryListController *g_library = nil;

void library_forget()
{
  g_library = nil;
}

/** The operator's answer as Blender's File Browser gives it from a library: `directory`
 * "<file>.blend/<Group>/", `filename` the first name, `files` every name. */
void library_finish(bContext *C, const std::string &path, const std::string &group,
                    const std::vector<std::string> &names)
{
  if (!g_pending.active || names.empty()) {
    finish(C, false, {});
    return;
  }
  const Pending pending = g_pending;
  g_pending = Pending();
  if (!op_alive(C, pending.op)) {
    g_native_ops.erase(pending.op);
    return;
  }
  wmOperator *op = pending.op;
  char dir[FILE_MAX_LIBEXTRA];
  BLI_path_join(dir, sizeof(dir), path.c_str(), group.c_str());
  BLI_path_slash_ensure(dir, sizeof(dir));
  if (flag(op, "relative_path")) {
    BLI_path_rel(dir, BKE_main_blendfile_path(CTX_data_main(C)));
  }
  set_string(C, op, "directory", dir);
  set_string(C, op, "filename", names[0]);
  set_operator_names(op, "files", names);
  trace("files: library for %s: %s, %d of %s", pending.idname.c_str(), path.c_str(),
        int(names.size()), group.c_str());
  WM_event_fileselect_event(CTX_wm_manager(C), op, EVT_FILESELECT_EXEC);
}

/** What the .blend holds (Blender's own listing, as the File Browser's library view reads it),
 * as the native list. */
void library_show(bContext *C, const std::string &path)
{
  BlendFileReadReport reports = {};
  BlendHandle *bh = BLO_blendhandle_from_file(path.c_str(), &reports);
  if (bh == nullptr) {
    trace("files: \"%s\" can't be read as a library", path.c_str());
    finish(C, false, {});
    return;
  }
  NSMutableArray<NSString *> *groups = [NSMutableArray array];
  NSMutableArray<NSArray<NSString *> *> *names = [NSMutableArray array];
  LinkNode *kinds = BLO_blendhandle_get_linkable_groups(bh);
  for (LinkNode *k = kinds; k; k = k->next) {
    const char *group = static_cast<const char *>(k->link);
    const short idcode = BKE_idtype_idcode_from_name(group);
    int count = 0;
    LinkNode *list = BLO_blendhandle_get_datablock_names(bh, idcode, false, &count);
    NSMutableArray<NSString *> *these = [NSMutableArray array];
    for (LinkNode *n = list; n; n = n->next) {
      [these addObject:ns(static_cast<const char *>(n->link))];
    }
    BLI_linklist_freeN(list);
    if (these.count) {
      [groups addObject:ns(group)];
      [names addObject:[these sortedArrayUsingSelector:@selector(localizedStandardCompare:)]];
    }
  }
  BLI_linklist_freeN(kinds);
  BLO_blendhandle_close(bh);
  /* (A copy: the blocks below run after this returns, and a block keeps a reference parameter
   * as a reference.) */
  const std::string lib = path;
  const wmOperator *op = g_pending.op;
  const std::string confirm = g_pending.idname == "WM_OT_link" ? "Link" : "Append";
  auto still_this = [op]() { return g_pending.active && g_pending.op == op; };
  dispatch_async(dispatch_get_main_queue(), ^{
    if (!still_this()) {
      return;
    }
    UIViewController *root = window_open();
    if (root == nil) {
      enqueue_edit(nullptr, [=](bContext *C) {
        if (still_this()) {
          finish(C, false, {});
        }
      });
      return;
    }
    SHLibraryListController *list = [[SHLibraryListController alloc] initWithGroups:groups names:names];
    list.title = ns(lib).lastPathComponent;
    list.confirmTitle = ns(confirm);
    list.onConfirm = ^(NSString *group, NSArray<NSString *> *picked) {
      g_library = nil;
      window_close();
      if (!still_this()) {
        return;
      }
      /* Then the operator's own options (Instance Collections, Active Collection...) in a sheet,
       * its button Link or Append: Blender's File Browser shows them beside the library's
       * contents. */
      g_pending.lib_path = lib;
      g_pending.lib_group = group.UTF8String ?: "";
      g_pending.lib_names.clear();
      for (NSString *n in picked) {
        g_pending.lib_names.emplace_back(n.UTF8String ?: "");
      }
      library_sheet_show();
    };
    list.onCancel = ^{
      g_library = nil;
      window_close();
      enqueue_edit(nullptr, [=](bContext *C) {
        if (still_this()) {
          finish(C, false, {});
        }
      });
    };
    g_library = list;
    UINavigationController *nav = [[UINavigationController alloc] initWithRootViewController:list];
    nav.modalPresentationStyle = UIModalPresentationFormSheet;
    UIWindow *window = g_window;
    dispatch_async(dispatch_get_main_queue(), ^{
      if (g_window == window) {
        [root presentViewController:nav animated:YES completion:nil];
      }
    });
  });
}

/** \} */

}  // namespace

/* -=S=- (usd, 12-22): see `ED_sharit_frame.hh`. One file, one behaviour: a document iPadOS hands
 * the app (the Files app's "open in", a drop, the drawer's system browser) whose importer has
 * options goes the way the top row's Import goes (#one_import_begin): its Import sheet. */
bool open_document_import_sheet(bContext *C, wmWindow *win, const char *path)
{
  if (C == nullptr || path == nullptr || !frame_active()) {
    trace("files: open-document sheet: not Touch's frame");
    return false;
  }
  const std::vector<std::string> paths = {path};
  /* The window the document came to (the GHOST event's, live in the window manager now), through
   * the door: its screen, no editor, as Blender's handlers give it; put back afterwards. */
  const door::Where in_window = door::Where::given(win, nullptr, nullptr);
  std::string detected;
  {
    door::Scope scope(C, in_window);
    detected = import_detect(paths, import_menu_importers(C));
  }
  wmOperatorType *ot = detected.empty() ? nullptr : WM_operatortype_find(detected.c_str(), true);
  if (ot == nullptr) {
    trace("files: open-document sheet: no importer of the Import menu takes \"%s\"",
          BLI_path_basename(path));
    return false;
  }
  PointerRNA ptr = WM_operator_properties_create_ptr(ot);
  const bool options = import_options_in(&ptr);
  WM_operator_properties_free(&ptr);
  if (!options) {
    trace("files: open-document sheet: %s has no options", ot->idname);
    return false;
  }
  trace("files: \"%s\" handed to the app: %s's Import sheet", BLI_path_basename(path), ot->idname);
  door::Scope scope(C, in_window);
  one_import_begin(C, paths);
  return true;
}

/* -------------------------------------------------------------------- */
/** \name Blender's side
 * \{ */

/** -=S=- (usd, 12-14; GitHub issues 12, 30, 37): the iPad's picker and sheets answer a file request
 * in every interface style, not only in Touch. Blender's File Browser sees only the app's own
 * folders on the iPad, so in Desktop style (and the -=S=- style) nothing on the iPad, in iCloud
 * Drive or another provider could be opened, saved to or loaded as an image. The picker and the
 * sheets present on a window of their own above the scene's, so no Touch frame is needed. */
static bool files_native_here()
{
  return !G.background;
}

bool fileselect_native(bContext *C, wmOperator *op)
{
  /* A selector asked for while an older one is up: the older one's views go and its record is
   * dropped first, whether or not the new one is shown natively. (Blender has ended the older
   * operator by then, #EVT_FILESELECT_EXTERNAL_CANCEL, and freed it; one still waiting, in
   * another window, is cancelled through Blender.) So a record never outlives its picker, and
   * none can read as native for a later operator at the same address. */
  if (g_pending.active && g_pending.op != op) {
    /* (editors, 12-09: Link and Append's options sheet and its contents' list too.) */
    if (own_sheet_showing()) {
      settings_sheet_close();
    }
    library_forget();
    window_close();
    trace("files: %s for %s: replaced by a selector for %s", kind_name(g_pending.kind),
          g_pending.idname.c_str(), op ? op->type->idname : "?");
    const wmOperator *older = g_pending.op;
    finish(C, false, {});
    if (!op_alive(C, older)) {
      g_native_ops.erase(older);
    }
  }
  prune(C);
  if (op == nullptr || !files_native_here() || SHARIT_DEV_SWITCH("touch_files_off_")) {
    return false;
  }
  Pending pending;
  if (!classify(op, pending)) {
    trace("files: %s: Blender's own File Browser (not a selector the picker stands in for)",
          op->type->idname);
    return false;
  }
  pending.active = true;
  pending.op = op;
  pending.idname = op->type->idname;
  g_pending = pending;
  g_native_ops.insert(op);
  if (pending.kind == Kind::Save) {
    save_begin(op);
  }
  else {
    /* The folder the operator's invoke put it in, when it names a real one (an absolute path
     * that is there): the File Browser would open in it. */
    std::string start;
    if (PropertyRNA *prop = RNA_struct_find_property(op->ptr, "directory")) {
      if (RNA_property_type(prop) == PROP_STRING && RNA_property_is_set(op->ptr, prop)) {
        start = RNA_property_string_get(op->ptr, prop);
      }
    }
    if (start.empty()) {
      if (PropertyRNA *prop = RNA_struct_find_property(op->ptr, "filepath")) {
        if (RNA_property_type(prop) == PROP_STRING && RNA_property_is_set(op->ptr, prop)) {
          char dir[FILE_MAX] = "";
          const std::string path = RNA_property_string_get(op->ptr, prop);
          BLI_path_split_dir_part(path.c_str(), dir, sizeof(dir));
          start = dir;
        }
      }
    }
    if (!start.empty() && start[0] == '/' && BLI_is_dir(start.c_str())) {
      g_pending.folder = start;
    }
    if (!g_start_folder_next.empty()) {
      g_pending.folder = g_start_folder_next;
    }
  }
  g_start_folder_next.clear();
  trace("files: %s for %s (%d extensions)", kind_name(pending.kind), op->type->idname,
        int(pending.extensions.size()));
  if (!g_one.next.empty() && g_one.next == op->type->idname && pending.kind != Kind::Save) {
    /* -=S=- (editors, 12-09): the importer one Import's Type chose, its files picked already:
     * its sheet, not a picker. */
    g_one.next.clear();
    g_pending.one_import = true;
    enqueue_edit(nullptr, [op](bContext *C) {
      if (g_pending.active && g_pending.op == op && op_alive(C, op)) {
        one_import_sheet(C);
      }
    });
    return true;
  }
  /* UIKit work outside Blender's event handling. */
  dispatch_async(dispatch_get_main_queue(), ^{
    if (!(g_pending.active && g_pending.op == op)) {
      return;
    }
    if (g_pending.kind == Kind::Save) {
      save_sheet_show();
    }
    else {
      open_show();
    }
  });
  return true;
}

void files_operatortypes()
{
  WM_operatortype_append(SHARIT_OT_import_any);
}

bool fileselect_native_take(const wmOperator *op)
{
  work_wait_operator_taken(op); /* -=S=- (usd, 12-15, issue 39): it runs now. */
  return g_native_ops.erase(op) > 0;
}

/** Outside the app's own folders (its container and its bundle). */
static bool path_outside_app(const std::string &path)
{
  if (g_dev_outside.count(path)) {
    return true;
  }
  const std::string home = NSHomeDirectory().UTF8String ?: "";
  const std::string bundle = NSBundle.mainBundle.bundlePath.UTF8String ?: "";
  auto inside = [&path](const std::string &root) {
    return !root.empty() &&
           (StringRef(path).startswith(root + "/") || StringRef(path).startswith("/private" + root + "/"));
  };
  return !path.empty() && path[0] == '/' && !inside(home) && !inside(bundle);
}

static bool file_unreadable_ask_inner(bContext *C, const char *filepath);

/* -=S=- (usd, 12-16, GitHub issue 39): where every read of a .blend begins (`WM_file_read`: the
 * top row's Open, a recent file, a file handed over by another app, Revert, Recover). When the
 * read goes on, the wait's card is given to the screen first: Blender's read holds the main
 * thread, and a big file showed a still screen. It shows after 0.6 s, so a small file never
 * flashes it (`sharit_work_wait.mm`). */
bool file_unreadable_ask(bContext *C, const char *filepath)
{
  if (file_unreadable_ask_inner(C, filepath)) {
    return true;
  }
  if (filepath && filepath[0] && C && CTX_wm_window(C) && files_native_here() &&
      BLI_exists(filepath))
  {
    const std::string line = "Opening \u201c" + std::string(BLI_path_basename(filepath)) +
                             "\u201d";
    work_wait_begin_now(C, line.c_str(), "File opened");
  }
  return false;
}
/* -=S=- (usd, 12-16) END */

static bool file_unreadable_ask_inner(bContext *C, const char *filepath)
{
  const bool chained = g_unreadable_chain;
  g_unreadable_chain = false;
  if (filepath == nullptr || !filepath[0] || !files_native_here() ||
      SHARIT_DEV_SWITCH("touch_files_off_") || C == nullptr || CTX_wm_window(C) == nullptr)
  {
    return false;
  }
  const std::string path = filepath;
  if (!path_outside_app(path)) {
    return false;
  }
  /* (The access first, as Blender's read takes it: through the path's bookmark.) */
  GHOST_ISystem::getSystem()->startSecurityScopedFileAccess(filepath);
  /* -=S=- (usd, 12-15, GitHub issue 39): a file not on this device yet is brought here off the
   * main thread, with the wait shown, and Open runs again for it when it has come: Blender's own
   * read of it would hold the main thread for the whole download, with nothing shown. */
  if (g_read_ready.erase(path) == 0 && path_not_here(path)) {
    NSURL *url = [NSURL fileURLWithPath:ns(path)];
    /* What this read was asked with, carried to the Open that runs again: whether the file's
     * scripts may run (Trusted Source) and whether its interface is loaded. Blender's operators
     * set both globals from their own options just before they read (`wm_open_mainfile__open`,
     * Revert, Recover): the second Open is never more trusting than the first. */
    const bool scripts = (G.f & G_FLAG_SCRIPT_AUTOEXEC) != 0;
    const bool load_ui = (G.fileflags & G_FILE_NO_UI) == 0;
    coordinated_read(@[ url ], ^(NSArray<NSString *> *, const bool cancelled) {
      if (cancelled) {
        return;
      }
      enqueue_edit(nullptr, [path, scripts, load_ui](bContext *C) {
        wmOperatorType *ot = WM_operatortype_find("WM_OT_open_mainfile", false);
        if (ot == nullptr) {
          return;
        }
        /* (Its open state, `OPEN_MAINFILE_STATE_OPEN`, 2 in `wm_files.cc`: "Save changes?" was
         * answered on the way to this file already.) */
        g_read_ready.insert(path);
        door::operator_call(C, ot, true,
                            {{"filepath", path},
                             {"state", "2"},
                             {"use_scripts", scripts ? "True" : "False"},
                             {"load_ui", load_ui ? "True" : "False"}});
        g_read_ready.erase(path);
      });
    });
    trace("files: \"%s\" is not on this device yet: read off the main thread first", filepath);
    return true;
  }
  if (BLI_exists(filepath) && access(filepath, R_OK) == 0) {
    return false;
  }
  bool known = GHOST_iosFileAccessKnown(filepath);
  for (const RecentFile &recent : G.recent_files) {
    known = known || (recent.filepath && path == recent.filepath);
  }
  if (!known || chained) {
    /* (Never picked by the user: a script's or an add-on's path. Or the second in a row.) */
    trace("files: \"%s\" can't be read: Blender's own report (%s)", filepath,
          chained ? "chosen from the question's picker" : "not a path the user picked");
    return false;
  }
  const std::string name = BLI_path_basename(filepath);
  char dir[FILE_MAX] = "";
  BLI_path_split_dir_part(filepath, dir, sizeof(dir));
  BLI_path_slash_rstrip(dir);
  const std::string folder = dir;
  const bool asked = alert_native(
      C, "\u201c" + name + "\u201d can\u2019t be opened",
      "It may have been moved, renamed or deleted, or the permission to open it has ended.",
      {{"Choose File\u2026", 1, true, false, false}, {"Cancel", 0, false, true, false}},
      [path, folder](bContext *C, const int id) {
        if (id != 1) {
          trace("files: \"%s\" can't be opened: cancelled", path.c_str());
          return;
        }
        /* Blender's Open, its selector at the file's folder: started at its select-file-path
         * state (`OPEN_MAINFILE_STATE_SELECT_FILE_PATH`, 1, in `wm_files.cc`: the operator's
         * hidden `state`), past its discard-changes state: the user answered "Save changes?"
         * on the way to this file already, and is not asked a second time. */
        g_start_folder_next = folder;
        g_unreadable_chain = true;
        wmOperatorType *ot = WM_operatortype_find("WM_OT_open_mainfile", false);
        if (ot == nullptr) {
          return;
        }
        const wmOperatorStatus result = door::operator_call(C, ot, true, {{"state", "1"}});
        if (!(result & (OPERATOR_RUNNING_MODAL | OPERATOR_INTERFACE))) {
          g_start_folder_next.clear();
          g_unreadable_chain = false;
        }
      });
  trace("files: \"%s\" can't be read: %s", filepath, asked ? "asked natively" : "Blender's own report");
  return asked;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Development
 *
 * `Documents/touch_files_request` holding "<tag>|<step>", answered in `run/touch_files.txt`:
 * "read" (the selector shown natively: its kind, operator, extensions, whether the system's
 * picker is up; for a save its name and place); "pick:<path>[;<path>...]" (as the picker's
 * answer; paths under Documents) and "cancel"; for a save "name:<text>", "folder:<path under
 * Documents>" and "save" (the sheet's Save), "overwrite:replace" and "overwrite:cancel" (the
 * question's buttons). For a file that can't be opened any more: "outside:<path under
 * Documents>" (counted as outside the app's folders), "keep:<path>" (as a pick keeps it) and
 * "forget:<path>"; the read says where an open selector's picker starts and how many accesses
 * and bookmarks are held. The system's picker runs out of process: a script
 * can't tap in it.
 * \{ */

/* -=S=- (usd, 12-16): see `ED_sharit_frame.hh`. */
void path_label_shorten(char *path, const size_t path_maxncpy)
{
  /* (The system names the container with or without "/private" before it.) */
  auto bare = [](const std::string &p) {
    return p.rfind("/private/", 0) == 0 ? p.substr(8) : p;
  };
  const std::string documents = bare(documents_dir());
  const std::string given = bare(path ? path : "");
  if (documents.empty() || given.size() <= documents.size() + 1 ||
      given.compare(0, documents.size(), documents) != 0 || given[documents.size()] != '/')
  {
    return;
  }
  /* (The Files app names the folder by the app's name and never says "Documents": the path is
   * shown from the folder inside it, "Photos/IMG_0500.mp4".) */
  const std::string shown = given.substr(documents.size() + 1);
  BLI_strncpy(path, shown.c_str(), path_maxncpy);
}

/* -=S=- (usd, 12-22): the drawer's system file browser answers the bench's "browser:" steps
 * (`file_browser/sharit_files_system.mm`, a library that links this one). */
static std::string (*g_files_system_dev)(const std::string &) = nullptr;

void files_system_dev_set(std::string (*fn)(const std::string &step))
{
  g_files_system_dev = fn;
}

/* The bench's "browser:off" / "browser:on": kept here, which is always there, so it works
 * before any File Browser was drawn (the frame's own tests register a system view themselves). */
static bool g_files_system_bench_off = false;

bool files_system_bench_off()
{
  return g_files_system_bench_off;
}

static std::string files_system_dev(const std::string &step)
{
  if (step == "off" || step == "on") {
    g_files_system_bench_off = step == "off";
    return g_files_system_bench_off ? "system browser off for the session" : "system browser on";
  }
  return g_files_system_dev ? g_files_system_dev(step) : "no system browser FAIL";
}

void files_check_tick(bContext *C)
{
  static double last = 0.0;
  const double now = CACurrentMediaTime();
  if (now - last < 0.5) {
    return;
  }
  last = now;
  const std::string request = documents_dir() + "/touch_files_request";
  FILE *f = fopen(request.c_str(), "r");
  if (f == nullptr) {
    return;
  }
  char buf[2048] = {0};
  fread(buf, 1, sizeof(buf) - 1, f);
  fclose(f);
  remove(request.c_str());
  std::string text = buf;
  while (!text.empty() && (text.back() == '\n' || text.back() == ' ')) {
    text.pop_back();
  }
  const size_t bar = text.find('|');
  const std::string tag = text.substr(0, bar);
  const std::string step = bar == std::string::npos ? "read" : text.substr(bar + 1);
  std::string answer;
  prune(C);
  const bool alive = g_pending.active && op_alive(C, g_pending.op);
  if (step.rfind("browser:", 0) == 0) {
    /* -=S=- (usd, 12-22): the drawer's system file browser (`file_browser/sharit_files_system.mm`). */
    answer = files_system_dev(step.substr(8));
  }
  else if (step == "read") {
    if (!alive) {
      answer = g_pending.active ? "a selector whose operator is gone FAIL" : "none";
    }
    else {
      answer = std::string(kind_name(g_pending.kind)) + " for " + g_pending.idname + "; extensions";
      for (const std::string &e : g_pending.extensions) {
        answer += " " + e;
      }
      answer += g_pending.extensions.empty() ? " any" : "";
      if (g_pending.kind != Kind::Save) {
        answer += "; picker types";
        for (UTType *type in picker_types(g_pending.kind)) {
          answer += std::string(" ") + (type.identifier.UTF8String ?: "?");
        }
      }
      /* -=S=- (usd, 12-14, issue 30) */
      if (g_source_photos != nil) {
        answer += "; source choice shown";
      }
      else if (g_photos_shown) {
        answer += "; photos picker shown";
      }
      else {
        answer += g_window != nil ? "; system picker shown" : "; no system picker";
      }
      answer += " (picker " + std::to_string(g_pickers_shown) + ")";
      /* -=S=- (usd, 12-21, GitHub issue 47) */
      if (g_pending.kind != Kind::Save && g_window != nil && g_source_photos == nil &&
          !g_photos_shown)
      {
        answer += g_picker_multiple ? "; several files at once" : "; one file at a time";
      }
      if (g_pending.kind == Kind::Save) {
        answer += "; name '" + g_pending.name + "' extension '" + g_pending.extension + "' in '" +
                  g_pending.folder + "' (" + (folder_title(g_pending.folder).UTF8String ?: "") +
                  "); sheet " + (settings_sheet_showing() ? "shown" : "not shown") +
                  (g_overwrite_replace ? "; overwrite question shown" : "");
      }
    }
    answer += "; " + std::to_string(g_native_ops.size()) + " native selectors waiting";
    if (alive && g_pending.kind != Kind::Save) {
      answer += "; starts in '" + g_pending.folder + "'";
    }
    int held = 0, bookmarks = 0;
    GHOST_iosFileAccessCounts(&held, &bookmarks);
    answer += "; access held for " + std::to_string(held) + " paths, " + std::to_string(bookmarks) +
              " bookmarks kept";
    /* -=S=- (usd, 12-15, issue 39) */
    if (g_wait_name != nil && g_wait_window != nil && g_wait_window == g_window) {
      answer += std::string("; waiting for '") + (g_wait_name.UTF8String ?: "?") + "'";
    }
    answer += "; " + std::to_string(g_waits_shown) + " waits shown";
  }
  /* -=S=- (usd, 12-15, issue 39): "hold:on" holds every coordinated read as a download does (and
   * counts every outside file read by its path as not here yet), "hold:off" lets them go;
   * "wait:cancel" is the wait's Cancel; "pickread:<path under Documents>" answers the selector
   * as the system's picker does, through the coordinated read ("pick:" goes past it). */
  else if (step == "workwait:read") {
    answer = work_wait_read(); /* -=S=- (usd, 12-15, issue 39) */
  }
  else if (step == "hold:on" || step == "hold:off") {
    g_dev_hold.store(step == "hold:on");
    answer = step == "hold:on" ? "holding" : "let go";
  }
  /* -=S=- (usd, 12-18) */
  else if (step == "holdcopy:on" || step == "holdcopy:off") {
    g_dev_hold_copy.store(step == "holdcopy:on");
    answer = step == "holdcopy:on" ? "holding the copy" : "copy let go";
  }
  else if (step == "wait:cancel") {
    void (^press)(void) = g_wait_cancel;
    if (press == nil) {
      answer = "no wait shown FAIL";
    }
    else {
      press();
      answer = "cancelled";
    }
  }
  else if (step.rfind("pickread:", 0) == 0) {
    const std::string path = documents_dir() + "/" + step.substr(9);
    if (!alive || g_pending.kind == Kind::Save) {
      answer = "no selector shown FAIL";
    }
    else if (!BLI_exists(path.c_str())) {
      answer = "no such file FAIL";
    }
    else {
      window_close();
      picked_urls(g_pending.op, @[ [NSURL fileURLWithPath:ns(path)] ]);
      answer = "picked 1";
    }
  }
  /* -=S=- (usd, 12-16): "label:<path>" answers the path as a label shows it
   * (#path_label_shorten); "~" stands for the app's home. */
  else if (step.rfind("label:", 0) == 0) {
    std::string given = step.substr(6);
    const size_t home = given.find('~');
    if (home != std::string::npos) {
      given.replace(home, 1,
                    documents_dir().substr(0, documents_dir().size() - strlen("/Documents")));
    }
    char shown[FILE_MAX];
    BLI_strncpy(shown, given.c_str(), sizeof(shown));
    path_label_shorten(shown, sizeof(shown));
    answer = shown;
  }
  else if (step.rfind("outside:", 0) == 0) {
    /* A file under Documents counted as outside the app's folders (a check can't put one there). */
    const std::string path = documents_dir() + "/" + step.substr(8);
    g_dev_outside.insert(path);
    GHOST_iosFileAccessDevOutside(path.c_str()); /* (So its bookmark is kept, as an outside file's.) */
    answer = "counts as outside";
  }
  else if (step.rfind("keep:", 0) == 0 || step.rfind("forget:", 0) == 0) {
    /* As a pick keeps a file (its access, its bookmark), and that taken out again. */
    const bool keep = step[0] == 'k';
    const std::string path = documents_dir() + "/" + step.substr(keep ? 5 : 7);
    if (!keep) {
      GHOST_iosFileAccessForget(path.c_str());
      g_dev_outside.erase(path);
      answer = "forgotten";
    }
    else if (!BLI_exists(path.c_str())) {
      answer = "no such file FAIL";
    }
    else {
      NSURL *url = [NSURL fileURLWithPath:ns(path)];
      GHOST_iosFileAccessKeep((__bridge void *)url);
      answer = GHOST_iosFileAccessKnown(path.c_str()) ? "kept" : "not kept FAIL";
    }
  }
  else if (!alive) {
    answer = "no selector shown FAIL";
  }
  else if (step.rfind("pick:", 0) == 0 && g_pending.kind != Kind::Save) {
    std::vector<std::string> paths;
    const std::string rest = step.substr(5);
    size_t at = 0;
    while (at <= rest.size()) {
      size_t end = rest.find(';', at);
      end = end == std::string::npos ? rest.size() : end;
      if (end > at) {
        paths.push_back(documents_dir() + "/" + rest.substr(at, end - at));
      }
      at = end + 1;
    }
    bool exist = !paths.empty();
    for (const std::string &p : paths) {
      exist = exist && BLI_exists(p.c_str());
    }
    if (!exist) {
      answer = "no such file FAIL";
    }
    else {
      /* As the picker's own answer: the names checked against the operator's endings, then a
       * library's contents or an importer's Import sheet (-=S=- usd U4). */
      window_close();
      /* (Through the door, as the picker's answer comes: #open_show.) */
      const wmOperator *op = g_pending.op;
      enqueue_edit(nullptr, [op, paths](bContext *C) {
        if (g_pending.active && g_pending.op == op) {
          answer_picked(C, paths);
        }
      });
      answer = "picked " + std::to_string(paths.size());
    }
  }
  /* -=S=- (usd, 12-14, issue 30): the choice's buttons, and a picture as the photo picker hands
   * it over ("photo:<path under Documents>": copied in and answered as a pick from Photos is). */
  else if (step == "source:photos" || step == "source:files") {
    void (^press)(void) = step == "source:photos" ? g_source_photos : g_source_files;
    if (!alive || press == nil) {
      answer = "no source choice FAIL";
    }
    else {
      press();
      answer = step.substr(7);
    }
  }
  /* -=S=- (usd, 12-23, the testers' T4) "alert:<button>": the button of the alert on the
   * selector's window pressed as UIKit presses it (the alert goes, then the action's own handler
   * runs, the action holding it), not the bench's copy of a block: the bench's touches don't
   * reach UIKit's alert. */
  else if (step.rfind("alert:", 0) == 0) {
    NSString *title = ns(step.substr(6));
    UIViewController *shown = g_window.rootViewController.presentedViewController;
    UIAlertController *alert = [shown isKindOfClass:UIAlertController.class] ?
                                   (UIAlertController *)shown :
                                   nil;
    UIAlertAction *hit = nil;
    for (UIAlertAction *action in alert.actions) {
      if ([action.title isEqualToString:title]) {
        hit = action;
      }
    }
    void (^handler)(UIAlertAction *) = hit ? [hit valueForKey:@"handler"] : nil;
    if (!alive || alert == nil || hit == nil) {
      answer = alert == nil ? "no alert FAIL" : "no such button FAIL";
    }
    else {
      [alert.presentingViewController dismissViewControllerAnimated:NO
                                                         completion:^{
                                                           if (handler) {
                                                             handler(hit);
                                                           }
                                                         }];
      answer = "pressed";
    }
  }
  else if (step.rfind("photo:", 0) == 0) {
    const std::string source = documents_dir() + "/" + step.substr(6);
    if (!alive || !image_source_wanted()) {
      answer = "no image selector FAIL";
    }
    else if (!BLI_exists(source.c_str())) {
      answer = "no such file FAIL";
    }
    else {
      window_close();
      NSURL *url = [NSURL fileURLWithPath:ns(source)];
      NSString *copy = photo_take_in(url, g_pending.extensions);
      photos_answer(g_pending.op, copy ? @[ copy ] : @[]);
      answer = std::string("photo taken ") + (copy.UTF8String ?: "FAIL");
    }
  }
  /* -=S=- (usd, 12-16): the same through the hand-over itself ("photowait:<path>"): off the main
   * thread, held by "hold:on" as Photos holds a clip it is still preparing, with its wait and
   * its Cancel ("wait:cancel"). */
  else if (step.rfind("photowait:", 0) == 0) {
    const std::string source = documents_dir() + "/" + step.substr(10);
    if (!alive || !image_source_wanted()) {
      answer = "no image selector FAIL";
    }
    else if (!BLI_exists(source.c_str())) {
      answer = "no such file FAIL";
    }
    else {
      window_close();
      NSURL *url = [NSURL fileURLWithPath:ns(source)];
      photos_hand_over(g_pending.op, url.lastPathComponent, 1, g_pending.extensions,
                       ^NSProgress *(NSUInteger, void (^got)(NSURL *url)) {
                         dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
                           while (g_dev_hold.load()) {
                             usleep(50000);
                           }
                           got(url);
                         });
                         return (NSProgress *)nil;
                       });
      answer = "photo handed over";
    }
  }
  else if (step == "cancel") {
    settings_sheet_close();
    g_library = nil;
    window_close();
    finish(C, false, {});
    answer = "cancelled";
  }
  else if (step.rfind("name:", 0) == 0 && g_pending.kind == Kind::Save) {
    g_pending.name = step.substr(5);
    answer = "name set";
  }
  else if (step.rfind("folder:", 0) == 0 && g_pending.kind == Kind::Save) {
    const std::string folder = documents_dir() + (step.size() > 7 ? "/" + step.substr(7) : "");
    if (BLI_is_dir(folder.c_str())) {
      g_pending.folder = folder;
      answer = "folder set";
    }
    else {
      answer = "no such folder FAIL";
    }
  }
  else if (step == "library" && g_pending.kind == Kind::Library) {
    answer = g_library ? std::string([g_library sk_state].UTF8String) : "no library list shown";
  }
  else if (step.rfind("library:pick:", 0) == 0 && g_library) {
    /* "library:pick:<Group>/<name>": as a tap on that row. */
    const std::string rest = step.substr(13);
    const size_t slash = rest.find('/');
    answer = (slash != std::string::npos &&
              [g_library sk_pickGroup:ns(rest.substr(0, slash)) name:ns(rest.substr(slash + 1))]) ?
                 "picked" :
                 "no such row FAIL";
  }
  else if (step.rfind("library:search:", 0) == 0 && g_library) {
    [g_library sk_search:ns(step.substr(15))];
    answer = "searched";
  }
  else if (step == "library:confirm" && g_library) {
    answer = [g_library sk_confirm] ? "confirmed" : "nothing picked FAIL";
  }
  else if (step.rfind("set:", 0) == 0 && (g_pending.kind == Kind::Save || g_pending.kind == Kind::Library ||
                                       g_pending.import_sheet /* -=S=- usd U4 */)) {
    /* "set:<identifier>=<value>": one of the sheet's settings, as a finger sets it. */
    const std::string rest = step.substr(4);
    const size_t eq = rest.find('=');
    answer = eq == std::string::npos ? "set:<identifier>=<value> FAIL" :
                                       settings_sheet_dev_set(rest.substr(0, eq), rest.substr(eq + 1));
  }
  else if (step == "rows" && (g_pending.kind == Kind::Save || g_pending.kind == Kind::Library ||
                                       g_pending.import_sheet /* -=S=- usd U4 */)) {
    /* The Save sheet's rows as shown: its labels and texts, " | " between. */
    answer = settings_sheet_dev_labels();
  }
  else if (step == "save" && (g_pending.kind == Kind::Save || g_pending.kind == Kind::Library ||
                                       g_pending.import_sheet /* -=S=- usd U4 */)) {
    answer = settings_sheet_dev_press(true) ? "save pressed" : "no sheet to press FAIL";
  }
  else if ((step == "overwrite:replace" || step == "overwrite:cancel") &&
           g_pending.kind == Kind::Save)
  {
    void (^press)(void) = step == "overwrite:replace" ? g_overwrite_replace : g_overwrite_cancel;
    if (press) {
      press();
      answer = step == "overwrite:replace" ? "replace pressed" : "cancel pressed";
    }
    else {
      answer = "no overwrite question shown FAIL";
    }
  }
  else {
    answer = "unknown step '" + step + "' FAIL";
  }
  const std::string out_path = documents_dir() + "/run/touch_files.txt";
  if (FILE *out = fopen(out_path.c_str(), "a")) {
    fprintf(out, "[files] %s %s: %s\n", tag.c_str(), step.c_str(), answer.c_str());
    fclose(out);
  }
}

/** \} */

}  // namespace blender::ed::sharit
