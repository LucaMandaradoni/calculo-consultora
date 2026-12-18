"""
Indicadores del tablero (KPIs) y punto de equilibrio.

Todo se calcula con los NUMEROS del mes (reales si estan cargados, si no los
proyectados), no con el markup cargado como parametro:

    margen bruto       = ventas - costos
    margen bruto %     = margen bruto / ventas
    ganancia neta      = margen bruto - gastos de estructura
    margen neto %      = ganancia neta / ventas
    punto de equilibrio = gastos de estructura / margen bruto %

Los costos son los variables (se mueven con la venta) y los gastos de
estructura son los fijos. El punto de equilibrio es la venta que hace falta
para que el margen bruto pague los gastos: con esa venta la ganancia neta da 0.
Si el margen bruto es cero o negativo, no hay venta que cubra los gastos y el
punto de equilibrio queda en None («no se alcanza»).

El modulo no depende de Qt: recibe listas de 12 meses y devuelve numeros.
"""

from helpers.calendario import MESES_DEL_ANIO


def _division(numerador, denominador):
    return numerador / denominador if denominador else None


def indicadores(ventas, costos, gastos):
    """
    KPIs de un periodo a partir de sus totales. Los porcentajes van como
    fraccion (0.25 = 25 %) y son None cuando no hay ventas.
    """
    bruto = ventas - costos
    neta = bruto - gastos
    margen_bruto = _division(bruto, ventas)
    if margen_bruto is not None and margen_bruto > 0:
        equilibrio = gastos / margen_bruto
    else:
        equilibrio = None
    return {
        "ventas": ventas,
        "costos": costos,
        "gastos": gastos,
        "bruto": bruto,
        "margen_bruto": margen_bruto,
        "neta": neta,
        "margen_neto": _division(neta, ventas),
        "equilibrio": equilibrio,
        # Ventas sobre punto de equilibrio: 1.10 = se vendio 10 % por encima.
        "cobertura": _division(ventas, equilibrio) if equilibrio else None,
    }


def indicadores_del_periodo(series, desde, hasta):
    """
    KPIs sumando los meses `desde`..`hasta` (indices 0..11, inclusive) de
    `series` = {'ventas', 'costos', 'gastos'} con 12 valores cada una.
    """
    meses = range(desde, hasta + 1)
    return indicadores(*(sum(series[clave][m] for m in meses)
                         for clave in ("ventas", "costos", "gastos")))


def indicadores_por_mes(series):
    """Lista de 12 dicts de KPIs, uno por mes."""
    return [indicadores_del_periodo(series, m, m) for m in range(MESES_DEL_ANIO)]


def indicadores_acumulados(series, desde=0, hasta=MESES_DEL_ANIO - 1):
    """
    KPIs acumulados mes a mes desde `desde`: el elemento i resume los meses
    `desde`..`desde + i`. El punto de equilibrio acumulado es gastos
    acumulados / margen bruto % acumulado, y se compara con las ventas
    acumuladas para ver si el periodo ya cubrio sus gastos.
    """
    return [indicadores_del_periodo(series, desde, m) for m in range(desde, hasta + 1)]
