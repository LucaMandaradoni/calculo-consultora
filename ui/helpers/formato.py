"""Helpers de presentación de montos."""


def formatear_monto(valor):
    """
    Formatea un monto como entero con separador de miles, truncando los decimales.
    Los cálculos se siguen haciendo con el valor completo (con coma): esto es solo
    presentación. Ej: 999.99 -> "999", 12345678.5 -> "12,345,678".
    """
    try:
        return f"{int(float(valor)):,}"
    except (ValueError, TypeError):
        return "0"
