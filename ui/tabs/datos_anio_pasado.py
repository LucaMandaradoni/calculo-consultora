"""
Tab «Datos {año pasado}»: todo lo que se carga del año cerrado, en un lugar.

Antes había dos páginas con las MISMAS tres tablas editables del año pasado:
«Carga de Datos» (con el panel de parámetros arriba) y «Ventas {año}» (con el
Resumen). En una notebook el panel de parámetros dejaba ver una sola fila de la
tabla. Ahora es una sola página y los parámetros son su primera sub-pestaña.
"""

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ui.tabs.anio_pasado import TabAnioPasado
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.secciones import SeccionParametrosEmpresa

DESCRIPCION_RESUMEN = (
    "Estado de resultados del año pasado mes a mes. "
    "Resultado bruto = ventas − costos. "
    "Rentabilidad neta = ventas − costos − gastos de estructura."
)


class _PestaniaParametros(QWidget):
    """El panel de parámetros como sub-pestaña (arriba, sin estirarse)."""

    def __init__(self, controller):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.parametros = SeccionParametrosEmpresa(controller)
        lay.addWidget(self.parametros)
        lay.addStretch(1)

    def refrescar(self, empresa):
        self.parametros.refrescar(empresa)


class TabDatosAnioPasado(TabAnioPasado):

    def crear_secciones(self):
        self.pestania_parametros = _PestaniaParametros(self.controller)
        self.parametros = self.pestania_parametros.parametros
        tablas = super().crear_secciones()
        self.seccion_resumen = SeccionResumen(
            self.controller,
            series_fn=lambda emp: self.controller.resumen_series(emp, "pasado"),
            descripcion=DESCRIPCION_RESUMEN,
        )
        return ([("⚙️  Metas y supuestos", self.pestania_parametros)] + tablas
                + [("Resumen", self.seccion_resumen)])

    def al_refrescar(self, empresa):
        super().al_refrescar(empresa)
