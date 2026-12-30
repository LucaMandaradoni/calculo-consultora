"""
Que tiene de propio el año siguiente respecto del año en curso.

El año siguiente se rearma cada vez desde el año en curso (ver
`backend/anio_siguiente.py`), asi que no se guarda entero: se guarda solo lo que
el usuario cambio o cargo en el. Lo que no toco sigue al año en curso.

No hay una lista de campos para mantener: se comparan los dos dicts, y un dato
nuevo de `Empresa` o de un item queda cubierto solo. Lo que se enumera es lo
contrario: lo que sale del año en curso y no es propio del siguiente.
"""

from copy import deepcopy

#: Son de la empresa o del año en curso.
AJENOS_DE_LA_EMPRESA = {
    "id", "nombre", "anio_base", "historial", "escenarios", "anio_siguiente",
}

#: Idem, dentro de cada unidad, componente o cuenta: los importes del año en curso.
AJENOS_DE_LOS_ITEMS = {"id", "ventas_pasadas", "gastos_mensuales", "costos"}

#: Se comparan item por item. El resto de las claves se guarda entera si cambio.
COLECCIONES = ("unidades_de_negocio", "componentes_costo", "cuentas_contables")

AGREGADOS = "items_agregados"
ELIMINADOS = "items_eliminados"


def calcular(base, propio):
    """Lo que `propio` tiene distinto de `base` (dos `Empresa.to_dict()`)."""
    cambios = _distintos(base, propio, AJENOS_DE_LA_EMPRESA | set(COLECCIONES))
    agregados, eliminados = {}, {}
    for coleccion in COLECCIONES:
        originales = {item["id"]: item for item in base[coleccion]}
        quedan = {item["id"] for item in propio[coleccion]}
        # Un item que solo existe en el año siguiente se guarda completo.
        nuevos = [deepcopy(i) for i in propio[coleccion] if i["id"] not in originales]
        if nuevos:
            agregados[coleccion] = nuevos
        if set(originales) - quedan:
            eliminados[coleccion] = sorted(set(originales) - quedan)
        por_item = {
            str(item["id"]): _distintos(originales[item["id"]], item, AJENOS_DE_LOS_ITEMS)
            for item in propio[coleccion] if item["id"] in originales}
        por_item = {clave: valor for clave, valor in por_item.items() if valor}
        if por_item:
            cambios[coleccion] = por_item       # el JSON no tiene claves int
    if agregados:
        cambios[AGREGADOS] = agregados
    if eliminados:
        cambios[ELIMINADOS] = eliminados
    return cambios


def aplicar(datos, cambios):
    """Copia de `datos` con los cambios encima. Ignora los de items que ya no estan."""
    datos, cambios = deepcopy(datos), deepcopy(cambios or {})
    agregados = cambios.pop(AGREGADOS, {})
    eliminados = cambios.pop(ELIMINADOS, {})
    for coleccion in COLECCIONES:
        por_item = cambios.pop(coleccion, {})
        items = [i for i in datos[coleccion] if i["id"] not in eliminados.get(coleccion, ())]
        for item in items:
            item.update(por_item.get(str(item["id"]), {}))
        datos[coleccion] = items + agregados.get(coleccion, [])
    datos.update(cambios)
    return datos


def _distintos(base, propio, ajenos):
    return {clave: deepcopy(valor) for clave, valor in propio.items()
            if clave not in ajenos and valor != base.get(clave)}
