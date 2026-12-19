"""
Página «En simple» del tablero: los mismos números dichos como los diría el
dueño de una pyme, a pedido de la contadora (inspirado en las calculadoras de
ganancia y de punto de equilibrio que le gustaron).

    · A la izquierda, «¿Adónde va la plata?»: una cascada ventas → costos →
      margen bruto → gastos → te queda, con cuánto es cada paso de cada $100.
    · A la derecha, «¿Cuánto tenés que vender?»: el punto de equilibrio llevado
      a un mes, a un día de venta y a cantidad de ventas, con la venta promedio
      y los días que se vende por mes (se guardan en la empresa).

No calcula nada por su cuenta: todo sale de backend/indicadores.py.
"""

import math

from PySide6.QtCore import QLocale, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractSpinBox, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QSpinBox, QVBoxLayout, QWidget,
)

from backend import indicadores as kpi
from ui.helpers.escala import escala
from ui.helpers.formato import formatear_monto, formatear_porcentaje
from ui.helpers.tema import tema

LOCALE_AR = QLocale(QLocale.Spanish, QLocale.Argentina)

ETIQUETAS_CASCADA = {
    "ventas": "Ventas",
    "costos": "Costos",
    "bruto": "Margen bruto",
    "gastos": "Gastos de estructura",
    "neta": "Te queda",
}
ETIQUETAS_DIAS = {20: "Lun a vie", 26: "Lun a sáb", 30: "Todos los días"}


def monto(valor):
    texto = formatear_monto(abs(valor))
    return f"−${texto}" if valor < 0 else f"${texto}"


def pesos_de_100(valor):
    """35.2 -> '$35'; 0.6 -> '$0,6' (con menos de $10 se ve el decimal)."""
    valor = abs(valor)
    if valor >= 9.95:
        return f"${round(valor)}"
    return "$" + formatear_porcentaje(valor).rstrip("%")


def cantidad(valor, decimales=0):
    """Cantidad con punto de miles y coma decimal: 1254 -> '1.254'."""
    return LOCALE_AR.toString(float(valor), "f", decimales)


def ventas_redondeadas(valor):
    """Ventas que hacen falta: hacia arriba, porque con una menos no se llega."""
    return math.ceil(valor - 1e-9)


# ------------------------------------------------------------------ cascada


