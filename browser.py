from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFrame, QLineEdit, QMainWindow, QMessageBox, QStackedWidget, QTabBar, QVBoxLayout, QWidget,
)

from artwork import icon
from privacy import Page, Policy, apply_policy, destination, private_profile
from widgets import Controls, Home, STYLE, button, label, row


class Browser(QMainWindow):
    def __init__(self, proxy=None):
        super().__init__()
        self.proxy = proxy
        self.policy = Policy()
        self.setWindowTitle('StealthBrowser')
        self.setWindowIcon(icon('ghost'))
        self.setStyleSheet(STYLE)
        self.resize(1240, 820)
        self.setMinimumSize(780, 510)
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
        self.tabs.setElideMode(Qt.ElideRight)
        self.tabs.setDrawBase(False)
        self.tabs.setIconSize(QSize(18, 18))
        self.tabs.setSelectionBehaviorOnRemove(QTabBar.SelectRightTab)
        tabs.addWidget(self.tabs)
        tabs.addWidget(button('plus', 'New tab (Ctrl+T)', self.new_tab))
        tabs.addStretch()

        toolbar = QFrame()
        toolbar.setObjectName('toolbar')
        layout.addWidget(toolbar)
        nav = row(toolbar, 4, (10, 8, 12, 8))
        self.back = button('back', 'Back', lambda: self.current().back())
        self.forward = button('next', 'Forward', lambda: self.current().forward())
        self.refresh = button('refresh', 'Reload (Ctrl+R)', self.reload)
        nav.addWidget(self.back)
        nav.addWidget(self.forward)
        nav.addWidget(self.refresh)
        nav.addWidget(button('home', 'Open start page in a new tab', self.new_tab))
        nav.addSpacing(6)
        self.address = QLineEdit()
        self.address.setObjectName('address')
        self.address.setAccessibleName('Address bar')
        self.address.setPlaceholderText('Search or enter address')
        self.address.setFixedHeight(36)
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
        nav.addWidget(button('reset', 'Start a new session', self.confirm_reset))
        self.notice = label('', 'notice')
        self.notice.setAlignment(Qt.AlignCenter)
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
        self.tabs.tabCloseRequested.connect(self.close_tab)
        for key, handler in [('Ctrl+T', self.new_tab), ('Ctrl+L', self.focus_address),
                             ('Ctrl+W', lambda: self.close_tab(self.tabs.currentIndex())),
                             ('Ctrl+R', self.reload), ('F5', self.reload),
                             ('Ctrl+,', self.toggle_controls),
                             ('Ctrl+Tab', lambda: self.tabs.setCurrentIndex(
                                 (self.tabs.currentIndex()+1) % self.tabs.count())),
                             ('Alt+Left', self.back.click), ('Alt+Right', self.forward.click)]:
            action = QAction(self)
            action.setShortcut(QKeySequence(key))
            action.triggered.connect(handler)
            self.addAction(action)
        self.start_session()

    def start_session(self):
        self.profile = private_profile(self, self.policy)
        self.new_tab()

    def end_session(self):
        while self.tabs.count():
            self.remove_tab(0)
        self.profile.deleteLater()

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
        tab = Home(self)
        self.pages.addWidget(tab)
        i = self.tabs.addTab(icon('ghost'), 'New tab')
        close = button('close', 'Close tab', lambda: self.close_tab(self.tab_for_button(close)),
                       size=14)
        close.setFixedSize(21, 21)
        self.tabs.setTabButton(i, QTabBar.RightSide, close)
        self.tabs.setCurrentIndex(i)
        tab.search.setFocus()

    def tab_for_button(self, button):
        return next((i for i in range(self.tabs.count())
                     if self.tabs.tabButton(i, QTabBar.RightSide) is button), -1)

    def remove_tab(self, i):
        page = self.pages.widget(i)
        self.pages.removeWidget(page)
        self.tabs.removeTab(i)
        page.deleteLater()

    def close_tab(self, i):
        if self.tabs.count() == 1:
            self.close()
        elif i >= 0:
            self.remove_tab(i)
            self.select_tab(self.tabs.currentIndex())

    def select_tab(self, i):
        if i >= 0:
            self.pages.setCurrentIndex(i)
            self.notice.hide()
            self.sync_bar()

    def current(self):
        return self.pages.currentWidget()

    def sync_bar(self, preserve_input=False):
        page = self.current()
        web = isinstance(page, QWebEngineView)
        self.back.setEnabled(web and page.history().canGoBack())
        self.forward.setEnabled(web and page.history().canGoForward())
        self.refresh.setEnabled(web)
        if preserve_input and self.address.hasFocus() and self.address.isModified():
            return
        self.address.setText(page.url().toString(QUrl.FullyEncoded) if web else '')
        self.address.setCursorPosition(0)
        symbol = 'globe' if web else 'ghost'
        if web and page.url().scheme() == 'http':
            symbol = 'alert'
        self.indicator.setIcon(icon(symbol))

    def restore_address(self):
        if not self.address.hasFocus() and self.address.isModified():
            self.sync_bar()

    def focus_address(self):
        self.address.setFocus()
        self.address.selectAll()

    def reload(self):
        self.notice.hide()
        if isinstance(self.current(), QWebEngineView):
            self.current().reload()

    def warn(self, text):
        self.notice.setText(text)
        self.notice.show()

    def navigate(self, text):
        self.notice.hide()
        try:
            url = destination(text)
        except ValueError as error:
            self.sync_bar()
            self.warn(str(error))
            return
        if url.scheme() == 'http' and self.policy.https:
            self.sync_bar()
            self.warn('HTTP blocked by HTTPS-only mode. Try an https:// address.')
            return
        view = self.current()
        if isinstance(view, Home):
            i = self.pages.currentIndex()
            self.pages.removeWidget(view)
            view.deleteLater()
            view = QWebEngineView()
            page = Page(self.profile, view)
            view.setPage(page)
            self.pages.insertWidget(i, view)
            self.pages.setCurrentIndex(i)
            self.tabs.setTabIcon(i, icon('globe'))
            self.tabs.setTabText(i, 'Loading…')
            view.titleChanged.connect(lambda title: self.update_title(view, title))
            view.urlChanged.connect(lambda: self.sync_bar(preserve_input=True) if self.current() is view else None)
            view.loadFinished.connect(lambda ok: self.loaded(view, ok))
            page.blocked.connect(lambda msg: self.warn(msg) if self.current() is view else None)
            page.newWindowRequested.connect(self.open_link)
        self.address.setText(url.toString(QUrl.FullyEncoded))
        view.setFocus()
        view.load(url)

    def open_link(self, request):
        url = request.requestedUrl()
        if request.isUserInitiated() and url.scheme() in ('https', 'http'):
            self.new_tab()
            self.navigate(url.toString(QUrl.FullyEncoded))

    def loaded(self, view, ok):
        if self.current() is view:
            self.sync_bar(preserve_input=True)
            if not ok and self.notice.isHidden():
                self.warn('Page could not load. Check the address, connection and privacy controls.')

    def update_title(self, view, title):
        i = self.pages.indexOf(view)
        if i >= 0:
            self.tabs.setTabText(i, (title or 'Untitled').replace('&', '&&'))
