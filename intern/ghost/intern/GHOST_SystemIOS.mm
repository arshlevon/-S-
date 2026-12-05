/* SPDX-FileCopyrightText: 2025 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

#include "GHOST_SystemIOS.hh"

#include "MEM_guardedalloc.h"

#include "GHOST_ContextIOS.hh"
#include "GHOST_WindowIOS.hh"

#include "GHOST_Debug.hh"
#include "GHOST_EventButton.hh"
#include "GHOST_EventCursor.hh"
#include "GHOST_EventDragnDrop.hh"
#include "GHOST_EventString.hh"
#include "GHOST_Switch2ControllerIOS.hh"
#include "GHOST_WindowManager.hh"

#ifdef WITH_INPUT_NDOF
#  include "GHOST_NDOFManagerCocoa.hh"
#endif

#import <MetalKit/MTKView.h>
#import <GameController/GameController.h>
#import <UIKit/UIKit.h>

#include <sys/sysctl.h>
#include <sys/time.h>

#include <atomic>
#include <algorithm>
#include <vector>
#include <mutex>
#include <condition_variable>
#include <chrono>
#include <dlfcn.h>
#include <mach/mach.h>
#include <thread>

/**
 * Development: appends a scene event (an iPad window going away, the app going to the
 * background) with the calling stack to `Documents/scene_events.log`.
 */
/**
 * Classic touch decisions, one line each, to `Documents/touch.log` (kept under 256 KB), so a hand
 * test can be read back: what a hold or a drag picked (an edge, an editor, a menu).
 */
extern "C" void GHOST_iosTouchLog(const char *what)
{
  @autoreleasepool {
    NSString *docs = [NSSearchPathForDirectoriesInDomains(
        NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
    NSString *path = [docs stringByAppendingPathComponent:@"touch.log"];
    NSDictionary *attrs = [[NSFileManager defaultManager] attributesOfItemAtPath:path error:nil];
    const char *mode = (attrs && attrs.fileSize > 256 * 1024) ? "w" : "a";
    if (FILE *f = fopen(path.fileSystemRepresentation, mode)) {
      fprintf(f, "%.3f %s\n", CACurrentMediaTime(), what);
      fclose(f);
    }
  }
}

extern "C" void GHOST_iosSceneLog(const char *what)
{
  @autoreleasepool {
    NSString *docs = [NSSearchPathForDirectoriesInDomains(
        NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
    NSString *path = [docs stringByAppendingPathComponent:@"scene_events.log"];
    if (FILE *f = fopen(path.fileSystemRepresentation, "a")) {
      fprintf(f, "%.3f %s\n", CACurrentMediaTime(), what);
      NSArray<NSString *> *stack = [NSThread callStackSymbols];
      for (NSUInteger i = 1; i < MIN(stack.count, NSUInteger(24)); i++) {
        fprintf(f, "    %s\n", stack[i].UTF8String);
      }
      fclose(f);
    }
  }
}

/** When the view last ran a frame (#drawInMTKView), for the hang watchdog. */
static std::atomic<double> g_last_draw_time{0.0};

// #define IOS_SYSTEM_LOGGING
#if defined(IOS_SYSTEM_LOGGING)
#  define IOS_SYSTEM_LOG(...) NSLog(__VA_ARGS__)
#else
#  define IOS_SYSTEM_LOG(...)
#endif

int argc = 0;
const char **argv = nullptr;

namespace blender {
struct bContext;
static bContext *C = nullptr;

/* Implemented in wm.cc. */
void WM_main_loop_body(bContext *C);
/* Implemented in `wm_ios_native_ui.cc`. */
void WM_ios_app_entered_background(bContext *C);
void WM_ios_app_memory_warning(bContext *C);
int64_t WM_ios_undo_memory(bContext *C);
}  // namespace blender

int main_ios_callback(int argc, const char **argv);

@interface IOSAppDelegate : UIResponder <UIApplicationDelegate>

@property(strong, nonatomic) UIWindow *window;

@end

/* The single window scene Blender runs in. Apps built against the iOS 27 SDK must adopt the
 * UIScene life-cycle, so every UIWindow has to be attached to a scene before it can be shown. */
static UIWindowScene *ghost_ios_window_scene = nil;
GHOST_WindowIOS *GHOST_iosTakeSceneWindow(NSSet<NSUserActivity *> *activities);

UIWindowScene *GHOST_iosGetWindowScene()
{
  return ghost_ios_window_scene;
}

@implementation IOSAppDelegate

- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary *)launchOptions
{
  /* Blender is started from #IOSSceneDelegate once its window scene is connected. */
  return YES;
}

- (BOOL)application:(UIApplication *)application
            openURL:(NSURL *)url
            options:(NSDictionary<UIApplicationOpenURLOptionsKey, id> *)options
{
  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());

  system->handleOpenDocumentRequest(url.path);

  return YES;
}

@end

@interface IOSSceneDelegate : UIResponder <UIWindowSceneDelegate>

@property(strong, nonatomic) UIWindow *window;

@end

@implementation IOSSceneDelegate

- (void)scene:(UIScene *)scene
    willConnectToSession:(UISceneSession *)session
                 options:(UISceneConnectionOptions *)connectionOptions
{
  if (![scene isKindOfClass:[UIWindowScene class]]) {
    return;
  }
  /* A scene for a Blender window after the first (Preferences, a file browser, a new main
   * window), or an extra one iOS restored from an earlier run, which no Blender window wants.
   * The first scene to connect is the main one, whichever it was last time: at launch iOS may
   * bring back a Preferences window first. */
  if (ghost_ios_window_scene != nil) {
    GHOST_WindowIOS *window = GHOST_iosTakeSceneWindow(connectionOptions.userActivities);
    if (window == nullptr) {
      GHOST_iosSceneLog("unwanted scene connected: destroying its session");
      [[UIApplication sharedApplication] requestSceneSessionDestruction:session
                                                                options:nil
                                                           errorHandler:nil];
      return;
    }
    session.userInfo = @{@"sharit_window" : @YES};
    window->attachToWindowScene((UIWindowScene *)scene);
    return;
  }
  ghost_ios_window_scene = [(UIWindowScene *)scene retain];
  session.userInfo = nil;

  main_ios_callback(argc, argv);

  /* Documents opened while the app was not running arrive with the connection options. */
  [self ghostOpenURLContexts:connectionOptions.URLContexts];
}

- (void)sceneDidBecomeActive:(UIScene *)scene
{
  GHOST_iosSceneLog(scene == ghost_ios_window_scene ? "main scene became active" :
                                                      "other scene became active");
}

- (void)sceneWillEnterForeground:(UIScene *)scene
{
  GHOST_iosSceneLog(scene == ghost_ios_window_scene ? "main scene will enter foreground" :
                                                      "other scene will enter foreground");
}

- (void)sceneWillResignActive:(UIScene *)scene
{
  GHOST_iosSceneLog(scene == ghost_ios_window_scene ? "main scene will resign active" :
                                                      "other scene will resign active");
}

- (void)sceneDidEnterBackground:(UIScene *)scene
{
  GHOST_iosSceneLog(scene == ghost_ios_window_scene ? "main scene entered background" :
                                                      "other scene entered background");
}

- (void)sceneDidDisconnect:(UIScene *)scene
{
  GHOST_iosSceneLog(scene == ghost_ios_window_scene ? "main scene disconnected" :
                                                      "other scene disconnected");
  /* An iPad window closed from iPadOS: Blender closes its window too. */
  if (scene == ghost_ios_window_scene) {
    return;
  }
  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());
  if (system == nullptr) {
    return;
  }
  for (GHOST_IWindow *iwindow : system->getWindowManager()->getWindows()) {
    GHOST_WindowIOS *window = static_cast<GHOST_WindowIOS *>(iwindow);
    if (window->window_scene_ == scene) {
      [window->window_scene_ release];
      window->window_scene_ = nil;
      system->pushEvent(std::make_unique<GHOST_Event>(
          system->getMilliSeconds(), GHOST_kEventWindowClose, window));
    }
  }
}

- (void)scene:(UIScene *)scene openURLContexts:(NSSet<UIOpenURLContext *> *)URLContexts
{
  [self ghostOpenURLContexts:URLContexts];
}

- (void)ghostOpenURLContexts:(NSSet<UIOpenURLContext *> *)URLContexts
{
  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());
  if (system == nullptr) {
    return;
  }
  for (UIOpenURLContext *context in URLContexts) {
    system->handleOpenDocumentRequest(context.URL.path);
  }
}

@end


/* -------------------------------------------------------------------- */
/** \name Frame Pacing and Performance Log
 *
 * The screen's refresh (MTKView, up to 120 Hz) runs Blender's main loop once a frame. While
 * nothing happens the loop drops to 30 Hz, and any input brings it back at once. Every few
 * seconds the frame timings go to `Documents/perf.log`.
 *
 * A/B: the newest `Documents/perf_mode*` holding "legacy" brings back the desktop behavior (Blender's 5 ms
 * idle sleep, the full rate always, one Pencil sample per frame), read every two seconds, so
 * both can be measured on one build.
 * \{ */

#  include <algorithm>
#  include <mach/mach_time.h>
#  include <sys/resource.h>
#  include <vector>

struct GHOST_IOSPerf {
  bool legacy = false;
  double next_mode_check = 0.0;
  double last_start = 0.0;
  double window_start = 0.0;
  double last_activity = 0.0;
  double cpu_at_window = 0.0;
  std::vector<float> periods, bodies;
  int idle_frames = 0, draws = 0;
  bool launch_logged = false;
  bool throttled = false;
  MTKView *view = nil;
};
static GHOST_IOSPerf g_perf;
/** Pencil stroke samples Blender received (cursor moves while the Pencil drags). */
static int g_perf_pencil_moves = 0;

/**
 * The main loop's turns and wakes (F7 steps 1 and 2, `notes/editors-F7-driver-design-1204.md`).
 *
 * A turn is one #WM_main_loop_body, run by #ghost_ios_loop_turn only. A wake is anything that
 * asks for turns at the full rate at once: every event pushed to GHOST (#GHOST_iosLoopWakeEvent,
 * from `GHOST_System::pushEvent`) and #GHOST_iosPerfWake's callers. perf.log's "loop:" line says
 * how many turns each caller ran, the wakes by kind, and how long a pushed event waited for the
 * turn that took it.
 *
 * `Documents/loop_old_<n>` "on" brings back the rules before (a pushed event wakes nothing; a
 * second window runs a turn when none ran for 30 ms), so both are measured on one build.
 */
enum {
  LOOP_KIND_POINTER = 0, /* Touches, the Pencil, buttons, cursor, wheel, trackpad. */
  LOOP_KIND_KEY,         /* Keys and text. */
  LOOP_KIND_WINDOW,      /* Size, update, activation, close, quit, files. */
  LOOP_KIND_OTHER,       /* Any other pushed event. */
  LOOP_KIND_CALL,        /* #GHOST_iosPerfWake (touch handlers, native controls, the door). */
  LOOP_KIND_COUNT,
};
enum {
  LOOP_TURN_MAIN = 0,    /* The main window's frame, its scene in front. */
  LOOP_TURN_MAIN_HIDDEN, /* The main window's frame, its scene not in front (the Mac bench's
                          * own frames when the window is out of sight). */
  LOOP_TURN_WINDOW,      /* A second iPad window's frame, the main window's frames stopped. */
  LOOP_TURN_COUNT,
};
struct GHOST_IOSLoop {
  int turns[LOOP_TURN_COUNT] = {};
  int wakes[LOOP_KIND_COUNT] = {};
  /* For each kind, when its first event since the last turn began was pushed (0: none). */
  double pending_since[LOOP_KIND_COUNT] = {};
  /* How long that event waited for the turn that took it, per kind. */
  double wait_sum[LOOP_KIND_COUNT] = {};
  double wait_max[LOOP_KIND_COUNT] = {};
  int waits[LOOP_KIND_COUNT] = {};
  /* F7 step 3: frames run at once after a wake (#loop_prompt_turn_schedule), and the display's
   * frames that ran no turn because a prompt one had just run. */
  int prompt_turns = 0;
  int prompt_skips = 0;
};
static GHOST_IOSLoop g_loop;

/** When Blender's main loop last ran (from any window's display callback). */
static double g_main_loop_time = 0.0;

extern "C" bool GPU_ios_dev_switch(const char *prefix);

/** The rules before F7 step 1 (measurements on one build). */
static bool loop_old()
{
  return GPU_ios_dev_switch("loop_old_");
}

static NSString *perf_documents()
{
  return NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES)
      .firstObject;
}

static double perf_cpu_seconds()
{
  rusage usage;
  getrusage(RUSAGE_SELF, &usage);
  return usage.ru_utime.tv_sec + usage.ru_utime.tv_usec * 1e-6 + usage.ru_stime.tv_sec +
         usage.ru_stime.tv_usec * 1e-6;
}

/** Seconds since the process started (the launch time). */
static double perf_since_process_start()
{
  kinfo_proc info;
  size_t size = sizeof(info);
  int mib[4] = {CTL_KERN, KERN_PROC, KERN_PROC_PID, getpid()};
  if (sysctl(mib, 4, &info, &size, nullptr, 0) != 0) {
    return -1.0;
  }
  timeval now;
  gettimeofday(&now, nullptr);
  const timeval start = info.kp_proc.p_starttime;
  return (now.tv_sec - start.tv_sec) + (now.tv_usec - start.tv_usec) * 1e-6;
}

static void perf_append(NSString *line)
{
  NSString *path = [perf_documents() stringByAppendingPathComponent:@"perf.log"];
  NSFileHandle *file = [NSFileHandle fileHandleForWritingAtPath:path];
  if (file == nil) {
    [[NSFileManager defaultManager] createFileAtPath:path contents:nil attributes:nil];
    file = [NSFileHandle fileHandleForWritingAtPath:path];
  }
  [file seekToEndOfFile];
  [file writeData:[[line stringByAppendingString:@"\n"] dataUsingEncoding:NSUTF8StringEncoding]];
  [file closeFile];
}

static void perf_refresh_mode(const double now)
{
  if (now < g_perf.next_mode_check) {
    return;
  }
  g_perf.next_mode_check = now + 2.0;
  /* The newest of `perf_mode*` by name (perf_mode_003_legacy): files copied to the device
   * can't overwrite one another. */
  NSArray<NSString *> *names = [[NSFileManager defaultManager]
      contentsOfDirectoryAtPath:perf_documents()
                          error:nil];
  NSString *newest = nil;
  for (NSString *name in names) {
    if ([name hasPrefix:@"perf_mode"] && (newest == nil || [name compare:newest] > 0)) {
      newest = name;
    }
  }
  NSString *mode = newest ?
                       [NSString stringWithContentsOfFile:[perf_documents()
                                                              stringByAppendingPathComponent:newest]
                                                 encoding:NSUTF8StringEncoding
                                                    error:nil] :
                       nil;
  const bool legacy = mode != nil && [mode rangeOfString:@"legacy"].location != NSNotFound;
  if (legacy != g_perf.legacy) {
    g_perf.legacy = legacy;
    perf_append([NSString stringWithFormat:@"mode %s", legacy ? "legacy" : "native"]);
  }
}

