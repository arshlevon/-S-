#!/bin/zsh
# -=S=-: package a built iPad app as an .ipa for sideloading, signed by nobody.
#
# Usage: release/ios/tools/package_ipa.sh <path/to/Blender.app> <out.ipa>
#
# The result carries no provisioning profile and no signer's name: whoever installs it signs it
# with their own Apple ID (Sideloadly, AltStore, SideStore, or Xcode's codesign). Every Mach-O file
# in the bundle (the app, its dylibs and Python's extension modules) is left unsigned, so the
# signing tool must sign all of them; see doc/ipad/INSTALL.md. The one exception is the app's own
# executable: an ad-hoc signature (no certificate, no team) that holds one entitlement, the larger
# memory limit.
set -euo pipefail

APP_IN=${1:?usage: package_ipa.sh <Blender.app> <out.ipa>}
OUT=${2:?usage: package_ipa.sh <Blender.app> <out.ipa>}
[[ -d "$APP_IN" && -f "$APP_IN/Info.plist" ]] || { echo "not an app bundle: $APP_IN" >&2; exit 2; }

STAGE=$(mktemp -d -t s-ipa)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/Payload"
ditto "$APP_IN" "$STAGE/Payload/$(basename "$APP_IN")"
APP="$STAGE/Payload/$(basename "$APP_IN")"

# The builder's profile names their team and devices: it never ships.
rm -f "$APP/embedded.mobileprovision"

# Python's build-time folder (config-3.13-*: Makefile, libpython .a, python.o) is only for compiling
# extensions, which the iPad never does. Its python.o is a Mach-O OBJECT file, and AltStore and
# SideStore's signer (ldid) stops on it: "ldid.cpp(869): _assert(): ... MH_EXECUTE || MH_DYLIB ||
# MH_DYLINKER || MH_BUNDLE" (GitHub issues 23, 31, 35, 36, 38; Sideloadly skips such files).
find "$APP" -type d -name 'config-3.*' -path '*/python*/lib/python3.*/*' -prune -exec rm -rf {} +

# Signatures name the signer's certificate (and so their Apple ID): remove every one.
echo "==> Removing signatures"
find "$APP" -type d -name _CodeSignature -prune -exec rm -rf {} +
find "$APP" -type f -print0 | while IFS= read -r -d '' f; do
  file -b "$f" | grep -q 'Mach-O' || continue
  codesign --remove-signature "$f" 2>/dev/null || true
done

# -=S=- (usd, 12-24) The builder's home folder, so the name of their account on the Mac, is in every
# compiled Python file and in the build paths inside the binaries. None of those paths exists on an
# iPad: each is overwritten with x, the same length, so nothing in a file moves. Before the
# signature below, which covers the executable's bytes.
BUILDER_HOME=${HOME%/}
BLANK_HOME="/$(printf '%*s' $(( ${#BUILDER_HOME} - 1 )) '' | tr ' ' x)"
export BUILDER_HOME BLANK_HOME
# (Exit 1 is grep's "in no file".)
names_builder() { LC_ALL=C /usr/bin/grep -rlaF "$@" -- "$BUILDER_HOME" "$APP" || (( $? == 1 )); }
echo "==> Blanking the builder's home folder"
names_builder --null |
  LC_ALL=C xargs -0 /usr/bin/perl -pi -e 's/\Q$ENV{BUILDER_HOME}\E/$ENV{BLANK_HOME}/g'

# -=S=- (usd, 12-24, GitHub issue 50) The sideloaders read what an app asks for from the
# entitlements in its executable's signature. With every signature gone nothing asked for the larger
# memory limit (the TestFlight build's signature does), and a sideloaded 1.05 was closed by the
# system at about 3.4 GiB. So the executable alone is signed again, ad-hoc ("-": no certificate),
# with that one entitlement. Signed outside the bundle: in it, codesign would sign the bundle and
# add _CodeSignature. A signer replaces this signature with its own.
MEMORY=com.apple.developer.kernel.increased-memory-limit
EXE=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$APP/Info.plist")
APP_ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Info.plist")
[[ -n "$EXE" && -f "$APP/$EXE" ]] || { echo "no main executable in the app: '$EXE'" >&2; exit 3; }
echo "==> Asking for the larger memory limit (ad-hoc, the main executable only)"
WORK="$STAGE/sign"
mkdir -p "$WORK"
echo '{"'$MEMORY'":true}' | plutil -convert xml1 -o "$WORK/entitlements.plist" -
mv "$APP/$EXE" "$WORK/$EXE"
codesign -f -s - -i "$APP_ID" --timestamp=none --entitlements "$WORK/entitlements.plist" \
  --generate-entitlement-der "$WORK/$EXE"
