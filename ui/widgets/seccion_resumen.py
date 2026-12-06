from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableView, QAbstractItemView
)

from ui.tablas.resumen import TablaResumenModel
from ui.helpers.estilos import estilos_zoom_contenido
from ui.helpers.tema import tema
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.widgets.columna_congelada import congelar_primera_columna
from ui.helpers.escala import escala
from ui.widgets.boton_ayuda import BotonAyuda
from ui.helpers.periodo import aplicar_periodo, periodo
from ui.widgets.selector_periodo import SelectorPeriodo


class SeccionResumen(QWidget):
    """
    Muestra la tabla de resumen económico (ventas, costos, resultado bruto,
    gastos y rentabilidad neta) para una fuente de datos dada (proyectada o real).
    """

    def __init__(self, controller, series_fn, descripcion=""):
        super().__init__()
        self._zoom_aplicado = None   # escala con la que se estiló por última vez
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # Encabezado en una línea: título y «?» con la explicación.
        self._lbl_titulo = QLabel("Estado de resultados")
        self._ayuda = BotonAyuda(descripcion)
        cabecera = QHBoxLayout()
        cabecera.setSpacing(8)
        cabecera.addWidget(self._lbl_titulo)
        cabecera.addWidget(self._ayuda)
        cabecera.addStretch(1)
        self.selector_periodo = SelectorPeriodo()
        cabecera.addWidget(self.selector_periodo)
        layout.addLayout(cabecera)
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
        periodo.cambiado.connect(self._aplicar_periodo)
        self._aplicar_periodo()
        layout.addStretch()

    def _aplicar_tema_desc(self):
        c = tema.c
        self._lbl_titulo.setStyleSheet(
            f"font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};")
        self._ayuda.aplicar_tema()

    def _aplicar_zoom(self):
        """La llama la ventana al cambiar el zoom (sólo en la página visible)."""
        self._zoom_aplicado = escala.factor
        # Overlay de fuentes acotado a esta sección (no a toda la página): ver la
        # nota en SeccionTablaMensual._aplicar_zoom.
        self.setStyleSheet(estilos_zoom_contenido())
        self.tabla.verticalHeader().setDefaultSectionSize(escala.px(38))
        self.tabla.horizontalHeader().setMinimumSectionSize(escala.px(46))
        self._aplicar_tema_desc()
        self._ajustador.programar()
        self._ajustar_altura()
        self.selector_periodo.aplicar_tema()

    def showEvent(self, evento):
        # Al mostrarse (cambio de sub-pestaña), se pone al día con el zoom si quedó
        # viejo: el re-estilado del zoom saltea las sub-pestañas ocultas.
        super().showEvent(evento)
        if self._zoom_aplicado != escala.factor:
            self._aplicar_zoom()

    def _aplicar_periodo(self):
        aplicar_periodo(self.model, (self.tabla,))
        self._ajustador.programar()

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)
        aplicar_periodo(self.model, (self.tabla,))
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
