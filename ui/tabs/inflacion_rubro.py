from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QFont, QColor, QBrush
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QTableView,
    QHeaderView,
    QPushButton,
    QScrollArea,
    QInputDialog,
)

from ui.widgets.widget_rubro import WidgetRubro
from ui.helpers.estilos import (
    COLOR_PRIMARIO,
    COLOR_BORDE,
    COLOR_BLANCO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_EXITO,
)


class _ResumenModel(QAbstractTableModel):
    """
    Tabla de resumen: una fila por rubro.
    Columnas: Rubro | Incidencia % | Inflación del Rubro % | Aporte ponderado %
    """

    HEADERS = ["Rubro", "Incidencia", "Inflación del rubro", "Aporte ponderado"]

    def __init__(self):
        super().__init__()
        self.rubros = []

    def actualizar(self, rubros):
        self.beginResetModel()
        self.rubros = list(rubros)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.rubros)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None

        row, col = index.row(), index.column()
        rubro = self.rubros[row]

        if role == Qt.DisplayRole:
            if col == 0:
                return rubro.nombre
            if col == 1:
                return f"{rubro.incidencia:.2f} %"
            if col == 2:
                return f"{rubro.inflacion_del_rubro():.2f} %"
            if col == 3:
                return f"{rubro.aporte_ponderado():.2f} %"

        if role == Qt.TextAlignmentRole:
            if col == 0:
                return Qt.AlignLeft | Qt.AlignVCenter
            return Qt.AlignCenter

        if role == Qt.ForegroundRole:
            if col == 3:
                ap = rubro.aporte_ponderado()
                if ap > 0:
                    return QBrush(QColor(COLOR_PRIMARIO))

        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable


class PanelResumenInflacion(QFrame):
    """
    Panel fijo en la parte superior de la tab que muestra el cálculo
    ponderado de inflación por rubro y el total resultante.
    """

    def __init__(self):
        super().__init__()
        self.setObjectName("PanelResumen")
        self.setStyleSheet(f"""
            #PanelResumen {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # Título
        lbl_titulo = QLabel("Resumen — Inflación Total del Rubro")
        lbl_titulo.setStyleSheet("font-weight: 700; font-size: 14px;")
        layout.addWidget(lbl_titulo)

        lbl_desc = QLabel(
            "Aporte ponderado = Incidencia del rubro × Inflación del rubro. "
            "La suma de todos los aportes es la inflación que se usa en la proyección."
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px;"
        )
        layout.addWidget(lbl_desc)

        self.model = _ResumenModel()
        self.tabla = QTableView()
        self.tabla.setModel(self.model)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setEditTriggers(QTableView.NoEditTriggers)
        self.tabla.setSelectionMode(QTableView.NoSelection)
        self.tabla.setFixedHeight(140)
        self.tabla.setStyleSheet("""
            QTableView {
                border: none;
                gridline-color: #f1f5f9;
                font-size: 13px;
            }
            QHeaderView::section {
                background: #f8fafc;
                font-weight: 600;
                font-size: 12px;
                padding: 6px;
                border: none;
                border-bottom: 1px solid #e2e8f0;
            }
        """)
        layout.addWidget(self.tabla)

        # Label de resultado total
        fila_total = QHBoxLayout()
        fila_total.addStretch()

        lbl_total_text = QLabel("Inflación total del rubro:")
        lbl_total_text.setStyleSheet(
            "font-weight: 600; font-size: 13px;"
        )
        fila_total.addWidget(lbl_total_text)

        self.lbl_total_valor = QLabel("— %")
        self.lbl_total_valor.setStyleSheet(
            f"font-weight: 700; font-size: 20px; color: {COLOR_PRIMARIO}; padding-left: 8px;"
        )
        fila_total.addWidget(self.lbl_total_valor)
        layout.addLayout(fila_total)

    def refrescar(self, rubros):
        n = len(rubros)
        altura = max(60, 30 + n * 28 + 8)
        self.tabla.setFixedHeight(min(altura, 230))
        self.model.actualizar(rubros)
        total = sum(r.aporte_ponderado() for r in rubros)
        self.lbl_total_valor.setText(f"{total:.2f} %")


class TabInflacionRubro(QWidget):

    def __init__(self, controller):
        super().__init__()

        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        # Panel de resumen (arriba, fijo)
        self.panel_resumen = PanelResumenInflacion()
        layout.addWidget(self.panel_resumen)

        # Botón crear rubro
        self.btn_crear_rubro = QPushButton("+ Crear Rubro")
        layout.addWidget(self.btn_crear_rubro)

        # Scroll con los widgets de cada rubro
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.contenedor = QWidget()
        self.layout_rubros = QVBoxLayout(self.contenedor)
        self.layout_rubros.setSpacing(24)
        self.layout_rubros.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.contenedor)

        layout.addWidget(self.scroll_area)

        self.btn_crear_rubro.clicked.connect(self.crear_rubro_ui)

    def refrescar(self, empresa):
        self.empresa = empresa

        # Actualizar panel resumen
        self.panel_resumen.refrescar(empresa.rubros)

        # Limpiar y recrear widgets de rubros
        while self.layout_rubros.count():
            item = self.layout_rubros.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for rubro in empresa.rubros:
            widget = WidgetRubro(self.controller, rubro, empresa)
            self.layout_rubros.addWidget(widget)
            widget.refrescar()

        self.layout_rubros.addStretch()

    def crear_rubro_ui(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self, "Nuevo Rubro", "Nombre:")
        if ok and nombre:
            self.controller.crear_rubro(self.empresa.id, nombre, 0.0)
