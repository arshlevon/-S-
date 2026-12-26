/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * -=S=- (usd, 12-22, the master's rule 19): in Touch, a File Browser editor (Files, not Assets;
 * not a file selector, which the system's picker answers, `sharit_files.mm`) is iPadOS's own
 * browser: Apple's `UIDocumentBrowserViewController` over the editor's main region, through the
 * canvas host (`sharit_editor_canvas.hh`), in place of Blender's file list. The user (12-22):
 * "can we just use the default iPad OS browser instead of a custom one? It starts in a weird place
 * and none of the things like my iCloud or my Google Drive show up".
 *
 * - It is the Files app's own view, drawn by iPadOS in its own process: its side list (Recents,
 *   Shared, Favorites, Locations with iCloud Drive, On My iPad and every provider, Tags) where it
 *   is wide enough, its compact form where it is not; it starts where iPadOS starts it.
 * - The app sets its accent (`SKTheme.accent` in place of Apple's blue) and it follows the app's
 *   dark or light; iPadOS draws everything else (its background, rows, side list).
 * - A file chosen there goes the way a file iPadOS hands the app goes: its access taken, then
 *   `handleOpenDocumentRequest` (`GHOST_iosOpenDocument`), so `wm_sharit_open_document.cc` and
 *   Blender's own open decide: a .blend opens, an add-on asks then installs, a format an importer
 *   reads is imported, anything else is refused by name. The browser stays for the next choice.
 * - A file dragged out of it onto the app's window lands through the window's drop
 *   (`GHOST_DropIOS.mm`), the same way.
 */

#import <QuartzCore/QuartzCore.h>
#import <UIKit/UIKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>

#include <memory>
#include <string>

#include "BKE_context.hh"

#include "DNA_screen_types.h"
#include "DNA_space_types.h"
#include "DNA_userdef_types.h"

#include "ED_sharit_file_browser.hh"
#include "ED_sharit_frame.hh" /* frame_active. */

#include "../sharit_editor_canvas.hh"
#include "../sharit_internal.hh" /* trace, documents_dir. */

#import "SKTheme.h"

/* `GHOST_DropIOS.mm`: a document handed to the app, as the Files app or a drop hands one. */
extern "C" void GHOST_iosOpenDocument(void *nsurl);

namespace {
/** What the bench reads (`sharit_files.mm`'s "browser:" steps). */
int g_shown = 0;
int g_picks = 0;

std::string g_last;

/** -=S=- (usd, 12-22): the iPad's proof of where the browser is, readable after a run on the
 * device in the Files app (On My iPad, the app's folder): one line each time the browser's view
 * moves to a window or a parent, or changes size. `trace()` writes nowhere on the iPad (its
 * `Documents/run` exists only on the bench). Started again when it passes 32 KB. */
void system_log(UIView *view, UIViewController *browser, const char *why)
{
  NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES)
                       .firstObject;
  if (docs == nil) {
    return;
  }
  const std::string path = std::string(docs.UTF8String) + "/sharit_system_browser.log";
  FILE *file = fopen(path.c_str(), "a");
  if (file == nullptr) {
    return;
  }
  if (ftell(file) > 32 * 1024) {
    fclose(file);
    file = fopen(path.c_str(), "w");
    if (file == nullptr) {
      return;
    }
  }
  const CGRect f = view.frame;
  const CGRect bf = browser.view.frame;
  const CGRect in_window = view.window ? [view convertRect:view.bounds toView:nil] : CGRectZero;
  NSUInteger above = 0;
  if (view.superview != nil) {
    NSArray *siblings = view.superview.subviews;
    const NSUInteger at = [siblings indexOfObject:view];
    above = at == NSNotFound ? 0 : siblings.count - 1 - at;
  }
  NSDateFormatter *clock = [[NSDateFormatter alloc] init];
  clock.dateFormat = @"yyyy-MM-dd HH:mm:ss";
  fprintf(file,
          "%s %s: view %.0f,%.0f %.0f x %.0f (in window %.0f,%.0f %.0f x %.0f); browser view "
          "%.0f x %.0f; window %s; superview %s; parent %s; hidden %s; alpha %.2f; views above "
          "it %lu\n",
          [clock stringFromDate:[NSDate date]].UTF8String, why, f.origin.x, f.origin.y,
          f.size.width, f.size.height, in_window.origin.x, in_window.origin.y,
          in_window.size.width, in_window.size.height, bf.size.width, bf.size.height,
          view.window ? NSStringFromClass([view.window class]).UTF8String : "none",
          view.superview ? NSStringFromClass([view.superview class]).UTF8String : "none",
          browser.parentViewController ?
              NSStringFromClass([browser.parentViewController class]).UTF8String :
              "none",
          (view.hidden || browser.view.hidden) ? "yes" : "no", view.alpha, (unsigned long)above);
  fclose(file);
}
}  // namespace

