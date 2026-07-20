import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget
)

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.proyeccion import TablaProyeccionModel, TablaGastosProyeccionModel
from ui.widgets.controles_proyeccion import SeccionControlesProyeccion
from ui.widgets.seccion_resumen import SeccionResumen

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
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_proyectada(emp),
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
                get_items_fn=lambda emp: emp.items_costo(),
                get_nombre_fn=lambda it: it.nombre,
                crecimiento_fn=lambda it: getattr(it, "crecimiento", 0),
                set_crecimiento_fn=lambda emp, it, crecimiento:
                    controller.actualizar_crecimiento_unidad(emp, it, crecimiento),
                proyeccion_fn=lambda emp, it:
                    controller.obtener_costo_proyectado(emp, it),
                crecimiento_editable=False,
                nombre_columna_0="Unidad / Componente",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_proyectada(emp),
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
                nombre_columna_0="Cuenta Contable",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_proyectada(emp),
            )
        )

        # --- Resumen (resultado bruto y rentabilidad neta) ---
        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "proyectado"),
            descripcion=(
                "Estado de resultados proyectado mes a mes. "
                "Resultado bruto = ventas − costos. "
                "Rentabilidad neta = ventas − costos − gastos de estructura."
            ),
        )

        self.tabs.addTab(self.seccion_ventas, f"Ventas {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_costos, f"Costos {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_gastos, f"Gastos {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_resumen, "Resumen")

        layout.addWidget(self.tabs)

    def refrescar(self, empresa):
        self.empresa = empresa
        self.controles.refrescar(empresa)
        self._actualizar_etiquetas_anio(empresa)
        self._refrescar_tablas()

    def _actualizar_etiquetas_anio(self, empresa):
        if empresa is None:
            return
        anio = datetime.date.today().year   # año en curso (real, del SO)
        anterior = anio - 1

        self.tabs.setTabText(0, f"Ventas {anio}")
        self.tabs.setTabText(1, f"Costos {anio}")
        self.tabs.setTabText(2, f"Gastos {anio}")

        self.seccion_ventas.descripcion.setText(
            f"Ventas de {anterior} ajustadas por crecimiento, inflación del rubro "
            f"e inflación mensual de {anio}."
        )
        self.seccion_costos.descripcion.setText(
            f"Costos de {anterior} ajustados por crecimiento, inflación del rubro "
            f"e inflación mensual de {anio}."
        )
        self.seccion_gastos.descripcion.setText(
            f"Gastos de estructura de {anio} proyectados a partir del valor "
            f"de noviembre de {anterior}, con inflación mensual acumulada."
        )

    def _refrescar_tablas(self):
        if self.empresa is None:
            return
        self.seccion_ventas.refrescar(self.empresa)
        self.seccion_costos.refrescar(self.empresa)
        self.seccion_gastos.refrescar(self.empresa)
        self.seccion_resumen.refrescar(self.empresa)
