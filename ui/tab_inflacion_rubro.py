from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QScrollArea
)

from ui.widget_rubro import WidgetRubro


class TabInflacionRubro(QWidget):

    def __init__(self, controller):
        super().__init__()

        self.controller = controller

        layout = QVBoxLayout(self)

        self.btn_crear_rubro = QPushButton(
            "+ Crear Rubro"
        )

        layout.addWidget(self.btn_crear_rubro)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        layout.addWidget(self.scroll)

        self.contenedor = QWidget()

        self.layout_rubros = QVBoxLayout(
            self.contenedor
        )

        self.scroll.setWidget(
            self.contenedor
        )

    def refrescar(self, empresa):

        self.empresa = empresa

        while self.layout_rubros.count():

            item = self.layout_rubros.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        for rubro in empresa.rubros:

            widget = WidgetRubro(
                self.controller,
                rubro
            )

            self.layout_rubros.addWidget(widget)

        self.layout_rubros.addStretch()