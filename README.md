<p align="center">
  <img src="release/ios/branding/s_mark.svg" width="160" alt="S">
</p>

<h1 align="center">-=S=-</h1>

<p align="center">
  <b>Blender 5.3 on the iPad, with a touch interface.</b><br>
  An unofficial, open-source port. <b>Public beta.</b>
</p>

<p align="center">
  <a href="https://testflight.apple.com/join/xrTsUMHr"><b>Join the beta on TestFlight</b></a> (down for now) ·
  <a href="doc/ipad/INSTALL.md"><b>How to install</b></a> ·
  <a href="doc/ipad/DIFFERENCES.md"><b>What's different from Blender</b></a> ·
  <a href="https://github.com/arshlevon/-S-/issues"><b>Report a bug</b></a> ·
  <a href="doc/ipad/BUILDING.md">Build from source</a> ·
  <a href="https://buy.stripe.com/28E4gz2j55w1cJS1kn8k800">Buy Me Coffee</a>
</p>

> [!WARNING]
> **TestFlight is down for now.** The public TestFlight link has no build to install until a
> problem with TestFlight is fixed. Until then, install -=S=- by **sideloading** the `.ipa` from the
> [latest release](https://github.com/arshlevon/-S-/releases/latest)
> ([how](doc/ipad/INSTALL.md#sideloading)), or **[build it from source](doc/ipad/BUILDING.md)**.
> This note goes away when TestFlight works again.

---

## What it is

-=S=- is [Blender](https://www.blender.org) 5.3, the open-source 3D creation suite, running natively on
the iPad with Metal. It keeps Blender's own tools and file format (`.blend` files move freely
between your iPad and Blender on a computer) and adds a **Touch** interface made for fingers and
the Apple Pencil:

- **Fingers navigate, the Pencil works**: one finger orbits, two fingers pan and pinch to zoom; the
  Pencil selects, draws, sculpts and runs the active tool.
- **Native iPadOS controls** for Blender's panels, menus, headers and tool settings.
- **A bar for every running tool** (Move, Bevel, Loop Cut and the rest), with Confirm and Cancel
  always on it.
- **A puck and game controllers**: Shift, Ctrl, Alt and the Quick Menu under your thumb, with an
  on-screen stick and L1/L2. Joy-Con, Xbox, PlayStation and MFi controllers work in either hand.
- **Sculpting on the GPU** with Metal, multiresolution included.
- **Desktop** style is still there: Blender's own interface, as on a computer.

The name is the S mark (the rounded S in yellow, #FFB02B); written as text it is `-=S=-` (said "S").

## What's different from Blender, and what's next

Everything -=S=- changes compared with desktop Blender 5.3 (the Touch interface, the Pencil and
gestures, sculpting on the GPU, files, USD and sound), what works differently or isn't available
on the iPad yet, and the roadmap of what's planned, is in
**[What's different from Blender](doc/ipad/DIFFERENCES.md)**.

## Beta status

This is an early public beta. Expect rough edges: some editors are only partly converted to touch,
and it can crash. **Save often**, and please [report what you find](https://github.com/arshlevon/-S-/issues/new):
your iPad model, iPadOS version, what you did, and what happened.

The current release is **beta 1.04**, as `S-beta-1.04.ipa` to sideload. It isn't on TestFlight
while TestFlight is down (see the note at the top). What's new in it is in the
[release notes](https://github.com/arshlevon/-S-/releases/tag/beta-1.04).

**New in this beta:** pull-down menus open with a tap again, a Startup Interface preference that
starts the app in Touch or in Desktop, Touch and Pencil modes, an axis puck while you move, rotate
or scale, and Grease Pencil drawing about 4 times faster in Material Preview on a plain world.

**Add-ons work.** Install them from Preferences > Get Extensions or from a `.zip`:
see **[Add-ons and extensions](doc/ipad/ADDONS.md)**.

Known issues:

- An add-on's panels show as native controls where -=S=- can read them whole; the others still
  look like Blender inside Touch.
- Add-ons with compiled code for desktop systems, or that start another program, cannot run on
  iPadOS.
- Cycles' OpenImageDenoise denoising isn't in the TestFlight build yet.
- A mouse or trackpad clicks and drags as a finger does; right and middle buttons and scrolling
  come later.
- Xbox, PlayStation and other controllers are supported but not yet tested on every model.
- In the node editors, a tap on a control inside a node opens the node's settings panel, where you
  change it; a tap straight on the control comes later.

## Install

**TestFlight is down for now:** its public link has no build to install until a problem with
TestFlight is fixed. Until then, sideload or build from source.

**TestFlight (when it works again).** On your iPad, install Apple's [TestFlight](https://apps.apple.com/app/testflight/id899247664)
app, then open **[https://testflight.apple.com/join/xrTsUMHr](https://testflight.apple.com/join/xrTsUMHr)** and tap **Accept** and **Install**. No computer and no
Developer Mode are needed, and new builds arrive through TestFlight.

**Sideloading (works now).** Download `S-beta-1.04.ipa` from the
[latest release](https://github.com/arshlevon/-S-/releases/latest) and sideload it with your own
Apple ID, using **AltStore**, **SideStore** or **Sideloadly**.

Step-by-step instructions for both: **[doc/ipad/INSTALL.md](doc/ipad/INSTALL.md)**.

Requirements: **TestFlight** needs an iPad with an **M1 chip or newer** (iPad Pro M1 and later,
iPad Air 5th generation and later, iPad mini with A17 Pro) on iPadOS 17 or later. The **sideload
file** also runs on iPads with an A14, A15 or A16 chip (iPad Air 4th generation, iPad mini 6th
generation, iPad 10th generation). It runs best on M-series iPads with 8 GB of memory or more;
tested on iPad Pro 13-inch, M5. Sideloading
also needs iPadOS 17.4 or later for AltStore, and a Mac or Windows PC for the first install.

## Build from source

See **[doc/ipad/BUILDING.md](doc/ipad/BUILDING.md)** (Xcode on an Apple silicon Mac). The prebuilt
iOS libraries are in each release as `lib-ios_arm64.tar.xz`.

## Source

- Branch `main`: Blender 5.3.0's release history, with this port on top.
- [Blender's own developer docs](https://developer.blender.org/docs/) apply to everything that isn't
  iPad-specific.

## License

Like Blender, -=S=- is licensed under the **GNU General Public License, version 3 or later**
([COPYING](COPYING)). Individual files may carry a different but compatible license; the libraries'
licenses are in [release/license](release/license).

## Not affiliated with the Blender Foundation

-=S=- is an independent, unofficial port. It is not made, endorsed or supported by the Blender
Foundation or Blender's developers, so please report its bugs [here](https://github.com/arshlevon/-S-/issues),
not to Blender. Blender is a registered trademark of the Blender Foundation. All credit for Blender
itself goes to the [Blender Foundation and Blender's contributors](https://www.blender.org/about/credits/).

## Support

-=S=- is open source and free to download. If it helps your work, you can
[support its development](https://buy.stripe.com/28E4gz2j55w1cJS1kn8k800).
