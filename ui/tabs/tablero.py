"""
Tab «Tablero»: los indicadores de la empresa de un vistazo.

Arriba, un filtro de meses (desde / hasta, o los atajos Año · A la fecha ·
Último mes) que manda sobre todo lo demás, como el filtro de fechas de un
tablero de Data Studio. Debajo, las tarjetas del período: ventas, costos,
margen bruto, gastos de estructura, ganancia neta y punto de equilibrio, cada
una con el dato del último mes cargado. Al pie, el gráfico (mensual o
acumulado) y el detalle mes a mes.

Los números salen de lo que pasó (dato real) y, en los meses que todavía no lo
tienen, de la proyección. El punto de equilibrio se calcula con el margen bruto
del período, no con el markup (ver backend/indicadores.py).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QCursor, QPainter, QPen
from PySide6.QtCharts import (
    QBarCategoryAxis, QBarSet, QChart, QChartView, QLineSeries,
    QStackedBarSeries, QValueAxis,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QScrollArea, QSizePolicy, QTableWidget, QTableWidgetItem, QTabWidget,
    QToolTip, QVBoxLayout, QWidget,
)

from backend import indicadores as kpi
from helpers.calendario import MESES_DEL_ANIO, MESES_NOMBRES, nombre_mes
from ui.helpers.escala import escala
from ui.helpers.estilos import estilo_combo, estilos_zoom_contenido
from ui.helpers.formato import formatear_monto, formatear_porcentaje
from ui.helpers.graficos import escalar_letra
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.tabs.graficos import _COLOR_PROY, _escala
from ui.tabs.tablero_simple import (
    ESTIMADO, MIXTO, REAL, PaginaCuantoVender, PaginaEnSimple, pesos_de_100,
    sin_gastos,
)
from ui.widgets.boton_ayuda import BotonAyuda
from ui.widgets.grilla_fluida import FilaFluida, GrillaFluida

AYUDA = (
    "Los números son los reales de cada mes; donde todavía no se cargaron, se usa "
    "la proyección (en el gráfico, las barras grises). Si a un mes le falta cargar "
    "una parte, el estimado la completa con la proyección, pero «Lo que pasó» suma "
    "sólo lo que cargaste.\n\n"
    "Margen bruto % = (ventas − costos) ÷ ventas.\n"
    "Punto de equilibrio = gastos de estructura ÷ margen bruto %: es lo que hay que "
    "vender para que la ganancia neta dé cero. Se calcula con el margen que "
    "realmente dio el período, no con el markup cargado.\n\n"
    "Con «Acumulado» se ve cómo crecen las ventas contra el punto de equilibrio "
    "desde el primer mes elegido: cuando la línea de ventas pasa por encima, el "
    "período ya cubrió sus gastos.\n\n"
    "Pasá el mouse por el gráfico para ver cada valor.\n\n"
    "«En simple» responde en palabras si ganaste plata, cuánto te deja cada venta y "
    "si cubriste los gastos, y muestra adónde va la plata de las ventas. Si el "
    "período mezcla meses reales con proyectados, esas respuestas usan solo los "
    "meses cerrados y el total del período va al pie como cierre estimado; el "
    "gráfico abre en «Lo que pasó» y con «Cierre estimado» muestra el período "
    "completo con la proyección. "
    "«¿Cuánto vender?» lleva el punto de equilibrio al día a día: cuánto hay que "
    "vender por día (y cuántas ventas) para no perder plata."
)

PRESET_ANIO = "anio"
PRESET_A_LA_FECHA = "a_la_fecha"
PRESET_ULTIMO_MES = "ultimo_mes"

# (etiqueta, clave, formato) de las filas del detalle mensual.
# formato: "monto" | "pct" | "cobertura"
FILAS_DETALLE = [
    ("Ventas", "ventas", "monto"),
    ("Costos", "costos", "monto"),
    ("Margen bruto", "bruto", "monto"),
    ("Margen bruto %", "margen_bruto", "pct"),
    ("Gastos de estructura", "gastos", "monto"),
    ("Ganancia neta", "neta", "monto"),
    ("Margen neto %", "margen_neto", "pct"),
    ("Punto de equilibrio", "equilibrio", "monto"),
    ("Ventas / equilibrio", "cobertura", "cobertura"),
]
# Filas acumuladas desde el primer mes del filtro.
FILAS_ACUMULADAS = [
    ("Ventas acumuladas", "ventas", "monto"),
    ("Equilibrio acumulado", "equilibrio", "monto"),
    ("Ventas / equilibrio acum.", "cobertura", "cobertura"),
]

SIN_EQUILIBRIO = "sin margen"


def _monto(valor):
    texto = formatear_monto(abs(valor))
    return f"−${texto}" if valor < 0 else f"${texto}"


def _pct(fraccion):
    if fraccion is None:
        return "—"
    return formatear_porcentaje(fraccion * 100).replace("-", "−")


def _nombrar_meses(meses):
    """[0, 1, 2] -> 'Ene–mar'; si no son seguidos, 'Ene, mar'."""
    if meses == list(range(meses[0], meses[-1] + 1)):
        return _rango_meses(meses[0], meses[-1])
    return ", ".join(nombre_mes(m) for m in meses).capitalize()


def _rango_meses(desde, hasta):
    if desde == hasta:
        return nombre_mes(desde).capitalize()
    return f"{nombre_mes(desde).capitalize()}–{nombre_mes(hasta)}"


class _Tarjeta(QFrame):
    """Tarjeta de un indicador: título, valor, una línea de detalle y el último mes."""

    def __init__(self, titulo, tooltip):
        super().__init__()
        self.setObjectName("TarjetaKpi")
        self.setToolTip(tooltip)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)
        self.lbl_titulo = QLabel(titulo.upper())
        self.lbl_valor = QLabel("—")
        self.lbl_detalle = QLabel()
        # La misma idea en palabras: «De cada $100 que vendés, te quedan $25…».
        self.lbl_frase = QLabel()
        self.lbl_ultimo = QLabel()
        for lbl in (self.lbl_titulo, self.lbl_detalle, self.lbl_frase, self.lbl_ultimo):
            lbl.setWordWrap(True)
        for lbl in (self.lbl_titulo, self.lbl_valor, self.lbl_detalle, self.lbl_frase,
                    self.lbl_ultimo):
            lay.addWidget(lbl)
        lay.addStretch()
        self._color_valor = "texto"
        self._color_detalle = "texto_sec"
        self.aplicar_tema()

    def set_datos(self, valor, detalle="", color_valor="texto",
                  color_detalle="texto_sec", ultimo=None, frase=""):
        self.lbl_valor.setText(valor)
        self.lbl_detalle.setText(detalle)
        self.lbl_detalle.setVisible(bool(detalle))
        self.lbl_frase.setText(frase)
        self.lbl_frase.setVisible(bool(frase))
        self.lbl_ultimo.setText(ultimo or "")
        self.lbl_ultimo.setVisible(bool(ultimo))
        self._color_valor = color_valor
        self._color_detalle = color_detalle
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        self.setStyleSheet(
            f"#TarjetaKpi {{ background: {c['superficie']}; border: 1px solid {c['borde']};"
            f" border-radius: 14px; }}")
        self.lbl_titulo.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(11)}px; font-weight: 700;"
            f" letter-spacing: 0.5px;")
        self.lbl_valor.setStyleSheet(
            f"color: {c[self._color_valor]}; font-size: {px(20)}px; font-weight: 800;")
        self.lbl_detalle.setStyleSheet(
            f"color: {c[self._color_detalle]}; font-size: {px(12)}px; font-weight: 600;")
        self.lbl_frase.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(12)}px; padding-top: 2px;")
        self.lbl_ultimo.setStyleSheet(
            f"color: {c['texto_ter']}; font-size: {px(11)}px; padding-top: 4px;"
            f" border-top: 1px solid {c['borde_suave']};")


class TabTablero(QWidget):
    """Tablero de KPIs con punto de equilibrio y gráfico filtrable por meses."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None
        self.datos = None
        self.desde = 0
        self.hasta = MESES_DEL_ANIO - 1
        self.preset = PRESET_ANIO
        self.vista_acumulada = False
        self._actualizando = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)

        lay.addWidget(self._crear_encabezado())

        self.lbl_origen = QLabel()
        self.lbl_origen.setWordWrap(True)
        lay.addWidget(self.lbl_origen)

        self.t_ventas = _Tarjeta("Ventas", "Ventas del período (A + B, todas las unidades).")
        self.t_costos = _Tarjeta("Costos", "Costos variables del período.")
        self.t_bruto = _Tarjeta("Margen bruto", "Ventas − costos, y su % sobre las ventas.")
        self.t_gastos = _Tarjeta("Gastos de estructura", "Gastos fijos del período.")
        self.t_neta = _Tarjeta("Ganancia neta", "Margen bruto − gastos de estructura.")
        self.t_equilibrio = _Tarjeta(
            "Punto de equilibrio",
            "Venta necesaria para cubrir los gastos con el margen bruto del período.")
        self.tarjetas = [self.t_ventas, self.t_costos, self.t_bruto,
                         self.t_gastos, self.t_neta, self.t_equilibrio]
        # Con zoom alto pasan de una fila a dos o tres, para que no se corten.
        self.panel_tarjetas = GrillaFluida(self.tarjetas, (6, 3, 2, 1), ancho_minimo=170)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        # «En simple» va primero: es lo que se ve al entrar al tablero. Ahí y en
        # «¿Cuánto vender?» no se muestran las seis tarjetas (es mucha
        # información de golpe); quedan en «Gráfico» y «Detalle mensual».
        self.en_simple = PaginaEnSimple()
        self.en_simple.ir_a_cuanto_vender.connect(
            lambda: self.tabs.setCurrentWidget(self.scroll_cuanto))
        self.tabs.addTab(self._con_scroll(self.en_simple), "En simple")
        self.cuanto_vender = PaginaCuantoVender()
        self.cuanto_vender.venta_promedio_cambiada.connect(self._on_venta_promedio)
        self.cuanto_vender.dias_venta_cambiados.connect(self._on_dias_venta)
        self.scroll_cuanto = self._con_scroll(self.cuanto_vender)
        self.tabs.addTab(self.scroll_cuanto, "¿Cuánto vender?")
        self.pagina_grafico = self._crear_pagina_grafico()
        self.tabs.addTab(self._con_scroll(self.pagina_grafico), "Gráfico")
        self.tabla = self._crear_tabla()
        self.pagina_detalle = QWidget()
        lay_detalle = QVBoxLayout(self.pagina_detalle)
        lay_detalle.setContentsMargins(0, 8, 0, 0)
        lay_detalle.setSpacing(10)
        lay_detalle.addWidget(self.tabla)
        lay_detalle.addStretch()
        self.tabs.addTab(self._con_scroll(self.pagina_detalle), "Detalle mensual")
        self.tabs.currentChanged.connect(self._mostrar_tarjetas_segun_pestania)
        self._mostrar_tarjetas_segun_pestania()
        lay.addWidget(self.tabs, stretch=1)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    # ------------------------------------------------------------ armado

    @staticmethod
    def _con_scroll(pagina):
        # Con zoom alto o en una notebook puede no entrar: mejor scroll que apretado.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(pagina)
        scroll.setStyleSheet(
            "QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        return scroll

    def _pagina_en_palabras(self):
        """True si la pestaña abierta es «En simple» o «¿Cuánto vender?»."""
        return self.tabs.currentIndex() in (0, 1)

    def _mostrar_tarjetas_segun_pestania(self, _indice=None):
        # Las tarjetas son las mismas en «Gráfico» y «Detalle mensual»: van arriba
        # de la página abierta, debajo de las pestañas, y scrollean con ella.
        pagina = self.pagina_detalle if self.tabs.currentIndex() == 3 else self.pagina_grafico
        if pagina.layout().indexOf(self.panel_tarjetas) < 0:
            pagina.layout().insertWidget(0, self.panel_tarjetas)
        if self.empresa is not None and self.datos is not None:
            self.lbl_origen.setText(self._texto_origen_completo())

    def _crear_encabezado(self):
        izquierda = QWidget()
        fila = QHBoxLayout(izquierda)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(8)
        self.encabezado = QLabel()
        self.ayuda = BotonAyuda(AYUDA)
        fila.addWidget(self.encabezado)
        fila.addWidget(self.ayuda)
        fila.addStretch()

        derecha = QWidget()
        fila = QHBoxLayout(derecha)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(8)
        fila.addStretch()

        self.lbl_periodo = QLabel("Meses:")
        self.combo_desde = QComboBox()
        self.combo_hasta = QComboBox()
        for combo in (self.combo_desde, self.combo_hasta):
            combo.addItems([m.capitalize() for m in MESES_NOMBRES])
            combo.currentIndexChanged.connect(self._on_combo)
        self.combo_desde.setToolTip("Primer mes del período")
        self.combo_hasta.setToolTip("Último mes del período")
        self.lbl_a = QLabel("a")
        fila.addWidget(self.lbl_periodo)
        fila.addWidget(self.combo_desde)
        fila.addWidget(self.lbl_a)
        fila.addWidget(self.combo_hasta)

        self.botones_preset = {}
        for clave, texto, tip in (
            (PRESET_ANIO, "Año", "Enero a diciembre (real + proyección)"),
            (PRESET_A_LA_FECHA, "A la fecha", "Desde enero hasta el último mes con ventas reales"),
            (PRESET_ULTIMO_MES, "Último mes", "Sólo el último mes con ventas reales"),
        ):
            btn = QPushButton(texto)
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _c=False, p=clave: self._aplicar_preset(p))
            self.botones_preset[clave] = btn
            fila.addWidget(btn)
        # Con zoom alto o un nombre largo, el filtro de meses baja de renglón.
        return FilaFluida((izquierda, derecha), espacio=8)

    def _crear_pagina_grafico(self):
        pagina = QWidget()
        lay = QVBoxLayout(pagina)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(6)

        fila = QHBoxLayout()
        fila.setSpacing(6)
        self.btn_mensual = QPushButton("Mensual")
        self.btn_acumulado = QPushButton("Acumulado")
        self.btn_mensual.setToolTip("Ventas de cada mes contra su punto de equilibrio")
        self.btn_acumulado.setToolTip(
            "Ventas acumuladas contra el punto de equilibrio acumulado")
        for btn, acumulado in ((self.btn_mensual, False), (self.btn_acumulado, True)):
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, a=acumulado: self._set_vista(a))
            fila.addWidget(btn)
        fila.addStretch()
        lay.addLayout(fila)

        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        # El alto lo da la pantalla: su tamaño «preferido» obligaba a scrollear.
        self.chart_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        lay.addWidget(self.chart_view, stretch=1)
        return pagina

    @staticmethod
    def _crear_tabla():
        tabla = QTableWidget(len(FILAS_DETALLE) + len(FILAS_ACUMULADAS), 0)
        tabla.setVerticalHeaderLabels([f[0] for f in FILAS_DETALLE + FILAS_ACUMULADAS])
        tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabla.setSelectionMode(QAbstractItemView.ContiguousSelection)
        tabla.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return tabla

    # ------------------------------------------------------------ tema / zoom

    def _aplicar_tema(self):
        c = tema.c
        px = escala.px
        self.encabezado.setStyleSheet(
            f"font-size: {px(16)}px; font-weight: 700; color: {c['texto']};")
        self.ayuda.aplicar_tema()
        texto_sec = f"color: {c['texto_sec']}; font-size: {px(13)}px;"
        self.lbl_origen.setStyleSheet(texto_sec)
        self.lbl_periodo.setStyleSheet(texto_sec + " font-weight: 600;")
        self.lbl_a.setStyleSheet(texto_sec)
        combo = estilo_combo().replace("padding: 8px 12px", "padding: 4px 10px").replace(
            "font-size: 14px", f"font-size: {px(13)}px")
        for cb in (self.combo_desde, self.combo_hasta):
            cb.setStyleSheet(combo)
        pill = (
            f"QPushButton {{ background: {c['superficie']}; color: {c['texto']};"
            f" border: 1px solid {c['borde']}; border-radius: 9px; padding: 5px 12px;"
            f" font-size: {px(13)}px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {c['primario']}; }}"
            f"QPushButton:checked {{ background: {c['primario']}; color: {c['sobre_primario']};"
            f" border-color: {c['primario']}; }}")
        for btn in list(self.botones_preset.values()) + [self.btn_mensual, self.btn_acumulado]:
            btn.setStyleSheet(pill)
        self.chart_view.setStyleSheet(
            f"background: {c['superficie']}; border: 1px solid {c['borde']}; border-radius: 14px;")
        self.chart_view.setMinimumHeight(escala.px(220))
        for tarjeta in self.tarjetas:
            tarjeta.aplicar_tema()
        self.en_simple.aplicar_tema()
        self.cuanto_vender.aplicar_tema()
        self.tabla.setStyleSheet(estilos_zoom_contenido() + (
            f"QHeaderView::section:vertical {{ padding: 0 {px(10)}px; }}"))
        self.tabla.verticalHeader().setDefaultSectionSize(px(30))
        self.tabla.horizontalHeader().setMinimumSectionSize(px(46))
        self._pintar()

    def _aplicar_zoom(self):
        self._aplicar_tema()

    # ------------------------------------------------------------ datos

    def refrescar(self, empresa):
        cambio = empresa is not self.empresa
        self.empresa = empresa
        if empresa is None:
            return
        self.datos = self.controller.tablero(empresa)
        self.cuanto_vender.set_parametros(empresa.venta_promedio, empresa.dias_venta_mes)
        if cambio:
            self.preset = PRESET_ANIO
            self.en_simple.mostrar_lo_real()
        if self.preset is not None:
            self._aplicar_preset(self.preset, pintar=False)
        self._pintar()

    def _on_venta_promedio(self, valor):
        if self.empresa is not None and valor != self.empresa.venta_promedio:
            self.controller.actualizar_venta_promedio(self.empresa, valor)
            self._pintar()

    def _on_dias_venta(self, dias):
        if self.empresa is not None and dias != self.empresa.dias_venta_mes:
            self.controller.actualizar_dias_venta_mes(self.empresa, dias)
            self._pintar()

    def _ultimo_mes(self):
        return self.datos["ultimo_mes_real"] if self.datos else None

    # ------------------------------------------------------------ filtro

    def _aplicar_preset(self, preset, pintar=True):
        ultimo = self._ultimo_mes()
        if preset == PRESET_A_LA_FECHA and ultimo is not None:
            rango = (0, ultimo)
        elif preset == PRESET_ULTIMO_MES and ultimo is not None:
            rango = (ultimo, ultimo)
        else:
            # Sin meses reales, «A la fecha» y «Último mes» no tienen sentido.
            preset = PRESET_ANIO if ultimo is None else preset
            rango = (0, MESES_DEL_ANIO - 1)
        self.preset = preset
        self.desde, self.hasta = rango
        if pintar:
            self._pintar()

    def _on_combo(self):
        if self._actualizando:
            return
        desde = self.combo_desde.currentIndex()
        hasta = self.combo_hasta.currentIndex()
        # Si se cruzan, el otro extremo acompaña.
        if self.sender() is self.combo_desde and hasta < desde:
            hasta = desde
        elif self.sender() is self.combo_hasta and desde > hasta:
            desde = hasta
        self.desde, self.hasta = desde, hasta
        self.preset = self._preset_que_coincide()
        self._pintar()

    def _preset_que_coincide(self):
        ultimo = self._ultimo_mes()
        if (self.desde, self.hasta) == (0, MESES_DEL_ANIO - 1):
            return PRESET_ANIO
        if ultimo is not None and (self.desde, self.hasta) == (0, ultimo):
            return PRESET_A_LA_FECHA
        if ultimo is not None and self.desde == self.hasta == ultimo:
            return PRESET_ULTIMO_MES
        return None

    def _set_vista(self, acumulada):
        self.vista_acumulada = acumulada
        self._pintar()

    # ------------------------------------------------------------ pintar

    def _pintar(self):
        if not hasattr(self, "tabla"):
            return
        self._actualizando = True
        self.combo_desde.setCurrentIndex(self.desde)
        self.combo_hasta.setCurrentIndex(self.hasta)
        self._actualizando = False
        hay_real = self._ultimo_mes() is not None
        for clave, btn in self.botones_preset.items():
            btn.setChecked(clave == self.preset)
            btn.setEnabled(clave == PRESET_ANIO or hay_real)
        self.btn_mensual.setChecked(not self.vista_acumulada)
        self.btn_acumulado.setChecked(self.vista_acumulada)

        if self.empresa is None or self.datos is None:
            return
        self.encabezado.setText(f"{self.empresa.nombre} · {self.empresa.anio_base}")
        self.lbl_origen.setText(self._texto_origen_completo())
        self._pintar_tarjetas()
        p = kpi.indicadores_del_periodo(self._series(), self.desde, self.hasta)
        self.en_simple.pintar(p, **self._contexto_en_simple(self._kpis_ultimo_mes()))
        # Cuánto hay que vender es un plan: si faltan gastos o costos por cargar,
        # se cuentan los proyectados, para no pedir de menos.
        p = kpi.indicadores_del_periodo(self.datos["series"], self.desde, self.hasta)
        self.cuanto_vender.pintar(
            p, self.hasta - self.desde + 1, self._periodo(),
            self.empresa.dias_venta_mes, self.empresa.venta_promedio, self._vendido(p))
        self._pintar_tabla()
        self.chart_view.setChart(self._construir_chart())

    def _anio(self):
        """Año de los datos del tablero, para no confundirlo con el año pasado cargado."""
        return self.empresa.anio_base if self.empresa is not None else ""

    def _periodo(self):
        """«Ene–dic 2026»."""
        return f"{_rango_meses(self.desde, self.hasta)} {self._anio()}"

    def _mes_con_anio(self, mes):
        """«Mar 2026»."""
        return f"{nombre_mes(mes).capitalize()} {self._anio()}"

    def _meses_reales_del_periodo(self):
        return [m for m in self.datos["meses_reales"] if self.desde <= m <= self.hasta]

    def _series(self):
        """
        Las series del período elegido. Si todos sus meses son reales, solo lo
        cargado; si hay meses por venir, lo estimado (real + proyección).
        """
        return self.datos["reales" if self._tipo_periodo() == REAL else "series"]

    def _kpis_ultimo_mes(self):
        """KPIs reales del último mes cargado; None si no hay o si es justo el período."""
        ultimo = self._ultimo_mes()
        if ultimo is None or self.desde == self.hasta == ultimo:
            return None
        return kpi.indicadores_del_periodo(self.datos["reales"], ultimo, ultimo)

    def _tipo_periodo(self):
        reales = self._meses_reales_del_periodo()
        if not reales:
            return ESTIMADO
        return REAL if len(reales) == self.hasta - self.desde + 1 else MIXTO

    def _contexto_en_simple(self, u):
        """
        Lo que «En simple» necesita para no afirmar como hecho lo proyectado:
        con meses reales y proyectados mezclados, las respuestas se dan con los
        reales y el total del período va al pie como cierre estimado.
        """
        tipo = self._tipo_periodo()
        periodo = self._periodo()
        contexto = {"tipo": tipo, "etiqueta_periodo": periodo,
                    "aviso_incompleto": self._aviso_incompleto()}
        if tipo == REAL:
            ultimo = self._ultimo_mes()
            contexto.update(u=u, etiqueta_u=self._mes_con_anio(ultimo) if u else "")
        elif tipo == MIXTO:
            reales = self._meses_reales_del_periodo()
            contexto.update(real=kpi.indicadores_de_meses(self.datos["reales"], reales),
                            etiqueta_real=f"{_nombrar_meses(reales)} {self._anio()}")
            proyectados = self.hasta - self.desde + 1 - len(reales)
            contexto["mezcla"] = (
                f"{len(reales)} {'mes real' if len(reales) == 1 else 'meses reales'}"
                f"{', con lo que falta cargar completado,' if self._que_falta() else ''}"
                f" + {proyectados} {'proyectado' if proyectados == 1 else 'proyectados'}")
        return contexto

    def _vendido(self, p):
        """
        Contra qué se compara «¿Cuánto vender?»: lo vendido en los meses cerrados.
        Sin ninguno en el período, lo que dice la proyección (y se aclara).
        """
        reales = self._meses_reales_del_periodo()
        if not reales:
            return {"ventas": p["ventas"], "meses": self.hasta - self.desde + 1,
                    "etiqueta": self._periodo(), "estimado": True}
        return {"ventas": kpi.indicadores_de_meses(self.datos["reales"], reales)["ventas"],
                "meses": len(reales), "estimado": False,
                "etiqueta": f"{_nombrar_meses(reales)} {self._anio()}"}

    def _que_falta(self):
        """«ventas (ene) y gastos (ene, mar)»: lo sin cargar en los meses reales del período."""
        incompletos = self.datos["incompletos"]
        partes = []
        for clave in ("ventas", "costos", "gastos"):
            meses = [m for m in self._meses_reales_del_periodo()
                     if clave in incompletos.get(m, ())]
            if meses:
                partes.append(f"{clave} ({', '.join(nombre_mes(m) for m in meses)})")
        if not partes:
            return ""
        return " y ".join([", ".join(partes[:-1])] * (len(partes) > 1) + partes[-1:])

    def _aviso_incompleto(self):
        """Aviso de que lo real está a medias, o "" si no falta nada."""
        falta = self._que_falta()
        return f"Falta cargar parte de los datos reales: {falta}." if falta else ""

    def _texto_origen_completo(self):
        texto = self._texto_origen()
        ultimo = self._ultimo_mes()
        if self._pagina_en_palabras():
            tipo = self._tipo_periodo()
            if tipo == MIXTO:
                texto += (" Las respuestas usan solo los meses cerrados; al pie, "
                          "cómo cerraría el período si se cumple la proyección.")
            elif tipo == REAL and ultimo is not None and not (self.desde == self.hasta == ultimo):
                texto += f" Al pie de cada respuesta, el último mes cargado ({nombre_mes(ultimo)} {self._anio()})."
            if tipo == REAL and self._que_falta() and self.tabs.currentIndex() == 1:
                texto += " Acá lo que falta se completa con la proyección."
        elif ultimo is not None and not (self.desde == self.hasta == ultimo):
            texto += f" Al pie de cada tarjeta, el último mes cargado ({nombre_mes(ultimo)} {self._anio()})."
        return texto

    def _texto_origen(self):
        reales = [m for m in self.datos["meses_reales"] if self.desde <= m <= self.hasta]
        periodo = self._periodo()
        total = self.hasta - self.desde + 1
        if not reales:
            return f"{periodo}: todavía sin ventas reales cargadas, todo es proyección."
        if len(reales) == total:
            if self._que_falta():
                return f"{periodo}: sólo lo cargado. {self._aviso_incompleto()}"
            return f"{periodo}: todo con datos reales."
        nombres = ", ".join(nombre_mes(m) for m in reales)
        texto = f"{periodo}: datos reales de {nombres}; el resto de los meses, proyectados."
        if self._que_falta():
            texto += (f" {self._aviso_incompleto()} El total del período lo completa "
                      f"con la proyección.")
        return texto

    def _pintar_tarjetas(self):
        p = kpi.indicadores_del_periodo(self._series(), self.desde, self.hasta)
        ultimo = self._ultimo_mes()
        u = self._kpis_ultimo_mes()
        etiqueta_u = self._mes_con_anio(ultimo) if ultimo is not None else ""

        def linea_u(texto):
            return f"{etiqueta_u}: {texto}" if u is not None else None

        def sobre_ventas(valor, ventas):
            return f"{_pct(valor / ventas)} de las ventas" if ventas else ""

        frases = self._frases(p, self.hasta - self.desde + 1)
        self.t_ventas.set_datos(
            _monto(p["ventas"]), "", ultimo=linea_u(_monto(u["ventas"])) if u else None,
            frase=frases["ventas"])
        self.t_costos.set_datos(
            _monto(p["costos"]), sobre_ventas(p["costos"], p["ventas"]),
            ultimo=linea_u(_monto(u["costos"])) if u else None, frase=frases["costos"])
        self.t_bruto.set_datos(
            _monto(p["bruto"]), f"Margen bruto {_pct(p['margen_bruto'])}",
            color_valor="texto" if p["bruto"] >= 0 else "peligro",
            color_detalle="primario",
            ultimo=linea_u(_pct(u["margen_bruto"])) if u else None, frase=frases["bruto"])
        self.t_gastos.set_datos(
            _monto(p["gastos"]), sobre_ventas(p["gastos"], p["ventas"]),
            ultimo=linea_u(_monto(u["gastos"])) if u else None, frase=frases["gastos"])
        color_neta = "exito" if p["neta"] >= 0 else "peligro"
        self.t_neta.set_datos(
            _monto(p["neta"]), f"Margen neto {_pct(p['margen_neto'])}",
            color_valor=color_neta, color_detalle=color_neta,
            ultimo=linea_u(f"{_monto(u['neta'])} · {_pct(u['margen_neto'])}") if u else None,
            frase=frases["neta"])

        detalle, color = self._texto_cobertura(p)
        self.t_equilibrio.set_datos(
            _monto(p["equilibrio"]) if p["equilibrio"] is not None else SIN_EQUILIBRIO,
            detalle, color_valor="ambar", color_detalle=color,
            ultimo=linea_u(_monto(u["equilibrio"]) if u["equilibrio"] is not None
                           else SIN_EQUILIBRIO) if u else None,
            frase=frases["equilibrio"])

    def _frases(self, p, meses):
        """
        Cada indicador dicho en palabras, como en las calculadoras que mandó la
        contadora: «De cada $100 que vendés, te quedan $25 para cubrir gastos».
        """
        ventas = p["ventas"]
        frases = dict.fromkeys(("ventas", "costos", "bruto", "gastos", "neta", "equilibrio"), "")
        if meses > 1 and ventas:
            frases["ventas"] = f"Unos {_monto(ventas / meses)} por mes, en promedio."
        if not ventas:
            return frases

        def de_100(valor):
            return pesos_de_100(kpi.de_cada_100(valor, ventas))

        frases["costos"] = f"De cada $100 que vendés, {de_100(p['costos'])} se van en costos."
        if p["bruto"] > 0:
            frases["bruto"] = (f"De cada $100 que vendés, te quedan {de_100(p['bruto'])} "
                               f"para cubrir los gastos.")
        else:
            frases["bruto"] = "Vendés por debajo del costo: no queda nada para los gastos."
        frases["gastos"] = (f"Se llevan {de_100(p['gastos'])} de cada $100 que vendés, "
                            f"vendas o no.")
        if p["neta"] >= 0:
            frases["neta"] = f"Después de pagar todo, ganás {de_100(p['neta'])} de cada $100."
        else:
            frases["neta"] = f"Perdés {de_100(-p['neta'])} de cada $100 que vendés."
        if sin_gastos(p):
            frases["equilibrio"] = "Cargá los gastos de estructura para calcularlo."
            return frases
        eq = kpi.equilibrio_en_el_dia_a_dia(
            p, meses, self.empresa.dias_venta_mes, self.empresa.venta_promedio)
        if eq is None:
            frases["equilibrio"] = "Con este margen, ninguna venta alcanza a cubrir los gastos."
        else:
            cuando = "en el mes" if meses == 1 else "por mes"
            frases["equilibrio"] = (f"Para no perder plata: {_monto(eq['por_mes'])} {cuando}, "
                                    f"{_monto(eq['por_dia'])} por día.")
        return frases

    @staticmethod
    def _texto_cobertura(p):
        if p["equilibrio"] is None:
            if not p["ventas"]:
                return "Sin ventas en el período", "texto_sec"
            return "El margen no cubre ningún gasto", "peligro"
        if not p["gastos"]:
            return "Sin gastos en el período", "texto_sec"
        diferencia = p["ventas"] - p["equilibrio"]
        if diferencia >= 0:
            return f"Cubierto: ventas {_pct(p['cobertura'])} del equilibrio", "exito"
        return f"Faltan {_monto(-diferencia)} ({_pct(p['cobertura'])})", "peligro"

    # ------------------------------------------------------------ tabla

    def _pintar_tabla(self):
        series = self._series()
        meses = list(range(self.desde, self.hasta + 1))
        por_mes = kpi.indicadores_por_mes(series)
        acumulados = kpi.indicadores_acumulados(series, self.desde, self.hasta)
        periodo = kpi.indicadores_del_periodo(series, self.desde, self.hasta)
        reales = set(self.datos["meses_reales"])
        incompletos = self.datos["incompletos"]
        completado = self._tipo_periodo() != REAL
        c = tema.c

        def origen(m):
            if m not in reales:
                return "Proyectado (sin dato real)"
            if m not in incompletos:
                return "Dato real"
            return ("Cargado en parte: lo que falta se completa con la proyección" if completado
                    else "Cargado en parte: sólo se suma lo cargado")

        self.tabla.setColumnCount(len(meses) + 1)
        encabezados = [
            nombre_mes(m) if m in reales and not (completado and m in incompletos)
            else f"{nombre_mes(m)}*" for m in meses]
        self.tabla.setHorizontalHeaderLabels(encabezados + ["Período"])
        for col, m in enumerate(meses):
            item = self.tabla.horizontalHeaderItem(col)
            item.setToolTip(origen(m))

        def celda(valor, formato, clave, proyectado=False, negrita=False):
            if formato == "monto":
                texto = _monto(valor) if valor is not None else SIN_EQUILIBRIO
            elif formato == "cobertura":
                texto = _pct(valor)
            else:
                texto = _pct(valor)
            item = QTableWidgetItem(texto)
            item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            color = c["texto_ter"] if proyectado else c["texto"]
            if clave == "neta" and valor is not None:
                color = c["exito"] if valor >= 0 else c["peligro"]
            elif formato == "cobertura" and valor is not None:
                color = c["exito"] if valor >= 1 else c["peligro"]
            elif clave == "equilibrio" and valor is None:
                color = c["peligro"]
                item.setToolTip("El margen bruto no alcanza para cubrir los gastos.")
            item.setForeground(QColor(color))
            if negrita:
                fuente = item.font()
                fuente.setBold(True)
                item.setFont(fuente)
            return item

        for fila, (_t, clave, formato) in enumerate(FILAS_DETALLE):
            for col, m in enumerate(meses):
                self.tabla.setItem(fila, col, celda(
                    por_mes[m][clave], formato, clave, m not in reales))
            self.tabla.setItem(fila, len(meses), celda(
                periodo[clave], formato, clave, negrita=True))
        base = len(FILAS_DETALLE)
        for i, (_t, clave, formato) in enumerate(FILAS_ACUMULADAS):
            for col, m in enumerate(meses):
                self.tabla.setItem(base + i, col, celda(
                    acumulados[col][clave], formato, clave, m not in reales))
            self.tabla.setItem(base + i, len(meses), celda(
                periodo[clave], formato, clave, negrita=True))

        if not hasattr(self, "_ajustador"):
            self._ajustador = hacer_tabla_proporcional(self.tabla)
        else:
            self._ajustador.programar()
        self._ajustar_alto_tabla()

    def _ajustar_alto_tabla(self):
        """Todas las filas a la vista: el scroll vertical es uno solo, el de la página."""
        t = self.tabla
        t.horizontalHeader().ensurePolished()
        t.setFixedHeight(
            t.horizontalHeader().sizeHint().height()
            + t.rowCount() * t.verticalHeader().defaultSectionSize()
            + t.horizontalScrollBar().sizeHint().height() + 2 * t.frameWidth())

    # ------------------------------------------------------------ gráfico

    def _construir_chart(self):
        c = tema.c
        series = self._series()
        meses = list(range(self.desde, self.hasta + 1))
        reales = set(self.datos["meses_reales"])
        cargadas = self.datos["reales"]["ventas"]

        if self.vista_acumulada:
            filas = kpi.indicadores_acumulados(series, self.desde, self.hasta)
        else:
            por_mes = kpi.indicadores_por_mes(series)
            filas = [por_mes[m] for m in meses]
        ventas = [f["ventas"] for f in filas]
        equilibrio = [f["equilibrio"] for f in filas]

        maximo = max([abs(v) for v in ventas] + [e for e in equilibrio if e] + [1.0])
        div, sufijo = _escala(maximo)

        chart = QChart()
        chart.setBackgroundVisible(False)
        chart.setAnimationOptions(QChart.NoAnimation)
        chart.setTitleBrush(QColor(c["texto"]))
        modo = "acumuladas" if self.vista_acumulada else "por mes"
        chart.setTitle(f"Ventas {modo} vs. punto de equilibrio · "
                       f"{self._periodo()}")

        eje_x = QBarCategoryAxis()
        eje_x.append([nombre_mes(m) for m in meses])
        eje_x.setLabelsColor(QColor(c["texto_sec"]))
        eje_x.setGridLineVisible(False)
        chart.addAxis(eje_x, Qt.AlignBottom)

        eje_y = QValueAxis()
        eje_y.setTitleText(sufijo)
        eje_y.setTitleBrush(QColor(c["texto_sec"]))
        eje_y.setLabelFormat("%.1f")
        minimo = min(ventas + [0.0])
        eje_y.setRange(min(0.0, minimo / div * 1.12), maximo / div * 1.15)
        eje_y.setLabelsColor(QColor(c["texto_sec"]))
        eje_y.setGridLineColor(QColor(c["borde"]))
        chart.addAxis(eje_y, Qt.AlignLeft)

        etiqueta_ventas = "Ventas acumuladas" if self.vista_acumulada else "Ventas"
        if self.vista_acumulada:
            s_ventas = QLineSeries()
            s_ventas.setName(etiqueta_ventas)
            for i, v in enumerate(ventas):
                s_ventas.append(i, v / div)
            pen = QPen(QColor(c["primario"]))
            pen.setWidth(3)
            s_ventas.setPen(pen)
            s_ventas.setPointsVisible(True)
            s_ventas.hovered.connect(
                lambda punto, estado: self._tooltip_linea(punto, estado, ventas, meses,
                                                          etiqueta_ventas))
            chart.addSeries(s_ventas)
            s_ventas.attachAxis(eje_x)
            s_ventas.attachAxis(eje_y)
        else:
            # Una barra por mes: violeta lo real, gris lo proyectado. Un mes
            # cargado en parte lleva los dos tramos.
            set_real = QBarSet("Ventas reales")
            set_proy = QBarSet("Ventas proyectadas")
            for m, v in zip(meses, ventas):
                real = cargadas[m] if m in reales else 0.0
                set_real.append(real / div)
                set_proy.append((v - real) / div)
            set_real.setColor(QColor(c["primario"]))
            set_real.setBorderColor(QColor(c["primario"]))
            set_proy.setColor(QColor(_COLOR_PROY))
            set_proy.setBorderColor(QColor(_COLOR_PROY))
            barras = QStackedBarSeries()
            barras.setBarWidth(0.6)
            for barset in (set_real, set_proy):
                barset.hovered.connect(
                    lambda estado, i: self._tooltip_barra(estado, i, meses, ventas, equilibrio))
                barras.append(barset)
            chart.addSeries(barras)
            barras.attachAxis(eje_x)
            barras.attachAxis(eje_y)
            if not reales.intersection(meses):
                chart.legend().markers(barras)[0].setVisible(False)
            elif all(abs(v - cargadas[m]) < 0.5 for m, v in zip(meses, ventas)):
                chart.legend().markers(barras)[1].setVisible(False)

        s_eq = QLineSeries()
        s_eq.setName("Punto de equilibrio" + (" acumulado" if self.vista_acumulada else ""))
        for i, e in enumerate(equilibrio):
            if e is not None:
                s_eq.append(i, e / div)
        pen_eq = QPen(QColor(c["ambar"]))
        pen_eq.setWidth(3)
        if self.vista_acumulada:
            pen_eq.setStyle(Qt.DashLine)
        s_eq.setPen(pen_eq)
        s_eq.setPointsVisible(True)
        s_eq.hovered.connect(
            lambda punto, estado: self._tooltip_linea(punto, estado, equilibrio, meses,
                                                      s_eq.name()))
        chart.addSeries(s_eq)
        s_eq.attachAxis(eje_x)
        s_eq.attachAxis(eje_y)

        leyenda = chart.legend()
        leyenda.setVisible(True)
        leyenda.setAlignment(Qt.AlignBottom)
        leyenda.setLabelColor(QColor(c["texto_sec"]))
        escalar_letra(chart)
        return chart

    def _tooltip_barra(self, estado, indice, meses, ventas, equilibrio):
        if not estado:
            QToolTip.hideText()
            return
        m = meses[indice]
        real = self.datos["reales"]["ventas"][m]
        origen = "real" if m in self.datos["meses_reales"] else "proyectado"
        if origen == "real" and abs(ventas[indice] - real) >= 0.5:
            origen = f"real {_monto(real)} + proyectado {_monto(ventas[indice] - real)}"
        eq = equilibrio[indice]
        texto = (f"{nombre_mes(m).capitalize()} ({origen})\n"
                 f"Ventas: {_monto(ventas[indice])}\n"
                 f"Equilibrio: {_monto(eq) if eq is not None else SIN_EQUILIBRIO}")
        QToolTip.showText(QCursor.pos(), texto, self.chart_view)

    def _tooltip_linea(self, punto, estado, valores, meses, nombre):
        if not estado:
            QToolTip.hideText()
            return
        i = min(max(round(punto.x()), 0), len(meses) - 1)
        valor = valores[i]
        texto = (f"{nombre_mes(meses[i]).capitalize()} · {nombre}\n"
                 f"{_monto(valor) if valor is not None else SIN_EQUILIBRIO}")
        QToolTip.showText(QCursor.pos(), texto, self.chart_view)
