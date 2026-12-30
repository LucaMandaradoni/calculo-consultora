"""
Modelo base de todas las tablas de 12 meses.

Las cuatro tablas de la app (carga, costos, proyeccion y presupuesto real)
comparten la misma forma: una fila por item, doce columnas de mes, un total y
una fila TOTAL al pie. Antes cada subclase heredaba de esta y volvia a escribir
`data()` entero, con lo cual la fila TOTAL estaba implementada cuatro veces.

Ahora la mecanica de Qt vive aca una sola vez y las subclases solo redefinen
tres puntos de extension:

    columnas_antes_de_los_meses()  -> columnas propias (Crec. %, Modo, ...)
    valores_de(item)               -> de donde sale la serie de 12 meses
    estilo_de(item)                -> como se pinta y se edita cada mes
"""

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from backend.serie_mensual import SerieMensual
from helpers.calendario import MESES_DEL_ANIO, MESES_NOMBRES, anio_de
from ui.helpers.celdas import fondo_apagado, fuente_negrita, pincel, texto_apagado
from ui.tablas import estilo_celda
from ui.tablas.columnas import (
    ColumnaMes, ColumnaNombre, ColumnaPorcentajeFacturacion,
    ColumnaPorcentajeSobreTotal, ColumnaPromedioMensual, ColumnaTotal,
)

TEXTO_ESTIMADO = ("Estimado: todavía no tiene dato real. Al cargarlo en «Presupuesto "
                  "Real» del año en curso, el plan se actualiza solo.")


