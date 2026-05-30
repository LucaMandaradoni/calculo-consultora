from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QTabWidget, QMainWindow,
    QTableView, QFrame, QPushButton, QTableWidget, QTableWidgetItem,
    QInputDialog, QHeaderView, QGraphicsDropShadowEffect
)

from ui.tab_unidades import TabCargaDatos, TabPresupuestoEconomico, TabPresupuestoEconomicoReal
from ui.tab_presupuesto_economico import TabProyeccion
from ui.estilos import *

from PySide6.QtCore import Qt




class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Consultora Pro - Business Intelligence")
        self.resize(1300, 850) # Un poco más ancho para las tablas
        self.setStyleSheet(GLOBAL_STYLES)
        self.crear_ui()
        self.conectar_signals()
        self.refrescar_ui()

    def crear_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(24)
        main_layout.setContentsMargins(30, 30, 30, 30)

        # 1. Header: Empresa y Acciones Globales
        header_layout = QHBoxLayout()
        
        selector_container = QVBoxLayout()
        lbl_hint = QLabel("EMPRESA SELECCIONADA")
        lbl_hint.setStyleSheet(f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px; font-weight: 700;")
        self.selector_empresa = self.crear_selector_empresa()

        self.boton_crear_empresa = QPushButton("+ Crear Empresa")    
        self.boton_eliminar_empresa = QPushButton("- Eliminar Empresa")

        self.selector_empresa.setFixedWidth(350)
        selector_container.addWidget(lbl_hint)
        selector_container.addWidget(self.selector_empresa)
        
        header_layout.addLayout(selector_container)
        header_layout.addStretch()
        
        btn_style = f"padding: 10px 20px; font-size: 13px; border-radius: 10px;"
        self.boton_crear_empresa.setStyleSheet(ESTILO_BOTON_PRIMARIO)
        self.boton_eliminar_empresa.setStyleSheet(ESTILO_BOTON_PELIGRO)
        
        header_layout.addWidget(self.boton_crear_empresa)
        header_layout.addWidget(self.boton_eliminar_empresa)
        
        main_layout.addLayout(header_layout)

        # 2. KPIs (Resumen visual)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)
        
        # Usamos colores temáticos para los KPIs
        card_anual, self.label_venta_anual = self.crear_kpi_card("Objetivo de Venta Anual", "$0", COLOR_PRIMARIO)
        card_mensual, self.label_venta_mensual = self.crear_kpi_card("Objetivo de Venta Mensual", "$0", "#4f46e5")
        card_pasado, self.label_total_anio_pasado = self.crear_kpi_card("Histórico Año Anterior", "$0", COLOR_TEXTO_PRINCIPAL)
        
        cards_layout.addWidget(card_anual)
        cards_layout.addWidget(card_mensual)
        cards_layout.addWidget(card_pasado)
        main_layout.addLayout(cards_layout)

        # 3. Área de Contenido (Tabs)
        self.tabs = QTabWidget()
        self.tab_carga = TabCargaDatos(self.controller)
        self.tab_proyecciones = TabProyeccion(self.controller)
        
        self.tabs.addTab(self.tab_carga, "📥  CARGA DE DATOS")
        self.tabs.addTab(self.tab_proyecciones, "📈  PROYECCIÓN ECONÓMICA")
        
        main_layout.addWidget(self.tabs)

    # def __init__(self, controller):
    #     super().__init__()
    #     self.controller = controller

    #     self.setWindowTitle("Consultora - Cálculo de Proyecciones")
    #     self.resize(1200, 700)
    #     self.aplicar_estilos()

    #     self.config_tablas = [
    #         {"nombre": "Ventas Pasadas", "key": self.controller.ventas_pasadas_key()},
    #         {"nombre": "Costos", "key": self.controller.costos_key()},
    #         {"nombre": "Ventas Reales", "key": self.controller.ventas_reales_key()},
    #         {"nombre": "Gastos Estructura", "key": self.controller.gastos_pasados_key}
    #     ]



    #     # self.setStyleSheet("""
    #     #     QMainWindow {
    #     #         background-color: #f5f7fa;
    #     #     }

    #     #     QLabel {
    #     #         color: #2c3e50;
    #     #         font-size: 13px;
    #     #     }

    #     #     QComboBox {
    #     #         background: white;
    #     #         border: 1px solid #dcdfe4;
    #     #         border-radius: 8px;
    #     #         padding: 6px 10px;
    #     #         min-height: 32px;
    #     #         font-size: 13px;
    #     #     }

    #     #     QPushButton {
    #     #         background-color: #2563eb;
    #     #         color: white;
    #     #         border: none;
    #     #         border-radius: 8px;
    #     #         padding: 8px 16px;
    #     #         font-size: 13px;
    #     #         font-weight: 600;
    #     #     }

    #     #     QPushButton:hover {
    #     #         background-color: #1d4ed8;
    #     #     }

    #     #     QPushButton:pressed {
    #     #         background-color: #1e40af;
    #     #     }

    #     #     QTabWidget::pane {
    #     #         border: none;
    #     #         background: transparent;
    #     #     }

    #     #     QTabBar::tab {
    #     #         background: #e5e7eb;
    #     #         padding: 10px 18px;
    #     #         margin-right: 4px;
    #     #         border-top-left-radius: 8px;
    #     #         border-top-right-radius: 8px;
    #     #         font-size: 13px;
    #     #     }

    #     #     QTabBar::tab:selected {
    #     #         background: white;
    #     #         font-weight: bold;
    #     #     }

    #     #     QTableView {
    #     #         background: white;
    #     #         border-radius: 10px;
    #     #         border: 1px solid #dfe3e8;
    #     #         gridline-color: #edf0f2;
    #     #         font-size: 13px;
    #     #         selection-background-color: #dbeafe;
    #     #         alternate-background-color: #f9fafb;
    #     #     }

    #     #     QHeaderView::section {
    #     #         background-color: #f3f4f6;
    #     #         border: none;
    #     #         border-bottom: 1px solid #d1d5db;
    #     #         padding: 10px;
    #     #         font-size: 13px;
    #     #         font-weight: 600;
    #     #     }
    #     # """)


        
    #     self.models = {}
    #     self.crear_ui()
    #     self.conectar_signals()



    #     # crear_ui() setea la seleccion en la primer empresa, pero aun no habia ejecutado el conectar_signals()
    #     # por eso le doy un refresh para que active
    #     self.refrescar_ui()



    # def crear_ui(self):
    #     central = QWidget()
    #     self.setCentralWidget(central)


    #     # self.layout_principal = QVBoxLayout()

    #     self.layout_principal = QVBoxLayout()
    #     self.layout_principal.setSpacing(18)
    #     self.layout_principal.setContentsMargins(24, 24, 24, 24)

    #     central.setLayout(self.layout_principal)

    #     # Selector
    #     # self.selector_empresa = self.crear_selector_empresa()
    #     # self.layout_principal.addWidget(QLabel("Seleccionar Empresa:"))
    #     # self.layout_principal.addWidget(self.selector_empresa)

    #     # TOP BAR

    #     top_bar = QHBoxLayout()

    #     label_empresa = QLabel("Empresa")
    #     label_empresa.setStyleSheet("""
    #         font-size: 14px;
    #         font-weight: 600;
    #     """)

    #     self.selector_empresa = self.crear_selector_empresa()

    #     self.boton_crear_empresa = QPushButton("+ Crear Empresa")
    #     self.boton_eliminar_empresa = QPushButton("- Eliminar Empresa")

    #     top_bar.addWidget(label_empresa)
    #     top_bar.addWidget(self.selector_empresa, 1)

    #     top_bar.addSpacing(12)

    #     top_bar.addWidget(self.boton_crear_empresa)
    #     top_bar.addWidget(self.boton_eliminar_empresa)

    #     self.layout_principal.addLayout(top_bar)


    #     # Objetivos KPIS
    #     # self.header_kpi = QFrame()
    #     # self.header_kpi.setFrameShape(QFrame.StyledPanel)
    #     # self.header_kpi.setStyleSheet("background-color: #f8f9fa; border-radius: 5px;")

 
    #     # metas_layout = QHBoxLayout()
    #     # self.titulo_proyeccion = QLabel("Proyeccion economica")
            
    #     # ventas_anual_requeridas = self.controller.obtener_ventas_anuales_proyectadas(self.empresa_seleccionada)
    #     # self.label_venta_anual = QLabel("Objetivo Anual: " + str(ventas_anual_requeridas))
    #     # self.label_venta_anual.setStyleSheet("font-size: 12px; font-weight: bold; color: #2c3e50;")

    #     # ventas_mes_requeridas = self.controller.obtener_ventas_mensuales_proyectadas(self.empresa_seleccionada)
    #     # self.label_venta_mensual = QLabel("Objetivo Mensual: " + str(ventas_mes_requeridas))
    #     # self.label_venta_mensual.setStyleSheet("font-size: 12px; font-weight: bold; color: #2c3e50;")

    #     # total_facturado_anio_pasado = self.controller.obtener_total_facturado_ventas_pasadas(self.empresa_seleccionada.id)
    #     # self.label_total_anio_pasado = QLabel("Total facturado año anterior: " + str(total_facturado_anio_pasado))
    #     # self.label_total_anio_pasado.setStyleSheet("font-size: 12px; font-weight: bold; color: #2c3e50;")

    #     # kpi_main_layout = QVBoxLayout(self.header_kpi)        
    #     # # self.lbl_empresa.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
    #     # # kpi_main_layout.addWidget(self.lbl_empresa)

        
    #     # metas_layout.addWidget(self.titulo_proyeccion)
    #     # metas_layout.addWidget(self.label_venta_anual)
    #     # metas_layout.addWidget(self.label_venta_mensual)
    #     # metas_layout.addWidget(self.label_total_anio_pasado)
        
        
    #     # kpi_main_layout.addLayout(metas_layout)
    #     # # self.layout_principal.addWidget(self.header_kpi) 
    #     # # kpi_main_layout.addWidget(self.header_kpi)
        
    #     # self.layout_principal.addWidget(self.header_kpi)

    #     # KPI CARDS

    #     cards_layout = QHBoxLayout()
    #     cards_layout.setSpacing(16)

    #     card_anual, self.label_venta_anual = self.crear_kpi_card(
    #         "Objetivo anual",
    #         "$0"
    #     )

    #     card_mensual, self.label_venta_mensual = self.crear_kpi_card(
    #         "Objetivo mensual",
    #         "$0"
    #     )

    #     card_pasado, self.label_total_anio_pasado = self.crear_kpi_card(
    #         "Facturación año anterior",
    #         "$0"
    #     )

    #     cards_layout.addWidget(card_anual, 1)
    #     cards_layout.addWidget(card_mensual, 1)
    #     cards_layout.addWidget(card_pasado, 1)

    #     self.layout_principal.addLayout(cards_layout)

    #     #PESTANIAS
    #     self.tabs = QTabWidget()
    #     self.tabs.setDocumentMode(True)

    #     self.tab_carga = TabCargaDatos(self.controller)
    #     self.tab_proyecciones = TabProyeccion(self.controller)
        
    #     # self.tab_presupuesto_economico = TabPresupuestoEconomico(self.controller)
    #     # self.tab_presupuesto_economico_real = TabPresupuestoEconomicoReal(self.controller)

    #     self.tabs.addTab(self.tab_carga, "Cargar Datos")
    #     self.tabs.addTab(self.tab_proyecciones, "Proyección Económica")
        
    #     # self.tabs.addTab(self.tab_presupuesto_economico, "Presupuesto economico")
    #     # self.tabs.addTab(self.tab_presupuesto_economico_real, "Presupuesto economico real")



        
    #     self.layout_principal.addWidget(self.tabs)



    #     # # Botones
    #     # layout_botones = QHBoxLayout()
    #     # self.boton_crear_empresa = QPushButton("+ Crear Empresa")
    #     # self.boton_eliminar_empresa = QPushButton("- Eliminar Empresa")
    #     # # self.boton_crear_unidad = QPushButton("+ Crear Unidad de negocio")
        
    #     # layout_botones.addWidget(self.boton_crear_empresa)
    #     # layout_botones.addWidget(self.boton_eliminar_empresa)
        
    #     # # layout_botones.addWidget(self.boton_crear_unidad)

    #     # self.layout_principal.addLayout(layout_botones)



    def conectar_signals(self):

        
        self.selector_empresa.currentIndexChanged.connect(self.refrescar_ui)
            # TO DO solo actualizar selector
    
        self.boton_crear_empresa.clicked.connect(self.crear_empresa_ui)
        self.boton_eliminar_empresa.clicked.connect(self.eliminar_empresa_ui)




        # self.controller.data_changed.connect(self.refrescar_ui)
        self.controller.empresa_lista_cambiada.connect(self.refrescar_ui)
        self.controller.estructura_empresa_cambiada.connect(self.refrescar_ui)

        self.controller.valor_unidades_cambiado.connect(self.actualizar_kpis)



    

    def actualizar_kpis(self):
        # print("refrescando kpis")
        empresa = self.selector_empresa.currentData()

        if empresa:

            ventas_anual_requeridas = self.controller.obtener_ventas_anuales_proyectadas(empresa)
            # self.label_venta_anual.setText("Objetivo Anual: " + str(ventas_anual_requeridas))
            self.label_venta_anual.setText(f"Objetivo Anual: ${ventas_anual_requeridas:,.2f}")
          

            ventas_mes_requeridas = self.controller.obtener_ventas_mensuales_proyectadas(empresa)
            # self.label_venta_mensual.setText("Objetivo Mensual: " + str(ventas_mes_requeridas[1]))
            self.label_venta_mensual.setText(f"Objetivo Mensual: ${ventas_mes_requeridas:,.2f}")
          
            total_facturado_anio_pasado = self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)
            # self.label_total_anio_pasado.setText("Total facturado año anterior: " + str(total_facturado_anio_pasado))
            self.label_venta_anual.setText(f"Objetivo Anual: ${total_facturado_anio_pasado:,.2f}")
            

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
        self.tab_proyecciones.refrescar(empresa)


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
    


    def aplicar_estilos(self):

        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f7fa;
            }

            QLabel {
                color: #2c3e50;
                font-size: 13px;
            }

            QComboBox {
                background: white;
                border: 1px solid #dcdfe4;
                border-radius: 8px;
                padding: 6px 10px;
                min-height: 32px;
                font-size: 13px;
            }

            QPushButton {
                background-color: #2563eb;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #1d4ed8;
            }

            QPushButton:pressed {
                background-color: #1e40af;
            }

            QTabWidget::pane {
                border: none;
            }

            QTabBar::tab {
                background: #e5e7eb;
                padding: 10px 18px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-size: 13px;
            }

            QTabBar::tab:selected {
                background: white;
                font-weight: bold;
            }

            QTableView {
                background: white;
                border-radius: 10px;
                border: 1px solid #dfe3e8;
                gridline-color: #edf0f2;
                font-size: 13px;
                selection-background-color: #dbeafe;
                alternate-background-color: #f9fafb;
            }

            QHeaderView::section {
                background-color: #f3f4f6;
                border: none;
                border-bottom: 1px solid #d1d5db;
                padding: 10px;
                font-size: 13px;
                font-weight: 600;
            }

            QScrollBar:vertical {
                border: none;
                background: #f3f4f6;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical {
                background: #cbd5e1;
                min-height: 30px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background: #94a3b8;
            }
                           
        """)



    # def crear_kpi_card(self, titulo, valor):

    #     frame = QFrame()

    #     frame.setStyleSheet("""
    #         QFrame {
    #             background: white;
    #             border-radius: 12px;
    #             border: 1px solid #e5e7eb;
    #         }
    #     """)

    #     layout = QVBoxLayout(frame)
    #     layout.setContentsMargins(16, 14, 16, 14)

    #     label_titulo = QLabel(titulo)

    #     label_titulo.setStyleSheet("""
    #         color: #6b7280;
    #         font-size: 13px;
    #     """)

    #     label_valor = QLabel(valor)

    #     label_valor.setStyleSheet("""
    #         font-size: 20px;
    #         font-weight: bold;
    #         color: #111827;
    #     """)

    #     layout.addWidget(label_titulo)
    #     layout.addWidget(label_valor)


    #     shadow = QGraphicsDropShadowEffect()
    #     shadow.setBlurRadius(18)
    #     shadow.setOffset(0, 3)
    #     frame.setGraphicsEffect(shadow)

    #     return frame, label_valor

    def crear_kpi_card(self, titulo, valor, color_valor=COLOR_TEXTO_PRINCIPAL):
        frame = QFrame()
        frame.setObjectName("KPICard")
        frame.setStyleSheet(f"""
            #KPICard {{
                background: {COLOR_BLANCO};
                border-radius: 16px;
                border: 1px solid {COLOR_BORDE};
            }}
        """)
        
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 20, 20, 20)
        
        label_titulo = QLabel(titulo.upper())
        label_titulo.setStyleSheet(f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 12px; font-weight: 700; letter-spacing: 1px;")
        
        label_valor = QLabel(valor)
        label_valor.setStyleSheet(f"font-size: {FONT_SIZE_KPI_VALOR}; font-weight: 800; color: {color_valor};")
        
        layout.addWidget(label_titulo)
        layout.addWidget(label_valor)

        # La sombra necesita un QColor real
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(25)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 30)) # Sombra negra con 30/255 de opacidad
        frame.setGraphicsEffect(shadow)

        return frame, label_valor