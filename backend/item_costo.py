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

from backend.item_empresa import ItemIdentificable
from backend.serie_mensual import SerieMensual

MODO_MANUAL = "manual"
MODO_PORCENTAJE = "porcentaje"


class CostoSegunModo:
    """
    Un costo que se carga mes a mes O se deriva como % de una base de ventas.

    Encapsula el par (modo, porcentaje, valores) que antes andaba suelto como
    tres atributos por separado y duplicado dos veces en cada item (una para el
    costo base y otra para el costo real), con su `if modo == "porcentaje"`
    repetido en cada lectura.
    """

    def __init__(self, valores=None, modo=MODO_MANUAL, porcentaje=0):
        self.valores = SerieMensual.desde(valores)
        self.modo = modo
        self.porcentaje = porcentaje

    @classmethod
    def desde_dict(cls, data, clave_valores, clave_modo, clave_porcentaje):
        return cls(
            valores=data.get(clave_valores),
            modo=data.get(clave_modo, MODO_MANUAL),
            porcentaje=data.get(clave_porcentaje, 0),
        )

    def es_porcentual(self):
        return self.modo == MODO_PORCENTAJE

    def calcular(self, base_de_ventas):
        """Costo efectivo de cada mes segun el modo vigente."""
        if self.es_porcentual():
            return SerieMensual.desde(base_de_ventas).porcentaje_de(self.porcentaje)
        return self.valores

    def usar_manual(self):
        self.modo = MODO_MANUAL

    def usar_porcentaje(self, porcentaje):
        self.modo = MODO_PORCENTAJE
        self.porcentaje = porcentaje

    def fijar_mes(self, mes, valor):
        self.valores = self.valores.con_mes(mes, valor)


class ItemDeCosto(ItemIdentificable):
    """
    Fila de la tabla de costos. Mantiene dos costos paralelos e independientes:
    el BASE (año pasado, sirve de punto de partida para proyectar) y el REAL
    (año en curso, se carga mes a mes).

    Las subclases deben implementar `base_ventas_pasadas()` y
    `base_ventas_reales()`.
    """

    def __init__(self, data):
        super().__init__(data)
        self.costo_base = CostoSegunModo.desde_dict(
            data, "costos", "modo_costos", "porcentaje_costo")
        self.costo_real = CostoSegunModo.desde_dict(
            data, "costos_reales", "modo_costos_reales", "porcentaje_costos_reales")
        self.crecimiento = data.get("crecimiento", 0)

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "costos": self.costo_base.valores.lista(),
            "modo_costos": self.costo_base.modo,
            "porcentaje_costo": self.costo_base.porcentaje,
            "costos_reales": self.costo_real.valores.lista(),
            "modo_costos_reales": self.costo_real.modo,
            "porcentaje_costos_reales": self.costo_real.porcentaje,
            "crecimiento": self.crecimiento,
        })
        return datos

    # ---- puntos de extension: que ventas usa el modo "% sobre ventas" ----

    def base_ventas_pasadas(self):
        raise NotImplementedError

    def base_ventas_reales(self):
        raise NotImplementedError

    def base_ventas_proyectadas(self, empresa, escenario=None):
        """Ventas proyectadas sobre las que se aplica el «% sobre ventas»."""
        raise NotImplementedError

    # ------------------------------- costos -------------------------------

    def obtener_costos(self):
        return self.costo_base.calcular(self.base_ventas_pasadas())

    def obtener_costos_reales(self):
        return self.costo_real.calcular(self.base_ventas_reales())

    def costo_total(self):
        return self.obtener_costos().total()

    # -- compatibilidad: la UI lee/escribe el modo y el porcentaje por nombre --

    @property
    def modo_costos(self):
        return self.costo_base.modo

    @property
    def porcentaje_costo(self):
        return self.costo_base.porcentaje

    @porcentaje_costo.setter
    def porcentaje_costo(self, valor):
        self.costo_base.porcentaje = valor

    @property
    def modo_costos_reales(self):
        return self.costo_real.modo

    @property
    def porcentaje_costos_reales(self):
        return self.costo_real.porcentaje

    @porcentaje_costos_reales.setter
    def porcentaje_costos_reales(self, valor):
        self.costo_real.porcentaje = valor

    @property
    def costos(self):
        return self.costo_base.valores

    @costos.setter
    def costos(self, valores):
        self.costo_base.valores = SerieMensual.desde(valores)

    @property
    def costos_reales(self):
        return self.costo_real.valores

    @costos_reales.setter
    def costos_reales(self, valores):
        self.costo_real.valores = SerieMensual.desde(valores)

    def usar_costos_manual(self):
        self.costo_base.usar_manual()

    def usar_costos_porcentaje(self, porcentaje):
        self.costo_base.usar_porcentaje(porcentaje)

    def usar_costos_reales_manual(self):
        self.costo_real.usar_manual()

    def usar_costos_reales_porcentaje(self, porcentaje):
        self.costo_real.usar_porcentaje(porcentaje)
