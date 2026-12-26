/* SPDX-FileCopyrightText: 2026 Blender Authors
 *
 * SPDX-License-Identifier: Apache-2.0 */

#pragma once

/**
 * @file CoreAudioSessionIOS.h
 * @ingroup plugin
 * -=S=-: the iPadOS audio session (AVAudioSession) for the CoreAudio device.
 */

/**
 * Sets the session up for an app whose sound is its content: category Playback, so sound plays
 * with the Ring/Silent switch set to silent, as in video and music editors. Asks for the given
 * sample rate and an I/O buffer of the given length. Does not activate the session.
 * \return Whether the category could be set.
 */
bool AUD_coreaudio_ios_session_setup(double rate, int buffersize);

/**
 * Makes sure the session is active, before the output unit starts: other apps' audio is
 * interrupted only while -=S=- plays. A deactivation still pending (see below) is called off, so
 * short sounds one after another (scrubbing, Play and stop) keep one active session.
 * \return Whether the session is active.
 */
bool AUD_coreaudio_ios_session_acquire();

/**
 * Deactivates the session `seconds` after the output unit stopped, unless it is acquired again
 * before then; other apps are told, so their audio may resume. With 0 it is deactivated at once
 * (the device closes).
 */
void AUD_coreaudio_ios_session_release(double seconds);

/**
 * (usd, 12-25, rule 50) For a sound that is not Blender's (`sharit_show_input.mm`): the category
 * Ambient (beside other apps' audio, silent with the iPad's silent mode), unless the output unit
 * holds the session or it is still active: then it stays as it is. On the session's own queue, so
 * never while the unit starts, which takes Playback back first
 * (see #AUD_coreaudio_ios_session_acquire).
 * \return Whether the category is Ambient.
 */
extern "C" bool AUD_coreaudio_ios_session_ambient();

/** How many times the session was activated (bench tests). */
extern "C" int AUD_coreaudio_ios_session_activations();

/** Whether the session is active now (bench tests). */
extern "C" bool AUD_coreaudio_ios_session_is_active();

/**
 * What the iPad's audio output is now (AVAudioSession): the current route's output ports' names
 * ("Speaker", "AirPods Pro"; several joined with ", "), the hardware's sample rate, its I/O buffer
 * in seconds and its number of output channels (Preferences > System > Sound shows them).
 * \return Whether there is an output route.
 */
extern "C" bool AUD_coreaudio_ios_session_output(char* name, int name_size, double* rate, double* io_seconds, int* channels);

#ifndef WITH_SHARIT_IPAD
/**
 * Bench tests: posts what the system would, so the app's own observers act on it: 1 an
 * interruption began, 2 it ended (`value`: should resume), 3 a route change (`value`: the
 * reason), 4 the audio services were reset, 5 the app entered the background, 6 it will enter the
 * foreground.
 */
extern "C" void AUD_coreaudio_ios_bench_post(int what, int value);
#endif
