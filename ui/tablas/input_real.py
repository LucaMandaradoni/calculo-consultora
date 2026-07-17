import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from ui.tablas.mensual import TablaMensualModel
from ui.helpers.formato import formatear_monto
from ui.helpers.tema import tema


class TablaInputRealModel(TablaMensualModel):
    """
    Tabla de carga de datos reales mes a mes.

    - Los meses sin cargar se ven EN BLANCO (no '0.00').
    - Los meses que todavía no sucedieron (futuros respecto a hoy) se muestran
      con un fondo tenue para indicar que aún no corresponde cargarlos.
    - Los valores cargados se resaltan en rojo (es un dato real).
    """

    def _mes_limite(self):
        """
        Último mes (1..12) que ya corresponde cargar, según el año BASE de la
        empresa: un año ya pasado habilita los 12 meses; el año en curso, hasta
        el mes actual; un año futuro, ninguno.
        """
        hoy = datetime.date.today()
        anio = getattr(self.empresa, "anio_base", hoy.year) if self.empresa else hoy.year
        if anio < hoy.year:
            return 12
        if anio == hoy.year:
            return hoy.month
        return 0

    def _valor_mes(self, item, mes_idx):
        valores = self.get_valores(item) or []
        if mes_idx < len(valores):
            return valores[mes_idx]
        return 0

    def data(self, index, role):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        # Solo personalizamos las columnas de meses de las filas normales
        if not self.es_fila_total(row) and 1 <= col <= 12:
            item = self.items[row]
            mes_idx = col - 1
            valor = self._valor_mes(item, mes_idx)
            es_futuro = (mes_idx + 1) > self._mes_limite()
            cargado = bool(valor)

            if role == Qt.DisplayRole:
                return formatear_monto(valor) if cargado else ""

            if role == Qt.EditRole:
                return valor if cargado else 0.0

            if role == Qt.ForegroundRole:
                if cargado:
                    return QBrush(QColor(tema.c["peligro"]))   # rojo: dato real cargado

            if role == Qt.FontRole:
                if cargado:
                    font = QFont()
                    font.setBold(True)
                    return font

            if role == Qt.BackgroundRole:
                if es_futuro and not cargado:
                    return QBrush(QColor(tema.c["superficie_alt"]))   # tenue: mes futuro

            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter

        return super().data(index, role)
