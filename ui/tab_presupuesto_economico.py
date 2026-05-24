from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView, QTabWidget
)


from secciones import SeccionParametrosEmpresa, SeccionAccionesUnidades
from tabla_mensual import TablaMensualModel
from tabla_costos import TablaCostosModel
from selector_costo import ModoCostoDelegate
from tabla_editable import TablaEditable
from acciones_tablas import BarraAccionesTabla

from tab_unidades import SeccionTablaMensual
from tabla_proyeccion import TablaProyeccionModel

class TabProyeccion(QWidget):

    def __init__(self, controller):

        super().__init__()

        self.controller = controller

        layout = QVBoxLayout(self)

        self.seccion_proyeccion = SeccionTablaMensual(
            titulo="Proyección económica",
            model=TablaProyeccionModel(
                controller=controller,

                get_items_fn=lambda emp: emp.unidades,

                get_nombre_fn=lambda uni: uni.nombre,

                inflaciones_fn=lambda emp: [
                    emp.calcular_inflacion_del_rubro()
                ] * 12,

                crecimiento_fn=lambda uni: uni.crecimiento,

                set_crecimiento_fn=lambda emp, uni, crecimiento:
                    controller.actualizar_crecimiento_unidad(
                        emp,
                        uni,
                        crecimiento
                    ),

                nombre_columna_0="Unidad"
            )
        )

        layout.addWidget(self.seccion_proyeccion)

    def refrescar(self, empresa):

        self.empresa = empresa

        self.seccion_proyeccion.refrescar(empresa)