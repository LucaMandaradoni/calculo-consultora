from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView, QTabWidget, QLayoutItem
)




from ui.secciones import SeccionParametrosEmpresa, SeccionAccionesUnidades
from ui.tabla_mensual import TablaMensualModel
from ui.tabla_costos import TablaCostosModel
from ui.selector_costo import ModoCostoDelegate
from ui.tabla_editable import TablaEditable
from ui.acciones_tablas import BarraAccionesTabla

from ui.tab_unidades import SeccionTablaMensual
from ui.tabla_proyeccion import TablaProyeccionModel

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