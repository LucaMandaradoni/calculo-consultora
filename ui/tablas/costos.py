"""
Tabla de costos: la unica que ademas del valor mensual deja elegir COMO se
calcula ese valor (mes a mes o como % de las ventas).
"""

from PySide6.QtCore import Qt

from backend.serie_mensual import SerieMensual
from ui.tablas.columnas import ColumnaModoCosto, ColumnaPorcentajeCosto
from ui.tablas.estilo_celda import DERIVADO
from ui.tablas.mensual import TablaMensualModel


class TablaCostosModel(TablaMensualModel):
    """
    Sirve para los tres contextos en que aparecen los costos, y la diferencia
    entre ellos es solo el `estilo` con que se pintan los meses:

      - "plano"   : costos base (Carga / Año pasado). El valor tal cual.
      - "input"   : carga de costos reales. Meses sin cargar en blanco.
      - "overlay" : presupuesto real. El real en rojo sobre la proyeccion en gris.

    El modo y el porcentaje son siempre los del costo de «Datos», el unico lugar
    donde se eligen: las tablas que no reciben `set_modo_fn` / `set_porcentaje_fn`
    los muestran como texto.
    """

    FLAGS_FILA_TOTAL = Qt.ItemIsEnabled
    COLOR_FILA_TOTAL = None

    def __init__(self, *args, set_modo_fn=None, set_porcentaje_fn=None,
                 proyeccion_fn=None, **kwargs):
        self.set_modo_fn = set_modo_fn
        self.set_porcentaje_fn = set_porcentaje_fn
        self.proyeccion_fn = proyeccion_fn
        super().__init__(*args, **kwargs)

    def get_modo(self, item):
        return item.costos.carga_pasada.modo

    def get_porcentaje(self, item):
        return item.costos.carga_pasada.porcentaje

    def columnas_antes_de_los_meses(self):
        return [ColumnaModoCosto(), ColumnaPorcentajeCosto()]

    def columnas_que_no_trae(self, desde, bloque):
        """
        Una tabla de Excel trae el nombre y los meses, sin «Modo» ni «% Costo»:
        al pegarla desde el nombre esas dos se saltean, o los meses quedarían
        corridos. Si el bloque trae un modo, salió de esta misma tabla.
        """
        columnas = [self.indice_de(ColumnaModoCosto), self.indice_de(ColumnaPorcentajeCosto)]
        posicion = columnas[0] - desde
        if posicion <= 0:
            return []
        trae_modo = any(len(fila) > posicion and ColumnaModoCosto.modo_de(fila[posicion])
                        for fila in bloque)
        return [] if trae_modo else columnas

    def estilo_de(self, item):
        """
        En modo «% sobre ventas» el valor es derivado y no se edita... salvo que
        el estilo de la tabla mande por sobre el modo, como el overlay: ahi el
        costo real en % tambien es un dato real y se muestra como tal.
        """
        if self._estilo.ignora_modo_del_item:
            return self._estilo
        if self.get_modo(item) == "porcentaje":
            return DERIVADO
        return self._estilo

    def mes_editable(self, item):
        # En modo «% sobre ventas» el valor es derivado: no se carga a mano.
        return super().mes_editable(item) and self.get_modo(item) == "manual"

    def calcular_proyectados(self, item):
        if self.proyeccion_fn is None or self.empresa is None:
            return SerieMensual.cero()
        return SerieMensual.desde(self.proyeccion_fn(self.empresa, item))


class TablaCostosRealesModel(TablaCostosModel):
    """
    Costos del presupuesto real. En las filas con «% sobre ventas» el mes sale
    solo del % de «Datos», pero igual se puede cargar encima el importe real.
    """

    def mes_editable(self, item):
        return self.set_valor is not None
