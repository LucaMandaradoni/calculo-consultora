from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QSize
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QTableView,
    QPushButton,
    QScrollArea,
    QInputDialog,
    QMessageBox,
)

from ui.widgets.widget_rubro import WidgetRubro
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.helpers.escala import escala


class _ResumenModel(QAbstractTableModel):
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
                return f"{rubro.incidencia:.2f} %".replace(".", ",")
            if col == 2:
                return f"{rubro.inflacion_del_rubro():.2f} %".replace(".", ",")
            if col == 3:
                return f"{rubro.aporte_ponderado():.2f} %".replace(".", ",")

        if role == Qt.TextAlignmentRole:
            if col == 0:
                return Qt.AlignLeft | Qt.AlignVCenter
            return Qt.AlignCenter

        if role == Qt.ForegroundRole and col == 3:
            if rubro.aporte_ponderado() > 0:
                return QBrush(QColor(tema.c["primario"]))
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable


class PanelResumenInflacion(QFrame):
    """Panel fijo (arriba) con el cálculo ponderado y el total resultante."""

    def __init__(self):
        super().__init__()
        self.setObjectName("PanelResumen")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        self.lbl_titulo = QLabel("Resumen — Inflación Total del Rubro")
        layout.addWidget(self.lbl_titulo)

        self.lbl_desc = QLabel(
            "Aporte ponderado = Incidencia del rubro × Inflación del rubro. "
            "La suma de todos los aportes es la inflación que se usa en la proyección."
        )
        self.lbl_desc.setWordWrap(True)
        layout.addWidget(self.lbl_desc)

        self.model = _ResumenModel()
        self.tabla = QTableView()
        self.tabla.setModel(self.model)
        self._ajustador = hacer_tabla_proporcional(self.tabla)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setEditTriggers(QTableView.NoEditTriggers)
        self.tabla.setSelectionMode(QTableView.NoSelection)
        self.tabla.setFixedHeight(140)
        layout.addWidget(self.tabla)

        fila_total = QHBoxLayout()
        fila_total.addStretch()
        self.lbl_total_text = QLabel("Inflación total del rubro:")
        fila_total.addWidget(self.lbl_total_text)
        self.lbl_total_valor = QLabel("— %")
        fila_total.addWidget(self.lbl_total_valor)
        layout.addLayout(fila_total)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #PanelResumen {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.lbl_titulo.setStyleSheet(f"font-weight: 700; font-size: {escala.px(14)}px; color: {c['texto']};")
        self.lbl_desc.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(11)}px;")
        self.lbl_total_text.setStyleSheet(f"font-weight: 600; font-size: {escala.px(13)}px; color: {c['texto']};")
        self.lbl_total_valor.setStyleSheet(
            f"font-weight: 700; font-size: {escala.px(20)}px; color: {c['primario']}; padding-left: 8px;"
        )
        self.tabla.setStyleSheet(f"""
            QTableView {{ border: none; gridline-color: {c['borde_suave']};
                font-size: {escala.px(13)}px; background: {c['superficie']}; color: {c['texto']}; }}
            QHeaderView::section {{ background: {c['superficie_alt']}; color: {c['texto_sec']};
                font-weight: 600; font-size: {escala.px(12)}px; padding: 6px; border: none;
                border-bottom: 1px solid {c['borde']}; }}
        """)
        self._ajustar_alto_tabla()

    def _ajustar_alto_tabla(self):
        px = escala.px
        self.tabla.verticalHeader().setDefaultSectionSize(px(28))
        encabezado = self.tabla.horizontalHeader()
        encabezado.ensurePolished()
        altura = encabezado.sizeHint().height() + self.model.rowCount() * px(28) + 8
        self.tabla.setFixedHeight(min(max(60, altura), px(230)))
        self._ajustador.programar()

    def refrescar(self, rubros):
        self.model.actualizar(rubros)
        self._ajustar_alto_tabla()
        total = sum(r.aporte_ponderado() for r in rubros)
        self.lbl_total_valor.setText(f"{total:.2f} %".replace(".", ","))


