/* SPDX-FileCopyrightText: 2011-2022 Blender Foundation
 *
 * SPDX-License-Identifier: Apache-2.0 */

#pragma once

#ifdef WITH_OPENIMAGEDENOISE
#  include <OpenImageDenoise/oidn.hpp>  // IWYU pragma: export
#endif

#include "util/system.h"  // IWYU pragma: keep

#if defined(WITH_OPENIMAGEDENOISE) && defined(WITH_APPLE_CROSSPLATFORM)
/* -=S=- (render, 12-20): the init function of OpenImageDenoise's Metal device module, which the
 * iOS app links (`platform_apple.cmake`). */
#  define CCL_OIDN_CAT_(a, b) a##b
#  define CCL_OIDN_CAT(a, b) CCL_OIDN_CAT_(a, b)
extern "C" void CCL_OIDN_CAT(oidn_init_module_device_metal_v, OIDN_VERSION)();
#endif

CCL_NAMESPACE_BEGIN

/* -=S=- (render, 12-20): on iOS OpenImageDenoise's only device is Metal (no CPU device is built),
 * and OIDN finds its module by file name beside its core library, which in the packaged app is a
 * framework: no device, so no denoising. When OIDN found none itself, its Metal module (linked) is
 * registered here, once, before any device is asked for. Called where Cycles starts and where it
 * lists Metal devices. */
inline void openimagedenoise_register_metal_ios()
{
#if defined(WITH_OPENIMAGEDENOISE) && defined(WITH_APPLE_CROSSPLATFORM)
  static const bool registered = []() {
    if (oidnGetNumPhysicalDevices() > 0) {
      return true;
    }
    CCL_OIDN_CAT(oidn_init_module_device_metal_v, OIDN_VERSION)();
    return oidnGetNumPhysicalDevices() > 0;
  }();
  (void)registered;
#endif
}

static inline bool openimagedenoise_supported()
{
#ifdef WITH_OPENIMAGEDENOISE
#  if defined(__APPLE__)
  /* Always supported through Accelerate framework BNNS. */
  return true;
#  elif defined(__aarch64__) || defined(_M_ARM64)
  /* OIDN 2.2 and up supports ARM64 on Windows and Linux. */
  return true;
#  else
  return system_cpu_support_sse42();
#  endif
#else
  return false;
#endif
}

CCL_NAMESPACE_END
