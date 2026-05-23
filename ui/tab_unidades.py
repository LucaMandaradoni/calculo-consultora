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




class SeccionTablaMensual(QWidget):
    def __init__(self, titulo, model, descripcion = None, acciones = None):


        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)
        
        self.label = QLabel(f"<b>{titulo}</b>")

        if descripcion:
            self.descripcion = QLabel(descripcion)
            self.descripcion.setWordWrap(True)
            self.descripcion.setStyleSheet("""
                color: #666;
                font-size: 11px;
                margin-bottom: 4px;
            """)
            layout.addWidget(self.descripcion)

        # self.label = QLabel(f"<b>{titulo}</b>")
        self.tabla = TablaEditable()
        self.model = model
        self.tabla.setModel(self.model)

        self.tabla.setEditTriggers(
            QAbstractItemView.DoubleClicked |
            QAbstractItemView.EditKeyPressed |
            QAbstractItemView.AnyKeyPressed
        )

        self.tabla.setSelectionMode(QAbstractItemView.ExtendedSelection)

        # self.tabla.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)

        self.tabla.setEditTriggers(
            QAbstractItemView.DoubleClicked |
            QAbstractItemView.EditKeyPressed |
            QAbstractItemView.AnyKeyPressed
        )
        
        

        if isinstance(self.model, TablaCostosModel):

            delegate = ModoCostoDelegate(self.tabla)

            self.tabla.setItemDelegateForColumn(1, delegate)
            

        
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.setAlternatingRowColors(True)
        

        self.tabla.setAlternatingRowColors(True)
        # self.tabla.setStyleSheet("""
        #     QTableView {
        #         gridline-color: #dcdcdc;
        #     }
        # """)


        self.tabla.verticalHeader().setVisible(False)

        self.tabla.setShowGrid(True)

        self.tabla.setStyleSheet("""
            QTableView {
                gridline-color: #d0d0d0;
                background: white;
                alternate-background-color: #f7f7f7;
                selection-background-color: #cce5ff;
                font-size: 12px;
            }

            QHeaderView::section {
                background-color: #e9ecef;
                padding: 4px;
                border: 1px solid #d0d0d0;
                font-weight: bold;
            }
        """)

        self.tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)



        layout.addWidget(self.label)
        

        if descripcion:
            layout.addWidget(self.descripcion)

        layout.addWidget(self.tabla)

        if acciones:
            self.acciones = acciones
            layout.addWidget(self.acciones)
            

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)

        if isinstance(self.model, TablaCostosModel):

            for row in range(len(self.model.items)):

                index = self.model.index(row, 1)

                self.tabla.openPersistentEditor(index)



    def obtener_item_seleccionado(self):

        indexes = self.tabla.selectionModel().selectedRows()

        if not indexes:
            return None

        row = indexes[0].row()

        if self.model.es_fila_total(row):
            return None

        return self.model.items[row]


