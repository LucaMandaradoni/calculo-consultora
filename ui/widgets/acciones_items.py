"""
Altas y bajas de items desde una tabla, con sus dialogos.

`TabCargaDatos` y `TabVentasPasadas` tenian el mismo CRUD escrito dos veces con
nombres distintos (`confirmar_eliminacion` / `_confirmar`, `eliminar_item_ui` /
`_eliminar_seleccion`) y, dentro de cada una, `_crear_unidad`, `_crear_cuenta` y
`_crear_componente` eran tres copias de "pedir un nombre y llamar al controller".
"""

from PySide6.QtWidgets import QInputDialog, QMessageBox

from ui.widgets.acciones_tablas import BarraAccionesTabla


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

    def pedir_nombre(self, titulo, etiqueta="Nombre:"):
        nombre, acepto = QInputDialog.getText(self._ventana, titulo, etiqueta)
        if not acepto or not nombre.strip():
            return None
        return nombre.strip()

    def confirmar_eliminacion(self, nombre, titulo="Confirmar eliminación"):
        return QMessageBox.question(
            self._ventana, titulo, f"¿Eliminar «{nombre}»?"
        ) == QMessageBox.Yes

    def avisar(self, titulo, mensaje):
        QMessageBox.information(self._ventana, titulo, mensaje)

    # -------------------------------- acciones -------------------------------

    def crear(self, titulo, alta):
        """`alta(id_empresa, nombre)` hace el alta contra el controlador."""
        if not self._empresa:
            return None
        nombre = self.pedir_nombre(titulo)
        if nombre is None:
            return None
        return alta(self._empresa.id, nombre)

    def eliminar(self, item, coleccion, titulo):
        """Baja de `item` (pide confirmación). La llama el menú de clic derecho."""
        if not self._empresa or item is None:
            return
        if self.confirmar_eliminacion(item.nombre, titulo):
            self._tab.controller.eliminar_de_empresa(self._empresa.id, coleccion, item.id)

    def barra(self, texto_crear, al_crear):
        """Botonera de la tabla, ya conectada. Las bajas van por clic derecho."""
        barra = BarraAccionesTabla(texto_crear)
        barra.btn_crear.clicked.connect(al_crear)
        return barra
