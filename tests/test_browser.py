"""Integration checks with a local, non-forwarding HTTP proxy."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import tempfile
from pathlib import Path
import threading
import time
import unittest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWebEngineWidgets import QWebEngineView

from browser import Browser
from privacy import Attr
from stealth import Instance, application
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
        if self.path.endswith('/popup'):
            self.wfile.write(b'<a style="display:block;padding:18px" target="_blank" href="/page">New tab</a>')
            return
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

    def test_home_in_place(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/page')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        page = w.current()
        w.home_button.click()
        self.assertEqual(w.tabs.count(), 1)
        self.assertIsInstance(w.current(), Home)
        self.assertEqual(w.address.text(), '')
        w.back.click()
        self.assertIs(w.current(), page)
        self.assertEqual(w.address.text(), 'http://fixture.test/page')
        w.back.click()
        self.assertIsInstance(w.current(), Home)
        w.forward.click()
        self.assertIs(w.current(), page)

    def test_link_opens_in_browser(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/popup')
        first = w.current()
        wait_for(lambda: first.url().path() == '/popup' and not first.page().isLoading())
        QTest.mouseClick(first.focusProxy(), Qt.LeftButton, Qt.NoModifier, QPoint(27, 24))
        wait_for(lambda: w.tabs.count() == 2 and w.current().url().path() == '/page')
        self.assertIs(w.current().window(), w)
        self.assertIs(w.current().page().profile(), first.page().profile())
        w.close_tab(1)
        self.assertIs(w.current(), first)

    def test_tab_movement(self):
        w = self.window
        first = w.current()
        w.new_tab()
        second = w.current()
        w.tabs.moveTab(1, 0)
        self.assertIs(w.current(), second)
        w.tabs.tabButton(0, w.tabs.ButtonPosition.RightSide).click()
        self.assertIs(w.current(), first)

    def test_search_uses_embedded_chromium(self):
        w = self.window
        self.server.urls.clear()
        w.current().search.setText('a search')
        QTest.keyClick(w.current().search, Qt.Key_Return)
        wait_for(lambda: 'www.google.com:443' in self.server.urls)
        self.assertEqual(w.tabs.count(), 1)
        self.assertIs(w.current().window(), w)
        self.assertIsInstance(w.current(), QWebEngineView)

    def test_menu_shortcuts(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/page')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        w.show_find()
        w.find_input.setText('next')
        w.find_next()
        w.escape()
        self.assertFalse(w.find_bar.isVisible())
        w.zoom(.1)
        self.assertGreater(w.current().zoomFactor(), 1)
        w.zoom(0)
        self.assertEqual(w.current().zoomFactor(), 1)

    def test_second_launch_reuses_window(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Instance(None, Path(folder))
            self.assertTrue(first.acquire())
            try:
                first.watch(self.window)
                self.window.showMinimized()
                second = Instance(None, Path(folder))
                self.assertFalse(second.acquire())
                wait_for(lambda: not self.window.isMinimized())
            finally:
                first.close()

    def test_address_bar_is_not_rewritten_while_typing(self):
        w = self.window
        w.controls.switches['https'].click()
        w.navigate('http://fixture.test/page')
        wait_for(lambda: w.current().title() == 'JavaScript ran')
        w.focus_address()
        QTest.keyClicks(w.address, 'my search')
        w.update_tab(w.pages.currentWidget())
        self.assertEqual(w.address.text(), 'my search')
        w.escape()
        self.assertEqual(w.address.text(), 'http://fixture.test/page')
