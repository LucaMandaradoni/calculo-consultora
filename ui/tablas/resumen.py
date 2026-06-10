from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QColor, QBrush, QFont

from ui.helpers.estilos import COLOR_PRIMARIO, COLOR_EXITO, COLOR_PELIGRO
from ui.helpers.formato import formatear_monto

_MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
          "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


class TablaResumenModel(QAbstractTableModel):
    """
    Tabla de resumen económico (estado de resultados mensual).

    Filas:
        0  Ventas
        1  Costos
        2  Resultado bruto   = Ventas − Costos
        3  Gastos de estructura
        4  Rentabilidad neta = Ventas − Costos − Gastos

    Las series (12 meses) de ventas/costos/gastos las provee `series_fn(empresa)`,
    que devuelve un dict {'ventas','costos','gastos'}. Sirve igual para la versión
    proyectada o la real (overlay), según qué fuente se le pase.
    """

    # (etiqueta, clave del cálculo, es_resultado)
    FILAS = [
        ("Ventas", "ventas", False),
        ("Costos", "costos", False),
        ("Gastos de estructura", "gastos", False),
        ("Rtado. bruto", "bruto", True),
        ("Renta neta", "neta", True),
    ]

    COL_CONCEPTO = 0
    COL_TOTAL = 13

    def __init__(self, controller, series_fn):
        super().__init__()
        self.controller = controller
        self.series_fn = series_fn
        self.empresa = None
        self._series = {"ventas": [0.0] * 12, "costos": [0.0] * 12, "gastos": [0.0] * 12}

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        if empresa is not None:
            self._series = self.series_fn(empresa)
        else:
            self._series = {"ventas": [0.0] * 12, "costos": [0.0] * 12, "gastos": [0.0] * 12}
        self.endResetModel()

    # --- cálculo de cada fila por mes ---

    def _valores_fila(self, clave):
        v = self._series["ventas"]
        c = self._series["costos"]
        g = self._series["gastos"]
        if clave == "ventas":
            return v
        if clave == "costos":
            return c
        if clave == "gastos":
            return g
        if clave == "bruto":
            return [v[m] - c[m] for m in range(12)]
        if clave == "neta":
            return [v[m] - c[m] - g[m] for m in range(12)]
        return [0.0] * 12

    def rowCount(self, parent=QModelIndex()):
        return len(self.FILAS)

    def columnCount(self, parent=QModelIndex()):
        return 14  # Concepto + 12 meses + Total

    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()
        etiqueta, clave, es_resultado = self.FILAS[row]
        valores = self._valores_fila(clave)

        if role == Qt.DisplayRole:
            if col == self.COL_CONCEPTO:
                return etiqueta
            if col == self.COL_TOTAL:
                return formatear_monto(sum(valores))
            return formatear_monto(valores[col - 1])

        if role == Qt.TextAlignmentRole:
            if col == self.COL_CONCEPTO:
                return Qt.AlignLeft | Qt.AlignVCenter
            return Qt.AlignRight | Qt.AlignVCenter

        if role == Qt.FontRole and es_resultado:
            font = QFont()
            font.setBold(True)
            return font

        if role == Qt.BackgroundRole and es_resultado:
            return QBrush(QColor("#f1f5f9"))

        if role == Qt.ForegroundRole:
            if clave == "bruto":
                return QBrush(QColor(COLOR_PRIMARIO))
            if clave == "neta":
                # verde si el mes/total da positivo, rojo si da negativo
                valor = sum(valores) if col == self.COL_TOTAL else (
                    valores[col - 1] if col >= 1 else 0
                )
                if col == self.COL_CONCEPTO:
                    return QBrush(QColor(COLOR_PRIMARIO))
                return QBrush(QColor(COLOR_EXITO if valor >= 0 else COLOR_PELIGRO))

        return None

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            if section == self.COL_CONCEPTO:
                return "Concepto"
            if section == self.COL_TOTAL:
                return "Total"
            return _MESES[section - 1]
        return None

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable
