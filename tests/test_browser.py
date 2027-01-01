"""Integration checks with a local, non-forwarding HTTP proxy."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time
import unittest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWebEngineWidgets import QWebEngineView

from browser import Browser
from privacy import Attr
from stealth import application
from widgets import Home


class Fixture(BaseHTTPRequestHandler):
    def do_CONNECT(self):
        self.server.urls.append(self.path)
        self.send_error(403)

    def do_GET(self):
        self.server.urls.append(self.path)
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        if self.path.endswith('/frame'):
            self.wfile.write(b"""
                <script>
                try {
                  localStorage.id = "third";
                  parent.postMessage(localStorage.id, "http://fixture.test");
                } catch {
                  parent.postMessage("denied", "http://fixture.test");
                }
                </script>""")
            return
        if self.path.endswith('/embed'):
            self.wfile.write(b"""
                <script>onmessage = event => document.title = event.data</script>
                <iframe src="http://other.test/frame"></iframe>""")
            return
        self.wfile.write(b'''<title>Private fixture</title><script>
          document.title = "JavaScript ran";
          if (location.pathname == "/write") {
            document.cookie = "id=test";
            localStorage.id = "test";
          }
          </script><a href="/page">Next page</a>''')

    def log_message(self, *args):
        pass


def wait_for(predicate):
    deadline = time.monotonic() + 8
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('Timed out waiting for browser state')
        QTest.qWait(20)


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Fixture)
        cls.server.urls = []
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.proxy = f'http://127.0.0.1:{cls.server.server_port}'
        cls.app = application(cls.proxy)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.window = Browser(self.proxy)
        self.window.show()
        QTest.qWait(30)

    def tearDown(self):
        self.window.close()
        QTest.qWait(75)

    def js(self, script):
        result = []
        self.window.current().page().runJavaScript(script, result.append)
        wait_for(lambda: result)
        return result[0]

    def test_tabs(self):
        w = self.window
        self.assertTrue(w.profile.isOffTheRecord())
        first = w.current()
        QTest.keyClick(first.search, Qt.Key_T, Qt.ControlModifier)
        self.assertEqual(w.tabs.count(), 2)
        w.close_tab(1)
        self.assertIs(w.current(), first)
        w.private.click()
        self.assertTrue(w.controls.isVisible())
        self.assertTrue(w.profile.settings().testAttribute(Attr.WebRTCPublicInterfacesOnly))
        self.assertFalse(w.profile.settings().testAttribute(Attr.ReadingFromCanvasEnabled))
        self.assertFalse(w.profile.settings().testAttribute(Attr.WebGLEnabled))

    def test_network_and_reset(self):
        w = self.window
        target = 'http://fixture.test/write'
        w.current().search.setText(target)
        QTest.keyClick(w.current().search, Qt.Key_Return)
        self.assertIsInstance(w.current(), Home)
        self.assertTrue(w.notice.isVisible())
        self.assertNotIn(target, self.server.urls)
        w.controls.switches['https'].click()
        w.navigate(target)
        self.assertIsInstance(w.current(), QWebEngineView)
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        self.assertIn(target, self.server.urls)
        self.assertEqual(self.js('document.cookie'), 'id=test')
        self.assertEqual(self.js('localStorage.id'), 'test')
        self.assertTrue(self.js('document.createElement("canvas").getContext("webgl") === null'))
        w.new_tab()
        w.navigate('http://fixture.test/page')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        self.assertEqual(self.js('document.cookie'), 'id=test')
        w.end_session()
        w.start_session()
        self.assertEqual(w.tabs.count(), 1)
        w.navigate('http://fixture.test/page')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        self.assertEqual(self.js('document.cookie'), '')
        self.assertTrue(self.js('localStorage.id === undefined'))
        w.controls.switches['scripts'].click()
        w.navigate('http://fixture.test/blocked')
        wait_for(lambda: w.current().title() == 'Private fixture' and not w.current().page().isLoading())

    def test_https_uses_proxy(self):
        self.window.navigate('tunnel.test')
        wait_for(lambda: 'tunnel.test:443' in self.server.urls)
        wait_for(lambda: self.window.notice.isVisible())

    def test_third_party_storage(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/embed')
        wait_for(lambda: w.current().title() == 'denied')
        w.controls.switches['third_party'].click()
        w.reload()
        wait_for(lambda: w.current().title() == 'third')

    def test_navigation(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/start')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        view = w.current()
        wait_for(lambda: not view.page().isLoading())
        QTest.mouseClick(view.focusProxy(), Qt.LeftButton, Qt.NoModifier, QPoint(19, 16))
        wait_for(lambda: view.url().path() == '/page' and not view.page().isLoading())
        wait_for(lambda: w.back.isEnabled())
        w.back.click()
        wait_for(lambda: w.address.text() == 'http://fixture.test/start')
        w.forward.click()
        wait_for(lambda: w.address.text() == 'http://fixture.test/page')
        w.new_tab()
        w.tabs.setCurrentIndex(0)
        self.assertEqual(w.address.text(), 'http://fixture.test/page')
