"""
Altas y bajas de items desde una tabla, con sus dialogos.

`TabCargaDatos` y `TabVentasPasadas` tenian el mismo CRUD escrito dos veces con
nombres distintos (`confirmar_eliminacion` / `_confirmar`, `eliminar_item_ui` /
`_eliminar_seleccion`) y, dentro de cada una, `_crear_unidad`, `_crear_cuenta` y
`_crear_componente` eran tres copias de "pedir un nombre y llamar al controller".
"""

from PySide6.QtWidgets import QDialog, QMessageBox

from ui.widgets.acciones_tablas import BarraAccionesTabla
from ui.widgets.dialogo_crear import CANTIDAD_MAXIMA, DialogoCrear, nombres_numerados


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

    def _bloqueado_por_el_plan(self):
        """
        Las filas son las del año en curso: en el plan no se crean ni se borran.
        Avisa y devuelve True si se esta en un plan.
        """
        if not self._empresa.es_plan:
            return False
        anio = self._empresa.anio_base - 1
        self.avisar(f"Plan {anio + 1}", (
            f"Las unidades, los costos y las cuentas del plan son los de {anio}. "
            f"Volvé a {anio} para agregarlos o eliminarlos y el plan los toma solo."))
        return True

    # -------------------------------- acciones -------------------------------

    def crear(self, titulo, nombre_base, seccion, alta):
        """
        Crea uno o varios ítems y deja elegida la primera fila nueva de `seccion`,
        lista para pegarle una tabla de Excel. `alta(id_empresa, nombre)` hace
        cada alta contra el controlador.
        """
        if not self._empresa or self._bloqueado_por_el_plan():
            return
        existentes = [item.nombre for item in seccion.model.items]
        nombres = self.pedir_nombres(titulo, nombre_base, existentes)
        if not nombres:
            return
        seccion.elegir_item(self._dar_de_alta(nombres, alta)[0])

    def agregar_filas(self, nombre_base, seccion, alta, cantidad):
        """Suma `cantidad` ítems numerados al final: los que faltan para lo pegado."""
        if not self._empresa or self._bloqueado_por_el_plan():
            return
        if cantidad > CANTIDAD_MAXIMA:
            self.avisar("Demasiadas filas", (
                f"Lo que pegaste tiene {cantidad} filas más que la tabla, y se pueden "
                f"crear hasta {CANTIDAD_MAXIMA} por vez. Se pega solo lo que entra en "
                "las filas que ya hay."))
            return
        existentes = [item.nombre for item in seccion.model.items]
        self._dar_de_alta(nombres_numerados(nombre_base, cantidad, existentes), alta)

    def _dar_de_alta(self, nombres, alta):
        with self._tab.controller.en_lote():
            return [alta(self._empresa.id, nombre) for nombre in nombres]

    def eliminar(self, item, coleccion, titulo):
        """Baja de `item` de su colección (pide confirmación). La llama el menú de clic derecho."""
        if not self._empresa or item is None:
            return
        if self._bloqueado_por_el_plan():
            return
        if self.confirmar_eliminacion(item.nombre, titulo):
            self._tab.controller.eliminar_item(coleccion, item)

    def barra(self, texto_crear, al_crear):
        """Botonera de la tabla, ya conectada. Las bajas van por clic derecho."""
        barra = BarraAccionesTabla(texto_crear)
        barra.btn_crear.clicked.connect(al_crear)
        return barra
