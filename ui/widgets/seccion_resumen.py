from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableView, QHeaderView, QAbstractItemView
)

from ui.tablas.resumen import TablaResumenModel
from ui.helpers.tema import tema
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.widgets.columna_congelada import congelar_primera_columna
from ui.helpers.escala import escala


class SeccionResumen(QWidget):
    """
    Muestra la tabla de resumen económico (ventas, costos, resultado bruto,
    gastos y rentabilidad neta) para una fuente de datos dada (proyectada o real).
    """

    def __init__(self, controller, series_fn, descripcion=""):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        self._lbl_desc = None
        if descripcion:
            self._lbl_desc = QLabel(descripcion)
            self._lbl_desc.setWordWrap(True)
            layout.addWidget(self._lbl_desc)
            tema.cambiado.connect(self._aplicar_tema_desc)
            self._aplicar_tema_desc()

        self.model = TablaResumenModel(controller, series_fn)
        self.tabla = QTableView()
        self.tabla.setModel(self.model)
        self.tabla.horizontalHeader().setMinimumSectionSize(escala.px(46))
        self._ajustador = hacer_tabla_proporcional(self.tabla)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.verticalHeader().setDefaultSectionSize(escala.px(38))
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.tabla.setShowGrid(True)
        layout.addWidget(self.tabla)
        congelar_primera_columna(self.tabla)
        layout.addStretch()

    def _aplicar_tema_desc(self):
        if self._lbl_desc is not None:
            self._lbl_desc.setStyleSheet(f"color: {tema.c['texto_sec']}; font-size: {escala.px(13)}px;")

    def _aplicar_zoom(self):
        """La llama la ventana al cambiar el zoom (sólo en la página visible)."""
        self.tabla.verticalHeader().setDefaultSectionSize(escala.px(38))
        self.tabla.horizontalHeader().setMinimumSectionSize(escala.px(46))
        self._aplicar_tema_desc()
        self._ajustador.programar()
        self._ajustar_altura()

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)
        self._ajustador.programar()
        self._ajustar_altura()

    def _ajustar_altura(self):
        t = self.tabla
        alto = t.horizontalHeader().height() + 2 * t.frameWidth() + 4
        base_fila = t.verticalHeader().defaultSectionSize()
        for fila in range(self.model.rowCount()):
            alto += max(t.sizeHintForRow(fila), base_fila)
        if t.horizontalScrollBar().isVisible():
            alto += t.horizontalScrollBar().sizeHint().height()
        t.setFixedHeight(alto)
