/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * -=S=- (usd, 12-15, GitHub issue 39): the wait shown while an importer or an exporter runs.
 *
 * Blender runs an importer on the main thread, with the wait cursor as its only sign, and an
 * iPad without a pointer has no cursor: a big file looked like a frozen app (measured: 15 s of
 * the still workspace for a 258 MB GLB). The wait is a small glass card in a window of its own,
 * the system's spinner and one line ("Importing “name”"), put up BEFORE the operator starts.
 *
 * How it shows while the main thread is blocked: everything is given to the system's render
 * server before the block (`[CATransaction flush]`), and the render server, a process of its
 * own, runs what needs time: the spinner's turning, and the card's appearing. The card is
 * committed fully drawn, with an animation that holds its opacity at 0 for #k_delay seconds and
 * then ends. An operator that ends sooner takes the card away before it ever showed: no flash
 * for a small file, and no guess from a file's size. No timer could do this: none fires while
 * the thread is blocked.
 *
 * What it does not have, because it can't be true: a percentage (the importers report none),
 * Cancel (an importer can't be stopped), a line that changes while it runs.
 *
 * Touches made meanwhile are held by the system and arrive when the operator has ended: the
 * wait's window stays for a few turns more, so they land on it and are dropped.
 */

#import <QuartzCore/QuartzCore.h>
#import <UIKit/UIKit.h>

#include <cstdio>
#include <string>

#include <algorithm>

#include "BKE_context.hh"
#include "BKE_global.hh"
#include "BKE_lib_id.hh"
#include "BKE_report.hh"

#include "DNA_scene_types.h"

#include "RE_engine.h"

#include "DNA_windowmanager_types.h"

#include "ED_sharit_frame.hh"

#include "WM_api.hh"

#include "sharit_internal.hh"

#import "SKGlass.h"

namespace blender::ed::sharit {

namespace {

/** The card shows this long after the wait began (the file wait's rule, `sharit_files.mm`). */
const CFTimeInterval k_delay = 0.6;

enum class Phase {
  None,
  /** The card is committed; the operator has not started (its event waits in Blender's queue). */
  Armed,
  /** The operator runs, or ran: the next main-loop turn is after it. */
  Running,
  /** The operator ended; the window stays for the held touches. */
  Ending,
  /** -=S=- (usd, 12-16) A render on the GPU runs (#render_wait_begin): up until Blender's render
   * job has ended, however it ended. */
  Render,
};

Phase g_phase = Phase::None;
UIWindow *g_window = nil;
/** The waited operator's name: the name is kept, never the operator (it is freed when it ends). */
std::string g_op_idname;
NSString *g_done_say = nil;
CFTimeInterval g_began = 0.0, g_ended = 0.0;
int g_ticks = 0;
int g_last_report = 0;
/* The render waited for (#Phase::Render): its scene by name, never by pointer; an animation's
 * frames; the card's line, to set it between frames. */
std::string g_render_scene;
bool g_render_animation = false;
int g_render_start = 1, g_render_end = 1, g_render_step = 1;
UILabel *g_label = nil;
/* The render's job ended with an error in its own reports (#render_wait_ended). */
bool g_render_failed = false;
/* -=S=- (usd, 12-21): the render's job has ended (#render_wait_ended), and how many turns of the
 * main loop have seen the render over without it. Blender's render thread clears `G.is_rendering`
 * at the end of an animation before its job ends on the main thread (where the failure is
 * known): a wait taken down at the first of the two took a failed render as finished. */
bool g_render_job_over = false;
int g_render_over_ticks = 0;
/* What the bench reads. */
int g_begun = 0, g_shown = 0;
std::string g_last_line;
double g_last_lasted = 0.0;
bool g_last_failed = false;

int last_report_uid(bContext *C)
{
  ReportList *reports = C ? CTX_wm_reports(C) : nullptr;
  Report *last = reports ? BKE_reports_last_displayable(reports) : nullptr;
  return last ? last->session_uid : 0;
}

bool last_report_is_error(bContext *C)
{
  ReportList *reports = C ? CTX_wm_reports(C) : nullptr;
  Report *last = reports ? BKE_reports_last_displayable(reports) : nullptr;
  return last != nullptr && last->type >= RPT_ERROR;
}

/** "Rendering frame 3 of 10": the frame Blender's render is at (it moves the scene's frame as
 * it goes), the first one before it began. */
std::string render_line(bContext *C)
{
  int frame = g_render_start;
  if (C != nullptr) {
    const Scene *scene = reinterpret_cast<const Scene *>(
        BKE_libblock_find_name(CTX_data_main(C), ID_SCE, g_render_scene.c_str()));
    if (scene != nullptr) {
      frame = scene->r.cfra;
    }
  }
  const int total = (g_render_end - g_render_start) / g_render_step + 1;
  const int at = std::clamp((frame - g_render_start) / g_render_step + 1, 1, total);
  return "Rendering frame " + std::to_string(at) + " of " + std::to_string(total);
}

void window_remove()
{
  g_window.hidden = YES;
  g_window = nil;
  g_label = nil;
  g_phase = Phase::None;
  g_op_idname.clear();
  g_done_say = nil;
}

void card_commit(NSString *line)
{
  UIWindowScene *scene = blender_window().windowScene;
  if (scene == nil) {
    return;
  }
  UIWindow *window = [[UIWindow alloc] initWithWindowScene:scene];
  window.frame = scene.coordinateSpace.bounds;
  window.backgroundColor = UIColor.clearColor;
  CGFloat level = UIWindowLevelAlert;
  for (UIWindow *w in scene.windows) {
    if (!w.hidden && w.userInteractionEnabled) { /* (Not Show Input's.) */
      level = MAX(level, w.windowLevel + 1.0);
    }
  }
  window.windowLevel = level;
  /* (Never the key window: the keyboard's focus stays where it was. Its root view takes every
   * touch and does nothing with it.) */
  UIViewController *root = [[UIViewController alloc] init];
  root.view.backgroundColor = UIColor.clearColor;
  root.view.accessibilityViewIsModal = YES;
  window.rootViewController = root;

  SKGlassView *card = [[SKGlassView alloc] initWithStyle:SKGlassStyleOverlay
                                                   shape:SKGlassShapeSection];
  card.translatesAutoresizingMaskIntoConstraints = NO;
  card.accessibilityIdentifier = @"SHARiTWorkWait";
  UIActivityIndicatorView *spinner = [[UIActivityIndicatorView alloc]
      initWithActivityIndicatorStyle:UIActivityIndicatorViewStyleMedium];
  spinner.translatesAutoresizingMaskIntoConstraints = NO;
  spinner.hidesWhenStopped = NO;
  [spinner startAnimating];
  UILabel *label = [[UILabel alloc] init];
  label.translatesAutoresizingMaskIntoConstraints = NO;
  label.text = line;
  label.font = [UIFont preferredFontForTextStyle:UIFontTextStyleBody];
  label.adjustsFontForContentSizeCategory = YES;
  label.textColor = UIColor.labelColor;
  label.numberOfLines = 1;
  label.lineBreakMode = NSLineBreakByTruncatingMiddle;
  label.accessibilityIdentifier = @"SHARiTWorkWaitLine";
  [label setContentCompressionResistancePriority:UILayoutPriorityDefaultLow
                                         forAxis:UILayoutConstraintAxisHorizontal];
  [card.contentView addSubview:spinner];
  [card.contentView addSubview:label];
  [root.view addSubview:card];
  UIView *content = card.contentView;
  [NSLayoutConstraint activateConstraints:@[
    [card.centerXAnchor constraintEqualToAnchor:root.view.centerXAnchor],
    [card.centerYAnchor constraintEqualToAnchor:root.view.centerYAnchor],
    [card.widthAnchor constraintLessThanOrEqualToConstant:420.0],
    [card.widthAnchor constraintLessThanOrEqualToAnchor:root.view.widthAnchor constant:-48.0],
    [card.heightAnchor constraintGreaterThanOrEqualToConstant:56.0],
    [spinner.leadingAnchor constraintEqualToAnchor:content.leadingAnchor constant:20.0],
    [spinner.centerYAnchor constraintEqualToAnchor:content.centerYAnchor],
    [label.leadingAnchor constraintEqualToAnchor:spinner.trailingAnchor constant:12.0],
    [label.trailingAnchor constraintEqualToAnchor:content.trailingAnchor constant:-20.0],
    [label.topAnchor constraintEqualToAnchor:content.topAnchor constant:16.0],
    [label.bottomAnchor constraintEqualToAnchor:content.bottomAnchor constant:-16.0],
  ]];
  window.hidden = NO;
  [window layoutIfNeeded];

  /* Hidden for #k_delay seconds, then there: the render server runs it, the app need not. */
  CABasicAnimation *hold = [CABasicAnimation animationWithKeyPath:@"opacity"];
  hold.fromValue = @0.0;
  hold.toValue = @0.0;
  hold.duration = k_delay;
  hold.removedOnCompletion = YES;
  [card.layer addAnimation:hold forKey:@"sharit.wait.hold"];
  /* Given to the render server now: what is only queued when the thread blocks never shows. */
  [CATransaction flush];
  g_window = window;
  g_label = label;
}

void begin(bContext *C, const wmOperator *op, const std::string &line, const std::string &done)
{
  if (g_phase != Phase::None) {
    window_remove();
  }
  NSString *text = [NSString stringWithUTF8String:line.c_str()] ?: @"";
  g_done_say = [NSString stringWithUTF8String:done.c_str()];
  g_op_idname = op ? op->idname : "";
  g_phase = op ? Phase::Armed : Phase::Running;
  g_ticks = 0;
  g_began = CACurrentMediaTime();
  g_last_report = last_report_uid(C);
  g_begun++;
  g_last_line = line;
  g_last_failed = false;
  g_render_failed = false;
  if (UIAccessibilityIsVoiceOverRunning()) {
    UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, text);
  }
  card_commit(text);
  trace("work wait: \"%s\" (%s)", line.c_str(), op ? "armed" : "running");
}

}  // namespace

/* -=S=- (usd, 12-16): see `ED_sharit_frame.hh`. */
void render_wait_begin(bContext *C,
                       const Scene *scene,
                       const bool animation,
                       const int frame_start,
                       const int frame_end)
{
  const RenderEngineType *type = scene ? RE_engines_find(scene->r.engine) : nullptr;
  if (type == nullptr || (type->flag & RE_USE_GPU_CONTEXT) == 0 || blender_window() == nil) {
    return;
  }
  g_render_scene = scene->id.name + 2;
  g_render_animation = animation;
  g_render_start = frame_start;
  g_render_end = std::max(frame_start, frame_end);
  g_render_step = std::max(1, int(scene->r.frame_step));
  g_render_job_over = false;
  g_render_over_ticks = 0;
  begin(C, nullptr, animation ? render_line(nullptr) : "Rendering", "Render finished");
  g_phase = Phase::Render;
  /* (An animation's wait lets touches through: the running job's own stop button stops the
   * render between frames, and the card must not take that away. A still can't be stopped: its
   * touches are dropped, as an importer's.) */
  g_window.userInteractionEnabled = !animation;
}

void work_wait_begin(bContext *C,
                     const wmOperator *op,
                     const std::string &line,
                     const std::string &done)
{
  begin(C, op, line, done);
}

void work_wait_begin_now(bContext *C, const char *line, const char *done)
{
  begin(C, nullptr, line ? line : "", done ? done : "");
}

void work_wait_operator_taken(const wmOperator *op)
{
  if (g_phase == Phase::Armed && op && g_op_idname == op->idname) {
    g_phase = Phase::Running;
  }
}

void work_wait_tick(bContext *C)
{
  if (g_phase == Phase::None) {
    return;
  }
  g_ticks++;
  if (g_phase == Phase::Armed) {
    /* (The operator's event is handled within a turn or two; one that never is, the operator
     * freed meanwhile, must not leave the wait up.) */
    if (g_ticks > 120) {
      trace("work wait: the operator never ran, taken down");
      window_remove();
    }
    return;
  }
  if (g_phase == Phase::Render) {
    /* (Set where the render starts, cleared where its job ends: finished, stopped or failed,
     * `render_endjob`. A turn of the main loop comes only between an animation's frames and
     * after the render.) */
    /* -=S=- (usd, 12-21): over when its job has ended, not when `G.is_rendering` first reads
     * false (#g_render_job_over); a job whose end never comes is let go after about 5 s. */
    const bool over = !G.is_rendering && (g_render_job_over || ++g_render_over_ticks > 300);
    if (!over) {
      if (G.is_rendering && g_render_animation) {
        const std::string line = render_line(C);
        if (line != g_last_line) {
          g_last_line = line;
          g_label.text = [NSString stringWithUTF8String:line.c_str()];
          [g_window layoutIfNeeded];
          /* (Given to the render server now: the next frame holds this thread again.) */
          [CATransaction flush];
        }
      }
      return;
    }
    g_phase = Phase::Running;
  }
  if (g_phase == Phase::Running) {
    g_ended = CACurrentMediaTime();
    g_last_lasted = g_ended - g_began;
    g_last_failed = g_render_failed ||
                    (last_report_uid(C) != g_last_report && last_report_is_error(C));
    if (g_last_lasted >= k_delay) {
      g_shown++;
    }
    trace("work wait: ended after %.2f s%s%s", g_last_lasted,
          g_last_lasted >= k_delay ? ", was shown" : ", never shown",
          g_last_failed ? ", with an error" : "");
    /* The card goes now; the window stays for the touches held meanwhile. */
    for (UIView *view in g_window.rootViewController.view.subviews) {
      [view removeFromSuperview];
    }
    if (!g_last_failed && g_done_say.length && UIAccessibilityIsVoiceOverRunning()) {
      UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, g_done_say);
    }
    g_phase = Phase::Ending;
    g_ticks = 0;
    return;
  }
  if (g_ticks >= 3 && CACurrentMediaTime() - g_ended >= 0.15) {
    window_remove();
  }
}

void render_wait_ended(const ReportList *reports)
{
  if (g_phase != Phase::Render) {
    return;
  }
  const Report *last = reports ? BKE_reports_last_displayable(const_cast<ReportList *>(reports)) :
                                 nullptr;
  g_render_failed = last != nullptr && last->type >= RPT_ERROR;
  g_render_job_over = true;
}

std::string work_wait_read()
{
  char text[512];
  snprintf(text, sizeof(text), "work wait: %s; begun %d; shown %d; last '%s' lasted %.2f s%s",
           g_phase == Phase::None ? "none" :
           g_phase == Phase::Armed ? "armed" :
           g_phase == Phase::Running ? "running" :
           g_phase == Phase::Render ? "render" : "ending",
           g_begun, g_shown, g_last_line.c_str(), g_last_lasted,
           g_last_failed ? ", failed" : "");
  return text;
}

}  // namespace blender::ed::sharit
