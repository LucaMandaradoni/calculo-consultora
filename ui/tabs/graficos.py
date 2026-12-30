from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtCharts import (
    QChart, QChartView, QLineSeries, QValueAxis, QBarCategoryAxis
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QTabWidget
)

from ui.widgets.banner_aviso import BannerAviso
from ui.widgets.boton_ayuda import BotonAyuda
from ui.widgets.grilla_fluida import GrillaFluida
from ui.helpers.avisos import (
    texto_aviso_datos_reales_corto, texto_aviso_datos_reales_detallado,
)
from ui.helpers.tema import tema
from ui.helpers.formato import formatear_monto
from ui.helpers.graficos import escalar_letra
from helpers.calendario import MESES_DEL_ANIO, MESES_NOMBRES, anio_de
from ui.helpers.escala import escala


# Color de la serie proyectada (el plan)
_COLOR_PROY = "#94a3b8"


def _escala(maximo):
    """Devuelve (divisor, sufijo) para mostrar números grandes legibles."""
    if maximo >= 1_000_000:
        return 1_000_000, "Millones de $"
    if maximo >= 1_000:
        return 1_000, "Miles de $"
    return 1, "$"


class _GraficoComparativo(QWidget):
    """
    Una sección: tarjetas de resumen (proyectado / real / desvío) + gráfico de
    líneas Real vs Proyectado para una categoría (ventas, costos o gastos).
    """

    def __init__(self, controller, categoria, mayor_es_mejor):
        super().__init__()
        self.controller = controller
        self.categoria = categoria
        self.mayor_es_mejor = mayor_es_mejor
        self.empresa = None
        self._zoom_aplicado = None   # escala con la que se armó por última vez

        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(4, 4, 4, 4)
        self.layout_principal.setSpacing(14)

        # Fila de tarjetas de resumen
        self.fila_cards = None

        # Contenedor del gráfico
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        self.layout_principal.addWidget(self.chart_view)

        tema.cambiado.connect(self._on_tema)
        self._estilo_chart_view()

    def _estilo_chart_view(self):
        c = tema.c
        self.chart_view.setMinimumHeight(max(270, escala.px(270)))
        self.chart_view.setStyleSheet(
            f"background: {c['superficie']}; border: 1px solid {c['borde']}; border-radius: 14px;"
        )

    def _on_tema(self):
        self._estilo_chart_view()
        if self.empresa is not None:
            self.refrescar(self.empresa)

    def _aplicar_zoom(self):
        # Las tarjetas y el gráfico se rearman con la letra a la escala nueva.
        self._on_tema()

    def showEvent(self, evento):
        # El zoom saltea las sub-pestañas ocultas: al abrirse se pone al día.
        super().showEvent(evento)
        if self._zoom_aplicado != escala.factor:
            self._aplicar_zoom()

    # ---- refresco ----

    def refrescar(self, empresa):
        self.empresa = empresa
        self._zoom_aplicado = escala.factor
        datos = self.controller.comparativa_real_vs_proyectado(empresa, self.categoria)
        self._reconstruir_cards(datos)
        self.chart_view.setChart(self._construir_chart(datos))

    # ---- tarjetas ----

    def _limpiar_cards(self):
        if self.fila_cards is not None:
            self.fila_cards.setParent(None)   # de inmediato (evita restos pintados)
            self.fila_cards.deleteLater()
            self.fila_cards = None

    def _reconstruir_cards(self, datos):
        self._limpiar_cards()
        c = tema.c

        hay_real = bool(datos["meses_con_real"])

        cards = []
        cards.append(self._card(
            "Proyectado (meses con dato real)",
            formatear_monto(datos["acum_proyectado"]) if hay_real else "—",
            c["texto_sec"],
        ))
        cards.append(self._card(
            "Real acumulado",
            formatear_monto(datos["acum_real"]) if hay_real else "—",
            c["primario"],
        ))

        if hay_real:
            favorable = (
                datos["desvio_abs"] >= 0 if self.mayor_es_mejor
                else datos["desvio_abs"] <= 0
            )
            color = c["exito"] if favorable else c["peligro"]
            signo = "+" if datos["desvio_abs"] >= 0 else "−"
            pct = f"{datos['desvio_pct']:+.1f}%".replace(".", ",")
            valor = f"{signo}{formatear_monto(abs(datos['desvio_abs']))}   ({pct})"
        else:
            color = c["texto_sec"]
            valor = "Sin datos reales aún"

        cards.append(self._card("Desvío", valor, color))
        # Con zoom alto pasan a más de una fila, para que no se corten.
        self.fila_cards = GrillaFluida(cards, (3, 2, 1), espacio=16)
        self.layout_principal.insertWidget(0, self.fila_cards)

    def _card(self, titulo, valor, color_valor):
        c = tema.c
        frame = QFrame()
        frame.setObjectName("StatCard")
        frame.setStyleSheet(f"""
            #StatCard {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 14px;
            }}
        """)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)

        lbl_t = QLabel(titulo.upper())
        lbl_t.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(11)}px; font-weight: 700; letter-spacing: 0.5px;"
        )
        lbl_t.setWordWrap(True)

        lbl_v = QLabel(valor)
        lbl_v.setStyleSheet(f"color: {color_valor}; font-size: {escala.px(20)}px; font-weight: 800;")

        lay.addWidget(lbl_t)
        lay.addWidget(lbl_v)
        return frame

    # ---- gráfico ----

    def _construir_chart(self, datos):
        c = tema.c
        proyectada = datos["proyectada"]
        real = datos["real"]
        meses_con_real = datos["meses_con_real"]

        chart = QChart()
        chart.setBackgroundVisible(False)

        chart.setTitleBrush(QColor(c["texto"]))
        anio = anio_de(self.empresa)
        chart.setTitle(f"{self.categoria.capitalize()}: real vs. proyectado · {anio}")

        # Objetivo de venta mensual (sólo aplica al gráfico de ventas): línea guía
        # horizontal para ver de un vistazo si la venta real alcanza el objetivo.
        objetivo = None
        if self.categoria == "ventas" and self.empresa is not None:
            objetivo = self.controller.obtener_ventas_mensuales_proyectadas(self.empresa)

        valores_para_max = list(proyectada) + [real[m] for m in meses_con_real] + [1.0]
        if objetivo:
            valores_para_max.append(objetivo)
        maximo = max(valores_para_max)
        div, sufijo = _escala(maximo)

        # Serie proyectada (todos los meses)
        s_proy = QLineSeries()
        s_proy.setName("Proyectado")
        for m in range(MESES_DEL_ANIO):
            s_proy.append(m, proyectada[m] / div)
        pen_proy = QPen(QColor(_COLOR_PROY))
        pen_proy.setWidth(2)
        pen_proy.setStyle(Qt.DashLine)
        s_proy.setPen(pen_proy)

        # Serie real (solo meses cargados) — en ROJO, igual que en Presupuesto Real
        s_real = QLineSeries()
        s_real.setName("Real")
        for m in meses_con_real:
            s_real.append(m, real[m] / div)
        pen_real = QPen(QColor(c["peligro"]))
        pen_real.setWidth(3)
        s_real.setPen(pen_real)
        s_real.setPointsVisible(True)

        chart.addSeries(s_proy)
        chart.addSeries(s_real)

        s_obj = None
        if objetivo:
            s_obj = QLineSeries()
            s_obj.setName("Objetivo mensual")
            s_obj.append(0, objetivo / div)
            s_obj.append(11, objetivo / div)
            pen_obj = QPen(QColor(c["ambar"]))
            pen_obj.setWidth(2)
            pen_obj.setStyle(Qt.DotLine)
            s_obj.setPen(pen_obj)
            chart.addSeries(s_obj)

        eje_x = QBarCategoryAxis()
        eje_x.append(MESES_NOMBRES)
        eje_x.setLabelsColor(QColor(c["texto_sec"]))
        eje_x.setGridLineVisible(False)
        chart.addAxis(eje_x, Qt.AlignBottom)
        s_proy.attachAxis(eje_x)
        s_real.attachAxis(eje_x)

        eje_y = QValueAxis()
        eje_y.setTitleText(sufijo)
        eje_y.setLabelFormat("%.1f")
        eje_y.setRange(0, (maximo / div) * 1.12)
        eje_y.setLabelsColor(QColor(c["texto_sec"]))
        eje_y.setGridLineColor(QColor(c["borde"]))
        chart.addAxis(eje_y, Qt.AlignLeft)
        s_proy.attachAxis(eje_y)
        s_real.attachAxis(eje_y)
        if s_obj is not None:
            s_obj.attachAxis(eje_x)
            s_obj.attachAxis(eje_y)

        legend = chart.legend()
        legend.setVisible(True)
        legend.setAlignment(Qt.AlignBottom)
        legend.setLabelColor(QColor(c["texto_sec"]))
        escalar_letra(chart)

        return chart


