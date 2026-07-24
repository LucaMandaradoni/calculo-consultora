"""
Barra de zoom del contenido, fija al pie del área grande.

Deja hacer zoom in / zoom out del contenido (no de la barra lateral) con dos
botones y un deslizador. Los atajos de teclado (E acerca, R aleja) los maneja la
ventana principal; acá sólo se refleja el estado y se ofrecen los controles.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSlider,
)

from ui.helpers.escala import FACTOR_MAXIMO, FACTOR_MINIMO, escala
from ui.helpers.tema import tema


class BarraZoom(QFrame):
    """Controles de zoom: − / deslizador / + / restablecer, con el % actual."""

    def __init__(self):
        super().__init__()
        self.setObjectName("BarraZoom")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 6, 14, 6)
        lay.setSpacing(10)

        self.lbl_icono = QLabel("🔍")
        self.lbl_titulo = QLabel("Zoom")

        self.btn_menos = self._boton("−", "Alejar  ·  tecla R", escala.disminuir)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(round(FACTOR_MINIMO * 100))
        self.slider.setMaximum(round(FACTOR_MAXIMO * 100))
        self.slider.setSingleStep(10)
        self.slider.setPageStep(10)
        self.slider.setFixedWidth(200)
        self.slider.valueChanged.connect(escala.set_porcentaje)
        self.btn_mas = self._boton("+", "Acercar  ·  tecla E", escala.aumentar)

        self.lbl_pct = QLabel()
        self.lbl_pct.setFixedWidth(48)
        self.lbl_pct.setAlignment(Qt.AlignCenter)

        self.btn_reset = self._boton("Restablecer", "Volver al 100%", escala.restablecer)
        self.btn_reset.setMinimumWidth(104)

        lay.addWidget(self.lbl_icono)
        lay.addWidget(self.lbl_titulo)
        lay.addStretch()
        lay.addWidget(self.btn_menos)
        lay.addWidget(self.slider)
        lay.addWidget(self.btn_mas)
        lay.addWidget(self.lbl_pct)
        lay.addSpacing(6)
        lay.addWidget(self.btn_reset)

        escala.cambiado.connect(self._reflejar)
        tema.cambiado.connect(self._aplicar_tema)
        self._reflejar()
        self._aplicar_tema()

    def _boton(self, texto, tooltip, accion):
        boton = QPushButton(texto)
        boton.setCursor(Qt.PointingHandCursor)
        boton.setFixedHeight(28)
        if len(texto) == 1:
            boton.setFixedWidth(30)
        boton.setToolTip(tooltip)
        boton.clicked.connect(accion)
        return boton

    def _reflejar(self):
        """Actualiza el deslizador y la etiqueta al zoom vigente (sin realimentar)."""
        self.slider.blockSignals(True)
        self.slider.setValue(escala.porcentaje())
        self.slider.blockSignals(False)
        self.lbl_pct.setText(f"{escala.porcentaje()}%")
        self.btn_menos.setEnabled(not escala.en_el_minimo())
        self.btn_mas.setEnabled(not escala.en_el_maximo())

    def _aplicar_tema(self):
        # La barra es "chrome" de la app (como la barra lateral): no se escala con
        # el zoom, así el control siempre queda del mismo tamaño y a mano.
        c = tema.c
        self.setStyleSheet(f"""
            #BarraZoom {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.lbl_icono.setStyleSheet("font-size: 14px; background: transparent;")
        self.lbl_titulo.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: 12px; font-weight: 600; background: transparent;")
        self.lbl_pct.setStyleSheet(
            f"color: {c['texto']}; font-size: 13px; font-weight: 700; background: transparent;")
        estilo_boton = f"""
            QPushButton {{
                background: {c['superficie']};
                color: {c['texto']};
                border: 1px solid {c['borde']};
                border-radius: 8px;
                font-size: 14px;
                font-weight: 700;
                padding: 0 8px;
            }}
            QPushButton:hover:enabled {{ background: {c['hover']}; border-color: {c['primario']}; }}
            QPushButton:disabled {{ color: {c['texto_ter']}; }}
        """
        for boton in (self.btn_menos, self.btn_mas, self.btn_reset):
            boton.setStyleSheet(estilo_boton)
        self.slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 5px; border-radius: 3px; background: {c['borde']};
            }}
            QSlider::sub-page:horizontal {{
                height: 5px; border-radius: 3px; background: {c['primario']};
            }}
            QSlider::handle:horizontal {{
                background: {c['primario']}; border: none;
                width: 15px; height: 15px; margin: -5px 0; border-radius: 8px;
            }}
        """)
