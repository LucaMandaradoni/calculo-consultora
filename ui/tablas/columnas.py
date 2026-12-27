"""
Las columnas de una tabla mensual, como objetos.

Antes cada modelo reimplementaba `data()`, `headerData()`, `flags()` y
`setData()` enteros, con cadenas de `if col == ...` y numeros magicos distintos
en cada uno (los meses arrancaban en la columna 1, 2 o 3 segun la tabla). La
logica de la fila TOTAL, por ejemplo, estaba copiada en cuatro archivos.

Aca cada columna sabe responder por si misma: que titulo lleva, que texto
muestra en una fila normal, que muestra en la fila TOTAL, si se puede editar y
como se guarda lo editado. El modelo pasa a ser una lista de columnas, y las
tablas se diferencian solo en QUE columnas arman y en QUE serie leen.
"""

from PySide6.QtCore import Qt

from ui.helpers.celdas import DERECHA, IZQUIERDA, fondo_apagado, texto_apagado
from ui.helpers.formato import formatear_monto, formatear_porcentaje, porcentaje_sobre


class Columna:
    """
    Contrato de una columna. `tabla` es el modelo, que provee el contexto
    (la empresa, los items y la serie de valores de cada uno).
    """

    titulo = ""
    alineacion = DERECHA
    #: La fila TOTAL alinea siempre a la derecha, incluso en la columna de nombre.
    alineacion_total = DERECHA

    def encabezado(self, tabla):
        return self.titulo

    # ---- fila normal ----

    def texto(self, tabla, item):
        raise NotImplementedError

    def valor_edicion(self, tabla, item):
        return None

    def estilo(self, tabla, item, role):
        """Color, fondo o fuente propios de la celda. None = el que venga por defecto."""
        return None

    def es_editable(self, tabla, item):
        return False

    def es_seleccionable(self, tabla, item):
        return True

    def fijar(self, tabla, item, valor):
        """Guarda lo editado. Devuelve True si el cambio se aplico."""
        return False

    # ---- fila TOTAL ----

    def texto_total(self, tabla):
        return ""


class ColumnaNombre(Columna):
    """Primera columna: el nombre del item, opcionalmente renombrable."""

    alineacion = IZQUIERDA

    def __init__(self, titulo):
        self.titulo = titulo

    def texto(self, tabla, item):
        return str(tabla.get_nombre(item))

    def valor_edicion(self, tabla, item):
        return tabla.get_nombre(item) if tabla.set_nombre else None

    def es_editable(self, tabla, item):
        return bool(tabla.set_nombre)

    def fijar(self, tabla, item, valor):
        nombre = str(valor).strip()
        if not nombre:
            return False
        tabla.set_nombre(tabla.empresa, item, nombre)
        return True

    def texto_total(self, tabla):
        return "TOTAL"


class ColumnaMes(Columna):
    """
    Uno de los doce meses. El valor no lo decide la columna sino el modelo
    (`valores_de`) y el estilo (`estilo_de`), que es lo que cambia entre la
    tabla de carga, la de proyeccion y la de presupuesto real.
    """

    def __init__(self, mes, nombre_mes):
        self.mes = mes
        self.titulo = nombre_mes

    def _estilo(self, tabla, item):
        return tabla.estilo_de(item)

    def texto(self, tabla, item):
        return self._estilo(tabla, item).texto(tabla, item, self.mes)

    def valor_edicion(self, tabla, item):
        return self._estilo(tabla, item).valor_edicion(tabla, item, self.mes)

    def estilo(self, tabla, item, role):
        return self._estilo(tabla, item).decoracion(tabla, item, self.mes, role)

    def es_editable(self, tabla, item):
        return tabla.mes_editable(item)

    def fijar(self, tabla, item, valor):
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            return False
        return bool(tabla.set_valor(tabla.empresa, item, self.mes, numero))

    def texto_total(self, tabla):
        return formatear_monto(sum(tabla.valor_visible(item, self.mes)
                                   for item in tabla.items))


class ColumnaTotal(Columna):
    """Total anual de la fila."""

    titulo = "Total"

    def texto(self, tabla, item):
        return formatear_monto(tabla.total_de(item))

    def texto_total(self, tabla):
        return formatear_monto(tabla.total_general())


class ColumnaPorcentajeFacturacion(Columna):
    """Cuanto pesa la fila sobre la facturacion anual."""

    titulo = "% Fact."

    def texto(self, tabla, item):
        return porcentaje_sobre(tabla.total_de(item), tabla.facturacion_total())

    def texto_total(self, tabla):
        return porcentaje_sobre(tabla.total_general(), tabla.facturacion_total())