@interface SHSystemFilesDelegate : NSObject <UIDocumentBrowserViewControllerDelegate>
@end

@implementation SHSystemFilesDelegate
- (void)documentBrowser:(UIDocumentBrowserViewController *)controller
    didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls
{
  for (NSURL *url in urls) {
    g_picks++;
    g_last = url.lastPathComponent.UTF8String ?: "";
    blender::ed::sharit::trace("files: the system browser chose \"%s\"", g_last.c_str());
    GHOST_iosOpenDocument((__bridge void *)url);
  }
}
@end

/** The region's overlay view: holds the browser, a child of the overlay window's root. */
@interface SHSystemFilesView : UIView
@property(nonatomic, strong) UIDocumentBrowserViewController *browser;
@property(nonatomic, strong) SHSystemFilesDelegate *delegateObject;
@end

@implementation SHSystemFilesView
- (instancetype)initWithFrame:(CGRect)frame
{
  self = [super initWithFrame:frame];
  if (self) {
    self.accessibilityIdentifier = @"SHARiTSystemFiles";
    UIDocumentBrowserViewController *browser = [[UIDocumentBrowserViewController alloc]
        initForOpeningContentTypes:@[ UTTypeItem ]];
    browser.allowsDocumentCreation = NO;
    browser.allowsPickingMultipleItems = NO;
    _delegateObject = [[SHSystemFilesDelegate alloc] init];
    browser.delegate = _delegateObject;
    /* (Its accent is its window's: iPadOS's browser ignores a tint on its own view or its
     * parent's, the Simulator, 12-22. `sharit_panels.mm`'s overlay window carries it.) */
    _browser = browser;
    g_shown++;
  }
  return self;
}

/* -=S=- (usd, 12-22): the host attaches an overlay view a turn after it is handed over
 * (`canvas::overlay_view_add`), and nothing sizes it there: it takes its parent's whole size
 * here, and follows it (a drawer dragged taller or shorter). It was 0 x 0, black on the iPad. */
- (void)didMoveToSuperview
{
  [super didMoveToSuperview];
  if (self.superview != nil) {
    self.frame = self.superview.bounds;
    self.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
  }
  system_log(self, self.browser, self.superview ? "attached" : "detached");
}

- (void)didMoveToWindow
{
  [super didMoveToWindow];
  UIViewController *parent = self.window.rootViewController;
  if (parent != nil && self.browser.parentViewController == nil) {
    [parent addChildViewController:self.browser];
    self.browser.view.frame = self.bounds;
    self.browser.view.autoresizingMask = UIViewAutoresizingFlexibleWidth |
                                         UIViewAutoresizingFlexibleHeight;
    [self addSubview:self.browser.view];
    [self.browser didMoveToParentViewController:parent];
    system_log(self, self.browser, "in the window");
  }
  else if (self.window == nil && self.browser.parentViewController != nil) {
    [self.browser willMoveToParentViewController:nil];
    [self.browser.view removeFromSuperview];
    [self.browser removeFromParentViewController];
  }
}

- (void)layoutSubviews
{
  [super layoutSubviews];
  const bool resized = !CGSizeEqualToSize(self.browser.view.frame.size, self.bounds.size);
  self.browser.view.frame = self.bounds;
  /* At most one line each half second while the drawer is dragged. */
  static CFTimeInterval last = 0.0;
  if (resized && CACurrentMediaTime() - last > 0.5) {
    last = CACurrentMediaTime();
    system_log(self, self.browser, "sized");
  }
}
@end

namespace blender::ed::sharit {

namespace {

/** The views shown now (weak: a host's view goes with its host). */
NSHashTable<SHSystemFilesView *> *shown_views()
{
  static NSHashTable *views = [NSHashTable weakObjectsHashTable];
  return views;
}

struct SystemShared {
  SHSystemFilesView *view = nil;
};

class SystemFilesDrawer final : public canvas::ContentDrawer {
 public:
  std::shared_ptr<SystemShared> shared = std::make_shared<SystemShared>();

  ~SystemFilesDrawer() override
  {
    UIView *view = shared->view;
    if (view != nil) {
      dispatch_async(dispatch_get_main_queue(), ^{
        [view removeFromSuperview];
      });
    }
  }

