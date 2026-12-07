<p align="center">
  <img src="release/ios/branding/s_mark.svg" width="160" alt="S">
</p>

<h1 align="center">-=S=-</h1>

<p align="center">
  <b>Blender 5.3 on the iPad, with a touch interface.</b><br>
  An unofficial, open-source port. <b>Public beta.</b>
</p>

<p align="center">
  <a href="https://github.com/arshlevon/-S-/releases/latest"><b>Download the beta</b></a> ·
  <a href="doc/ipad/INSTALL.md"><b>How to install</b></a> ·
  <a href="doc/ipad/DIFFERENCES.md"><b>What's different from Blender</b></a> ·
  <a href="https://github.com/arshlevon/-S-/issues"><b>Report a bug</b></a> ·
  <a href="doc/ipad/BUILDING.md">Build from source</a> ·
  <a href="https://buy.stripe.com/28E4gz2j55w1cJS1kn8k800">Buy Me Coffee</a>
</p>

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
- **Sculpting on the GPU** with Metal, multiresolution included.
- **Desktop** style is still there: Blender's own interface, as on a computer.

The name is the orange S mark; written as text it is `-=S=-` (said "S").

## What's different from Blender, and what's next

Everything -=S=- changes compared with desktop Blender 5.3 (the Touch interface, the Pencil and
gestures, sculpting on the GPU, files, USD and sound), what works differently or isn't available
on the iPad yet, and the roadmap of what's planned, is in
**[What's different from Blender](doc/ipad/DIFFERENCES.md)**.

## Beta status

This is an early public beta. Expect rough edges: some editors are only partly converted to touch,
and it can crash. **Save often**, and please [report what you find](https://github.com/arshlevon/-S-/issues/new):
your iPad model, iPadOS version, what you did, and what happened.

Known in beta 1:

- The app still shows its old name, "SHARiT", in a few places (the Home Screen, menus, About). The
  next build shows the new name.
- The project's Apple developer account is now verified and a TestFlight beta is being set up.
- A hardware keyboard reaches text fields only; full keyboard and mouse support comes later.

## Install

1. Download `S-beta-1.ipa` from the [latest release](https://github.com/arshlevon/-S-/releases/latest).
2. Sideload it with your own Apple ID, using **AltStore** (recommended), **SideStore**, or
   **Sideloadly**. Step-by-step instructions for each, for Mac and Windows:
   **[doc/ipad/INSTALL.md](doc/ipad/INSTALL.md)**.

Requirements: an iPad on iPadOS 17.4 or later (best on M-series iPads with 8 GB of memory or more;
tested on iPad Pro 13-inch, M5), and a Mac or Windows PC for the first install.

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
