#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
app="$work/Payload/Stealth.app"
mkdir -p "$app" release
xcrun --sdk iphoneos swiftc -parse-as-library -O -swift-version 5 \
  -target arm64-apple-ios16.0 -sdk "$(xcrun --sdk iphoneos --show-sdk-path)" \
  ios/Stealth.swift -o "$app/Stealth"
cp ios/Info.plist "$app/"
plutil -lint "$app/Info.plist"
xcrun lipo "$app/Stealth" -verify_arch arm64
out="$PWD/release/StealthBrowser-iOS-unsigned.ipa"
(cd "$work"; zip -qr "$work/result.ipa" Payload)
cp "$work/result.ipa" "$out"
unzip -t "$out"
