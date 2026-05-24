from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from tabla_mensual import TablaMensualModel

# class TablaProyeccionModel(TablaMensualModel):

#     def __init__(
#         self,
#         controller,
#         get_items_fn,
#         get_nombre_fn,
#         inflaciones_fn,
#         crecimiento_fn,
#         set_crecimiento_fn,
#         nombre_columna_0="Item"):

#         self.controller = controller
#         self.get_inflaciones = inflaciones_fn
#         self.get_crecimiento = crecimiento_fn
#         self.controller = controller
#         self.set_crecimiento = set_crecimiento_fn

#     COL_NOMBRE = 0
#     COL_CRECIMIENTO = 1
#     COL_MESES_DESDE = 2
#     COL_TOTAL = 14

        
#     def columnCount(self):
#         return 15


#     def headerData(self, section, orientation, role):

#         if role == Qt.DisplayRole and orientation == Qt.Horizontal:

#             if section == self.COL_NOMBRE:
#                 return self.nombre_columna_0

#             if section == self.COL_CRECIMIENTO:
#                 return "Crec %"

#             if section == self.COL_TOTAL:
#                 return "Total"

#             meses = [
#                 "Ene","Feb","Mar","Abr","May","Jun",
#                 "Jul","Ago","Sep","Oct","Nov","Dic"
#             ]

#             return meses[section - self.COL_MESES_DESDE]
        
#     def data(self, index, role):



#         if not index.isValid():
#             return None

#         row = index.row()
#         col = index.column()


#         if col == self.COL_NOMBRE:
#             valor = self.get_nombre(item)

#         elif col == self.COL_CRECIMIENTO:

#             valor = self.get_crecimiento(item)

#         elif col == self.COL_TOTAL:

#             valor = sum(valores)

#         else:

#             mes_idx = col - self.COL_MESES_DESDE
#             valor = valores[mes_idx]


#         if role == Qt.DisplayRole:

#             if col == self.COL_NOMBRE:
#                 return valor

#             if col == self.COL_CRECIMIENTO:
#                 return f"{valor:.1f}%"

#             return f"{valor:,.2f}"


#     def flags(self, index):

#         if self.es_fila_total(index.row()):
#             return Qt.ItemIsEnabled

#         if index.column() == self.COL_CRECIMIENTO:
#             return (
#                 Qt.ItemIsEnabled |
#                 Qt.ItemIsSelectable |
#                 Qt.ItemIsEditable
#             )

#         return Qt.ItemIsEnabled | Qt.ItemIsSelectable



#     def setData(self, index, value, role):

#         if role != Qt.EditRole:
#             return False

#         if index.column() != self.COL_CRECIMIENTO:
#             return False

#         try:

#             crecimiento = float(value)

#             item = self.items[index.row()]

#             ok = self.set_crecimiento(
#                 self.empresa,
#                 item,
#                 crecimiento
#             )

#             if ok:

#                 self.dataChanged.emit(
#                     self.index(index.row(), 0),
#                     self.index(index.row(), self.COL_TOTAL)
#                 )

#                 return True

#         except ValueError:
#             return False

#         return False


from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QColor, QBrush

from tabla_mensual import TablaMensualModel


class TablaProyeccionModel(TablaMensualModel):

    COL_NOMBRE = 0
    COL_CRECIMIENTO = 1
    COL_MESES_DESDE = 2
    COL_TOTAL = 14

    def __init__(
        self,
        controller,
        get_items_fn,
        get_nombre_fn,
        inflaciones_fn,
        crecimiento_fn,
        set_crecimiento_fn,
        nombre_columna_0="Item"
    ):

        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=lambda _: [],
            set_valor_fn=None,
            nombre_columna_0=nombre_columna_0
        )

        self.controller = controller

        self.get_inflaciones = inflaciones_fn
        self.get_crecimiento = crecimiento_fn
        self.set_crecimiento = set_crecimiento_fn

    def columnCount(self, parent=QModelIndex()):
        return 15

    def obtener_valores_proyectados(self, item):

        inflaciones = self.get_inflaciones(self.empresa)
        crecimiento = self.get_crecimiento(item)

        return self.controller.obtener_venta_proyectada(
            self.empresa,
            item,
            inflaciones,
            crecimiento
        )

    def headerData(self, section, orientation, role):

        if role != Qt.DisplayRole:
            return None

        if orientation == Qt.Horizontal:

            if section == self.COL_NOMBRE:
                return self.nombre_columna_0

            if section == self.COL_CRECIMIENTO:
                return "Crecimiento %"

            if section == self.COL_TOTAL:
                return "Total"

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
            return None

        item = self.items[row]

        valores = self.obtener_valores_proyectados(item)

        if col == self.COL_NOMBRE:
            valor = self.get_nombre(item)

        elif col == self.COL_CRECIMIENTO:
            valor = self.get_crecimiento(item)

        elif col == self.COL_TOTAL:
            valor = sum(valores)

        else:
            mes_idx = col - self.COL_MESES_DESDE
            valor = valores[mes_idx]

        # DISPLAY

        if role == Qt.DisplayRole:

            if col == self.COL_NOMBRE:
                return valor

            if col == self.COL_CRECIMIENTO:
                return f"{valor:.1f}%"

            return f"{valor:,.2f}"

        # ALIGN

        if role == Qt.TextAlignmentRole:

            if col > 0:
                return Qt.AlignRight | Qt.AlignVCenter

        return None

    def flags(self, index):

        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled

        if index.column() == self.COL_CRECIMIENTO:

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