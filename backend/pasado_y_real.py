"""
Los dos juegos de numeros que lleva cada item: el del AÑO PASADO, base de la
proyeccion, y el REAL del año en curso, que se carga mes a mes.

Ventas, costos y gastos guardaban ese par con nombres distintos y repetian lo
que se hace con el: leerlo, escribir un mes y pasar lo real a pasado al cerrar
el año. Ahora cada item TIENE el par (o los pares) que le corresponden:

    unidad.ventas        PasadoYReal
    unidad.costos        CostosPasadoYReal
    componente.costos    CostosPasadoYReal
    cuenta.gastos        PasadoYReal

Las dos clases se usan igual: `pasado`, `real`, `fijar_mes()` y `cerrar_anio()`.
No va en `ItemIdentificable` porque un rubro o un escenario no tienen estos
datos, y una unidad tiene dos pares.
"""

from backend.costo_segun_modo import MODO_SEGUN_DATOS
from backend.serie_mensual import CampoSerie, SerieMensual

PASADO = "pasado"
REAL = "real"


class PasadoYReal:
    """El par tal como se carga, mes a mes."""

    pasado = CampoSerie()
    real = CampoSerie()

    def __init__(self, pasado=None, real=None):
        self.pasado = pasado
        self.real = real

    def fijar_mes(self, periodo, mes, valor):
        """`periodo` es PASADO o REAL."""
        setattr(self, periodo, getattr(self, periodo).con_mes(mes, valor))

    def cerrar_anio(self):
        """Lo real pasa a ser lo pasado y el año nuevo arranca en blanco."""
        self.pasado = self.real
        self.real = SerieMensual.cero()


class CostosPasadoYReal:
    """
    El par de los costos, que ademas pueden ser un % de las ventas. `pasado` y
    `real` ya vienen calculados; lo que se cargo (modo, % y valores) esta en
    `carga_pasada` y `carga_real`.

    El % se carga una sola vez, en `carga_pasada` (pestaña «Datos»), y lo usan
    tambien la proyeccion y el costo real. Si es «% sobre ventas», el costo real
    de cada mes es ese % de las ventas reales, salvo en los meses con un importe
    cargado a mano, que manda sobre el %.
    """

    def __init__(self, item, carga_pasada, carga_real):
        # El item dice sobre que ventas va el %: las propias o las totales.
        self._item = item
        self.carga_pasada = carga_pasada
        self.carga_real = carga_real

    @property
    def pasado(self):
        return self.carga_pasada.calcular(self._item.base_ventas_pasadas())

    @property
    def real(self):
        """
        Los años cerrados con versiones anteriores guardaron un modo y un %
        propios del costo real, y se siguen leyendo asi.
        """
        if self.carga_real.modo != MODO_SEGUN_DATOS:
            return self.carga_real.calcular(self._item.base_ventas_reales())
        return SerieMensual.superpuesta(self.carga_real.valores, self._real_por_porcentaje())

    def _real_por_porcentaje(self):
        """El % de «Datos» sobre las ventas reales (cero si se carga mes a mes)."""
        if not self.carga_pasada.es_porcentual():
            return SerieMensual.cero()
        return self._item.base_ventas_reales().porcentaje_de(self.carga_pasada.porcentaje)

    def fijar_mes(self, periodo, mes, valor):
        """
        `periodo` es PASADO o REAL. Un costo real en 0 vuelve a salir del %, y
        confirmar una celda sin cambiarla no cuenta como carga: si no, ese mes
        dejaria de seguir al % sin que nadie lo haya pedido.
        """
        if periodo == PASADO:
            self.carga_pasada.fijar_mes(mes, valor)
            return
        calculado = self._real_por_porcentaje()[mes]
        if not self.carga_real.valores[mes] and round(valor, 2) == round(calculado, 2):
            return
        self.carga_real.fijar_mes(mes, valor)

    def cerrar_anio(self):
        """
        Se llama ANTES de cerrar las ventas, porque el % se aplica sobre las
        ventas reales del año que cierra.

        Una fila que salio entera del % sigue en % (da los mismos importes). Con
        algun mes cargado a mano, el % ya no los reproduce y pasa a mes a mes.
        """
        self.carga_pasada.valores = self.real
        if not self.carga_real.valores.esta_vacia():
            self.carga_pasada.usar_manual()
        self.carga_real.valores = SerieMensual.cero()

    def unificar_porcentaje_con_datos(self):
        """
        Pasa un costo real guardado con modo y % propios al % unico de «Datos».
        Si en «Datos» la fila se carga mes a mes no hay % que tomar: lo que ya se
        habia calculado queda como importes, para no perderlo.
        """
        if self.carga_real.es_porcentual():
            if self.carga_pasada.es_porcentual():
                # Importes viejos, de antes de elegir el modo %: no se usaban.
                self.carga_real.valores = SerieMensual.cero()
            else:
                self.carga_real.valores = self.real.redondeada(2)
        self.carga_real.modo = MODO_SEGUN_DATOS
        self.carga_real.porcentaje = 0
