from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush
from ui.helpers.estilos import *
from ui.helpers.formato import formatear_monto
from helpers.helper import*

class TablaMensualModel(QAbstractTableModel):

    COL_TOTAL = 13   # Nombre(0) + 12 meses(1..12) + Total(13)

    def __init__(self, get_items_fn, get_nombre_fn, get_valores_fn, set_valor_fn,
                 nombre_columna_0="Item", set_nombre_fn=None,
                 facturacion_fn=None, mostrar_promedio=False):
        super().__init__()
        self.get_items = get_items_fn
        self.get_nombre = get_nombre_fn
        self.get_valores = get_valores_fn
        self.set_valor = set_valor_fn
        self.set_nombre = set_nombre_fn   # opcional: permite renombrar el item (columna 0)
        self.nombre_columna_0 = nombre_columna_0
        # Columnas opcionales:
        #  - facturacion_fn(empresa) -> denominador para el % de participación
        #  - mostrar_promedio -> columna "Prom./mes" = total anual / 12
        self.facturacion_fn = facturacion_fn
        self.mostrar_promedio = mostrar_promedio
        self.col_porcentaje = (self.COL_TOTAL + 1) if facturacion_fn else None
        if mostrar_promedio:
            self.col_promedio = (self.COL_TOTAL + 2) if facturacion_fn else (self.COL_TOTAL + 1)
        else:
            self.col_promedio = None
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
        extra = (1 if self.col_porcentaje is not None else 0) \
            + (1 if self.col_promedio is not None else 0)
        return 14 + extra  # Nombre + 12 meses + Total (+ % + promedio opcionales)

    # --- columnas opcionales (% facturación / promedio) ---

    def _es_columna_extra(self, col):
        return col in (self.col_porcentaje, self.col_promedio)

    def _valor_anual_para_porcentaje(self, row):
        """Total anual de la fila usado para el % (subclases pueden redefinirlo)."""
        return sum(self.get_valores(self.items[row]) or [])

    def _facturacion_total(self):
        if not self.facturacion_fn or self.empresa is None:
            return 0.0
        return self.facturacion_fn(self.empresa) or 0.0

    def _data_columna_extra(self, row, col, role):
        es_total = self.es_fila_total(row)

        if role == Qt.TextAlignmentRole:
            return Qt.AlignRight | Qt.AlignVCenter

        if es_total and role == Qt.BackgroundRole:
            return QBrush(QColor("#e9ecef"))
        if es_total and role == Qt.FontRole:
            font = QFont()
            font.setBold(True)
            return font

        if role != Qt.DisplayRole:
            return None

        if col == self.col_porcentaje:
            if es_total:
                anual = sum(
                    self._valor_anual_para_porcentaje(r)
                    for r in range(len(self.items))
                )
            else:
                anual = self._valor_anual_para_porcentaje(row)
            fact = self._facturacion_total()
            pct = (anual / fact * 100) if fact else 0.0
            return f"{pct:.1f}%"

        if col == self.col_promedio:
            if es_total:
                anual = sum(
                    sum(self.get_valores(it) or []) for it in self.items
                )
            else:
                anual = sum(self.get_valores(self.items[row]) or [])
            return formatear_monto(anual / 12)

        return None

    def es_fila_total(self, row):
        return row == len(self.items)

    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        if self._es_columna_extra(col):
            return self._data_columna_extra(row, col, role)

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

                return formatear_monto(total)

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

            return formatear_monto(valor)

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
            if section == self.col_porcentaje: return "% Fact."
            if section == self.col_promedio: return "Prom./mes"
            # return ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"][section-1]
            return MESES_NOMBRES[section-1]
        return None


    def flags(self, index):
        if self.es_fila_total(index.row()):
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        col = index.column()

        if col == 0:
            base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
            return base | Qt.ItemIsEditable if self.set_nombre else base

        if col == 13 or self._es_columna_extra(col):
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable



    

