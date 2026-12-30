"""Tab «Presupuesto Real»: lo proyectado con los datos reales encima."""

from backend.pasado_y_real import REAL
from helpers.calendario import anio_de
from ui.helpers.avisos import (
    texto_aviso_datos_reales_corto, texto_aviso_datos_reales_detallado,
)
from ui.tablas.costos import TablaCostosRealesModel
from ui.tablas.real_vs_proyectado import TablaRealVsProyeccionModel
from ui.tabs.tab_economica import TabEconomica
from ui.widgets.banner_aviso import BannerAviso
from ui.widgets.controles_proyeccion import SeccionInflacionReal
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.seccion_tabla import SeccionTablaMensual

DESCRIPCION_RESUMEN = (
    "Estado de resultados real mes a mes (usa el dato real cargado y completa "
    "con la proyección los meses pendientes). "
    "Resultado bruto = ventas − costos. "
    "Rentabilidad neta = ventas − costos − gastos."
)


def _descripcion_overlay(anio):
    return (f"Valores proyectados para {anio} en gris. A medida que cargás los "
            "datos reales, reemplazan la estimación y se muestran en ROJO.")


def _descripcion_costos(anio):
    return (f"{_descripcion_overlay(anio)}\n\n"
            f"El «% Costo» es el de «Datos {anio - 1}» y se cambia sólo ahí. En las "
            "filas con «% sobre ventas», el costo del mes se completa solo con ese % "
            "de las ventas reales. Si cargás un importe en un mes, vale ese importe; "
            "si lo borrás, vuelve a salir del %.")


class TabPresupuestoEconomicoReal(TabEconomica):
    """
    Muestra las tablas proyectadas (ventas, costos y gastos) sobre las que, a
    medida que se cargan los datos reales del año, los valores reales
    SOBREESCRIBEN la estimacion y se resaltan en rojo.
    """

    def anio_de_las_pestanias(self):
        return anio_de(self.empresa)

    def widgets_encima_de_las_tabs(self):
        self.banner = BannerAviso()
        # Al cargar la inflacion real se recalculan los valores proyectados
        # (los grises) de todas las tablas: hay que re-dibujarlas.
        self.controles = SeccionInflacionReal(
            self.controller, on_cambio=self._al_cambiar_la_inflacion)
        return [self.banner, self.controles]

    def crear_secciones(self):
        controller = self.controller
        descripcion = _descripcion_overlay(anio_de(self.empresa))

        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas reales vs. proyectadas",
            descripcion=descripcion,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_reales_fn=lambda uni: uni.ventas.real,
                set_real_fn=lambda emp, uni, mes, val:
                    controller.actualizar_mes(emp, uni.ventas, REAL, mes, val),
                proyeccion_fn=controller.obtener_venta_proyectada_real,
                nombre_columna_0="Unidad",
                facturacion_fn=controller.facturacion_anual_real,
            ),
        )

        # El modo y el % se muestran pero no se editan: son los de «Datos».
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos reales vs. proyectados",
            descripcion=_descripcion_costos(anio_de(self.empresa)),
            model=TablaCostosRealesModel(
                get_items_fn=lambda emp: emp.items_costo(),
                get_nombre_fn=lambda it: it.nombre,
                get_valores_fn=lambda it: it.costos.real,
                set_valor_fn=lambda emp, it, mes, val:
                    controller.actualizar_mes(emp, it.costos, REAL, mes, val),
                set_nombre_fn=lambda emp, it, nombre:
                    controller.renombrar_item(it, nombre),
                proyeccion_fn=controller.obtener_costo_proyectado_real,
                nombre_columna_0="Unidad / Componente",
                facturacion_fn=controller.facturacion_anual_real,
                estilo="overlay",
            ),
        )

        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos reales vs. proyectados",
            descripcion=descripcion,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                get_reales_fn=lambda cta: cta.gastos.real,
                set_real_fn=lambda emp, cta, mes, val:
                    controller.actualizar_mes(emp, cta.gastos, REAL, mes, val),
                proyeccion_fn=controller.obtener_gasto_proyectado_real,
                nombre_columna_0="Cuenta Contable",
                porcentaje_sobre_total=True,
            ),
        )

        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "real"),
            descripcion=DESCRIPCION_RESUMEN,
        )

        return [
            ("Ventas", self.seccion_ventas),
            ("Costos", self.seccion_costos),
            ("Gastos", self.seccion_gastos),
            ("Resumen", self.seccion_resumen),
        ]

    def al_refrescar(self, empresa):
        self.controles.refrescar(empresa)
        descripcion = _descripcion_overlay(anio_de(empresa))
        for seccion in (self.seccion_ventas, self.seccion_gastos):
            seccion.set_descripcion(descripcion)
        self.seccion_costos.set_descripcion(_descripcion_costos(anio_de(empresa)))
        self.actualizar_avisos(empresa)

    def al_cambiar_valores(self):
        super().al_cambiar_valores()
        # Cargar un dato puede completar un mes: el aviso de faltantes cambia.
        self.actualizar_avisos(self.empresa)

    def _al_cambiar_la_inflacion(self):
        self.refrescar_secciones()
        self.actualizar_avisos(self.empresa)

    def actualizar_avisos(self, empresa):
        faltantes = self.controller.faltantes_datos_reales(empresa)
        self.banner.actualizar(
            texto_aviso_datos_reales_corto(faltantes, anio_de(empresa)),
            texto_aviso_datos_reales_detallado(
                faltantes, anio_de(empresa),
                self.controller.detalle_datos_reales_faltantes(empresa)))
