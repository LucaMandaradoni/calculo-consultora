"""Helpers para los avisos de carga de datos reales."""

MESES_NOMBRES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def listar_meses(indices):
    """Devuelve 'enero, febrero y marzo' a partir de una lista de índices 0..11."""
    nombres = [MESES_NOMBRES[i] for i in indices if 0 <= i < 12]
    if not nombres:
        return ""
    if len(nombres) == 1:
        return nombres[0]
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def textos_del_plan(anio, meses_estimados):
    """(línea corta, detalle) del cartel del plan de `anio` + 1."""
    if len(meses_estimados) == 12:
        base = f"Por ahora todo {anio} está estimado, porque no tiene datos reales."
    elif meses_estimados:
        base = f"Usa lo real de {anio}; en {listar_meses(meses_estimados)} completa con lo estimado."
    else:
        base = f"Usa los datos reales de {anio}, que ya están completos."
    corto = f"📅  Plan {anio + 1} (borrador). {base}"
    detalle = (
        f"{corto}\n"
        f"•  Lo que cambies acá (inflación, crecimiento, metas, % de costos) es sólo de "
        f"{anio + 1}: {anio} no se modifica.\n"
        f"•  Lo que no cambies sigue igual que en {anio}. Los escenarios son los mismos "
        "para los dos años.\n"
        f"•  Lo estimado se ve en gris en «Datos {anio}». Cuando cargues el dato real en "
        f"«Presupuesto Real» de {anio}, el plan se actualiza solo.\n"
        f"•  Al cerrar {anio}, lo que armaste acá pasa a ser {anio + 1}.")
    return corto, detalle


def texto_aviso_datos_reales(meses_pendientes, anio):
    """
    Construye el mensaje del banner de recordatorio.
    Devuelve "" si no hay meses pendientes.
    """
    if not meses_pendientes:
        return ""
    meses = listar_meses(meses_pendientes)
    if len(meses_pendientes) == 1:
        cabecera = f"⚠️  Falta cargar los datos reales de {meses} ({anio})."
    else:
        cabecera = f"⚠️  Faltan cargar los datos reales de {len(meses_pendientes)} meses: {meses} ({anio})."
    detalle = "  Completá las ventas, los costos y los gastos reales de esos meses ya finalizados."
    return cabecera + detalle


def _unir(partes):
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def _texto_faltante(nombre, meses, grupos):
    """«ventas (enero)» o, si falta solo una parte, «ventas de Local 2 (enero)»."""
    if not grupos:
        return f"{nombre} ({listar_meses(meses)})"
    return "; ".join(
        f"{nombre}{' de ' + _unir(items) if items else ''} ({listar_meses(faltan)})"
        for items, faltan in grupos)


def texto_aviso_datos_reales_detallado(faltantes, anio, detalle=None):
    """
    Mensaje del banner detallado por categoría.
    `faltantes` es {"ventas": [meses], "costos": [meses], "gastos": [meses]}.
    `detalle` (opcional) nombra a qué unidades o cuentas les falta el dato:
    {"ventas": [([nombres], [meses]), ...]}; sin nombres = a todas.
    Devuelve "" si no falta nada.
    """
    etiquetas = (
        ("ventas", "ventas"),
        ("costos", "costos"),
        ("gastos", "gastos"),
        ("inflación", "inflación"),
    )
    partes = [
        _texto_faltante(nombre, faltantes[clave], (detalle or {}).get(clave))
        for clave, nombre in etiquetas
        if faltantes.get(clave)
    ]
    if not partes:
        return ""
    cuerpo = "; ".join(partes) if detalle else _unir(partes)
    return f"⚠️  Faltan cargar los datos reales de {cuerpo}. ({anio})"


def texto_aviso_datos_reales_corto(faltantes, anio):
    """
    Versión de una línea del aviso detallado, para que no ocupe 2-3 renglones:
    «Faltan datos reales de 2026: ventas (8 meses), costos (8) y gastos (9)».
    """
    etiquetas = ("ventas", "costos", "gastos", "inflación")
    partes = []
    for clave in etiquetas:
        meses = faltantes.get(clave) or []
        if not meses:
            continue
        cantidad = f"{len(meses)} mes" if len(meses) == 1 else f"{len(meses)} meses"
        partes.append(f"{clave} ({cantidad if not partes else len(meses)})")
    if not partes:
        return ""
    cuerpo = partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]
    return f"⚠️  Faltan datos reales de {anio}: {cuerpo}"
