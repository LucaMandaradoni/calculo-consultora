from backend.item_costo import ItemDeCosto
from backend.serie_mensual import SerieMensual


class ComponenteCosto(ItemDeCosto):
    """
    Entrada de la tabla de costos que NO es una unidad de negocio: da lugar a
    costos indirectos o generales que no dependen de una linea de venta.

    Como no tiene ventas propias, en modo "% sobre ventas" el porcentaje se
    aplica sobre las ventas TOTALES de la empresa. Esa es la unica diferencia
    con `UnidadDeNegocio`: todo el resto lo aporta `ItemDeCosto`.
    """

    NOMBRE_POR_DEFECTO = "Componente"
    ETIQUETA = "Componente"

    def __init__(self, data):
        super().__init__(data)
        # Referencia a la empresa para el % sobre ventas totales. NO se serializa.
        self._empresa = None

    # -- el % de un componente se aplica sobre las ventas de toda la empresa --

    def base_ventas_pasadas(self):
        if self._empresa is None:
            return SerieMensual.cero()
        return self._empresa.total_mensual_ventas_pasadas()

    def base_ventas_reales(self):
        if self._empresa is None:
            return SerieMensual.cero()
        return self._empresa.total_mensual_ventas_reales()

    def base_ventas_proyectadas(self, empresa, escenario=None):
        return empresa.total_ventas_proyectadas(escenario)
