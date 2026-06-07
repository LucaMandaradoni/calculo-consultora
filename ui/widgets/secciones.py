import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout, QGridLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView, QFrame, QButtonGroup
)

from ui.helpers.estilos import (
    COLOR_PRIMARIO, COLOR_TEXTO_SECUNDARIO, COLOR_TEXTO_PRINCIPAL,
    COLOR_BORDE, COLOR_BLANCO,
)

_ANO_ANTERIOR = datetime.date.today().year - 1

MAX_VALOR = 99999999999999.0

_ESTILO_INPUT = f"""
    QDoubleSpinBox {{
        border: 1px solid {COLOR_BORDE};
        border-radius: 8px;
        padding: 7px 10px;
        background: {COLOR_BLANCO};
        font-size: 13px;
        min-height: 20px;
    }}
    QDoubleSpinBox:focus {{ border: 1px solid {COLOR_PRIMARIO}; }}
    QDoubleSpinBox:read-only {{ background: #f1f5f9; color: {COLOR_TEXTO_SECUNDARIO}; }}
"""

_ESTILO_BTN_INFO = f"""
    QPushButton {{
        border: 1px solid {COLOR_BORDE};
        border-radius: 13px;
        background: {COLOR_BLANCO};
        color: {COLOR_PRIMARIO};
        font-weight: 700;
    }}
    QPushButton:hover {{ background: #eff6ff; }}
"""

_ESTILO_BTN_MONEDA = f"""
    QPushButton {{
        border: 1px solid {COLOR_BORDE};
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 600;
        background: {COLOR_BLANCO};
        color: {COLOR_TEXTO_SECUNDARIO};
    }}
    QPushButton:checked {{
        background: {COLOR_PRIMARIO};
        color: white;
        border-color: {COLOR_PRIMARIO};
    }}
    QPushButton:hover:!checked {{ background: #f1f5f9; }}
"""


