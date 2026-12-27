# Building -=S=- for iPad from source

This is for developers. Testers should install the ready-made app instead: see
[INSTALL.md](INSTALL.md).

The build is Blender 5.3's own CMake build, cross-compiled for iPadOS with Xcode. It is long (the
first build takes over an hour on an M-series Mac) and large (about 26 GB of build files).

## What you need

- A Mac with Apple silicon. The beta was built on macOS 27.2 with **Xcode 27.2** (iOS SDK 27.2).
  Older Xcode versions may work but are untested.
- **CMake 4.x** (the beta used 4.4.5), from [cmake.org](https://cmake.org/download/) or Homebrew.
- **Git** and **Git LFS**.
- About **60 GB** of free disk space (source, libraries and build files).
- An Apple ID. A free one works; with a paid Apple Developer account the app's signing lasts a
  year.
- An iPad on iPadOS 16 or later, connected by cable, with Developer Mode on.

## 1. Get the source

Turn Git LFS on first (once per Mac). Without it some files, such as the startup file, arrive as
small placeholders and the build stops:

```bash
git lfs install
```

```bash
git clone https://github.com/arshlevon/-S-.git
```

```bash
cd -- -S-
```

(The `--` stops the shell reading the folder name `-S-` as an option.)

## 2. Get the libraries

Two sets of prebuilt libraries go into `lib/`:

- **macOS libraries** (`lib/macos_arm64`), Blender's own. The build uses them to compile its
  host tools (makesdna, makesrna, shader_tool and others) and Python. Blender's update script
  fetches them:

  ```bash
  make update
  ```

- **iOS libraries** (`lib/ios_arm64`, about 1.3 GB unpacked), built for this port. Download
  `lib-ios_arm64.tar.xz` from the [latest release](https://github.com/arshlevon/-S-/releases/latest)
  and unpack it into `lib/`:

  ```bash
  tar -xJf ~/Downloads/lib-ios_arm64.tar.xz -C lib
  ```

  Check that they are complete. This should print `set(PACKAGE_VERSION "5.0.1")`:

  ```bash
  grep 'PACKAGE_VERSION "' lib/ios_arm64/eigen/share/eigen3/cmake/Eigen3ConfigVersion.cmake
  ```

  To build them yourself instead, see Blender's dependency build
  (`build_files/build_environment`), run as `make deps ios`; it takes several hours.

## 3. Configure

In this tree, `APPLE_TARGET_DEVICE` defaults to `ios`, so a plain Xcode configure targets the
iPad:

```bash
cmake -S . -B ../build_ios -G Xcode -DCMAKE_BUILD_TYPE=Release
```

### If CMake says "Missing required Ceres dependency: Eigen version 5.0.1"

The Eigen folder in `lib/ios_arm64` is missing, incomplete or another version, and CMake may have
found a different Eigen on your Mac. Move the iOS libraries aside and unpack the archive again:

```bash
mv lib/ios_arm64 ../ios_arm64_old
```

```bash
tar -xJf ~/Downloads/lib-ios_arm64.tar.xz -C lib
```

Run the check in step 2, then configure into a new build folder (another name after `-B`, used in
the later steps too). If the check prints 5.0.1 and CMake still stops, please
[open an issue](https://github.com/arshlevon/-S-/issues) with CMake's output and the `Eigen3_DIR`
line of `CMakeCache.txt` in the build folder.

## 4. Build and sign

Replace `YOURTEAMID` with your Apple team ID (Xcode > Settings > Accounts shows it), and
`com.yourname.s` with a bundle identifier of your own:

```bash
xcodebuild -project ../build_ios/Blender.xcodeproj -target install -configuration Release -sdk iphoneos -allowProvisioningUpdates -allowProvisioningDeviceRegistration DEVELOPMENT_TEAM=YOURTEAMID CODE_SIGN_STYLE=Automatic CODE_SIGN_IDENTITY="Apple Development" PRODUCT_BUNDLE_IDENTIFIER=com.yourname.s build
```

The app is then at `../build_ios/bin/Release/Blender.app`.

The install step copies Blender's data (`Assets`) into the bundle after Xcode signed it, so the
bundle must be signed again, every nested binary included (Python's extension modules are loose
`.so` files under `Assets`). With your "Apple Development" identity:

```bash
APP=../build_ios/bin/Release/Blender.app
codesign -d --entitlements - --xml "$APP" > /tmp/s-entitlements.plist
find "$APP" -type f \( -name '*.so' -o -name '*.dylib' \) -exec codesign -f -s "Apple Development" --timestamp=none {} \;
codesign -f -s "Apple Development" --timestamp=none --entitlements /tmp/s-entitlements.plist --generate-entitlement-der "$APP"
codesign --verify --deep --strict "$APP"
```

## 5. Install on the iPad

```bash
xcrun devicectl list devices
```

```bash
xcrun devicectl device install app --device <your-iPad-id> ../build_ios/bin/Release/Blender.app
```

When the app's signing expires, repeat steps 4 and 5.

## Making an .ipa for others

First package the app, with a bundle identifier of your own. This moves its libraries and Python
modules to where sideloading tools sign them:

```bash
python3 release/ios/tools/package_testflight.py ../build_ios/bin/Release/Blender.app ~/Desktop/S.xcarchive --bundle-id com.example.s --build 1
```

Then `release/ios/tools/package_ipa.sh` turns the packaged app into an `.ipa` for sideloading:

```bash
zsh release/ios/tools/package_ipa.sh ~/Desktop/S.xcarchive/Products/Applications/Blender.app ~/Desktop/S.ipa
```

The `.ipa` has no provisioning profile and no certificate: whoever installs it signs it with their
own Apple ID. Only the app's main executable has a signature, an ad-hoc one that names nobody and asks
for the larger memory allowance. Whether a sideloaded app then gets it is not yet checked on an iPad.
The bundle identifier stays in the app, so choose one that doesn't hold your team ID.

## Notes

- These steps are the ones used for the beta on one Mac. On that same Mac a fresh clone of beta 1.06
  got through step 3 on 27 December 2026, with the macOS libraries copied from an earlier checkout;
  building from it, and any other Mac, has not been tried yet. If a step fails, please [open an issue](https://github.com/arshlevon/-S-/issues)
  with the error.
- The host tools build inside the iOS build (a `build_darwin_tools` folder in the build
  directory), from `lib/macos_arm64`.
