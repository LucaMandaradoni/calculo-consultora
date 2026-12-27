"""
`Proyector`: el calculo de la proyeccion, separado de los datos de la empresa.

`Empresa` guardaba los datos Y ademas sabia proyectarlos. Aca queda solo el
calculo: un proyector lee la empresa, nunca la modifica, y trabaja siempre con
una inflacion (`EscenarioInflacion`) fijada al crearlo:

    Proyector(empresa)                              -> lo proyectado
    Proyector(empresa, empresa.escenario_real())    -> con la inflacion real
    ProyectorSimulado(empresa, escenario)           -> «¿que pasa si...?»

El simulado esta en `escenario_simulado.py`: hereda de este y solo agrega los
ajustes, asi que las reglas de la proyeccion estan escritas una sola vez.
"""

from backend.escenario_inflacion import EscenarioInflacion, a_fraccion
from backend.serie_mensual import SerieMensual
from helpers.calendario import MESES_DEL_ANIO

#: Meses de gasto que se presupuestan por año (12 + medio aguinaldo).
MESES_DE_GASTO_ANUAL = 12.5


class Proyector:

    def __init__(self, empresa, inflacion=None):
        self.empresa = empresa
        self.inflacion = inflacion if inflacion is not None else EscenarioInflacion.proyectado(empresa)

    # ------------------------------ por item ------------------------------

    def ventas(self, unidad):
        return self._serie(unidad.ventas_pasadas, unidad.crecimiento)

    def costos(self, item):
        """
        Costo proyectado de un item, según el modo de su costo del año pasado:

        - «% sobre ventas»: el costo del mes es ese % de la venta proyectada de
          ese mes. Igual que en la planilla: una UNIDAD usa SUS PROPIAS ventas
          proyectadas; un COMPONENTE (sin ventas propias) usa la venta total.
          La venta proyectada ya trae la inflación y el crecimiento, así que el
          costo NO se vuelve a inflar.
        - «mes a mes»: el costo del año pasado se proyecta igual que una venta
          (inflación mensual + del rubro + crecimiento de la unidad).
        """
        if item.costo_base.es_porcentual():
            return self._costo_sobre_ventas(item).redondeada(2)
        return self._serie(item.obtener_costos(), item.crecimiento)

    def gastos(self, cuenta):
        """
        Gastos proyectados: el gasto de noviembre se infla mes a mes con la
        inflacion acumulada (sin crecimiento ni inflacion del rubro).
        """
        factores = self.inflacion.factores_acumulados()
        return factores.escalada(cuenta.gasto_mes_noviembre()).redondeada(2)

    # ------------------------------- totales -------------------------------

    def total(self, categoria):
        """Suma mes a mes de una `CategoriaEconomica` (ventas, costos o gastos)."""
        return SerieMensual.sumatoria(
            categoria.items(self.empresa), lambda item: categoria.proyectar(self, item))

    def total_ventas(self):
        return SerieMensual.sumatoria(self.empresa.unidades, self.ventas)

    # ------------------------------- objetivo -------------------------------

    def objetivo_de_venta(self):
        """
        Cuanto hay que vender para cubrir los gastos y la renta deseada. Con un
        margen que no es positivo no hay objetivo posible: ventas en cero.
        """
        empresa = self.empresa
        if empresa.margen <= 0:
            return {"ventas_mensuales": [0] * MESES_DEL_ANIO, "ventas_anuales": 0}

        gasto_anual = empresa.gasto_mensual() * MESES_DE_GASTO_ANUAL

        renta_anual_deseada = empresa.rent_neta_deseada_mensual
        if empresa.moneda_ganancia != "ARS":  # USD
            renta_anual_deseada *= empresa.cotizacion_dolar

        rent_bruta_anual_necesaria = gasto_anual + renta_anual_deseada

        margen_decimal = empresa.margen
        if margen_decimal > 1:
            margen_decimal /= 100

        costo_anual = rent_bruta_anual_necesaria * (1.0 / margen_decimal)
        venta_anual = costo_anual + rent_bruta_anual_necesaria

        return {
            "ventas_mensuales": [venta_anual / MESES_DEL_ANIO] * MESES_DEL_ANIO,
            "ventas_anuales": venta_anual,
            "ventas_usd": (venta_anual / empresa.cotizacion_dolar
                           if empresa.cotizacion_dolar else 0),
            "gasto_anual": gasto_anual,
            "rent_bruta": rent_bruta_anual_necesaria,
        }

    # -------------------------------- nucleo --------------------------------

    def _serie(self, base, crecimiento):
        """
        Nucleo de proyeccion mes a mes para VENTAS y COSTOS. La inflacion se
        aplica POR MES (independiente, NO acumulada):

            proyeccion[mes] = base[mes]
                              * (1 + inflacion_rubro)
                              * (1 + crecimiento)
                              * (1 + inflacion_del_mes_anterior)
        """
        base = SerieMensual.desde(base)
        inflaciones = self.inflacion.para_ventas()
        rubro = self.empresa.inflacion_rubro_efectiva()
        crecimiento = a_fraccion(crecimiento)

        return SerieMensual([
            base[mes] * (1 + rubro) * (1 + crecimiento) * (1 + inflaciones[mes])
            for mes in range(MESES_DEL_ANIO)
        ]).redondeada(2)

    def _costo_sobre_ventas(self, item):
        """
        El item sabe sobre que ventas va su %, y se las pide a ESTE proyector:
        si es uno simulado, las recibe ya ajustadas.
        """
        return item.base_ventas_proyectadas(self).porcentaje_de(item.porcentaje_costo)
