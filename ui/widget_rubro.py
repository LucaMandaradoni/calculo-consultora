from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QTableView,
    QPushButton,
    QHBoxLayout,
    QFrame,
    QHeaderView,
    QInputDialog
)

from ui.tabla_inflacion import TablaElementosRubroModel


class WidgetRubro(QFrame):

    def __init__(self, controller, rubro):
        super().__init__()

        self.controller = controller
        self.rubro = rubro

        self.setFrameShape(QFrame.StyledPanel)

        self.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #dfe3e8;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self)

        titulo = QLabel(
            f"{rubro.nombre} (Incidencia {rubro.incidencia:.2f}%)"
        )

        titulo.setStyleSheet("""
            font-size:16px;
            font-weight:bold;
        """)

        layout.addWidget(titulo)

        self.model = TablaElementosRubroModel()

        self.tabla = QTableView()
        self.tabla.setModel(self.model)

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        layout.addWidget(self.tabla)

        self.label_total = QLabel()

        layout.addWidget(self.label_total)

        botones = QHBoxLayout()

        self.btn_agregar = QPushButton("+ Elemento")
        self.btn_eliminar = QPushButton("- Elemento")

        botones.addWidget(self.btn_agregar)
        botones.addWidget(self.btn_eliminar)

        layout.addLayout(botones)

        

        self.btn_agregar.clicked.connect(self.crear_elemento_ui)

    def refrescar(self):
        
        # print("Refrescando rubro:", self.rubro.nombre)
        self.model.actualizar_rubro(self.rubro)

        self.label_total.setText(
            f"Inflación del rubro: {self.rubro.inflacion_del_rubro():.2f}%"
        )
        

    def crear_elemento_ui(self):
        
        
        print("Creando elemento - rubro: ", self.rubro.nombre)

        

        nombre, ok = QInputDialog.getText(self, "Nueva Cuenta Contable", "Nombre:")

        if ok and nombre:
            self.controller.crear_elemento(self.rubro.id, nombre, 0.0, 0.0, 0.0)
