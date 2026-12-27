"""
Cartel de primer uso: aparece sobre la ventana ya abierta cuando todavía no
hay ninguna empresa. Permite crear una empresa vacía o cargar el ejemplo de
acrílicos para ver la app funcionando con datos.
"""

from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
)


class DialogoBienvenida(QDialog):
    CREAR = 1
    EJEMPLO = 2

    def __init__(self, parent, nombre_app):
        super().__init__(parent)
        self.setWindowTitle("Nueva empresa")
        self.setModal(True)
        self.setMinimumWidth(420)
        self.eleccion = None

        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        titulo = QLabel(f"Bienvenido a {nombre_app}")
        titulo.setStyleSheet("font-size: 16px; font-weight: 600;")
        titulo.setWordWrap(True)
        lay.addWidget(titulo)
        lay.addWidget(QLabel("Para empezar, escribí el nombre de la empresa:"))

        self.campo_nombre = QLineEdit()
        self.campo_nombre.setPlaceholderText("Ej.: Mi Pyme S.A.")
        self.campo_nombre.textChanged.connect(self._habilitar)
        self.campo_nombre.returnPressed.connect(self._crear)
        lay.addWidget(self.campo_nombre)

        nota = QLabel("¿Querés verla funcionando primero? Cargá el ejemplo de una "
                      "fábrica de acrílicos. Después podés crear tu empresa desde "
                      "el menú de empresas, arriba a la derecha.")
        nota.setWordWrap(True)
        lay.addWidget(nota)

        botones = QHBoxLayout()
        self.boton_ejemplo = QPushButton("Ver ejemplo (acrílicos)")
        self.boton_ejemplo.clicked.connect(self._ejemplo)
        self.boton_cancelar = QPushButton("Ahora no")
        self.boton_cancelar.clicked.connect(self.reject)
        self.boton_crear = QPushButton("Crear empresa")
        self.boton_crear.setDefault(True)
        self.boton_crear.clicked.connect(self._crear)
        botones.addWidget(self.boton_ejemplo)
        botones.addStretch()
        botones.addWidget(self.boton_cancelar)
        botones.addWidget(self.boton_crear)
        lay.addLayout(botones)
        self._habilitar()

    def nombre(self):
        return self.campo_nombre.text().strip()

    def _habilitar(self):
        self.boton_crear.setEnabled(bool(self.nombre()))

    def _crear(self):
        if self.nombre():
            self.eleccion = self.CREAR
            self.accept()

    def _ejemplo(self):
        self.eleccion = self.EJEMPLO
        self.accept()

    def responder_prueba(self, nombre):
        """Lo usa la prueba de arranque automática (helpers/arranque.py)."""
        self.campo_nombre.setText(nombre)
        self._crear()
