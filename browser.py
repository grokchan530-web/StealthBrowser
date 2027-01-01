from PySide6.QtCore import QPoint, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWebEngineCore import (
    QWebEngineNewWindowRequest, QWebEnginePage, qWebEngineChromiumVersion,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFrame, QLineEdit, QMainWindow, QMenu, QMessageBox, QProgressBar, QStackedWidget,
    QTabBar, QVBoxLayout, QWidget,
)

from artwork import icon
from privacy import Page, Policy, apply_policy, destination, private_profile
from widgets import Controls, Home, STYLE, button, label, row


class Tab(QStackedWidget):
    """Keep the live page and its native history when switching to the local start page."""
    changed = Signal()

    def __init__(self, browser):
        super().__init__(browser.pages)
        self.home = Home(browser)
        self.addWidget(self.home)
        self.view = None
        self.changed.connect(lambda: browser.update_tab(self))
        self.progress = 100
        self.message = ''
        self.home_is_back = True

    def ensure_view(self, browser):
        if self.view is None:
            page = Page(browser.profile, self)
            self.view = QWebEngineView(page, self)
            page.setParent(self.view)
            self.addWidget(self.view)
            self.view.titleChanged.connect(self.changed)
            self.view.urlChanged.connect(self.changed)
            self.view.loadStarted.connect(self.started)
            self.view.loadProgress.connect(self.progress_changed)
            page.loadingChanged.connect(self.loading_changed)
            page.blocked.connect(self.warn)
            page.newWindowRequested.connect(browser.open_link)
        self.home.search.clear()
        self.setCurrentWidget(self.view)
        self.home_is_back = True
        self.message = ''
        return self.view

    def started(self):
        self.progress = 0
        self.message = ''
        self.changed.emit()

    def progress_changed(self, value):
        self.progress = value
        self.changed.emit()

    def loading_changed(self, info):
        status = info.status().name
        if status != 'LoadStartedStatus':
            self.progress = 100
        if status == 'LoadFailedStatus' and not self.message:
            self.message = 'Page could not load. Check the address, connection and privacy controls.'
        self.changed.emit()

    def warn(self, text):
        self.message = text
        self.changed.emit()


