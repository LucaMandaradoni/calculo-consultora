"""Tab «Proyección Económica»: el plan del año que viene."""

from helpers.calendario import anio_actual, anio_pasado
from ui.tablas.proyeccion import (
    TablaCostosProyeccionModel, TablaGastosProyeccionModel, TablaProyeccionModel,
)
from ui.tabs.tab_economica import TabEconomica
from ui.widgets.controles_proyeccion import SeccionControlesProyeccion
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.seccion_tabla import SeccionTablaMensual

DESCRIPCION_RESUMEN = (
    "Estado de resultados proyectado mes a mes. "
    "Resultado bruto = ventas − costos. "
    "Rentabilidad neta = ventas − costos − gastos de estructura."
)


def _ajustadas_por(que, anterior, anio):
    return (f"{que} de {anterior} ajustados por crecimiento, inflación del rubro "
            f"e inflación mensual de {anio}.")


class TabProyeccion(TabEconomica):
    """Ventas, costos y gastos proyectados, mas el resultado que se espera."""

    def anio_de_las_pestanias(self):
        return anio_actual()

    def widgets_encima_de_las_tabs(self):
        # Al tocar la inflacion hay que re-dibujar las tablas: todo lo que
        # muestran es calculado a partir de ella.
        self.controles = SeccionControlesProyeccion(
            self.controller, on_cambio=self.refrescar_secciones)
        return [self.controles]

    def crear_secciones(self):
        controller = self.controller

        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas proyectadas",
            model=TablaProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                crecimiento_fn=lambda uni: uni.crecimiento,
                set_crecimiento_fn=self._al_cambiar_crecimiento,
                proyeccion_fn=controller.obtener_venta_proyectada,
                crecimiento_editable=True,
                nombre_columna_0="Unidad",
                facturacion_fn=controller.facturacion_anual_proyectada,
            ),
        )

        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos proyectados",
            model=TablaCostosProyeccionModel(
                get_items_fn=lambda emp: emp.items_costo(),
                get_nombre_fn=lambda it: it.nombre,
                get_valores_fn=None,          # los meses salen de la proyección
                set_valor_fn=None,            # sólo lectura
                proyeccion_fn=controller.obtener_costo_proyectado,
                nombre_columna_0="Unidad / Componente",
                facturacion_fn=controller.facturacion_anual_proyectada,
            ),
        )

        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos proyectados",
            model=TablaGastosProyeccionModel(
                controller=controller,
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                proyeccion_fn=controller.obtener_gasto_proyectado,
                nombre_columna_0="Cuenta Contable",
                porcentaje_sobre_total=True,
            ),
        )

        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "proyectado"),
            descripcion=DESCRIPCION_RESUMEN,
        )

        return [
            ("Ventas", self.seccion_ventas),
            ("Costos", self.seccion_costos),
            ("Gastos", self.seccion_gastos),
            ("Resumen", self.seccion_resumen),
        ]

    def _al_cambiar_crecimiento(self, empresa, unidad, crecimiento):
        """
        Al editar el crecimiento de una unidad en la tabla de ventas, hay que
        recalcular en el acto los costos en modo «% sobre ventas»: su valor es ese
        % de la venta proyectada del mes (de la unidad, o la total para un
        componente), que acaba de cambiar. El resumen
        (ventas − costos) también. La tabla de ventas se repinta sola con su propio
        `dataChanged`; los gastos no dependen de las ventas, así que no se tocan.
        """
        resultado = self.controller.actualizar_crecimiento_unidad(
            empresa, unidad, crecimiento)
        self.seccion_costos.refrescar(empresa)
        self.seccion_resumen.refrescar(empresa)
        return resultado

    def al_refrescar(self, empresa):
        self.controles.refrescar(empresa)

        anio, anterior = anio_actual(), anio_pasado()
        self.seccion_ventas.set_descripcion(_ajustadas_por("Ventas", anterior, anio))
        self.seccion_costos.set_descripcion(
            f"Según el modo del costo de {anterior}: «Mes a mes» proyecta el costo "
            f"de {anterior} por crecimiento e inflación (igual que la venta); "
            f"«% sobre ventas» aplica ese % a la venta proyectada de la unidad "
            f"(los componentes, a la venta total).")
        self.seccion_gastos.set_descripcion(
            f"Gastos de estructura de {anio} proyectados a partir del valor de "
            f"noviembre de {anterior}, con inflación mensual acumulada.")