static float perf_percentile(std::vector<float> &values, const float p)
{
  if (values.empty()) {
    return 0.0f;
  }
  std::sort(values.begin(), values.end());
  return values[std::min(values.size() - 1, size_t(p * values.size()))];
}

/* GPU (Metal, iOS): the shader compile timings (mtl_ios_shader_stats). */
extern "C" void GPU_ios_shader_stats(char *buffer, int size);
extern "C" void GPU_ios_gpu_stats(double *r_gpu_busy, double *r_cpu_wait, int *r_buffers, int *r_waits);
/** Main-loop time in the swap (Blender's present: drawable pacing and the final blit). */
static double g_perf_swap = 0.0;

static int perf_thermal_level(bool *r_pretend);

/* -------------------------------------------------------------------- */
/** \name Latency log (development, `Documents/latency_log_<n>` "on")
 *
 * Two latencies to the moment a frame showing them is presented on screen
 * (`MTLDrawable.presentedTime`): from a sculpt step (positions tagged for drawing, i.e. a dab
 * applied) and from the Pencil sample (`UITouch.timestamp`) behind it. Per presented frame, the
 * oldest pending one of each; p50/p95/max per 5 s into `perf.log`.
 * \{ */

extern "C" bool GPU_ios_dev_switch(const char *prefix);
extern "C" bool GHOST_iosSharitFrameBench();

static struct {
  std::mutex mutex;
  /* Main thread: oldest (and newest) Pencil sample not yet in a step, and when UIKit delivered
   * the first of them; oldest step and its Pencil samples not yet in a swapped frame. */
  double pencil_pending = 0.0;
  double pencil_pending_newest = 0.0;
  double pencil_delivered = 0.0;
  double step_pending = 0.0;
  double step_pencil = 0.0;
  double step_pencil_newest = 0.0;
  /* Main thread: sample -> delivery, delivery -> step; samples too old to belong to a step. */
  std::vector<float> delivery_ms, wait_ms;
  int stale = 0;
  /* Presented frames (any thread). */
  std::vector<float> step_ms, pencil_ms, pencil_newest_ms;
  /* Presented times of every frame, and whether the tick before also drew (a hitch is a long
   * gap between frames drawn back to back, not a pause in drawing). */
  std::vector<std::pair<double, bool>> presented;
  int dropped = 0;
} g_latency;

static bool latency_on()
{
  return GPU_ios_dev_switch("latency_log_");
}

extern "C" bool GHOST_iosLatencyOn()
{
  return latency_on();
}

extern "C" void GHOST_iosLatencyPencilSamples(const double oldest, const double newest)
{
  if (!latency_on()) {
    return;
  }
  const double now = CACurrentMediaTime();
  g_latency.delivery_ms.push_back(float((now - newest) * 1000.0));
  if (g_latency.pencil_pending == 0.0) {
    g_latency.pencil_pending = oldest;
    g_latency.pencil_delivered = now;
  }
  g_latency.pencil_pending_newest = newest;
}

/** The Pencil lifted: samples not taken by a step are dropped. */
extern "C" void GHOST_iosLatencyPencilEnd()
{
  g_latency.pencil_pending = 0.0;
  g_latency.pencil_pending_newest = 0.0;
}

/** Whether the frame tick before the current one drew (#GHOST_iosLatencyPresented). */
static bool g_last_tick_drew = false;
extern "C" bool GHOST_iosLatencyPreviousTickDrew()
{
  return g_last_tick_drew;
}

extern "C" void GHOST_iosLatencyStep()
{
  if (!latency_on()) {
    return;
  }
  if (g_latency.step_pending == 0.0) {
    g_latency.step_pending = CACurrentMediaTime();
  }
  if (g_latency.pencil_pending != 0.0) {
    const double now = CACurrentMediaTime();
    /* A sample left waiting (a touch that made no step, hover) isn't this step's. */
    if (now - g_latency.pencil_pending > 0.25) {
      g_latency.stale++;
    }
    else {
      g_latency.wait_ms.push_back(float((now - g_latency.pencil_delivered) * 1000.0));
      if (g_latency.step_pencil == 0.0) {
        g_latency.step_pencil = g_latency.pencil_pending;
      }
      g_latency.step_pencil_newest = g_latency.pencil_pending_newest;
    }
    g_latency.pencil_pending = 0.0;
    g_latency.pencil_pending_newest = 0.0;
  }
}

extern "C" bool GHOST_iosLatencyTakeFrame(double *r_step, double *r_pencil)
{
  if (g_latency.step_pending == 0.0) {
    *r_step = 0.0;
    *r_pencil = 0.0;
    return false;
  }
  *r_step = g_latency.step_pending;
  *r_pencil = g_latency.step_pencil;
  g_latency.step_pending = 0.0;
  g_latency.step_pencil = 0.0;
  return true;
}

extern "C" double GHOST_iosLatencyTakeNewestPencil()
{
  const double newest = g_latency.step_pencil_newest;
  g_latency.step_pencil_newest = 0.0;
  return newest;
}

extern "C" void GHOST_iosLatencyPresented(const double presented,
                                          const double step,
                                          const double pencil,
                                          const double pencil_newest,
                                          const bool continuous)
{
  std::lock_guard lock(g_latency.mutex);
  if (presented <= 0.0) {
    g_latency.dropped++;
    return;
  }
  g_latency.presented.emplace_back(presented, continuous);
  if (step <= 0.0) {
    return;
  }
  g_latency.step_ms.push_back(float((presented - step) * 1000.0));
  if (pencil > 0.0) {
    g_latency.pencil_ms.push_back(float((presented - pencil) * 1000.0));
  }
  if (pencil_newest > 0.0) {
    g_latency.pencil_newest_ms.push_back(float((presented - pencil_newest) * 1000.0));
  }
}

static NSString *latency_summary(std::vector<float> &values)
{
  if (values.empty()) {
    return @"n 0";
  }
  std::sort(values.begin(), values.end());
  const auto at = [&](const double q) { return values[std::min(values.size() - 1, size_t(q * values.size()))]; };
  return [NSString stringWithFormat:@"p50 %.1f p95 %.1f max %.1f ms n %zu",
                                    at(0.5),
                                    at(0.95),
                                    values.back(),
                                    values.size()];
}

static NSInteger perf_active_rate();

extern "C" void GPU_ios_memory_stats(int64_t *r_metal_allocated, int64_t *r_pool_spare);
extern "C" void GPU_ios_memory_stats_ex(int64_t *r_pool_total, int64_t *r_textures);
extern "C" void GPU_ios_memory_buffer_sizes(char *r_text, int size);

/**
 * Development memory report (`Documents/mem_report_<n>` "on"), every 5 s into `perf.log`; and
 * `Documents/mem_warning_<n>` "on" runs the memory warning handler once (as iOS would).
 */
static void memory_report()
{
  static bool warned = false;
  const bool warn = GPU_ios_dev_switch("mem_warning_");
  if (warn && !warned && blender::C) {
    perf_append(@"memory warning (simulated)");
    blender::WM_ios_app_memory_warning(blender::C);
  }
  warned = warn;
  if (!GPU_ios_dev_switch("mem_report_")) {
    return;
  }
  task_vm_info_data_t vm_info = {};
  mach_msg_type_number_t count = TASK_VM_INFO_COUNT;
  const bool have_vm = task_info(mach_task_self(), TASK_VM_INFO, task_info_t(&vm_info), &count) ==
                       KERN_SUCCESS;
  int64_t metal = 0, spare = 0;
  GPU_ios_memory_stats(&metal, &spare);
  const int64_t undo = blender::C ? blender::WM_ios_undo_memory(blender::C) : 0;
  int64_t pool_total = 0, textures = 0;
  GPU_ios_memory_stats_ex(&pool_total, &textures);
  constexpr double mb = 1.0 / (1024.0 * 1024.0);
  perf_append([NSString stringWithFormat:@"%.0f memory: footprint %.0f MB, blender heap %.0f MB, "
                                         @"metal %.0f MB (buffers %.0f MB of which spare %.0f, textures %.0f MB), undo %.0f MB",
                                         CACurrentMediaTime(),
                                         have_vm ? double(vm_info.phys_footprint) * mb : -1.0,
                                         double(MEM_get_memory_in_use()) * mb,
                                         double(metal) * mb,
                                         double(pool_total) * mb,
                                         double(spare) * mb,
                                         double(textures) * mb,
                                         double(undo) * mb]);
  char sizes[512];
  GPU_ios_memory_buffer_sizes(sizes, sizeof(sizes));
  perf_append([NSString stringWithFormat:@"%.0f memory: largest buffer groups %s",
                                         CACurrentMediaTime(),
                                         sizes]);
}

