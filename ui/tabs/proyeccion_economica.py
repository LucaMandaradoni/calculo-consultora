import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget
)

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.proyeccion import TablaProyeccionModel, TablaGastosProyeccionModel
from ui.widgets.controles_proyeccion import SeccionControlesProyeccion

_ANO_ACTUAL = datetime.date.today().year
_ANO_ANTERIOR = _ANO_ACTUAL - 1


class TabProyeccion(QWidget):

    def __init__(self, controller):
        super().__init__()

        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(14)

        # --- Panel de controles (inflacion del rubro + inflacion mensual) ---
        self.controles = SeccionControlesProyeccion(
            controller,
            on_cambio=self._refrescar_tablas
        )
        layout.addWidget(self.controles)

        # --- Sub-pestañas: Ventas / Costos / Gastos ---
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas proyectadas",
            descripcion=(
                f"Ventas de {_ANO_ANTERIOR} ajustadas por crecimiento, inflación del rubro "
                f"e inflación mensual de {_ANO_ACTUAL}."
            ),
            model=TablaProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                crecimiento_fn=lambda uni: uni.crecimiento,
                set_crecimiento_fn=lambda emp, uni, crecimiento:
                    controller.actualizar_crecimiento_unidad(emp, uni, crecimiento),
                proyeccion_fn=lambda emp, uni:
                    controller.obtener_venta_proyectada(emp, uni),
                crecimiento_editable=True,
                nombre_columna_0="Unidad"
            )
        )

        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos proyectados",
            descripcion=(
                f"Costos de {_ANO_ANTERIOR} ajustados por crecimiento, inflación del rubro "
                f"e inflación mensual de {_ANO_ACTUAL}."
            ),
            model=TablaProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                crecimiento_fn=lambda uni: uni.crecimiento,
                set_crecimiento_fn=lambda emp, uni, crecimiento:
                    controller.actualizar_crecimiento_unidad(emp, uni, crecimiento),
                proyeccion_fn=lambda emp, uni:
                    controller.obtener_costo_proyectado(emp, uni),
                crecimiento_editable=False,
                nombre_columna_0="Unidad"
            )
        )

        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos proyectados",
            descripcion=(
                f"Gastos de estructura de {_ANO_ACTUAL} proyectados a partir del valor "
                f"de noviembre de {_ANO_ANTERIOR}, con inflación mensual acumulada."
            ),
            model=TablaGastosProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                proyeccion_fn=lambda emp, cta:
                    controller.obtener_gasto_proyectado(emp, cta),
                nombre_columna_0="Cuenta Contable"
            )
        )

        self.tabs.addTab(self.seccion_ventas, "Ventas")
        self.tabs.addTab(self.seccion_costos, "Costos")
        self.tabs.addTab(self.seccion_gastos, "Gastos")

        layout.addWidget(self.tabs)

    def refrescar(self, empresa):
        self.empresa = empresa
        self.controles.refrescar(empresa)
        self._refrescar_tablas()

    def _refrescar_tablas(self):
        if self.empresa is None:
            return
        self.seccion_ventas.refrescar(self.empresa)
        self.seccion_costos.refrescar(self.empresa)
        self.seccion_gastos.refrescar(self.empresa)
