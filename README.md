# StealthBrowser

[Preview downloads](https://github.com/grokchan530-web/StealthBrowser/releases/tag/v0.1.0-preview.1) · [Platform differences and build instructions](docs/releases.md)

A small desktop browser built with Python and Qt WebEngine, which embeds Chromium. The start page is drawn locally. Typing in the search box makes no suggestion requests. Submitting a search sends it to Google. Open **⋮ → About StealthBrowser** to see the running Chromium version.

![StealthBrowser start page with privacy controls open](docs/private-session.png)

## Windows desktop

Install the [Windows x64 0.1.1 EXE](https://github.com/grokchan530-web/StealthBrowser/releases/download/v0.1.0-preview.1/StealthBrowser-0.1.1-Windows-x64.exe) after closing any previous version. The browser has one window per user and proxy configuration. Starting it again brings that window forward. New-window links open in tabs within the same private session. Use **Home** to return to the start screen in the current tab and **Back** to return to the site.

## Run from source

Tested with Python 3.12 on Debian Linux. Use a graphical session, a regular user account and a system that supports the Chromium sandbox.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./stealth
```

With a trusted HTTP proxy already listening on port 8080, launch a separate session with the following command.

```sh
./stealth --proxy http://127.0.0.1:8080
```

The proxy is optional. Only a single HTTP proxy endpoint without embedded credentials is accepted. Chromium requests HTTPS tunnels via CONNECT. Your proxy operator can see destination hosts and may see unencrypted content. Chromium can bypass proxies for loopback traffic. There is no system-wide VPN or network kill switch.

## Browsing

- **Ctrl+L** focuses the address bar. Bare domains use HTTPS. Use **Alt+Left**, **Alt+Right** and **Ctrl+R** for navigation.
- **Ctrl+T**, **Ctrl+Tab** and **Ctrl+W** open, cycle and close tabs. Drag tabs to reorder them.
- **Ctrl+F** finds text on the page. **Ctrl++**, **Ctrl+-** and **Ctrl+0** adjust or reset zoom. **Esc** dismisses Find, reverts an address edit or stops loading.
- **Alt+Home** opens the local start screen in place.
- **Private** or **Ctrl+,** opens the privacy panel. Settings affect all tabs. Reload existing pages after changing settings.
- **New session** closes all tabs and creates a new off-the-record profile with the same switches. Tabs within a session share cookies and storage. Closing the last tab quits the app. A new process starts with default settings.

## Privacy boundaries

| Protection | Default |
| --- | --- |
| Browsing history, HTTP cache, site storage and cookies | Temporary profile with memory cache |
| Plain HTTP and unencrypted WebSockets | Blocked |
| Third-party cookie and storage access | Filtered |
| WebGL and canvas pixel readback | Disabled to reduce fingerprinting |
| JavaScript and automatic images | Allowed, individually switchable |
| Location, camera, microphone and notification permission requests | Denied |
| WebRTC | Public interfaces only, non-proxied UDP restricted |
| File chooser, downloads and certificate exceptions | Disabled |

This is a prototype. Sites may still fingerprint the browser using other signals. Uncommon settings can make a browser more distinctive. A site may infer approximate location from the IP it sees, or learn your address from sign-ins or information you submit. A proxy can change the IP sites see. Check your actual network route before relying on one. No MAC address changes are made. A MAC address identifies a device on its local link and normally does not reach a website.

An off-the-record profile does not erase OS swap, crash data, clipboard contents, server logs or network records. Keep Qt WebEngine updated. This build has no automatic updater or independent security audit.

## Verification

The dependency file pins wheel versions and SHA-256 digests. Pip checks downloads against those digests. Use `git rev-parse --show-object-format` to check your local Git object format and `git fsck --full` to check object integrity. Hashes alone cannot authenticate a publisher or encrypt repository contents.

```sh
.venv/bin/python -m pip check
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
```

The tests use a local non-forwarding proxy and synthetic sites. They check Chromium navigation, cookie and storage isolation, HTTP blocking, proxy use, script controls and input handling. The HTTPS test checks a rejected CONNECT request. It does not establish a connection to a public proxy or verify anonymity. Run on a host that allows Chromium's native process sandbox. Do not disable sandboxing for tests.
