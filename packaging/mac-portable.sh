#!/usr/bin/env bash
# Assemble Apple Silicon binaries on Linux when hosted macOS runners are unavailable.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base="StealthBrowser.app/Contents"
app="$work/$base"
mkdir -p "$app/MacOS" "$app/Resources" release
curl --fail --location --retry 3 'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-apple-darwin-install_only.tar.gz' -o "$work/python.tar.gz"
echo "181427362c2020b901e316118aecf7f1c8960a5cba34981c597e2dde35b01793  $work/python.tar.gz" | sha256sum -c
tar xzf "$work/python.tar.gz" -C "$app/Resources"
python3 -m pip install --no-cache-dir --platform macosx_14_0_arm64 --python-version 3.13 \
    --implementation cp --abi cp313 --only-binary=:all: --no-compile \
    --target "$app/Resources/python/lib/python3.13/site-packages" -r requirements.txt
cp artwork.py browser.py widgets.py privacy.py stealth.py "$app/Resources/"
cat > "$app/MacOS/StealthBrowser" <<'LAUNCH'
#!/bin/sh
set -eu
cd "$(dirname "$0")/../Resources"
exec ./python/bin/python3.13 -EsB stealth.py "$@"
LAUNCH
chmod +x "$app/MacOS/StealthBrowser"
python3 - "$app/Info.plist" <<'PY'
import plistlib, sys
with open(sys.argv[1], 'wb') as out:
    plistlib.dump(dict(CFBundleName="StealthBrowser", CFBundleExecutable="StealthBrowser",
                      CFBundleIdentifier="web.grokchan530.StealthBrowser",
                      CFBundleShortVersionString="0.1.0", CFBundleVersion="1",
                      CFBundlePackageType="APPL", LSMinimumSystemVersion="14.0",
                      NSHighResolutionCapable=True), out)
PY
file "$app/Resources/python/bin/python3.13" | grep arm64
qt="$app/Resources/python/lib/python3.13/site-packages/PySide6/Qt"
file "$qt/plugins/platforms/libqcocoa.dylib" | grep arm64
test -x "$qt/lib/QtWebEngineCore.framework/Versions/A/Helpers/QtWebEngineProcess.app/Contents/MacOS/QtWebEngineProcess"
(cd "$work"; zip -1qry mac.zip StealthBrowser.app)
unzip -tq "$work/mac.zip"
mv "$work/mac.zip" release/StealthBrowser-macOS-arm64.zip
