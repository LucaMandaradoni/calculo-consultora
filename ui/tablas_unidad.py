from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView
)



from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex

class UnidadesTableModel(QAbstractTableModel):
    def __init__(self, campo, controller, empresa):
        super().__init__()
        self.campo = campo  # si es tabla de costos, ventas r o pasadas
        self.controller = controller
        self.empresa = empresa
        self.unidades_data = []
        
        
    def rowCount(self, parent):
        # if self.empresa is None:
        #     return 0
        # return self.controller.cantidad_unidades(self.empresa.id)
        return len(self.unidades_data)


    def columnCount(self, parent):
        return 14  # unidad + 12 meses + total

    def data(self, index, role):
        if role in (Qt.DisplayRole, Qt.EditRole):
            fila = index.row()
            col = index.column()


            # unidades = self.controller.obtener_datos_unidades_para_tablas_de_empresa(self.empresa)
            # unidad = unidades[fila]
            unidad = self.unidades_data[fila]


            if col == 0:
                # return unidad["nombre"]
                return unidad.nombre

            
            # valores = unidad.get(self.campo, [])
            valores = getattr(unidad, self.campo)

            if len(valores) < 12:
                valores = valores + [0] * (12 - len(valores))
                # unidad[self.campo] = valores

            if col == 13:
                return sum(valores)

            return valores[col - 1]
        
        return None
        
    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
                headers = ["Unidad"] + [
                    "Ene","Feb","Mar","Abr","May","Jun",
                    "Jul","Ago","Sep","Oct","Nov","Dic"
                ] + ["Total"]
                return headers[section]
        return None
    
    def setData(self, index, value, role):
        if role == Qt.EditRole and self.empresa:
            fila = index.row()
            col = index.column()

            if col == 0 or col == 13:
                return False

            try:
                nuevo_valor = float(value)
                mes = col - 1

                # self.controller.actualizar_valor_unidad(self.empresa, fila, self.campo, mes, nuevo_valor)

                valores = self.unidades_data[fila][self.campo]

                if len(valores) < 12:
                    valores = valores + [0] * (12 - len(valores))
                valores[mes] = nuevo_valor
                self.unidades_data[fila][self.campo] = valores

                self.dataChanged.emit(index, index, [Qt.DisplayRole])

                index_total = self.index(fila, 13)
                self.dataChanged.emit(index_total, index_total, [Qt.DisplayRole])

                return True
            
            except ValueError:
                return False

        return False

    # def flags(self, index):
    #     return Qt.ItemIsSelectable | Qt.ItemIsEnabled | Qt.ItemIsEditable
    
    def flags(self, index):
        if index.column() == 0 or index.column() == 13:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable
        
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable


    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa

        if self.empresa:
            # self.unidades_data = self.controller.obtener_datos_unidades_para_tablas_de_empresa(empresa)
            self.unidades_data = self.controller.obtener_unidades(empresa.id)
        else:
            self.unidades_data = []

        self.endResetModel()


    def insertar_unidad(self):
        if self.empresa is None:
            return
        
        fila_nueva = self.rowCount(None)

        self.beginInsertRows(QModelIndex(), fila_nueva, fila_nueva)
        self.endInsertRows()

        self.actualizar_datos(self.empresa)



class TablaMensualModel(QAbstractTableModel):
    def __init__(self, controller, empresa,
                 get_items_fn,
                 get_nombre_fn,
                 get_valores_fn,
                 set_valor_fn):
        super().__init__()
        self.controller = controller
        self.empresa = empresa

        self.get_items = get_items_fn
        self.get_nombre = get_nombre_fn
        self.get_valores = get_valores_fn
        self.set_valor = set_valor_fn

        self.items = []


    def data(self, index, role):
        if role not in (Qt.DisplayRole, Qt.EditRole):
            return None

        fila = index.row()
        col = index.column()

        item = self.items[fila]

        if col == 0:
            return self.get_nombre(item)

        valores = self.get_valores(item)

        if len(valores) < 12:
            valores = valores + [0] * (12 - len(valores))

        if col == 13:
            return sum(valores)

        return valores[col - 1]


    def setData(self, index, value, role):
        if role != Qt.EditRole or not self.empresa:
            return False

        fila = index.row()
        col = index.column()

        if col == 0 or col == 13:
            return False

        try:
            nuevo_valor = float(value)
            mes = col - 1

            item = self.items[fila]

            self.set_valor(self.empresa, item, mes, nuevo_valor)

            self.dataChanged.emit(index, index)
            self.dataChanged.emit(self.index(fila, 13), self.index(fila, 13))

            return True

        except ValueError:
            return False


    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa

        if empresa:
            self.items = self.get_items(empresa)
        else:
            self.items = []

        self.endResetModel()

