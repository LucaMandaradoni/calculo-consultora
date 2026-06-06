import datetime

from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.real_vs_proyectado import TablaRealVsProyeccionModel
from ui.widgets.banner_aviso import BannerAviso
from ui.helpers.avisos import texto_aviso_datos_reales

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
                nombre_columna_0="Unidad de Negocio",
            ),
        )

        # --- Costos ---
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos reales vs. proyectados",
            descripcion=descripcion_comun,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_reales_fn=lambda uni: uni.costos_reales,
                set_real_fn=lambda emp, uni, mes, val:
                    controller.actualizar_valor_generico(
                        emp, uni, "costos_reales", mes, val
                    ),
                proyeccion_fn=lambda emp, uni:
                    controller.obtener_costo_proyectado(emp, uni),
                nombre_columna_0="Unidad de Negocio",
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
            ),
        )

        self.tabs.addTab(self.seccion_ventas, "Ventas")
        self.tabs.addTab(self.seccion_costos, "Costos")
        self.tabs.addTab(self.seccion_gastos, "Gastos")

        layout.addWidget(self.tabs)

    def refrescar(self, empresa):
        self.empresa = empresa
        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        self.seccion_gastos.refrescar(empresa)
        self.actualizar_avisos(empresa)

    def actualizar_avisos(self, empresa):
        pendientes = self.controller.meses_pendientes_datos_reales(empresa)
        self.banner.actualizar(texto_aviso_datos_reales(pendientes, _ANO_ACTUAL))
