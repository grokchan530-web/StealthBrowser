#!/usr/bin/env python3
"""Start StealthBrowser using the embedded Chromium sandbox."""
import argparse
import os
import sys

from PySide6.QtWidgets import QApplication
from privacy import proxy_address


def application(proxy=None):
    if os.environ.get('QTWEBENGINE_DISABLE_SANDBOX') or os.environ.get('QTWEBENGINE_REMOTE_DEBUGGING'):
        raise RuntimeError('Unset Qt sandbox and remote debugging overrides to run StealthBrowser.')
    flags = ['--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
             '--disable-quic', '--disable-background-networking']
    if proxy:
        flags.append('--proxy-server=' + proxy_address(proxy))
    os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = ' '.join(flags)
    app = QApplication([sys.argv[0]])
    app.setApplicationName('StealthBrowser')
    return app


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Launch a fresh private Chromium session')
    parser.add_argument('--proxy', type=proxy_address, metavar='http://host:port',
                        help='Use an HTTP proxy for web requests, including HTTPS tunnels')
    args = parser.parse_args()
    app = application(args.proxy)
    from browser import Browser
    window = Browser(args.proxy)
    window.show()
    sys.exit(app.exec())
