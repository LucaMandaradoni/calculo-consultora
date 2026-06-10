from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont
from ui.tablas.mensual import TablaMensualModel
from ui.helpers.formato import formatear_monto


class TablaRealVsProyeccionModel(TablaMensualModel):
    """
    Tabla que superpone los valores REALES sobre los PROYECTADOS.

    - Si el mes tiene un valor real cargado (≠ 0) lo muestra en ROJO y negrita.
    - Si no, muestra el valor proyectado en gris (estimación).

    Es genérica: la proyección se obtiene de `proyeccion_fn(empresa, item)`,
    de modo que sirve igual para ventas, costos o gastos.
    """

    COL_NOMBRE = 0
    COL_MESES_DESDE = 1
    COL_TOTAL = 13

    def __init__(
        self,
        controller,
        get_items_fn,
        get_nombre_fn,
        get_reales_fn,
        set_real_fn,
        proyeccion_fn,
        nombre_columna_0="Item",
        facturacion_fn=None
    ):
        super().__init__(
            get_items_fn=get_items_fn,
            get_nombre_fn=get_nombre_fn,
            get_valores_fn=get_reales_fn,
            set_valor_fn=set_real_fn,
            nombre_columna_0=nombre_columna_0,
            facturacion_fn=facturacion_fn
        )
        self.controller = controller
        self.proyeccion_fn = proyeccion_fn

    def _valor_anual_para_porcentaje(self, row):
        # El % usa el total con overlay real (real si está cargado, si no proyectado)
        return self.obtener_total_fila(row)

    # --- Acceso a valores ---

    def obtener_valor_real(self, row, mes_idx):
        if self.es_fila_total(row):
            return None
        item = self.items[row]
        reales = self.get_valores(item) or []
        if len(reales) > mes_idx:
            return reales[mes_idx]
        return None

    def obtener_valor_proyectado(self, row, mes_idx):
        if self.es_fila_total(row) or self.empresa is None:
            return 0.0
        item = self.items[row]
        proyectados = self.proyeccion_fn(self.empresa, item) or []
        if len(proyectados) > mes_idx:
            return proyectados[mes_idx]
        return 0.0

    def obtener_valor_celda(self, row, mes_idx):
        val_real = self.obtener_valor_real(row, mes_idx)
        if val_real is None or val_real == 0:
            return self.obtener_valor_proyectado(row, mes_idx)
        return val_real

    def obtener_total_fila(self, row):
        return sum(self.obtener_valor_celda(row, m) for m in range(12))

    # --- Render ---

    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        # --- Fila de Totales ---
        if self.es_fila_total(row):
            if role == Qt.DisplayRole:
                if col == self.COL_NOMBRE:
                    return "TOTAL"
                if col == self.COL_TOTAL:
                    total_general = sum(
                        self.obtener_total_fila(r)
                        for r in range(len(self.items))
                    )
                    return formatear_monto(total_general)
                if self.COL_MESES_DESDE <= col < self.COL_TOTAL:
                    mes_idx = col - self.COL_MESES_DESDE
                    total_mes = sum(
                        self.obtener_valor_celda(r, mes_idx)
                        for r in range(len(self.items))
                    )
                    return formatear_monto(total_mes)

            if role == Qt.TextAlignmentRole:
                if col > 0:
                    return Qt.AlignRight | Qt.AlignVCenter

            return super().data(index, role)

        # --- Filas normales ---
        item = self.items[row]

        if col == self.COL_NOMBRE:
            if role == Qt.DisplayRole:
                return self.get_nombre(item)
            return super().data(index, role)

        if col == self.COL_TOTAL:
            if role == Qt.DisplayRole:
                return formatear_monto(self.obtener_total_fila(row))
            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter
            return super().data(index, role)

        # Columnas de meses (1..12)
        if self.COL_MESES_DESDE <= col < self.COL_TOTAL:
            mes_idx = col - self.COL_MESES_DESDE
            val_real = self.obtener_valor_real(row, mes_idx)
            is_fallback = (val_real is None or val_real == 0)

            val_mostrar = (
                self.obtener_valor_proyectado(row, mes_idx)
                if is_fallback else val_real
            )

            if role == Qt.DisplayRole:
                return formatear_monto(val_mostrar)

            if role == Qt.EditRole:
                return val_real if val_real is not None else 0.0

            if role == Qt.ForegroundRole:
                if not is_fallback:
                    return QBrush(QColor("#dc2626"))   # rojo: dato real
                return QBrush(QColor("#94a3b8"))        # gris: estimación

            if role == Qt.FontRole:
                font = QFont()
                if not is_fallback:
                    font.setBold(True)
                return font

            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter

        return super().data(index, role)


# Alias retrocompatible
TablaVentasRealesModel = TablaRealVsProyeccionModel
