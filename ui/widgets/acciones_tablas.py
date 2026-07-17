from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QPushButton
)
from ui.helpers.tema import tema
from ui.helpers.iconos import icono


class BarraAccionesTabla(QWidget):
    def __init__(self, texto_crear, texto_eliminar):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 10)

        self.btn_crear = QPushButton("  " + texto_crear)
        self.btn_eliminar = QPushButton("  " + texto_eliminar)
        for b in (self.btn_crear, self.btn_eliminar):
            b.setIconSize(QSize(16, 16))

        layout.addWidget(self.btn_crear)
        layout.addWidget(self.btn_eliminar)
        layout.addStretch()

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        comun = "padding: 8px 15px; border-radius: 8px; font-weight: 600;"
        self.btn_crear.setStyleSheet(
            f"QPushButton {{ background: {c['exito_suave']}; color: {c['exito']}; "
            f"border: 1px solid {c['exito']}; {comun} }}"
            f"QPushButton:hover {{ background: {c['exito']}; color: #ffffff; }}"
        )
        self.btn_eliminar.setStyleSheet(
            f"QPushButton {{ background: {c['peligro_suave']}; color: {c['peligro']}; "
            f"border: 1px solid {c['peligro']}; {comun} }}"
            f"QPushButton:hover {{ background: {c['peligro']}; color: #ffffff; }}"
        )
        self.btn_crear.setIcon(icono("mas", c["exito"], 15))
        self.btn_eliminar.setIcon(icono("tacho", c["peligro"], 15))
