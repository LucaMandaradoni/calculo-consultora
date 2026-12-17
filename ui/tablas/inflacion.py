from PySide6.QtCore import Qt, QAbstractTableModel

from ui.helpers.celdas import DERECHA
from ui.helpers.formato import formatear_porcentaje, formatear_precio, parsear_numero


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
                return formatear_porcentaje(item.incidencia, decimales=2)

            if col == self.COL_COSTO_ENE:
                return formatear_precio(item.precio_enero)

            if col == self.COL_COSTO_DIC:
                return formatear_precio(item.precio_diciembre)

            if col == self.COL_RESULTADO:
                return formatear_porcentaje(item.calcular_porcentaje_inflacion(), decimales=2)

        if role == Qt.EditRole:

            if col == self.COL_NOMBRE:
                return item.nombre

            if col == self.COL_INCIDENCIA:
                return item.incidencia

            if col == self.COL_COSTO_ENE:
                return item.precio_enero

            if col == self.COL_COSTO_DIC:
                return item.precio_diciembre

        if role == Qt.TextAlignmentRole and col > 0:
            return DERECHA

        return None

    def flags(self, index):
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if index.column() in (self.COL_INCIDENCIA, self.COL_COSTO_ENE, self.COL_COSTO_DIC):
            return base | Qt.ItemIsEditable
        return base

    def setData(self, index, value, role=Qt.EditRole):

        if role != Qt.EditRole:
            return False

        col = index.column()
        item = self.items[index.row()]

        if col not in self.CAMPOS_BACKEND:
            return False

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            valor = float(value)        # ya viene como número (p. ej. al pegar)
        else:
            valor = parsear_numero(str(value).replace("%", ""))
        if valor is None:
            return False

        campo = self.CAMPOS_BACKEND[col]

        if self.controller and self.rubro:
            self.controller.actualizar_campo_elemento(
                self.rubro,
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