class TabInflacionRubro(QWidget):

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None
        self._expandidos = set()   # ids de rubros abiertos (se preserva entre refrescos)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        # Encabezado
        encabezado = QHBoxLayout()
        self.titulo = QLabel("Inflación del Rubro")
        encabezado.addWidget(self.titulo)
        self.btn_ayuda = QPushButton("❓  ¿Qué es esto?")
        self.btn_ayuda.setCursor(Qt.PointingHandCursor)
        self.btn_ayuda.clicked.connect(self.mostrar_ayuda)
        encabezado.addStretch()
        encabezado.addWidget(self.btn_ayuda)
        layout.addLayout(encabezado)

        # Aviso: con la inflación de la consultora, esta pestaña no se usa.
        self.lbl_aviso_consultora = QLabel()
        self.lbl_aviso_consultora.setWordWrap(True)
        self.lbl_aviso_consultora.hide()
        layout.addWidget(self.lbl_aviso_consultora)

        # Resumen (arriba, fijo)
        self.panel_resumen = PanelResumenInflacion()
        layout.addWidget(self.panel_resumen)

        # Lista de rubros colapsables
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)
        self.scroll_area.viewport().setAutoFillBackground(False)
        self.contenedor = QWidget()
        self.contenedor.setObjectName("ContRubros")
        self.contenedor.setAutoFillBackground(False)
        self.layout_rubros = QVBoxLayout(self.contenedor)
        self.layout_rubros.setSpacing(10)
        self.layout_rubros.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.contenedor)
        layout.addWidget(self.scroll_area, stretch=1)

        # Botón crear rubro (debajo de la lista)
        self.btn_crear_rubro = QPushButton("➕  Agregar rubro")
        self.btn_crear_rubro.setCursor(Qt.PointingHandCursor)
        self.btn_crear_rubro.clicked.connect(self.crear_rubro_ui)
        layout.addWidget(self.btn_crear_rubro)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        self.scroll_area.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
        )
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        self.scroll_area.setMinimumHeight(escala.px(120))
        self.contenedor.setStyleSheet("#ContRubros { background: transparent; }")
        self.lbl_aviso_consultora.setStyleSheet(
            f"background: {c['primario_suave']}; color: {c['primario']}; border-radius: 10px; "
            f"padding: 8px 12px; font-weight: 600; font-size: {escala.px(12)}px;")
        self.titulo.setStyleSheet(f"font-size: {escala.px(20)}px; font-weight: 800; color: {c['texto']};")
        self.btn_ayuda.setStyleSheet(f"""
            QPushButton {{ background: {c['primario_suave']}; color: {c['primario']};
                border: 1px solid {c['primario']}; border-radius: 8px;
                padding: 8px 14px; font-weight: 600; font-size: {escala.px(13)}px; }}
            QPushButton:hover {{ background: {c['primario']}; color: #ffffff; }}
        """)
        self.btn_crear_rubro.setStyleSheet(f"""
            QPushButton {{ background: {c['exito_suave']}; color: {c['exito']};
                border: 1px solid {c['exito']}; border-radius: 10px;
                padding: 11px 16px; font-weight: 700; font-size: {escala.px(14)}px; }}
            QPushButton:hover {{ background: {c['exito']}; color: #ffffff; }}
        """)

    def _pintar_aviso_consultora(self, empresa):
        if empresa.modo_inflacion_rubro != "consultora":
            self.lbl_aviso_consultora.hide()
            return
        valor = f"{empresa.inflacion_rubro_consultora:.2f} %".replace(".", ",")
        self.lbl_aviso_consultora.setText(
            f"🔒 La proyección usa la inflación del rubro «{empresa.rubro_actividad}» que "
            f"carga la consultora ({valor}). Lo que se calcule acá no se aplica. "
            "Para usar este cálculo, elegí «Calculada» en Proyección Económica.")
        self.lbl_aviso_consultora.show()

    def _set_expandido(self, rubro_id, expandido):
        if expandido:
            self._expandidos.add(rubro_id)
        else:
            self._expandidos.discard(rubro_id)

    def refrescar(self, empresa):
        self.empresa = empresa
        self._pintar_aviso_consultora(empresa)
        self.panel_resumen.refrescar(empresa.rubros)

        while self.layout_rubros.count():
            item = self.layout_rubros.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for rubro in empresa.rubros:
            widget = WidgetRubro(
                self.controller, rubro, empresa,
                expandido=(rubro.id in self._expandidos),
                on_toggle=self._set_expandido,
            )
            self.layout_rubros.addWidget(widget)
            widget.refrescar()

        self.layout_rubros.addStretch()

    def crear_rubro_ui(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self, "Nuevo Rubro", "Nombre:")
        if ok and nombre:
            self.controller.crear_rubro(self.empresa.id, nombre, 0.0)

    def mostrar_ayuda(self):
        QMessageBox.information(
            self,
            "¿Qué es la inflación del rubro?",
            "La inflación del rubro mide cuánto aumentaron, en promedio, los costos "
            "de tu actividad durante el año. Es el número que después se usa para "
            "proyectar las ventas y los costos del año que viene.\n\n"
            "CÓMO COMPLETARLO (es simple):\n\n"
            "1)  Creá un rubro por cada grupo de costos (por ejemplo «Materias primas»).\n\n"
            "2)  Dentro de cada rubro, agregá sus elementos (materia prima, sueldos, "
            "alquiler, etc.) y para cada uno cargá:\n"
            "      •  Incidencia %: cuánto pesa ese elemento dentro del costo.\n"
            "      •  Costo Enero y Costo Diciembre: el precio al principio y al final del año.\n\n"
            "3)  Indicá la «Incidencia del rubro»: cuánto representa ese rubro sobre el costo total.\n\n"
            "La app calcula sola cuánto subió cada cosa y te muestra arriba la "
            "INFLACIÓN TOTAL DEL RUBRO.\n\n"
            "💡 Tip: hacé clic en la flecha para desplegar cada rubro y cargar sus datos."
        )
