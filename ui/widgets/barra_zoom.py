"""
Control de zoom compacto («−  100 %  +») para la barra superior.

Antes era una barra fija al pie del contenido con deslizador y «Restablecer»
(56 px de alto en cada pantalla). Ahora son tres controles chicos en la barra
de arriba; con el teclado: Ctrl + / Ctrl − / Ctrl 0 (y E / R como antes). Un
clic en el porcentaje vuelve al 100 %.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton

from ui.helpers.escala import escala
from ui.helpers.tema import tema


class BarraZoom(QFrame):

    def __init__(self):
        super().__init__()
        self.setObjectName("BarraZoom")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)

        self.btn_menos = self._boton("−", "Alejar (Ctrl −)", escala.disminuir)
        self.btn_pct = self._boton("", "Zoom del contenido. Clic: volver al 100 % (Ctrl 0)",
                                   escala.restablecer)
        self.btn_pct.setFixedWidth(52)
        self.btn_mas = self._boton("+", "Acercar (Ctrl +)", escala.aumentar)
        for boton in (self.btn_menos, self.btn_pct, self.btn_mas):
            lay.addWidget(boton)

        escala.cambiado.connect(self._reflejar)
        tema.cambiado.connect(self._aplicar_tema)
        self._reflejar()
        self._aplicar_tema()

    def _boton(self, texto, tooltip, accion):
        boton = QPushButton(texto)
        boton.setCursor(Qt.PointingHandCursor)
        boton.setFocusPolicy(Qt.NoFocus)      # el zoom se maneja con atajos
        boton.setFixedHeight(28)
        if len(texto) == 1:
            boton.setFixedWidth(28)
        boton.setToolTip(tooltip)
        boton.clicked.connect(accion)
        return boton

    def _reflejar(self):
        self.btn_pct.setText(f"{escala.porcentaje()} %")
        self.btn_menos.setEnabled(not escala.en_el_minimo())
        self.btn_mas.setEnabled(not escala.en_el_maximo())

    def _aplicar_tema(self):
        # Es "chrome" de la app: no se escala con el zoom.
        c = tema.c
        self.setStyleSheet(f"""
            QPushButton {{
                background: {c['superficie']};
                color: {c['texto']};
                border: 1px solid {c['borde']};
                border-radius: 8px;
                font-size: 13px;
                font-weight: 700;
                padding: 0 4px;
            }}
            QPushButton:hover:enabled {{ background: {c['hover']}; border-color: {c['primario']}; }}
            QPushButton:disabled {{ color: {c['texto_ter']}; }}
        """)
