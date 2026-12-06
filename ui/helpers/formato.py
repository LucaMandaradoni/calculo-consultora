"""Helpers de presentación y parseo de montos."""


def formatear_porcentaje(valor, decimales=1):
    """
    Formatea un porcentaje con su signo de %. Reemplaza los ~18 `f"{x:.1f}%"`
    sueltos que había repartidos por los modelos de tabla y los paneles.
    """
    try:
        return _a_formato_ar(f"{float(valor):,.{decimales}f}") + "%"
    except (ValueError, TypeError):
        return "0,0%"


def porcentaje_sobre(parte, total, decimales=1):
    """Porcentaje de `parte` sobre `total`, tolerando el total en cero."""
    proporcion = (parte / total * 100) if total else 0.0
    return formatear_porcentaje(proporcion, decimales)


def formatear_precio(valor):
    """
    Precio unitario CON centavos. A diferencia de `formatear_monto`, que trunca
    los decimales porque maneja totales grandes, aca los centavos son parte del
    dato (el precio de enero contra el de diciembre de un insumo).
    """
    try:
        return "$" + _a_formato_ar(f"{float(valor):,.2f}")
    except (ValueError, TypeError):
        return "$0,00"


def formatear_monto(valor):
    """
    Formatea un monto como entero con punto de miles (formato argentino),
    truncando los decimales. Los cálculos se siguen haciendo con el valor
    completo: esto es solo presentación. Ej: 999.99 -> "999",
    12345678.5 -> "12.345.678".
    """
    try:
        return _a_formato_ar(f"{int(float(valor)):,}")
    except (ValueError, TypeError):
        return "0"


def _a_formato_ar(texto_en_us):
    """'12,345.67' (formato de Python) -> '12.345,67' (formato argentino)."""
    return texto_en_us.replace(",", "\0").replace(".", ",").replace("\0", ".")


def parsear_numero(texto):
    """
    Convierte texto a float aceptando tanto el formato es-AR de Excel del cliente
    ('$  88.480.169,48' -> 88480169.48) como el propio de la app (en-US, coma de
    miles: '12,345,678' -> 12345678). Devuelve None si no se puede interpretar.

    Reglas:
      - Se quitan símbolos de moneda, espacios y paréntesis (negativos contables).
      - Si hay coma y punto: el separador MÁS a la derecha es el decimal.
      - Si hay uno solo: es decimal si tiene 1 o 2 dígitos detrás; si agrupa de a 3
        (o aparece varias veces) se toma como separador de miles.
    """
    if texto is None:
        return None
    s = str(texto).strip()
    if not s:
        return None

    s = s.replace("$", "").replace("%", "").replace(" ", "").replace("\u00a0", "").strip()
    negativo = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    s = s.strip("()").lstrip("+-")
    if not s:
        return None

    tiene_coma, tiene_punto = "," in s, "." in s

    if tiene_coma and tiene_punto:
        if s.rfind(",") > s.rfind("."):        # coma decimal (es-AR)
            s = s.replace(".", "").replace(",", ".")
        else:                                   # punto decimal (en-US)
            s = s.replace(",", "")
    elif tiene_coma:
        decimales = len(s) - s.rfind(",") - 1
        if s.count(",") == 1 and decimales in (1, 2):
            s = s.replace(",", ".")             # coma decimal
        else:
            s = s.replace(",", "")              # coma de miles
    elif tiene_punto:
        decimales = len(s) - s.rfind(".") - 1
        if not (s.count(".") == 1 and decimales in (1, 2)):
            s = s.replace(".", "")              # punto de miles

    try:
        valor = float(s)
    except ValueError:
        return None
    return -valor if negativo else valor