  void draw(const bContext & /*C*/, const ARegion &region, const canvas::DrawInfo & /*info*/) override
  {
    if (shared->view != nil) {
      return;
    }
    std::shared_ptr<SystemShared> keep = shared;
    ARegion *key = const_cast<ARegion *>(&region);
    dispatch_async(dispatch_get_main_queue(), ^{
      if (keep->view != nil) {
        return;
      }
      SHSystemFilesView *view = [[SHSystemFilesView alloc] initWithFrame:CGRectZero];
      keep->view = view;
      [shown_views() addObject:view];
      /* Attached on the host's next turn; it sizes itself then (`didMoveToSuperview`). */
      canvas::overlay_view_add(*key, (__bridge void *)view);
      trace("files: the system browser shown in the File Browser");
    });
  }
};

std::unique_ptr<canvas::CanvasClient> make_system_client(ScrArea & /*area*/, ARegion & /*region*/)
{
  auto client = std::make_unique<canvas::CanvasClient>();
  client->accessibility_name = "Files";
  client->drawer = std::make_unique<SystemFilesDrawer>();
  return client;
}

/** The bench's "browser:" steps: "read"; "pick:<path under Documents>" (as the browser's own
 * answer: the delegate is called with that file). "off" / "on" are `sharit_files.mm`'s. */
std::string system_dev(const std::string &step)
{
  SHSystemFilesView *view = shown_views().allObjects.firstObject;
  if (step == "read") {
    if (view == nil || view.window == nil) {
      return "none";
    }
    UIDocumentBrowserViewController *browser = view.browser;
    const UIUserInterfaceStyle style = browser.traitCollection.userInterfaceStyle;
    NSUInteger above = 0;
    if (view.superview != nil) {
      NSArray *siblings = view.superview.subviews;
      const NSUInteger at = [siblings indexOfObject:view];
      above = at == NSNotFound ? 0 : siblings.count - 1 - at;
    }
    char text[640];
    snprintf(text, sizeof(text),
             "system browser shown (%d made); files mode; %s; accent %s; window tint %s; %s; "
             "size %.0f x %.0f; "
             "browser view %.0f x %.0f; %s; views above it %lu; picks %d; last '%s'",
             g_shown, browser.parentViewController ? "a child of the window" : "not a child",
             [browser.view.tintColor isEqual:SKTheme.accent] ? "ours" : "Apple's",
             view.window.tintColor == nil                       ? "none" :
             [view.window.tintColor isEqual:SKTheme.accent]     ? "ours" :
                                                                  "another",
             style == UIUserInterfaceStyleDark ? "dark" :
             style == UIUserInterfaceStyleLight ? "light" : "unspecified",
             view.bounds.size.width, view.bounds.size.height, browser.view.frame.size.width,
             browser.view.frame.size.height, (view.hidden || browser.view.hidden) ? "hidden" : "shown",
             (unsigned long)above, g_picks, g_last.c_str());
    return text;
  }
  if (step.rfind("pick:", 0) == 0) {
    if (view == nil) {
      return "no system browser FAIL";
    }
    NSString *path = [NSString stringWithUTF8String:(documents_dir() + "/" + step.substr(5)).c_str()];
    if (![NSFileManager.defaultManager fileExistsAtPath:path]) {
      return "no such file FAIL";
    }
    [view.delegateObject documentBrowser:view.browser
                  didPickDocumentsAtURLs:@[ [NSURL fileURLWithPath:path] ]];
    return "picked 1";
  }
  return "unknown browser step FAIL";
}

}  // namespace

bool file_region_system(const bContext *C, const ARegion *region)
{
  static const bool registered = (files_system_dev_set(system_dev), true);
  (void)registered;
  if (files_system_bench_off() || C == nullptr || region == nullptr || region->regiontype != RGN_TYPE_WINDOW ||
      U.interface_style.style != USER_INTERFACE_STYLE_TOUCH || !frame_active())
  {
    return false;
  }
  const SpaceFile *sfile = CTX_wm_space_file(C);
  return sfile != nullptr && sfile->browse_mode == FILE_BROWSE_MODE_FILES && sfile->op == nullptr;
}

bool file_region_system_draw(const bContext *C, ARegion *region, const bool native)
{
  /* -=S=- (usd, 12-22): the frame hides the File Browser's other regions and its header groups
   * while the system browser is over it (editors' `frame_region_system_view_set`). */
  frame_region_system_view_set(region, native);
  return canvas::region_draw(*C, *region, native, make_system_client);
}

void file_region_system_view_end(const ARegion *region)
{
  /* (Not while the bench turned the browser off: the frame's own tests set a system view then.) */
  if (!files_system_bench_off()) {
    frame_region_system_view_set(region, false);
  }
}

}  // namespace blender::ed::sharit