class TablaMensualModel(QAbstractTableModel):

    #: Flags de la fila de totales (algunas tablas no la dejan ni seleccionar).
    FLAGS_FILA_TOTAL = Qt.ItemIsEnabled | Qt.ItemIsSelectable

    #: Color del texto de la fila TOTAL. None = el color de texto normal.
    #: Hoy las tablas de Proyeccion y de Costos lo dejan en None y el resto lo
    #: pinta con el color primario; se respeta esa diferencia tal cual estaba.
    COLOR_FILA_TOTAL = "primario"

    def __init__(self, get_items_fn, get_nombre_fn, get_valores_fn, set_valor_fn,
                 nombre_columna_0="Item", set_nombre_fn=None,
                 facturacion_fn=None, mostrar_promedio=False,
                 porcentaje_sobre_total=False, estilo="plano"):
        super().__init__()
        self.get_items = get_items_fn
        self.get_nombre = get_nombre_fn
        self.get_valores = get_valores_fn
        self.set_valor = set_valor_fn
        self.set_nombre = set_nombre_fn   # opcional: permite renombrar el item

        # Columnas opcionales del final:
        #  - facturacion_fn -> "% Fact.": cuanto pesa la fila sobre la facturacion
        #  - porcentaje_sobre_total -> "% Costo": cuanto pesa dentro de la tabla
        #  - mostrar_promedio -> "Prom./mes": total anual dividido en 12
        self.facturacion_fn = facturacion_fn
        self.porcentaje_sobre_total = porcentaje_sobre_total
        self.mostrar_promedio = mostrar_promedio
        self.nombre_columna_0 = nombre_columna_0

        #: `es_estimado(item, mes)`: meses de un plan que todavia no tienen dato
        #: real. Van en gris y con su explicacion. None = la tabla no los marca.
        self.es_estimado = None

        self._estilo = estilo_celda.estilo_mes(estilo)
        self.empresa = None
        self.items = []
        self._olvidar_lo_calculado()
        self._columnas = self._armar_columnas()

    # ------------------------------- columnas -------------------------------

    def _armar_columnas(self):
        columnas = [ColumnaNombre(self.nombre_columna_0)]
        columnas += self.columnas_antes_de_los_meses()
        columnas += [ColumnaMes(mes, MESES_NOMBRES[mes]) for mes in range(MESES_DEL_ANIO)]
        columnas += [ColumnaTotal()]
        columnas += self._columnas_opcionales()
        return columnas

    def columnas_antes_de_los_meses(self):
        """Punto de extension: columnas propias entre el nombre y los meses."""
        return []

    def _columnas_opcionales(self):
        opcionales = []
        if self.porcentaje_sobre_total:
            opcionales.append(ColumnaPorcentajeSobreTotal())
        elif self.facturacion_fn is not None:
            opcionales.append(ColumnaPorcentajeFacturacion())
        if self.mostrar_promedio:
            opcionales.append(ColumnaPromedioMensual())
        return opcionales

    def mes_de_columna(self, indice):
        """Mes (0..11) de la columna, o None si no es una columna de mes."""
        return getattr(self._columnas[indice], "mes", None)

    def indice_de(self, tipo_de_columna):
        """Posicion de una columna por su tipo (para asignarle un delegate)."""
        for indice, columna in enumerate(self._columnas):
            if isinstance(columna, tipo_de_columna):
                return indice
        return None

    # -------------------------- puntos de extension --------------------------

    def calcular_valores(self, item):
        """
        Serie de 12 meses que muestra la fila. Es el punto de extension: las
        subclases lo redefinen. El acceso va siempre por `valores_de()`, que
        memoiza el resultado.
        """
        return SerieMensual.desde(self.get_valores(item))

    def calcular_proyectados(self, item):
        """Serie proyectada de respaldo (la usa el estilo real-sobre-proyectado)."""
        return SerieMensual.cero()

    def estilo_de(self, item):
        """Estilo con que se pinta y se edita cada mes de esta fila."""
        return self._estilo

    def mes_editable(self, item):
        """Si las celdas de mes de esta fila se pueden cargar a mano."""
        return self.set_valor is not None and not self._es_plan()

    def _es_plan(self):
        """En un plan, los importes son del año en curso: se cargan alla."""
        return self.empresa is not None and self.empresa.es_plan

    def anio_de_los_datos(self):
        """Año que representan las columnas (define que meses son futuros)."""
        return anio_de(self.empresa)

    # --------------------------------- memoria ---------------------------------
    # Qt pide `data()` una vez por celda Y POR ROL, y ademas `resizeColumnsToContents`
    # recorre la tabla entera para medir los anchos. Sin memoria, cada una de esas
    # miles de consultas volvia a proyectar los 12 meses de la fila desde cero
    # (~6.400 proyecciones completas por vuelta a las pestañas). Los valores no
    # cambian entre refrescos, asi que se calculan una vez por fila y se guardan.

    def _olvidar_lo_calculado(self):
        self._valores = {}
        self._proyectados = {}
        self._totales = {}
        self._total_general = None
        self._facturacion = None

    def valores_de(self, item):
        serie = self._valores.get(item)
        if serie is None:
            serie = self._valores[item] = self.calcular_valores(item)
        return serie

    def proyectados_de(self, item):
        serie = self._proyectados.get(item)
        if serie is None:
            serie = self._proyectados[item] = self.calcular_proyectados(item)
        return serie

    # -------------------------------- totales --------------------------------

    def valor_visible(self, item, mes):
        """Valor que efectivamente se ve en la celda (puede ser el de respaldo)."""
        return self.estilo_de(item).valor_visible(self, item, mes)

    def total_de(self, item):
        total = self._totales.get(item)
        if total is None:
            total = self._totales[item] = sum(
                self.valor_visible(item, mes) for mes in range(MESES_DEL_ANIO))
        return total

    def total_general(self):
        if self._total_general is None:
            self._total_general = sum(self.total_de(item) for item in self.items)
        return self._total_general

    def facturacion_total(self):
        """
        Denominador de los porcentajes. Sale del controlador, que para calcularlo
        recorre TODAS las unidades: sin memoria se recalculaba una vez por celda.
        """
        if self._facturacion is None:
            if not self.facturacion_fn or self.empresa is None:
                self._facturacion = 0.0
            else:
                self._facturacion = self.facturacion_fn(self.empresa) or 0.0
        return self._facturacion

    # --------------------------------- datos ---------------------------------

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        self.items = self.get_items(empresa) if empresa else []
        self._olvidar_lo_calculado()
        self.endResetModel()

    def es_fila_total(self, row):
        return row == len(self.items)

    def rowCount(self, parent=QModelIndex()):
        return len(self.items) + 1

    def columnCount(self, parent=QModelIndex()):
        return len(self._columnas)

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole or orientation != Qt.Horizontal:
            return None
        return self._columnas[section].encabezado(self)

    def data(self, index, role):
        if not index.isValid():
            return None
        columna = self._columnas[index.column()]
        if self.es_fila_total(index.row()):
            return self._data_fila_total(columna, role)
        return self._data_fila_item(columna, self.items[index.row()], role)

    def _data_fila_total(self, columna, role):
        if role == Qt.DisplayRole:
            return columna.texto_total(self)
        if role == Qt.TextAlignmentRole:
            return columna.alineacion_total
        if role == Qt.FontRole:
            return fuente_negrita()
        if role == Qt.BackgroundRole:
            return fondo_apagado()
        if role == Qt.ForegroundRole and self.COLOR_FILA_TOTAL:
            return pincel(self.COLOR_FILA_TOTAL)
        return None

    def _data_fila_item(self, columna, item, role):
        if role == Qt.DisplayRole:
            return columna.texto(self, item)
        if role == Qt.ToolTipRole and isinstance(columna, ColumnaNombre):
            # La columna de nombres tiene un ancho máximo: si un nombre largo se
            # corta con «…», el tooltip lo muestra completo.
            return columna.texto(self, item)
        if role == Qt.EditRole:
            return columna.valor_edicion(self, item)
        if role == Qt.TextAlignmentRole:
            return columna.alineacion
        mes = getattr(columna, "mes", None)
        if (role in (Qt.ForegroundRole, Qt.ToolTipRole) and mes is not None
                and self._es_plan() and self.es_estimado is not None
                and self.es_estimado(item, mes)):
            return texto_apagado() if role == Qt.ForegroundRole else TEXTO_ESTIMADO
        return columna.estilo(self, item, role)

    def flags(self, index):
        if self.es_fila_total(index.row()):
            return self.FLAGS_FILA_TOTAL
        item = self.items[index.row()]
        columna = self._columnas[index.column()]
        flags = Qt.ItemIsEnabled
        if columna.es_seleccionable(self, item):
            flags |= Qt.ItemIsSelectable
        if columna.es_editable(self, item):
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.EditRole):
        if role != Qt.EditRole or self.empresa is None:
            return False
        if self.es_fila_total(index.row()):
            return False

        item = self.items[index.row()]
        columna = self._columnas[index.column()]
        # Sólo se escribe en celdas editables. Al tipear, `flags()` ya bloquea las
        # de sólo lectura, pero pegar (Ctrl+V) y borrar (Supr) llaman a setData
        # directo salteándose ese filtro: sin esta guarda, pegar sobre una tabla
        # de proyección (set_valor=None) reventaba con TypeError.
        if not columna.es_editable(self, item):
            return False
        if not columna.fijar(self, item, value):
            return False

        # Lo editado cambia la fila, los totales y los porcentajes: a recalcular.
        self._olvidar_lo_calculado()

        # Un cambio en una celda mueve el total de la fila y los porcentajes:
        # se repinta la fila entera y la de totales.
        self.dataChanged.emit(
            self.index(index.row(), 0),
            self.index(index.row(), self.columnCount() - 1),
        )
        fila_total = len(self.items)
        self.dataChanged.emit(
            self.index(fila_total, 0), self.index(fila_total, self.columnCount() - 1))
        return True

