"""
Aspecto de la planilla exportada: los colores, letras y bordes de la planilla
original de Marcelo, escritos como datos para no depender de una plantilla.

Cada estilo es un dict que entiende `aplicar()`; se combinan con `{**A, **B}`.
"""

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

PESOS = '"$"\\ #,##0.00;\\-"$"\\ #,##0.00'
#: Los desvios desfavorables van en rojo.
PESOS_DESVIO = '"$"\\ #,##0.00;[Red]\\-"$"\\ #,##0.00'
PORCENTAJE = "0.00%"
ENTERO = "#,##0"
MES_Y_ANIO = "mmm-yy"

ROJO, VERDE, BLANCO, NEGRO = "FF0000", "008000", "FFFFFF", "000000"
GRIS, GRIS_CLARO, BEIGE = "BFBFBF", "D8D8D8", "DDD9C3"
CELESTE, CELESTE_CLARO, AMARILLO = "99CCFF", "B8CCE4", "FFFF00"

NORMAL = {}
NEGRITA = {"negrita": True}
DERECHA = {"negrita": True, "alinear": "right"}
TITULO = {"negrita": True, "tamanio": 18}
MES = {"formato": MES_Y_ANIO, "alinear": "right"}
MES_NEGRITA = {**MES, **NEGRITA}
IMPORTE = {"formato": PESOS}
IMPORTE_NEGRITA = {**IMPORTE, **NEGRITA}
FRACCION = {"formato": PORCENTAJE}
CARGA = {**IMPORTE, "fondo": BEIGE, "borde": "caja"}
NOMBRE = {**NEGRITA, "fondo": GRIS, "alinear": "center"}
CUENTA = {"tamanio": 11, "fondo": GRIS_CLARO, "borde": "caja", "alinear": "right"}
PARAMETRO = {**FRACCION, **NEGRITA, "fondo": GRIS, "borde": "caja"}
TOTAL_NOMBRE = {**NEGRITA, "fondo": CELESTE, "borde": "total"}
TOTAL = {**IMPORTE_NEGRITA, "borde": "total"}
CONTROL = {**FRACCION, **NEGRITA, "fondo": AMARILLO, "letra": ROJO}
NEGRO_PLENO = {**IMPORTE_NEGRITA, "fondo": NEGRO, "letra": BLANCO}
RESULTADO_NOMBRE = {**NEGRITA, "tamanio": 16, "fondo": CELESTE, "borde": "resultado",
                    "alinear": "center"}
RESULTADO = {**IMPORTE_NEGRITA, "borde": "resultado"}
NOTA = {"tamanio": 9, "letra": "7F7F7F"}

_FINA, _MEDIA, _DOBLE = Side(style="thin"), Side(style="medium"), Side(style="double")
_BORDES = {
    "caja": Border(left=_FINA, right=_FINA, top=_FINA, bottom=_FINA),
    "marco": Border(left=_MEDIA, right=_MEDIA, top=_MEDIA, bottom=_MEDIA),
    "total": Border(top=_MEDIA, bottom=_MEDIA),
    "resultado": Border(top=_FINA, bottom=_DOBLE),
}


def aplicar(celda, estilo):
    celda.font = Font(name="Arial", size=estilo.get("tamanio", 12),
                      bold=estilo.get("negrita", False), color=estilo.get("letra", NEGRO))
    if "fondo" in estilo:
        celda.fill = PatternFill("solid", fgColor=estilo["fondo"])
    if "borde" in estilo:
        celda.border = _BORDES[estilo["borde"]]
    if "alinear" in estilo or estilo.get("ajustar"):
        celda.alignment = Alignment(horizontal=estilo.get("alinear"), vertical="bottom",
                                    wrap_text=estilo.get("ajustar", False))
    if "formato" in estilo:
        celda.number_format = estilo["formato"]
