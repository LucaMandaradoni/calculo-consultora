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

    def eliminar_seleccionado(self, seccion, coleccion, etiqueta, tipo_esperado=None,
                              mensaje_tipo_incorrecto=None):
        """
        Elimina el item seleccionado en `seccion`. Si se pasa `tipo_esperado`,
        exige que la fila elegida sea de esa clase (la tabla de costos mezcla
        unidades de negocio con componentes de costo).
        """
        if not self._empresa:
            return
        item = seccion.obtener_item_seleccionado()

        if tipo_esperado is not None and not isinstance(item, tipo_esperado):
            self.avisar(f"Eliminar {etiqueta}",
                        mensaje_tipo_incorrecto or f"Seleccioná un/a {etiqueta} de la tabla.")
            return

        if item is None:
            self.avisar(f"Eliminar {etiqueta}", f"Seleccioná un/a {etiqueta}.")
            return

        if self.confirmar_eliminacion(item.nombre):
            self._tab.controller.eliminar_de_empresa(self._empresa.id, coleccion, item.id)

    def barra(self, texto_crear, texto_eliminar, al_crear, al_eliminar):
        """Botonera de la tabla, ya conectada."""
        barra = BarraAccionesTabla(texto_crear, texto_eliminar)
        barra.btn_crear.clicked.connect(al_crear)
        barra.btn_eliminar.clicked.connect(al_eliminar)
        return barra