class Browser(QMainWindow):
    def __init__(self, proxy=None):
        super().__init__()
        self.proxy = proxy
        self.policy = Policy()
        self.setWindowTitle('StealthBrowser')
        self.setWindowIcon(icon('ghost'))
        self.setStyleSheet(STYLE)
        self.resize(1240, 820)
        self.setMinimumSize(720, 470)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        strip = QFrame()
        strip.setObjectName('tabs')
        tabs = row(strip, 4, (9, 6, 8, 0))
        layout.addWidget(strip)
        self.tabs = QTabBar()
        self.tabs.setDocumentMode(True)
        self.tabs.setExpanding(False)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.ElideRight)
        self.tabs.setDrawBase(False)
        self.tabs.setIconSize(QSize(18, 18))
        self.tabs.setSelectionBehaviorOnRemove(QTabBar.SelectRightTab)
        self.tabs.setMovable(True)
        tabs.addWidget(self.tabs)
        tabs.addWidget(button('plus', 'New tab (Ctrl+T)', self.new_tab))
        tabs.addStretch()

        toolbar = QFrame()
        toolbar.setObjectName('toolbar')
        layout.addWidget(toolbar)
        nav = row(toolbar, 4, (10, 7, 10, 5))
        self.back = button('back', 'Back', lambda: self.history(-1))
        self.forward = button('next', 'Forward', lambda: self.history(1))
        self.refresh = button('refresh', 'Reload (Ctrl+R)', self.stop_or_reload)
        self.home_button = button('home', 'Home (Alt+Home)', self.go_home)
        for item in (self.back, self.forward, self.refresh, self.home_button):
            item.setFixedSize(34, 34)
            nav.addWidget(item)
        nav.addSpacing(6)
        self.address = QLineEdit()
        self.address.setObjectName('address')
        self.address.setAccessibleName('Address bar')
        self.address.setPlaceholderText('Search Google or type a URL')
        self.address.setFixedHeight(38)
        self.address.setLayoutDirection(Qt.LeftToRight)
        self.address.returnPressed.connect(lambda: self.navigate(self.address.text()))
        self.address.editingFinished.connect(self.restore_address)
        self.indicator = self.address.addAction(icon('ghost'), QLineEdit.LeadingPosition)
        self.indicator.setEnabled(False)
        nav.addWidget(self.address, 1)
        nav.addSpacing(8)
        self.private = button('shield', 'Private', self.toggle_controls, 'private', '#d2b0ff')
        self.private.setToolTip('Privacy controls (Ctrl+,)')
        self.private.setCheckable(True)
        nav.addWidget(self.private)
        menu_button = button('menu', 'Browser menu', self.show_menu)
        menu_button.setFixedSize(34, 34)
        self.menu_button = menu_button
        nav.addWidget(menu_button)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(2)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.find_bar = QFrame()
        self.find_bar.setObjectName('findBar')
        find = row(self.find_bar, 5, (10, 3, 10, 6))
        find.addStretch()
        self.find_input = QLineEdit()
        self.find_input.setObjectName('findInput')
        self.find_input.setPlaceholderText('Find in page')
        self.find_input.returnPressed.connect(self.find_next)
        self.find_input.textChanged.connect(lambda _: self.find_next())
        find.addWidget(self.find_input)
        find.addWidget(button('back', 'Previous match', lambda: self.find_next(True)))
        find.addWidget(button('next', 'Next match', self.find_next))
        find.addWidget(button('close', 'Close find bar', self.close_find))
        self.find_bar.hide()
        layout.addWidget(self.find_bar)
        self.notice = label('', 'notice')
        self.notice.setAlignment(Qt.AlignCenter)
        self.notice.setWordWrap(True)
        self.notice.hide()
        layout.addWidget(self.notice)
        body = row(gap=0)
        layout.addLayout(body, 1)
        self.pages = QStackedWidget()
        body.addWidget(self.pages, 1)
        self.controls = Controls(self)
        self.controls.changed.connect(self.change_policy)
        self.controls.hide()
        body.addWidget(self.controls)
        self.tabs.currentChanged.connect(self.select_tab)
        self.tabs.tabMoved.connect(self.move_tab)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.menu = QMenu(self)
        self.web_actions = []
        for title, key, handler, web in [
            ('New tab', 'Ctrl+T', self.new_tab, False),
            ('Close tab', 'Ctrl+W', lambda: self.close_tab(self.tabs.currentIndex()), False),
            ('Find in page', 'Ctrl+F', self.show_find, True),
            ('Zoom in', 'Ctrl++', lambda: self.zoom(.1), True),
            ('Zoom out', 'Ctrl+-', lambda: self.zoom(-.1), True),
            ('Actual size', 'Ctrl+0', lambda: self.zoom(0), True),
            ('Privacy controls', 'Ctrl+,', self.toggle_controls, False),
            ('New session', '', self.confirm_reset, False),
            ('About StealthBrowser', '', self.about, False),
            ('Quit', 'Ctrl+Q', self.close, False),
            ('', 'Ctrl+L', self.focus_address, False),
            ('', 'Alt+Home', self.go_home, False),
            ('', 'Ctrl+R', self.reload, True), ('', 'F5', self.reload, True),
            ('', 'Ctrl+=', lambda: self.zoom(.1), True),
            ('', 'Escape', self.escape, False),
            ('', 'Ctrl+Tab', lambda: self.cycle(1), False),
            ('', 'Ctrl+Shift+Tab', lambda: self.cycle(-1), False),
            ('', 'Alt+Left', self.back.click, False), ('', 'Alt+Right', self.forward.click, False),
        ]:
            action = QAction(title, self)
            if key:
                action.setShortcut(QKeySequence(key))
            action.triggered.connect(handler)
            self.addAction(action)
            if web:
                self.web_actions.append(action)
            if title:
                if title in ('Find in page', 'Privacy controls', 'About StealthBrowser'):
                    self.menu.addSeparator()
                self.menu.addAction(action)
        self.start_session()

    def show_menu(self):
        anchor = self.menu_button.mapToGlobal(self.menu_button.rect().bottomRight())
        self.menu.popup(anchor - QPoint(self.menu.sizeHint().width(), 0))

    def about(self):
        QMessageBox.information(self, 'About StealthBrowser',
            f'StealthBrowser 0.1.1\nChromium {qWebEngineChromiumVersion()} via Qt WebEngine\n'
            'Searches are sent to Google when submitted.')

    def zoom(self, step):
        view = self.current()
        if isinstance(view, QWebEngineView):
            view.setZoomFactor(max(.3, min(3, view.zoomFactor() + step)) if step else 1)

    def show_find(self):
        self.find_bar.show()
        self.find_input.setFocus()
        self.find_input.selectAll()

    def find_next(self, backwards=False):
        if isinstance(self.current(), QWebEngineView):
            flags = QWebEnginePage.FindFlag
            self.current().findText(self.find_input.text(), flags.FindBackward if backwards else flags(0))

    def close_find(self):
        self.find_bar.hide()
        self.find_input.clear()

    def escape(self):
        if self.find_bar.isVisible():
            self.close_find()
        elif self.address.hasFocus():
            self.sync_bar()
            self.current().setFocus()
        elif self.controls.isVisible():
            self.toggle_controls()
        elif isinstance(self.current(), QWebEngineView):
            self.current().stop()

    def start_session(self):
        self.profile = private_profile(self, self.policy)
        self.new_tab()

    def end_session(self):
        self.close_find()
        while self.tabs.count():
            self.remove_tab(0)
        # Let Chromium release pending popup and page references after deferred tab deletion.
        QTimer.singleShot(50, self.profile.deleteLater)

    def closeEvent(self, event):
        self.end_session()
        super().closeEvent(event)

    def confirm_reset(self):
        answer = QMessageBox.question(self, 'New session',
            'Close all tabs and discard session data? Your privacy switches will stay as set.',
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        if answer == QMessageBox.Yes:
            self.end_session()
            self.start_session()

    def toggle_controls(self):
        self.controls.setVisible(self.controls.isHidden())
        self.private.setChecked(not self.controls.isHidden())

    def change_policy(self, key, value):
        setattr(self.policy, key, value)
        apply_policy(self.profile, self.policy)

    def new_tab(self):
        self.add_tab(True)

    def add_tab(self, activate):
        tab = Tab(self)
        self.pages.addWidget(tab)
        i = self.tabs.addTab(icon('ghost'), 'New tab')
        close = button('close', 'Close tab', lambda: self.close_tab(self.pages.indexOf(tab)),
                       'tabClose', size=14)
        close.setFixedSize(21, 21)
        self.tabs.setTabButton(i, QTabBar.RightSide, close)
        if activate:
            self.tabs.setCurrentIndex(i)
            tab.home.search.setFocus()
        return tab

    def cycle(self, step):
        self.tabs.setCurrentIndex((self.tabs.currentIndex() + step) % self.tabs.count())

    def move_tab(self, source, target):
        tab = self.pages.widget(source)
        self.pages.removeWidget(tab)
        self.pages.insertWidget(target, tab)
        self.select_tab(self.tabs.currentIndex())

    def remove_tab(self, i):
        tab = self.pages.widget(i)
        self.pages.removeWidget(tab)
        self.tabs.removeTab(i)
        if tab.view is not None:
            tab.view.stop()
        tab.deleteLater()

    def close_tab(self, i):
        if i < 0:
            return
        if self.tabs.count() == 1:
            self.close()
        else:
            self.remove_tab(i)
            self.select_tab(self.tabs.currentIndex())

    def select_tab(self, i):
        if i >= 0:
            self.close_find()
            self.pages.setCurrentIndex(i)
            self.sync_bar()

    def current(self):
        tab = self.pages.currentWidget()
        return tab.currentWidget() if tab else None

    def go_home(self):
        tab = self.pages.currentWidget()
        self.close_find()
        tab.message = ''
        tab.home_is_back = False
        tab.setCurrentWidget(tab.home)
        self.update_tab(tab)
        tab.home.search.setFocus()

    def history(self, direction):
        tab = self.pages.currentWidget()
        self.close_find()
        if self.current() is tab.home:
            tab.setCurrentWidget(tab.view)
            self.update_tab(tab)
        elif direction < 0 and not tab.view.history().canGoBack():
            self.go_home()
            tab.home_is_back = True
            self.sync_bar()
        elif direction < 0:
            tab.view.back()
        else:
            tab.view.forward()

    def sync_bar(self, preserve_input=False):
        tab = self.pages.currentWidget()
        if not tab:
            return
        view = self.current()
        web = isinstance(view, QWebEngineView)
        self.back.setEnabled(web or (tab.view is not None and not tab.home_is_back))
        self.forward.setEnabled(view.history().canGoForward() if web else
                                tab.view is not None and tab.home_is_back)
        self.refresh.setEnabled(web)
        busy = web and tab.progress < 100
        self.refresh.setIcon(icon('close' if busy else 'refresh'))
        self.refresh.setToolTip('Stop (Esc)' if busy else 'Reload (Ctrl+R)')
        self.progress.setValue(tab.progress if busy else 0)
        self.notice.setText(tab.message)
        self.notice.setVisible(bool(tab.message))
        for action in self.web_actions:
            action.setEnabled(web)
        if preserve_input and self.address.hasFocus() and self.address.isModified():
            return
        url = view.url() if web else QUrl()
        text = url.toString(QUrl.FullyEncoded)
        if self.address.text() != text or not preserve_input:
            self.address.setText(text)
            self.address.setCursorPosition(0)
        symbol = 'globe' if web else 'ghost'
        if url.scheme() == 'http':
            symbol = 'alert'
        self.indicator.setIcon(icon(symbol))

    def restore_address(self):
        if not self.address.hasFocus() and self.address.isModified():
            self.sync_bar()

    def focus_address(self):
        self.address.setFocus()
        self.address.selectAll()

    def stop_or_reload(self):
        if self.current().page().isLoading():
            self.current().stop()
        else:
            self.reload()

    def reload(self):
        if isinstance(self.current(), QWebEngineView):
            self.current().reload()

    def navigate(self, text):
        tab = self.pages.currentWidget()
        try:
            url = destination(text)
            if url.scheme() == 'http' and self.policy.https:
                raise ValueError('HTTP blocked by HTTPS-only mode. Try an https:// address.')
        except ValueError as error:
            tab.message = str(error)
            self.sync_bar()
            return
        self.close_find()
        view = tab.ensure_view(self)
        self.update_tab(tab)
        self.address.setText(url.toString(QUrl.FullyEncoded))
        view.setFocus()
        view.load(url)

    def open_link(self, request):
        url = request.requestedUrl()
        if not request.isUserInitiated() or url.scheme() not in ('https', 'http'):
            return
        if '@' in url.authority() or (url.scheme() == 'http' and self.policy.https):
            self.pages.currentWidget().warn('Link blocked by your privacy settings.')
            return
        # Keep every requested window inside this browser, including popups and Ctrl+clicks.
        foreground = request.destination() != QWebEngineNewWindowRequest.InNewBackgroundTab
        tab = self.add_tab(foreground)
        view = tab.ensure_view(self)
        request.openIn(view.page())
        if foreground:
            view.setFocus()

    def update_tab(self, tab):
        i = self.pages.indexOf(tab)
        if i < 0:
            return
        if tab.currentWidget() is tab.home:
            title, symbol = 'New tab', 'ghost'
        else:
            title = tab.view.title() or tab.view.url().host() or 'Loading…'
            symbol = 'globe'
        if self.tabs.tabData(i) != symbol:
            self.tabs.setTabIcon(i, icon(symbol))
            self.tabs.setTabData(i, symbol)
        self.tabs.setTabText(i, title.replace('&', '&&'))
        self.tabs.setTabToolTip(i, title.replace('<', '‹'))
        if tab is self.pages.currentWidget():
            self.sync_bar(preserve_input=True)
