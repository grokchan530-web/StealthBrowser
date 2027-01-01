from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from artwork import icon, nightscape

STYLE = """
QWidget { color: #eeedf8; font-size: 14px; }
QMenu, QToolTip { background: #232132; color: #f0edf8; border: 1px solid #474259; padding: 5px; }
QMenu::item { padding: 7px 25px 7px 14px; border-radius: 5px; }
QMenu::item:selected { background: #483969; }
QMenu::item:disabled { color: #938ca6; }
QMenu::separator { background: #494459; height: 1px; margin: 5px; }
#findBar { background: #1c1b2b; }
#findInput { padding: 6px 12px; background: #10101b; border-radius: 8px; }
QProgressBar { background: #1c1b2b; border: none; }
QProgressBar::chunk { background: #bb9bff; }
QMainWindow, QMessageBox, #tabs { background: #10101b; }
#toolbar, #drawer { background: #1c1b2b; }
QTabBar::tab { background: transparent; padding: 6px 12px; min-width: 110px;
    max-width: 195px; height: 23px; border-top-left-radius: 9px; border-top-right-radius: 9px; }
QTabBar::tab:hover, QPushButton:hover { background: #302f43; }
QTabBar::tab:selected { background: #1c1b2b; }
QTabBar::scroller { width: 40px; }
QTabBar QToolButton { background: #242239; }
QPushButton { border: 1px solid transparent; background: transparent; border-radius: 8px; padding: 6px; }
QPushButton:pressed, QPushButton:checked { background: #45405c; }
QPushButton:focus, QCheckBox:focus { border: 1px solid #bc9aff; }
QLineEdit { background: transparent; border: 0; selection-background-color: #7757c1; }
#address { background: #0f0f1c; border-radius: 18px; padding: 0 12px; border: 2px solid transparent; }
#address:focus { border-color: #b599ed; }
QLineEdit { color: #f4f3fc; placeholder-text-color: #afaac2; }
#tabClose { padding: 1px; border-radius: 10px; }
#tabClose:hover { background: #524d64; }
#private { background: #382d56; border-radius: 16px; padding: 6px 14px; color: #d7bcff; font-weight: 600; }
#private:hover, #private:checked { background: #503c78; }
#wordmark { font-size: 57px; letter-spacing: -3px; font-weight: 700; color: white; }
#search { background: #19172d; border: 1px solid #82729f; border-radius: 29px; }
#search QLineEdit { font-size: 16px; }
#go { background: #bc9cff; border-radius: 21px; padding: 0; }
#go:hover { background: #d6bdff; }
#chip { background: rgba(25,21,49,185); border: 1px solid rgba(202,180,255,60);
    border-radius: 17px; padding: 8px 16px; font-size: 13px; font-weight: 500; }
#chip:hover { background: #443565; }
#foot { color: #bbb5ce; font-size: 12px; }
#heading { font-size: 19px; font-weight: 650; }
#section { color: #bf9dff; font-size: 11px; font-weight: bold; letter-spacing: 1.4px; }
#label { font-weight: 600; }
#detail { color: #bbb8ce; font-size: 12px; }
#notice { color: #ffddbc; background: #39283c; padding: 7px; }
#drawer { border-left: 1px solid #39364e; }
QScrollArea, #settings { background: transparent; border: none; }
QScrollBar:vertical { width: 6px; background: transparent; }
QScrollBar::handle:vertical { background: #655389; border-radius: 3px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QMessageBox QPushButton { background: #443565; padding: 8px 16px; }
"""


