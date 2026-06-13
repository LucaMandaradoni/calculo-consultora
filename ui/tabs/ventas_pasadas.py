import datetime

from PySide6.QtWidgets import QWidget, QVBoxLayout, QInputDialog, QMessageBox

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.mensual import TablaMensualModel
from ui.widgets.acciones_tablas import BarraAccionesTabla

_ANO_ANTERIOR = datetime.date.today().year - 1


class TabVentasPasadas(QWidget):
    """
    Pestaña de navegación dedicada a las ventas del año anterior.
    Muestra la misma tabla que la sub-pestaña 'Ventas' de Carga de Datos,
    con sus botones de crear/eliminar unidad.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        acciones = BarraAccionesTabla("Crear Unidad", "Eliminar Unidad")
        acciones.btn_crear.clicked.connect(self._crear_unidad)
        acciones.btn_eliminar.clicked.connect(self._eliminar_unidad)

    
        self.seccion = SeccionTablaMensual(
            titulo=f"Ventas {_ANO_ANTERIOR}",
            descripcion="💡 Doble clic en el nombre de una unidad para renombrarla.",
            model=TablaMensualModel(
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_valores_fn=lambda uni: uni.ventas_pasadas,
                set_valor_fn=lambda emp, item, mes, val:
                    controller.actualizar_valor_generico(
                        emp, item, "ventas_pasadas", mes, val
                    ),
                nombre_columna_0="Unidad",
                set_nombre_fn=lambda emp, item, nombre:
                    controller.renombrar_item(item.id, nombre, self.empresa, self.empresa.unidades),
            ),
            acciones=acciones,
        )

        layout.addWidget(self.seccion)

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is not None:
            self.seccion.label.setText(f"Ventas {empresa.anio_base - 1}")
        self.seccion.refrescar(empresa)

    def _crear_unidad(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self, "Nueva unidad", "Nombre:")
        if ok and nombre:
            self.controller.crear_unidad(self.empresa.id, nombre, [], [], [])

    def _eliminar_unidad(self):
        if not self.empresa:
            return
        item = self.seccion.obtener_item_seleccionado()
        if not item:
            return
        if QMessageBox.question(
            self, "Confirmar eliminación", f"¿Eliminar '{item.nombre}'?"
        ) == QMessageBox.Yes:
            self.controller.eliminar_de_empresa(self.empresa.id, "unidades", item.id)
