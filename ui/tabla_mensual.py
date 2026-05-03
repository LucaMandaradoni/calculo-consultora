from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush



class TablaMensualModel(QAbstractTableModel):
    def __init__(self, get_items_fn, get_nombre_fn, get_valores_fn, set_valor_fn, nombre_columna_0="Item"):
        super().__init__()
        self.get_items = get_items_fn
        self.get_nombre = get_nombre_fn
        self.get_valores = get_valores_fn
        self.set_valor = set_valor_fn
        self.nombre_columna_0 = nombre_columna_0
        self.empresa = None
        self.items = []

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        self.items = self.get_items(empresa) if empresa else []
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.items) + 1

    def columnCount(self, parent=QModelIndex()):
        return 14 # Nombre + 12 meses + Total
        
    def es_fila_total(self, row):
        return row == len(self.items)


    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        # =========================
        # FILA DE TOTALES
        # =========================
        if self.es_fila_total(row):

            if role == Qt.DisplayRole:
                if col == 0:
                    return "TOTAL"

                total = 0
                for item in self.items:
                    valores = self.get_valores(item)

                    if col == 13:
                        total += sum(valores)
                    else:
                        if col - 1 < len(valores):
                            total += valores[col - 1]

                return f"{total:,.2f}"

            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter

            if role == Qt.FontRole:
                font = QFont()
                font.setBold(True)
                return font

            if role == Qt.BackgroundRole:
                return QBrush(QColor("#e9ecef"))  # gris suave tipo Excel

            return None

        # =========================
        # FILAS NORMALES
        # =========================

        item = self.items[row]

        # Obtener valor base
        if col == 0:
            valor = self.get_nombre(item)
        elif col == 13:
            valores = self.get_valores(item)
            valor = sum(valores) if valores else 0
        else:
            valores = self.get_valores(item)
            valor = valores[col - 1] if col - 1 < len(valores) else 0

        # DISPLAY
        if role == Qt.DisplayRole:
            if col == 0:
                return str(valor)

            try:
                return f"{float(valor):,.2f}"
            except (ValueError, TypeError):
                return "0.00"

        # EDIT
        if role == Qt.EditRole:
            if col == 0 or col == 13:
                return None
            return valor

        # ALIGN
        if role == Qt.TextAlignmentRole:
            if col > 0:
                return Qt.AlignRight | Qt.AlignVCenter
            return Qt.AlignLeft | Qt.AlignVCenter

        return None


    # def data(self, index, role):
    #     if not index.isValid():
    #         return None

    #     item = self.items[index.row()]
    #     col = index.column()
        
    #     # Obtener el valor numérico primero
    #     if col == 0:
    #         valor = self.get_nombre(item)
    #     elif col == 13:
    #         valores = self.get_valores(item)
    #         valor = sum(valores) if valores else 0
    #     else:
    #         valores = self.get_valores(item)
    #         valor = valores[col - 1] if len(valores) >= col else 0

        
        
    #     # Lo que se MUESTRA en la tabla
    #     if role == Qt.DisplayRole:
    #         if col == 0: # Nombre del item
    #             return str(valor)
            
    #         try:
    #             return f"{float(valor):,.2f}" 
    #         except (ValueError, TypeError):
    #             return "0.00"

    #     # Lo que aparece cuando haces DOBLE CLICK para editar
    #     if role == Qt.EditRole:
    #         if col == 0 or col == 13: return None # No editables
    #         return valor # Devolvemos el float puro sin comas ni formato

    #     # Alineación a la derecha para los números
    #     if role == Qt.TextAlignmentRole:
    #         if col > 0:
    #             return Qt.AlignRight | Qt.AlignVCenter
    #         return Qt.AlignLeft | Qt.AlignVCenter

    #     return None

    def setData(self, index, value, role):
        if role == Qt.EditRole and self.empresa and 1 <= index.column() <= 12:
            try:
                nuevo_valor = float(value)
                item = self.items[index.row()]
                mes_idx = index.column() - 1
                
                # Llamamos a la función genérica del controlador
                if self.set_valor(self.empresa, item, mes_idx, nuevo_valor):
                    self.dataChanged.emit(index, index, [Qt.DisplayRole])

                    idx_total = self.index(index.row(), 13)
                    self.dataChanged.emit(idx_total, idx_total, [Qt.DisplayRole])
                    return True
            except ValueError: return False
        return False

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            if section == 0: return self.nombre_columna_0
            if section == 13: return "Total"
            return ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"][section-1]
        return None

    # def flags(self, index):
    #     if index.column() == 0 or index.column() == 13:
    #         return Qt.ItemIsEnabled | Qt.ItemIsSelectable
    #     return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

    def flags(self, index):
        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        if index.column() == 0 or index.column() == 13:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable