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


def indicadores_de_meses(series, meses):
    """KPIs sumando solo los meses `meses` (índices 0..11, no hace falta que sean seguidos)."""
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


# ---------------------------------------------------------------- en simple
#
# Lo mismo, dicho como lo dice el dueño de una pyme: «de cada $100 que vendo,
# cuánto me queda», «adónde se va la plata» y «cuánto tengo que vender por día».

# Días que se vende por mes: lunes a viernes, lunes a sábado, todos los días.
OPCIONES_DIAS_VENTA = (20, 26, 30)
DIAS_VENTA_POR_DEFECTO = 26


def de_cada_100(parte, ventas):
    """Cuántos pesos de cada $100 vendidos son `parte`. None si no hay ventas."""
    return parte / ventas * 100 if ventas else None


def cascada(p):
    """
    Adónde se va la plata de las ventas, en el orden en que se descuenta:
    ventas − costos = margen bruto (contribución) − gastos = te queda.
    Devuelve [(clave, valor, tipo)] con tipo "total" (ventas), "resta" o
    "subtotal"; las restas van con su signo negativo.
    """
    return [
        ("ventas", p["ventas"], "total"),
        ("costos", -p["costos"], "resta"),
        ("bruto", p["bruto"], "subtotal"),
        ("gastos", -p["gastos"], "resta"),
        ("neta", p["neta"], "subtotal"),
    ]


def equilibrio_en_el_dia_a_dia(p, meses, dias_por_mes, venta_promedio):
    """
    El punto de equilibrio de un período de `meses` meses llevado a un mes
    promedio, a un día de venta y a cantidad de ventas:

        por mes      = punto de equilibrio del período / meses
        por día      = por mes / días que se vende por mes
        ventas (mes) = por mes / venta promedio      (si se cargó la venta promedio)
        ventas (día) = ventas (mes) / días

    También devuelve lo que hoy se vende por día, para compararlo. Las
    cantidades de ventas quedan con decimales: la pantalla redondea hacia
    arriba (254 ventas, no 253,3, porque con 253 no se llega).
    Devuelve None si el período no tiene punto de equilibrio.
    """
    if p["equilibrio"] is None or meses <= 0 or dias_por_mes <= 0:
        return None
    por_mes = p["equilibrio"] / meses
    ventas_mes = por_mes / venta_promedio if venta_promedio and venta_promedio > 0 else None
    return {
        "por_mes": por_mes,
        "por_dia": por_mes / dias_por_mes,
        "ventas_mes": ventas_mes,
        "ventas_dia": ventas_mes / dias_por_mes if ventas_mes is not None else None,
        "actual_por_dia": p["ventas"] / meses / dias_por_mes,
        "gastos_por_mes": p["gastos"] / meses,
    }
