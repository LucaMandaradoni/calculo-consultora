from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QColor, QBrush, QFont

from ui.tablas.mensual import TablaMensualModel
from ui.helpers.formato import formatear_monto
from ui.helpers.tema import tema


class TablaProyeccionModel(TablaMensualModel):

    COL_NOMBRE = 0
    COL_CRECIMIENTO = 1
    COL_MESES_DESDE = 2
    COL_TOTAL = 14
    COL_PORCENTAJE = 15

    def __init__(
        self,
        controller,
        get_items_fn,
        get_nombre_fn,
        crecimiento_fn,
        set_crecimiento_fn,
        proyeccion_fn,
        crecimiento_editable=True,
        nombre_columna_0="Item",
        facturacion_fn=None
    ):

        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=lambda _: [],
            set_valor_fn=None,
            nombre_columna_0=nombre_columna_0
        )

        self.controller = controller

        self.get_crecimiento = crecimiento_fn
        self.set_crecimiento = set_crecimiento_fn
        self.proyeccion_fn = proyeccion_fn
        self.crecimiento_editable = crecimiento_editable
        self.facturacion_fn = facturacion_fn

    def columnCount(self, parent=QModelIndex()):
        return 16 if self.facturacion_fn else 15

    def obtener_valores_proyectados(self, item):
        return self.proyeccion_fn(self.empresa, item)

    def _facturacion_total(self):
        if not self.facturacion_fn or self.empresa is None:
            return 0.0
        return self.facturacion_fn(self.empresa) or 0.0

    def headerData(self, section, orientation, role):

        if role != Qt.DisplayRole:
            return None

        if orientation == Qt.Horizontal:

            if section == self.COL_NOMBRE:
                return self.nombre_columna_0

            if section == self.COL_CRECIMIENTO:
                return "Crec. %"

            if section == self.COL_TOTAL:
                return "Total"

            if section == self.COL_PORCENTAJE:
                return "% Fact."

            meses = [
                "Ene","Feb","Mar","Abr","May","Jun",
                "Jul","Ago","Sep","Oct","Nov","Dic"
            ]

            return meses[section - self.COL_MESES_DESDE]

        return None

    def data(self, index, role):

        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        if self.es_fila_total(row):
            if role == Qt.DisplayRole:
                if col == self.COL_NOMBRE:
                    return "TOTAL"
                if col == self.COL_CRECIMIENTO:
                    return ""
                totales = [
                    self.obtener_valores_proyectados(it)
                    for it in self.items
                ]
                if col == self.COL_TOTAL:
                    return formatear_monto(sum(sum(v) for v in totales))
                if col == self.COL_PORCENTAJE:
                    anual = sum(sum(v) for v in totales)
                    fact = self._facturacion_total()
                    return f"{(anual / fact * 100) if fact else 0:.1f}%"
                mes = col - self.COL_MESES_DESDE
                return formatear_monto(sum(v[mes] if mes < len(v) else 0 for v in totales))
            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter
            if role == Qt.FontRole:
                font = QFont()
                font.setBold(True)
                return font
            if role == Qt.BackgroundRole:
                return QBrush(QColor(tema.c["superficie_alt"]))
            return None

        item = self.items[row]

        valores = self.obtener_valores_proyectados(item)

        if col == self.COL_NOMBRE:
            valor = self.get_nombre(item)

        elif col == self.COL_CRECIMIENTO:
            valor = self.get_crecimiento(item)

        elif col == self.COL_TOTAL:
            valor = sum(valores)

        elif col == self.COL_PORCENTAJE:
            fact = self._facturacion_total()
            valor = (sum(valores) / fact * 100) if fact else 0.0

        else:
            mes_idx = col - self.COL_MESES_DESDE
            valor = valores[mes_idx]

        # DISPLAY

        if role == Qt.DisplayRole:

            if col == self.COL_NOMBRE:
                return valor

            if col == self.COL_CRECIMIENTO:
                return f"{valor:.1f}%"

            if col == self.COL_PORCENTAJE:
                return f"{valor:.1f}%"

            return formatear_monto(valor)

        # ALIGN

        if role == Qt.TextAlignmentRole:

            if col > 0:
                return Qt.AlignRight | Qt.AlignVCenter

        return None

    def flags(self, index):

        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled

        if index.column() == self.COL_CRECIMIENTO and self.crecimiento_editable:

            return (
                Qt.ItemIsEnabled |
                Qt.ItemIsSelectable |
                Qt.ItemIsEditable
            )

        return Qt.ItemIsEnabled | Qt.ItemIsSelectable

    def setData(self, index, value, role):

        if role != Qt.EditRole:
            return False

        if index.column() != self.COL_CRECIMIENTO:
            return False

        try:

            crecimiento = float(value)

            item = self.items[index.row()]

            ok = self.set_crecimiento(
                self.empresa,
                item,
                crecimiento
            )

            if ok:

                self.dataChanged.emit(
                    self.index(index.row(), 0),
                    self.index(index.row(), self.COL_TOTAL)
                )

                return True

        except ValueError:
            return False

        return False


class TablaGastosProyeccionModel(TablaMensualModel):
    """
    Gastos proyectados por cuenta contable. Solo lectura: los valores se
    calculan inflando el gasto de noviembre con la inflacion acumulada.
    Reutiliza el layout de TablaMensualModel (Nombre + 12 meses + Total + fila TOTAL).
    """

    def __init__(
        self,
        controller,
        get_items_fn,
        get_nombre_fn,
        proyeccion_fn,
        nombre_columna_0="Cuenta Contable",
        facturacion_fn=None
    ):
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=self._valores_proyectados,
            set_valor_fn=None,
            nombre_columna_0=nombre_columna_0,
            facturacion_fn=facturacion_fn
        )
        self.controller = controller
        self.proyeccion_fn = proyeccion_fn

    def _valores_proyectados(self, item):
        if self.empresa is None:
            return [0.0] * 12
        return self.proyeccion_fn(self.empresa, item)

    def flags(self, index):
        # Tabla de solo lectura
        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable