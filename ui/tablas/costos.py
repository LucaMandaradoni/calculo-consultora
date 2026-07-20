import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from ui.tablas.mensual import TablaMensualModel
from ui.helpers.formato import formatear_monto
from ui.helpers.tema import tema
from helpers.helper import*


class TablaCostosModel(TablaMensualModel):
    """
    Tabla de costos con selector de MODO ("Mes a mes" / "% sobre ventas") y
    columna de % Costo, igual que en Carga de Datos. Es flexible y sirve para
    tres contextos según `estilo`:

      - "plano"   : costos base (Carga). Muestra los valores efectivos.
      - "input"   : carga de costos reales. Meses sin cargar en blanco, mes
                    futuro con fondo tenue, dato real en rojo.
      - "overlay" : presupuesto real. Muestra el real (rojo) sobre el
                    proyectado (gris) cuando el real no está cargado.

    El modo/porcentaje se leen con `get_modo_fn`/`get_porcentaje_fn` (por defecto
    los del costo base) y se escriben con `set_modo_fn`/`set_porcentaje_fn`, de
    modo que los costos reales usen sus propios campos (modo_costos_reales, etc.).
    Si se pasa `facturacion_fn`, agrega la columna "% Fact." al final.
    """

    COL_NOMBRE = 0
    COL_MODO = 1
    COL_PCT_COSTO = 2
    COL_MES_INI = 3        # Ene..Dic = 3..14
    COL_MES_FIN = 14
    COL_TOTAL = 15

    def __init__(
        self,
        *args,
        set_modo_fn=None,
        set_porcentaje_fn=None,
        get_modo_fn=None,
        get_porcentaje_fn=None,
        proyeccion_fn=None,
        estilo="plano",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.set_modo_fn = set_modo_fn
        self.set_porcentaje_fn = set_porcentaje_fn
        self.get_modo = get_modo_fn or (lambda it: it.modo_costos)
        self.get_porcentaje = get_porcentaje_fn or (lambda it: getattr(it, "porcentaje_costo", 0))
        self.proyeccion_fn = proyeccion_fn
        self.estilo = estilo

    # ----------------------------------------------------------- dimensiones

    def columnCount(self, parent=None):
        # Nombre + Modo + % + 12 meses + Total (+ % Fact opcional)
        return 16 + (1 if self.col_porcentaje is not None else 0)

    # --------------------------------------------------------------- valores

    def valores_normalizados(self, item):
        valores = self.get_valores(item) or []
        return normalizar_largo_12(list(valores))

    def _proyectados(self, item):
        if self.proyeccion_fn is None or self.empresa is None:
            return [0.0] * 12
        proy = self.proyeccion_fn(self.empresa, item) or []
        return list(proy) + [0] * (12 - len(proy))

    def _valor_celda(self, item, mes):
        """Valor numérico que se muestra en la celda (overlay-aware)."""
        reales = self.valores_normalizados(item)
        v = reales[mes]
        if self.estilo == "overlay" and not v:
            return self._proyectados(item)[mes]
        return v

    def _total_fila(self, item):
        return sum(self._valor_celda(item, m) for m in range(12))

    def _valor_anual_para_porcentaje(self, row):
        return self._total_fila(self.items[row])

    def _mes_limite(self):
        """Para el estilo 'input': hasta qué mes corresponde cargar (futuros tenues)."""
        hoy = datetime.date.today()
        anio = getattr(self.empresa, "anio_base", hoy.year) if self.empresa else hoy.year
        if anio < hoy.year:
            return 12
        if anio == hoy.year:
            return hoy.month
        return 0

    # --------------------------------------------------------------- headers

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole or orientation != Qt.Horizontal:
            return None
        if section == self.COL_NOMBRE:
            return self.nombre_columna_0
        if section == self.COL_MODO:
            return "Modo"
        if section == self.COL_PCT_COSTO:
            return "% Costo"
        if section == self.COL_TOTAL:
            return "Total"
        if section == self.col_porcentaje:
            return "% Fact."
        
        meses = MESES_NOMBRES
        return meses[section - self.COL_MES_INI]

    # ------------------------------------------------------------------ data

    def data(self, index, role):
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()

        if self.es_fila_total(row):
            return self._data_total(col, role)

        item = self.items[row]

        if col == self.COL_NOMBRE:
            if role == Qt.DisplayRole:
                return self.get_nombre(item)
            if role == Qt.EditRole and self.set_nombre:
                return self.get_nombre(item)
            return None

        if col == self.COL_MODO:
            return self._data_modo(item, role)

        if col == self.COL_PCT_COSTO:
            return self._data_pct_costo(item, role)

        if col == self.COL_TOTAL:
            if role == Qt.DisplayRole:
                return formatear_monto(self._total_fila(item))
            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter
            return None

        if col == self.col_porcentaje:
            if role == Qt.DisplayRole:
                fact = self._facturacion_total()
                anual = self._total_fila(item)
                return f"{(anual / fact * 100) if fact else 0:.1f}%"
            if role == Qt.TextAlignmentRole:
                return Qt.AlignRight | Qt.AlignVCenter
            return None

        # Meses
        return self._data_mes(item, col - self.COL_MES_INI, role)

    def _data_modo(self, item, role):
        if role == Qt.DisplayRole:
            return "% sobre ventas" if self.get_modo(item) == "porcentaje" else "Mes a mes"
        if role == Qt.EditRole:
            return self.get_modo(item)
        return None

    def _data_pct_costo(self, item, role):
        es_porcentaje = self.get_modo(item) == "porcentaje"
        if role == Qt.DisplayRole:
            return f"{self.get_porcentaje(item):.2f}%" if es_porcentaje else "—"
        if role == Qt.EditRole:
            return self.get_porcentaje(item)
        if role == Qt.TextAlignmentRole:
            return Qt.AlignRight | Qt.AlignVCenter
        if not es_porcentaje and role == Qt.BackgroundRole:
            return QBrush(QColor(tema.c["superficie_alt"]))
        if not es_porcentaje and role == Qt.ForegroundRole:
            return QBrush(QColor(tema.c["texto_ter"]))
        return None

    def _data_mes(self, item, mes, role):
        if role == Qt.TextAlignmentRole:
            return Qt.AlignRight | Qt.AlignVCenter

        modo = self.get_modo(item)
        reales = self.valores_normalizados(item)
        v_real = reales[mes]

        # OVERLAY (presupuesto real): el dato REAL va en rojo y la PROYECCIÓN en gris,
        # tanto en modo "mes a mes" como en "% sobre ventas". En % el costo real es el
        # derivado de las ventas reales cargadas (0 en meses aún no sucedidos → proyección).
        if self.estilo == "overlay":
            es_fallback = not v_real
            val = self._proyectados(item)[mes] if es_fallback else v_real
            if role == Qt.DisplayRole:
                return formatear_monto(val)
            if role == Qt.EditRole:
                return v_real
            if role == Qt.ForegroundRole:
                return QBrush(QColor(tema.c["texto_ter"])) if es_fallback else QBrush(QColor(tema.c["peligro"]))
            if role == Qt.FontRole:
                f = QFont()
                f.setBold(not es_fallback)
                return f
            return None

        # MODO % (fuera de overlay, p. ej. Carga): valor derivado, no editable, apagado
        if modo == "porcentaje":
            if role == Qt.DisplayRole:
                return formatear_monto(self._valor_celda(item, mes))
            if role == Qt.BackgroundRole:
                return QBrush(QColor(tema.c["superficie_alt"]))
            if role == Qt.ForegroundRole:
                return QBrush(QColor(tema.c["texto_ter"]))
            return None

        if self.estilo == "input":
            cargado = bool(v_real)
            es_futuro = (mes + 1) > self._mes_limite()
            if role == Qt.DisplayRole:
                return formatear_monto(v_real) if cargado else ""
            if role == Qt.EditRole:
                return v_real if cargado else 0.0
            if role == Qt.ForegroundRole and cargado:
                return QBrush(QColor(tema.c["peligro"]))
            if role == Qt.FontRole and cargado:
                f = QFont()
                f.setBold(True)
                return f
            if role == Qt.BackgroundRole and es_futuro and not cargado:
                return QBrush(QColor(tema.c["superficie_alt"]))
            return None

        # estilo "plano"
        if role == Qt.DisplayRole:
            return formatear_monto(v_real)
        if role == Qt.EditRole:
            return v_real
        return None

    def _data_total(self, col, role):
        if role == Qt.FontRole:
            f = QFont()
            f.setBold(True)
            return f
        if role == Qt.BackgroundRole:
            return QBrush(QColor(tema.c["superficie_alt"]))
        if role == Qt.TextAlignmentRole:
            return Qt.AlignRight | Qt.AlignVCenter

        if role != Qt.DisplayRole:
            return None

        if col == self.COL_NOMBRE:
            return "TOTAL"
        if col in (self.COL_MODO, self.COL_PCT_COSTO):
            return ""
        if col == self.COL_TOTAL:
            return formatear_monto(sum(self._total_fila(it) for it in self.items))
        if col == self.col_porcentaje:
            fact = self._facturacion_total()
            anual = sum(self._total_fila(it) for it in self.items)
            return f"{(anual / fact * 100) if fact else 0:.1f}%"
        mes = col - self.COL_MES_INI
        return formatear_monto(sum(self._valor_celda(it, mes) for it in self.items))

    # ----------------------------------------------------------------- flags

    def flags(self, index):
        row = index.row()
        col = index.column()

        if self.es_fila_total(row):
            return Qt.ItemIsEnabled

        item = self.items[row]
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable

        if col == self.COL_MODO:
            return base | Qt.ItemIsEditable

        if col == self.COL_PCT_COSTO:
            if self.get_modo(item) == "porcentaje":
                return base | Qt.ItemIsEditable
            return Qt.ItemIsEnabled

        if self.COL_MES_INI <= col <= self.COL_MES_FIN:
            if self.get_modo(item) == "manual":
                return base | Qt.ItemIsEditable
            return base

        if col == self.COL_NOMBRE and self.set_nombre:
            return base | Qt.ItemIsEditable

        # Total, % Fact: solo lectura
        return base

    # --------------------------------------------------------------- setData

    def setData(self, index, value, role):
        if role != Qt.EditRole or self.empresa is None:
            return False

        row = index.row()
        col = index.column()
        item = self.items[row]

        if col == self.COL_NOMBRE:
            nombre = str(value).strip()
            if nombre and self.set_nombre:
                self.set_nombre(self.empresa, item, nombre)
            return bool(nombre)

        if col == self.COL_MODO:
            if self.set_modo_fn:
                self.set_modo_fn(self.empresa, item, value)
            self.dataChanged.emit(self.index(row, 0), self.index(row, self.columnCount() - 1))
            return True

        if col == self.COL_PCT_COSTO:
            try:
                porcentaje = float(value)
            except (ValueError, TypeError):
                return False
            if self.set_porcentaje_fn:
                self.set_porcentaje_fn(self.empresa, item, porcentaje)
            self.dataChanged.emit(self.index(row, 0), self.index(row, self.columnCount() - 1))
            return True

        if self.COL_MES_INI <= col <= self.COL_MES_FIN:
            if self.get_modo(item) != "manual":
                return False
            try:
                nuevo = float(value)
            except (ValueError, TypeError):
                return False
            mes = col - self.COL_MES_INI
            if self.set_valor:
                self.set_valor(self.empresa, item, mes, nuevo)
            self.dataChanged.emit(index, index)
            self.dataChanged.emit(self.index(row, self.COL_TOTAL), self.index(row, self.columnCount() - 1))
            return True

        return False
