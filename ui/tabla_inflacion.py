from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush
from ui.estilos import *

from PySide6.QtCore import Qt, QAbstractTableModel


class TablaElementosRubroModel(QAbstractTableModel):

    COLUMNAS = [
        "Elemento",
        "Incidencia %",
        "Costo Enero",
        "Costo Diciembre",
        "Resultado %"
    ]

    def __init__(self):
        super().__init__()

        self.rubro = None
        self.items = []

    def actualizar_rubro(self, rubro):
        # print("Elementos encontrados:", len(rubro.elementos))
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

            if col == 0:
                return item.nombre

            if col == 1:
                return f"{item.incidencia:.2f}%"

            if col == 2:
                return f"${item.precio_enero:,.2f}"

            if col == 3:
                return f"${item.precio_diciembre:,.2f}"

            if col == 4:
                return f"{item.calcular_porcentaje_inflacion():.2f}%"

        return None