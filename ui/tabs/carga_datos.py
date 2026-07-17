import datetime

from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView, QTabWidget, QScrollArea
)

_ANO_ACTUAL = datetime.date.today().year
_ANO_ANTERIOR = _ANO_ACTUAL - 1

from ui.widgets.secciones import SeccionParametrosEmpresa, SeccionAccionesUnidades
from ui.tablas.mensual import TablaMensualModel
from ui.tablas.costos import TablaCostosModel
from ui.widgets.selector_costo import ModoCostoDelegate
from ui.widgets.tabla_editable import TablaEditable
from ui.widgets.acciones_tablas import BarraAccionesTabla
from ui.helpers.tablas import hacer_tabla_proporcional, ajustar_anchos_proporcionales
from ui.helpers.tema import tema
from ui.helpers.iconos import icono



class SeccionTablaMensual(QWidget):
    def __init__(self, titulo, model, descripcion = None, acciones = None):


        super().__init__()
        layout = QVBoxLayout(self)
        # layout.setContentsMargins(0, 5, 0, 5)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)
        
        self.label = QLabel(titulo)
        self._tiene_desc = bool(descripcion)

        if descripcion:
            self.descripcion = QLabel(descripcion)
            self.descripcion.setWordWrap(True)
            layout.addWidget(self.descripcion)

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
            

        
        # Anchos: cada columna al ancho de su contenido (nada se corta) y el
        # espacio sobrante repartido en partes iguales (sin columna gigante).
        self.tabla.horizontalHeader().setMinimumSectionSize(46)
        hacer_tabla_proporcional(self.tabla)
        self.tabla.setAlternatingRowColors(True)


        self.tabla.setAlternatingRowColors(True)
        # self.tabla.setStyleSheet("""
        #     QTableView {
        #         gridline-color: #dcdcdc;
        #     }
        # """)


        self.tabla.verticalHeader().setVisible(False)
        self.tabla.verticalHeader().setDefaultSectionSize(36)

        self.tabla.setShowGrid(True)

        # self.tabla.setStyleSheet("""
        #     QTableView {
        #         gridline-color: #d0d0d0;
        #         background: white;
        #         alternate-background-color: #f7f7f7;
        #         selection-background-color: #cce5ff;
        #         font-size: 12px;
        #     }

        #     QHeaderView::section {
        #         background-color: #e9ecef;
        #         padding: 4px;
        #         border: 1px solid #d0d0d0;
        #         font-weight: bold;
        #     }
        # """)

        self.tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.tabla.setMinimumHeight(320)


        layout.addWidget(self.label)
        

        if descripcion:
            layout.addWidget(self.descripcion)

        layout.addWidget(self.tabla)

        if acciones:
            self.acciones = acciones
            layout.addWidget(self.acciones)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        self.label.setStyleSheet(
            f"font-size: 18px; font-weight: 700; color: {c['texto']}; margin-bottom: 6px;"
        )
        if self._tiene_desc:
            self.descripcion.setStyleSheet(
                f"color: {c['texto_sec']}; font-size: 13px; margin-bottom: 4px;"
            )

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)

        if isinstance(self.model, TablaCostosModel):

            for row in range(len(self.model.items)):

                index = self.model.index(row, 1)

                self.tabla.openPersistentEditor(index)

        # Re-ajustar los anchos al nuevo contenido (números más largos, etc.)
        ajustar_anchos_proporcionales(self.tabla)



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
        layout_principal.setSpacing(16)
        layout_principal.setContentsMargins(12, 12, 12, 12)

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


        # SECCION VENTAS PASADAS

        self.seccion_ventas = self.crear_seccion_mensual(
            titulo="Ventas del Año Pasado",
            descripcion="💡 Doble clic en el nombre de una unidad para renombrarla.",
            items_fn=lambda emp: emp.unidades,
            nombre_fn=lambda uni: uni.nombre,
            valores_fn=lambda uni: uni.ventas_pasadas,
            atributo_guardado="ventas_pasadas",
            nombre_columna="Unidad",
            acciones=acciones_unidades,
            tipo_tabla=TablaMensualModel,
            set_nombre_fn=lambda emp, item, nombre:
                # self.controller.renombrar_unidad(item.id, nombre),
                self.controller.renombrar_item(item.id, nombre, self.empresa, self.empresa.unidades),
                
        )

        # SECCION COSTOS OPERATIVOS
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
                nombre_columna_0="Unidad"
            )
        )


        # SECCION GASTOS
        self.seccion_gastos = self.crear_seccion_mensual(
            titulo="Gastos de la Estructura",
            descripcion=(
                "💡 Doble clic en el nombre de una cuenta para renombrarla. "
                "La columna «Prom./mes» es el total anual dividido en 12 "
                "(cuánto sale por mes en promedio)."
            ),
            items_fn=lambda emp: emp.cuentas_contables,
            nombre_fn=lambda cta: cta.nombre,
            valores_fn=lambda cta: cta.gastos_mes_a_mes,
            atributo_guardado="gastos_mes_a_mes",
            nombre_columna="Cuenta Contable",
            acciones=acciones_ctas,
            tipo_tabla=TablaMensualModel,
            set_nombre_fn=lambda emp, item, nombre:
                self.controller.renombrar_item(item.id, nombre, self.empresa, self.empresa.cuentas_contables),
            mostrar_promedio=True,
        )

        layout_principal.addWidget(self.parametros)

        # Cada tabla tiene una pequeña tab propia. Las tres llevan el año pasado
        # en el nombre (los datos reales del año en curso viven en «Presupuesto Real»).
        self.tabs_tablas = QTabWidget()
        self.tabs_tablas.setDocumentMode(True)

        self.tabs_tablas.addTab(self.seccion_ventas, f"Ventas {_ANO_ANTERIOR}")
        self.tabs_tablas.addTab(self.seccion_costos, f"Costos {_ANO_ANTERIOR}")
        self.tabs_tablas.addTab(self.seccion_gastos, f"Gastos estructura {_ANO_ANTERIOR}")

        layout_principal.addWidget(self.tabs_tablas)

        # bandera consultada por el MainWindow (aviso de datos reales pendientes)
        self.hay_datos_pendientes = False

        self._iconos_subtabs()
        tema.cambiado.connect(self._iconos_subtabs)

    def _iconos_subtabs(self):
        c = tema.c
        for idx, nombre in ((0, "barras"), (1, "billetera"), (2, "documento")):
            self.tabs_tablas.setTabIcon(idx, icono(nombre, c["texto_sec"], 16))

    def crear_seccion_mensual(
        self,
        titulo,
        items_fn,
        nombre_fn,
        valores_fn,
        atributo_guardado,
        nombre_columna,
        acciones=None,
        descripcion=None,
        tipo_tabla = None,
        set_nombre_fn=None,
        mostrar_promedio=False
    ):
        return SeccionTablaMensual(
            titulo=titulo,
            descripcion=descripcion,
            acciones=acciones,
            model=tipo_tabla(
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
                nombre_columna_0=nombre_columna,
                set_nombre_fn=set_nombre_fn,
                mostrar_promedio=mostrar_promedio
            )
        )


    def refrescar(self, empresa):
        self.empresa = empresa
        self.parametros.refrescar(empresa)

        self._actualizar_etiquetas_anio(empresa)

        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        self.seccion_gastos.refrescar(empresa)

        self.actualizar_avisos(empresa)

    def _actualizar_etiquetas_anio(self, empresa):
        """Sincroniza los títulos con el año base de la empresa (no con el reloj)."""
        if empresa is None:
            return
        anterior = empresa.anio_base - 1

        self.tabs_tablas.setTabText(0, f"Ventas {anterior}")
        self.tabs_tablas.setTabText(1, f"Costos {anterior}")
        self.tabs_tablas.setTabText(2, f"Gastos estructura {anterior}")
        self.seccion_ventas.label.setText(f"Ventas del Año Pasado ({anterior})")
        self.seccion_costos.label.setText(f"Costos Operativos ({anterior})")
        self.seccion_gastos.label.setText(f"Gastos de la Estructura ({anterior})")

    def actualizar_avisos(self, empresa):
        """Deja registrado si hay meses reales pendientes (el aviso se muestra en
        la nav y en la tab «Presupuesto Real», donde ahora viven esos datos)."""
        if empresa is None:
            return
        self.hay_datos_pendientes = bool(
            self.controller.meses_pendientes_datos_reales(empresa)
        )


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
