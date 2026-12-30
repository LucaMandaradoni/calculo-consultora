"""Selector «2026 | 2027» de la barra superior: en qué año se está trabajando."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton

from ui.helpers.tema import tema


class SelectorAnio(QFrame):

    #: Se eligió otro año (True = el siguiente, False = el año en curso).
    cambiado = Signal(bool)

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.grupo = QButtonGroup(self)
        self.boton_en_curso = QPushButton()
        self.boton_siguiente = QPushButton()
        for boton, siguiente in ((self.boton_en_curso, False), (self.boton_siguiente, True)):
            boton.setCheckable(True)
            boton.setCursor(Qt.PointingHandCursor)
            boton.setFocusPolicy(Qt.NoFocus)
            boton.clicked.connect(lambda _c=False, s=siguiente: self.cambiado.emit(s))
            self.grupo.addButton(boton)
            lay.addWidget(boton)
        tema.cambiado.connect(self.aplicar_tema)
        self.aplicar_tema()

    def mostrar(self, anio_en_curso, en_siguiente):
        """Refleja el estado sin avisar que cambió."""
        self.boton_en_curso.setText(str(anio_en_curso))
        self.boton_siguiente.setText(str(anio_en_curso + 1))
        self.boton_en_curso.setToolTip("Año en curso")
        self.boton_siguiente.setToolTip(
            f"Empezar a trabajar en {anio_en_curso + 1} sin cerrar {anio_en_curso}")
        (self.boton_siguiente if en_siguiente else self.boton_en_curso).setChecked(True)

    def aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            QPushButton {{ background: {c['superficie']}; color: {c['texto']};
                border: 1px solid {c['borde']}; padding: 5px 13px;
                font-size: 13px; font-weight: 700; }}
            QPushButton:first-child {{ border-top-left-radius: 10px; border-bottom-left-radius: 10px; }}
            QPushButton:last-child {{ border-top-right-radius: 10px; border-bottom-right-radius: 10px; }}
            QPushButton:hover {{ border-color: {c['primario']}; }}
            QPushButton:checked {{ background: {c['primario']}; color: {c['sobre_primario']};
                border-color: {c['primario']}; }}
        """)
