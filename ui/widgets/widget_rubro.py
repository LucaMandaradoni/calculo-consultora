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
    QMessageBox
)
from PySide6.QtCore import Qt
from ui.tablas.inflacion import TablaElementosRubroModel


class WidgetRubro(QFrame):

    def __init__(self, controller, rubro, empresa):
        super().__init__()

        self.controller = controller
        self.rubro = rubro
        self.empresa = empresa

        self.setFrameShape(QFrame.StyledPanel)

        self.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #dfe3e8;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self)

        # — Encabezado: nombre editable + spinbox incidencia
        header = QHBoxLayout()

        self.edit_nombre = QLineEdit(rubro.nombre)
        self.edit_nombre.setToolTip("Hacé clic para renombrar el rubro")
        self.edit_nombre.setStyleSheet("""
            QLineEdit {
                font-size: 16px;
                font-weight: bold;
                border: 1px solid transparent;
                border-radius: 6px;
                padding: 3px 6px;
                background: transparent;
            }
            QLineEdit:hover { border: 1px solid #e2e8f0; background: #f8fafc; }
            QLineEdit:focus { border: 1px solid #2563eb; background: white; }
        """)
        self.edit_nombre.editingFinished.connect(self._guardar_nombre)

        lbl_incidencia = QLabel("Incidencia del rubro:")
        lbl_incidencia.setStyleSheet("font-size:13px; color:#64748b;")

        self.spin_incidencia = QDoubleSpinBox()
        self.spin_incidencia.setRange(0.0, 100.0)
        self.spin_incidencia.setDecimals(2)
        self.spin_incidencia.setSuffix("%")
        self.spin_incidencia.setValue(rubro.incidencia)
        self.spin_incidencia.setFixedWidth(110)
        self.spin_incidencia.setStyleSheet("""
            QDoubleSpinBox {
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
            }
        """)
        self.spin_incidencia.editingFinished.connect(self._guardar_incidencia)

        header.addWidget(self.edit_nombre, stretch=1)
        header.addStretch()
        header.addWidget(lbl_incidencia)
        header.addWidget(self.spin_incidencia)

        layout.addLayout(header)

        # — Tabla de elementos
        self.model = TablaElementosRubroModel(controller=controller)

        self.tabla = QTableView()
        self.tabla.setModel(self.model)
        self.tabla.setMinimumHeight(220)
        self.tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabla.resizeRowsToContents()
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.doubleClicked.connect(self._manejar_doble_clic_elemento)

        # Numeración de filas (1,2,3...) con ancho suficiente para que no se corte
        vh = self.tabla.verticalHeader()
        vh.setVisible(True)
        vh.setFixedWidth(38)
        vh.setDefaultSectionSize(38)
        self.tabla.setStyleSheet("""
            QHeaderView::section:vertical {
                padding: 2px 4px;
                background: #f8fafc;
                color: #94a3b8;
                font-weight: 600;
                border: none;
                border-right: 1px solid #eef2f7;
            }
        """)

        layout.addWidget(self.tabla)

        # — Inflación calculada
        self.label_total = QLabel()
        layout.addWidget(self.label_total)

        # — Botones
        botones = QHBoxLayout()

        self.btn_agregar = QPushButton("+ Elemento")
        self.btn_eliminar = QPushButton("- Elemento")

        botones.addWidget(self.btn_agregar)
        botones.addWidget(self.btn_eliminar)

        layout.addLayout(botones)

        self.btn_agregar.clicked.connect(self.crear_elemento_ui)
        self.btn_eliminar.clicked.connect(self.eliminar_elemento_ui)

    def refrescar(self):
        self.model.actualizar_rubro(self.rubro)

        filas = len(self.rubro.elementos)
        altura_header = self.tabla.horizontalHeader().height()
        altura_fila = self.tabla.verticalHeader().defaultSectionSize()
        altura_total = altura_header + (filas * altura_fila) + 20

        self.tabla.setMinimumHeight(max(120, altura_total))

        self.label_total.setText(
            f"Inflación del rubro: {self.rubro.inflacion_del_rubro():.2f}%"
        )

    def _guardar_incidencia(self):
        nueva = self.spin_incidencia.value()
        if nueva != self.rubro.incidencia:
            self.controller.actualizar_incidencia_rubro(
                self.empresa.id,
                self.rubro.id,
                nueva
            )


    def _guardar_nombre(self):
        nuevo = self.edit_nombre.text().strip()
        if nuevo and nuevo != self.rubro.nombre:
            self.controller.renombrar_item(self.rubro.id, nuevo, self.empresa, self.empresa.rubros)


    def crear_elemento_ui(self):
        nombre, ok = QInputDialog.getText(self, "Nuevo Elemento", "Nombre:")
        if ok and nombre:
            self.controller.crear_elemento(self.empresa, self.rubro.id, nombre, 0.0, 0.0, 0.0)

    def _manejar_doble_clic_elemento(self, index):
        if index.column() != 0:
            return

        elemento = self.rubro.elementos[index.row()]
        nombre_actual = elemento.nombre

        nombre, ok = QInputDialog.getText(
            self,
            "Renombrar Elemento",
            "Nuevo nombre:",
            text=nombre_actual
        )

        if ok and nombre and nombre != nombre_actual:
            self.controller.renombrar_elemento(self.empresa, self.rubro.id, elemento.id, nombre)

    def eliminar_elemento_ui(self):
        index = self.tabla.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Eliminar elemento", "Seleccioná un elemento de la tabla primero.")
            return

        elemento = self.rubro.elementos[index.row()]

        confirmacion = QMessageBox.question(
            self,
            "Eliminar elemento",
            f"¿Eliminar «{elemento.nombre}»?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirmacion == QMessageBox.Yes:
            self.controller.eliminar_elemento(self.rubro.id, elemento.id, self.empresa.id)