class Cascada(QWidget):
    """
    Cascada horizontal: una fila por paso, la barra de cada resta arranca donde
    terminó la anterior. Dibujada a mano para que siga el tema y el zoom.
    """

    def __init__(self):
        super().__init__()
        self.pasos = []
        self.ventas = 0.0
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_pasos(self, pasos, ventas):
        self.pasos = pasos
        self.ventas = ventas
        self.setFixedHeight(self._alto_fila() * max(len(pasos), 1))
        self.update()

    @staticmethod
    def _alto_fila():
        return escala.px(34)

    def aplicar_zoom(self):
        self.setFixedHeight(self._alto_fila() * max(len(self.pasos), 1))
        self.update()

    def _tramos(self):
        """(inicio, fin) de la barra de cada paso, en pesos."""
        tramos, acumulado = [], 0.0
        for _clave, valor, tipo in self.pasos:
            if tipo == "resta":
                tramos.append((acumulado + valor, acumulado))
                acumulado += valor
            else:
                tramos.append((0.0, valor))
                acumulado = valor
        return tramos

    def _color(self, clave, valor):
        c = tema.c
        if clave == "neta":
            return c["exito"] if valor >= 0 else c["peligro"]
        return {"ventas": c["primario"], "costos": c["texto_ter"],
                "bruto": c["primario"], "gastos": c["ambar"]}[clave]

    def paintEvent(self, _evento):
        if not self.pasos:
            return
        c = tema.c
        px = escala.px
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        alto = self._alto_fila()
        ancho_etiqueta = px(150)
        ancho_valor = px(170)
        x0 = ancho_etiqueta
        ancho_barras = max(self.width() - ancho_etiqueta - ancho_valor - px(12), px(40))

        tramos = self._tramos()
        minimo = min([0.0] + [min(t) for t in tramos])
        maximo = max([1.0] + [max(t) for t in tramos])
        rango = maximo - minimo

        def x(valor):
            return x0 + (valor - minimo) / rango * ancho_barras

        fuente = QFont(self.font())
        fuente.setPixelSize(px(13))
        fuente_negrita = QFont(fuente)
        fuente_negrita.setBold(True)
        fuente_chica = QFont(fuente)
        fuente_chica.setPixelSize(px(11))

        anterior = None
        for i, ((clave, valor, tipo), (ini, fin)) in enumerate(zip(self.pasos, tramos)):
            y = i * alto
            resaltada = tipo != "resta"
            # Etiqueta
            p.setFont(fuente_negrita if resaltada else fuente)
            p.setPen(QColor(c["texto"] if resaltada else c["texto_sec"]))
            signo = "− " if tipo == "resta" else ("= " if tipo == "subtotal" else "")
            p.drawText(QRectF(0, y, ancho_etiqueta - px(8), alto),
                       Qt.AlignVCenter | Qt.AlignLeft, signo + ETIQUETAS_CASCADA[clave])
            # Línea guía desde el final de la barra anterior
            if anterior is not None:
                pen = QPen(QColor(c["borde"]))
                pen.setStyle(Qt.DashLine)
                p.setPen(pen)
                p.drawLine(int(x(anterior)), int(y - alto * 0.22), int(x(anterior)),
                           int(y + alto * 0.22))
            # Barra
            color = QColor(self._color(clave, valor))
            if clave == "bruto":
                color.setAlpha(150)
            izquierda, derecha = sorted((x(ini), x(fin)))
            barra = QRectF(izquierda, y + alto * 0.22, max(derecha - izquierda, 2.0), alto * 0.56)
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(barra, px(4), px(4))
            anterior = fin if tipo != "resta" else ini
            # Valor y «$x de cada $100»
            p.setFont(fuente_negrita if resaltada else fuente)
            color_valor = c["texto"]
            if clave == "neta":
                color_valor = c["exito"] if valor >= 0 else c["peligro"]
            p.setPen(QColor(color_valor))
            texto = monto(valor)
            caja = QRectF(self.width() - ancho_valor, y, ancho_valor, alto * 0.62)
            p.drawText(caja, Qt.AlignRight | Qt.AlignBottom, texto)
            de_100 = kpi.de_cada_100(abs(valor), self.ventas)
            if de_100 is not None and clave != "ventas":
                p.setFont(fuente_chica)
                p.setPen(QColor(c["texto_ter"]))
                p.drawText(QRectF(self.width() - ancho_valor, y + alto * 0.6, ancho_valor,
                                  alto * 0.4),
                           Qt.AlignRight | Qt.AlignTop, f"{pesos_de_100(de_100)} de cada $100")
        p.end()


# --------------------------------------------------------- tarjeta / dato


class _Dato(QWidget):
    """Número grande con su leyenda debajo (como en las calculadoras)."""

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.lbl_valor = QLabel("—")
        self.lbl_texto = QLabel()
        self.lbl_texto.setWordWrap(True)
        lay.addWidget(self.lbl_valor)
        lay.addWidget(self.lbl_texto)

    def set_datos(self, valor, texto):
        self.lbl_valor.setText(valor)
        self.lbl_texto.setText(texto)

    def aplicar_tema(self, color="texto"):
        c = tema.c
        px = escala.px
        self.lbl_valor.setStyleSheet(
            f"color: {c[color]}; font-size: {px(20)}px; font-weight: 800;")
        self.lbl_texto.setStyleSheet(f"color: {c['texto_sec']}; font-size: {px(12)}px;")


def _tarjeta(titulo, subtitulo):
    marco = QFrame()
    marco.setObjectName("TarjetaSimple")
    lay = QVBoxLayout(marco)
    lay.setContentsMargins(18, 14, 18, 14)
    lay.setSpacing(8)
    lbl_titulo = QLabel(titulo)
    lbl_sub = QLabel(subtitulo)
    lbl_sub.setWordWrap(True)
    lay.addWidget(lbl_titulo)
    lay.addWidget(lbl_sub)
    marco.lbl_titulo = lbl_titulo
    marco.lbl_sub = lbl_sub
    return marco, lay


