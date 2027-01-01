# StealthBrowser preview builds

Use a test device. These builds have no auto-updater or independent security audit. They do not provide anonymity or change the device MAC address. Check the SHA-256 digest on the GitHub release before installing.

## Windows

Run the x64 installer on Windows 11. It installs for the current user without administrator access. The executable has no Authenticode signature. The desktop workflow uses Python 3.12, PyInstaller and Inno Setup. The optional proxy argument is available on the installed StealthBrowser.exe.

## Android

The preview APK targets Android 15 and requires Android 9 or later and an up-to-date System WebView. The package ID is `web.grokchan530.stealthbrowser.preview`. Its separate preview signing certificate has SHA-256 fingerprint `7b2ef6a3f1ebe9fd79147f23a33887d39304889e074ceda590812973973f8bb6`. The preview key is separate from any future production identity.

Android uses a single Chromium-based WebView. Only Internet permission is requested. HTTPS is required. Cookies and DOM storage are disabled, which can break logins. The Private menu controls scripts and images. Reset clears history, web storage and cache. WebView may still write data to disk. Android lacks the desktop proxy switch and canvas and WebGL protections.

To rebuild, use JDK 17, Android SDK Platform 35 and Build Tools 35.0.0 on Linux. Set ANDROID_HOME to the SDK root, STEALTH_KEYSTORE to the absolute path of a private single-key PKCS12 keystore, and STEALTH_PASSWORD through a secure environment binding. Run `android/build.sh`. With a JRE instead of a JDK, ECJ_JAR can point to Eclipse ECJ 3.40.0. A build signed with a different key requires removing the old preview first. Never commit signing keys.

## macOS

Use the ZIP matching your CPU on macOS 14 or newer. Unzip the app before launching. The portable bundles include Python 3.13 and Qt WebEngine. They lack Developer ID signing and notarization. Gatekeeper may prevent launch. If so, use the reviewed source in a local virtual environment. To assemble a bundle with verified Python and Qt downloads, run `packaging/mac-portable.sh arm64` or `packaging/mac-portable.sh x86_64` from the checkout.

## iOS

The iOS build uses a single WebKit view and a nonpersistent website data store. It supports HTTPS navigation, DuckDuckGo searches, JavaScript control and session reset. It does not include desktop fingerprint or proxy settings. Run `ios/build.sh` on macOS with Xcode and the iPhoneOS SDK to compile an ARM64 IPA for iOS 16 or newer. An unsigned archive requires signing and provisioning with your own Apple developer identity before installation. It is not a TestFlight or App Store distribution.