def row(parent=None, gap=6, margins=(0, 0, 0, 0)):
    layout = QHBoxLayout(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(gap)
    return layout


def label(text, name):
    item = QLabel(text)
    item.setObjectName(name)
    return item


def button(symbol, title, action, name='', color='#d7d4e5', size=19):
    item = QPushButton(icon(symbol, color), ' ' + title if name in ('chip', 'private') else '')
    item.setIconSize(QSize(size, size))
    item.setObjectName(name)
    item.setToolTip(title)
    item.setAccessibleName(title)
    item.setCursor(Qt.PointingHandCursor)
    item.setAutoDefault(False)
    item.clicked.connect(action)
    return item


class Home(QWidget):
    def __init__(self, browser):
        super().__init__()
        self.scene = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(0)
        layout.addStretch(4)
        brand = row(gap=12)
        mark = QLabel()
        mark.setPixmap(icon('ghost', size=74).pixmap(74, 74))
        brand.addStretch()
        brand.addWidget(mark)
        brand.addWidget(label('Stealth', 'wordmark'))
        brand.addStretch()
        layout.addLayout(brand)
        layout.addSpacing(28)
        box = QFrame()
        box.setObjectName('search')
        box.setFixedHeight(60)
        box.setMaximumWidth(630)
        box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        bar = row(box, 14, (21, 0, 9, 0))
        glass = QLabel()
        glass.setPixmap(icon('search', '#c2b9db').pixmap(22, 22))
        bar.addWidget(glass)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search Google or type a URL')
        self.search.setAccessibleName('Search or enter address')
        submit = lambda: browser.navigate(self.search.text())
        self.search.returnPressed.connect(submit)
        bar.addWidget(self.search, 1)
        go = button('next', 'Go', submit, 'go', '#241539', 23)
        go.setFixedSize(42, 42)
        bar.addWidget(go)
        center = row()
        center.addStretch(1)
        center.addWidget(box, 50)
        center.addStretch(1)
        layout.addLayout(center)
        layout.addSpacing(19)
        actions = row(gap=12)
        actions.addStretch()
        actions.addWidget(button('tune', 'Privacy controls', browser.toggle_controls, 'chip', '#caadff', 17))
        actions.addWidget(button('reset', 'New session', browser.confirm_reset, 'chip', '#caadff', 17))
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch(6)
        foot = row()
        foot.addStretch()
        lock = QLabel()
        lock.setPixmap(icon('lock', '#bbb5ce').pixmap(14, 14))
        foot.addWidget(lock)
        note = label('History and cookies are cleared when you end this session.', 'foot')
        note.setMinimumWidth(min(350, note.sizeHint().width()))
        note.setWordWrap(True)
        note.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        note.setAlignment(Qt.AlignCenter)
        foot.addWidget(note)
        foot.addStretch()
        layout.addLayout(foot)

    def hideEvent(self, event):
        self.scene = None
        super().hideEvent(event)

    def paintEvent(self, event):
        if not self.scene or self.scene.size() != self.size() * self.devicePixelRatioF():
            self.scene = nightscape(self.size(), self.devicePixelRatioF())
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.scene)
        painter.end()


class Switch(QCheckBox):
    def __init__(self, title):
        super().__init__()
        self.setAccessibleName(title)
        self.setFixedSize(40, 24)
        self.setCursor(Qt.PointingHandCursor)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor('white') if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor('#ad85fa' if self.isChecked() else '#504d66'))
        p.drawRoundedRect(1, 2, 38, 20, 10, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#1c1432' if self.isChecked() else '#ddd7ee'))
        p.drawEllipse(22 if self.isChecked() else 4, 5, 14, 14)
        p.end()


class Controls(QFrame):
    changed = Signal(str, bool)
    options = [
        ('https', 'HTTPS only', 'Block unencrypted HTTP and WebSocket requests.'),
        ('third_party', 'Block third-party cookies', 'Restrict cross-site cookies and storage.'),
        ('canvas', 'Protect canvas data', 'Limit fingerprinting through pixel readback.'),
        ('webgl', 'Disable WebGL', 'Reduce exposure of graphics hardware details.'),
        ('scripts', 'Block JavaScript', 'Some sites need scripts to work.'),
        ('images', 'Block images', 'Skip automatic image loading.'),
    ]

    def __init__(self, browser):
        super().__init__()
        self.setObjectName('drawer')
        self.setFixedWidth(328)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(19, 14, 14, 14)
        head = row()
        head.addWidget(label('Privacy controls', 'heading'))
        head.addStretch()
        head.addWidget(button('close', 'Close controls', browser.toggle_controls))
        outer.addLayout(head)
        area = QScrollArea()
        area.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName('settings')
        area.setWidget(body)
        outer.addWidget(area)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 8, 8, 8)
        layout.setSpacing(6)

        def detail(text):
            item = label(text, 'detail')
            item.setWordWrap(True)
            layout.addWidget(item)

        layout.addWidget(label('CONNECTION', 'section'))
        detail('HTTP proxy configured • ' + browser.proxy if browser.proxy else
               'No app proxy. Sites may see your public IP.')
        layout.addSpacing(12)
        layout.addWidget(label('THIS SESSION', 'section'))
        detail('Changes apply to all tabs. Reload open pages to apply new settings.')
        self.switches = {}
        for key, title, note in self.options:
            layout.addSpacing(6)
            line = row()
            line.addWidget(label(title, 'label'))
            line.addStretch()
            switch = Switch(title)
            switch.setChecked(getattr(browser.policy, key))
            switch.toggled.connect(lambda value, k=key: self.changed.emit(k, value))
            self.switches[key] = switch
            line.addWidget(switch)
            layout.addLayout(line)
            detail(note)
        layout.addSpacing(10)
        layout.addWidget(label('ALWAYS ON', 'section'))
        detail('Private storage • Restricted WebRTC • Location, camera, microphone and notification requests denied')
        layout.addStretch()
        outer.addWidget(button('reset', 'New session', browser.confirm_reset, 'chip'))