static void latency_flush()
{
  std::lock_guard lock(g_latency.mutex);
  if (g_latency.presented.empty() && g_latency.dropped == 0) {
    return;
  }
  /* Stutter: intervals between presented frames; a hitch is one over 1.5 refreshes. */
  std::sort(g_latency.presented.begin(), g_latency.presented.end());
  std::vector<float> intervals;
  int hitches = 0;
  const double refresh = 1.0 / double(perf_active_rate());
  for (size_t i = 1; i < g_latency.presented.size(); i++) {
    if (!g_latency.presented[i].second) {
      continue; /* After a pause in drawing. */
    }
    const double d = g_latency.presented[i].first - g_latency.presented[i - 1].first;
    intervals.push_back(float(d * 1000.0));
    hitches += d > 1.5 * refresh ? 1 : 0;
  }
  perf_append([NSString stringWithFormat:@"%.0f latency: step->present %@; pencil->present %@; "
                                         @"dropped %d; present interval %@; hitches %d",
                                         CACurrentMediaTime(),
                                         latency_summary(g_latency.step_ms),
                                         latency_summary(g_latency.pencil_ms),
                                         g_latency.dropped,
                                         latency_summary(intervals),
                                         hitches]);
  if (!g_latency.delivery_ms.empty() || g_latency.stale) {
    perf_append([NSString stringWithFormat:@"%.0f latency pencil: newest sample->present %@; "
                                           @"sample->UIKit delivery %@; delivery->step %@; "
                                           @"stale %d",
                                           CACurrentMediaTime(),
                                           latency_summary(g_latency.pencil_newest_ms),
                                           latency_summary(g_latency.delivery_ms),
                                           latency_summary(g_latency.wait_ms),
                                           g_latency.stale]);
  }
  g_latency.pencil_newest_ms.clear();
  g_latency.delivery_ms.clear();
  g_latency.wait_ms.clear();
  g_latency.stale = 0;
  g_latency.step_ms.clear();
  g_latency.pencil_ms.clear();
  g_latency.presented.clear();
  g_latency.dropped = 0;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Frame phase (latency)
 *
 * While frames are drawn, all drawables are in use when a tick starts, and one comes free at the
 * display's flip. A tick that starts on time waits for it well under a millisecond (the fast
 * state). A tick that ended after a vsync makes the next UI update start late; its tick then
 * blocks in the drawable wait until the following flip and ends past that vsync too. That slow
 * state holds itself, and input is read a frame late in it: UIKit hands over touches once per
 * update, before the tick, so the late update gets older touches and the blocked main thread
 * can't take the newer ones.
 *
 * Re-phase (on by default; `Documents/lat_rephase_off_<n>` "on" is the control): after two long
 * waits in a row, with light work in the last few ticks, a tick returns at once, without the wait,
 * the main loop or a frame. The next update then starts on time and does that work at the point
 * where the blocked tick would have, so no presented frame is lost. Where the work doesn't fit a
 * frame (heavy ticks in between) it stays out: a tick left out there is a frame less. Re-phases
 * that don't bring short waits back (the GPU is behind) back off.
 * \{ */

struct FramePhase {
  /** The last tick with a drawable wait: the wait and the rest of the tick, seconds. */
  double prev_wait = -1.0;
  double prev_work = 0.0;
  /** Long waits in a row, and ticks with light work in a row. */
  int long_streak = 0;
  int light_streak = 0;
  /** The previous tick was a re-phase: the next wait tells whether it helped. */
  bool after_rephase = false;
  double off_until = 0.0;
  double backoff = 0.5;
  double budget_start = 0.0;
  int budget_used = 0;
  /** This log window. */
  int waits_short = 0, waits_long = 0;
  double wait_sum = 0.0;
  int slow_run = 0, slow_runs = 0, slow_longest = 0;
  int rephases = 0, rephases_failed = 0;
};
static FramePhase g_phase;
/** A wait this long means the tick started late (on time: 0.5-0.8 ms). */
static const double FRAME_PHASE_LONG_WAIT = 0.002;
/** Work that fits a 120 Hz frame after an on-time start, with a margin. */
static const double FRAME_PHASE_LIGHT_WORK = 0.006;
static const int FRAME_PHASE_MAX_PER_SECOND = 4;
/** The slow state is on (not one late tick), and the work has fitted for a few ticks. */
static const int FRAME_PHASE_LONG_STREAK = 2;
static const int FRAME_PHASE_LIGHT_STREAK = 4;

/** Whether this tick (about to wait for a drawable) should return instead. */
static bool frame_phase_rephase(const double now)
{
  FramePhase &p = g_phase;
  if (p.after_rephase || p.long_streak < FRAME_PHASE_LONG_STREAK ||
      p.light_streak < FRAME_PHASE_LIGHT_STREAK || now < p.off_until)
  {
    return false;
  }
  if (now - p.budget_start >= 1.0) {
    p.budget_start = now;
    p.budget_used = 0;
  }
  if (p.budget_used >= FRAME_PHASE_MAX_PER_SECOND) {
    return false;
  }
  p.budget_used++;
  p.rephases++;
  p.after_rephase = true;
  p.long_streak = 0;
  return true;
}

/** A tick waited `wait` seconds for its drawable. */
static void frame_phase_waited(const double wait, const double now)
{
  FramePhase &p = g_phase;
  const bool is_long = wait >= FRAME_PHASE_LONG_WAIT;
  if (p.after_rephase) {
    p.after_rephase = false;
    if (is_long) {
      /* Not the phase: the drawables are held for another reason. */
      p.rephases_failed++;
      p.off_until = now + p.backoff;
      p.backoff = std::min(p.backoff * 2.0, 4.0);
    }
    else {
      p.backoff = 0.5;
    }
  }
  p.prev_wait = wait;
  p.wait_sum += wait;
  if (is_long) {
    p.waits_long++;
    p.slow_run++;
    p.long_streak++;
  }
  else {
    p.long_streak = 0;
    p.waits_short++;
    if (p.slow_run > 0) {
      p.slow_runs++;
      p.slow_longest = std::max(p.slow_longest, p.slow_run);
      p.slow_run = 0;
    }
  }
}

static void frame_phase_flush(const double now)
{
  FramePhase &p = g_phase;
  const int waits = p.waits_short + p.waits_long;
  if (waits > 0) {
    const double share = double(p.waits_long) / waits;
    /* A slow run still going counts as one (and goes on in the next window). */
    const int runs = p.slow_runs + (p.slow_run > 0 ? 1 : 0);
    perf_append([NSString
        stringWithFormat:@"%.0f latency state: %s, %d of %d drawable waits long (mean %.1f ms); "
                         @"slow runs %d, longest %d ticks; re-phases %d (failed %d)",
                         now,
                         share < 0.2 ? "fast" : (share > 0.8 ? "slow" : "mixed"),
                         p.waits_long,
                         waits,
                         1000.0 * p.wait_sum / waits,
                         runs,
                         std::max(p.slow_longest, p.slow_run),
                         p.rephases,
                         p.rephases_failed]);
  }
  p.waits_short = p.waits_long = 0;
  p.wait_sum = 0.0;
  p.slow_runs = p.slow_longest = 0;
  p.rephases = p.rephases_failed = 0;
}

/** \} */

static void perf_flush(const double now)
{
  const double span = now - g_perf.window_start;
  if (span < 5.0) {
    return;
  }
  latency_flush();
  memory_report();
  char shaders[512];
  GPU_ios_shader_stats(shaders, sizeof(shaders));
  if (shaders[0]) {
    perf_append([NSString stringWithFormat:@"%.0f %s", now, shaders]);
  }
  {
    double gpu_busy = 0.0, cpu_wait = 0.0;
    int buffers = 0, waits = 0;
    GPU_ios_gpu_stats(&gpu_busy, &cpu_wait, &buffers, &waits);
    if (g_perf.draws > 0 || buffers > 0) {
      perf_append([NSString
          stringWithFormat:@"%.0f gpu: busy %.0f ms/s (%.0f%%), %.1f ms per drawn frame, "
                           @"buffers %.0f/s; cpu waits for gpu %.0f ms/s (%d); swap %.0f ms/s",
                           now,
                           1000.0 * gpu_busy / span,
                           100.0 * gpu_busy / span,
                           g_perf.draws ? 1000.0 * gpu_busy / g_perf.draws : 0.0,
                           buffers / span,
                           1000.0 * cpu_wait / span,
                           waits,
                           1000.0 * g_perf_swap / span]);
    }
    g_perf_swap = 0.0;
  }
  frame_phase_flush(now);
  {
    /* The loop's turns per second by caller, wakes by kind, and the wait of a pushed event for its
     * turn (mean/max ms) by kind. */
    const char *kinds[LOOP_KIND_COUNT] = {"pointer", "key", "window", "other", "call"};
    NSMutableString *waits = [NSMutableString string];
    for (int k = 0; k < LOOP_KIND_COUNT; k++) {
      if (g_loop.waits[k] > 0) {
        [waits appendFormat:@" %s %.1f/%.1f (%d)",
                            kinds[k],
                            1000.0 * g_loop.wait_sum[k] / g_loop.waits[k],
                            1000.0 * g_loop.wait_max[k],
                            g_loop.waits[k]];
      }
    }
    perf_append([NSString
        stringWithFormat:@"%.0f loop: %s turns/s main=%.1f main_hidden=%.1f window=%.1f; "
                         @"wakes pointer=%d key=%d window=%d other=%d call=%d; wait_ms%@; "
                         @"prompt=%.1f prompt_skips=%.1f",
                         now,
                         loop_old() ? "old" : "new",
                         g_loop.turns[LOOP_TURN_MAIN] / span,
                         g_loop.turns[LOOP_TURN_MAIN_HIDDEN] / span,
                         g_loop.turns[LOOP_TURN_WINDOW] / span,
                         g_loop.wakes[LOOP_KIND_POINTER],
                         g_loop.wakes[LOOP_KIND_KEY],
                         g_loop.wakes[LOOP_KIND_WINDOW],
                         g_loop.wakes[LOOP_KIND_OTHER],
                         g_loop.wakes[LOOP_KIND_CALL],
                         waits.length ? waits : @" none",
                         g_loop.prompt_turns / span,
                         g_loop.prompt_skips / span]);
    GHOST_IOSLoop next;
    std::copy(std::begin(g_loop.pending_since),
              std::end(g_loop.pending_since),
              std::begin(next.pending_since));
    g_loop = next;
  }
  const double cpu = perf_cpu_seconds();
  float mean_period = 0.0f, mean_body = 0.0f;
  for (const float v : g_perf.periods) {
    mean_period += v;
  }
  for (const float v : g_perf.bodies) {
    mean_body += v;
  }
  const size_t n = std::max<size_t>(1, g_perf.periods.size());
  mean_period /= n;
  mean_body /= std::max<size_t>(1, g_perf.bodies.size());
  const char *thermal[] = {"nominal", "fair", "serious", "critical"};
  bool thermal_pretend = false;
  const int t = perf_thermal_level(&thermal_pretend);
  perf_append([NSString
      stringWithFormat:@"%.0f mode=%s frames=%zu fps=%.1f period_ms(mean=%.2f p95=%.2f "
                       @"max=%.2f) loop_ms(mean=%.2f p95=%.2f max=%.2f) idle=%.0f%% draws/s=%.1f "
                       @"cpu=%.0f%% rate=%ld thermal=%s%s pencil/s=%.0f",
                       now,
                       g_perf.legacy ? "legacy" : "native",
                       g_perf.periods.size(),
                       g_perf.periods.size() / span,
                       mean_period,
                       perf_percentile(g_perf.periods, 0.95f),
                       g_perf.periods.empty() ? 0.0f : g_perf.periods.back(),
                       mean_body,
                       perf_percentile(g_perf.bodies, 0.95f),
                       g_perf.bodies.empty() ? 0.0f : g_perf.bodies.back(),
                       100.0 * g_perf.idle_frames / double(n),
                       g_perf.draws / span,
                       100.0 * (cpu - g_perf.cpu_at_window) / span,
                       long(g_perf.view ? g_perf.view.preferredFramesPerSecond : 0),
                       thermal[t],
                       thermal_pretend ? "(test)" : "",
                       g_perf_pencil_moves / span]);
  g_perf_pencil_moves = 0;
  g_perf.periods.clear();
  g_perf.bodies.clear();
  g_perf.idle_frames = 0;
  g_perf.draws = 0;
  g_perf.window_start = now;
  g_perf.cpu_at_window = cpu;
}

/* Development switches (`mtl_ios_shader_stats.mm`). */
extern "C" bool GPU_ios_dev_switch(const char *prefix);

/**
 * The heat level iOS reports (#NSProcessInfoThermalState: 0 nominal, 1 fair, 2 serious,
 * 3 critical), looked at once a second. The development switches `Documents/thermal_serious_<n>`
 * and `thermal_critical_<n>` ("on") pretend to be that hot, to test the response.
 */
static int perf_thermal_level(bool *r_pretend)
{
  static double next_check = 0.0;
  static int level = 0;
  static bool pretend = false;
  const double now = CACurrentMediaTime();
  if (now >= next_check) {
    next_check = now + 1.0;
    level = int(std::clamp<NSInteger>([NSProcessInfo processInfo].thermalState, 0, 3));
    pretend = false;
    if (GPU_ios_dev_switch("thermal_critical_")) {
      level = 3;
      pretend = true;
    }
    else if (GPU_ios_dev_switch("thermal_serious_")) {
      level = std::max(level, 2);
      pretend = true;
    }
  }
  if (r_pretend) {
    *r_pretend = pretend;
  }
  return level;
}

/**
 * The rate while something happens: the display's full rate, lowered when iOS says the device is
 * hot (Apple's advice: do less work per second first). "Serious" halves it to 60 fps, "critical"
 * goes down to the idle rate, 30 fps.
 */
static NSInteger perf_active_rate()
{
  const NSInteger max_rate = [UIScreen mainScreen].maximumFramesPerSecond;
  switch (perf_thermal_level(nullptr)) {
    case 2:
      return std::min<NSInteger>(max_rate, 60);
    case 3:
      return std::min<NSInteger>(max_rate, 30);
    default:
      return max_rate;
  }
}

/** The full refresh rate, at once (input arrived), or the idle rate. */
static void ghost_display_link_set_rate(NSInteger rate);

static void perf_set_rate(const bool full)
{
  MTKView *view = g_perf.view;
  if (view == nil) {
    return;
  }
  g_perf.throttled = !full;
  const NSInteger rate = full ? perf_active_rate() : 30;
  if (view.preferredFramesPerSecond != rate) {
    view.preferredFramesPerSecond = rate;
  }
  ghost_display_link_set_rate(rate);
}

extern "C" void GHOST_iosPerfPencilMoves(const int count)
{
  g_perf_pencil_moves += count;
}

extern "C" bool GHOST_iosPerfLegacy()
{
  return g_perf.legacy;
}

/** A launch stage's time since the process started, in perf.log ("launch: <stage> <t> s"). */
extern "C" void GHOST_iosLaunchMark(const char *stage)
{
  @autoreleasepool {
    perf_append([NSString stringWithFormat:@"launch: %s %.3f s", stage, perf_since_process_start()]);
  }
}

/** Nothing has happened for a second (no input, nothing drawn): the loop is at its idle rate. */
extern "C" bool GHOST_iosIsIdle()
{
  return !g_perf.legacy && CACurrentMediaTime() - g_perf.last_activity >= 1.0;
}

/** The view and point (in view points) of the latest pointer input, for haptic feedback. */
static UIView *g_haptic_view = nil;
static CGPoint g_haptic_point = {0.0, 0.0};

extern "C" void GHOST_iosHapticSetPoint(void *view, const double x, const double y)
{
  g_haptic_view = (UIView *)view;
  g_haptic_point = CGPointMake(x, y);
}

/**
 * Haptic feedback (Classic interface): 0 a selection tick (switches, segmented choices),
 * 1 a light tap (grabbing an edge), 2 a medium tap (picking an editor up, a context menu),
 * 3 a success notification (an editor docked).
 *
 * An iPad has no haptic motor: this reaches the Apple Pencil Pro (for its own touches) and a
 * Magic Keyboard trackpad, through generators tied to the view, played at the input's location
 * (iPadOS 17.5). A finger on the glass feels nothing.
 */
extern "C" void GHOST_iosHaptic(const int kind)
{
  dispatch_block_t fire = ^{
    UIView *view = g_haptic_view;
    const CGPoint point = g_haptic_point;
    if (view == nil) {
      return;
    }
    if (@available(iOS 17.5, *)) {
      switch (kind) {
        case 0:
          [[UISelectionFeedbackGenerator feedbackGeneratorForView:view]
              selectionChangedAtLocation:point];
          break;
        case 3:
          [[UINotificationFeedbackGenerator feedbackGeneratorForView:view]
              notificationOccurred:UINotificationFeedbackTypeSuccess
                        atLocation:point];
          break;
        default:
          [[UIImpactFeedbackGenerator
              feedbackGeneratorWithStyle:(kind == 1 ? UIImpactFeedbackStyleLight :
                                                      UIImpactFeedbackStyleMedium)
                                 forView:view] impactOccurredAtLocation:point];
          break;
      }
    }
  };
  if ([NSThread isMainThread]) {
    fire();
  }
  else {
    dispatch_async(dispatch_get_main_queue(), fire);
  }
}

/** The full rate's frame: a turn within it is "this frame's" (#loop_prompt_turn_schedule). */
static constexpr double LOOP_PROMPT_FRAME = 1.0 / 120.0;
/** A prompt frame is waiting to run (one at most). */
static bool g_prompt_pending = false;
/** Inside a prompt frame's `[MTKView draw]`. */
static bool g_in_prompt_turn = false;
/** When the last prompt frame ran (0: none). */
static double g_prompt_turn_time = 0.0;
/** When the display last gave the main view a frame of its own (not a prompt one). */
static double g_display_frame_time = 0.0;

/**
 * F7 step 3: a wake gets its turn at once, not at the display's next frame (up to 33 ms at the
 * idle rate; a door act waited about 22 ms for it, the node canvas's taps, 12-04). One frame of the
 * main view (`[MTKView draw]`, as the Mac bench's background frames run one) is scheduled on the
 * main run loop, so it runs just after the callback that woke it returns, never inside it (the
 * re-entry F7 removes). One at most is waiting; none when the loop turned within the last full-rate
 * frame (the display's next frame is as near), when the app or its scene is in the background, or under
 * `loop_old_` / `loop_prompt_off_<n>` "on" (the rules before, for measures on one build). The
 * display's own frame then skips its turn when a prompt one ran within the last full-rate frame, so
 * the loop never turns twice in a frame (`drawInMTKView:`).
 */
static void loop_prompt_turn_schedule()
{
  if (g_prompt_pending || g_in_prompt_turn || g_perf.view == nil || loop_old() ||
      GPU_ios_dev_switch("loop_prompt_off_"))
  {
    return;
  }
  if (CACurrentMediaTime() - g_main_loop_time < LOOP_PROMPT_FRAME) {
    return;
  }
  g_prompt_pending = true;
  CFRunLoopRef main = CFRunLoopGetMain();
  CFRunLoopPerformBlock(main, kCFRunLoopCommonModes, ^{
    g_prompt_pending = false;
    MTKView *view = g_perf.view;
    if (view == nil || CACurrentMediaTime() - g_main_loop_time < LOOP_PROMPT_FRAME) {
      /* A frame of the display took the wake meanwhile. */
      return;
    }
    /* Never in the background (no drawing there); a scene in front but not active (Control
     * Center pulled down, Slide Over) still draws and takes its turn. */
    const bool shown = [UIApplication sharedApplication].applicationState !=
                           UIApplicationStateBackground &&
                       (ghost_ios_window_scene == nil ||
                        ELEM(ghost_ios_window_scene.activationState,
                             UISceneActivationStateForegroundActive,
                             UISceneActivationStateForegroundInactive));
    /* And only while the display drives the view (a frame of its own within 0.1 s; three at the
     * idle rate): a view out of sight gets none, and a draw there could wait for a drawable. */
    if (!shown || CACurrentMediaTime() - g_display_frame_time > 0.1) {
      return;
    }
    g_in_prompt_turn = true;
    [view draw];
    g_in_prompt_turn = false;
    g_prompt_turn_time = CACurrentMediaTime();
    g_loop.prompt_turns++;
  });
  CFRunLoopWakeUp(main);
}

/** A wake: turns at the full rate at once (main thread). */
static void loop_wake(const int kind)
{
  g_loop.wakes[kind]++;
  g_perf.last_activity = CACurrentMediaTime();
  perf_set_rate(true);
  loop_prompt_turn_schedule();
}

extern "C" void GHOST_iosPerfWake()
{
  if (![NSThread isMainThread]) {
    dispatch_async(dispatch_get_main_queue(), ^{
      GHOST_iosPerfWake();
    });
    return;
  }
  loop_wake(LOOP_KIND_CALL);
}

/**
 * An event was pushed to GHOST (`GHOST_System::pushEvent`): it is taken in the next turn, so ask
 * for that turn now. Before, only touches woke the loop: a key, typed text, a canvas's forwarded
 * tap or a size change waited for the idle rate's next frame (up to 33 ms).
 */
extern "C" void GHOST_iosLoopWakeEvent(const int type)
{
  if (![NSThread isMainThread]) {
    dispatch_async(dispatch_get_main_queue(), ^{
      GHOST_iosLoopWakeEvent(type);
    });
    return;
  }
  int kind = LOOP_KIND_OTHER;
  switch (GHOST_TEventType(type)) {
    case GHOST_kEventCursorMove:
    case GHOST_kEventButtonDown:
    case GHOST_kEventButtonUp:
    case GHOST_kEventWheel:
    case GHOST_kEventTrackpad:
    case GHOST_kEventTouch:
    case GHOST_kEventTwoFingerTap:
    case GHOST_kEventThreeFingerTap:
    case GHOST_kEventFourFingerTap:
      kind = LOOP_KIND_POINTER;
      break;
    case GHOST_kEventKeyDown:
    case GHOST_kEventKeyUp:
    case GHOST_kEventImeCompositionStart:
      kind = LOOP_KIND_KEY;
      break;
    case GHOST_kEventQuitRequest:
    case GHOST_kEventWindowClose:
    case GHOST_kEventWindowActivate:
    case GHOST_kEventWindowDeactivate:
    case GHOST_kEventWindowUpdate:
    case GHOST_kEventWindowUpdateDecor:
    case GHOST_kEventWindowSize:
    case GHOST_kEventWindowMove:
    case GHOST_kEventWindowDPIHintChanged:
    case GHOST_kEventOpenMainFile:
    case GHOST_kEventNativeResolutionChange:
      kind = LOOP_KIND_WINDOW;
      break;
    default:
      break;
  }
  if (g_loop.pending_since[kind] == 0.0) {
    g_loop.pending_since[kind] = CACurrentMediaTime();
  }
  if (loop_old()) {
    return;
  }
  loop_wake(kind);
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name CAMetalDisplayLink experiment (development, `Documents/lat_displaylink_<n>` "on")
 *
 * The main view's frames driven by a `CAMetalDisplayLink` with `preferredFrameLatency` 1 (the
 * frame for the next refresh) instead of MTKView's own loop, which is paused meanwhile. The
 * link's callback runs the same per-frame code (#drawInMTKView) with the drawable it provides,
 * which the present then uses (#GHOST_iosLinkDrawable).
 * \{ */

API_AVAILABLE(ios(17.0))
@interface GHOSTDisplayLinkDriver : NSObject <CAMetalDisplayLinkDelegate>
@property(nonatomic, assign) MTKView *view;
@property(nonatomic, assign) id<MTKViewDelegate> renderer;
@end

static id g_display_link = nil; /* CAMetalDisplayLink (iOS 17). */
static id g_link_driver = nil;
extern "C" void GHOST_iosSharitFrameViewSet(void *view);
static id g_link_drawable = nil; /* id<CAMetalDrawable> for the frame in progress. */

/* -------------------------------------------------------------------- */
/** \name Helper-thread drawable (development, `Documents/lat_helper_drawable_<n>` "on")
 *
 * A helper thread waits for the layer's next drawable (`nextDrawable` blocks while the display
 * holds the others) and parks it; the main thread takes it at the start of a tick without
 * blocking, so it never waits before handling touches. If none is ready by the swap, the swap
 * waits for the helper. Off by default; exclusive with `lat_displaylink_`.
 * \{ */

static std::mutex g_pre_mutex;
static std::condition_variable g_pre_cv;
static id g_pre_ready = nil;      /* Parked by the helper (retained). */
static id g_frame_drawable = nil; /* Taken for the next present (retained, main thread). */
static bool g_pre_running = false;
static CAMetalLayer *g_pre_layer = nil;

static void pre_helper_main(CAMetalLayer *layer)
{
  for (;;) {
    {
      std::unique_lock lock(g_pre_mutex);
      g_pre_cv.wait(lock, [] { return !g_pre_running || g_pre_ready == nil; });
      if (!g_pre_running) {
        break;
      }
    }
    @autoreleasepool {
      id<CAMetalDrawable> drawable = [layer nextDrawable];
      std::lock_guard lock(g_pre_mutex);
      if (drawable && g_pre_running && g_pre_ready == nil) {
        g_pre_ready = [drawable retain];
        g_pre_cv.notify_all();
      }
    }
  }
  [layer release];
}

static id pre_take(const bool block)
{
  std::unique_lock lock(g_pre_mutex);
  if (block) {
    /* As long as `nextDrawable` itself can take (1 s), so MTKView's own drawable is never asked
     * for while the helper holds one. */
    g_pre_cv.wait_for(lock, std::chrono::milliseconds(1000), [] {
      return g_pre_ready != nil || !g_pre_running;
    });
  }
  id drawable = g_pre_ready;
  g_pre_ready = nil;
  g_pre_cv.notify_all();
  return drawable;
}

/** Starts or stops the helper as the switch says; true while it runs. */
static bool pre_helper_update(MTKView *view)
{
  const bool want = g_display_link == nil && GPU_ios_dev_switch("lat_helper_drawable_");
  if (want && !g_pre_running) {
    g_pre_running = true;
    g_pre_layer = [(CAMetalLayer *)view.layer retain];
    CAMetalLayer *layer = [(CAMetalLayer *)view.layer retain];
    std::thread([layer]() { pre_helper_main(layer); }).detach();
  }
  else if (!want && g_pre_running) {
    {
      std::lock_guard lock(g_pre_mutex);
      g_pre_running = false;
      [g_pre_ready release];
      g_pre_ready = nil;
      g_pre_cv.notify_all();
    }
    [g_frame_drawable release];
    g_frame_drawable = nil;
    [g_pre_layer release];
    g_pre_layer = nil;
  }
  return g_pre_running;
}

/** \} */

extern "C" void *GHOST_iosLinkDrawable()
{
  if (g_link_drawable) {
    return (void *)g_link_drawable;
  }
  if (!g_pre_running) {
    return nullptr;
  }
  /* The helper's drawable: the one taken at the tick's start, or wait for one now. A drawable
   * from before a size change is dropped. */
  for (int attempt = 0; attempt < 3; attempt++) {
    if (g_frame_drawable == nil) {
      g_frame_drawable = pre_take(true);
    }
    if (g_frame_drawable == nil) {
      return nullptr;
    }
    id<MTLTexture> texture = [(id<CAMetalDrawable>)g_frame_drawable texture];
    const CGSize size = g_pre_layer.drawableSize;
    if (texture.width == NSUInteger(size.width) && texture.height == NSUInteger(size.height)) {
      return (void *)g_frame_drawable;
    }
    [g_frame_drawable release];
    g_frame_drawable = nil;
  }
  return nullptr;
}

/** The present used the frame's drawable (#GHOST_iosLinkDrawable): the helper's is let go. */
extern "C" void GHOST_iosFrameDrawableUsed(void *drawable)
{
  if (drawable != nullptr && drawable == (void *)g_frame_drawable) {
    [g_frame_drawable release];
    g_frame_drawable = nil;
  }
}

@implementation GHOSTDisplayLinkDriver
- (void)metalDisplayLink:(CAMetalDisplayLink *)link needsUpdate:(CAMetalDisplayLinkUpdate *)update
{
  g_link_drawable = update.drawable;
  [self.renderer drawInMTKView:self.view];
  g_link_drawable = nil;
}
@end

static void ghost_display_link_set_rate(const NSInteger rate)
{
  if (@available(iOS 17.0, *)) {
    if (g_display_link) {
      CAMetalDisplayLink *link = (CAMetalDisplayLink *)g_display_link;
      const float r = float(rate);
      if (link.preferredFrameRateRange.preferred != r) {
        link.preferredFrameRateRange = CAFrameRateRangeMake(r, r, r);
      }
    }
  }
}

/** Starts or stops the link as the switch says; true when this MTKView frame must be skipped. */
static bool ghost_display_link_update(MTKView *view, id<MTKViewDelegate> renderer)
{
  if (@available(iOS 17.0, *)) {
    const bool want = GPU_ios_dev_switch("lat_displaylink_");
    if (want && g_display_link == nil) {
      GHOSTDisplayLinkDriver *driver = [[GHOSTDisplayLinkDriver alloc] init];
      driver.view = view;
      driver.renderer = renderer;
      CAMetalDisplayLink *link = [[CAMetalDisplayLink alloc]
          initWithMetalLayer:(CAMetalLayer *)view.layer];
      link.preferredFrameLatency = 1.0f;
      const float r = float(view.preferredFramesPerSecond);
      link.preferredFrameRateRange = CAFrameRateRangeMake(r, r, r);
      link.delegate = driver;
      [link addToRunLoop:[NSRunLoop mainRunLoop] forMode:NSRunLoopCommonModes];
      g_display_link = link;
      g_link_driver = driver;
      view.paused = YES;
      return true;
    }
    if (!want && g_display_link != nil) {
      CAMetalDisplayLink *link = (CAMetalDisplayLink *)g_display_link;
      [link invalidate];
      [link release];
      [(GHOSTDisplayLinkDriver *)g_link_driver release];
      g_display_link = nil;
      g_link_driver = nil;
      view.paused = NO;
    }
  }
  return false;
}

/** \} */

@implementation GHOST_IOSMetalRenderer
{
  id<MTLDevice> _device;
  id<MTLCommandQueue> _commandQueue;
}

- (nonnull instancetype)initWithMetalKitView:(nonnull MTKView *)mtkView
{
  self = [super init];
  if (self) {
    _device = mtkView.device;

    /* Create the command queue. */
    _commandQueue = [_device newCommandQueue];
  }

  return self;
}


/** One turn of Blender's main loop: the only place that runs one (\a caller: `LOOP_TURN_*`). */
static void ghost_ios_loop_turn(const int caller)
{
  const double now = CACurrentMediaTime();
  for (int k = 0; k < LOOP_KIND_COUNT; k++) {
    if (g_loop.pending_since[k] > 0.0) {
      /* The events pushed since the last turn are taken in this one. */
      const double wait = now - g_loop.pending_since[k];
      g_loop.wait_sum[k] += wait;
      g_loop.wait_max[k] = std::max(g_loop.wait_max[k], wait);
      g_loop.waits[k]++;
      g_loop.pending_since[k] = 0.0;
    }
  }
  g_loop.turns[caller]++;
  g_main_loop_time = now;
  blender::WM_main_loop_body(blender::C);
}

/**
 * Whether a second iPad window runs a turn from its own frame: only while the main window's frames
 * have stopped (its scene in the background or out of sight), so the loop always has one clock.
 * "Stopped": no turn for one and a half of the main window's frames, and never less than 30 ms
 * (one long turn of the loop alone is not a stop). Before (`loop_old_`) it was 30 ms flat, less
 * than the idle rate's 33 ms frame: with a second window open the loop turned twice as often and
 * never idled.
 */
static bool ghost_ios_window_turn_due(const double now)
{
  if (loop_old()) {
    return now - g_main_loop_time > 0.030;
  }
  const NSInteger rate = g_perf.view ? std::max<NSInteger>(g_perf.view.preferredFramesPerSecond, 1) :
                                       30;
  return now - g_main_loop_time > std::max(0.030, 1.5 / double(rate));
}

- (void)drawInMTKView:(nonnull MTKView *)MTKView
{
  g_last_draw_time = CACurrentMediaTime();
  if (!g_in_prompt_turn && MTKView == g_perf.view) {
    g_display_frame_time = g_last_draw_time;
  }
  /* SHARiT's own frame renders into this frame's drawable (`GHOST_SharitFrameIOS.mm`). */
  GHOST_iosSharitFrameViewSet((void *)MTKView);
  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());

  /* A window in an iPad window of its own: tell Blender about a new size, and present what
   * Blender drew for it. The first window's callback runs the main loop (below). */
  if (GHOST_WindowIOS *view_window = system->windowForMetalView((__bridge void *)MTKView)) {
    if (view_window->is_scene_window_) {
      /* A panel follows the main scene's size (rotation, Stage Manager, split view). */
      view_window->panelRelayoutIfNeeded();
      const CGSize size = MTKView.drawableSize;
      if (size.width > 0.0 && size.height > 0.0 &&
          (size.width != view_window->reported_drawable_width_ ||
           size.height != view_window->reported_drawable_height_))
      {
        view_window->reported_drawable_width_ = size.width;
        view_window->reported_drawable_height_ = size.height;
        system->pushEvent(std::make_unique<GHOST_Event>(
            system->getMilliSeconds(), GHOST_kEventWindowSize, view_window));
        /* A new drawable size means a new (cleared) drawing texture: draw the whole window. */
        system->pushEvent(std::make_unique<GHOST_Event>(
            system->getMilliSeconds(), GHOST_kEventWindowUpdate, view_window));
      }
      /* Full screen, a second iPad window puts the first in the background, whose callback then
       * stops: run Blender's main loop from here when the first window hasn't lately. */
      if (blender::C && ghost_ios_window_turn_due(CACurrentMediaTime())) {
        ghost_ios_loop_turn(LOOP_TURN_WINDOW);
        /* The main window's frames have stopped: its perf.log lines come from here meanwhile. */
        perf_flush(CACurrentMediaTime());
        /* That loop can close this window (Preferences closed by a touch) and free it: present
         * only for a window still there. */
        view_window = system->windowForMetalView((__bridge void *)MTKView);
        if (view_window == nullptr) {
          return;
        }
      }
      view_window->flushDeferredSwapBuffers();
      return;
    }
  }
  /* Development (`Documents/loop_main_off_<n>` "on", tests only): the main window's frames run no
   * turn, as when its scene is in the background and iOS stops them, so a test can check that a
   * second window's frames take over (#ghost_ios_window_turn_due). */
  if (GPU_ios_dev_switch("loop_main_off_")) {
    return;
  }
  /* CAMetalDisplayLink experiment: switch the driver of this view's frames. */
  if (g_link_drawable == nil && ghost_display_link_update(MTKView, self)) {
    return;
  }
  /* F7 step 3: a prompt frame ran within the last full-rate frame (#loop_prompt_turn_schedule):
   * this display frame is that one's, no second turn. */
  if (!g_in_prompt_turn && g_prompt_turn_time > 0.0 &&
      CACurrentMediaTime() - g_prompt_turn_time < LOOP_PROMPT_FRAME)
  {
    g_loop.prompt_skips++;
    return;
  }

  g_main_loop_time = CACurrentMediaTime();

  const double frame_start = CACurrentMediaTime();
  /* Development: the app's and the main scene's state at the first frame, and whenever either
   * changes (scene_events.log; why unattended launches sometimes end up behind the home screen). */
  {
    static long last_app_state = -1, last_scene_state = -1;
    const long app_state = long([UIApplication sharedApplication].applicationState);
    const long scene_state = ghost_ios_window_scene ? long(ghost_ios_window_scene.activationState) :
                                                      -2;
    if (app_state != last_app_state || scene_state != last_scene_state) {
      last_app_state = app_state;
      last_scene_state = scene_state;
      char text[160];
      snprintf(text,
               sizeof(text),
               "frame: app state %ld (0 active, 1 inactive, 2 background), main scene state %ld "
               "(0 foreground active, 1 foreground inactive, 2 background, -1 unattached)",
               app_state,
               scene_state);
      GHOST_iosSceneLog(text);
    }
  }
  if (g_perf.view == nil) {
    g_perf.view = MTKView;
    g_perf.window_start = frame_start;
    g_perf.cpu_at_window = perf_cpu_seconds();
    g_perf.last_activity = frame_start;
  }
  perf_refresh_mode(frame_start);
  if (g_perf.last_start > 0.0) {
    g_perf.periods.push_back(float((frame_start - g_perf.last_start) * 1000.0));
  }
  g_perf.last_start = frame_start;
  const bool had_events = system->getEventManager()->getNumEvents() > 0;

  /* A size change Blender hasn't seen (rotation, or one at launch before the window was active):
   * tell it, so it never draws for the old size. */
  {
    static CGSize reported_size = CGSizeZero;
    const CGSize size = MTKView.drawableSize;
    if (system->current_active_window_ && size.width > 0.0 && size.height > 0.0 &&
        !CGSizeEqualToSize(size, reported_size))
    {
      reported_size = size;
      system->pushEvent(std::make_unique<GHOST_Event>(
          system->getMilliSeconds(), GHOST_kEventWindowSize, system->current_active_window_));
    }
  }

  /* We should always have a window... */
  if (system->current_active_window_) {

    /* If the current window has some outstanding swaps we need to
     * service them before handing control back to Blender otherwise
     * they may go missing. */
    if (system->current_active_window_->deferred_swap_buffers_count) {
      IOS_SYSTEM_LOG(@"Issuing oustanding swaps");
      system->current_active_window_->flushDeferredSwapBuffers();
      /* Make sure we get another call to draw. */
      system->current_active_window_->needsDisplayUpdate();
      return;
    }

    system->current_active_window_->beginFrame();
  }

  /* Latency: while frames are being drawn, take this frame's drawable first. The wait for a free
   * one (the display holds the others) then comes before the input and the step are handled,
   * not between them and the present, so a step isn't queued behind a waiting frame: one frame
   * less from a sculpt step to the screen (~24 -> ~16 ms at 120 Hz), the same frames.
   * `Documents/lat_early_drawable_off_<n>` "on" turns it off (comparisons). */
  static bool last_tick_drew = false;
  bool rephase = false;
  double early_wait = -1.0;
  if (g_link_drawable == nil && pre_helper_update(MTKView)) {
    /* Helper-thread drawable: take one if it's ready, without waiting. If none is ready while
     * frames are being drawn, wait for it here, before the input and the step (as the
     * early-drawable path does), not at the swap after them (a frame more latency). */
    if (g_frame_drawable == nil) {
      g_frame_drawable = pre_take(false);
      if (g_frame_drawable == nil && last_tick_drew) {
        const double wait_start = CACurrentMediaTime();
        g_frame_drawable = pre_take(true);
        g_perf_swap += CACurrentMediaTime() - wait_start;
      }
    }
  }
  else if (last_tick_drew && g_link_drawable == nil &&
           !GPU_ios_dev_switch("lat_early_drawable_off_") && !GHOST_iosSharitFrameBench())
  {
    /* (Never in a prompt frame, F7 step 3: it is off the display's phase on purpose.) */
    if (!g_in_prompt_turn && !GPU_ios_dev_switch("lat_rephase_off_") &&
        frame_phase_rephase(frame_start))
    {
      /* This tick started late: leave, so the next update starts on time (see #FramePhase). */
      rephase = true;
    }
    else {
      const double wait_start = CACurrentMediaTime();
      (void)MTKView.currentDrawable;
      early_wait = CACurrentMediaTime() - wait_start;
      g_perf_swap += early_wait;
      frame_phase_waited(early_wait, wait_start);
    }
  }

  /* Run the main loop to handle all events. */
  if (blender::C && !rephase) {
    const bool in_front = [UIApplication sharedApplication].applicationState !=
                              UIApplicationStateBackground &&
                          (ghost_ios_window_scene == nil ||
                           ghost_ios_window_scene.activationState ==
                               UISceneActivationStateForegroundActive);
    ghost_ios_loop_turn(in_front ? LOOP_TURN_MAIN : LOOP_TURN_MAIN_HIDDEN);
  }

  const bool drew = system->current_active_window_ &&
                    system->current_active_window_->deferred_swap_buffers_count > 0;
  if (system->current_active_window_) {
    const double swap_start = CACurrentMediaTime();
    system->current_active_window_->flushDeferredSwapBuffers();
    system->current_active_window_->endFrame();
    g_perf_swap += CACurrentMediaTime() - swap_start;
  }
  if (!rephase) {
    /* A re-phase leaves these: the next tick takes its drawable first, as this one would have.
     * Set after the swap, which reads #g_last_tick_drew as the tick before this one (the latency
     * log's hitches are gaps between frames drawn back to back, not pauses in drawing). */
    last_tick_drew = drew;
    g_last_tick_drew = drew;
  }

  /* Timing, and the rate: full while anything happens, 30 Hz after a second of nothing. */
  const double frame_end = CACurrentMediaTime();
  g_perf.bodies.push_back(float((frame_end - frame_start) * 1000.0));
  g_perf.draws += drew ? 1 : 0;
  if (early_wait >= 0.0) {
    g_phase.prev_work = (frame_end - frame_start) - early_wait;
    g_phase.light_streak = g_phase.prev_work <= FRAME_PHASE_LIGHT_WORK ? g_phase.light_streak + 1 :
                                                                         0;
  }
  if (had_events || drew || rephase) {
    g_perf.last_activity = frame_end;
  }
  else {
    g_perf.idle_frames++;
  }
  if (drew && !g_perf.launch_logged) {
    g_perf.launch_logged = true;
    perf_append([NSString stringWithFormat:@"launch: first frame drawn %.2f s after the process "
                                           @"started",
                                           perf_since_process_start()]);
  }
  perf_set_rate(g_perf.legacy || frame_end - g_perf.last_activity < 1.0);

  perf_flush(frame_end);

  /* Was there a request to switch windows? */
  if (system->next_active_window_ != nullptr) {
    if (system->current_active_window_) {
      system->current_active_window_->resignKeyWindow();
    }
    system->next_active_window_->makeKeyWindow();
    system->next_active_window_ = nullptr;
  }
}

- (void)mtkView:(nonnull MTKView *)view drawableSizeWillChange:(CGSize)size
{
  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());
  if (!system->current_active_window_) {
    return;
  }

  system->pushEvent(std::make_unique<GHOST_Event>(
      system->getMilliSeconds(), GHOST_kEventWindowSize, system->current_active_window_));
}

@end

namespace blender {
int GHOST_iosmain(int _argc, const char **_argv)
{
  argc = _argc;
  argv = _argv;
  @autoreleasepool {
    return UIApplicationMain(
        _argc, (char *_Nullable *)_argv, nil, NSStringFromClass([IOSAppDelegate class]));
  }
}

#ifdef WITH_IOS_PGO_GENERATE
}  // namespace blender
/* Instrumented build (profile-guided optimization): the profile goes to Documents/pgo, written
 * whenever the app leaves the foreground (an iOS app rarely exits normally). */
extern "C" void __llvm_profile_set_filename(const char *name);
extern "C" int __llvm_profile_write_file(void);
static void pgo_setup()
{
  NSString *dir = [NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES)
                       .firstObject stringByAppendingPathComponent:@"pgo"];
  [[NSFileManager defaultManager] createDirectoryAtPath:dir
                            withIntermediateDirectories:YES
                                             attributes:nil
                                                  error:nil];
  /* One file per launch: %p is the process id. */
  static char path[1024];
  snprintf(path, sizeof(path), "%s/sharit-%%p.profraw", dir.fileSystemRepresentation);
  __llvm_profile_set_filename(path);
}
namespace blender {
#endif

void GHOST_iosfinalize(bContext *CTX)
{
  C = CTX;
#ifdef WITH_IOS_PGO_GENERATE
  pgo_setup();
  [[NSNotificationCenter defaultCenter] addObserverForName:UIApplicationDidEnterBackgroundNotification
                                                    object:nil
                                                     queue:[NSOperationQueue mainQueue]
                                                usingBlock:^(NSNotification *) {
                                                  __llvm_profile_write_file();
                                                  perf_append(@"pgo: profile written");
                                                }];
#endif

  /* iOS can end a backgrounded app at any time: leaving writes a recovery copy of unsaved work.
   * The write runs just after the notification returns (the handler has to return quickly), with
   * background time asked for so iOS waits for it. */
  NSNotificationCenter *center = [NSNotificationCenter defaultCenter];
  /* The scene's notification and the app's both come (whichever first): one write per leave. */
  static double last_background = -1000.0;
  void (^entered_background)(NSNotification *) = ^(NSNotification *note) {
    const double now = CACurrentMediaTime();
    perf_append([NSString stringWithFormat:@"entered background (%@)", note.name]);
    if (now - last_background < 2.0) {
      return;
    }
    last_background = now;
                    UIApplication *app = [UIApplication sharedApplication];
                    __block UIBackgroundTaskIdentifier task = UIBackgroundTaskInvalid;
                    task = [app beginBackgroundTaskWithName:@"Save recovery copy"
                                          expirationHandler:^{
                                            [app endBackgroundTask:task];
                                            task = UIBackgroundTaskInvalid;
                                          }];
                    dispatch_async(dispatch_get_main_queue(), ^{
                      if (C) {
                        WM_ios_app_entered_background(C);
                      }
                      if (task != UIBackgroundTaskInvalid) {
                        [app endBackgroundTask:task];
                        task = UIBackgroundTaskInvalid;
                      }
                    });
  };
  [center addObserverForName:UIApplicationDidEnterBackgroundNotification
                      object:nil
                       queue:[NSOperationQueue mainQueue]
                  usingBlock:entered_background];
  [center addObserverForName:UISceneDidEnterBackgroundNotification
                      object:nil
                       queue:[NSOperationQueue mainQueue]
                  usingBlock:entered_background];
  /* Short of memory: free what can be made again, before iOS ends the app instead. */
  [center addObserverForName:UIApplicationDidReceiveMemoryWarningNotification
                      object:nil
                       queue:[NSOperationQueue mainQueue]
                  usingBlock:^(NSNotification *) {
                    perf_append(@"memory warning");
                    if (C) {
                      WM_ios_app_memory_warning(C);
                    }
                  }];
}
}  // namespace blender

