from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex

from helpers.calendario import MESES_DEL_ANIO, MESES_NOMBRES
from ui.helpers.celdas import DERECHA, IZQUIERDA, fondo_apagado, fuente_negrita, pincel
from ui.helpers.formato import formatear_monto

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
        self._series = self._series_vacias()

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        if empresa is not None:
            self._series = self.series_fn(empresa)
        else:
            self._series = self._series_vacias()
        self.endResetModel()

    # --- cálculo de cada fila por mes ---

    @staticmethod
    def _series_vacias():
        return {clave: [0.0] * MESES_DEL_ANIO for clave in ("ventas", "costos", "gastos")}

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
            return [v[m] - c[m] for m in range(MESES_DEL_ANIO)]
        if clave == "neta":
            return [v[m] - c[m] - g[m] for m in range(MESES_DEL_ANIO)]
        return [0.0] * MESES_DEL_ANIO

    def mes_de_columna(self, indice):
        return indice - 1 if self.COL_CONCEPTO < indice < self.COL_TOTAL else None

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
            return IZQUIERDA if col == self.COL_CONCEPTO else DERECHA

        if role == Qt.FontRole and es_resultado:
            return fuente_negrita()

        if role == Qt.BackgroundRole and es_resultado:
            return fondo_apagado()

        if role == Qt.ForegroundRole:
            if clave == "bruto":
                return pincel("primario")
            if clave == "neta":
                if col == self.COL_CONCEPTO:
                    return pincel("primario")
                # verde si el mes (o el total) da positivo, rojo si da negativo
                valor = sum(valores) if col == self.COL_TOTAL else valores[col - 1]
                return pincel("exito" if valor >= 0 else "peligro")

        return None

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            if section == self.COL_CONCEPTO:
                return "Concepto"
            if section == self.COL_TOTAL:
                return "Total"
            return MESES_NOMBRES[section - 1]
        return None

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable
