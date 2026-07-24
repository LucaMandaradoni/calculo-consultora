"""
`CategoriaEconomica`: ventas, costos y gastos como objetos y no como strings.

El controlador decidia con cadenas de `if categoria == "ventas" / "costos" /
"gastos"` repartidas en `_items_y_funciones()` y `serie_pasada_total()`, y ese
mismo `if` reaparecia implicito en cada tab (que sabia a mano que las ventas
salen de `empresa.unidades`, los costos de `items_costo()` y los gastos de
`cuentas_contables`).

Cada categoria sabe tres cosas: sobre que items trabaja, como se lee su dato del
año pasado y el del año en curso, y como se proyecta. Con eso, todas las series
(pasada, proyectada, real y overlay) se calculan con un unico algoritmo.
"""


class CategoriaEconomica:
    """Contrato comun. Las subclases solo cambian de donde sacan los numeros."""

    nombre = ""
    etiqueta = ""

    def items(self, empresa):
        """Filas que componen la categoria."""
        raise NotImplementedError

    def serie_pasada(self, item):
        """Valor del año pasado (la base sobre la que se proyecta)."""
        raise NotImplementedError

    def serie_real(self, item):
        """Valor real cargado del año en curso."""
        raise NotImplementedError

    def proyectar(self, empresa, item, escenario=None):
        """Valor proyectado del año en curso."""
        raise NotImplementedError

    def __repr__(self):
        return f"Categoria({self.nombre})"


class Ventas(CategoriaEconomica):
    nombre = "ventas"
    etiqueta = "Ventas"

    def items(self, empresa):
        return empresa.unidades

    def serie_pasada(self, unidad):
        return unidad.ventas_pasadas

    def serie_real(self, unidad):
        return unidad.ventas_reales

    def proyectar(self, empresa, unidad, escenario=None):
        return empresa.proyectar_ventas(unidad, escenario)


class Costos(CategoriaEconomica):
    nombre = "costos"
    etiqueta = "Costos"

    def items(self, empresa):
        # La tabla de costos mezcla unidades de negocio y componentes de costo.
        return empresa.items_costo()

    def serie_pasada(self, item):
        return item.obtener_costos()

    def serie_real(self, item):
        # Respeta el modo del costo real (mes a mes o % de las ventas reales).
        return item.obtener_costos_reales()

    def proyectar(self, empresa, item, escenario=None):
        return empresa.proyectar_costos(item, escenario)


class Gastos(CategoriaEconomica):
    nombre = "gastos"
    etiqueta = "Gastos de estructura"

    def items(self, empresa):
        return empresa.cuentas_contables

    def serie_pasada(self, cuenta):
        return cuenta.gastos_mes_a_mes

    def serie_real(self, cuenta):
        return cuenta.gastos_reales

    def proyectar(self, empresa, cuenta, escenario=None):
        return empresa.proyectar_gastos(cuenta, escenario)


VENTAS = Ventas()
COSTOS = Costos()
GASTOS = Gastos()

TODAS = (VENTAS, COSTOS, GASTOS)

_POR_NOMBRE = {categoria.nombre: categoria for categoria in TODAS}


def categoria_economica(categoria):
    """
    Acepta el objeto categoria o su nombre ("ventas" | "costos" | "gastos"),
    para que el codigo que todavia pasa strings siga funcionando.
    """
    if isinstance(categoria, CategoriaEconomica):
        return categoria
    return _POR_NOMBRE[categoria]
