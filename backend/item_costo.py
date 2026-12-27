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


class ItemDeCosto(ItemIdentificable):
    """
    Fila de la tabla de costos. Mantiene dos costos: el BASE (año pasado, sirve
    de punto de partida para proyectar) y el REAL (año en curso).

    El % se carga una sola vez, en el costo base (pestaña «Datos»), y lo usan
    tambien la proyeccion y el costo real. Si el base es «% sobre ventas», el
    costo real de cada mes es ese % de las ventas reales, salvo en los meses con
    un importe cargado a mano, que manda sobre el %.

    Las subclases deben implementar `base_ventas_pasadas()` y
    `base_ventas_reales()`.
    """

    def __init__(self, data):
        super().__init__(data)
        self.costo_base = CostoSegunModo.desde_dict(
            data, "costos", "modo_costos", "porcentaje_costo")
        self.costo_real = CostoSegunModo.desde_dict(
            data, "costos_reales", "modo_costos_reales", "porcentaje_costos_reales")
        if "modo_costos_reales" not in data:
            self.costo_real.modo = MODO_SEGUN_DATOS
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

    def base_ventas_proyectadas(self, proyector):
        """Ventas proyectadas sobre las que se aplica el «% sobre ventas»."""
        raise NotImplementedError

    # ------------------------------- costos -------------------------------

    def obtener_costos(self):
        return self.costo_base.calcular(self.base_ventas_pasadas())

    def obtener_costos_reales(self):
        """
        Costo real de cada mes. Los años cerrados con versiones anteriores
        guardaron un modo y un % propios del costo real, y se siguen leyendo asi.
        """
        if self.costo_real.modo != MODO_SEGUN_DATOS:
            return self.costo_real.calcular(self.base_ventas_reales())
        return SerieMensual.superpuesta(self.costos_reales, self._costos_reales_por_porcentaje())

    def _costos_reales_por_porcentaje(self):
        """El % de «Datos» sobre las ventas reales (cero si se carga mes a mes)."""
        if not self.costo_base.es_porcentual():
            return SerieMensual.cero()
        return self.base_ventas_reales().porcentaje_de(self.porcentaje_costo)

    def cargar_costo_real(self, mes, valor):
        """
        Carga a mano el costo real de un mes; con 0 vuelve a salir del %.
        Confirmar una celda sin cambiarla no cuenta como carga: si no, ese mes
        dejaria de seguir al % sin que nadie lo haya pedido.
        """
        calculado = self._costos_reales_por_porcentaje()[mes]
        if not self.costos_reales[mes] and round(valor, 2) == round(calculado, 2):
            return
        self.costo_real.fijar_mes(mes, valor)

    def unificar_porcentaje_con_datos(self):
        """
        Pasa un costo real guardado con modo y % propios al % unico de «Datos».
        Si en «Datos» la fila se carga mes a mes no hay % que tomar: lo que ya se
        habia calculado queda como importes, para no perderlo.
        """
        if self.costo_real.es_porcentual():
            if self.costo_base.es_porcentual():
                # Importes viejos, de antes de elegir el modo %: no se usaban.
                self.costos_reales = SerieMensual.cero()
            else:
                self.costos_reales = self.obtener_costos_reales().redondeada(2)
        self.costo_real.modo = MODO_SEGUN_DATOS
        self.costo_real.porcentaje = 0

    def heredar_costos_reales(self):
        """
        Cierre de año: lo real pasa a ser el costo base. Se llama ANTES de mover
        las ventas, porque el % se aplica sobre las ventas reales del año que cierra.

        Una fila que salio entera del % sigue en % (da los mismos importes). Con
        algun mes cargado a mano, el % ya no los reproduce y pasa a mes a mes.
        """
        self.costos = self.obtener_costos_reales()
        if not self.costos_reales.esta_vacia():
            self.costo_base.usar_manual()
        self.costos_reales = SerieMensual.cero()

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
