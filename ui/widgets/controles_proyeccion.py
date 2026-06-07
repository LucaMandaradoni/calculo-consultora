import datetime

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QDoubleSpinBox,
    QTableView,
    QHeaderView,
    QFrame,
    QAbstractItemView,
)

from ui.helpers.estilos import (
    COLOR_PRIMARIO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_BORDE,
    COLOR_BLANCO,
)

_ANO_ACTUAL = datetime.date.today().year
_ANO_ANTERIOR = _ANO_ACTUAL - 1

_MESES_CORTOS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                 "Jul", "Ago", "Sep", "Oct", "Nov"]

# Los 13 encabezados (Dic año anterior → Ene…Nov → Dic año actual) se construyen
# dinámicamente a partir del año base de la empresa en TablaInflacionMensualModel._headers.


class TablaInflacionMensualModel(QAbstractTableModel):
    """
    Una fila × 13 columnas (Dic año anterior → Ene…Nov → Dic año actual).
    Col 0 = diciembre del año anterior (semilla para enero proyectado),
    col 1–12 = Ene…Dic. Toda la fila es editable.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 1

    def columnCount(self, parent=QModelIndex()):
        return 13

    def _valor_mensual(self, col):
        if self.empresa is None:
            return 0.0
        if col == 0:
            return self.empresa.inflacion_dic_anterior
        infl = self.empresa.inflaciones_mensuales or [0.0] * 12
        idx = col - 1
        return infl[idx] if idx < len(infl) else 0.0

    def data(self, index, role):
        if not index.isValid() or self.empresa is None:
            return None

        col = index.column()
        valor = self._valor_mensual(col)

        if role == Qt.DisplayRole:
            return f"{valor:.2f}%"

        if role == Qt.EditRole:
            return valor

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.ForegroundRole and valor:
            return QBrush(QColor(COLOR_PRIMARIO))

        return None

    def _headers(self):
        """Encabezados [Dic {anterior}, Ene..Nov, Dic {anio}] según el año base."""
        anio = getattr(self.empresa, "anio_base", _ANO_ACTUAL) if self.empresa else _ANO_ACTUAL
        return [f"Dic {anio - 1}"] + _MESES_CORTOS + [f"Dic {anio}"]

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self._headers()[section]
        return None

    def flags(self, index):
        if self.empresa is None:
            return Qt.ItemIsEnabled
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

    def setData(self, index, value, role=Qt.EditRole):
        if role != Qt.EditRole or self.empresa is None:
            return False
        try:
            valor = float(str(value).replace(",", ".").replace("%", "").strip())
        except ValueError:
            return False

        col = index.column()
        if col == 0:
            self.controller.actualizar_inflacion_dic_anterior(self.empresa, valor)
        else:
            self.controller.actualizar_inflacion_mensual(self.empresa, col - 1, valor)

        self.dataChanged.emit(index, index, [Qt.DisplayRole])
        return True


class SeccionControlesProyeccion(QFrame):
    """
    Panel superior de la tab de proyección: modo de inflación del rubro
    (calculada / manual) + tabla de inflación mensual de 13 meses.
    """

    def __init__(self, controller, on_cambio=None):
        super().__init__()
        self.controller = controller
        self.on_cambio = on_cambio
        self.empresa = None

        self.setObjectName("PanelControles")
        self.setStyleSheet(f"""
            #PanelControles {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        # --- Fila: modo de inflacion del rubro ---
        fila_rubro = QHBoxLayout()
        fila_rubro.setSpacing(10)

        lbl_rubro = QLabel("Inflación del rubro:")
        lbl_rubro.setStyleSheet("font-weight: 600;")

        self.combo_modo = QComboBox()
        self.combo_modo.addItem("Calcular desde la pestaña «Inflación del Rubro»", "calculada")
        self.combo_modo.addItem("Ingresar un valor manual", "manual")
        self.combo_modo.setFixedWidth(330)

        self.spin_manual = QDoubleSpinBox()
        self.spin_manual.setRange(-100.0, 10000.0)
        self.spin_manual.setDecimals(2)
        self.spin_manual.setSuffix(" %")
        self.spin_manual.setFixedWidth(120)

        self.lbl_calculada = QLabel("0.00 %")
        self.lbl_calculada.setStyleSheet(
            f"color: {COLOR_PRIMARIO}; font-weight: 700; font-size: 15px;"
        )

        fila_rubro.addWidget(lbl_rubro)
        fila_rubro.addWidget(self.combo_modo)
        fila_rubro.addWidget(self.spin_manual)
        fila_rubro.addWidget(self.lbl_calculada)
        fila_rubro.addStretch()

        layout.addLayout(fila_rubro)

        # --- Tabla de inflacion mensual (13 columnas) ---
        self.lbl_infl = QLabel(
            f"Inflación mensual  —  {_ANO_ANTERIOR} / {_ANO_ACTUAL}   "
            f"(diciembre del año anterior arranca la proyección de enero)"
        )
        self.lbl_infl.setWordWrap(True)
        self.lbl_infl.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 12px; font-weight: 600;"
        )
        layout.addWidget(self.lbl_infl)

        self.model_infl = TablaInflacionMensualModel(controller)
        self.tabla_infl = QTableView()
        self.tabla_infl.setModel(self.model_infl)
        self.tabla_infl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla_infl.verticalHeader().setVisible(False)
        self.tabla_infl.verticalHeader().setDefaultSectionSize(34)
        # No fijamos una altura "mágica": en Windows el header+fila supera 64px y
        # la fila se ve cortada. La calculamos a partir de las alturas reales.
        self.tabla_infl.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabla_infl.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tabla_infl.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.AnyKeyPressed
            | QAbstractItemView.EditKeyPressed
        )
        layout.addWidget(self.tabla_infl)
        self._ajustar_altura_tabla()

        # Conexiones
        self.combo_modo.currentIndexChanged.connect(self._cambio_modo)
        self.spin_manual.editingFinished.connect(self._cambio_manual)
        self.model_infl.dataChanged.connect(self._notificar_cambio)

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return

        self.combo_modo.blockSignals(True)
        self.spin_manual.blockSignals(True)

        idx = self.combo_modo.findData(empresa.modo_inflacion_rubro)
        if idx >= 0:
            self.combo_modo.setCurrentIndex(idx)

        self.spin_manual.setValue(empresa.inflacion_rubro_manual)

        self.combo_modo.blockSignals(False)
        self.spin_manual.blockSignals(False)

        self.lbl_infl.setText(
            f"Inflación mensual  —  {empresa.anio_base - 1} / {empresa.anio_base}   "
            f"(diciembre del año anterior arranca la proyección de enero)"
        )

        self.model_infl.actualizar_datos(empresa)
        self._ajustar_altura_tabla()
        self._actualizar_visibilidad()

    def _ajustar_altura_tabla(self):
        t = self.tabla_infl
        alto_header = t.horizontalHeader().height()
        base_fila = t.verticalHeader().defaultSectionSize()
        alto_fila = max(t.sizeHintForRow(0), base_fila)
        extra = 2 * t.frameWidth() + 4
        if t.horizontalScrollBar().isVisible():
            extra += t.horizontalScrollBar().sizeHint().height()
        t.setFixedHeight(alto_header + alto_fila + extra)

    def _actualizar_visibilidad(self):
        if self.empresa is None:
            return
        es_manual = self.empresa.modo_inflacion_rubro == "manual"
        self.spin_manual.setVisible(es_manual)
        self.lbl_calculada.setVisible(not es_manual)

        if not es_manual:
            calculada = self.controller.obtener_inflacion_rubro_calculada(self.empresa)
            self.lbl_calculada.setText(f"{calculada:.2f} %")

    def _cambio_modo(self):
        if self.empresa is None:
            return
        modo = self.combo_modo.currentData()
        self.controller.actualizar_modo_inflacion_rubro(self.empresa, modo)
        self._actualizar_visibilidad()
        self._notificar_cambio()

    def _cambio_manual(self):
        if self.empresa is None:
            return
        self.controller.actualizar_inflacion_rubro_manual(
            self.empresa, self.spin_manual.value()
        )
        self._notificar_cambio()

    def _notificar_cambio(self, *args):
        if self.on_cambio:
            self.on_cambio()
