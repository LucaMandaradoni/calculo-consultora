from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QTabWidget, QMainWindow,
    QTableView, QFrame, QPushButton, QTableWidget, QTableWidgetItem,
    QInputDialog, QHeaderView, QGraphicsDropShadowEffect
)

from ui.tabs.carga_datos import TabCargaDatos
from ui.tabs.proyeccion_economica import TabProyeccion
from ui.tabs.presupuesto_real import TabPresupuestoEconomicoReal
from ui.tabs.graficos import TabGraficos
from ui.tabs.inflacion_rubro import TabInflacionRubro
from ui.helpers.estilos import *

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
        self.tab_presupuesto_real = TabPresupuestoEconomicoReal(self.controller)
        self.tab_graficos = TabGraficos(self.controller)
        self.tab_inflacion = TabInflacionRubro(self.controller)

        self._titulo_tab_carga = "📥  CARGA DE DATOS"
        self._titulo_tab_real = "📊  PRESUPUESTO REAL"

        self._idx_tab_carga = self.tabs.addTab(self.tab_carga, self._titulo_tab_carga)
        self.tabs.addTab(self.tab_proyecciones, "📈  PROYECCIÓN ECONÓMICA")
        self._idx_tab_real = self.tabs.addTab(self.tab_presupuesto_real, self._titulo_tab_real)
        self._idx_tab_graficos = self.tabs.addTab(self.tab_graficos, "📉  DESVÍOS")
        self.tabs.addTab(self.tab_inflacion, "💸 INFLACION DEL RUBRO")

        main_layout.addWidget(self.tabs)




    def conectar_signals(self):

        
        self.selector_empresa.currentIndexChanged.connect(self.refrescar_ui)
            # TO DO solo actualizar selector
    
        self.boton_crear_empresa.clicked.connect(self.crear_empresa_ui)
        self.boton_eliminar_empresa.clicked.connect(self.eliminar_empresa_ui)




        # self.controller.data_changed.connect(self.refrescar_ui)
        self.controller.empresa_lista_cambiada.connect(self.refrescar_ui)
        self.controller.estructura_empresa_cambiada.connect(self.refrescar_ui)

        self.controller.valor_unidades_cambiado.connect(self.actualizar_kpis)
        self.controller.valor_unidades_cambiado.connect(self._on_valores_cambiados)

        self.tabs.currentChanged.connect(self._on_tab_changed)



    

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
        self.tab_presupuesto_real.refrescar(empresa)
        self.tab_graficos.refrescar(empresa)
        self.tab_inflacion.refrescar(empresa)

        self._actualizar_badges_datos_reales()


    def _actualizar_badges_datos_reales(self):
        """Agrega/saca el ⚠️ en las tabs de Carga y Presupuesto real."""
        pendiente = getattr(self.tab_carga, "hay_datos_pendientes", False)
        sufijo = "   ⚠️" if pendiente else ""
        self.tabs.setTabText(self._idx_tab_carga, self._titulo_tab_carga + sufijo)
        self.tabs.setTabText(self._idx_tab_real, self._titulo_tab_real + sufijo)


    def _on_valores_cambiados(self):
        """Tras editar un valor: recalcula avisos de datos reales y badges."""
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        self.tab_carga.actualizar_avisos(empresa)
        self._actualizar_badges_datos_reales()


    def _on_tab_changed(self, idx):
        """Al cambiar de tab, refresca la que se vuelve visible."""
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        if idx == self._idx_tab_real:
            self.tab_presupuesto_real.refrescar(empresa)
        elif idx == self._idx_tab_graficos:
            self.tab_graficos.refrescar(empresa)
        elif idx == self._idx_tab_carga:
            self.tab_carga.actualizar_avisos(empresa)
        self._actualizar_badges_datos_reales()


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