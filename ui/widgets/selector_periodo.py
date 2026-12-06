"""Selector «Ene–Jun | Jul–Dic | Año» que va arriba de cada tabla mensual."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton

from ui.helpers.escala import escala
from ui.helpers.periodo import ORDEN, PERIODOS, periodo
from ui.helpers.tema import tema


class SelectorPeriodo(QFrame):

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.grupo = QButtonGroup(self)
        self.botones = {}
        for clave in ORDEN:
            boton = QPushButton(PERIODOS[clave][0])
            boton.setCheckable(True)
            boton.setCursor(Qt.PointingHandCursor)
            boton.setFocusPolicy(Qt.NoFocus)   # se cambia con Ctrl+Shift+← / →
            boton.setToolTip("Meses que muestran las tablas (Ctrl+Shift+← / →)")
            boton.clicked.connect(lambda _c=False, k=clave: periodo.set_clave(k))
            self.grupo.addButton(boton)
            lay.addWidget(boton)
            self.botones[clave] = boton
        periodo.cambiado.connect(self._reflejar)
        tema.cambiado.connect(self.aplicar_tema)
        self._reflejar()
        self.aplicar_tema()

    def _reflejar(self):
        self.botones[periodo.clave].setChecked(True)

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        self.setStyleSheet(f"""
            QPushButton {{ background: {c['superficie']}; color: {c['texto_sec']};
                border: 1px solid {c['borde']}; padding: {px(3)}px {px(10)}px;
                font-size: {px(12)}px; font-weight: 600; }}
            QPushButton:first-child {{ border-top-left-radius: 8px; border-bottom-left-radius: 8px; }}
            QPushButton:last-child {{ border-top-right-radius: 8px; border-bottom-right-radius: 8px; }}
            QPushButton:checked {{ background: {c['primario']}; color: {c['sobre_primario']};
                border-color: {c['primario']}; }}
        """)
