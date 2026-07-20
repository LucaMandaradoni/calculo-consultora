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


def texto_aviso_datos_reales_detallado(faltantes, anio):
    """
    Mensaje del banner detallado por categoría.
    `faltantes` es {"ventas": [meses], "costos": [meses], "gastos": [meses]}.
    Devuelve "" si no falta nada.
    """
    etiquetas = (
        ("ventas", "ventas"),
        ("costos", "costos"),
        ("gastos", "gastos"),
        ("inflación", "inflación"),
    )
    partes = [
        f"{nombre} ({listar_meses(faltantes[clave])})"
        for clave, nombre in etiquetas
        if faltantes.get(clave)
    ]
    if not partes:
        return ""
    if len(partes) == 1:
        cuerpo = partes[0]
    else:
        cuerpo = ", ".join(partes[:-1]) + " y " + partes[-1]
    return f"⚠️  Faltan cargar los datos reales de {cuerpo}. ({anio})"