class TabCargaDatos(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        layout_principal = QVBoxLayout(self)


        self.parametros = SeccionParametrosEmpresa(self.controller)

        acciones_unidades = BarraAccionesTabla(
            "Crear Unidad",
            "Eliminar Unidad"
        )
        acciones_ctas = BarraAccionesTabla(
            "Crear Cuenta",
            "Eliminar Cuenta"
        )

        acciones_unidades.btn_crear.clicked.connect(self.crear_unidad_ui)
        acciones_unidades.btn_eliminar.clicked.connect(self.eliminar_unidad_ui)
        
        acciones_ctas.btn_crear.clicked.connect(self.crear_cuenta_contable_ui)
        acciones_ctas.btn_eliminar.clicked.connect(self.eliminar_cuenta_contable_ui)

        # VENTAS PASADAS



        # self.seccion_ventas = SeccionTablaMensual(
        #     titulo="Ventas del Año Pasado",
        #     model=TablaMensualModel(
        #         get_items_fn  = lambda emp: emp.unidades,
        #         get_nombre_fn = lambda uni: uni.nombre,
        #         get_valores_fn= lambda uni: uni.ventas_pasadas,
        #         set_valor_fn  = lambda emp, uni, mes, val: self.controller.actualizar_valor_generico(emp, uni, "ventas_pasadas", mes, val),
        #         nombre_columna_0="Unidad de Negocio",
        #     ),
        #     acciones = acciones_unidades
        # )


        self.seccion_ventas = self.crear_seccion_mensual(
            titulo="Ventas del Año Pasado",
            items_fn=lambda emp: emp.unidades,
            nombre_fn=lambda uni: uni.nombre,
            valores_fn=lambda uni: uni.ventas_pasadas,
            atributo_guardado="ventas_pasadas",
            nombre_columna="Unidad de Negocio",
            acciones=acciones_unidades
        )

        # COSTOS OPERATIVOS
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos Operativos",
            descripcion=(
                "Puede cargar costos manualmente por mes "
                "o indicar qué porcentaje de la venta representó "
                "el costo de la unidad."
            ),
            model=TablaCostosModel(
                get_items_fn   = lambda emp: emp.unidades,
                get_nombre_fn  = lambda uni: uni.nombre,
                get_valores_fn = lambda uni: uni.obtener_costos(),
                set_valor_fn   = lambda emp, uni, mes, val:
                    self.controller.actualizar_valor_generico(
                        emp,
                        uni,
                        "costos",
                        mes,
                        val
                    ),
                set_modo_fn = lambda emp, uni, modo:
                    self.controller.actualizar_modo_costos(
                        emp,
                        uni,
                        modo
                    ),

                set_porcentaje_fn = lambda emp, uni, porcentaje:
                    self.controller.actualizar_porcentaje_costo(
                        emp,
                        uni,
                        porcentaje
                    ),
                nombre_columna_0="Unidad de Negocio"
            )
        )

        # GASTOS ESTRUCTURA (Cuentas contables)



        self.seccion_gastos = self.crear_seccion_mensual(
            titulo="Gastos de la Estructura",
            items_fn=lambda emp: emp.cuentas_contables,
            nombre_fn=lambda cta: cta.nombre,
            valores_fn=lambda cta: cta.gastos_mes_a_mes,
            atributo_guardado="gastos_mes_a_mes",
            nombre_columna="Cuenta Contable",
            acciones=acciones_ctas
        )


        # self.seccion_gastos = SeccionTablaMensual(
        #     titulo="Gastos de la Estructura",
        #     model=TablaMensualModel(
        #         get_items_fn  = lambda emp: emp.cuentas_contables,
        #         get_nombre_fn = lambda cta: cta.nombre,
        #         get_valores_fn= lambda cta: cta.gastos_mes_a_mes, 
        #         set_valor_fn  = lambda emp, cta, mes, val: self.controller.actualizar_valor_generico(emp, cta, "gastos_mes_a_mes", mes, val),
        #         nombre_columna_0="Cuenta Contable",
        #     ),
        #     acciones = acciones_ctas
        # )



        # self.seccion_ventas_reales = SeccionTablaMensual(
        #     titulo="Ventas de este año",
        #     model=TablaMensualModel(
        #         get_items_fn  = lambda emp: emp.unidades,
        #         get_nombre_fn = lambda uni: uni.nombre,
        #         get_valores_fn= lambda uni: uni.ventas_reales,
        #         set_valor_fn  = lambda emp, uni, mes, val: self.controller.actualizar_valor_generico(emp, uni, "ventas_reales", mes, val),
        #         nombre_columna_0="Unidad de Negocio",
        #     ),
        #     acciones = None
        # )
        self.seccion_ventas_reales = self.crear_seccion_mensual(
            titulo="Ventas de este año",
            items_fn=lambda emp: emp.unidades,
            nombre_fn=lambda uni: uni.nombre,
            valores_fn=lambda uni: uni.ventas_reales,
            atributo_guardado="ventas_reales",
            nombre_columna="Unidad de Negocio"
        )


        layout_principal.addWidget(self.parametros)
        # layout_principal.addWidget(acciones_unidades)
        # layout_principal.addWidget(acciones_ctas)
        
        # layout_principal.addWidget(self.seccion_ventas)
        # layout_principal.addWidget(self.seccion_costos)
        # layout_principal.addWidget(self.seccion_gastos)

        # Cada tabla tiene una pequenia tab propia        
        tabs_tablas = QTabWidget()

        tabs_tablas.addTab(self.seccion_ventas, "Ventas del año pasado")
        tabs_tablas.addTab(self.seccion_costos, "Costos por unidad")
        tabs_tablas.addTab(self.seccion_gastos, "Gastos estructura")
        tabs_tablas.addTab(self.seccion_ventas_reales, "Presupuesto financiero")


        layout_principal.addWidget(tabs_tablas)
        # layout_principal.addStretch()


        # layout_principal.addStretch() # Para empujar todo para rriba


    def crear_seccion_mensual(
        self,
        titulo,
        items_fn,
        nombre_fn,
        valores_fn,
        atributo_guardado,
        nombre_columna,
        acciones=None,
        descripcion=None
    ):
        return SeccionTablaMensual(
            titulo=titulo,
            descripcion=descripcion,
            acciones=acciones,
            model=TablaMensualModel(
                get_items_fn=items_fn,
                get_nombre_fn=nombre_fn,
                get_valores_fn=valores_fn,
                set_valor_fn=lambda emp, item, mes, val:
                    self.controller.actualizar_valor_generico(
                        emp,
                        item,
                        atributo_guardado,
                        mes,
                        val
                    ),
                nombre_columna_0=nombre_columna
            )
        )


    def refrescar(self, empresa):
        self.empresa = empresa
        self.parametros.refrescar(empresa) 

        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        self.seccion_gastos.refrescar(empresa)
        self.seccion_ventas_reales.refrescar(empresa)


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





    def eliminar_item_ui(self, seccion, tipo_item, atributo_empresa, titulo_warning, titulo_confirmacion):
        empresa = self.obtener_empresa_actual()
        if not empresa:
            return
        
        item = seccion.obtener_item_seleccionado()

        if not item:
            QMessageBox.warning(
                self,
                titulo_warning,
                "Seleccione un/a {tipo_item}."
            )
            return


        if self.confirmar_eliminacion(titulo_confirmacion, item.nombre):
            self.controller.eliminar_de_empresa(empresa.id, atributo_empresa, item.id)    



    def confirmar_eliminacion(self, titulo, nombre):
        return QMessageBox.question(
            self,
            titulo,
            f"¿Eliminar '{nombre}'?"
        ) == QMessageBox.Yes


    def eliminar_unidad_ui(self):
        self.eliminar_item_ui(seccion = self.seccion_ventas,
                              tipo_item = "unidad",
                              atributo_empresa = "unidades",
                              titulo_warning = "Eliminar unidad",
                              titulo_confirmacion = "Confirmar eliminacion"
                              )



    def eliminar_cuenta_contable_ui(self):
        self.eliminar_item_ui(
            seccion=self.seccion_gastos,
            tipo_item="cuenta",
            atributo_empresa="cuentas_contables",
            titulo_warning="Eliminar cuenta",
            titulo_confirmacion="Confirmar eliminación"
        )


    def obtener_empresa_actual(self):
        return self.empresa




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
