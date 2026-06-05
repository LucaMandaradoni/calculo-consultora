from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QScrollArea,
    QInputDialog
)

from ui.widget_rubro import WidgetRubro


class TabInflacionRubro(QWidget):

    def __init__(self, controller):
        super().__init__()

        self.controller = controller

        layout = QVBoxLayout(self)

        self.btn_crear_rubro = QPushButton("+ Crear Rubro")

        layout.addWidget(self.btn_crear_rubro)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        layout.addWidget(self.scroll)

        self.contenedor = QWidget()

        self.layout_rubros = QVBoxLayout(
            self.contenedor
        )
        self.layout_rubros.setSpacing(24)
        self.layout_rubros.setContentsMargins(
            20,
            20,
            20,
            20
        )

        self.scroll.setWidget(
            self.contenedor
        )

        self.btn_crear_rubro.clicked.connect(self.crear_rubro_ui)


    def refrescar(self, empresa):

        self.empresa = empresa

        while self.layout_rubros.count():

            item = self.layout_rubros.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        for rubro in empresa.rubros:

            widget = WidgetRubro(
                self.controller,
                rubro,
                empresa
            )

            self.layout_rubros.addWidget(widget)
            widget.refrescar()

        self.layout_rubros.addStretch()

    def crear_rubro_ui(self):
        empresa_actual = self.empresa

        print("Creando Rubro - empresa: ", empresa_actual.nombre)

        if not empresa_actual: return

        nombre, ok = QInputDialog.getText(self, "Nueva Cuenta Contable", "Nombre:")


        if ok and nombre:
            self.controller.crear_rubro(empresa_actual.id, nombre, 0.0)