class TabGraficos(QWidget):
    """
    Tab de gráficos: compara la realidad contra lo proyectado para ventas,
    costos y gastos, dejando ver el desvío de un vistazo.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # El nombre de la página ya está en la barra de arriba: acá queda una sola
        # línea con el subtítulo y la explicación de las líneas en un «?».
        self.encabezado = QLabel("Realidad vs. proyección")
        self.ayuda = BotonAyuda(
            "La línea sólida (roja) es el dato real cargado; la punteada (gris) es la "
            "proyección; la línea de puntos (ámbar) es tu objetivo de venta mensual. "
            "El espacio entre real y proyección es el desvío."
        )
        fila = QHBoxLayout()
        fila.setSpacing(8)
        fila.addWidget(self.encabezado)
        fila.addWidget(self.ayuda)
        fila.addStretch()
        layout.addLayout(fila)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

        self.banner = BannerAviso()
        layout.addWidget(self.banner)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.graf_ventas = _GraficoComparativo(controller, "ventas", mayor_es_mejor=True)
        self.graf_costos = _GraficoComparativo(controller, "costos", mayor_es_mejor=False)
        self.graf_gastos = _GraficoComparativo(controller, "gastos", mayor_es_mejor=False)

        self.tabs.addTab(self.graf_ventas, "Ventas")
        self.tabs.addTab(self.graf_costos, "Costos")
        self.tabs.addTab(self.graf_gastos, "Gastos")

        layout.addWidget(self.tabs)

    def _aplicar_tema(self):
        c = tema.c
        self.encabezado.setStyleSheet(f"font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};")
        self.ayuda.aplicar_tema()

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return
        self.graf_ventas.refrescar(empresa)
        self.graf_costos.refrescar(empresa)
        self.graf_gastos.refrescar(empresa)

        faltantes = self.controller.faltantes_datos_reales(empresa)
        self.banner.actualizar(
            texto_aviso_datos_reales_corto(faltantes, anio_de(empresa)),
            texto_aviso_datos_reales_detallado(
                faltantes, anio_de(empresa),
                self.controller.detalle_datos_reales_faltantes(empresa)),
        )
