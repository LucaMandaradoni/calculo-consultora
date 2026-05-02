from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QTabWidget, QMainWindow,
    QTableView, QFrame, QPushButton, QTableWidget, QTableWidgetItem,
    QInputDialog, QHeaderView
)

from tab_unidades import TabCargaDatos, TabProyeccion, TabPresupuestoEconomico, TabPresupuestoEconomicoReal



from PySide6.QtCore import Qt




class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller

        self.setWindowTitle("Consultora - Cálculo de Proyecciones")
        self.resize(1200, 700)

        self.config_tablas = [
            {"nombre": "Ventas Pasadas", "key": self.controller.ventas_pasadas_key()},
            {"nombre": "Costos", "key": self.controller.costos_key()},
            {"nombre": "Ventas Reales", "key": self.controller.ventas_reales_key()},
            {"nombre": "Gastos Estructura", "key": self.controller.gastos_pasados_key}
        ]

        # self.empresa_seleccionada = None
        # self.tablas = {}
        
        self.models = {}
        self.crear_ui()
        self.conectar_signals()



        # crear_ui() setea la seleccion en la primer empresa, pero aun no habia ejecutado el conectar_signals()
        # por eso le doy un refresh para que active
        self.refrescar_ui()



    def crear_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        self.layout_principal = QVBoxLayout()
        central.setLayout(self.layout_principal)

        # Selector
        self.selector_empresa = self.crear_selector_empresa()
        self.layout_principal.addWidget(QLabel("Seleccionar Empresa:"))
        self.layout_principal.addWidget(self.selector_empresa)




        # Objetivos KPIS
        self.header_kpi = QFrame()
        self.header_kpi.setFrameShape(QFrame.StyledPanel)
        self.header_kpi.setStyleSheet("background-color: #f8f9fa; border-radius: 5px;")

 
        metas_layout = QHBoxLayout()
        self.titulo_proyeccion = QLabel("Proyeccion economica")
            
        ventas_anual_requeridas = self.controller.obtener_ventas_anuales_proyectadas(self.empresa_seleccionada)
        self.label_venta_anual = QLabel("Objetivo Anual: " + str(ventas_anual_requeridas))

        ventas_mes_requeridas = self.controller.obtener_ventas_mensuales_proyectadas(self.empresa_seleccionada)
        self.label_venta_mensual = QLabel("Objetivo Mensual: " + str(ventas_mes_requeridas))

        total_facturado_anio_pasado = self.controller.obtener_total_facturado_ventas_pasadas(self.empresa_seleccionada.id)
        self.label_total_anio_pasado = QLabel("Total facturado anio anterior: " + str(total_facturado_anio_pasado))

        kpi_main_layout = QVBoxLayout(self.header_kpi)        
        # self.lbl_empresa.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        # kpi_main_layout.addWidget(self.lbl_empresa)

        metas_layout.addWidget(self.titulo_proyeccion)
        metas_layout.addWidget(self.label_venta_anual)
        metas_layout.addWidget(self.label_venta_mensual)
        metas_layout.addWidget(self.label_total_anio_pasado)
        
        
        kpi_main_layout.addLayout(metas_layout)
        # self.layout_principal.addWidget(self.header_kpi) 
        # kpi_main_layout.addWidget(self.header_kpi)
        
        self.layout_principal.addWidget(self.header_kpi)


        #PESTANIAS
        self.tabs = QTabWidget()

        self.tab_carga = TabCargaDatos(self.controller)
        # self.tab_proyecciones = TabProyeccion(self.controller)
        # self.tab_presupuesto_economico = TabPresupuestoEconomico(self.controller)
        # self.tab_presupuesto_economico_real = TabPresupuestoEconomicoReal(self.controller)

        self.tabs.addTab(self.tab_carga, "Cargar Datos")
        # self.tabs.addTab(self.tab_proyecciones, "Proyeccion anual")
        # self.tabs.addTab(self.tab_presupuesto_economico, "Presupuesto economico")
        # self.tabs.addTab(self.tab_presupuesto_economico_real, "Presupuesto economico real")


        


        self.layout_principal.addWidget(self.tabs)



        # # Botones
        layout_botones = QHBoxLayout()
        self.boton_crear_empresa = QPushButton("+ Crear Empresa")
        self.boton_eliminar_empresa = QPushButton("- Eliminar Empresa")
        # self.boton_crear_unidad = QPushButton("+ Crear Unidad de negocio")
        
        layout_botones.addWidget(self.boton_crear_empresa)
        layout_botones.addWidget(self.boton_eliminar_empresa)
        
        # layout_botones.addWidget(self.boton_crear_unidad)

        self.layout_principal.addLayout(layout_botones)


    # def crear_tabla(self, key):
    #     tabla = QTableView()
    #     # model = UnidadesTableModel(key, self.controller, None)
    #     model = TablaMensualModel(
    #         self.controller,
    #         None,
    #         get_items_fn=lambda e: e.unidades,
    #         get_nombre_fn=lambda u: u.nombre,
    #         get_valores_fn=lambda u: u.ventas_pasadas,
    #         set_valor_fn=lambda emp, u, mes, val: self.controller.actualizar_valor_unidad_obj(emp, u, "ventas_pasadas", mes, val)
    #     )
    #     tabla.setModel(model)

    #     tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    #     self.models[key] = model
    #     return tabla

    # def crear_tablas_de_unidades(self):

    #     for config in self.config_tablas:
    #         key = config["key"]
    #         self.layout_principal.addWidget(QLabel(f"<b>{config['nombre']}</b>"))
            
    #         tabla = QTableView()
    #         # model = UnidadesTableModel(key, self.controller, None)
    #         model = TablaMensualModel(
    #             self.controller,
    #             None,
    #             get_items_fn=lambda e: e.unidades,
    #             get_nombre_fn=lambda u: u.nombre,
    #             get_valores_fn=lambda u: u.ventas_pasadas,
    #             set_valor_fn=lambda emp, u, mes, val: self.controller.actualizar_valor_unidad_obj(emp, u, "ventas_pasadas", mes, val)
    #         )
    #         tabla.setModel(model)
            
    #         # Estética básica
    #         tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            
    #         self.models[key] = model
    #         self.layout_principal.addWidget(tabla)

    



    # def crear_tabla_unidades_anual_total(self):
    #     tabla = QTableView()
    #     return tabla 




    def conectar_signals(self):
        # self.selector_empresa.currentIndexChanged.connect(self.cambio_empresa_seleccionada)
        self.selector_empresa.currentIndexChanged.connect(self.refrescar_ui)
            # TO DO solo actualizar selector
    
        self.boton_crear_empresa.clicked.connect(self.crear_empresa_ui)
        # self.boton_crear_unidad.clicked.connect(self.crear_unidad_ui)


        self.boton_eliminar_empresa.clicked.connect(self.eliminar_empresa_ui)


        # self.controller.data_changed.connect(self.refrescar_ui)
        self.controller.empresa_lista_cambiada.connect(self.refrescar_ui)
        self.controller.estructura_empresa_cambiada.connect(self.refrescar_ui)

        self.controller.valor_unidades_cambiado.connect(self.actualizar_kpis)

    

    def actualizar_kpis(self):
        print("refrescando kpis")
        empresa = self.selector_empresa.currentData()

        if empresa:

            ventas_anual_requeridas = self.controller.obtener_ventas_anuales_proyectadas(empresa)
            self.label_venta_anual.setText("Objetivo Anual: " + str(ventas_anual_requeridas))
          
            ventas_mes_requeridas = self.controller.obtener_ventas_mensuales_proyectadas(empresa)
            # self.label_venta_mensual.setText("Objetivo Mensual: " + str(ventas_mes_requeridas[1]))
            self.label_venta_mensual.setText(f"Objetivo Mensual: {ventas_mes_requeridas:,.2f}")
          
            total_facturado_anio_pasado = self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)
            self.label_total_anio_pasado.setText("Total facturado anio anterior: " + str(total_facturado_anio_pasado))
            

    def refrescar_modelos_completos(self):
        print("refrescando models")
        empresa = self.selector_empresa.currentData()

        for model in self.models.values():
            model.actualizar_datos(empresa)

    
    # def refrescar_ui_completa(self):
    #     print("refrescando ui completa")
    #     # self.actualizar_kpis()
    #     # self.refrescar_modelos_completos()
    #     self.refrescar_ui()

    def crear_empresa_ui(self):
        print("Creando empresa")
        nombre = self.pedir_dato_a_user("Nueva Empresa", "Ingrese el nombre de la empresa:")
        nueva_empresa = self.controller.crear_empresa(nombre, 0, 0)
        
        self.selector_empresa.addItem(nueva_empresa.nombre, nueva_empresa)
        
        index = self.selector_empresa.count() - 1
        self.selector_empresa.setCurrentIndex(index)


    # def crear_unidad_ui(self):
    #     print("Creando unidad")
    #     empresa_actual = self.selector_empresa.currentData()

    #     if not empresa_actual: return

    #     nombre = self.pedir_dato_a_user("Nueva Unidad de Negocio", "Ingrese el nombre de la nueva unidad: de negocio")

    #     if nombre:
    #         self.controller.crear_unidad(empresa_actual.id, nombre, [], [], [])
        


        

    def eliminar_empresa_ui(self):
        empresa = self.selector_empresa.currentData()
        
        # TO DO CARTEL DE ESTAS SEGURO DE QUE DESEA ELIMINAR... ?
        
        self.eliminar_del_selector()
        self.controller.eliminar_empresa(empresa.id)


    




    def pedir_dato_a_user(self, titulo, texto_cuerpo):
        nombre, ok = QInputDialog.getText(self, titulo, texto_cuerpo)
        if not ok or not nombre.strip():
            return None
        return nombre

    def crear_selector_empresa(self):
        selector = QComboBox()

        for empresa in self.controller.obtener_empresas():
            selector.addItem(empresa.nombre, empresa)

        if selector.count() > 0:
            selector.setCurrentIndex(0)
            self.empresa_seleccionada = selector.currentData()

        else:
            # TO DO caso de que no hayan empresas disponibles directamente se deberan crear 
            # y hay que hacer un mensaje custom por pantalla
            self.crear_empresa_ui()


        return selector

    def eliminar_del_selector(self):
        empresa_index = self.selector_empresa.currentIndex()

        if empresa_index > 0:
            self.selector_empresa.removeItem(empresa_index)


    def cambio_empresa_seleccionada(self):
        empresa = self.selector_empresa.currentData()
        self.empresa_seleccionada = empresa

        if empresa is None:
            print("empresa NONE")
            return
        
        print("cambio de empresa a ", empresa.nombre)


        self.refrescar_ui()





    def refrescar_ui(self):
        # empresa = self.selector_empresa.currentData()
        empresa = self.selector_empresa.currentData()

        if empresa is None:
            return
        
        self.empresa_seleccionada = empresa

        self.actualizar_kpi(empresa)
        # self.actualizar_tablas(empresa)

        self.tab_carga.refrescar(empresa)


    # def actualizar_kpi(self, empresa):
    #     self.label_venta_anual.setText(
    #         f"Objetivo Anual: {self.controller.obtener_ventas_anuales_proyectadas(empresa)}"
    #     )

    #     self.label_venta_mensual.setText(
    #         f"Objetivo Mensual: {self.controller.obtener_ventas_mensuales_proyectadas(empresa)}"
    #     )

    #     self.label_total_anio_pasado.setText(
    #         f"Total facturado año anterior: {self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)}"
    #     )

    def actualizar_kpi(self, empresa):
        # Forzamos una actualización por las dudas si el objeto cambió
        v_anual = self.controller.obtener_ventas_anuales_proyectadas(empresa)
        v_mensual = self.controller.obtener_ventas_mensuales_proyectadas(empresa)
        v_pasada = self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)

        # Formatear con separador de miles y 2 decimales
        self.label_venta_anual.setText(f"Objetivo Anual: ${v_anual:,.2f}")
        self.label_venta_mensual.setText(f"Objetivo Mensual: ${v_mensual:,.2f}")
        self.label_total_anio_pasado.setText(f"Total anterior: ${v_pasada:,.2f}")


    def actualizar_tablas(self, empresa):
        # unidades = self.controller.obtener_datos_unidades_para_tablas_de_empresa(empresa)

        # for config in self.config_tablas:
        #     key = config["key"]
        #     model = self.models[key]

        #     model.actualizar_datos(empresa)
        
        for model in self.models.values():
            model.actualizar_datos(empresa)
    
        

