"""
Atomos de presentacion de una celda de tabla.

Los modelos repetian los mismos gestos de Qt una y otra vez: `Qt.AlignRight |
Qt.AlignVCenter` aparecia 16 veces, `font.setBold(True)` 10 y
`QBrush(QColor(tema.c["superficie_alt"]))` 9, en cinco archivos distintos.
Nombrarlos una sola vez deja los modelos hablando de intencion ("esta celda va
apagada") en lugar de mecanica de Qt.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont

from ui.helpers.tema import tema

DERECHA = Qt.AlignRight | Qt.AlignVCenter
IZQUIERDA = Qt.AlignLeft | Qt.AlignVCenter
CENTRO = Qt.AlignCenter


def pincel(rol):
    """Pincel del color `rol` de la paleta vigente ('primario', 'peligro', ...)."""
    return QBrush(QColor(tema.c[rol]))


def fuente(negrita=False, tamanio=None):
    fuente_celda = QFont()
    fuente_celda.setBold(negrita)
    if tamanio is not None:
        fuente_celda.setPixelSize(tamanio)
    return fuente_celda


def fuente_negrita():
    return fuente(negrita=True)


def fondo_apagado():
    """Fondo tenue: fila de totales, celdas derivadas o meses aun no vividos."""
    return pincel("superficie_alt")


def texto_apagado():
    """Color de un valor que es estimacion y no dato cargado."""
    return pincel("texto_ter")


def texto_de_dato_real():
    """Color de un valor REAL cargado por el usuario (se destaca en rojo)."""
    return pincel("peligro")