#pragma mark KeyMap, mouse converters

static GHOST_TButton convertButton(int button)
{
  switch (button) {
    case 0:
      return GHOST_kButtonMaskLeft;
    case 1:
      return GHOST_kButtonMaskRight;
    case 2:
      return GHOST_kButtonMaskMiddle;
    case 3:
      return GHOST_kButtonMaskButton4;
    case 4:
      return GHOST_kButtonMaskButton5;
    case 5:
      return GHOST_kButtonMaskButton6;
    case 6:
      return GHOST_kButtonMaskButton7;
    default:
      return GHOST_kButtonMaskLeft;
  }
}

/**
 * Converts Mac raw-key codes (same for Cocoa & Carbon)
 * into GHOST key codes
 * \param rawCode: The raw physical key code
 * \param recvChar: the character ignoring modifiers (except for shift)
 * \return Ghost key code
 */
GHOST_TKey convertKey(int rawCode, unichar recvChar, uint16_t /*keyAction*/)
{
  switch (rawCode) {
      /* Numbers keys: mapped to handle some int'l keyboard (e.g. French). */
      /*
    case kVK_ISO_Section:
      return GHOST_kKeyUnknown;
    case kVK_ANSI_1:
      return GHOST_kKey1;
    case kVK_ANSI_2:
      return GHOST_kKey2;
    case kVK_ANSI_3:
      return GHOST_kKey3;
    case kVK_ANSI_4:
      return GHOST_kKey4;
    case kVK_ANSI_5:
      return GHOST_kKey5;
    case kVK_ANSI_6:
      return GHOST_kKey6;
    case kVK_ANSI_7:
      return GHOST_kKey7;
    case kVK_ANSI_8:
      return GHOST_kKey8;
    case kVK_ANSI_9:
      return GHOST_kKey9;
    case kVK_ANSI_0:
      return GHOST_kKey0;

    case kVK_ANSI_Keypad0:
      return GHOST_kKeyNumpad0;
    case kVK_ANSI_Keypad1:
      return GHOST_kKeyNumpad1;
    case kVK_ANSI_Keypad2:
      return GHOST_kKeyNumpad2;
    case kVK_ANSI_Keypad3:
      return GHOST_kKeyNumpad3;
    case kVK_ANSI_Keypad4:
      return GHOST_kKeyNumpad4;
    case kVK_ANSI_Keypad5:
      return GHOST_kKeyNumpad5;
    case kVK_ANSI_Keypad6:
      return GHOST_kKeyNumpad6;
    case kVK_ANSI_Keypad7:
      return GHOST_kKeyNumpad7;
    case kVK_ANSI_Keypad8:
      return GHOST_kKeyNumpad8;
    case kVK_ANSI_Keypad9:
      return GHOST_kKeyNumpad9;
    case kVK_ANSI_KeypadDecimal:
      return GHOST_kKeyNumpadPeriod;
    case kVK_ANSI_KeypadEnter:
      return GHOST_kKeyNumpadEnter;
    case kVK_ANSI_KeypadPlus:
      return GHOST_kKeyNumpadPlus;
    case kVK_ANSI_KeypadMinus:
      return GHOST_kKeyNumpadMinus;
    case kVK_ANSI_KeypadMultiply:
      return GHOST_kKeyNumpadAsterisk;
    case kVK_ANSI_KeypadDivide:
      return GHOST_kKeyNumpadSlash;
    case kVK_ANSI_KeypadClear:
      return GHOST_kKeyUnknown;

    case kVK_F1:
      return GHOST_kKeyF1;
    case kVK_F2:
      return GHOST_kKeyF2;

    case kVK_F3:
      return GHOST_kKeyF3;
    case kVK_F4:
      return GHOST_kKeyF4;
    case kVK_F5:
      return GHOST_kKeyF5;
    case kVK_F6:
      return GHOST_kKeyF6;
    case kVK_F7:
      return GHOST_kKeyF7;
    case kVK_F8:
      return GHOST_kKeyF8;
    case kVK_F9:
      return GHOST_kKeyF9;
    case kVK_F10:
      return GHOST_kKeyF10;
    case kVK_F11:
      return GHOST_kKeyF11;
    case kVK_F12:
      return GHOST_kKeyF12;
    case kVK_F13:
      return GHOST_kKeyF13;
    case kVK_F14:
      return GHOST_kKeyF14;
    case kVK_F15:
      return GHOST_kKeyF15;
    case kVK_F16:
      return GHOST_kKeyF16;
    case kVK_F17:
      return GHOST_kKeyF17;
    case kVK_F18:
      return GHOST_kKeyF18;
    case kVK_F19:
      return GHOST_kKeyF19;
    case kVK_F20:
      return GHOST_kKeyF20;

    case kVK_UpArrow:
      return GHOST_kKeyUpArrow;
    case kVK_DownArrow:
      return GHOST_kKeyDownArrow;
    case kVK_LeftArrow:
      return GHOST_kKeyLeftArrow;
    case kVK_RightArrow:
      return GHOST_kKeyRightArrow;

    case kVK_Return:
      return GHOST_kKeyEnter;
    case kVK_Delete:
      return GHOST_kKeyBackSpace;
    case kVK_ForwardDelete:
      return GHOST_kKeyDelete;
    case kVK_Escape:
      return GHOST_kKeyEsc;
    case kVK_Tab:
      return GHOST_kKeyTab;
    case kVK_Space:
      return GHOST_kKeySpace;

    case kVK_Home:
      return GHOST_kKeyHome;
    case kVK_End:
      return GHOST_kKeyEnd;
    case kVK_PageUp:
      return GHOST_kKeyUpPage;
    case kVK_PageDown:
      return GHOST_kKeyDownPage;

       */

    default: {
      /* Alphanumerical or punctuation key that is remappable in int'l keyboards. */
      if ((recvChar >= 'A') && (recvChar <= 'Z')) {
        return (GHOST_TKey)(recvChar - 'A' + GHOST_kKeyA);
      }
      else if ((recvChar >= 'a') && (recvChar <= 'z')) {
        return (GHOST_TKey)(recvChar - 'a' + GHOST_kKeyA);
      }
      else {

        switch (recvChar) {
          case '-':
            return GHOST_kKeyMinus;
          case '+':
            return GHOST_kKeyPlus;
          case '=':
            return GHOST_kKeyEqual;
          case ',':
            return GHOST_kKeyComma;
          case '.':
            return GHOST_kKeyPeriod;
          case '/':
            return GHOST_kKeySlash;
          case ';':
            return GHOST_kKeySemicolon;
          case '\'':
            return GHOST_kKeyQuote;
          case '\\':
            return GHOST_kKeyBackslash;
          case '[':
            return GHOST_kKeyLeftBracket;
          case ']':
            return GHOST_kKeyRightBracket;
          case '`':
            return GHOST_kKeyAccentGrave;
          default:
            return GHOST_kKeyUnknown;
        }
      }
    }
  }
  return GHOST_kKeyUnknown;
}

