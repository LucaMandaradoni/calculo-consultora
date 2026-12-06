from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTableView,
    QPushButton,
    QHBoxLayout,
    QFrame,
    QHeaderView,
    QInputDialog,
    QDoubleSpinBox,
    QMessageBox,
)
from PySide6.QtCore import Qt
from ui.tablas.inflacion import TablaElementosRubroModel
from ui.helpers.tema import tema
from ui.helpers.escala import escala


class WidgetRubro(QFrame):
    """Tarjeta de rubro COLAPSABLE: cabecera siempre visible (nombre, inflación,
    incidencia) y cuerpo desplegable con la tabla de elementos y sus acciones."""

    def __init__(self, controller, rubro, empresa, expandido=False, on_toggle=None):
        super().__init__()

        self.controller = controller
        self.rubro = rubro
        self.empresa = empresa
        self._expandido = expandido
        self._on_toggle = on_toggle

        self.setObjectName("CardRubro")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(0)

        # ---------------- Cabecera ----------------
        self.header = QWidget()
        header = QHBoxLayout(self.header)
        header.setContentsMargins(12, 10, 14, 10)
        header.setSpacing(10)

        self.btn_toggle = QPushButton()
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.setFixedSize(28, 28)
        self.btn_toggle.clicked.connect(self._alternar)

        self.edit_nombre = QLineEdit(rubro.nombre)
        self.edit_nombre.setToolTip("Hacé clic para renombrar el rubro")
        self.edit_nombre.editingFinished.connect(self._guardar_nombre)

        self.lbl_infla = QLabel()

        self.lbl_incidencia = QLabel("Incidencia:")
        self.spin_incidencia = QDoubleSpinBox()
        self.spin_incidencia.setRange(0.0, 100.0)
        self.spin_incidencia.setDecimals(2)
        self.spin_incidencia.setSuffix("%")
        self.spin_incidencia.setValue(rubro.incidencia)
        self.spin_incidencia.setFixedWidth(96)
        self.spin_incidencia.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.spin_incidencia.editingFinished.connect(self._guardar_incidencia)

        self.btn_borrar_rubro = QPushButton("🗑")
        self.btn_borrar_rubro.setToolTip("Eliminar este rubro")
        self.btn_borrar_rubro.setCursor(Qt.PointingHandCursor)
        self.btn_borrar_rubro.setFixedSize(30, 30)
        self.btn_borrar_rubro.clicked.connect(self.eliminar_rubro_ui)

        header.addWidget(self.btn_toggle)
        header.addWidget(self.edit_nombre, stretch=1)
        header.addWidget(self.lbl_infla)
        header.addSpacing(6)
        header.addWidget(self.lbl_incidencia)
        header.addWidget(self.spin_incidencia)
        header.addSpacing(4)
        header.addWidget(self.btn_borrar_rubro)
        layout.addWidget(self.header)

        # ---------------- Cuerpo (desplegable) ----------------
        self.body = QWidget()
        body = QVBoxLayout(self.body)
        body.setContentsMargins(12, 0, 12, 12)
        body.setSpacing(10)

        self.model = TablaElementosRubroModel(controller=controller)
        self.tabla = QTableView()
        self.tabla.setModel(self.model)
        self.tabla.setMinimumHeight(180)
        self.tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabla.resizeRowsToContents()
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.doubleClicked.connect(self._manejar_doble_clic_elemento)
        vh = self.tabla.verticalHeader()
        vh.setVisible(True)
        vh.setFixedWidth(38)
        vh.setDefaultSectionSize(38)
        body.addWidget(self.tabla)

        botones = QHBoxLayout()
        self.btn_agregar = QPushButton("➕  Elemento")
        self.btn_eliminar = QPushButton("🗑  Elemento")
        self.btn_agregar.setCursor(Qt.PointingHandCursor)
        self.btn_eliminar.setCursor(Qt.PointingHandCursor)
        botones.addWidget(self.btn_agregar)
        botones.addWidget(self.btn_eliminar)
        body.addLayout(botones)

        layout.addWidget(self.body)

        self.btn_agregar.clicked.connect(self.crear_elemento_ui)
        self.btn_eliminar.clicked.connect(self.eliminar_elemento_ui)

        self.body.setVisible(self._expandido)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    # ---- colapsar / expandir ----

    def _alternar(self):
        self._expandido = not self._expandido
        self.body.setVisible(self._expandido)
        self._actualizar_chevron()
        if self._on_toggle:
            self._on_toggle(self.rubro.id, self._expandido)

    def _actualizar_chevron(self):
        # Emojis de flechita: 🔼 para cerrar (expandido) / 🔽 para abrir (colapsado).
        self.btn_toggle.setText("🔼" if self._expandido else "🔽")

    # ---- tema ----

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #CardRubro {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.btn_toggle.setStyleSheet(
            f"QPushButton {{ border: none; background: transparent; border-radius: 8px; "
            f"font-size: {escala.px(13)}px; padding: 0; }}"
            f"QPushButton:hover {{ background: {c['hover']}; }}"
        )
        self._actualizar_chevron()
        self.edit_nombre.setStyleSheet(f"""
            QLineEdit {{
                font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};
                border: 1px solid transparent; border-radius: 6px;
                padding: 3px 6px; background: transparent;
            }}
            QLineEdit:hover {{ border: 1px solid {c['borde']}; background: {c['superficie_alt']}; }}
            QLineEdit:focus {{ border: 1px solid {c['primario']}; background: {c['input_bg']}; }}
        """)
        self.lbl_infla.setStyleSheet(
            f"color: {c['primario']}; font-size: {escala.px(13)}px; font-weight: 700; "
            f"background: {c['primario_suave']}; border-radius: 8px; padding: 4px 10px;"
        )
        self.lbl_incidencia.setStyleSheet(f"font-size: {escala.px(13)}px; color: {c['texto_sec']};")
        self.btn_borrar_rubro.setStyleSheet(f"""
            QPushButton {{ border: 1px solid {c['borde']}; border-radius: 8px;
                background: {c['superficie']}; font-size: {escala.px(14)}px; padding: 0; }}
            QPushButton:hover {{ background: {c['peligro_suave']}; border-color: {c['peligro']}; }}
        """)
        self.spin_incidencia.setStyleSheet(f"""
            QDoubleSpinBox {{
                border: 1px solid {c['borde']}; border-radius: 6px;
                padding: 4px 8px; font-size: {escala.px(13)}px;
                background: {c['input_bg']}; color: {c['texto']};
            }}
            QDoubleSpinBox:focus {{ border: 1px solid {c['primario']}; }}
        """)
        self.tabla.setStyleSheet(f"""
            QHeaderView::section:vertical {{
                padding: 2px 4px; background: {c['superficie_alt']};
                color: {c['texto_ter']}; font-weight: 600;
                border: none; border-right: 1px solid {c['borde_suave']};
            }}
        """)
        self.btn_agregar.setStyleSheet(f"""
            QPushButton {{ background: {c['exito_suave']}; color: {c['exito']};
                border: 1px solid {c['exito']}; border-radius: 8px; padding: 7px 12px; font-weight: 600; }}
            QPushButton:hover {{ background: {c['exito']}; color: #ffffff; }}
        """)
        self.btn_eliminar.setStyleSheet(f"""
            QPushButton {{ background: {c['peligro_suave']}; color: {c['peligro']};
                border: 1px solid {c['peligro']}; border-radius: 8px; padding: 7px 12px; font-weight: 600; }}
            QPushButton:hover {{ background: {c['peligro']}; color: #ffffff; }}
        """)

    # ---- datos ----

    def refrescar(self):
        self.model.actualizar_rubro(self.rubro)

        filas = len(self.rubro.elementos)
        altura_header = self.tabla.horizontalHeader().height()
        altura_fila = self.tabla.verticalHeader().defaultSectionSize()
        altura_total = altura_header + (filas * altura_fila) + 20
        self.tabla.setMinimumHeight(max(120, altura_total))

        self.lbl_infla.setText(f"Inflación: {self.rubro.inflacion_del_rubro():.2f}%".replace(".", ","))

    def _guardar_incidencia(self):
        nueva = self.spin_incidencia.value()
        if nueva != self.rubro.incidencia:
            self.controller.actualizar_incidencia_rubro(
                self.empresa.id, self.rubro.id, nueva
            )

    def _guardar_nombre(self):
        nuevo = self.edit_nombre.text().strip()
        if nuevo and nuevo != self.rubro.nombre:
            self.controller.renombrar_item(self.rubro.id, nuevo, self.empresa, self.empresa.rubros)

    def crear_elemento_ui(self):
        # Los diálogos se parentan a la ventana principal (no a este widget), porque
        # este QFrame tiene stylesheet propio y el diálogo lo heredaría (fondo negro).
        nombre, ok = QInputDialog.getText(self.window(), "Nuevo Elemento", "Nombre:")
        if ok and nombre:
            self.controller.crear_elemento(self.empresa, self.rubro.id, nombre, 0.0, 0.0, 0.0)

    def eliminar_rubro_ui(self):
        confirmacion = QMessageBox.question(
            self.window(), "Eliminar rubro",
            f"¿Eliminar el rubro «{self.rubro.nombre}» y todos sus elementos?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirmacion == QMessageBox.Yes:
            self.controller.eliminar_de_empresa(self.empresa.id, "rubros", self.rubro.id)

    def _manejar_doble_clic_elemento(self, index):
        if index.column() != 0:
            return
        elemento = self.rubro.elementos[index.row()]
        nombre_actual = elemento.nombre
        nombre, ok = QInputDialog.getText(
            self.window(), "Renombrar Elemento", "Nuevo nombre:", text=nombre_actual
        )
        if ok and nombre and nombre != nombre_actual:
            self.controller.renombrar_elemento(self.empresa, self.rubro.id, elemento.id, nombre)

    def eliminar_elemento_ui(self):
        index = self.tabla.currentIndex()
        if not index.isValid():
            QMessageBox.information(self.window(), "Eliminar elemento", "Seleccioná un elemento de la tabla primero.")
            return
        elemento = self.rubro.elementos[index.row()]
        confirmacion = QMessageBox.question(
            self.window(), "Eliminar elemento", f"¿Eliminar «{elemento.nombre}»?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if confirmacion == QMessageBox.Yes:
            self.controller.eliminar_elemento(self.rubro.id, elemento.id, self.empresa.id)
