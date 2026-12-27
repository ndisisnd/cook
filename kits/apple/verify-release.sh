#!/bin/bash
# Apple kit: the release check from standards/apple/refs/tooling.md (keep the two in step).
#   verify-release.sh <App.app | bare binary> [--local]   (--local skips notarization)
APP="$1"
set -e
codesign --verify --deep --strict "$APP"
codesign -d --verbose=2 "$APP" 2>&1 | grep -q 'flags=.*runtime'
# Read first, then search: in one pipe, a codesign failure would look like "nothing found".
ENTS=$(codesign -d --entitlements - --xml "$APP" 2>/dev/null)
if grep -qE 'get-task-allow|security\.cs\.' <<<"$ENTS"; then
  echo "verify-release: $APP has a debug or hardened-runtime exception entitlement" >&2
  exit 1
fi
if [ -d "$APP" ]; then
  NAME=$(/usr/libexec/PlistBuddy -c "Print CFBundleExecutable" "$APP/Contents/Info.plist")
  lipo -info "$APP/Contents/MacOS/$NAME"
else
  lipo -info "$APP"
fi
if [ "$2" != "--local" ]; then
  ditto -c -k --keepParent "$APP" "$APP.zip"
  xcrun notarytool submit "$APP.zip" --keychain-profile notary --wait
  xcrun stapler staple "$APP" && spctl -a -vv "$APP"
fi