#pragma mark Utility functions

#define FIRSTFILEBUFLG 512
static bool g_hasFirstFile = false;
static char g_firstFileBuf[512];

extern "C" int GHOST_HACK_getFirstFile(char buf[FIRSTFILEBUFLG])
{
  if (g_hasFirstFile) {
    strncpy(buf, g_firstFileBuf, FIRSTFILEBUFLG - 1);
    buf[FIRSTFILEBUFLG - 1] = '\0';
    return 1;
  }
  else {
    return 0;
  }
}

#pragma mark initialization/finalization

GHOST_SystemIOS::GHOST_SystemIOS()
{
  int mib[2];
  struct timeval boottime;
  size_t len;
  char *rstring = NULL;

  modifier_mask_ = 0;
  outside_loop_event_processed_ = false;
  need_delayed_application_become_active_event_processing_ = false;

  /* TODO: sysctl likely should be replaced with another approach. */
  mib[0] = CTL_KERN;
  mib[1] = KERN_BOOTTIME;
  len = sizeof(struct timeval);

  sysctl(mib, 2, &boottime, &len, NULL, 0);
  m_start_time = ((boottime.tv_sec * 1000) + (boottime.tv_usec / 1000));

  /* Detect multi-touch track-pad. */
  mib[0] = CTL_HW;
  mib[1] = HW_MODEL;
  sysctl(mib, 2, NULL, &len, NULL, 0);
  rstring = (char *)malloc(len);
  sysctl(mib, 2, rstring, &len, NULL, 0);

  free(rstring);
  rstring = NULL;

  ignore_window_sized_message_ = false;
  ignore_momentum_scroll_ = false;
  multi_touch_scroll_ = false;
  last_warp_timestamp_ = 0;
}

