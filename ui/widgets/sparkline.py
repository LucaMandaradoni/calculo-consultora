"""Mini gráfico de línea (sparkline) para las tarjetas KPI."""

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient, QPainterPath


class Sparkline(QWidget):
    def __init__(self, color="#6d5df6", parent=None):
        super().__init__(parent)
        self._valores = []
        self._color = color
        # Sólo altura mínima: el ancho lo maneja la tarjeta (para poder encogerse).
        self.setMinimumHeight(34)

    def sizeHint(self):
        return QSize(88, 38)

    def set_color(self, color):
        self._color = color
        self.update()

    def set_valores(self, valores):
        self._valores = [float(v) for v in (valores or [])]
        self.update()

    def paintEvent(self, _e):
        vals = self._valores
        if len(vals) < 2:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        pad = 4.0
        vmin, vmax = min(vals), max(vals)
        rango = (vmax - vmin) or 1.0
        n = len(vals)
        dx = (w - 2 * pad) / (n - 1)

        def punto(i):
            x = pad + i * dx
            y = h - pad - ((vals[i] - vmin) / rango) * (h - 2 * pad)
            return QPointF(x, y)

        pts = [punto(i) for i in range(n)]

        # Relleno suave bajo la curva
        area = QPainterPath()
        area.moveTo(pts[0].x(), h)
        for pt in pts:
            area.lineTo(pt)
        area.lineTo(pts[-1].x(), h)
        area.closeSubpath()

        col = QColor(self._color)
        grad = QLinearGradient(0, 0, 0, h)
        c1 = QColor(col); c1.setAlpha(70)
        c2 = QColor(col); c2.setAlpha(0)
        grad.setColorAt(0, c1)
        grad.setColorAt(1, c2)
        p.fillPath(area, QBrush(grad))

        # Línea
        linea = QPainterPath()
        linea.moveTo(pts[0])
        for pt in pts[1:]:
            linea.lineTo(pt)
        pen = QPen(col)
        pen.setWidthF(2.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPath(linea)

        # Punto final
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(col))
        p.drawEllipse(pts[-1], 2.6, 2.6)
        p.end()
