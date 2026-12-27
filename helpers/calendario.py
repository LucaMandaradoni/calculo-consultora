"""
Calendario de la aplicacion: unico lugar donde se lee el reloj del sistema.

Antes cada modulo hacia `datetime.date.today().year` por su cuenta (22 veces en
9 archivos) y varios definian su propio `_anio_actual()` / `_anio_pasado()`.
Centralizarlo ademas deja el tiempo inyectable: para probar un año distinto
alcanza con parchear `hoy()`.
"""

import datetime

MESES_DEL_ANIO = 12

MESES_NOMBRES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]

# Indices (0..11) de meses con significado propio en el dominio.
MES_NOVIEMBRE = 10
MES_DICIEMBRE = 11


def hoy():
    """Fecha actual. Unico punto de acceso al reloj del sistema."""
    return datetime.date.today()


def anio_actual():
    return hoy().year


def anio_pasado():
    return anio_actual() - 1


def anio_de(empresa):
    """
    Año en el que trabaja la empresa (el de sus datos reales). Es el que va en los
    titulos: si cerro 2026 en diciembre, ya esta en 2027 aunque el reloj diga 2026.
    """
    return empresa.anio_base if empresa is not None else anio_actual()


def anio_anterior_de(empresa):
    """Año de los datos «del año pasado» de la empresa."""
    return anio_de(empresa) - 1


def nombre_mes(indice):
    """Nombre corto del mes 0..11 ('ene', 'feb', ...)."""
    return MESES_NOMBRES[indice]


def etiqueta_mes(indice):
    """Nombre del mes en mayusculas, para encabezados y tarjetas ('ENE')."""
    return MESES_NOMBRES[indice].upper()


def meses_transcurridos(anio):
    """
    Cantidad de meses del `anio` que ya terminaron o estan en curso, respecto de
    hoy: un año pasado devuelve 12, uno futuro 0, y el año en curso el mes actual.

    Es la regla que usaban por separado `TablaCostosModel._mes_limite`,
    `TablaInputRealModel._mes_limite` y `EmpresaController.meses_finalizados`.
    """
    referencia = hoy()
    if anio < referencia.year:
        return MESES_DEL_ANIO
    if anio == referencia.year:
        return referencia.month
    return 0


def indices_meses_finalizados(anio):
    """Indices (0..11) de los meses del `anio` que ya terminaron por completo."""
    if anio < hoy().year:
        return list(range(MESES_DEL_ANIO))
    if anio == hoy().year:
        return list(range(hoy().month - 1))
    return []
