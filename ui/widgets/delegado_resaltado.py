"""
Delegate que resalta la celda ACTUAL (la que tiene el foco) con un recuadro de
acento. En modo oscuro el fondo de selección casi no se distingue del de la
tabla, así que un borde nítido deja claro en qué celda estás parado y facilita
navegar con el teclado.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QStyledItemDelegate

from ui.helpers.tema import tema


class DelegadoCeldaActual(QStyledItemDelegate):
    """Pinta la celda normal y, si es la actual, le dibuja un recuadro encima."""

    #: Grosor del recuadro, en px lógicos.
    GROSOR = 2

    def paint(self, painter, option, index):
        super().paint(painter, option, index)

        vista = option.widget
        if vista is None or index != vista.currentIndex():
            return

        painter.save()
        pluma = QPen(QColor(tema.c["primario"]))
        pluma.setWidth(self.GROSOR)
        painter.setPen(pluma)
        painter.setBrush(Qt.NoBrush)
        # El trazo se dibuja centrado en el borde: se encoge medio grosor por lado
        # para que entre completo dentro de la celda y no lo pise la de al lado.
        margen = self.GROSOR - 1
        painter.drawRect(option.rect.adjusted(margen, margen, -margen - 1, -margen - 1))
        painter.restore()
