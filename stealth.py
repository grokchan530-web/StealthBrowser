#!/usr/bin/env python3
"""Start StealthBrowser using the embedded Chromium sandbox."""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import time

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtNetwork import QLocalServer, QLocalSocket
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
    app.setStyle('Fusion')
    return app


class Instance:
    """One desktop window per user and network configuration. No browsing data in IPC."""
    def __init__(self, proxy, directory):
        directory.mkdir(parents=True, exist_ok=True)
        suffix = hashlib.sha256(f'{directory}|{proxy}'.encode()).hexdigest()[:24]
        self.name = f'StealthBrowser-{suffix}'
        self.lock = QLockFile(str(directory / (self.name + '.lock')))
        self.lock.setStaleLockTime(0)
        self.server = QLocalServer()
        self.server.setSocketOptions(QLocalServer.UserAccessOption)

    def acquire(self):
        for _ in range(40):
            if self.lock.tryLock(0):
                # Only the lock owner may clean up a stale Unix socket.
                if sys.platform != 'win32':
                    QLocalServer.removeServer(self.name)
                if not self.server.listen(self.name):
                    self.lock.unlock()
                    raise RuntimeError(self.server.errorString())
                return True
            client = QLocalSocket()
            client.connectToServer(self.name)
            if client.waitForConnected(100):
                client.disconnectFromServer()
                return False
            time.sleep(.05)
        raise RuntimeError('Could not contact the existing StealthBrowser window.')

    def watch(self, window):
        def activate():
            while self.server.hasPendingConnections():
                self.server.nextPendingConnection().deleteLater()
            if window.isMinimized():
                window.showNormal()
            window.raise_()
            window.activateWindow()
            QApplication.alert(window)
        self.server.newConnection.connect(activate)

    def close(self):
        self.server.close()
        self.lock.unlock()


def main():
    parser = argparse.ArgumentParser(description='Open StealthBrowser')
    parser.add_argument('--proxy', type=proxy_address, metavar='http://host:port',
                        help='Use an HTTP proxy for web requests, including HTTPS tunnels')
    args = parser.parse_args()
    app = application(args.proxy)
    instance = Instance(args.proxy, Path(QStandardPaths.writableLocation(
        QStandardPaths.AppLocalDataLocation)))
    if not instance.acquire():
        return 0
    try:
        from browser import Browser
        window = Browser(args.proxy)
        instance.watch(window)
        window.show()
        return app.exec()
    finally:
        instance.close()


if __name__ == '__main__':
    sys.exit(main())
