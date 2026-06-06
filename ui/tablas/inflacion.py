from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush
from ui.helpers.estilos import *

from PySide6.QtCore import Qt, QAbstractTableModel


class TablaElementosRubroModel(QAbstractTableModel):

    COLUMNAS = [
        "Elemento",
        "Incidencia %",
        "Costo Enero",
        "Costo Diciembre",
        "Resultado %"
    ]

    COL_NOMBRE = 0
    COL_INCIDENCIA = 1
    COL_COSTO_ENE = 2
    COL_COSTO_DIC = 3
    COL_RESULTADO = 4

    CAMPOS_BACKEND = {
        COL_INCIDENCIA: "incidencia",
        COL_COSTO_ENE: "precio_enero",
        COL_COSTO_DIC: "precio_diciembre",
    }

    def __init__(self, controller=None):
        super().__init__()

        self.controller = controller
        self.rubro = None
        self.items = []

    def actualizar_rubro(self, rubro):
        self.beginResetModel()
        self.rubro = rubro
        self.items = rubro.elementos if rubro else []
        self.endResetModel()

    def rowCount(self, parent=None):
        return len(self.items)

    def columnCount(self, parent=None):
        return len(self.COLUMNAS)

    def headerData(self, section, orientation, role):

        if role != Qt.DisplayRole:
            return None

        if orientation == Qt.Horizontal:
            return self.COLUMNAS[section]

        return str(section + 1)

    def data(self, index, role):

        if not index.isValid():
            return None

        item = self.items[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:

            if col == self.COL_NOMBRE:
                return item.nombre

            if col == self.COL_INCIDENCIA:
                return f"{item.incidencia:.2f}%"

            if col == self.COL_COSTO_ENE:
                return f"${item.precio_enero:,.2f}"

            if col == self.COL_COSTO_DIC:
                return f"${item.precio_diciembre:,.2f}"

            if col == self.COL_RESULTADO:
                return f"{item.calcular_porcentaje_inflacion():.2f}%"

        if role == Qt.EditRole:

            if col == self.COL_NOMBRE:
                return item.nombre

            if col == self.COL_INCIDENCIA:
                return item.incidencia

            if col == self.COL_COSTO_ENE:
                return item.precio_enero

            if col == self.COL_COSTO_DIC:
                return item.precio_diciembre

        if role == Qt.TextAlignmentRole:
            if col > 0:
                return Qt.AlignRight | Qt.AlignVCenter

        return None

    def flags(self, index):
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if index.column() in (self.COL_NOMBRE, self.COL_INCIDENCIA, self.COL_COSTO_ENE, self.COL_COSTO_DIC):
            return base | Qt.ItemIsEditable
        return base

    def setData(self, index, value, role=Qt.EditRole):

        if role != Qt.EditRole:
            return False

        col = index.column()
        item = self.items[index.row()]

        # Renombrar el elemento (columna de texto)
        if col == self.COL_NOMBRE:
            nombre = str(value).strip()
            if not nombre:
                return False
            if self.controller and self.rubro:
                self.controller.renombrar_elemento(self.rubro.id, item.id, nombre)
            else:
                item.nombre = nombre
            return True

        if col not in self.CAMPOS_BACKEND:
            return False

        try:
            valor = float(str(value).replace(",", ".").replace("$", "").replace("%", "").strip())
        except ValueError:
            return False

        campo = self.CAMPOS_BACKEND[col]

        if self.controller and self.rubro:
            self.controller.actualizar_campo_elemento(
                self.rubro.id,
                item.id,
                campo,
                valor
            )
        else:
            setattr(item, campo, valor)

        self.dataChanged.emit(
            self.index(index.row(), 0),
            self.index(index.row(), self.COL_RESULTADO)
        )

        return True
