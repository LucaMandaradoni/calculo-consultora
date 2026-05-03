from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView
)

from tablas_unidad import UnidadesTableModel, TablaMensualModel
from secciones import SeccionParametrosEmpresa, SeccionAccionesUnidades
from tabla_mensual import TablaMensualModel

class SeccionTablaMensual(QWidget):
    def __init__(self, titulo, model):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)
        
        self.label = QLabel(f"<b>{titulo}</b>")
        self.tabla = QTableView()
        self.model = model
        self.tabla.setModel(self.model)
        
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.setAlternatingRowColors(True)
        
        layout.addWidget(self.label)
        layout.addWidget(self.tabla)

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)




# class TabCargaDatos(QWidget):
#     def __init__(self, controller):
#         super().__init__()
#         self.controller = controller
#         self.layout_principal = QVBoxLayout(self)
        
#         self.parametros = SeccionParametrosEmpresa(self.controller)
#         self.acciones = SeccionAccionesUnidades()

#         # Creamos las secciones que queramos en esta pestaña
#         self.seccion_ventas = SeccionTablaUnidades(
#             "Ventas del Año Pasado", 
#             self.controller.ventas_pasadas_key(), 
#             self.controller)
            
#         self.seccion_costos = SeccionTablaUnidades(
#             "Costos Operativos", 
#             self.controller.costos_key(), 
#             self.controller)

#         self.seccion_gastos = SeccionTablaUnidades(
#             "Gastos de la estructura", 
#             self.controller.gastos_pasados_key(), 
#             self.controller)


#         self.layout_principal.addWidget(self.parametros)
#         self.layout_principal.addWidget(self.acciones)
#         self.layout_principal.addWidget(self.seccion_ventas)
#         self.layout_principal.addWidget(self.seccion_gastos)
#         self.layout_principal.addWidget(self.seccion_costos)
#         self.layout_principal.addStretch() # Para empujar todo para rriba

#         self.acciones.btn_crear.clicked.connect(self.crear_unidad_ui)
#         self.acciones.btn_eliminar.clicked.connect(self.eliminar_unidad_ui)

        

#     def crear_unidad_ui(self):
#         empresa_actual = self.obtener_empresa_actual()
        
#         print("Creando unidad - empresa: ", empresa_actual.nombre)

#         if not empresa_actual: return

#         nombre, ok = QInputDialog.getText(self, "Nueva unidad", "Nombre:")

#         if ok and nombre:
#             self.controller.crear_unidad(empresa_actual.id, nombre, [], [], [])


#     def crear_cuenta_contable_ui(self):
#         pass


#     def eliminar_unidad_ui(self):
#         empresa_actual = self.obtener_empresa_actual()
#         pass
#         # TODO Hacer logica para eliminar UNIDADES.



#     def refrescar(self, empresa):
#         self.empresa = empresa

#         self.parametros.refrescar(empresa)
#         self.seccion_ventas.refrescar(empresa)
#         self.seccion_costos.refrescar(empresa)
#         self.seccion_gastos.refrescar(empresa)
        

#     def obtener_empresa_actual(self):
#         return self.empresa
#         # return getattr(self, "empresa", None)



#     # def cambio_margen(self, valor):
#     #     empresa = self.obtener_empresa_actual()
#     #     if not empresa:
#     #         return
#     #     self.controller.actualizar_margen(empresa, valor)


class TabCargaDatos(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        layout_principal = QVBoxLayout(self)


        self.parametros = SeccionParametrosEmpresa(self.controller)
        self.acciones = SeccionAccionesUnidades()

        
        self.acciones.btn_crear_unidad.clicked.connect(self.crear_unidad_ui)
        # self.acciones.btn_eliminar.clicked.connect(self.eliminar_unidad_ui) TODO
        self.acciones.btn_crear_cuenta_contable.clicked.connect(self.crear_cuenta_contable_ui)


        # VENTAS PASADAS
        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas del Año Pasado",
            model=TablaMensualModel(
                get_items_fn  = lambda emp: emp.unidades,
                get_nombre_fn = lambda uni: uni.nombre,
                get_valores_fn= lambda uni: uni.ventas_pasadas,
                set_valor_fn  = lambda emp, uni, mes, val: self.controller.actualizar_valor_generico(emp, uni, "ventas_pasadas", mes, val),
                nombre_columna_0="Unidad de Negocio"
            )
        )

        # COSTOS OPERATIVOS
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos Operativos",
            model=TablaMensualModel(
                get_items_fn  = lambda emp: emp.unidades,
                get_nombre_fn = lambda uni: uni.nombre,
                get_valores_fn= lambda uni: uni.costos,
                set_valor_fn  = lambda emp, uni, mes, val: self.controller.actualizar_valor_generico(emp, uni, "costos", mes, val),
                nombre_columna_0="Unidad de Negocio"
            )
        )

        # GASTOS ESTRUCTURA (Cuentas contables)
        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos de la Estructura",
            model=TablaMensualModel(
                get_items_fn  = lambda emp: emp.cuentas_contables,
                get_nombre_fn = lambda cta: cta.nombre,
                get_valores_fn= lambda cta: cta.gastos_mes_a_mes, 
                set_valor_fn  = lambda emp, cta, mes, val: self.controller.actualizar_valor_generico(emp, cta, "gastos_mes_a_mes", mes, val),
                nombre_columna_0="Cuenta Contable"
            )
        )
        layout_principal.addWidget(self.parametros)
        layout_principal.addWidget(self.acciones)
        
        layout_principal.addWidget(self.seccion_ventas)
        layout_principal.addWidget(self.seccion_costos)
        layout_principal.addWidget(self.seccion_gastos)
        layout_principal.addStretch()


        layout_principal.addStretch() # Para empujar todo para rriba


    def refrescar(self, empresa):
        self.empresa = empresa
        self.parametros.refrescar(empresa) 

        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        self.seccion_gastos.refrescar(empresa)


    def crear_unidad_ui(self):
        empresa_actual = self.obtener_empresa_actual()
        
        print("Creando unidad - empresa: ", empresa_actual.nombre)

        if not empresa_actual: return

        nombre, ok = QInputDialog.getText(self, "Nueva unidad", "Nombre:")

        if ok and nombre:
            self.controller.crear_unidad(empresa_actual.id, nombre, [], [], [])


    def crear_cuenta_contable_ui(self):
        empresa_actual = self.obtener_empresa_actual()
        
        print("Creando Cuenta contable - empresa: ", empresa_actual.nombre)

        if not empresa_actual: return

        nombre, ok = QInputDialog.getText(self, "Nueva Cuenta Contable", "Nombre:")

        if ok and nombre:
            self.controller.crear_cuenta_contable(empresa_actual.id, nombre, [])



    def obtener_empresa_actual(self):
        return self.empresa
        # return getattr(self, "empresa", None)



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
