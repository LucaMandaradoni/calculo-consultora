"""Tab «Historial»: visor de solo lectura de los años ya cerrados."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from ui.helpers.tema import tema
from ui.tablas.real_vs_proyectado import TablaRealVsProyeccionModel
from ui.tabs.tab_economica import TabEconomica
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.seccion_tabla import SeccionTablaMensual
from ui.helpers.escala import escala

DESCRIPCION = "Datos del año cerrado (solo lectura)."

DESCRIPCION_RESUMEN = (
    "Estado de resultados del año cerrado. "
    "Resultado bruto = ventas − costos. "
    "Rentabilidad neta = ventas − costos − gastos."
)

SIN_HISTORIAL = (
    "Todavía no hay años cerrados.\n\n"
    "Cuando cierres un ejercicio (al cambiar de año o con el botón «Cerrar año»), "
    "vas a poder consultar acá los datos de cada año."
)


class TabHistorial(TabEconomica):
    """
    Reconstruye una Empresa transitoria a partir del snapshot de cada año
    (`controller.empresa_historica`) y la muestra con los mismos componentes que
    el Presupuesto Real.
    """

    def __init__(self, controller):
        self.emp_hist = None      # empresa historica reconstruida (transitoria)
        super().__init__(controller)
        self.combo_anios.currentIndexChanged.connect(self._cambio_anio)
        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def widgets_encima_de_las_tabs(self):
        # Título y selector de año en UNA línea.
        self.titulo = QLabel("Años cerrados")

        self.lbl_anio = QLabel("Año:")
        self.combo_anios = QComboBox()
        self.combo_anios.setMinimumWidth(160)
        selector = QWidget()
        fila = QHBoxLayout(selector)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(8)
        fila.addWidget(self.titulo)
        fila.addSpacing(16)
        fila.addWidget(self.lbl_anio)
        fila.addWidget(self.combo_anios)
        fila.addStretch()

        self.lbl_vacio = QLabel(SIN_HISTORIAL)
        self.lbl_vacio.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.lbl_vacio.setWordWrap(True)

        return [selector, self.lbl_vacio]

    def _aplicar_tema(self):
        c = tema.c
        self.titulo.setStyleSheet(f"font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};")
        self.lbl_anio.setStyleSheet(f"font-weight: 600; color: {c['texto']}; font-size: {escala.px(13)}px;")
        self.combo_anios.setStyleSheet(f"font-size: {escala.px(13)}px;")
        self.lbl_vacio.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(14)}px;")

    # ------------------------------- secciones -------------------------------

    def _seccion_historica(self, titulo, items_fn, nombre_fn, reales_fn, proyeccion_fn,
                           nombre_columna):
        controller = self.controller
        return SeccionTablaMensual(
            titulo=titulo,
            descripcion=DESCRIPCION,
            model=TablaRealVsProyeccionModel(
                controller=controller,
                get_items_fn=items_fn,
                get_nombre_fn=nombre_fn,
                get_reales_fn=reales_fn,
                # Un año cerrado no se edita: no hay a donde escribir.
                set_real_fn=None,
                proyeccion_fn=proyeccion_fn,
                nombre_columna_0=nombre_columna,
                facturacion_fn=controller.facturacion_anual_real,
            ),
        ).solo_lectura()

    def crear_secciones(self):
        controller = self.controller
        self.seccion_ventas = self._seccion_historica(
            "Ventas", lambda emp: emp.unidades, lambda uni: uni.nombre,
            lambda uni: uni.ventas_reales, controller.obtener_venta_proyectada, "Unidad")
        self.seccion_costos = self._seccion_historica(
            "Costos", lambda emp: emp.items_costo(), lambda item: item.nombre,
            lambda item: item.obtener_costos_reales(),
            controller.obtener_costo_proyectado, "Unidad")
        self.seccion_gastos = self._seccion_historica(
            "Gastos", lambda emp: emp.cuentas_contables, lambda cta: cta.nombre,
            lambda cta: cta.gastos_reales,
            controller.obtener_gasto_proyectado, "Cuenta Contable")
        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "real"),
            descripcion=DESCRIPCION_RESUMEN,
        )
        return [
            ("Ventas", self.seccion_ventas),
            ("Costos", self.seccion_costos),
            ("Gastos", self.seccion_gastos),
            ("Resumen", self.seccion_resumen),
        ]

    # -------------------------------- refresco --------------------------------

    def refrescar(self, empresa):
        self.empresa = empresa
        anios = self.controller.anios_historial(empresa) if empresa else []
        self._repoblar_anios(anios)

        hay_historial = bool(anios)
        self.lbl_vacio.setVisible(not hay_historial)
        self.lbl_anio.setVisible(hay_historial)
        self.combo_anios.setVisible(hay_historial)
        self.tabs.setVisible(hay_historial)
        if hay_historial:
            self._mostrar_anio(self.combo_anios.currentData())

    def _repoblar_anios(self, anios):
        """Repuebla el combo conservando, si se puede, el año que estaba elegido."""
        elegido = self.combo_anios.currentData()
        self.combo_anios.blockSignals(True)
        self.combo_anios.clear()
        for anio in anios:
            self.combo_anios.addItem(str(anio), anio)
        if elegido in anios:
            self.combo_anios.setCurrentIndex(anios.index(elegido))
        self.combo_anios.blockSignals(False)

    def _cambio_anio(self):
        anio = self.combo_anios.currentData()
        if anio is not None:
            self._mostrar_anio(anio)

    def _mostrar_anio(self, anio):
        """Las secciones se refrescan contra la empresa HISTORICA, no la viva."""
        self.emp_hist = self.controller.empresa_historica(self.empresa, anio)
        if self.emp_hist is None:
            return
        for seccion in self.secciones:
            seccion.refrescar(self.emp_hist)
