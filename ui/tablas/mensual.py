from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush
from ui.helpers.estilos import *

class TablaMensualModel(QAbstractTableModel):
    def __init__(self, get_items_fn, get_nombre_fn, get_valores_fn, set_valor_fn,
                 nombre_columna_0="Item", set_nombre_fn=None):
        super().__init__()
        self.get_items = get_items_fn
        self.get_nombre = get_nombre_fn
        self.get_valores = get_valores_fn
        self.set_valor = set_valor_fn
        self.set_nombre = set_nombre_fn   # opcional: permite renombrar el item (columna 0)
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
                return QBrush(QColor("#e9ecef"))  


            if role == Qt.BackgroundRole and self.es_fila_total(index.row()):
                return QBrush(QColor("#f8fafc")) # Un gris muy tenue para el total
            
            if role == Qt.ForegroundRole and self.es_fila_total(index.row()):
                return QBrush(QColor(COLOR_PRIMARIO)) # Texto del total en azul

            if role == Qt.FontRole and self.es_fila_total(index.row()):
                font = QFont()
                font.setPixelSize(14)
                font.setBold(True)
                return font

            return None

        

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
            if col == 0:
                # Si se puede renombrar, devolvemos el nombre para precargar el editor
                return self.get_nombre(item) if self.set_nombre else None
            if col == 13:
                return None
            return valor

        # ALIGN
        if role == Qt.TextAlignmentRole:
            if col > 0:
                return Qt.AlignRight | Qt.AlignVCenter
            return Qt.AlignLeft | Qt.AlignVCenter

        return None


    def setData(self, index, value, role):
        if role != Qt.EditRole or not self.empresa:
            return False

        col = index.column()

        # Renombrar el item (columna 0), si está habilitado
        if col == 0 and self.set_nombre and not self.es_fila_total(index.row()):
            nombre = str(value).strip()
            if not nombre:
                return False
            item = self.items[index.row()]
            self.set_nombre(self.empresa, item, nombre)
            return True

        if 1 <= col <= 12:
            try:
                nuevo_valor = float(value)
                item = self.items[index.row()]
                mes_idx = col - 1

                if self.set_valor(self.empresa, item, mes_idx, nuevo_valor):
                    self.dataChanged.emit(index, index, [Qt.DisplayRole])

                    idx_total = self.index(index.row(), 13)
                    self.dataChanged.emit(idx_total, idx_total, [Qt.DisplayRole])
                    return True
            except ValueError:
                return False
        return False

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            if section == 0: return self.nombre_columna_0
            if section == 13: return "Total"
            return ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"][section-1]
        return None


    def flags(self, index):
        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        col = index.column()

        if col == 0:
            base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
            return base | Qt.ItemIsEditable if self.set_nombre else base

        if col == 13:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable



    

