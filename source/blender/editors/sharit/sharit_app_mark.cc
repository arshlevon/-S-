/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup editors
 *
 * The S on -=S=-'s app menu: the seal's two strokes (the mark since 2026-12-26, from the user's
 * drawing) in its red, without the seal's frame, which has no room at this size. Drawn with Core
 * Graphics at the size it is shown, so its edges stay sharp.
 *
 * The shape is `release/datafiles/icons_svg/sharit_mark.svg`'s: per stroke one closed outline, a
 * start point and then three points for each cubic curve. Units are the 256 x 256 artboard's the
 * menu has always used, y down, centre at 0.
 */

#include <CoreGraphics/CoreGraphics.h>

#include "ED_sharit_mark.hh"

namespace blender::ed::sharit {

/* The mark's red (Display P3 0.918 0.2 0.137) in sRGB, which the bitmap is in. */
static const CGFloat mark_red[4] = {1.0, 0.0, 0.0, 1.0};

/* clang-format off */
static constexpr float left_stroke[] = {
    -47.3f, -118.6f, -47.3f, -116.0f, -48.0f, -113.1f, -47.5f, -110.6f, -47.3f, -110.0f,
    -46.9f, -109.4f, -46.7f, -108.8f, -45.7f, -105.2f, -46.3f, -101.0f, -45.6f, -97.3f,
    -44.8f, -93.2f, -43.1f, -89.2f, -42.8f, -85.0f, -42.4f, -79.7f, -43.2f, -74.4f,
    -43.0f, -69.2f, -42.7f, -64.3f, -42.1f, -59.3f, -42.1f, -54.4f, -42.0f, -47.5f,
    -42.8f, -40.6f, -43.0f, -33.7f, -43.2f, -28.7f, -42.9f, -23.7f, -42.9f, -18.7f,
    -42.9f, -13.3f, -44.2f, -6.9f, -42.9f, -1.8f, -36.8f, 0.5f, -27.4f, 11.4f, -22.6f, 15.8f,
    -21.3f, 17.0f, -19.5f, 17.8f, -18.2f, 19.0f, -15.8f, 21.2f, -12.1f, 24.8f, -9.8f, 27.2f,
    -6.1f, 31.1f, -3.6f, 36.1f, -1.6f, 41.0f, -0.9f, 42.5f, 0.2f, 43.9f, 0.7f, 45.5f, 5.3f, 59.2f,
    3.0f, 68.6f, 0.9f, 82.2f, 0.5f, 84.9f, 0.8f, 87.6f, 0.5f, 90.2f, 0.1f, 93.0f, 0.3f, 96.1f,
    -0.3f, 98.8f, -0.5f, 99.9f, -1.3f, 100.9f, -1.3f, 102.0f, -1.3f, 102.9f, -0.8f, 103.4f,
    -0.7f, 104.3f, -0.3f, 107.1f, -1.2f, 110.0f, -0.8f, 112.9f, -0.7f, 114.1f, 0.2f, 115.9f,
    -0.3f, 117.2f, -0.6f, 117.8f, -0.9f, 117.7f, -1.2f, 118.0f, -1.9f, 117.4f, -2.2f, 117.4f,
    -2.5f, 116.3f, -3.5f, 113.3f, -2.9f, 108.1f, -3.3f, 104.9f, -3.5f, 103.0f, -4.2f, 101.2f,
    -4.6f, 99.4f, -5.3f, 96.7f, -4.8f, 93.6f, -5.1f, 90.8f, -5.3f, 88.6f, -5.9f, 86.5f,
    -6.3f, 84.3f, -6.8f, 82.1f, -6.6f, 79.8f, -6.9f, 77.5f, -7.7f, 72.5f, -9.6f, 68.0f,
    -11.2f, 63.3f, -13.8f, 55.8f, -16.0f, 47.9f, -19.4f, 40.8f, -21.9f, 35.6f, -32.8f, 21.7f,
    -36.9f, 16.4f, -39.0f, 13.7f, -40.7f, 9.7f, -43.6f, 8.2f, -46.2f, 15.7f, -44.9f, 41.1f,
    -45.0f, 50.6f, -45.1f, 57.0f, -47.2f, 108.6f, -48.6f, 112.2f, -49.2f, 113.7f, -49.9f, 115.0f,
    -51.6f, 115.0f, -52.3f, 115.0f, -52.8f, 114.9f, -53.3f, 114.5f, -54.2f, 113.8f,
    -54.3f, 112.7f, -54.4f, 111.6f, -55.4f, 103.3f, -53.1f, 95.4f, -53.2f, 87.3f, -53.4f, 75.9f,
    -52.6f, 64.4f, -52.4f, 53.0f, -52.2f, 45.7f, -53.4f, 38.4f, -53.5f, 31.1f, -53.8f, 21.5f,
    -53.1f, 11.5f, -52.7f, 1.9f, -52.3f, -6.6f, -53.7f, -15.1f, -54.0f, -23.5f, -54.2f, -30.1f,
    -53.7f, -36.7f, -53.9f, -43.3f, -54.2f, -51.1f, -54.6f, -58.8f, -54.7f, -66.5f,
    -54.8f, -74.9f, -53.9f, -84.3f, -53.1f, -92.6f, -52.7f, -96.6f, -51.5f, -100.3f,
    -51.3f, -104.4f, -51.2f, -105.8f, -50.6f, -107.0f, -50.5f, -108.2f, -50.3f, -110.2f,
    -52.4f, -119.3f, -47.3f, -118.6f,
};
static constexpr float right_stroke[] = {
    43.5f, -19.7f, 46.4f, -27.2f, 45.0f, -61.2f, 45.0f, -71.2f, 45.0f, -77.8f, 45.7f, -84.5f,
    46.5f, -91.0f, 46.9f, -95.1f, 46.2f, -103.4f, 47.3f, -106.7f, 47.7f, -107.7f, 48.9f, -108.6f,
    49.6f, -109.1f, 49.7f, -107.9f, 50.3f, -106.5f, 50.5f, -105.3f, 51.7f, -97.3f, 50.4f, -80.2f,
    51.2f, -69.8f, 52.2f, -56.8f, 53.6f, -43.8f, 54.4f, -30.7f, 55.1f, -19.5f, 54.4f, -8.0f,
    54.4f, 3.2f, 54.4f, 7.2f, 54.8f, 11.1f, 54.7f, 15.1f, 54.1f, 28.5f, 52.9f, 41.9f,
    52.4f, 55.3f, 52.0f, 64.5f, 52.7f, 73.6f, 52.5f, 82.7f, 52.2f, 92.1f, 51.0f, 101.1f,
    51.6f, 110.5f, 51.8f, 113.7f, 52.6f, 117.3f, 49.1f, 118.6f, 47.3f, 117.9f, 46.8f, 117.2f,
    46.3f, 115.4f, 43.3f, 102.5f, 44.9f, 89.0f, 43.0f, 75.9f, 42.1f, 69.8f, 40.4f, 64.1f,
    40.5f, 57.7f, 40.5f, 51.5f, 42.9f, 5.4f, 42.5f, 4.1f, 42.0f, 2.0f, 40.2f, 1.1f, 38.9f, -0.6f,
    35.5f, -5.0f, 33.7f, -10.6f, 29.8f, -14.8f, 18.6f, -26.8f, 3.7f, -32.9f, 0.7f, -52.0f,
    -0.3f, -58.4f, 0.7f, -79.4f, 1.6f, -86.2f, 2.6f, -93.5f, 4.3f, -100.9f, 4.7f, -108.2f,
    4.8f, -109.9f, 3.9f, -110.9f, 3.9f, -112.4f, 11.2f, -114.8f, 9.5f, -93.3f, 9.6f, -89.1f,
    9.7f, -83.0f, 10.9f, -76.9f, 11.2f, -70.9f, 11.6f, -62.5f, 11.1f, -52.6f, 16.2f, -45.5f,
    17.9f, -43.1f, 20.2f, -41.2f, 22.2f, -39.1f, 22.9f, -38.3f, 23.3f, -37.3f, 24.1f, -36.6f,
    25.6f, -35.3f, 27.1f, -34.4f, 28.5f, -33.0f, 33.3f, -28.2f, 36.8f, -21.9f, 43.5f, -19.7f,
};
/* clang-format on */

template<int N> static void add_outline(CGContextRef ctx, const float (&p)[N])
{
  CGContextMoveToPoint(ctx, p[0], p[1]);
  for (int i = 2; i + 5 < N; i += 6) {
    CGContextAddCurveToPoint(ctx, p[i], p[i + 1], p[i + 2], p[i + 3], p[i + 4], p[i + 5]);
  }
  CGContextClosePath(ctx);
}

void app_mark_render(const int size, uint8_t *rgba)
{
  CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
  CGContextRef ctx = CGBitmapContextCreate(
      rgba, size, size, 8, size_t(size) * 4, cs, uint32_t(kCGImageAlphaPremultipliedLast));
  CGContextClearRect(ctx, CGRectMake(0, 0, size, size));
  CGContextSetShouldAntialias(ctx, true);

  /* Artboard y down onto the bitmap. The bitmap's first row is its top; with no flip here the
   * artboard's top lands in the last row, which is what bottom-row-first drawing wants. */
  CGContextScaleCTM(ctx, size / 256.0, size / 256.0);
  CGContextTranslateCTM(ctx, 128.0, 128.0);

  CGContextSetFillColorSpace(ctx, cs);
  CGContextSetFillColor(ctx, mark_red);
  add_outline(ctx, left_stroke);
  add_outline(ctx, right_stroke);
  CGContextFillPath(ctx);

  CGContextRelease(ctx);
  CGColorSpaceRelease(cs);
}

}  // namespace blender::ed::sharit
