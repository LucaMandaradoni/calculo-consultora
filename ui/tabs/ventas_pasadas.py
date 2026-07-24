"""Tab «Ventas del año pasado»: el año cerrado completo, con su resultado."""

from ui.tabs.anio_pasado import TabAnioPasado
from ui.widgets.seccion_resumen import SeccionResumen

DESCRIPCION_RESUMEN = (
    "Estado de resultados del año pasado mes a mes. "
    "Resultado bruto = ventas − costos. "
    "Rentabilidad neta = ventas − costos − gastos de estructura."
)


class TabVentasPasadas(TabAnioPasado):
    """
    Vista completa del AÑO PASADO: las tres tablas editables de `TabAnioPasado`
    mas un Resumen con el resultado bruto y la rentabilidad neta del año.
    """

    def crear_secciones(self):
        secciones = super().crear_secciones()
        self.seccion_resumen = SeccionResumen(
            self.controller,
            series_fn=lambda emp: self.controller.resumen_series(emp, "pasado"),
            descripcion=DESCRIPCION_RESUMEN,
        )
        return secciones + [("Resumen", self.seccion_resumen)]

    def al_refrescar(self, empresa):
        super().al_refrescar(empresa)
        self.seccion_costos.set_titulo(f"Costos del Año Pasado ({self.anio_de_las_pestanias()})")
