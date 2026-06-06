import datetime

from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView
)

_ANO_ANTERIOR = datetime.date.today().year - 1



class SeccionParametrosEmpresa(QWidget):
    def __init__(self, controller):
        self.controller = controller
        self.empresa = None

        ## SECCION PARAMETROS GLOBALES
        ## SECCION BOTONES
        ## SECCION DE TABLAS PARA COMPLETAR

        super().__init__()
        self.controller = controller

        layout = QFormLayout(self)

        self.input_ganancia = QDoubleSpinBox()
        self.input_dolar = QDoubleSpinBox()
        self.input_gasto = QDoubleSpinBox()
        self.input_margen = QDoubleSpinBox()
        MAX_VALOR = 99999999999999.0 

        self.input_ganancia.setRange(0, MAX_VALOR)
        self.input_dolar.setRange(0, MAX_VALOR)
        self.input_gasto.setRange(0, MAX_VALOR)
        self.input_gasto.setReadOnly(True)
        self.input_margen.setRange(0, 10000)

        self.btn_info_markup = QPushButton("?")
        self.btn_info_markup.setFixedWidth(30)

        self.btn_info_gasto = QPushButton("?")
        self.btn_info_gasto.setFixedWidth(30)

        markup_layout = QHBoxLayout()
        markup_layout.addWidget(self.input_margen)
        markup_layout.addWidget(self.btn_info_markup)
        
        gasto_layout = QHBoxLayout()
        gasto_layout.addWidget(self.input_gasto)
        gasto_layout.addWidget(self.btn_info_gasto)

        layout.addRow("Ganancia esperada (USD):", self.input_ganancia)
        layout.addRow("Cotización dólar:", self.input_dolar)
        layout.addRow("Gasto mensual:", gasto_layout)
        layout.addRow("Markup:", markup_layout)

        self.btn_info_markup.clicked.connect(self.mostrar_info_markup)
        self.btn_info_gasto.clicked.connect(self.mostrar_info_gasto_mensual)

        self.input_margen.valueChanged.connect(self.cambio_margen)
        self.input_gasto.valueChanged.connect(self.cambio_gasto)
        self.input_dolar.valueChanged.connect(self.cambio_dolar)
        self.input_ganancia.valueChanged.connect(self.cambio_ganancia)



    def refrescar(self, empresa):
        self.empresa = empresa

        if not empresa:
            return

        
        self.input_margen.blockSignals(True)
        self.input_gasto.blockSignals(True)
        self.input_dolar.blockSignals(True)
        self.input_ganancia.blockSignals(True)

        
        self.input_margen.setValue(empresa.margen)
        self.input_ganancia.setValue(empresa.rent_neta_deseada_mensual)
        self.input_gasto.setValue(empresa.gasto_mensual())
        # self.input_dolar.setValue(getattr(empresa, "dolar_blue", 0))
        
        # self.input_dolar.setValue(self.ingrese_dolar())
            # TODO Hacer que se guarde la misma cotizacion de dolar
            # para TODAS LAS EMPRESAS. Es un valor global
        

        
        self.input_margen.blockSignals(False)
        self.input_gasto.blockSignals(False)
        self.input_dolar.blockSignals(False)
        self.input_ganancia.blockSignals(False)


    def obtener_empresa_actual(self):
        return self.empresa
        # return getattr(self, "empresa", None)



    def cambio_margen(self, valor):
        empresa = self.obtener_empresa_actual()
        if not empresa:
            return
        self.controller.actualizar_margen(empresa, valor)

    def cambio_gasto(self, valor):
        empresa = self.obtener_empresa_actual()
        if empresa:
            self.controller.actualizar_gasto(empresa, valor)

    def cambio_dolar(self, valor):
        empresa = self.obtener_empresa_actual()
        if empresa:
            self.controller.actualizar_dolar(empresa, valor)

    def cambio_ganancia(self, valor):
        empresa = self.obtener_empresa_actual()
        if empresa:
            self.controller.actualizar_ganancia(empresa, valor)


    def mostrar_info_markup(self):
        QMessageBox.information(
            self,
            "¿Qué es el markup?",
            "El markup es el porcentaje que se suma al costo para definir el precio de venta.\n\nEj: costo 100, markup 50% → precio 150"
        )


    def mostrar_info_gasto_mensual(self):
        QMessageBox.information(
            self,
            "¿De donde sale este valor?",
            f"Se toma como referencia el gasto total del mes de noviembre de {_ANO_ANTERIOR}"
        )


class SeccionAccionesUnidades(QWidget):
    def __init__(self):
        super().__init__()

        layout = QHBoxLayout(self)

        self.btn_crear_unidad = QPushButton("+ Crear Unidad")
        self.btn_eliminar_unidad = QPushButton("- Eliminar Unidad")

        self.btn_crear_cuenta_contable = QPushButton("+ Crear Cuenta contable")
        self.btn_eliminar_cuenta_contable = QPushButton("- Eliminar Cuenta contable")

        layout.addWidget(self.btn_crear_unidad)
        layout.addWidget(self.btn_eliminar_unidad)

        layout.addWidget(self.btn_crear_cuenta_contable)
        layout.addWidget(self.btn_eliminar_cuenta_contable)

        layout.addStretch()