class SeccionParametrosEmpresa(QFrame):
    """Panel-tarjeta con los parámetros de la empresa (grilla 2×2)."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        self.setObjectName("PanelParametros")
        self.setStyleSheet(f"""
            #PanelParametros {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 14px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(12)

        titulo = QLabel("Parámetros de la empresa")
        titulo.setStyleSheet("font-size: 15px; font-weight: 700;")
        root.addWidget(titulo)

        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)

        # Inputs
        self.input_ganancia = QDoubleSpinBox()
        self.input_dolar = QDoubleSpinBox()
        self.input_gasto = QDoubleSpinBox()
        self.input_margen = QDoubleSpinBox()

        for sp in (self.input_ganancia, self.input_dolar, self.input_gasto, self.input_margen):
            sp.setStyleSheet(_ESTILO_INPUT)
            sp.setButtonSymbols(QDoubleSpinBox.NoButtons)

        self.input_ganancia.setRange(0, MAX_VALOR)
        self.input_ganancia.setPrefix("US$ ")  # se sobreescribe en _aplicar_moneda_ui al refrescar
        self.input_dolar.setRange(0, MAX_VALOR)
        self.input_dolar.setPrefix("$ ")
        self.input_gasto.setRange(0, MAX_VALOR)
        self.input_gasto.setPrefix("$ ")
        self.input_gasto.setReadOnly(True)
        self.input_margen.setRange(0, 10000)
        self.input_margen.setSuffix(" %")

        self.btn_info_markup = QPushButton("?")
        self.btn_info_markup.setFixedSize(26, 26)
        self.btn_info_markup.setCursor(Qt.PointingHandCursor)
        self.btn_info_markup.setStyleSheet(_ESTILO_BTN_INFO)

        self.btn_info_gasto = QPushButton("?")
        self.btn_info_gasto.setFixedSize(26, 26)
        self.btn_info_gasto.setCursor(Qt.PointingHandCursor)
        self.btn_info_gasto.setStyleSheet(_ESTILO_BTN_INFO)

        # Toggle USD / ARS para la ganancia
        self.btn_usd = QPushButton("US$")
        self.btn_ars = QPushButton("ARS")
        for btn in (self.btn_usd, self.btn_ars):
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(_ESTILO_BTN_MONEDA)
            btn.setFixedHeight(32)
        self.btn_usd.setStyleSheet(
            _ESTILO_BTN_MONEDA + "QPushButton { border-radius: 6px 0 0 6px; border-right: none; }"
        )
        self.btn_ars.setStyleSheet(
            _ESTILO_BTN_MONEDA + "QPushButton { border-radius: 0 6px 6px 0; }"
        )
        self._grupo_moneda = QButtonGroup(self)
        self._grupo_moneda.setExclusive(True)
        self._grupo_moneda.addButton(self.btn_usd, 0)
        self._grupo_moneda.addButton(self.btn_ars, 1)
        self.btn_usd.setChecked(True)

        toggle_moneda = QHBoxLayout()
        toggle_moneda.setSpacing(0)
        toggle_moneda.addWidget(self.btn_usd)
        toggle_moneda.addWidget(self.btn_ars)
        toggle_moneda.addStretch()

        # Fila 0: Ganancia | Markup
        lbl_ganancia_fila = QVBoxLayout()
        lbl_ganancia_fila.setSpacing(4)
        lbl_ganancia_fila.addWidget(self._lbl("Ganancia neta esperada (mensual)"))
        lbl_ganancia_fila.addLayout(toggle_moneda)

        grid.addLayout(lbl_ganancia_fila, 0, 0)
        grid.addWidget(self.input_ganancia, 0, 1)
        grid.addWidget(self._lbl("Markup"), 0, 2)
        grid.addLayout(self._con_boton(self.input_margen, self.btn_info_markup), 0, 3)

        # Fila 1: Dólar | Gasto mensual
        grid.addWidget(self._lbl("Cotización dólar"), 1, 0)
        grid.addWidget(self.input_dolar, 1, 1)
        grid.addWidget(self._lbl("Gasto mensual (automático)"), 1, 2)
        grid.addLayout(self._con_boton(self.input_gasto, self.btn_info_gasto), 1, 3)

        root.addLayout(grid)

        self.lbl_hint_gasto = QLabel(
            f"💡 El gasto mensual se calcula solo con el total de gastos de noviembre "
            f"de {_ANO_ANTERIOR} (pestaña «Gastos estructura»)."
        )
        self.lbl_hint_gasto.setWordWrap(True)
        self.lbl_hint_gasto.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px;"
        )
        root.addWidget(self.lbl_hint_gasto)

        # Conexiones (el gasto es derivado: NO se edita a mano)
        self.btn_info_markup.clicked.connect(self.mostrar_info_markup)
        self.btn_info_gasto.clicked.connect(self.mostrar_info_gasto_mensual)
        self.input_margen.valueChanged.connect(self.cambio_margen)
        self.input_dolar.valueChanged.connect(self.cambio_dolar)
        self.input_ganancia.valueChanged.connect(self.cambio_ganancia)
        self.btn_usd.clicked.connect(lambda: self._cambiar_moneda("USD"))
        self.btn_ars.clicked.connect(lambda: self._cambiar_moneda("ARS"))

        # El gasto mensual se recalcula al cambiar cualquier valor (p.ej. gastos de noviembre)
        self.controller.valor_unidades_cambiado.connect(self._refrescar_gasto_calculado)

    def _lbl(self, texto):
        lbl = QLabel(texto)
        lbl.setStyleSheet(f"color: {COLOR_TEXTO_PRINCIPAL}; font-size: 13px; font-weight: 600;")
        return lbl

    def _con_boton(self, input_widget, boton):
        fila = QHBoxLayout()
        fila.setSpacing(6)
        fila.addWidget(input_widget, stretch=1)
        fila.addWidget(boton)
        return fila

    def refrescar(self, empresa):
        self.empresa = empresa
        if not empresa:
            return

        for sp in (self.input_margen, self.input_gasto, self.input_dolar, self.input_ganancia):
            sp.blockSignals(True)

        self.input_margen.setValue(empresa.margen)
        self.input_ganancia.setValue(empresa.rent_neta_deseada_mensual)
        self.input_gasto.setValue(empresa.gasto_mensual())
        self.input_dolar.setValue(getattr(empresa, "cotizacion_dolar", 0.0))

        anterior = empresa.anio_base - 1
        self.lbl_hint_gasto.setText(
            f"💡 El gasto mensual se calcula solo con el total de gastos de noviembre "
            f"de {anterior} (pestaña «Gastos estructura»)."
        )

        moneda = getattr(empresa, "moneda_ganancia", "USD")
        self._aplicar_moneda_ui(moneda)

        for sp in (self.input_margen, self.input_gasto, self.input_dolar, self.input_ganancia):
            sp.blockSignals(False)

    def _cambiar_moneda(self, moneda):
        if not self.empresa:
            return
        self._aplicar_moneda_ui(moneda)
        self.controller.actualizar_moneda_ganancia(self.empresa, moneda)

    def _aplicar_moneda_ui(self, moneda):
        """Actualiza el prefijo y el estado de los botones sin emitir señales."""
        self.btn_usd.blockSignals(True)
        self.btn_ars.blockSignals(True)
        if moneda == "ARS":
            self.btn_ars.setChecked(True)
            self.input_ganancia.setPrefix("$ ")
        else:
            self.btn_usd.setChecked(True)
            self.input_ganancia.setPrefix("US$ ")
        self.btn_usd.blockSignals(False)
        self.btn_ars.blockSignals(False)

    def _refrescar_gasto_calculado(self):
        """Mantiene sincronizado el gasto mensual con los gastos de noviembre."""
        if not self.empresa:
            return
        self.input_gasto.blockSignals(True)
        self.input_gasto.setValue(self.empresa.gasto_mensual())
        self.input_gasto.blockSignals(False)

    def obtener_empresa_actual(self):
        return self.empresa

    def cambio_margen(self, valor):
        if self.empresa:
            self.controller.actualizar_margen(self.empresa, valor)

    def cambio_dolar(self, valor):
        if self.empresa:
            self.controller.actualizar_dolar(self.empresa, valor)

    def cambio_ganancia(self, valor):
        if self.empresa:
            self.controller.actualizar_ganancia(self.empresa, valor)

    def mostrar_info_markup(self):
        QMessageBox.information(
            self,
            "¿Qué es el markup?",
            "El markup es el porcentaje que se le suma al costo para definir el "
            "precio de venta.\n\nEjemplo: costo $100 + markup 50% → precio $150."
        )

    def mostrar_info_gasto_mensual(self):
        anterior = self.empresa.anio_base - 1 if self.empresa else _ANO_ANTERIOR
        QMessageBox.information(
            self,
            "¿De dónde sale el gasto mensual?",
            "Es un valor calculado automáticamente: se toma el total de los gastos "
            f"de la estructura del mes de noviembre de {anterior}.\n\n"
            "Si cargás o cambiás esos gastos, este número se actualiza solo."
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