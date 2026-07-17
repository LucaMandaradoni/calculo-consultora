from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTabWidget, QStackedWidget, QAbstractItemView,
)

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.real_vs_proyectado import TablaRealVsProyeccionModel
from ui.widgets.seccion_resumen import SeccionResumen
from ui.helpers.tema import tema


class TabHistorial(QWidget):
    """
    Visor de solo lectura de los años ya cerrados.

    Reconstruye una Empresa transitoria a partir del snapshot de cada año
    (controller.empresa_historica) y la muestra con los mismos componentes que
    el Presupuesto Real: Ventas / Costos / Gastos (real sobre proyectado) +
    Resumen (resultado bruto y rentabilidad neta).
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None        # empresa viva seleccionada
        self.emp_hist = None       # empresa histórica reconstruida (transitoria)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        self.titulo = QLabel("Historial de años cerrados")
        layout.addWidget(self.titulo)

        # --- Selector de año ---
        fila = QHBoxLayout()
        fila.setSpacing(8)
        self.lbl_anio = QLabel("Año cerrado:")
        lbl = self.lbl_anio
        self.combo_anios = QComboBox()
        self.combo_anios.setFixedWidth(160)
        fila.addWidget(lbl)
        fila.addWidget(self.combo_anios)
        fila.addStretch()
        layout.addLayout(fila)

        # --- Stack: vacío vs. tablas ---
        self.stack = QStackedWidget()

        self.lbl_vacio = QLabel(
            "Todavía no hay años cerrados.\n\n"
            "Cuando cierres un ejercicio (al cambiar de año o con el botón "
            "«Cerrar año»), vas a poder consultar acá los datos de cada año."
        )
        self.lbl_vacio.setAlignment(Qt.AlignCenter)
        self.lbl_vacio.setWordWrap(True)

        self.contenido = self._construir_contenido()

        self.stack.addWidget(self.lbl_vacio)    # índice 0
        self.stack.addWidget(self.contenido)    # índice 1
        layout.addWidget(self.stack, stretch=1)

        self.combo_anios.currentIndexChanged.connect(self._cambio_anio)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        self.titulo.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {c['texto']};")
        self.lbl_anio.setStyleSheet(f"font-weight: 600; color: {c['texto']};")
        self.lbl_vacio.setStyleSheet(f"color: {c['texto_sec']}; font-size: 14px;")

    # ------------------------------------------------------------------ UI

    def _construir_contenido(self):
        contenedor = QWidget()
        lay = QVBoxLayout(contenedor)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        descripcion = "Datos del año cerrado (solo lectura)."

        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas",
            descripcion=descripcion,
            model=TablaRealVsProyeccionModel(
                controller=self.controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_reales_fn=lambda uni: uni.ventas_reales,
                set_real_fn=lambda *a: None,
                proyeccion_fn=lambda emp, uni:
                    self.controller.obtener_venta_proyectada(emp, uni),
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp:
                    self.controller.facturacion_anual_real(emp),
            ),
        )

        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos",
            descripcion=descripcion,
            model=TablaRealVsProyeccionModel(
                controller=self.controller,
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_reales_fn=lambda uni: uni.obtener_costos_reales(),
                set_real_fn=lambda *a: None,
                proyeccion_fn=lambda emp, uni:
                    self.controller.obtener_costo_proyectado(emp, uni),
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp:
                    self.controller.facturacion_anual_real(emp),
            ),
        )

        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos",
            descripcion=descripcion,
            model=TablaRealVsProyeccionModel(
                controller=self.controller,
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                get_reales_fn=lambda cta: cta.gastos_reales,
                set_real_fn=lambda *a: None,
                proyeccion_fn=lambda emp, cta:
                    self.controller.obtener_gasto_proyectado(emp, cta),
                nombre_columna_0="Cuenta Contable",
                facturacion_fn=lambda emp:
                    self.controller.facturacion_anual_real(emp),
            ),
        )

        self.seccion_resumen = SeccionResumen(
            self.controller,
            series_fn=lambda emp: self.controller.resumen_series(emp, "real"),
            descripcion=(
                "Estado de resultados del año cerrado. "
                "Resultado bruto = ventas − costos. "
                "Rentabilidad neta = ventas − costos − gastos."
            ),
        )

        # Solo lectura: ninguna de las tablas debe ser editable.
        for seccion in (self.seccion_ventas, self.seccion_costos, self.seccion_gastos):
            seccion.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)

        self.tabs.addTab(self.seccion_ventas, "Ventas")
        self.tabs.addTab(self.seccion_costos, "Costos")
        self.tabs.addTab(self.seccion_gastos, "Gastos")
        self.tabs.addTab(self.seccion_resumen, "Resumen")

        lay.addWidget(self.tabs)
        return contenedor

    # --------------------------------------------------------------- refresco

    def refrescar(self, empresa):
        self.empresa = empresa
        anios = self.controller.anios_historial(empresa) if empresa else []

        # Repoblar el combo conservando, si se puede, el año elegido
        anterior = self.combo_anios.currentData()
        self.combo_anios.blockSignals(True)
        self.combo_anios.clear()
        for anio in anios:
            self.combo_anios.addItem(str(anio), anio)
        if anterior in anios:
            self.combo_anios.setCurrentIndex(anios.index(anterior))
        self.combo_anios.blockSignals(False)

        if not anios:
            self.stack.setCurrentIndex(0)   # mensaje "sin historial"
            return

        self.stack.setCurrentIndex(1)
        self._mostrar_anio(self.combo_anios.currentData())

    def _cambio_anio(self):
        anio = self.combo_anios.currentData()
        if anio is not None:
            self._mostrar_anio(anio)

    def _mostrar_anio(self, anio):
        self.emp_hist = self.controller.empresa_historica(self.empresa, anio)
        if self.emp_hist is None:
            return
        self.seccion_ventas.refrescar(self.emp_hist)
        self.seccion_costos.refrescar(self.emp_hist)
        self.seccion_gastos.refrescar(self.emp_hist)
        self.seccion_resumen.refrescar(self.emp_hist)