GHOST_SystemIOS::~GHOST_SystemIOS() {}

/* -------------------------------------------------------------------- */
/** \name Hang watchdog (development)
 *
 * A background thread posts a block to the main queue every 2 s. If one hasn't run 10 s later,
 * the main thread is stuck: every thread's stack (frame pointer walk) goes to
 * `Documents/hang_backtrace.log` as "image offset" lines (symbolize with `atos`), once per run.
 * \{ */

static mach_port_t g_main_mach_thread = MACH_PORT_NULL;
static std::atomic<double> g_main_heartbeat{0.0};

static void hang_write_thread_stack(FILE *f, const thread_act_t thread, const bool is_main)
{
  arm_thread_state64_t state;
  mach_msg_type_number_t count = ARM_THREAD_STATE64_COUNT;
  if (thread_get_state(thread, ARM_THREAD_STATE64, thread_state_t(&state), &count) != KERN_SUCCESS) {
    return;
  }
  constexpr uint64_t addr_mask = 0x0000000FFFFFFFFFull;
  uint64_t pcs[64];
  int n = 0;
  pcs[n++] = arm_thread_state64_get_pc(state) & addr_mask;
  pcs[n++] = arm_thread_state64_get_lr(state) & addr_mask;
  uint64_t fp = arm_thread_state64_get_fp(state) & addr_mask;
  while (fp != 0 && (fp & 7) == 0 && n < 64) {
    vm_size_t got = 0;
    uint64_t frame[2];
    if (vm_read_overwrite(mach_task_self(), vm_address_t(fp), sizeof(frame), vm_address_t(frame),
                          &got) != KERN_SUCCESS ||
        got != sizeof(frame))
    {
      break;
    }
    const uint64_t next = frame[0] & addr_mask;
    if (frame[1] == 0) {
      break;
    }
    pcs[n++] = frame[1] & addr_mask;
    if (next <= fp) {
      break;
    }
    fp = next;
  }
  fprintf(f, "thread %u%s\n", unsigned(thread), is_main ? " (main)" : "");
  for (int i = 0; i < n; i++) {
    Dl_info info;
    if (dladdr(reinterpret_cast<void *>(pcs[i]), &info) && info.dli_fname) {
      const char *slash = strrchr(info.dli_fname, '/');
      fprintf(f,
              "  %s 0x%llx %s\n",
              slash ? slash + 1 : info.dli_fname,
              (unsigned long long)(pcs[i] - uint64_t(info.dli_fbase)),
              info.dli_sname ? info.dli_sname : "");
    }
    else {
      fprintf(f, "  ? 0x%llx\n", (unsigned long long)pcs[i]);
    }
  }
}

static void hang_dump_all_threads_to(const char *name)
{
  @autoreleasepool {
    NSString *docs = [NSSearchPathForDirectoriesInDomains(
        NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
    NSString *path = [docs stringByAppendingPathComponent:@(name)];
    FILE *f = fopen(path.fileSystemRepresentation, "w");
    if (!f) {
      return;
    }
    fprintf(f, "main thread stuck for %.1f s\n", CACurrentMediaTime() - g_main_heartbeat.load());
    thread_act_array_t threads = nullptr;
    mach_msg_type_number_t threads_num = 0;
    if (task_threads(mach_task_self(), &threads, &threads_num) == KERN_SUCCESS) {
      const thread_act_t self = mach_thread_self();
      for (mach_msg_type_number_t i = 0; i < threads_num; i++) {
        if (threads[i] == self) {
          continue;
        }
        if (thread_suspend(threads[i]) == KERN_SUCCESS) {
          hang_write_thread_stack(f, threads[i], threads[i] == g_main_mach_thread);
          thread_resume(threads[i]);
        }
      }
      mach_port_deallocate(mach_task_self(), self);
      for (mach_msg_type_number_t i = 0; i < threads_num; i++) {
        mach_port_deallocate(mach_task_self(), threads[i]);
      }
      vm_deallocate(mach_task_self(), vm_address_t(threads), threads_num * sizeof(thread_act_t));
    }
    fclose(f);
  }
}

static void hang_dump_all_threads()
{
  hang_dump_all_threads_to("hang_backtrace.log");
}

static void hang_watchdog_start()
{
  g_main_mach_thread = mach_thread_self();
  g_main_heartbeat = CACurrentMediaTime();
  std::thread([]() {
    bool dumped = false;
    while (!dumped) {
      std::this_thread::sleep_for(std::chrono::seconds(2));
      dispatch_async(dispatch_get_main_queue(), ^{
        g_main_heartbeat = CACurrentMediaTime();
      });
      const double now = CACurrentMediaTime();
      if (now - g_main_heartbeat.load() > 10.0) {
        hang_dump_all_threads();
        dumped = true;
      }
      else if (now - g_main_heartbeat.load() < 4.0 && g_last_draw_time.load() > 0.0 &&
               now - g_last_draw_time.load() > 10.0)
      {
        /* The main thread answers but the view stopped running frames (Blender's loop runs in
         * them): log why it might have stopped. */
        dumped = true;
        dispatch_async(dispatch_get_main_queue(), ^{
          @autoreleasepool {
            MTKView *view = g_perf.view;
            UIApplicationState app_state = [UIApplication sharedApplication].applicationState;
            NSMutableString *text = [NSMutableString
                stringWithFormat:@"no frame for %.1f s, main thread answers\n"
                                 @"view %p paused %d enableSetNeedsDisplay %d hidden %d window %p "
                                 @"fps %ld drawable size %.0fx%.0f, app state %ld\n",
                                 CACurrentMediaTime() - g_last_draw_time.load(),
                                 view,
                                 int(view.paused),
                                 int(view.enableSetNeedsDisplay),
                                 int(view.hidden),
                                 view.window,
                                 long(view.preferredFramesPerSecond),
                                 view.drawableSize.width,
                                 view.drawableSize.height,
                                 long(app_state)];
            [text appendString:[[NSThread callStackSymbols] componentsJoinedByString:@"\n"]];
            NSString *docs = [NSSearchPathForDirectoriesInDomains(
                NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
            [text writeToFile:[docs stringByAppendingPathComponent:@"hang_backtrace.log"]
                   atomically:YES
                     encoding:NSUTF8StringEncoding
                        error:nil];
          }
        });
        /* The other threads too (Metal's, the drawable's). */
        std::this_thread::sleep_for(std::chrono::milliseconds(500));
        hang_dump_all_threads_to("hang_threads.log");
      }
    }
  }).detach();
}

/** \} */

GHOST_TSuccess GHOST_SystemIOS::init()
{
  GHOST_TSuccess success = GHOST_System::init();
  if (success) {
    hang_watchdog_start();

#ifdef WITH_INPUT_NDOF
    m_ndofManager = new GHOST_NDOFManagerCocoa(*this);
#endif
  }
  return success;
}

#pragma mark window management

uint64_t GHOST_SystemIOS::getMilliSeconds() const
{
  struct timeval currentTime;

  gettimeofday(&currentTime, NULL);
  return ((currentTime.tv_sec * 1000) + (currentTime.tv_usec / 1000) - m_start_time);
}

uint8_t GHOST_SystemIOS::getNumDisplays() const
{
  return 1;
}

void GHOST_SystemIOS::getMainDisplayDimensions(uint32_t &width, uint32_t &height) const
{
  CGRect screenRect = [[UIScreen mainScreen] bounds];
  CGFloat scaling_fac = [UIScreen mainScreen].scale;
  CGFloat screenWidth = screenRect.size.width * scaling_fac;
  CGFloat screenHeight = screenRect.size.height * scaling_fac;
  /* The window's drawable follows the interface orientation; the main screen's bounds may not. */
  if (current_active_window_) {
    const CGSize native = current_active_window_->getNativeWindowSize();
    if (native.width > 0.0 && native.height > 0.0) {
      screenWidth = native.width;
      screenHeight = native.height;
    }
  }

  if (screenWidth <= 0 || screenHeight <= 0) {
    GHOST_ASSERT(false, "Negative or null display dimmensions");
    screenWidth = 2532;
    screenHeight = 1170;
  }

  width = screenWidth;
  height = screenHeight;
}

void GHOST_SystemIOS::getAllDisplayDimensions(uint32_t &width, uint32_t &height) const
{
  /* TOOD: iOS passthrough. */
  getMainDisplayDimensions(width, height);
}

GHOST_IWindow *GHOST_SystemIOS::createWindow(const char *title,
                                             int32_t /*left*/,
                                             int32_t /*top*/,
                                             uint32_t /*width*/,
                                             uint32_t /*height*/,
                                             GHOST_TWindowState state,
                                             GHOST_GPUSettings gpu_settings,
                                             const bool /*exclusive*/,
                                             const bool is_dialog,
                                             const GHOST_IWindow *parent_window)
{
  const GHOST_ContextParams context_params = GHOST_CONTEXT_PARAMS_FROM_GPU_SETTINGS(gpu_settings);
  GHOST_IWindow *window = nullptr;
  @autoreleasepool {

    /* Create window at native size. */
    CGRect bounds = [[UIScreen mainScreen] bounds];

    window = (GHOST_IWindow *)new GHOST_WindowIOS(this,
                                                  title,
                                                  (int)bounds.origin.x,
                                                  (int)bounds.origin.y,
                                                  (unsigned int)bounds.size.width,
                                                  (unsigned int)bounds.size.height,
                                                  state,
                                                  gpu_settings.context_type,
                                                  context_params,
                                                  is_dialog,
                                                  (GHOST_WindowIOS *)parent_window);

    if (window->getValid()) {
      // Store the pointer to the window
      GHOST_ASSERT(window_manager_, "m_windowManager not initialized");
      window_manager_->addWindow(window);
      window_manager_->setActiveWindow(window);
      pushEvent(
          std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowActivate, window));
      pushEvent(std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowSize, window));
    }
    else {
      GHOST_PRINT("GHOST_SystemIOS::createWindow(): window invalid\n");
      delete window;
      window = nullptr;
    }
  }
  return window;
}

GHOST_TSuccess GHOST_SystemIOS::disposeWindow(GHOST_IWindow *window)
{
  const GHOST_TSuccess success = GHOST_System::disposeWindow(window);
  if (success != GHOST_kSuccess || window_manager_->getActiveWindow() != nullptr) {
    return success;
  }
  /* The window that had the focus is gone (#GHOST_WindowManager::removeWindow makes none active):
   * the focus goes to the main window (the first that isn't a dialog), and Blender is told
   * (#GHOST_kEventWindowActivate, which also matches Blender's held modifiers to GHOST's). Until
   * then, keys and the puck's latched keys went nowhere: Preferences closed, a latched Shift
   * didn't reach the next tap in the 3D view (12-04). */
  GHOST_IWindow *next = nullptr;
  for (GHOST_IWindow *candidate : window_manager_->getWindows()) {
    if (!candidate->isDialog()) {
      next = candidate;
      break;
    }
    if (next == nullptr) {
      next = candidate;
    }
  }
  if (next != nullptr) {
    focusWindow(static_cast<GHOST_WindowIOS *>(next));
  }
  return success;
}

/**
 * Create a new offscreen context.
 * Never explicitly delete the context, use #disposeContext() instead.
 * \return The new context (or 0 if creation failed).
 */
GHOST_IContext *GHOST_SystemIOS::createOffscreenContext(GHOST_GPUSettings gpu_settings)
{
  const GHOST_ContextParams context_params_offscreen =
      GHOST_CONTEXT_PARAMS_FROM_GPU_SETTINGS_OFFSCREEN(gpu_settings);

  GHOST_Context *context = new GHOST_ContextIOS(context_params_offscreen, nullptr, nullptr);
  if (context->initializeDrawingContext()) {
    return context;
  }

  delete context;
  return nullptr;
}

/**
 * Dispose of a context.
 * \param context: Pointer to the context to be disposed.
 * \return Indication of success.
 */
GHOST_TSuccess GHOST_SystemIOS::disposeContext(GHOST_IContext *context)
{
  delete context;

  return GHOST_kSuccess;
}

/**
 * \note : returns 0,0 on ios as no cursor is present.
 * TODO: If external mouse or trackpad is connected, we can query cursor position.
 */
GHOST_TSuccess GHOST_SystemIOS::getCursorPosition(int32_t & /*x*/, int32_t & /*y*/) const
{
  /* SHARiT: there is no cursor to ask on a touch screen. This answered "success" without setting
   * x and y, so the window manager copied whatever was in memory into the window's cursor
   * (`wm_window_update_eventstate`, at every window activation), and a tool that goes on from
   * the cursor's place got a point far outside the window. Failure keeps the place of the last
   * touch, which every caller takes as "not known". */
  return GHOST_kFailure;
}

/**
 * \note : expect Cocoa screen coordinates
 * TODO: If external mouse or trackpad is connected, we can set cursor position.
 */
GHOST_TSuccess GHOST_SystemIOS::setCursorPosition(int32_t x, int32_t y)
{
  GHOST_WindowIOS *window = (GHOST_WindowIOS *)window_manager_->getActiveWindow();
  if (!window)
    return GHOST_kFailure;

  pushEvent(std::make_unique<GHOST_EventCursor>(
      getMilliSeconds(), GHOST_kEventCursorMove, window, x, y, window->getTabletData()));
  outside_loop_event_processed_ = true;

  return GHOST_kSuccess;
}

GHOST_TSuccess GHOST_SystemIOS::setMouseCursorPosition(int32_t /*x*/, int32_t /*y*/)
{
  /* iOS Passthrough. */
  GHOST_WindowIOS *window = (GHOST_WindowIOS *)window_manager_->getActiveWindow();
  if (!window)
    return GHOST_kFailure;
  GHOST_ASSERT(FALSE, "GHOST_SystemIOS::setMouseCursorPosition unsupported on iOS");
  return GHOST_kSuccess;
}

/** Shift, Ctrl and Alt as GHOST holds them for the puck and the game controllers
 * (#GHOST_ISystem::setGamepadModifierKeys). */
static bool g_gamepad_modifiers_held[3] = {false, false, false};

GHOST_TSuccess GHOST_SystemIOS::getModifierKeys(GHOST_ModifierKeys &keys) const
{
  /* The held keys GHOST pushed (the puck's, a controller's): Blender asks for them when a window
   * becomes active (`wm_window_update_eventstate_modifiers`) and would otherwise let go of a
   * latched Shift there. */
  keys.set(GHOST_kModifierKeyLeftShift, g_gamepad_modifiers_held[0]);
  keys.set(GHOST_kModifierKeyLeftControl, g_gamepad_modifiers_held[1]);
  keys.set(GHOST_kModifierKeyLeftAlt, g_gamepad_modifiers_held[2]);
  return GHOST_kSuccess;
}

GHOST_TSuccess GHOST_SystemIOS::getButtons(GHOST_Buttons & /*buttons*/) const
{
  /* iOS Passthrough. */
  return GHOST_kSuccess;
}
GHOST_TCapabilityFlag GHOST_SystemIOS::getCapabilities() const
{
  return GHOST_TCapabilityFlag(GHOST_kCapabilityGPUReadFrontBuffer);
}

#pragma mark Event handlers

/**
 * The event queue polling function
 */
bool GHOST_SystemIOS::processEvents(bool /*waitForEvent*/)
{
  /*
   Touch screen events are being processed through the UIView interactions
   We may need some additional code here to handle key presses if an external keybaord
   is attached
   */
  return true;
}

GHOST_TSuccess GHOST_SystemIOS::handleApplicationBecomeActiveEvent()
{
  modifier_mask_ = 0;

  outside_loop_event_processed_ = true;
  return GHOST_kSuccess;
}

bool GHOST_SystemIOS::hasDialogWindow()
{
  for (GHOST_IWindow *iwindow : window_manager_->getWindows()) {
    GHOST_WindowIOS *window = (GHOST_WindowIOS *)iwindow;
    if (window->isDialog()) {
      return true;
    }
  }
  return false;
}

void GHOST_SystemIOS::notifyExternalEventProcessed()
{
  outside_loop_event_processed_ = true;
}

void GHOST_SystemIOS::focusWindow(GHOST_WindowIOS *window)
{
  if (window == nullptr || !validWindow(window)) {
    return;
  }
  GHOST_IWindow *active = window_manager_->getActiveWindow();
  if (active == window) {
    return;
  }
  if (active != nullptr && validWindow(active)) {
    handleWindowEvent(GHOST_kEventWindowDeactivate, static_cast<GHOST_WindowIOS *>(active));
  }
  handleWindowEvent(GHOST_kEventWindowActivate, window);
}

GHOST_WindowIOS *GHOST_SystemIOS::windowForMetalView(void *view)
{
  for (GHOST_IWindow *iwindow : window_manager_->getWindows()) {
    GHOST_WindowIOS *window = static_cast<GHOST_WindowIOS *>(iwindow);
    if ((__bridge void *)window->getMetalView() == view) {
      return window;
    }
  }
  return nullptr;
}

GHOST_TSuccess GHOST_SystemIOS::handleWindowEvent(GHOST_TEventType eventType,
                                                  GHOST_WindowIOS *window)
{
  if (!validWindow(window)) {
    return GHOST_kFailure;
  }
  switch (eventType) {
    case GHOST_kEventWindowClose:
      pushEvent(std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowClose, window));
      break;
    case GHOST_kEventWindowActivate:
      window_manager_->setActiveWindow(window);
      window->loadCursor(window->getCursorVisibility(), window->getCursorShape());
      pushEvent(
          std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowActivate, window));
      break;
    case GHOST_kEventWindowDeactivate:
      window_manager_->setWindowInactive(window);
      pushEvent(
          std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowDeactivate, window));
      break;
    case GHOST_kEventWindowUpdate:
      if (native_pixel_) {
        window->setNativePixelSize();
        pushEvent(std::make_unique<GHOST_Event>(
            getMilliSeconds(), GHOST_kEventNativeResolutionChange, window));
      }
      pushEvent(
          std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowUpdate, window));
      break;
    case GHOST_kEventWindowMove:
      pushEvent(std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowMove, window));
      break;
    case GHOST_kEventWindowSize:
      if (!ignore_window_sized_message_) {
        // Enforce only one resize message per event loop
        // (coalescing all the live resize messages)
        window->updateDrawingContext();
        pushEvent(
            std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventWindowSize, window));
        // Mouse up event is trapped by the resizing event loop,
        // so send it anyway to the window manager.
        pushEvent(std::make_unique<GHOST_EventButton>(getMilliSeconds(),
                                                      GHOST_kEventButtonUp,
                                                      window,
                                                      GHOST_kButtonMaskLeft,
                                                      GHOST_TABLET_DATA_NONE));
      }
      break;
    case GHOST_kEventNativeResolutionChange:

      if (native_pixel_) {
        pushEvent(std::make_unique<GHOST_Event>(
            getMilliSeconds(), GHOST_kEventNativeResolutionChange, window));
      }

    default:
      return GHOST_kFailure;
      break;
  }

  outside_loop_event_processed_ = true;

  return GHOST_kSuccess;
}

