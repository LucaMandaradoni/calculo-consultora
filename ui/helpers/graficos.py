"""Letra de los gráficos a la escala del zoom."""

from PySide6.QtGui import QFont

from ui.helpers.escala import escala


def _fuente(pixeles, negrita=False):
    fuente = QFont()
    fuente.setPixelSize(escala.px(pixeles))
    fuente.setBold(negrita)
    return fuente


def escalar_letra(chart):
    """Título, ejes y leyenda de un QChart acompañan el zoom del contenido."""
    chart.setTitleFont(_fuente(16, negrita=True))
    for eje in chart.axes():
        eje.setLabelsFont(_fuente(12))
        eje.setTitleFont(_fuente(12, negrita=True))
    chart.legend().setFont(_fuente(12))