class ColumnaPorcentajeSobreTotal(Columna):
    """Cuanto pesa la fila dentro del total de la propia tabla."""

    titulo = "% Costo"

    def texto(self, tabla, item):
        return porcentaje_sobre(tabla.total_de(item), tabla.total_general())

    def texto_total(self, tabla):
        return formatear_porcentaje(100.0 if tabla.total_general() else 0.0)


class ColumnaPromedioMensual(Columna):
    """Total anual dividido en doce: cuanto sale por mes en promedio."""

    titulo = "Prom./mes"

    def texto(self, tabla, item):
        return formatear_monto(tabla.total_de(item) / 12)

    def texto_total(self, tabla):
        return formatear_monto(tabla.total_general() / 12)


class ColumnaCrecimiento(Columna):
    """Crecimiento % que se le aplica a la fila al proyectar."""

    titulo = "Crec. %"

    #: Una venta puede caer hasta desaparecer (-100 %), no quedar en negativo.
    MINIMO = -100.0

    def texto(self, tabla, item):
        return formatear_porcentaje(tabla.get_crecimiento(item))

    def valor_edicion(self, tabla, item):
        # float siempre: con el 0 entero de una unidad nueva, Qt abre un editor
        # que no acepta decimales.
        return float(tabla.get_crecimiento(item) or 0)

    def es_editable(self, tabla, item):
        return tabla.crecimiento_editable

    def fijar(self, tabla, item, valor):
        try:
            crecimiento = float(valor)
        except (TypeError, ValueError):
            return False
        if crecimiento < self.MINIMO:
            return False
        return bool(tabla.set_crecimiento(tabla.empresa, item, crecimiento))


class ColumnaModoCosto(Columna):
    """Selector «Mes a mes» / «% sobre ventas»."""

    titulo = "Modo"
    alineacion = IZQUIERDA

    ETIQUETAS = {"porcentaje": "% sobre ventas", "manual": "Mes a mes"}

    @classmethod
    def modo_de(cls, texto):
        """Clave del modo que nombra `texto` (clave o etiqueta), o None."""
        texto = str(texto).strip().lower()
        return next((clave for clave, etiqueta in cls.ETIQUETAS.items()
                     if texto in (clave, etiqueta.lower())), None)

    def texto(self, tabla, item):
        return self.ETIQUETAS.get(tabla.get_modo(item), self.ETIQUETAS["manual"])

    def valor_edicion(self, tabla, item):
        return tabla.get_modo(item)

    def es_editable(self, tabla, item):
        # Sólo editable si la tabla sabe guardar el cambio; si no (p. ej. la tabla
        # de costos proyectados, de sólo lectura) el modo se muestra como texto.
        return tabla.set_modo_fn is not None

    def fijar(self, tabla, item, valor):
        # Acepta la clave («manual») o la etiqueta que se ve («Mes a mes»): al
        # pegar desde Excel llega la etiqueta. Cualquier otro texto se ignora.
        modo = self.modo_de(valor)
        if modo is None:
            return False
        if tabla.set_modo_fn:
            tabla.set_modo_fn(tabla.empresa, item, modo)
        return True


class ColumnaPorcentajeCosto(Columna):
    """Porcentaje aplicado cuando el modo es «% sobre ventas»."""

    titulo = "% Costo"

    def _es_porcentual(self, tabla, item):
        return tabla.get_modo(item) == "porcentaje"

    def texto(self, tabla, item):
        if not self._es_porcentual(tabla, item):
            return "—"
        return formatear_porcentaje(tabla.get_porcentaje(item), decimales=2)

    def valor_edicion(self, tabla, item):
        return tabla.get_porcentaje(item)

    def estilo(self, tabla, item, role):
        # Sin modo porcentual el valor no aplica: se muestra apagado.
        if self._es_porcentual(tabla, item):
            return None
        if role == Qt.BackgroundRole:
            return fondo_apagado()
        if role == Qt.ForegroundRole:
            return texto_apagado()
        return None

    def es_editable(self, tabla, item):
        return self._es_porcentual(tabla, item) and tabla.set_porcentaje_fn is not None

    def es_seleccionable(self, tabla, item):
        # Sin modo porcentual la celda no aplica: ni se edita ni se selecciona.
        return self._es_porcentual(tabla, item)

    def fijar(self, tabla, item, valor):
        try:
            porcentaje = float(valor)
        except (TypeError, ValueError):
            return False
        if tabla.set_porcentaje_fn:
            tabla.set_porcentaje_fn(tabla.empresa, item, porcentaje)
        return True
