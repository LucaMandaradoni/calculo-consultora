import datetime

from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.real_vs_proyectado import TablaRealVsProyeccionModel
from ui.tablas.costos import TablaCostosModel
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.banner_aviso import BannerAviso
from ui.widgets.controles_proyeccion import SeccionInflacionReal
from ui.helpers.avisos import texto_aviso_datos_reales_detallado

_ANO_ACTUAL = datetime.date.today().year


class TabPresupuestoEconomicoReal(QWidget):
    """
    Presupuesto económico real: muestra las tablas proyectadas (ventas, costos
    y gastos) sobre las que, a medida que se cargan los datos reales del año,
    los valores reales SOBREESCRIBEN la estimación y se resaltan en rojo.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Banner de recordatorio de meses pendientes
        self.banner = BannerAviso()
        layout.addWidget(self.banner)

        # Inflación mes a mes REAL: en gris la proyectada, en rojo la que se carga.
        # Al cambiarla se recalculan los valores proyectados (grises) de las tablas.
        self.controles = SeccionInflacionReal(controller, on_cambio=self._refrescar_tablas)
        layout.addWidget(self.controles)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        descripcion_comun = (
            f"Valores proyectados para {_ANO_ACTUAL} en gris. "
            "A medida que cargás los datos reales, reemplazan la estimación "
            "y se muestran en ROJO."
        )

        # --- Ventas ---
        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas reales vs. proyectadas",
            descripcion=descripcion_comun,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_reales_fn=lambda uni: uni.ventas_reales,
                set_real_fn=lambda emp, uni, mes, val:
                    controller.actualizar_valor_generico(
                        emp, uni, "ventas_reales", mes, val
                    ),
                proyeccion_fn=lambda emp, uni:
                    controller.obtener_venta_proyectada(emp, uni),
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_real(emp),
            ),
        )

        # --- Costos (con selector de Modo / % sobre ventas reales) ---
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos reales vs. proyectados",
            descripcion=descripcion_comun,
            model=TablaCostosModel(
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_valores_fn=lambda uni: uni.obtener_costos_reales(),
                set_valor_fn=lambda emp, uni, mes, val:
                    controller.actualizar_valor_generico(
                        emp, uni, "costos_reales", mes, val
                    ),
                set_modo_fn=lambda emp, uni, modo:
                    controller.actualizar_modo_costos_reales(emp, uni, modo),
                set_porcentaje_fn=lambda emp, uni, pct:
                    controller.actualizar_porcentaje_costos_reales(emp, uni, pct),
                get_modo_fn=lambda uni: uni.modo_costos_reales,
                get_porcentaje_fn=lambda uni: uni.porcentaje_costos_reales,
                proyeccion_fn=lambda emp, uni:
                    controller.obtener_costo_proyectado(emp, uni),
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_real(emp),
                estilo="overlay",
            ),
        )

        # --- Gastos ---
        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos reales vs. proyectados",
            descripcion=descripcion_comun,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                get_reales_fn=lambda cta: cta.gastos_reales,
                set_real_fn=lambda emp, cta, mes, val:
                    controller.actualizar_valor_generico(
                        emp, cta, "gastos_reales", mes, val
                    ),
                proyeccion_fn=lambda emp, cta:
                    controller.obtener_gasto_proyectado(emp, cta),
                nombre_columna_0="Cuenta Contable",
                facturacion_fn=lambda emp:
                    controller.facturacion_anual_real(emp),
            ),
        )

        # --- Resumen real (overlay real/proyectado) ---
        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "real"),
            descripcion=(
                "Estado de resultados real mes a mes (usa el dato real cargado "
                "y completa con la proyección los meses pendientes). "
                "Resultado bruto = ventas − costos. "
                "Rentabilidad neta = ventas − costos − gastos."
            ),
        )

        self.tabs.addTab(self.seccion_ventas, f"Ventas {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_costos, f"Costos {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_gastos, f"Gastos {_ANO_ACTUAL}")
        self.tabs.addTab(self.seccion_resumen, "Resumen")

        layout.addWidget(self.tabs)

    def refrescar(self, empresa):
        self.empresa = empresa
        self._actualizar_etiquetas_anio(empresa)
        self.controles.refrescar(empresa)
        self._refrescar_tablas()
        self.actualizar_avisos(empresa)

    def _refrescar_tablas(self):
        """Re-dibuja las tablas (las llama también el panel de inflación real, para
        que los valores proyectados en gris muten con la inflación recién cargada)."""
        if self.empresa is None:
            return
        self.seccion_resumen.refrescar(self.empresa)
        self.seccion_ventas.refrescar(self.empresa)
        self.seccion_costos.refrescar(self.empresa)
        self.seccion_gastos.refrescar(self.empresa)
        self.actualizar_avisos(self.empresa)

    def _actualizar_etiquetas_anio(self, empresa):
        if empresa is None:
            return
        anio = datetime.date.today().year   # año en curso (real, del SO)

        self.tabs.setTabText(0, f"Ventas {anio}")
        self.tabs.setTabText(1, f"Costos {anio}")
        self.tabs.setTabText(2, f"Gastos {anio}")

        descripcion = (
            f"Valores proyectados para {anio} en gris. "
            "A medida que cargás los datos reales, reemplazan la estimación "
            "y se muestran en ROJO."
        )
        for seccion in (self.seccion_ventas, self.seccion_costos, self.seccion_gastos):
            seccion.descripcion.setText(descripcion)

    def actualizar_avisos(self, empresa):
        faltantes = self.controller.faltantes_datos_reales(empresa)
        self.banner.actualizar(
            texto_aviso_datos_reales_detallado(faltantes, datetime.date.today().year)
        )
