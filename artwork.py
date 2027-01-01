"""Local vector icons and the new tab nightscape. No resources loaded from sites."""
import math
import random

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF, QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer

PATHS = {
    'menu': 'M12 5h.01M12 12h.01M12 19h.01',
    'back': 'M20 12H4m7-7-7 7 7 7',
    'next': 'M4 12h16m-7-7 7 7-7 7',
    'refresh': 'M20 10a8 8 0 1 0-1 7M20 4v6h-6',
    'home': 'M3 10 12 3l9 7v10H15v-7H9v7H3Z',
    'plus': 'M5 12h14M12 5v14',
    'close': 'M6 6l12 12M6 18 18 6',
    'search': 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
    'shield': 'M12 2 3.8 5.2V11q0 6 8.2 11Q20.2 17 20.2 11V5.2ZM8.5 11.6l2.4 2.4 4.7-5',
    'lock': 'M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
    'reset': 'M4 11a8 8 0 1 1 1 5M4 5v6h6M12 8v4l3 2',
    'tune': 'M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM18 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
    'globe': 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3q-8 9 0 18 8-9 0-18Z',
    'alert': 'M12 4 2 21H22ZM12 10v4m0 3v.2',
}
GHOST = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<linearGradient id="g" x2=".7" y2="1"><stop stop-color="#f0e5ff"/>
<stop offset=".5" stop-color="#c1a2fc"/><stop offset="1" stop-color="#9066fa"/></linearGradient>
<path fill="url(#g)" fill-rule="evenodd" d="M4 53Q10 45 10 28C10 -3 56 -3 56 28Q56 43 61 54Q61 59 54 56L44 51 35 58Q33 60 30 58L21 51 10 57Q2 59 4 53Z
M17 25L30 30Q29 36 23 35Q17 34 17 25ZM49 25L36 30Q37 36 43 35Q49 34 49 25Z"/></svg>"""


def icon(name, color='#d7d4e5', size=24):
    svg = GHOST if name == 'ghost' else f'''<svg xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"><path d="{PATHS[name]}" stroke="{color}" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'''
    if name == 'menu':
        svg = svg.replace('stroke-width="1.8"', 'stroke-width="3.6"')
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


def nightscape(size, scale):
    pix = QPixmap(size * scale)
    pix.setDevicePixelRatio(scale)
    w, h = size.width(), size.height()
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    rng = random.Random(490)
    sky = QLinearGradient(0, 0, 0, h)
    for stop, color in [(0, '#0b0b1c'), (.48, '#221a45'), (.7, '#58428b'),
                        (.82, '#ac7dc3'), (1, '#e193aa')]:
        sky.setColorAt(stop, QColor(color))
    p.fillRect(pix.rect(), sky)
    for _ in range(w * h // 1650):
        x, y = rng.random() * w, rng.random() * h * .8
        r = rng.uniform(.32, 1.12)
        p.setBrush(QColor(241, 229, 255, rng.randint(55, 215)))
        p.drawEllipse(QPointF(x, y), r, r)
        if rng.random() < .035:
            p.drawEllipse(QPointF(x, y), .5, 3.5)
            p.drawEllipse(QPointF(x, y), 3, .5)
    for x, y, length in [(.14, .25, 82), (.69, .14, 53), (.08, .51, 36)]:
        if w < 580 and x < .5:
            continue
        a, b = QPointF(x*w, y*h), QPointF(x*w+length, y*h-length*.42)
        comet = QLinearGradient(a, b)
        comet.setColorAt(0, QColor('#b6d2baff'))
        comet.setColorAt(1, QColor('#00bbaaff'))
        p.setPen(QPen(QBrush(comet), 1.4))
        p.drawLine(a, b)
    p.setPen(Qt.NoPen)
    moon = QPointF(.90*w, .10*h) if w < 580 else QPointF(.845*w, .215*h)
    r = min(w, h) * .043
    glow = QRadialGradient(moon, r*5)
    glow.setColorAt(0, QColor('#61b392ff'))
    glow.setColorAt(1, QColor('#00b392ff'))
    p.setBrush(glow)
    p.drawEllipse(moon, r*5, r*5)
    disk, shadow = QPainterPath(), QPainterPath()
    disk.addEllipse(moon, r, r)
    shadow.addEllipse(moon + QPointF(.44*r, -.38*r), .93*r, .93*r)
    p.fillPath(disk.subtracted(shadow), QColor('#eee4ff'))

    # Displace the midpoints of each ridge at progressively finer scales.
    def ridge(x, y, end, last, rough):
        if end - x < 3:
            return [QPointF(x, y)]
        mid = (x + end)/2
        height = (y + last)/2 + rng.uniform(-rough, rough)
        return (ridge(x, y, mid, height, rough*.59)
                + ridge(mid, height, end, last, rough*.59))

    layers = [
        ('#655198', [.61,.56,.67,.64,.76,.71,.74,.66,.59,.65,.53]),
        ('#483875', [.61,.69,.65,.73,.77,.79,.71,.75,.66,.56,.64]),
        ('#302654', [.67,.71,.76,.73,.82,.83,.80,.72,.74,.67,.61]),
        ('#1c183a', [.69,.76,.79,.83,.86,.89,.84,.83,.76,.76,.70]),
        ('#100e24', [.78,.81,.86,.87,.91,.934,.90,.86,.84,.78,.74]),
        ('#090919', [.84,.87,.92,.95,.965,.972,.96,.93,.91,.87,.82]),
    ]
    for n, (color, peaks) in enumerate(layers):
        points = []
        for i in range(10):
            points += ridge(i*w/10, peaks[i]*h, (i+1)*w/10, peaks[i+1]*h, h*.037/(1+n*.35))
        points.append(QPointF(w, peaks[-1]*h))
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF(points + [QPointF(w,h), QPointF(0,h)]))
        if n < 3:
            continue
        for point in points:
            x, y = point.x(), point.y()+3
            height = h * (.018, .055, .155)[n-3] * rng.uniform(.25, 1) * (.25+1.6*abs(x/w-.5))
            for j in range(4):
                base = y-height*(3-j)*.21
                span = height*(.065+j*.027)
                p.drawPolygon(QPolygonF([QPointF(x-span,base), QPointF(x,base-height*.38),
                                         QPointF(x+span,base)]))
    p.end()
    return pix
