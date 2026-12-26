# Installing -=S=- on your iPad (beta)

> [!WARNING]
> **TestFlight is down for now.** The public TestFlight link has no build to install until a
> problem with TestFlight is fixed. Until then, use **[Sideloading](#sideloading)** below, or
> **[build it yourself](BUILDING.md)**. This note goes away when TestFlight works again.

There are two ways to install the beta:

- **[TestFlight](#testflight-recommended)** (recommended): Apple's beta app installs -=S=- and
  keeps it up to date. It takes a minute, on the iPad alone.
- **[Sideloading](#sideloading)**: you install the `.ipa` file yourself, signed with your own
  Apple ID, using AltStore, SideStore, Sideloadly or Xcode.

TestFlight needs an iPad with an **M1 chip or newer** (iPad Pro M1 and later, iPad Air 5th
generation and later, iPad mini with A17 Pro) on iPadOS 17 or later. The sideload file also runs
on iPads with an A14, A15 or A16 chip (iPad Air 4th generation, iPad mini 6th generation, iPad
10th generation).

## TestFlight (recommended)

**Down for now** (see the note at the top): sideload until TestFlight works again.

1. On your iPad, install **TestFlight** from the App Store
   ([link](https://apps.apple.com/app/testflight/id899247664)).
2. On the iPad, open the beta's public link: **[https://testflight.apple.com/join/xrTsUMHr](https://testflight.apple.com/join/xrTsUMHr)**.
3. Tap **Accept**, then **Install**. -=S=- appears on your Home Screen.

New builds show up in TestFlight, which can update the app for you. Each TestFlight build works
for 90 days; a newer build replaces it before then. Please send crashes and feedback with
TestFlight (take a screenshot in -=S=- and tap **Share Beta Feedback**) or in an
[issue](https://github.com/arshlevon/-S-/issues).

If the link says the beta isn't accepting new testers, Apple may still be reviewing the newest
build, or the beta is full for now. Try again later, or sideload.

## Sideloading

You sideload -=S=- onto your iPad yourself, signed with **your own Apple ID**. A free Apple ID is
enough.

### Signing in fails with error -20970

**As of 26 December 2026.** Since 25 December, Apple turns down sign-ins from AltServer, SideStore and
similar tools with **error -20970**, "Your account information was entered incorrectly", even when it
is correct ([AltStore's report](https://github.com/altstoreio/AltStore/issues/1922)).

- Check your Apple ID's address for a typo once. Then stop: too many attempts can lock the account.
- Don't change your password because of this.
- Wait for an update of AltServer, or try [SideInstaller](https://github.com/FrizzleM/SideInstaller)
  2.7.1 or newer on iPadOS 27. Its maker says it signs in again, and it can install an `.ipa` file.
  Get it only from that page or from [sideinstaller.net](https://sideinstaller.net/); its page warns
  of a fake copy. Like the other tools, it asks for your Apple ID, so a separate free one is safer.

**We have not tested `S-beta-1.06.ipa` with AltStore, SideInstaller or any other sideloading tool
yet.** Test builds of beta 1.06, installed from a Mac, ran on an iPad Pro. If you try it, please
[tell us](https://github.com/arshlevon/-S-/issues) how it went.

### Before you start

- **An iPad** on iPadOS 17.4 or later (needed by AltStore; SideStore needs 15.0 or later).
  Tested on an iPad Pro 13-inch (M5).
- **A Mac or a Windows PC** for the first install, and a USB cable for the iPad.
- **An Apple ID.** You can make a separate free one just for sideloading if you prefer.
- **The app file**: download `S-beta-1.06.ipa` from the
  [latest release](https://github.com/arshlevon/-S-/releases/latest) and keep it where you can find
  it. AltStore and SideStore install it from the iPad's Files app, so save a copy there too
  (AirDrop, iCloud Drive or a cable).

### Option A: AltStore Classic (recommended for sideloading)

AltStore signs every part of the app, including the Python modules -=S=- loads.

**Large files:** iPadOS gives an app a larger memory allowance only if the app asks for it.
`S-beta-1.06.ipa` asks; beta 1.05's file didn't, and could close on a large file
([issue 50](https://github.com/arshlevon/-S-/issues/50)). Install the new file; refreshing an installed
beta 1.05 is not enough. Not every iPad model gets the larger allowance.
We have not checked this on an iPad yet: please tell us whether your large files open.

**On a Mac** (macOS 11 or later),
[AltStore's guide](https://faq.altstore.io/altstore-classic/how-to-install-altstore-macos):

1. Download AltServer from [altstore.io](https://altstore.io), move it to Applications and open it.
   **It has no window:** look for its diamond icon in the menu bar, at the top right of the screen.
   On macOS 27 use AltServer 1.8.7 or newer; older versions had trouble signing in.
2. Plug in the iPad, unlock it, and tap **Trust** if it asks.
3. In Finder, select the iPad and turn on **Show this iPad when on Wi-Fi**, so AltStore can refresh
   over Wi-Fi later.
4. In AltServer's menu choose **Install AltStore**, pick your iPad, and sign in with your Apple ID.

**If you have a paid Apple developer account,** sign in with a separate free Apple ID instead. With
the paid one, AltServer can revoke your iOS development certificate (it warns you first), and apps
you installed with Xcode may stop opening.

**On Windows** (Windows 10 or later),
[AltStore's guide](https://faq.altstore.io/altstore-classic/how-to-install-altstore-windows):

1. Install **iTunes and iCloud from Apple's website**, not the Microsoft Store versions (uninstall
   those first if you have them).
2. Download AltServer from [altstore.io](https://altstore.io), run the installer, then start
   AltServer with **Run as administrator**.
3. Plug in the iPad, unlock it, tap **Trust**, and in iTunes turn on Wi-Fi sync for it.
4. Click AltServer's tray icon, choose **Install AltStore**, pick your iPad, and sign in with your
   Apple ID.

**Then on the iPad:**

5. Open **Settings > General > VPN & Device Management**, tap your Apple ID, and trust it (on iPadOS
   18 and later the button is **Allow & Restart**).
6. Turn on **Developer Mode**: see [below](#developer-mode).
7. Open AltStore, go to **My Apps**, tap **+**, and choose `S-beta-1.06.ipa` in Files. Wait while it
   installs (the file is large; it can take a few minutes).

**Refreshing:** AltStore refreshes in the background while your computer runs AltServer on the same
Wi-Fi, or you can tap **Refresh All** in My Apps.

### Option B: SideStore (no computer after setup)

SideStore is a community version of AltStore that refreshes apps on the iPad itself after a
one-time setup with a computer. It also signs every part of the app. It has more moving parts (a
VPN app and a pairing file), so choose it if you don't want to keep a computer around.

Follow [SideStore's installation guide](https://docs.sidestore.io/docs/installation/prerequisites):
you'll install the **iloader** app on a computer and the **LocalDevVPN** app on the iPad, install
SideStore with iloader, trust it, turn on Developer Mode, and connect LocalDevVPN. Then in SideStore,
open **My Apps**, tap **+**, and choose `S-beta-1.06.ipa`. Keep LocalDevVPN connected (on Wi-Fi)
whenever you install or refresh.

SideStore counts as one of your 3 apps.

### Option C: Sideloadly

[Sideloadly](https://sideloadly.io) (Mac or Windows; on Windows it needs Apple's own iTunes and
iCloud) has the fewest steps: drag `S-beta-1.06.ipa` into it, enter your Apple ID, start, then trust
the app and turn on Developer Mode on the iPad. It can refresh in the background while your computer
is on the same network.

**Not yet tested with -=S=-.** Its signer is closed source, so we can't tell whether it signs the
Python modules inside the app. If the app closes right after it opens, use AltStore instead, and
please tell us in an [issue](https://github.com/arshlevon/-S-/issues).

### Option D: build it yourself with Xcode

For developers with a Mac: see [BUILDING.md](BUILDING.md).

### Developer Mode

iPadOS asks for Developer Mode before it opens sideloaded apps
([Apple](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device)):

1. Open **Settings > Privacy & Security**, scroll down, and turn on **Developer Mode**. (The switch
   only appears after the iPad has been connected to a computer for sideloading.)
2. Tap **Restart**.
3. After the restart, confirm turning it on when the iPad asks, and enter your passcode.

## If something goes wrong

- **"Untrusted Developer"**: trust your Apple ID in Settings > General > VPN & Device Management.
- **TestFlight says the build expired**: open TestFlight and install the newest build.
- **A sideloaded app won't open any more**: its signing expired. Refresh it in AltStore or SideStore (or sideload
  it again); your files are kept.
- **"Maximum number of apps"**: free Apple IDs can have 3 sideloaded apps at once. Remove one, or
  deactivate it in AltStore.
- **The app closes as soon as it opens**: try AltStore if you used another tool, and report it.
- Anything else: [open an issue](https://github.com/arshlevon/-S-/issues/new) with your iPad model,
  iPadOS version, how you installed, and what happened.

## What iPadOS asks for

- **Bluetooth.** -=S=- uses it to read your Apple Pencil's battery level, which it shows at the top
  of the screen, and to connect Nintendo Switch 2 controllers. Of the devices with a battery level,
  it connects only to an Apple Pencil. If you say no, everything else works.

## Your files

-=S=- keeps its files in its own folder, which you can reach in the **Files** app under
**On My iPad**. Deleting the app deletes that folder, so copy anything you want to keep first, also before
switching between a sideloaded copy and TestFlight.
