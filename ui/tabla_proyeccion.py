from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from tabla_mensual import TablaMensualModel


class TablaProyeccionModel(TablaMensualModel):
    def __init__(self, inflacion_rubro, *args, **kwargs):
        self.inflacion = inflacion_rubro
        super().__init__(*args, **kwargs)