GHOST_TSuccess GHOST_SystemIOS::popupOnScreenKeyboard(
    GHOST_IWindow *window, const GHOST_KeyboardProperties &keyboard_properties)
{
  if (!validWindow((GHOST_IWindow *)window)) {
    return GHOST_kFailure;
  }
  GHOST_WindowIOS *windowIOS = (GHOST_WindowIOS *)window;
  return windowIOS->popupOnscreenKeyboard(keyboard_properties);
}

GHOST_TSuccess GHOST_SystemIOS::hideOnScreenKeyboard(GHOST_IWindow *window)
{
  if (!validWindow((GHOST_IWindow *)window)) {
    return GHOST_kFailure;
  }

  GHOST_WindowIOS *windowIOS = (GHOST_WindowIOS *)window;

  return windowIOS->hideOnscreenKeyboard();
}

const char *GHOST_SystemIOS::getKeyboardInput(GHOST_IWindow *window)
{
  if (!validWindow((GHOST_IWindow *)window)) {
    return nullptr;
  }

  GHOST_WindowIOS *windowIOS = (GHOST_WindowIOS *)window;

  return windowIOS->getLastKeyboardString();
}

/* Files outside the app's own folders (SHARiT, S8). A file or folder the user picks in the
 * system's document picker is security-scoped: its access is taken once and kept for the
 * session (a file opened from outside must stay writable for Save), and a bookmark of it is
 * kept, by path, so the same path can be reached again after a relaunch (Recent Files) without
 * a picker. A path with no bookmark of its own is reached through the nearest folder that has
 * one (a file saved into a folder the user chose). A path under the app's own container gets
 * neither: it needs no scope, it changes with every install, and it would use up the bookmarks.
 *
 * Main thread only: the table and the user defaults are read and written without a lock (the
 * document picker's delegate and Blender's file read both run there). */
static NSString *const k_file_bookmarks = @"sharit.files.bookmarks";   /* path -> bookmark data */
static NSString *const k_file_bookmark_order = @"sharit.files.bookmark_order"; /* newest last */
static NSString *const k_file_known = @"sharit.files.known";           /* paths ever picked */
static const NSUInteger k_file_bookmarks_max = 60;
static const NSUInteger k_file_known_max = 300;
/** Path -> the URL whose access is held (taken once per path). */
static NSMutableDictionary<NSString *, NSURL *> *g_file_access_held = nil;
/** Development: paths under the container that count as outside it (a check can't put a file
 * outside the app). */
static NSMutableSet<NSString *> *g_file_dev_outside = nil;

/** Under the app's own container (no scope needed, no bookmark kept). */
static bool file_in_container(NSString *path)
{
  if ([g_file_dev_outside containsObject:path]) {
    return false;
  }
  NSString *home = NSHomeDirectory();
  return home.length > 1 && ([path hasPrefix:[home stringByAppendingString:@"/"]] ||
                             [path hasPrefix:[[@"/private" stringByAppendingString:home]
                                                 stringByAppendingString:@"/"]]);
}

/** The held URL that covers `path`: its own, or a folder's above it. */
static NSURL *file_access_held_for(NSString *path)
{
  for (NSString *p = path; p.length > 1; p = p.stringByDeletingLastPathComponent) {
    if (NSURL *url = g_file_access_held[p]) {
      return url;
    }
  }
  return nil;
}

static void file_access_hold(NSString *path, NSURL *url)
{
  if (g_file_access_held == nil) {
    g_file_access_held = [[NSMutableDictionary alloc] init];
  }
  g_file_access_held[path] = url;
}

static void file_bookmark_store(NSString *path, NSData *data)
{
  NSUserDefaults *defaults = NSUserDefaults.standardUserDefaults;
  /* (This file is built with manual retain: the copies are let go by the pool.) */
  NSMutableDictionary *bookmarks = [[([defaults dictionaryForKey:k_file_bookmarks] ?: @{}) mutableCopy]
      autorelease];
  NSMutableArray *order = [[([defaults arrayForKey:k_file_bookmark_order] ?: @[]) mutableCopy] autorelease];
  NSMutableArray *known = [[([defaults arrayForKey:k_file_known] ?: @[]) mutableCopy] autorelease];
  bookmarks[path] = data;
  [order removeObject:path];
  [order addObject:path];
  while (order.count > k_file_bookmarks_max) {
    [bookmarks removeObjectForKey:order.firstObject];
    [order removeObjectAtIndex:0];
  }
  [known removeObject:path];
  [known addObject:path];
  while (known.count > k_file_known_max) {
    [known removeObjectAtIndex:0];
  }
  [defaults setObject:bookmarks forKey:k_file_bookmarks];
  [defaults setObject:order forKey:k_file_bookmark_order];
  [defaults setObject:known forKey:k_file_known];
}

/** The access to `path` taken through a kept bookmark (its own, else the nearest folder's), and
 * held; a bookmark the system calls stale is renewed. False without a bookmark that resolves. */
static bool file_access_take_bookmarked(NSString *path)
{
  NSDictionary *bookmarks = [NSUserDefaults.standardUserDefaults dictionaryForKey:k_file_bookmarks];
  for (NSString *p = path; p.length > 1; p = p.stringByDeletingLastPathComponent) {
    NSData *data = bookmarks[p];
    if (![data isKindOfClass:NSData.class]) {
      continue;
    }
    BOOL stale = NO;
    NSURL *url = [NSURL URLByResolvingBookmarkData:data
                                           options:0
                                     relativeToURL:nil
                               bookmarkDataIsStale:&stale
                                             error:nil];
    if (url == nil || ![url startAccessingSecurityScopedResource]) {
      continue;
    }
    file_access_hold(p, url);
    if (stale) {
      if (NSData *fresh = [url bookmarkDataWithOptions:0
                        includingResourceValuesForKeys:nil
                                         relativeToURL:nil
                                                 error:nil])
      {
        file_bookmark_store(p, fresh);
      }
    }
    return true;
  }
  return false;
}

/** A file or folder the user just picked (`nsurl`: an `NSURL *`, borrowed): its access taken,
 * unless that path's is held already, and kept; its bookmark kept. */
extern "C" void GHOST_iosFileAccessKeep(void *nsurl)
{
  @autoreleasepool {
    NSURL *url = (__bridge NSURL *)nsurl;
    NSString *path = url.path;
    if (path.length == 0 || file_in_container(path)) {
      return;
    }
    if (g_file_access_held[path] == nil && [url startAccessingSecurityScopedResource]) {
      file_access_hold(path, url);
    }
    if (NSData *data = [url bookmarkDataWithOptions:0
                     includingResourceValuesForKeys:nil
                                      relativeToURL:nil
                                              error:nil])
    {
      file_bookmark_store(path, data);
    }
  }
}

/** Development: `filepath`, under the container, counts as outside it from now on (this run). */
extern "C" void GHOST_iosFileAccessDevOutside(const char *filepath)
{
  @autoreleasepool {
    NSString *path = filepath ? [NSString stringWithUTF8String:filepath] : nil;
    if (path.length == 0) {
      return;
    }
    if (g_file_dev_outside == nil) {
      g_file_dev_outside = [[NSMutableSet alloc] init];
    }
    [g_file_dev_outside addObject:path];
  }
}

/** The user picked this path before (it has or had a bookmark). */
extern "C" bool GHOST_iosFileAccessKnown(const char *filepath)
{
  @autoreleasepool {
    /* (A path that isn't UTF-8 gives no string: not known.) */
    NSString *path = filepath ? [NSString stringWithUTF8String:filepath] : nil;
    if (path.length == 0) {
      return false;
    }
    return [[NSUserDefaults.standardUserDefaults arrayForKey:k_file_known] containsObject:path];
  }
}

/** Development: a path's bookmark and its place among the paths ever picked taken out again (a
 * check's own file). */
extern "C" void GHOST_iosFileAccessForget(const char *filepath)
{
  @autoreleasepool {
    NSString *path = filepath ? [NSString stringWithUTF8String:filepath] : nil;
    if (path.length == 0) {
      return;
    }
    NSUserDefaults *defaults = NSUserDefaults.standardUserDefaults;
    NSMutableDictionary *bookmarks = [[([defaults dictionaryForKey:k_file_bookmarks] ?: @{}) mutableCopy]
        autorelease];
    NSMutableArray *order = [[([defaults arrayForKey:k_file_bookmark_order] ?: @[]) mutableCopy] autorelease];
    NSMutableArray *known = [[([defaults arrayForKey:k_file_known] ?: @[]) mutableCopy] autorelease];
    [bookmarks removeObjectForKey:path];
    [order removeObject:path];
    [known removeObject:path];
    [defaults setObject:bookmarks forKey:k_file_bookmarks];
    [defaults setObject:order forKey:k_file_bookmark_order];
    [defaults setObject:known forKey:k_file_known];
    [g_file_dev_outside removeObject:path];
  }
}

