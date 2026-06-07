import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtCharts import (
    QChart, QChartView, QLineSeries, QValueAxis, QBarCategoryAxis
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QTabWidget
)

from ui.widgets.banner_aviso import BannerAviso
from ui.helpers.avisos import texto_aviso_datos_reales
from ui.helpers.estilos import (
    COLOR_PRIMARIO, COLOR_TEXTO_SECUNDARIO, COLOR_BORDE,
    COLOR_BLANCO, COLOR_EXITO, COLOR_PELIGRO,
)

_ANO_ACTUAL = datetime.date.today().year

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
         "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

# Colores de las series
_COLOR_PROY = "#94a3b8"   # gris: el plan
_COLOR_REAL = COLOR_PRIMARIO   # azul: la realidad


def _escala(maximo):
    """Devuelve (divisor, sufijo) para mostrar números grandes legibles."""
    if maximo >= 1_000_000:
        return 1_000_000, "Millones de $"
    if maximo >= 1_000:
        return 1_000, "Miles de $"
    return 1, "$"


def _fmt_money(valor):
    return f"${valor:,.0f}"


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

        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(4, 4, 4, 4)
        self.layout_principal.setSpacing(14)

        # Fila de tarjetas de resumen
        self.fila_cards = QHBoxLayout()
        self.fila_cards.setSpacing(16)
        self.layout_principal.addLayout(self.fila_cards)

        # Contenedor del gráfico
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        self.chart_view.setMinimumHeight(380)
        self.chart_view.setStyleSheet(
            f"background: {COLOR_BLANCO}; border: 1px solid {COLOR_BORDE}; border-radius: 14px;"
        )
        self.layout_principal.addWidget(self.chart_view)

    # ---- refresco ----

    def refrescar(self, empresa):
        self.empresa = empresa
        datos = self.controller.comparativa_real_vs_proyectado(empresa, self.categoria)
        self._reconstruir_cards(datos)
        self.chart_view.setChart(self._construir_chart(datos))

    # ---- tarjetas ----

    def _limpiar_cards(self):
        while self.fila_cards.count():
            item = self.fila_cards.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)   # quita del árbol de inmediato (evita restos pintados)
                w.deleteLater()

    def _reconstruir_cards(self, datos):
        self._limpiar_cards()

        hay_real = bool(datos["meses_con_real"])

        self.fila_cards.addWidget(self._card(
            "Proyectado (meses con dato real)",
            _fmt_money(datos["acum_proyectado"]) if hay_real else "—",
            COLOR_TEXTO_SECUNDARIO,
        ))
        self.fila_cards.addWidget(self._card(
            "Real acumulado",
            _fmt_money(datos["acum_real"]) if hay_real else "—",
            COLOR_PRIMARIO,
        ))

        if hay_real:
            favorable = (
                datos["desvio_abs"] >= 0 if self.mayor_es_mejor
                else datos["desvio_abs"] <= 0
            )
            color = COLOR_EXITO if favorable else COLOR_PELIGRO
            signo = "+" if datos["desvio_abs"] >= 0 else "−"
            valor = (
                f"{signo}{_fmt_money(abs(datos['desvio_abs']))}"
                f"   ({datos['desvio_pct']:+.1f}%)"
            )
        else:
            color = COLOR_TEXTO_SECUNDARIO
            valor = "Sin datos reales aún"

        self.fila_cards.addWidget(self._card("Desvío", valor, color))

    def _card(self, titulo, valor, color_valor):
        frame = QFrame()
        frame.setObjectName("StatCard")
        frame.setStyleSheet(f"""
            #StatCard {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 14px;
            }}
        """)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)

        lbl_t = QLabel(titulo.upper())
        lbl_t.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;"
        )
        lbl_t.setWordWrap(True)

        lbl_v = QLabel(valor)
        lbl_v.setStyleSheet(f"color: {color_valor}; font-size: 20px; font-weight: 800;")

        lay.addWidget(lbl_t)
        lay.addWidget(lbl_v)
        return frame

    # ---- gráfico ----

    def _construir_chart(self, datos):
        proyectada = datos["proyectada"]
        real = datos["real"]
        meses_con_real = datos["meses_con_real"]

        chart = QChart()
        chart.setBackgroundVisible(False)

        titulo_font = QFont()
        titulo_font.setPointSize(13)
        titulo_font.setBold(True)
        chart.setTitleFont(titulo_font)
        chart.setTitleBrush(QColor(COLOR_TEXTO_SECUNDARIO))
        anio = self.empresa.anio_base if self.empresa else _ANO_ACTUAL
        chart.setTitle(f"{self.categoria.capitalize()}: real vs. proyectado · {anio}")

        valores_para_max = list(proyectada) + [real[m] for m in meses_con_real] + [1.0]
        maximo = max(valores_para_max)
        div, sufijo = _escala(maximo)

        # Serie proyectada (todos los meses)
        s_proy = QLineSeries()
        s_proy.setName("Proyectado")
        for m in range(12):
            s_proy.append(m, proyectada[m] / div)
        pen_proy = QPen(QColor(_COLOR_PROY))
        pen_proy.setWidth(2)
        pen_proy.setStyle(Qt.DashLine)
        s_proy.setPen(pen_proy)

        # Serie real (solo meses cargados)
        s_real = QLineSeries()
        s_real.setName("Real")
        for m in meses_con_real:
            s_real.append(m, real[m] / div)
        pen_real = QPen(QColor(_COLOR_REAL))
        pen_real.setWidth(3)
        s_real.setPen(pen_real)
        s_real.setPointsVisible(True)

        chart.addSeries(s_proy)
        chart.addSeries(s_real)

        eje_x = QBarCategoryAxis()
        eje_x.append(MESES)
        eje_x.setLabelsColor(QColor(COLOR_TEXTO_SECUNDARIO))
        eje_x.setGridLineVisible(False)
        chart.addAxis(eje_x, Qt.AlignBottom)
        s_proy.attachAxis(eje_x)
        s_real.attachAxis(eje_x)

        eje_y = QValueAxis()
        eje_y.setTitleText(sufijo)
        eje_y.setLabelFormat("%.1f")
        eje_y.setRange(0, (maximo / div) * 1.12)
        eje_y.setLabelsColor(QColor(COLOR_TEXTO_SECUNDARIO))
        eje_y.setGridLineColor(QColor("#eef2f7"))
        chart.addAxis(eje_y, Qt.AlignLeft)
        s_proy.attachAxis(eje_y)
        s_real.attachAxis(eje_y)

        legend = chart.legend()
        legend.setVisible(True)
        legend.setAlignment(Qt.AlignBottom)
        legend.setLabelColor(QColor(COLOR_TEXTO_SECUNDARIO))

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

        encabezado = QLabel("Realidad vs. Proyección")
        encabezado.setStyleSheet(
            "font-size: 20px; font-weight: 800; color: #1f2937;"
        )
        layout.addWidget(encabezado)

        subtitulo = QLabel(
            "Cada línea sólida (azul) es el dato real cargado; la línea punteada (gris) "
            "es la proyección. El espacio entre ambas es el desvío."
        )
        subtitulo.setWordWrap(True)
        subtitulo.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 13px;"
        )
        layout.addWidget(subtitulo)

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

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return
        self.graf_ventas.refrescar(empresa)
        self.graf_costos.refrescar(empresa)
        self.graf_gastos.refrescar(empresa)

        pendientes = self.controller.meses_pendientes_datos_reales(empresa)
        self.banner.actualizar(texto_aviso_datos_reales(pendientes, empresa.anio_base))
