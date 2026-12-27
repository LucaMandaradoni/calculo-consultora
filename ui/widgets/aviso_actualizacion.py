"""
`AvisoActualizacion`: franja arriba de la página que ofrece la versión nueva,
muestra el avance de la descarga y cuenta cómo terminó. Acompaña el zoom y el
texto baja de renglón si no entra.
"""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton

from ui.helpers.escala import escala
from ui.helpers.tema import tema


class AvisoActualizacion(QFrame):

    def __init__(self, control):
        super().__init__()
        self.control = control
        self.setObjectName("AvisoActualizacion")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 8, 6)
        lay.setSpacing(10)
        self.lbl = QLabel()
        self.lbl.setTextFormat(Qt.PlainText)
        self.lbl.setWordWrap(True)
        self.btn_actualizar = QPushButton()
        self.btn_actualizar.setObjectName("principal")
        self.btn_actualizar.clicked.connect(self._actualizar)
        self.btn_cerrar = QPushButton()
        self.btn_cerrar.clicked.connect(control.descartar)
        lay.addWidget(self.lbl, stretch=1)
        for boton in (self.btn_actualizar, self.btn_cerrar):
            boton.setCursor(Qt.PointingHandCursor)
            lay.addWidget(boton, alignment=Qt.AlignVCenter)

        control.cambiado.connect(self.pintar)
        tema.cambiado.connect(self._aplicar_tema)
        escala.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()
        self.pintar()

    def pintar(self):
        c = self.control
        estado = c.estado
        nueva = c.actualizacion["version"] if c.actualizacion else ""
        texto = {
            c.BUSCANDO: "Buscando si hay una versión nueva…",
            c.DISPONIBLE: f"Hay una versión nueva de la app ({nueva}).",
            c.DESCARGANDO: f"Descargando la versión {nueva}… {c.porcentaje} %. Al terminar, "
                           "la app se cierra y se vuelve a abrir sola.",
        }.get(estado, c.mensaje)
        self.lbl.setText(texto)
        reintentar = estado == c.ERROR and c.actualizacion is not None
        self.btn_actualizar.setVisible(estado == c.DISPONIBLE or reintentar)
        self.btn_actualizar.setText("Reintentar" if reintentar
                                    else "Actualizar" if c.se_instala_sola else "Descargar")
        self.btn_cerrar.setVisible(estado not in (c.BUSCANDO, c.DESCARGANDO))
        self.btn_cerrar.setText("Más tarde" if estado == c.DISPONIBLE else "Cerrar")
        self.setVisible(estado != c.NADA)

    def _actualizar(self):
        c = self.control
        if not c.se_instala_sola:
            # Versión portable: no hay instalación que reemplazar.
            QDesktopServices.openUrl(QUrl(c.pagina_descarga))
            return
        cuerpo = ("Se descarga la versión nueva, se guarda una copia de seguridad de tus "
                  "datos y la app se vuelve a abrir ya actualizada.")
        if c.actualizacion["novedades"]:
            cuerpo += "\n\nNovedades:\n" + c.actualizacion["novedades"]
        caja = QMessageBox(self.window())
        caja.setWindowTitle(f"Actualizar a la versión {c.actualizacion['version']}")
        caja.setTextFormat(Qt.PlainText)
        caja.setText(cuerpo)
        si = caja.addButton("Actualizar ahora", QMessageBox.AcceptRole)
        caja.addButton("Más tarde", QMessageBox.RejectRole)
        caja.setDefaultButton(si)
        caja.exec()
        if caja.clickedButton() is si:
            c.actualizar()

    def _aplicar_tema(self):
        c, px = tema.c, escala.px
        self.setStyleSheet(f"""
            #AvisoActualizacion {{ background: {c['primario_suave']};
                border: 1px solid {c['primario']}; border-radius: 10px; }}
            QLabel {{ color: {c['texto']}; font-size: {px(13)}px; font-weight: 600;
                background: transparent; border: none; }}
            QPushButton {{ color: {c['primario']}; background: transparent;
                border: 1px solid {c['primario']}; border-radius: 7px;
                padding: 4px 12px; font-size: {px(13)}px; font-weight: 600; }}
            QPushButton#principal {{ color: {c['sobre_primario']}; background: {c['primario']}; }}
            QPushButton:focus {{ border-width: 2px; }}
        """)
