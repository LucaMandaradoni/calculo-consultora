"""Tablas de la tab «Proyección Económica»: valores calculados, no cargados."""

from PySide6.QtCore import Qt

from backend.serie_mensual import SerieMensual
from ui.tablas.columnas import ColumnaCrecimiento
from ui.tablas.costos import TablaCostosModel
from ui.tablas.mensual import TablaMensualModel


class TablaProyeccionModel(TablaMensualModel):
    """
    Ventas o costos proyectados. Suma una columna de crecimiento editable antes
    de los meses; el resto de las columnas y toda la mecanica de la tabla las
    aporta `TablaMensualModel`.
    """

    FLAGS_FILA_TOTAL = Qt.ItemIsEnabled
    COLOR_FILA_TOTAL = None

    def __init__(self, controller, get_items_fn, get_nombre_fn, crecimiento_fn,
                 set_crecimiento_fn, proyeccion_fn, crecimiento_editable=True,
                 nombre_columna_0="Item", facturacion_fn=None):
        self.get_crecimiento = crecimiento_fn
        self.set_crecimiento = set_crecimiento_fn
        self.crecimiento_editable = crecimiento_editable
        self.proyeccion_fn = proyeccion_fn
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=None,
            set_valor_fn=None,           # los meses son calculados: solo lectura
            nombre_columna_0=nombre_columna_0,
            facturacion_fn=facturacion_fn,
        )
        self.controller = controller

    def columnas_antes_de_los_meses(self):
        return [ColumnaCrecimiento()]

    def calcular_valores(self, item):
        if self.empresa is None:
            return SerieMensual.cero()
        return SerieMensual.desde(self.proyeccion_fn(self.empresa, item))


class TablaGastosProyeccionModel(TablaMensualModel):
    """
    Gastos proyectados por cuenta contable. Solo lectura: los valores salen de
    inflar el gasto de noviembre con la inflacion acumulada, asi que no hay
    columna de crecimiento ni celdas editables.
    """

    def __init__(self, controller, get_items_fn, get_nombre_fn, proyeccion_fn,
                 nombre_columna_0="Cuenta Contable", facturacion_fn=None,
                 porcentaje_sobre_total=False):
        self.proyeccion_fn = proyeccion_fn
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=None,
            set_valor_fn=None,
            nombre_columna_0=nombre_columna_0,
            facturacion_fn=facturacion_fn,
            porcentaje_sobre_total=porcentaje_sobre_total,
        )
        self.controller = controller

    def calcular_valores(self, item):
        if self.empresa is None:
            return SerieMensual.cero()
        return SerieMensual.desde(self.proyeccion_fn(self.empresa, item))


class TablaCostosProyeccionModel(TablaCostosModel):
    """
    Costos PROYECTADOS con las columnas Modo + % Costo (iguales que las demás
    tablas de costos), pero SÓLO LECTURA: los meses muestran la proyección y no
    se edita nada. El modo y el porcentaje se leen del costo base del año pasado
    —determinan cómo se proyecta cada fila (ver `Empresa.proyectar_costos`)— y se
    muestran como texto porque el modelo no recibe `set_modo_fn`/`set_porcentaje_fn`.
    """

    def calcular_valores(self, item):
        if self.empresa is None:
            return SerieMensual.cero()
        return SerieMensual.desde(self.proyeccion_fn(self.empresa, item))

    def estilo_de(self, item):
        # Todo es proyección de sólo lectura: las celdas se ven igual, sin el gris
        # de "derivado" que llevan las celdas en % de las tablas editables.
        return self._estilo
