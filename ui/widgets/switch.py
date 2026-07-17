"""Interruptor tipo 'toggle' (pill) para claro/oscuro, dibujado con QPainter."""

from PySide6.QtWidgets import QAbstractButton
from PySide6.QtCore import Qt, QSize, QRectF
from PySide6.QtGui import QPainter, QColor, QBrush


class Switch(QAbstractButton):
    def __init__(self, color_on="#6d5df6", color_off="#3a3663", parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self._color_on = color_on
        self._color_off = color_off
        self.setFixedSize(46, 26)

    def set_colores(self, color_on, color_off):
        self._color_on = color_on
        self._color_off = color_off
        self.update()

    def sizeHint(self):
        return QSize(46, 26)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)

        h = self.height()
        w = self.width()
        r = h / 2

        track = QColor(self._color_on if self.isChecked() else self._color_off)
        p.setBrush(QBrush(track))
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)

        d = h - 6
        x = (w - d - 3) if self.isChecked() else 3
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QRectF(x, 3, d, d))
        p.end()