mv "$WORK/$EXE" "$APP/$EXE"

# Whether $1's signature is that one and nothing more: ad-hoc, no certificate, no team, the memory
# limit its only entitlement. Says what is wrong.
only_asks_for_memory() {
  local info ents
  info=$(codesign -d --verbose=4 "$1" 2>&1) || { echo "it has no signature"; return 1; }
  print -r -- "$info" | grep -qx 'Signature=adhoc' || { echo "not an ad-hoc signature"; return 1; }
  print -r -- "$info" | grep -q '^Authority=' && { echo "it names a certificate"; return 1; }
  print -r -- "$info" | grep -qx 'TeamIdentifier=not set' || { echo "it names a team"; return 1; }
  ents=$(codesign -d --entitlements - --xml "$1" 2>/dev/null |
    plutil -convert json -o - - 2>/dev/null)
  [[ "$ents" == "{\"$MEMORY\":true}" ]] || {
    echo "its entitlements are not the memory limit alone"; return 1
  }
}

# Anything left that names a signer is a fault: stop rather than publish it.
if find "$APP" -name embedded.mobileprovision -o -name _CodeSignature | grep -q .; then
  echo "a profile or signature folder is still in the bundle" >&2; exit 3
fi
named=$(names_builder)
[[ -z "$named" ]] || {
  echo "the builder's home folder is still in:" >&2
  echo "$named" | head -5 | sed "s#^$APP/#  #" >&2; exit 3
}
left=0
while IFS= read -r -d '' f; do
  file -b "$f" | grep -q 'Mach-O' || continue
  if [[ "$f" == "$APP/$EXE" ]]; then
    why=$(only_asks_for_memory "$f") || {
      echo "the main executable's signature: $why" >&2; left=1
    }
    continue
  fi
  if codesign -d "$f" > /dev/null 2>&1; then echo "still signed: ${f#$STAGE/}" >&2; left=1; fi
done < <(find "$APP" -type f -print0)
(( left == 0 )) || exit 3

# Every Mach-O must be a kind a sideloading signer signs: ldid (AltStore, SideStore) accepts only
# executables, dylibs, the dynamic linker and bundles, and refuses the whole .ipa otherwise.
bad=0
while IFS= read -r -d '' f; do
  file -b "$f" | grep -q 'Mach-O' || continue
  t=$(otool -hv "$f" 2>/dev/null | awk '/MH_MAGIC/ { print $5; exit }')
  case "$t" in EXECUTE|DYLIB|DYLINKER|BUNDLE) ;; *) echo "a Mach-O the sideloaders cannot sign ($t): ${f#$STAGE/}" >&2; bad=1 ;; esac
done < <(find "$APP" -type f -print0)
(( bad == 0 )) || exit 3

# Sideloading signers (AltStore and SideStore's AltSign) sign the app's executable, Frameworks/ and
# PlugIns/ only: a Mach-O anywhere else stays unsigned and dyld stops the app at launch (beta 1.05's
# first .ipa, made from the raw bin/Release app with 36 dylibs in Assets/lib and 59 loose Python .so).
# Give this the PACKAGED app (release/ios/tools/package_testflight.py's output), never bin/Release.
loose=0
while IFS= read -r -d '' f; do
  file -b "$f" | grep -q 'Mach-O' || continue
  r=${f#$APP/}
  [[ "$r" == "$EXE" || "$r" == Frameworks/* || "$r" == PlugIns/* ]] && continue
  (( loose < 5 )) && echo "a Mach-O outside Frameworks/ (the sideloaders leave it unsigned): $r" >&2
  loose=$((loose + 1))
done < <(find "$APP" -type f -print0)
(( loose == 0 )) || { echo "$loose Mach-O files outside Frameworks/: package the app with package_testflight.py first" >&2; exit 3; }
[[ -d "$APP/Frameworks" ]] || { echo "no Frameworks/ folder: package the app with package_testflight.py first" >&2; exit 3; }

# AltStore's re-pack turns a symlink into a small file holding the link's text: dyld then finds a
# file that is not Mach-O and stops the app at launch (beta 1.05's first .ipa: Assets/lib/libz.1.dylib,
# "slice is not valid mach-o file"). No symlinks anywhere in the app.
links=$(find "$APP" -type l)
[[ -z "$links" ]] || { echo "symlinks in the app (sideloaders break them):" >&2; echo "$links" | head -5 | sed "s#^$APP/#  #" >&2; exit 3; }

echo "==> Zipping"
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
(cd "$STAGE" && zip -qry -X "$OUT:A" Payload)
echo "ipa: $OUT ($(du -h "$OUT" | cut -f1))"
