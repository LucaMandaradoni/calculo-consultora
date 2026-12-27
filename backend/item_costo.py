"""
`ItemDeCosto`: todo lo que puede ser una fila de la tabla de costos.

`UnidadDeNegocio` y `ComponenteCosto` eran practicamente la misma clase escrita
dos veces: compartian 7 atributos y 8 metodos identicos. La UNICA diferencia
real era sobre que base se aplica el modo "% sobre ventas":

    UnidadDeNegocio   -> sobre sus propias ventas
    ComponenteCosto   -> sobre las ventas totales de la empresa

Eso es exactamente un Template Method: la logica del costo vive aca una sola
vez, y cada subclase solo responde de donde saca su base de ventas.
"""

from backend.costo_segun_modo import MODO_SEGUN_DATOS, CostoSegunModo
from backend.item_empresa import ItemIdentificable
from backend.pasado_y_real import CostosPasadoYReal


class ItemDeCosto(ItemIdentificable):
    """
    Fila de la tabla de costos: tiene un par de costos pasado/real y sabe sobre
    que ventas se aplica su «% sobre ventas».

    Las subclases deben implementar `base_ventas_pasadas()` y
    `base_ventas_reales()`.
    """

    def __init__(self, data):
        super().__init__(data)
        pasada = CostoSegunModo.desde_dict(
            data, "costos", "modo_costos", "porcentaje_costo")
        real = CostoSegunModo.desde_dict(
            data, "costos_reales", "modo_costos_reales", "porcentaje_costos_reales")
        if "modo_costos_reales" not in data:
            real.modo = MODO_SEGUN_DATOS
        self.costos = CostosPasadoYReal(self, pasada, real)
        self.crecimiento = data.get("crecimiento", 0)

    def to_dict(self):
        datos = super().to_dict()
        pasada, real = self.costos.carga_pasada, self.costos.carga_real
        datos.update({
            "costos": pasada.valores.lista(),
            "modo_costos": pasada.modo,
            "porcentaje_costo": pasada.porcentaje,
            "costos_reales": real.valores.lista(),
            "modo_costos_reales": real.modo,
            "porcentaje_costos_reales": real.porcentaje,
            "crecimiento": self.crecimiento,
        })
        return datos

    # ---- puntos de extension: que ventas usa el modo "% sobre ventas" ----

    def base_ventas_pasadas(self):
        raise NotImplementedError

    def base_ventas_reales(self):
        raise NotImplementedError

    def base_ventas_proyectadas(self, proyector):
        """Ventas proyectadas sobre las que se aplica el «% sobre ventas»."""
        raise NotImplementedError

    def costo_total(self):
        return self.costos.pasado.total()