/** Development: how many paths' access is held, and how many bookmarks are kept. */
extern "C" void GHOST_iosFileAccessCounts(int *r_held, int *r_bookmarks)
{
  @autoreleasepool {
    *r_held = int(g_file_access_held.count);
    *r_bookmarks = int([NSUserDefaults.standardUserDefaults dictionaryForKey:k_file_bookmarks].count);
  }
}

GHOST_TSuccess GHOST_SystemIOS::startSecurityScopedFileAccess(const char *filepath)
{
  /* (Blender's file read can run with no pool open; the table retains the URLs it holds.) */
  @autoreleasepool {
    /* A path that isn't UTF-8 gives no string, and a file URL can't be made from none. */
    NSString *path = filepath ? [NSString stringWithUTF8String:filepath] : nil;
    if (path.length == 0) {
      return GHOST_kFailure;
    }
    /* Held already (picked this session, or taken by an earlier read), or reached through a
     * kept bookmark: once per path, and kept. */
    if (!file_in_container(path) &&
        (file_access_held_for(path) != nil || file_access_take_bookmarked(path)))
    {
      return GHOST_kSuccess;
    }
    NSURL *url = [NSURL fileURLWithPath:path];
    BOOL success = [url startAccessingSecurityScopedResource];

    return success ? GHOST_kSuccess : GHOST_kFailure;
  }
}

GHOST_TSuccess GHOST_SystemIOS::stopSecurityScopedFileAccess(const char *filepath)
{
  @autoreleasepool {
    NSString *path = filepath ? [NSString stringWithUTF8String:filepath] : nil;
    if (path.length == 0) {
      return GHOST_kFailure;
    }
    /* (An access held for the session stays: the file is saved in place later.) */
    if (file_access_held_for(path) != nil) {
      return GHOST_kSuccess;
    }
    NSURL *url = [NSURL fileURLWithPath:path];
    [url stopAccessingSecurityScopedResource];

    return GHOST_kSuccess;
  }
}

// Note: called from NSWindow subclass
GHOST_TSuccess GHOST_SystemIOS::handleDraggingEvent(GHOST_TEventType eventType,
                                                    GHOST_TDragnDropTypes draggedObjectType,
                                                    GHOST_WindowIOS *window,
                                                    int mouseX,
                                                    int mouseY,
                                                    void *data)
{
  if (!validWindow((GHOST_IWindow *)window)) {
    return GHOST_kFailure;
  }
  switch (eventType) {
    case GHOST_kEventDraggingEntered:
    case GHOST_kEventDraggingUpdated:
    case GHOST_kEventDraggingExited:
      window->clientToScreenIntern(mouseX, mouseY, mouseX, mouseY);
      pushEvent(std::make_unique<GHOST_EventDragnDrop>(
          getMilliSeconds(), eventType, draggedObjectType, window, mouseX, mouseY, nullptr));
      break;

    case GHOST_kEventDraggingDropDone: {
      uint8_t *temp_buff;
      GHOST_TStringArray *strArray;
      NSArray *droppedArray;
      size_t pastedTextSize;
      NSString *droppedStr;
      GHOST_TDragnDropDataPtr eventData;
      int i;

      if (!data)
        return GHOST_kFailure;

      switch (draggedObjectType) {
        case GHOST_kDragnDropTypeFilenames:
          droppedArray = (NSArray *)data;

          strArray = (GHOST_TStringArray *)malloc(sizeof(GHOST_TStringArray));
          if (!strArray)
            return GHOST_kFailure;

          strArray->count = [droppedArray count];
          if (strArray->count == 0) {
            free(strArray);
            return GHOST_kFailure;
          }

          strArray->strings = (uint8_t **)malloc(strArray->count * sizeof(uint8_t *));

          for (i = 0; i < strArray->count; i++) {
            droppedStr = [droppedArray objectAtIndex:i];

            pastedTextSize = [droppedStr lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
            temp_buff = (uint8_t *)malloc(pastedTextSize + 1);

            if (!temp_buff) {
              strArray->count = i;
              break;
            }

            strncpy((char *)temp_buff,
                    [droppedStr cStringUsingEncoding:NSUTF8StringEncoding],
                    pastedTextSize);
            temp_buff[pastedTextSize] = '\0';

            strArray->strings[i] = temp_buff;
          }

          eventData = static_cast<GHOST_TDragnDropDataPtr>(strArray);
          break;

        case GHOST_kDragnDropTypeString:
          droppedStr = (NSString *)data;
          pastedTextSize = [droppedStr lengthOfBytesUsingEncoding:NSUTF8StringEncoding];

          temp_buff = (uint8_t *)malloc(pastedTextSize + 1);

          if (temp_buff == NULL) {
            return GHOST_kFailure;
          }

          strncpy((char *)temp_buff,
                  [droppedStr cStringUsingEncoding:NSUTF8StringEncoding],
                  pastedTextSize);

          temp_buff[pastedTextSize] = '\0';

          eventData = static_cast<GHOST_TDragnDropDataPtr>(temp_buff);
          break;

        case GHOST_kDragnDropTypeBitmap: {
          /* Unsupported iOS. */
          return GHOST_kFailure;
          break;
        }
        default:
          return GHOST_kFailure;
          break;
      }

      pushEvent(std::make_unique<GHOST_EventDragnDrop>(
          getMilliSeconds(), eventType, draggedObjectType, window, mouseX, mouseY, eventData));

      break;
    }
    default:
      return GHOST_kFailure;
  }
  outside_loop_event_processed_ = true;
  return GHOST_kSuccess;
}

void GHOST_SystemIOS::handleQuitRequest()
{
  GHOST_Window *window = (GHOST_Window *)window_manager_->getActiveWindow();

  // Discard quit event if we are in cursor grab sequence
  if (window && window->getCursorGrabModeIsWarp())
    return;

  // Push the event to Blender so it can open a dialog if needed
  pushEvent(std::make_unique<GHOST_Event>(getMilliSeconds(), GHOST_kEventQuitRequest, window));
  outside_loop_event_processed_ = true;
}

bool GHOST_SystemIOS::handleOpenDocumentRequest(void *filepathStr)
{
  NSString *filepath = (NSString *)filepathStr;

  @autoreleasepool {
    if (!current_active_window_) {
      return NO;
    }

    /* Discard event if we are in cursor grab sequence,
     * it'll lead to "stuck cursor" situation if the alert panel is raised. */
    if (current_active_window_->getCursorGrabModeIsWarp()) {
      return NO;
    }

    const size_t filenameTextSize = [filepath lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
    char *temp_buff = (char *)malloc(filenameTextSize + 1);

    if (temp_buff == nullptr) {
      return GHOST_kFailure;
    }

    memcpy(temp_buff, [filepath cStringUsingEncoding:NSUTF8StringEncoding], filenameTextSize);
    temp_buff[filenameTextSize] = '\0';

    pushEvent(std::make_unique<GHOST_EventString>(getMilliSeconds(),
                                                  GHOST_kEventOpenMainFile,
                                                  current_active_window_,
                                                  static_cast<GHOST_TEventDataPtr>(temp_buff)));
  }
  return YES;
}

/* None of this currently required for iOS */
#if 0
GHOST_TSuccess GHOST_SystemIOS::handleTabletEvent(void * /*eventPtr*/, short /*eventType*/)
{
  GHOST_WindowIOS *window = (GHOST_WindowIOS *)window_manager_->getActiveWindow();
  if (!window)
    return GHOST_kFailure;
  
  return GHOST_kSuccess;
}

bool GHOST_SystemIOS::handleTabletEvent(void * /*eventPtr*/)
{
  /* TODO: Handle events. */
  GHOST_ASSERT(FALSE,"GHOST_SystemIOS::handleTabletEvent unsupported on iOS");
  return true;
}

GHOST_TSuccess GHOST_SystemIOS::handleMouseEvent(void * /*eventPtr*/)
{
  /* TODO: Handle events (here or elsewhere).
   * NOTE: "Touch" events already handled in other code paths above. */
  GHOST_ASSERT(FALSE,"GHOST_SystemIOS::handleMouseEvent unsupported on iOS");
  return GHOST_kSuccess;
}

#  include <Metal/Metal.h>
bool frame_capture = false;
extern id<MTLDevice> extern_device;
GHOST_TSuccess GHOST_SystemIOS::handleKeyEvent(void * /*eventPtr*/)
{
  /* TODO: Handle events (here or elsewhere). */
  GHOST_ASSERT(FALSE,"GHOST_SystemIOS::handleKeyEvent unsupported on iOS");
  return GHOST_kSuccess;
}
#endif

#pragma mark Clipboard get/set

char *GHOST_SystemIOS::getClipboard(bool /*selection*/) const
{
  @autoreleasepool {
    UIPasteboard *pasteBoard = [UIPasteboard generalPasteboard];
    NSString *textPasted = pasteBoard.string;

    if (textPasted == nil) {
      return nullptr;
    }

    const size_t pastedTextSize = [textPasted lengthOfBytesUsingEncoding:NSUTF8StringEncoding];

    char *temp_buff = (char *)malloc(pastedTextSize + 1);

    if (temp_buff == nullptr) {
      return nullptr;
    }

    memcpy(temp_buff, [textPasted cStringUsingEncoding:NSUTF8StringEncoding], pastedTextSize);
    temp_buff[pastedTextSize] = '\0';
    return temp_buff;
  }
  return nullptr;
}

void GHOST_SystemIOS::putClipboard(const char *buffer, bool selection) const
{
  if (selection) {
    return; /* For copying the selection, used on X11. */
  }

  @autoreleasepool {
    UIPasteboard *pasteBoard = UIPasteboard.generalPasteboard;
    NSString *textToCopy = [NSString stringWithCString:buffer encoding:NSUTF8StringEncoding];
    [pasteBoard setString:textToCopy];
  }
}

GHOST_IWindow *GHOST_SystemIOS::getWindowUnderCursor(int32_t /*x*/, int32_t /*y*/)
{
  GHOST_ASSERT(FALSE, "GHOST_SystemIOS::getWindowUnderCursor unsupported on iOS");
  return nullptr;
}

/* -------------------------------------------------------------------- */
/** \name Gamepad Navigation
 * \{ */

bool GHOST_ISystem::getGamepadState(GHOST_GamepadState &r_state)
{
  r_state = GHOST_GamepadState();
  /* Development: the test bench's made-up controller, when one is set (`GHOST_NativeUIIOS.mm`). */
  extern bool GHOST_iosBenchGamepadState(GHOST_GamepadState &r_state);
  if (GHOST_iosBenchGamepadState(r_state)) {
    return true;
  }

  /* Let controllers that are paired with the device but asleep connect. */
  static bool discovery_started = false;
  if (!discovery_started) {
    discovery_started = true;
    [GCController startWirelessControllerDiscoveryWithCompletionHandler:nil];
  }

  GCController *controller = [GCController current];
  if (controller == nil) {
    controller = [GCController controllers].firstObject;
  }
  GCExtendedGamepad *pad = controller ? controller.extendedGamepad : nil;
  if (pad == nil) {
    /* No controller iPadOS knows: a Switch 2 controller over Bluetooth LE, if one is near. */
    return GHOST_Switch2Controller_getState(r_state);
  }

  /* Keep Home / Options / Menu from triggering system actions while they are used here. */
  auto keep_from_system = [](GCControllerButtonInput *button) {
    if (button && button.preferredSystemGestureState != GCSystemGestureStateDisabled) {
      button.preferredSystemGestureState = GCSystemGestureStateDisabled;
    }
  };
  keep_from_system(pad.buttonHome);
  keep_from_system(pad.buttonOptions);
  keep_from_system(pad.buttonMenu);

  r_state.connected = true;
  NSString *name = controller.vendorName ?: @"Controller";
  const char *name_utf8 = name.UTF8String;
  strlcpy(r_state.name, name_utf8 ? name_utf8 : "Controller", sizeof(r_state.name));

  r_state.left_x = pad.leftThumbstick.xAxis.value;
  r_state.left_y = pad.leftThumbstick.yAxis.value;
  r_state.right_x = pad.rightThumbstick.xAxis.value;
  r_state.right_y = pad.rightThumbstick.yAxis.value;
  r_state.left_trigger = pad.leftTrigger.value;
  r_state.right_trigger = pad.rightTrigger.value;

  auto bit = [&](GCControllerButtonInput *button, GHOST_TGamepadButton flag) {
    if (button && button.isPressed) {
      r_state.buttons |= uint32_t(flag);
    }
  };
  bit(pad.dpad.up, GHOST_kGamepadButtonUp);
  bit(pad.dpad.down, GHOST_kGamepadButtonDown);
  bit(pad.dpad.left, GHOST_kGamepadButtonLeft);
  bit(pad.dpad.right, GHOST_kGamepadButtonRight);
  bit(pad.buttonA, GHOST_kGamepadButtonA);
  bit(pad.buttonB, GHOST_kGamepadButtonB);
  bit(pad.buttonX, GHOST_kGamepadButtonX);
  bit(pad.buttonY, GHOST_kGamepadButtonY);
  bit(pad.leftShoulder, GHOST_kGamepadButtonLeftShoulder);
  bit(pad.rightShoulder, GHOST_kGamepadButtonRightShoulder);
  bit(pad.leftThumbstickButton, GHOST_kGamepadButtonLeftStick);
  bit(pad.rightThumbstickButton, GHOST_kGamepadButtonRightStick);
  bit(pad.buttonOptions, GHOST_kGamepadButtonSelect);
  bit(pad.buttonMenu, GHOST_kGamepadButtonStart);
  bit(pad.buttonHome, GHOST_kGamepadButtonHome);
  return true;
}

/** \} */

/* -------------------------------------------------------------------- */
/** \name Gamepad Modifier Keys
 * \{ */

#include "GHOST_EventKey.hh"

void GHOST_ISystem::setGamepadModifierKeys(bool shift, bool ctrl, bool alt)
{
  bool *held = g_gamepad_modifiers_held;
  const bool want[3] = {shift, ctrl, alt};
  static const GHOST_TKey keys[3] = {
      GHOST_kKeyLeftShift, GHOST_kKeyLeftControl, GHOST_kKeyLeftAlt};

  GHOST_SystemIOS *system = static_cast<GHOST_SystemIOS *>(GHOST_ISystem::getSystem());
  if (system == nullptr) {
    return;
  }
  GHOST_IWindow *window = system->getWindowManager()->getActiveWindow();
  if (window == nullptr) {
    /* No window to tell: kept, and the window that becomes active gets them from
     * #getModifierKeys. */
    for (int i = 0; i < 3; i++) {
      held[i] = want[i];
    }
    return;
  }
  const char utf8[6] = {0};
  for (int i = 0; i < 3; i++) {
    if (held[i] == want[i]) {
      continue;
    }
    held[i] = want[i];
    system->pushEvent(std::make_unique<GHOST_EventKey>(
        system->getMilliSeconds(),
        want[i] ? GHOST_kEventKeyDown : GHOST_kEventKeyUp,
        window,
        keys[i],
        false,
        utf8));
  }
}

/** \} */
