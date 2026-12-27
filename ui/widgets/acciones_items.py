"""
Altas y bajas de items desde una tabla, con sus dialogos.

`TabCargaDatos` y `TabVentasPasadas` tenian el mismo CRUD escrito dos veces con
nombres distintos (`confirmar_eliminacion` / `_confirmar`, `eliminar_item_ui` /
`_eliminar_seleccion`) y, dentro de cada una, `_crear_unidad`, `_crear_cuenta` y
`_crear_componente` eran tres copias de "pedir un nombre y llamar al controller".
"""

from PySide6.QtWidgets import QDialog, QMessageBox

from ui.widgets.acciones_tablas import BarraAccionesTabla
from ui.widgets.dialogo_crear import DialogoCrear


class AccionesDeItems:
    """
    Colabora con una tab: le pide la ventana (para parentar los dialogos) y la
    empresa activa. Los dialogos se parentan SIEMPRE a la ventana principal y no
    al panel: los paneles tienen stylesheet propio y el dialogo lo heredaria,
    quedando con fondo negro en modo claro.
    """

    def __init__(self, tab):
        self._tab = tab

    @property
    def _empresa(self):
        return self._tab.empresa

    @property
    def _ventana(self):
        return self._tab.window()

    # ------------------------------- dialogos -------------------------------

    def pedir_nombres(self, titulo, nombre_base, existentes):
        """Pregunta cuántos crear y cómo se llaman. Lista vacía si se cancela."""
        dialogo = DialogoCrear(titulo, nombre_base, existentes, self._ventana)
        return dialogo.nombres() if dialogo.exec() == QDialog.Accepted else []

    def confirmar_eliminacion(self, nombre, titulo="Confirmar eliminación"):
        return QMessageBox.question(
            self._ventana, titulo, f"¿Eliminar «{nombre}»?"
        ) == QMessageBox.Yes

    def avisar(self, titulo, mensaje):
        QMessageBox.information(self._ventana, titulo, mensaje)

    # -------------------------------- acciones -------------------------------

    def crear(self, titulo, nombre_base, seccion, alta):
        """
        Crea uno o varios ítems y deja elegida la primera fila nueva de `seccion`,
        lista para pegarle una tabla de Excel. `alta(id_empresa, nombre)` hace
        cada alta contra el controlador.
        """
        if not self._empresa:
            return
        existentes = [item.nombre for item in seccion.model.items]
        nombres = self.pedir_nombres(titulo, nombre_base, existentes)
        if not nombres:
            return
        with self._tab.controller.en_lote():
            nuevos = [alta(self._empresa.id, nombre) for nombre in nombres]
        seccion.elegir_item(nuevos[0])

    def eliminar(self, item, coleccion, titulo):
        """Baja de `item` de su colección (pide confirmación). La llama el menú de clic derecho."""
        if not self._empresa or item is None:
            return
        if self.confirmar_eliminacion(item.nombre, titulo):
            self._tab.controller.eliminar_item(coleccion, item)

    def barra(self, texto_crear, al_crear):
        """Botonera de la tabla, ya conectada. Las bajas van por clic derecho."""
        barra = BarraAccionesTabla(texto_crear)
        barra.btn_crear.clicked.connect(al_crear)
        return barra