# ---------------------------------------------------------------- página


class PaginaEnSimple(QWidget):
    """«¿Adónde va la plata?» y «¿Cuánto tenés que vender?» del período elegido."""

    venta_promedio_cambiada = Signal(float)
    dias_venta_cambiados = Signal(int)

    def __init__(self):
        super().__init__()
        self._actualizando = False
        self._ultimo = None   # (p, meses, periodo, dias, venta_promedio)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(12)

        # ---- ¿Adónde va la plata?
        self.card_plata, lay_plata = _tarjeta(
            "¿Adónde va la plata?",
            "De lo que vendiste se van primero los costos, después los gastos; "
            "lo que sobra es tu ganancia.")
        self.cascada = Cascada()
        lay_plata.addWidget(self.cascada)
        self.lbl_resultado = QLabel()
        self.lbl_resultado.setWordWrap(True)
        lay_plata.addWidget(self.lbl_resultado)
        lay_plata.addStretch()
        lay.addWidget(self.card_plata, stretch=11)

        # ---- ¿Cuánto tenés que vender?
        self.card_eq, lay_eq = _tarjeta(
            "¿Cuánto tenés que vender para no perder plata?",
            "Tu punto de equilibrio llevado al día a día. Cargá cuánto te compra en "
            "promedio cada cliente y cuántos días por mes vendés.")

        entradas = QGridLayout()
        entradas.setHorizontalSpacing(12)
        entradas.setVerticalSpacing(4)
        self.lbl_venta_prom = QLabel("Tu venta promedio")
        self.lbl_dias = QLabel("Días que vendés por mes")
        self.spin_venta = QDoubleSpinBox()
        self.spin_venta.setLocale(LOCALE_AR)
        self.spin_venta.setDecimals(0)
        self.spin_venta.setRange(0, 1e12)
        self.spin_venta.setPrefix("$ ")
        self.spin_venta.setGroupSeparatorShown(True)
        self.spin_venta.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.spin_venta.setSpecialValueText("sin cargar")
        self.spin_venta.setToolTip("Cuánto te compra, en promedio, cada cliente (sin IVA).")
        self.spin_venta.editingFinished.connect(self._on_venta)
        self.spin_dias = QSpinBox()
        self.spin_dias.setRange(1, 31)
        self.spin_dias.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.spin_dias.setAlignment(Qt.AlignCenter)
        self.spin_dias.valueChanged.connect(self._on_dias)
        fila_dias = QHBoxLayout()
        fila_dias.setSpacing(6)
        fila_dias.addWidget(self.spin_dias)
        self.botones_dias = {}
        for dias in kpi.OPCIONES_DIAS_VENTA:
            btn = QPushButton(f"{ETIQUETAS_DIAS[dias]} ({dias})")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, d=dias: self.spin_dias.setValue(d))
            self.botones_dias[dias] = btn
            fila_dias.addWidget(btn)
        fila_dias.addStretch()
        entradas.addWidget(self.lbl_venta_prom, 0, 0)
        entradas.addWidget(self.lbl_dias, 0, 1)
        entradas.addWidget(self.spin_venta, 1, 0)
        entradas.addLayout(fila_dias, 1, 1)
        entradas.setColumnStretch(1, 1)
        lay_eq.addLayout(entradas)

        self.lbl_eq_mes = QLabel()
        self.lbl_eq_mes.setWordWrap(True)
        lay_eq.addWidget(self.lbl_eq_mes)

        grilla = QGridLayout()
        grilla.setHorizontalSpacing(18)
        grilla.setVerticalSpacing(10)
        self.d_por_dia = _Dato()
        self.d_ventas_mes = _Dato()
        self.d_ventas_dia = _Dato()
        self.d_hoy = _Dato()
        grilla.addWidget(self.d_por_dia, 0, 0)
        grilla.addWidget(self.d_hoy, 0, 1)
        grilla.addWidget(self.d_ventas_mes, 1, 0)
        grilla.addWidget(self.d_ventas_dia, 1, 1)
        lay_eq.addLayout(grilla)

        self.lbl_cuentas = QLabel()
        self.lbl_cuentas.setWordWrap(True)
        lay_eq.addWidget(self.lbl_cuentas)
        lay_eq.addStretch()
        lay.addWidget(self.card_eq, stretch=10)

        tema.cambiado.connect(self.aplicar_tema)
        self.aplicar_tema()

    # ------------------------------------------------------------ entradas

    def set_parametros(self, venta_promedio, dias):
        self._actualizando = True
        self.spin_venta.setValue(venta_promedio or 0.0)
        self.spin_dias.setValue(dias)
        self._actualizando = False
        self._marcar_dias()

    def _marcar_dias(self):
        for dias, btn in self.botones_dias.items():
            btn.setChecked(dias == self.spin_dias.value())

    def _on_venta(self):
        if not self._actualizando:
            self.venta_promedio_cambiada.emit(float(self.spin_venta.value()))

    def _on_dias(self, dias):
        self._marcar_dias()
        if not self._actualizando:
            self.dias_venta_cambiados.emit(int(dias))

    # ------------------------------------------------------------ datos

    def pintar(self, p, meses, periodo, dias, venta_promedio):
        """
        `p` = KPIs del período (backend.indicadores.indicadores), `meses` =
        cantidad de meses del período, `periodo` = su nombre («Ene–dic»).
        """
        self._ultimo = (p, meses, periodo, dias, venta_promedio)
        c = tema.c
        self.cascada.set_pasos(kpi.cascada(p), p["ventas"])
        self.lbl_resultado.setText(self._texto_resultado(p, periodo))

        eq = kpi.equilibrio_en_el_dia_a_dia(p, meses, dias, venta_promedio)
        un_mes = meses == 1
        if eq is None:
            motivo = ("Todavía no hay ventas en el período." if not p["ventas"] else
                      "Con este margen bruto ningún nivel de venta cubre los gastos: "
                      "primero hay que mejorar precios o costos.")
            self.lbl_eq_mes.setText(motivo)
            for dato in (self.d_por_dia, self.d_hoy, self.d_ventas_mes, self.d_ventas_dia):
                dato.setVisible(False)
            self.lbl_cuentas.setText("")
            return
        for dato in (self.d_por_dia, self.d_hoy, self.d_ventas_mes, self.d_ventas_dia):
            dato.setVisible(True)

        cuando = "en el mes" if un_mes else "por mes (promedio del período)"
        self.lbl_eq_mes.setText(
            f"<span style='font-size:{escala.px(22)}px; font-weight:800; color:{c['ambar']}'>"
            f"{monto(eq['por_mes'])}</span>&nbsp;&nbsp;"
            f"<span style='color:{c['texto_sec']}'>en ventas {cuando} para cubrir "
            f"costos y gastos.</span>")

        self.d_por_dia.set_datos(monto(eq["por_dia"]), "a facturar por día")
        alcanza = eq["actual_por_dia"] >= eq["por_dia"]
        self.d_hoy.set_datos(
            monto(eq["actual_por_dia"]),
            "es lo que vendés hoy por día" + (" ✓" if alcanza else
                                              f": te faltan {monto(eq['por_dia'] - eq['actual_por_dia'])}"))
        self.d_hoy.aplicar_tema("exito" if alcanza else "peligro")
        if eq["ventas_mes"] is None:
            self.d_ventas_mes.set_datos("¿?", "ventas en el mes: cargá tu venta promedio")
            self.d_ventas_dia.set_datos("¿?", "ventas por día")
        else:
            self.d_ventas_mes.set_datos(
                cantidad(ventas_redondeadas(eq["ventas_mes"])), "ventas en el mes")
            self.d_ventas_dia.set_datos(
                cantidad(ventas_redondeadas(eq["ventas_dia"])),
                f"ventas por día ({cantidad(eq['ventas_dia'], 1)} en promedio)")

        pct = formatear_porcentaje(p["margen_bruto"] * 100)
        lineas = [f"{monto(eq['gastos_por_mes'])} de gastos ÷ {pct} de margen bruto = "
                  f"{monto(eq['por_mes'])} {'en el mes' if un_mes else 'por mes'}",
                  f"{monto(eq['por_mes'])} ÷ {dias} días = {monto(eq['por_dia'])} por día"]
        if eq["ventas_mes"] is not None:
            lineas.append(f"{monto(eq['por_mes'])} ÷ {monto(venta_promedio)} de venta "
                          f"promedio = {cantidad(ventas_redondeadas(eq['ventas_mes']))} ventas")
        self.lbl_cuentas.setText("<br>".join(lineas))

    @staticmethod
    def _texto_resultado(p, periodo):
        if not p["ventas"]:
            return f"{periodo}: todavía no hay ventas."
        neta = p["neta"]
        if neta >= 0:
            texto = (f"Cubriste costos y gastos y el negocio te dejó <b>{monto(neta)}</b>: "
                     f"{pesos_de_100(kpi.de_cada_100(neta, p['ventas']))} de cada $100 "
                     f"que vendiste.")
        else:
            texto = (f"Las ventas no alcanzaron a cubrir costos y gastos: perdiste "
                     f"<b>{monto(-neta)}</b>.")
        if p["equilibrio"] is not None:
            diferencia = p["ventas"] - p["equilibrio"]
            arriba = "por encima" if diferencia >= 0 else "por debajo"
            texto += (f" Tu punto de equilibrio en {periodo.lower()} es "
                      f"{monto(p['equilibrio'])}: vendiste {monto(abs(diferencia))} {arriba}.")
        return texto

    # ------------------------------------------------------------ tema

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        for card in (self.card_plata, self.card_eq):
            card.setStyleSheet(
                f"#TarjetaSimple {{ background: {c['superficie']}; border: 1px solid {c['borde']};"
                f" border-radius: 14px; }}")
            card.lbl_titulo.setStyleSheet(
                f"color: {c['texto']}; font-size: {px(15)}px; font-weight: 800;")
            card.lbl_sub.setStyleSheet(f"color: {c['texto_sec']}; font-size: {px(12)}px;")
        self.lbl_resultado.setStyleSheet(
            f"color: {c['texto']}; font-size: {px(13)}px; padding-top: {px(4)}px;"
            f" border-top: 1px solid {c['borde_suave']};")
        etiqueta = f"color: {c['texto']}; font-size: {px(12)}px; font-weight: 600;"
        self.lbl_venta_prom.setStyleSheet(etiqueta)
        self.lbl_dias.setStyleSheet(etiqueta)
        entrada = (
            f"border: 1px solid {c['borde']}; border-radius: 9px; padding: 5px 10px;"
            f" background: {c['input_bg']}; color: {c['texto']}; font-size: {px(13)}px;")
        self.spin_venta.setStyleSheet(f"QDoubleSpinBox {{ {entrada} }}"
                                      f"QDoubleSpinBox:focus {{ border-color: {c['primario']}; }}")
        self.spin_venta.setMinimumWidth(px(150))
        self.spin_dias.setStyleSheet(f"QSpinBox {{ {entrada} }}"
                                     f"QSpinBox:focus {{ border-color: {c['primario']}; }}")
        self.spin_dias.setFixedWidth(px(52))
        pill = (
            f"QPushButton {{ background: {c['superficie']}; color: {c['texto_sec']};"
            f" border: 1px solid {c['borde']}; border-radius: 9px; padding: 5px 9px;"
            f" font-size: {px(12)}px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {c['primario']}; }}"
            f"QPushButton:checked {{ background: {c['primario_suave']}; color: {c['primario']};"
            f" border-color: {c['primario']}; }}")
        for btn in self.botones_dias.values():
            btn.setStyleSheet(pill)
        self.lbl_eq_mes.setStyleSheet(f"font-size: {px(13)}px;")
        for dato in (self.d_por_dia, self.d_ventas_mes, self.d_ventas_dia):
            dato.aplicar_tema()
        self.d_hoy.aplicar_tema()
        self.lbl_cuentas.setStyleSheet(
            f"color: {c['texto_ter']}; font-size: {px(11)}px; padding-top: {px(4)}px;"
            f" border-top: 1px solid {c['borde_suave']};")
        self.cascada.aplicar_zoom()
        if self._ultimo is not None:
            self.pintar(*self._ultimo)
