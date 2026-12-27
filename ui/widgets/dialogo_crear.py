"""
Diálogo de alta de las tablas de Datos: cuántos ítems crear y con qué nombre.

Con cantidad 1 (lo de siempre) se escribe el nombre y listo. Con más, se crean
filas numeradas («Unidad 1», «Unidad 2», …) para pegarles encima una tabla
entera de Excel, nombres incluidos.
"""

from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QSpinBox, QVBoxLayout,
)

from ui.helpers.escala import escala
from ui.helpers.tema import tema

CANTIDAD_MAXIMA = 300


def nombres_numerados(base, cantidad, existentes=()):
    """`cantidad` nombres «base N», salteando los que ya están en uso."""
    usados = set(existentes)
    nombres = []
    numero = 1
    while len(nombres) < cantidad:
        nombre = f"{base} {numero}"
        if nombre not in usados:
            nombres.append(nombre)
        numero += 1
    return nombres


class DialogoCrear(QDialog):

    def __init__(self, titulo, nombre_base, existentes=(), parent=None):
        """`nombre_base` numera las filas si se crean varias sin escribir un nombre."""
        super().__init__(parent)
        self._nombre_base = nombre_base
        self._existentes = list(existentes)
        self.setWindowTitle(titulo)
        self.setMinimumWidth(escala.px(380))

        lay = QVBoxLayout(self)
        lay.setSpacing(escala.px(12))
        form = QFormLayout()
        form.setSpacing(escala.px(10))

        self.spin_cantidad = QSpinBox()
        self.spin_cantidad.setRange(1, CANTIDAD_MAXIMA)
        self.spin_cantidad.setButtonSymbols(QSpinBox.NoButtons)
        self.campo_nombre = QLineEdit()
        form.addRow("¿Cuántas filas nuevas?", self.spin_cantidad)
        form.addRow("Nombre", self.campo_nombre)
        lay.addLayout(form)

        self.lbl_ayuda = QLabel()
        self.lbl_ayuda.setWordWrap(True)
        lay.addWidget(self.lbl_ayuda)

        botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boton_crear = botones.button(QDialogButtonBox.Ok)
        self.boton_crear.setText("Crear")
        botones.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        lay.addWidget(botones)

        # Los diálogos no pasan por el zoom del contenido: se escala acá la letra.
        self.setStyleSheet(
            f"QLabel, QLineEdit, QSpinBox, QPushButton {{ font-size: {escala.px(14)}px; }}")
        self.lbl_ayuda.setStyleSheet(
            f"color: {tema.c['texto_sec']}; font-size: {escala.px(13)}px;")

        self.spin_cantidad.valueChanged.connect(self._actualizar)
        self.campo_nombre.textChanged.connect(self._actualizar)
        self._actualizar()
        # Lo más común es crear uno solo: se puede escribir el nombre directamente.
        self.campo_nombre.setFocus()

    def nombres(self):
        """Los nombres de los ítems a crear ([] si falta escribir el nombre)."""
        escrito = self.campo_nombre.text().strip()
        cantidad = self.spin_cantidad.value()
        if cantidad == 1:
            return [escrito] if escrito else []
        return nombres_numerados(escrito or self._nombre_base, cantidad, self._existentes)

    def _actualizar(self):
        nombres = self.nombres()
        self.boton_crear.setEnabled(bool(nombres))
        varios = self.spin_cantidad.value() > 1
        self.campo_nombre.setPlaceholderText(f"{self._nombre_base} (opcional)" if varios else "")
        if varios:
            self.lbl_ayuda.setText(
                f"Se crean de «{nombres[0]}» a «{nombres[-1]}». Después podés pegar "
                "encima tu tabla de Excel, con los nombres y los meses.")
        else:
            self.lbl_ayuda.setText(
                "Para pegar una tabla de Excel, poné la cantidad de filas que tiene.")
        self._acomodar_alto()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._acomodar_alto()

    def _acomodar_alto(self):
        """
        Alto para que la ayuda entre entera con el ancho que tiene la ventana.
        `adjustSize()` no alcanza: lo calcula para otro ancho y, según la letra
        de cada sistema, cortaba el último renglón.
        """
        self.layout().activate()
        self.setMinimumHeight(self.layout().totalHeightForWidth(self.width()))
