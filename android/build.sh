#!/usr/bin/env bash
# Build the preview without Gradle. Keystore and password must be supplied externally.
set -euo pipefail
cd "$(dirname "$0")"
: "${ANDROID_HOME:?Set ANDROID_HOME to the SDK root}"
: "${STEALTH_KEYSTORE:?Provide a PKCS12 preview keystore}"
: "${STEALTH_PASSWORD:?Provide the signing password in the environment}"
tools="$ANDROID_HOME/build-tools/35.0.0"
jar="$ANDROID_HOME/platforms/android-35/android.jar"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/classes" ../release
out=../release/StealthBrowser-Android-preview.apk
"$tools/aapt2" compile --dir res -o "$work/res.zip"
"$tools/aapt2" link -I "$jar" --manifest AndroidManifest.xml --java "$work" \
    -o "$work/app.apk" "$work/res.zip"
sources=(src/*.java "$work"/web/grokchan530/stealthbrowser/preview/R.java)
if [[ -n ${ECJ_JAR:-} ]]; then
    java -jar "$ECJ_JAR" -1.8 -proc:none -bootclasspath "$jar:$tools/core-lambda-stubs.jar" -d "$work/classes" "${sources[@]}"
else
    javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$jar:$tools/core-lambda-stubs.jar" -d "$work/classes" "${sources[@]}"
fi
"$tools/d8" --min-api 28 --lib "$jar" --output "$work" "$work"/classes/web/grokchan530/stealthbrowser/preview/*.class
(cd "$work"; "$tools/aapt" add app.apk classes.dex)
"$tools/zipalign" -f 4 "$work/app.apk" "$work/aligned.apk"
"$tools/apksigner" sign --ks "$STEALTH_KEYSTORE" --ks-pass env:STEALTH_PASSWORD \
    --out "$out" "$work/aligned.apk"
"$tools/zipalign" -c 4 "$out"
"$tools/apksigner" verify --verbose --print-certs "$out"
