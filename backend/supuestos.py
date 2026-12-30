"""
Supuestos: en que se aparta un plan de la empresa de la que sale.

El plan del año siguiente se rearma cada vez desde el año en curso, asi que no se
guarda entero: se guarda solo lo que el usuario cambio en el (una inflacion, un
crecimiento, el margen...). Lo que no toco sigue a la empresa.

No hay una lista de «campos del plan» para mantener: se comparan los dos dicts, y
un parametro nuevo de `Empresa` o de un item queda cubierto solo. Lo que se
enumera es lo contrario, los DATOS que salen del año en curso y no son supuestos.
"""

from copy import deepcopy

#: Salen del año en curso (o se comparten con el): nunca son un supuesto del plan.
DATOS_DE_LA_EMPRESA = {
    "id", "nombre", "anio_base", "historial", "escenarios", "plan_siguiente",
    "inflaciones_mensuales_reales", "inflacion_dic_anterior_real",
}

#: Idem, dentro de cada unidad, componente o cuenta.
DATOS_DE_LOS_ITEMS = {
    "id", "ventas_pasadas", "ventas_reales", "gastos_mensuales", "gastos_reales",
    "costos", "costos_reales", "modo_costos_reales", "porcentaje_costos_reales",
}

#: Se comparan item por item: las filas son las de la empresa y el plan solo les
#: cambia parametros. El resto de las claves se guarda entera si cambio.
COLECCIONES = ("unidades_de_negocio", "componentes_costo", "cuentas_contables")


def diferencias(base, plan):
    """Lo que `plan` tiene distinto de `base` (dos `Empresa.to_dict()`)."""
    supuestos = _distintos(base, plan, DATOS_DE_LA_EMPRESA | set(COLECCIONES))
    for coleccion in COLECCIONES:
        originales = {item["id"]: item for item in base[coleccion]}
        cambios = {}
        for item in plan[coleccion]:
            if item["id"] not in originales:
                continue
            propios = _distintos(originales[item["id"]], item, DATOS_DE_LOS_ITEMS)
            if propios:
                cambios[str(item["id"])] = propios      # el JSON no tiene claves int
        if cambios:
            supuestos[coleccion] = cambios
    return supuestos


def aplicar(datos, supuestos):
    """Copia de `datos` con los supuestos encima. Ignora los de items eliminados."""
    datos = deepcopy(datos)
    for clave, valor in deepcopy(supuestos or {}).items():
        if clave not in COLECCIONES:
            datos[clave] = valor
            continue
        for item in datos[clave]:
            item.update(valor.get(str(item["id"]), {}))
    return datos


def _distintos(base, plan, ignorar):
    return {clave: deepcopy(valor) for clave, valor in plan.items()
            if clave not in ignorar and valor != base.get(clave)}
