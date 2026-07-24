"""Tabla que superpone los valores REALES sobre los PROYECTADOS."""

from backend.serie_mensual import SerieMensual
from ui.tablas.mensual import TablaMensualModel


class TablaRealVsProyeccionModel(TablaMensualModel):
    """
    Muestra el dato real cuando esta cargado (en rojo y negrita) y la proyeccion
    cuando todavia no lo esta (en gris, como estimacion).

    Es generica: la proyeccion sale de `proyeccion_fn(empresa, item)`, asi que
    sirve igual para ventas, costos o gastos. Todo el comportamiento de las
    celdas lo aporta el estilo «real sobre proyectado»; esta clase solo conecta
    de donde salen las dos series.
    """

    def __init__(self, controller, get_items_fn, get_nombre_fn, get_reales_fn,
                 set_real_fn, proyeccion_fn, nombre_columna_0="Item",
                 facturacion_fn=None, porcentaje_sobre_total=False):
        self.proyeccion_fn = proyeccion_fn
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=get_reales_fn,
            set_valor_fn=set_real_fn,
            nombre_columna_0=nombre_columna_0,
            facturacion_fn=facturacion_fn,
            porcentaje_sobre_total=porcentaje_sobre_total,
            estilo="overlay",
        )
        self.controller = controller

    def calcular_proyectados(self, item):
        if self.empresa is None:
            return SerieMensual.cero()
        return SerieMensual.desde(self.proyeccion_fn(self.empresa, item))
