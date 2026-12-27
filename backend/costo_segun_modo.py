"""`CostoSegunModo`: un costo cargado mes a mes o como % de las ventas."""

from backend.serie_mensual import SerieMensual

MODO_MANUAL = "manual"
MODO_PORCENTAJE = "porcentaje"
#: Solo para el costo REAL: el modo y el % son los del costo de «Datos».
MODO_SEGUN_DATOS = "segun_datos"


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
