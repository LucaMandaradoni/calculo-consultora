from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView
)

from tablas_unidad import UnidadesTableModel
from secciones import SeccionParametrosEmpresa, SeccionAccionesUnidades

class SeccionTablaUnidades(QWidget):
    """Componente que agrupa un título y una tabla de unidades"""
    def __init__(self, titulo, key, controller):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 10)
        
        self.label = QLabel(f"<b>{titulo}</b>")
        self.tabla = QTableView()
        
        # El modelo se encarga de la lógica de datos
        self.model = UnidadesTableModel(key, controller, None)
        self.tabla.setModel(self.model)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        layout.addWidget(self.label)
        layout.addWidget(self.tabla)

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)




class TabCargaDatos(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.layout_principal = QVBoxLayout(self)
        
        self.parametros = SeccionParametrosEmpresa(self.controller)
        self.acciones = SeccionAccionesUnidades()

        # Creamos las secciones que queramos en esta pestaña
        self.seccion_ventas = SeccionTablaUnidades(
            "Ventas del Año Pasado", 
            self.controller.ventas_pasadas_key(), 
            self.controller)
            
        self.seccion_costos = SeccionTablaUnidades(
            "Costos Operativos", 
            self.controller.costos_key(), 
            self.controller)


        self.layout_principal.addWidget(self.parametros)
        self.layout_principal.addWidget(self.acciones)
        self.layout_principal.addWidget(self.seccion_ventas)
        self.layout_principal.addWidget(self.seccion_costos)
        self.layout_principal.addStretch() # Para empujar todo para rriba

        self.acciones.btn_crear.clicked.connect(self.crear_unidad_ui)
        self.acciones.btn_eliminar.clicked.connect(self.eliminar_unidad_ui)

        

    def crear_unidad_ui(self):
        empresa_actual = self.obtener_empresa_actual()
        
        print("Creando unidad - empresa: ", empresa_actual.nombre)

        if not empresa_actual: return

        nombre, ok = QInputDialog.getText(self, "Nueva unidad", "Nombre:")

        if ok and nombre:
            self.controller.crear_unidad(empresa_actual.id, nombre, [], [], [])


    def eliminar_unidad_ui(self):
        empresa_actual = self.obtener_empresa_actual()
        # TODO Hacer logica para eliminar UNIDADES.



    def refrescar(self, empresa):
        self.empresa = empresa

        self.parametros.refrescar(empresa)
        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        

    def obtener_empresa_actual(self):
        return self.empresa
        # return getattr(self, "empresa", None)



    # def cambio_margen(self, valor):
    #     empresa = self.obtener_empresa_actual()
    #     if not empresa:
    #         return
    #     self.controller.actualizar_margen(empresa, valor)



class TabProyeccionAnual(QWidget):
    def __init__(self, controller):
        self.controller = controller
        self.layout_principal = QVBoxLayout(self)


        #TODO
        # muestra facturacion total anio pasado
        # promedio mensual -> facturacion total / 12
        # margen (rentabilidad bruta sobre el costo)
        # costo anual y porcentaje del costo sobre la fact
        # rent bruta -> fact total - costo anual
        # gasto anual y porcentaje del gasto sobre la fact
        # muestra gasto mensual (gasto anual / 12,5)

        # renta neta deseada (unidad dolar)
        # cotizacion del dolar

    
class TabProyeccion(QWidget):
    def __init__(self, controller):
        self.controller = controller
        self.layout_principal = QVBoxLayout(self)

class TabPresupuestoEconomico(QWidget):
    def __init__(self, controller):
        self.controller = controller
        self.layout_principal = QVBoxLayout(self)

    
class TabPresupuestoEconomicoReal(QWidget):
    def __init__(self, controller):
        self.controller = controller
        self.layout_principal = QVBoxLayout(self)
