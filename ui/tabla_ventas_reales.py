from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QColor, QBrush, QFont
from ui.tabla_mensual import TablaMensualModel

class TablaVentasRealesModel(TablaMensualModel):
    COL_NOMBRE = 0
    COL_MESES_DESDE = 1
    COL_TOTAL = 13

    def __init__(
        self,
        controller,
        get_items_fn,
        get_nombre_fn,
        get_valores_fn,
        set_valor_fn,
        get_inflaciones_fn,
        get_crecimiento_fn,
        nombre_columna_0="Item"
    ):
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=get_valores_fn,
            set_valor_fn=set_valor_fn,
            nombre_columna_0=nombre_columna_0
        )
        self.controller = controller
        self.get_inflaciones = get_inflaciones_fn
        self.get_crecimiento = get_crecimiento_fn

    def obtener_valor_real(self, row, mes_idx):
        if self.es_fila_total(row):
            return None
        item = self.items[row]
        
        # Acceso defensivo al método de obtención de valores del modelo base
        fn_valores = getattr(self, "get_valores", getattr(self, "get_valores_fn", None))
        real_valores = fn_valores(item) if fn_valores else []
        
        if real_valores and len(real_valores) > mes_idx:
            return real_valores[mes_idx]
        return None

    def obtener_valor_proyectado(self, row, mes_idx):
        if self.es_fila_total(row):
            return 0.0
        item = self.items[row]
        
        inflaciones = self.get_inflaciones(self.empresa)
        crecimiento = self.get_crecimiento(item)
        
        proyecciones = self.controller.obtener_venta_proyectada(
            self.empresa,
            item,
            inflaciones,
            crecimiento
        )
        if proyecciones and len(proyecciones) > mes_idx:
            return proyecciones[mes_idx]
        return 0.0

    def obtener_valor_celda(self, row, mes_idx):
        val_real = self.obtener_valor_real(row, mes_idx)
        # Consideramos None, 0 o vacío como no completado aún
        if val_real is None or val_real == 0:
            return self.obtener_valor_proyectado(row, mes_idx)
        return val_real

    def obtener_total_fila(self, row):
        total = 0.0
        for mes_idx in range(12):
            total += self.obtener_valor_celda(row, mes_idx)
        return total

    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        # --- CASO 1: Fila de Totales ---
        if self.es_fila_total(row):
            if role == Qt.DisplayRole:
                if col == self.COL_NOMBRE:
                    fn_nombre = getattr(self, "get_nombre", getattr(self, "get_nombre_fn", None))
                    # Retorna "Total" o el comportamiento por defecto de la clase base
                    return "Total"
                
                if col == self.COL_TOTAL:
                    total_general = sum(
                        self.obtener_total_fila(r) 
                        for r in range(len(self.items)) 
                        if not self.es_fila_total(r)
                    )
                    return f"{total_general:,.2f}"
                
                if self.COL_MESES_DESDE <= col < self.COL_TOTAL:
                    mes_idx = col - self.COL_MESES_DESDE
                    total_mes = sum(
                        self.obtener_valor_celda(r, mes_idx) 
                        for r in range(len(self.items)) 
                        if not self.es_fila_total(r)
                    )
                    return f"{total_mes:,.2f}"
            
            if role == Qt.TextAlignmentRole:
                if col > 0:
                    return Qt.AlignRight | Qt.AlignVCenter
            
            return super().data(index, role)

        # --- CASO 2: Filas de Unidades Normales ---
        item = self.items[row]

        if col == self.COL_NOMBRE:
            if role == Qt.DisplayRole:
                fn_nombre = getattr(self, "get_nombre", getattr(self, "get_nombre_fn", None))
                return fn_nombre(item) if fn_nombre else ""
            return super().data(index, role)

        if col == self.COL_TOTAL:
            if role == Qt.DisplayRole:
                total_fila = self.obtener_total_fila(row)
                return f"{total_fila:,.2f}"
            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter
            return super().data(index, role)

        # Columnas correspondientes a los meses (1 al 12)
        if self.COL_MESES_DESDE <= col < self.COL_TOTAL:
            mes_idx = col - self.COL_MESES_DESDE
            val_real = self.obtener_valor_real(row, mes_idx)
            is_fallback = (val_real is None or val_real == 0)

            if is_fallback:
                val_mostrar = self.obtener_valor_proyectado(row, mes_idx)
            else:
                val_mostrar = val_real

            # Renderizado visual del texto
            if role == Qt.DisplayRole:
                return f"{val_mostrar:,.2f}"

            # Valor devuelto para edición (retornamos el valor real para que no altere el backend por accidente)
            if role == Qt.EditRole:
                return val_real if val_real is not None else 0.0

            # Color del texto: ROJO para reales, GRIS para proyectados (fallback)
            if role == Qt.ForegroundRole:
                if not is_fallback:
                    return QBrush(QColor("red"))
                else:
                    return QBrush(QColor("#777777")) # Gris para denotar que es una estimación

            # Estilo de fuente: NEGRITA para valores reales ingresados
            if role == Qt.FontRole:
                font = QFont()
                if not is_fallback:
                    font.setBold(True)
                return font

            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter

        return super().data(index, role)

    