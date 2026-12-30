"""
Páginas «En simple» y «¿Cuánto vender?» del tablero: los mismos números
dichos como los diría el dueño de una pyme, a pedido de la contadora
(inspirado en las calculadoras de ganancia y de punto de equilibrio que le
gustaron).

    · «En simple»: arriba, tres preguntas respondidas en palabras (¿ganaste
      plata?, ¿cuánto te deja cada venta?, ¿cubriste todos los gastos?), con el
      período elegido y el último mes cargado. Debajo, «¿Adónde va la plata?»:
      una cascada ventas → costos → margen bruto → gastos → te queda, con
      cuánto es cada paso de cada $100. Si el período mezcla meses reales y
      proyectados abre en «Lo que pasó» y un botón la pasa a «Cierre estimado».
    · «¿Cuánto vender?»: el punto de equilibrio llevado a un mes, a un día de
      venta y a cantidad de ventas, con la venta promedio y los días que se
      vende por mes (se guardan en la empresa).

No calcula nada por su cuenta: todo sale de backend/indicadores.py.
"""

import math

from PySide6.QtCore import QLocale, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractSpinBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QSpinBox, QVBoxLayout, QWidget,
)

from backend import indicadores as kpi
from ui.helpers.escala import escala
from ui.helpers.formato import formatear_monto, formatear_porcentaje
from ui.helpers.tema import tema
from ui.tabs.graficos import _COLOR_PROY
from ui.widgets.grilla_fluida import FilaFluida, GrillaFluida

# Lo estimado, en el gris azulado de lo proyectado en los gráficos; el del botón
# es más oscuro para que se lea el texto blanco.
COLOR_ESTIMADO = _COLOR_PROY
COLOR_ESTIMADO_BOTON = "#64748b"

LOCALE_AR = QLocale(QLocale.Spanish, QLocale.Argentina)

ETIQUETAS_CASCADA = {
    "ventas": "Ventas",
    "costos": "Costos",
    "bruto": "Margen bruto",
    "gastos": "Gastos de estructura",
}
# Cómo se llama el último paso según lo que muestra la cascada.
ETIQUETA_NETA = {"real": "Te quedó", "estimado": "Te quedaría"}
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


def sin_gastos(p):
    """Sin gastos cargados no hay punto de equilibrio que calcular (daría $0)."""
    return p["gastos"] <= 0


def ventas_redondeadas(valor):
    """Ventas que hacen falta: hacia arriba, porque con una menos no se llega."""
    return math.ceil(valor - 1e-9)


# ------------------------------------------------------------------ cascada


class Cascada(QWidget):
    """
    Cascada horizontal: una fila por paso, la barra de cada resta arranca donde
    terminó la anterior. Dibujada a mano para que siga el tema y el zoom.
    Lo estimado va en gris y con borde punteado (el gris de lo proyectado en
    los gráficos), para que no se confunda con lo real.
    """

    def __init__(self):
        super().__init__()
        self.pasos = []
        self.ventas = 0.0
        self.estimado = False
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_pasos(self, pasos, ventas, estimado=False):
        self.pasos = pasos
        self.ventas = ventas
        self.estimado = estimado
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

    def _etiqueta(self, clave):
        if clave == "neta":
            return ETIQUETA_NETA["estimado" if self.estimado else "real"]
        return ETIQUETAS_CASCADA[clave]

    def _color(self, clave, valor):
        c = tema.c
        if clave == "neta":
            return c["exito"] if valor >= 0 else c["peligro"]
        if self.estimado:
            return COLOR_ESTIMADO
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
                       Qt.AlignVCenter | Qt.AlignLeft, signo + self._etiqueta(clave))
            # Línea guía desde el final de la barra anterior
            if anterior is not None:
                pen = QPen(QColor(c["borde"]))
                pen.setStyle(Qt.DashLine)
                p.setPen(pen)
                p.drawLine(int(x(anterior)), int(y - alto * 0.22), int(x(anterior)),
                           int(y + alto * 0.22))
            # Barra
            color = QColor(self._color(clave, valor))
            if self.estimado:
                borde = QPen(color, max(px(1), 1))
                borde.setStyle(Qt.DashLine)
                color.setAlpha(70)
            elif clave == "bruto":
                color.setAlpha(150)
            izquierda, derecha = sorted((x(ini), x(fin)))
            barra = QRectF(izquierda, y + alto * 0.22, max(derecha - izquierda, 2.0), alto * 0.56)
            p.setPen(borde if self.estimado else Qt.NoPen)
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


# ------------------------------------------------------- tres respuestas


def _veces(cobertura):
    """2.478 -> '2,5 veces'; 1.3 -> '30% más'."""
    if cobertura >= 2:
        return f"{cantidad(cobertura, 1)} veces lo necesario"
    return f"{formatear_porcentaje((cobertura - 1) * 100)} más de lo necesario"


# Qué tan real es el período del filtro. REAL y ESTIMADO son también las dos
# vistas de la cascada.
REAL, MIXTO, ESTIMADO = "real", "mixto", "estimado"


def datos_cascada(p, vista=REAL, tipo=REAL, real=None, etiqueta_real="", etiqueta_periodo="",
                  mezcla="", aviso_incompleto=""):
    """
    Qué muestra «¿Adónde va la plata?»: {"p", "estimado", "titulo", "subtitulo"}.

    Nunca mezcla real y proyectado sin decirlo. Con el período MIXTO manda la
    `vista` elegida: REAL usa solo los meses cerrados (los mismos números que
    las tres respuestas) y ESTIMADO el período entero. Si el período es todo
    real o todo proyectado hay una sola vista posible y `vista` no cuenta.
    `mezcla` = «3 meses reales + 9 proyectados»; `aviso_incompleto` avisa si a
    un mes cerrado le falta cargar algo: lo real no lo suma ni lo completa.
    """
    estimado = tipo == ESTIMADO or (tipo == MIXTO and vista == ESTIMADO)
    if estimado:
        detalle = mezcla if tipo == MIXTO else "todo proyectado"
        return {"p": p, "estimado": True, "titulo": "¿Adónde iría la plata?",
                "subtitulo": f"<b>{etiqueta_periodo}, estimado ({detalle}).</b> "
                             "Así cerraría el período si se cumple la proyección."}
    etiqueta = f"{etiqueta_real}, meses cerrados" if tipo == MIXTO else etiqueta_periodo
    subtitulo = (f"<b>{etiqueta}.</b> De lo que vendiste salieron primero los costos y "
                 "después los gastos; lo que sobró es tu ganancia.")
    if aviso_incompleto:
        subtitulo += f" <b style='color:{tema.c['ambar']}'>{aviso_incompleto}</b>"
    return {"p": real if tipo == MIXTO else p, "estimado": False,
            "titulo": "¿Adónde fue la plata?", "subtitulo": subtitulo}


def _ganancia(p, estimado=False):
    """Respuesta a «¿Ganaste plata?» con los KPIs `p`; en condicional si es estimado."""
    de_100 = pesos_de_100(kpi.de_cada_100(abs(p["neta"]), p["ventas"]))
    if p["neta"] >= 0:
        if estimado:
            return {"valor": f"Ganarías {monto(p['neta'])}", "color": "exito",
                    "texto": f"Te quedarían {de_100} de cada $100 que vendas."}
        return {"valor": f"Sí, {monto(p['neta'])}", "color": "exito",
                "texto": f"Te quedan {de_100} de cada $100 que vendés."}
    if estimado:
        return {"valor": f"Perderías {monto(-p['neta'])}", "color": "peligro",
                "texto": f"Perderías {de_100} de cada $100 que vendas."}
    return {"valor": f"No, perdiste {monto(-p['neta'])}", "color": "peligro",
            "texto": f"Perdés {de_100} de cada $100 que vendés."}


def _margen(p, estimado=False):
    if p["bruto"] <= 0:
        return {"valor": "Nada", "color": "peligro",
                "texto": ("Venderías" if estimado else "Vendés")
                + " por debajo del costo: no queda nada para los gastos."}
    pct = formatear_porcentaje(p["margen_bruto"] * 100)
    lo_que = "lo que vendas" if estimado else "lo que vendés"
    return {"valor": f"{pesos_de_100(kpi.de_cada_100(p['bruto'], p['ventas']))} de cada $100",
            "color": "texto",
            "texto": f"después de pagar los costos de {lo_que} (margen bruto {pct})."}


def _equilibrio(p, estimado=False):
    if p["equilibrio"] is None:
        return {"valor": "No", "color": "peligro",
                "texto": "Con este margen, ninguna venta alcanza a cubrir los gastos."}
    if not p["gastos"]:
        # Pasa, por ejemplo, al empezar un año: hay ventas pero no hay gastos.
        return {"valor": "Sin gastos cargados", "color": "texto_sec",
                "texto": "Cargá los gastos para saber cuánto "
                         + ("necesitarías vender." if estimado else "necesitabas vender.")}
    if p["ventas"] >= p["equilibrio"]:
        if estimado:
            return {"valor": "Sí, cubrirías todo", "color": "exito",
                    "texto": f"Necesitarías vender {monto(p['equilibrio'])}; "
                             f"venderías {_veces(p['cobertura'])}."}
        return {"valor": "Sí, y te sobró", "color": "exito",
                "texto": f"Necesitabas vender {monto(p['equilibrio'])}; "
                         f"vendiste {_veces(p['cobertura'])}."}
    falta = monto(p["equilibrio"] - p["ventas"])
    if estimado:
        return {"valor": f"No, faltarían {falta}", "color": "peligro",
                "texto": f"Necesitarías vender {monto(p['equilibrio'])} y "
                         f"venderías {monto(p['ventas'])}."}
    return {"valor": f"No, faltaron {falta}", "color": "peligro",
            "texto": f"Necesitabas vender {monto(p['equilibrio'])} y "
                     f"vendiste {monto(p['ventas'])}."}


def _resumen_estimado(p):
    """Lo estimado de cada pregunta en una línea corta, para el pie."""
    if not p["ventas"]:
        return dict.fromkeys(("ganancia", "margen", "equilibrio"), "sin ventas")
    de_100 = pesos_de_100(kpi.de_cada_100(abs(p["neta"]), p["ventas"]))
    if p["neta"] >= 0:
        ganancia = f"ganarías {monto(p['neta'])} ({de_100} de cada $100)"
    else:
        ganancia = f"perderías {monto(-p['neta'])} ({de_100} de cada $100)"
    if p["bruto"] > 0:
        margen = f"{pesos_de_100(kpi.de_cada_100(p['bruto'], p['ventas']))} de cada $100"
    else:
        margen = "venderías por debajo del costo"
    if p["equilibrio"] is None:
        equilibrio = "ninguna venta cubriría los gastos"
    elif not p["gastos"]:
        equilibrio = "sin gastos cargados"
    elif p["ventas"] >= p["equilibrio"]:
        equilibrio = f"cubrirías los gastos ({_veces(p['cobertura'])})"
    else:
        equilibrio = f"te faltarían {monto(p['equilibrio'] - p['ventas'])}"
    return {"ganancia": ganancia, "margen": margen, "equilibrio": equilibrio}


def _a_medias(r, aviso):
    """
    Lo real con datos sin cargar no es una conclusión: sin los gastos, cualquier
    venta parece ganancia. Se dice «por ahora», sin verde ni rojo, y qué falta.
    """
    for clave, datos in r.items():
        if datos["valor"] == "Sin ventas":
            continue
        if clave != "margen":
            datos["valor"] = "Por ahora: " + _primera_minuscula(datos["valor"])
        datos["color"] = "ambar"
        datos["texto"] += f" {aviso}"
    return r


def respuestas(p, tipo=REAL, real=None, etiqueta_real="", etiqueta_periodo="", u=None,
               etiqueta_u="", aviso_incompleto=""):
    """
    Las tres preguntas de arriba de «En simple», respondidas en palabras.

    Lo que se afirma («Sí, ganaste») sale SOLO de meses con datos reales; lo
    proyectado se dice en condicional y rotulado como estimado, como separan
    los sistemas de gestión el «real a la fecha» del «cierre estimado».

    - `p`: KPIs del período elegido (real donde hay, proyección donde no).
    - `tipo`: REAL (todos los meses del período tienen datos reales), MIXTO
      (algunos) o ESTIMADO (ninguno: todo es proyección).
    - `real`: con MIXTO, los KPIs de los meses del período con datos reales;
      `etiqueta_real` los nombra («Ene–mar») y `etiqueta_periodo` al período
      entero («Ene–dic»).
    - `u`: KPIs del último mes cargado, para el pie cuando el período es REAL.
    - `aviso_incompleto`: qué falta cargar en los meses reales, si falta algo.

    Devuelve {"ganancia" | "margen" | "equilibrio": {"valor", "texto", "pie",
    "color"}}, con color = clave del tema para el valor.
    """
    claves = ("ganancia", "margen", "equilibrio")
    armar = {"ganancia": _ganancia, "margen": _margen, "equilibrio": _equilibrio}

    if not p["ventas"]:
        return {k: {"valor": "Sin ventas", "texto": "Todavía no hay ventas en el período.",
                    "pie": "", "color": "texto_sec"} for k in claves}

    if tipo == MIXTO:
        # Período mezclado: arriba lo real, al pie el cierre estimado.
        estimado = _resumen_estimado(p)
        r = {}
        for k in claves:
            if real["ventas"]:
                r[k] = armar[k](real)
                r[k]["texto"] = f"{etiqueta_real}, meses cerrados: " + _primera_minuscula(
                    r[k]["texto"])
            else:
                r[k] = {"valor": "Sin ventas", "color": "texto_sec",
                        "texto": f"{etiqueta_real}: los meses cerrados no tienen ventas."}
            r[k]["pie"] = (f"Cierre estimado {etiqueta_periodo.lower()} "
                           f"(real + proyección): {estimado[k]}")
        return _a_medias(r, aviso_incompleto) if aviso_incompleto else r

    if tipo == ESTIMADO:
        # Ningún mes real en el período: todo es proyección, en condicional.
        r = {k: armar[k](p, estimado=True) for k in claves}
        for k in claves:
            donde = f" {etiqueta_periodo.lower()}" if etiqueta_periodo else ""
            r[k]["texto"] = f"Estimado{donde} (proyección): " + _primera_minuscula(r[k]["texto"])
            r[k]["pie"] = ""
        return r

    # Todo el período con datos reales.
    r = {k: armar[k](p) for k in claves}
    pies = dict.fromkeys(claves, "")
    if u is not None and u["ventas"]:
        ru = _resumen_real_corto(u)
        pies = {k: f"{etiqueta_u}: {ru[k]}" for k in claves}
    for k in claves:
        r[k]["pie"] = pies[k]
        if etiqueta_periodo:
            r[k]["texto"] = f"{etiqueta_periodo}: " + _primera_minuscula(r[k]["texto"])
    return _a_medias(r, aviso_incompleto) if aviso_incompleto else r


def _primera_minuscula(texto):
    return texto[:1].lower() + texto[1:]


def _resumen_real_corto(u):
    """El último mes en una línea corta por pregunta (pie de un período real)."""
    de_100 = pesos_de_100(kpi.de_cada_100(abs(u["neta"]), u["ventas"]))
    signo = "" if u["neta"] >= 0 else "perdiste "
    ganancia = f"{signo}{monto(abs(u['neta']))} ({de_100} de cada $100)"
    if u["bruto"] > 0:
        margen = f"{pesos_de_100(kpi.de_cada_100(u['bruto'], u['ventas']))} de cada $100"
    else:
        margen = "vendiste por debajo del costo"
    if u["equilibrio"] is None:
        equilibrio = "ninguna venta cubría los gastos"
    elif not u["gastos"]:
        equilibrio = "sin gastos cargados"
    else:
        equilibrio = f"necesitabas {monto(u['equilibrio'])}, vendiste {monto(u['ventas'])}"
    return {"ganancia": ganancia, "margen": margen, "equilibrio": equilibrio}


class _Respuesta(QFrame):
    """Una de las tres preguntas: pregunta, respuesta grande, explicación, último mes."""

    def __init__(self, pregunta, color_borde):
        super().__init__()
        self.setObjectName("RespuestaSimple")
        self.color_borde = color_borde
        self.color_valor = "texto"
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)
        self.lbl_pregunta = QLabel(pregunta.upper())
        self.lbl_valor = QLabel("—")
        self.lbl_texto = QLabel()
        self.lbl_pie = QLabel()
        for lbl in (self.lbl_pregunta, self.lbl_valor, self.lbl_texto, self.lbl_pie):
            lbl.setWordWrap(True)
            lay.addWidget(lbl)
        lay.addStretch()

    def set_datos(self, datos):
        self.lbl_valor.setText(datos["valor"])
        self.lbl_texto.setText(datos["texto"])
        self.lbl_pie.setText(datos["pie"])
        self.lbl_pie.setVisible(bool(datos["pie"]))
        self.color_valor = datos["color"]
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        self.setStyleSheet(
            f"#RespuestaSimple {{ background: {c['superficie']}; border: 1px solid {c['borde']};"
            f" border-top: {px(4)}px solid {c[self.color_borde]}; border-radius: 14px; }}")
        self.lbl_pregunta.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(11)}px; font-weight: 700;")
        self.lbl_valor.setStyleSheet(
            f"color: {c[self.color_valor]}; font-size: {px(20)}px; font-weight: 800;")
        self.lbl_texto.setStyleSheet(f"color: {c['texto']}; font-size: {px(13)}px;")
        self.lbl_pie.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(12)}px; padding-top: {px(4)}px;"
            f" border-top: 1px solid {c['borde_suave']};")


# ---------------------------------------------------------------- páginas


class PaginaEnSimple(QWidget):
    """
    Tres preguntas respondidas en palabras (¿ganaste plata?, ¿cuánto te deja
    cada venta?, ¿cubriste los gastos?) y debajo «¿Adónde va la plata?».
    """

    ir_a_cuanto_vender = Signal()

    def __init__(self):
        super().__init__()
        self._ultimo = None   # (p, mezcla, aviso_incompleto, contexto)
        self._vista = REAL    # lo que muestra la cascada si el período es MIXTO

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(12)

        self.r_ganancia = _Respuesta("¿Ganaste plata?", "exito")
        self.r_margen = _Respuesta("¿Cuánto te deja cada venta?", "primario")
        self.r_equilibrio = _Respuesta("¿Cubriste todos los gastos?", "ambar")
        self.respuestas = {"ganancia": self.r_ganancia, "margen": self.r_margen,
                           "equilibrio": self.r_equilibrio}
        # Con zoom alto, una debajo de la otra.
        lay.addWidget(GrillaFluida(self.respuestas.values(), (3, 1), ancho_minimo=250))

        self.card_plata, lay_plata = _tarjeta("¿Adónde fue la plata?", "")
        self.btn_cuanto = QPushButton("¿Cuánto tengo que vender por día? →")
        self.btn_cuanto.setCursor(Qt.PointingHandCursor)
        self.btn_cuanto.setFlat(True)
        self.btn_cuanto.setToolTip("Abre la pestaña «¿Cuánto vender?»")
        self.btn_cuanto.clicked.connect(self.ir_a_cuanto_vender.emit)
        # Real o estimado: solo se ven si el período tiene de los dos.
        self.botones_vista = {}
        for vista, texto, tip in (
            (REAL, "Lo que pasó", "Solo los meses cerrados, con datos reales"),
            (ESTIMADO, "Cierre estimado",
             "Todo el período: los meses reales más la proyección del resto"),
        ):
            btn = QPushButton(texto)
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _c=False, v=vista: self._elegir_vista(v))
            self.botones_vista[vista] = btn
        # El título comparte fila con esos botones y el atajo a «¿Cuánto vender?».
        lay_plata.removeWidget(self.card_plata.lbl_titulo)
        botones = QWidget()
        cabecera = QHBoxLayout(botones)
        cabecera.setContentsMargins(0, 0, 0, 0)
        cabecera.setSpacing(6)
        for btn in self.botones_vista.values():
            cabecera.addWidget(btn)
        cabecera.addStretch()
        derecha = QWidget()
        lay_atajo = QHBoxLayout(derecha)
        lay_atajo.setContentsMargins(0, 0, 0, 0)
        lay_atajo.addStretch()
        lay_atajo.addWidget(self.btn_cuanto)
        lay_plata.insertWidget(0, FilaFluida(
            (self.card_plata.lbl_titulo, botones, derecha), espacio=10))
        self.cascada = Cascada()
        lay_plata.addWidget(self.cascada)
        lay.addWidget(self.card_plata)
        lay.addStretch()

        tema.cambiado.connect(self.aplicar_tema)
        self.aplicar_tema()

    def mostrar_lo_real(self):
        """Vuelve la cascada a «Lo que pasó», que es como abre siempre."""
        self._elegir_vista(REAL)

    def hideEvent(self, evento):
        # Al volver a la página (no al restaurar la ventana) se arranca en lo real.
        super().hideEvent(evento)
        if not evento.spontaneous():
            self.mostrar_lo_real()

    def _elegir_vista(self, vista):
        self._vista = vista
        self._pintar_cascada()

    def _pintar_cascada(self):
        if self._ultimo is None:
            return
        p, mezcla, aviso, contexto = self._ultimo
        tipo = contexto.get("tipo", REAL)
        datos = datos_cascada(
            p, self._vista, tipo, real=contexto.get("real"),
            etiqueta_real=contexto.get("etiqueta_real", ""),
            etiqueta_periodo=contexto.get("etiqueta_periodo", ""),
            mezcla=mezcla, aviso_incompleto=aviso)
        for vista, btn in self.botones_vista.items():
            btn.setVisible(tipo == MIXTO)
            btn.setChecked(vista == self._vista)
        self.cascada.set_pasos(kpi.cascada(datos["p"]), datos["p"]["ventas"], datos["estimado"])
        self.card_plata.lbl_titulo.setText(datos["titulo"])
        self.card_plata.lbl_sub.setText(datos["subtitulo"])
        _estilo_tarjeta(self.card_plata, estimado=datos["estimado"])

    def pintar(self, p, mezcla="", aviso_incompleto="", **contexto):
        """
        `p` = KPIs del período; `contexto` = lo que sigue a `p` en respuestas()
        (tipo, real, etiquetas, último mes). `mezcla` y `aviso_incompleto` van a
        datos_cascada().
        """
        self._ultimo = (p, mezcla, aviso_incompleto, contexto)
        for clave, datos in respuestas(
                p, aviso_incompleto=aviso_incompleto, **contexto).items():
            self.respuestas[clave].set_datos(datos)
        self._pintar_cascada()

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        for vista, btn in self.botones_vista.items():
            activo = COLOR_ESTIMADO_BOTON if vista == ESTIMADO else c["primario"]
            btn.setStyleSheet(
                f"QPushButton {{ background: {c['superficie']}; color: {c['texto_sec']};"
                f" border: 1px solid {c['borde']}; border-radius: 9px; padding: 4px 10px;"
                f" font-size: {px(12)}px; font-weight: 600; }}"
                f"QPushButton:hover {{ border-color: {activo}; }}"
                f"QPushButton:checked {{ background: {activo}; color: #ffffff;"
                f" border-color: {activo}; }}")
        _estilo_tarjeta(self.card_plata)
        self.btn_cuanto.setStyleSheet(
            f"QPushButton {{ color: {c['primario']}; font-size: {px(13)}px; font-weight: 700;"
            f" border: none; background: transparent; padding: 2px 4px; }}"
            f"QPushButton:hover {{ text-decoration: underline; }}")
        for r in self.respuestas.values():
            r.aplicar_tema()
        self.cascada.aplicar_zoom()
        if self._ultimo is not None:
            p, mezcla, aviso, contexto = self._ultimo
            self.pintar(p, mezcla, aviso, **contexto)


def _estilo_tarjeta(card, estimado=False):
    c = tema.c
    px = escala.px
    card.setStyleSheet(
        f"#TarjetaSimple {{ background: {c['superficie']};"
        f" border: 1px {f'dashed {COLOR_ESTIMADO}' if estimado else 'solid ' + c['borde']};"
        f" border-radius: 14px; }}")
    card.lbl_titulo.setStyleSheet(
        f"color: {c['texto']}; font-size: {px(15)}px; font-weight: 800;")
    card.lbl_sub.setStyleSheet(f"color: {c['texto_sec']}; font-size: {px(12)}px;")


class PaginaCuantoVender(QWidget):
    """«¿Cuánto tenés que vender?»: el punto de equilibrio llevado al día a día."""

    venta_promedio_cambiada = Signal(float)
    dias_venta_cambiados = Signal(int)

    def __init__(self):
        super().__init__()
        self._actualizando = False
        self._ultimo = None   # (p, meses, periodo, dias, venta_promedio, vendido)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(12)
        # ---- ¿Cuánto tenés que vender?
        self.card_eq, lay_eq = _tarjeta(
            "¿Cuánto tenés que vender para no perder plata?",
            "Es lo que tiene que facturar la empresa en total para pagar justo los "
            "costos y los gastos: con menos perdés, con más ganás.")

        self.lbl_venta_prom = QLabel("Importe promedio de cada venta")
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
        self.lbl_ayuda_venta = QLabel(
            "Lo que te compra un cliente cada vez. No es el total ÷ 12: si facturaste "
            "$1.000.000 en 50 ventas, son $20.000.")
        self.lbl_ayuda_venta.setWordWrap(True)
        self.spin_venta.editingFinished.connect(self._on_venta)
        self.spin_dias = QSpinBox()
        self.spin_dias.setRange(1, 31)
        self.spin_dias.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.spin_dias.setAlignment(Qt.AlignCenter)
        self.spin_dias.valueChanged.connect(self._on_dias)
        self.fila_dias = QWidget()
        fila_dias = QHBoxLayout(self.fila_dias)
        fila_dias.setContentsMargins(0, 0, 0, 0)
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
        lay_eq.addWidget(GrillaFluida(
            (self._columna(self.lbl_venta_prom, self.spin_venta, self.lbl_ayuda_venta),
             self._columna(self.lbl_dias, self.fila_dias)),
            (2, 1), espacio=18))

        self.lbl_eq_mes = QLabel()
        self.lbl_eq_mes.setWordWrap(True)
        lay_eq.addWidget(self.lbl_eq_mes)

        self.d_por_dia = _Dato()
        self.d_ventas_mes = _Dato()
        self.d_ventas_dia = _Dato()
        self.d_hoy = _Dato()
        self.panel_datos = GrillaFluida(
            (self.d_por_dia, self.d_hoy, self.d_ventas_mes, self.d_ventas_dia),
            (2, 1), espacio=14)
        lay_eq.addWidget(self.panel_datos)

        self.lbl_cuentas = QLabel()
        self.lbl_cuentas.setWordWrap(True)
        lay_eq.addWidget(self.lbl_cuentas)
        lay_eq.addStretch()
        # A lo ancho de toda la pantalla los números quedan muy separados.
        self.card_eq.setMaximumWidth(escala.px(980))
        lay.addWidget(self.card_eq)
        lay.addStretch()

        tema.cambiado.connect(self.aplicar_tema)
        self.aplicar_tema()

    @staticmethod
    def _columna(*widgets):
        columna = QWidget()
        lay = QVBoxLayout(columna)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        for widget in widgets:
            lay.addWidget(widget)
        lay.addStretch()
        return columna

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

    def pintar(self, p, meses, periodo, dias, venta_promedio, vendido):
        """
        `p` = KPIs del período (backend.indicadores.indicadores), `meses` =
        cantidad de meses del período, `periodo` = su nombre («Ene–dic 2026»).
        `vendido` = {"ventas", "meses", "etiqueta", "estimado"}: lo vendido en los
        meses cerrados, para comparar (o la proyección, si no hay ninguno).
        """
        self._ultimo = (p, meses, periodo, dias, venta_promedio, vendido)
        c = tema.c

        eq = kpi.equilibrio_en_el_dia_a_dia(p, meses, dias, venta_promedio)
        un_mes = meses == 1
        self.panel_datos.setVisible(eq is not None and not sin_gastos(p))
        self.lbl_cuentas.setVisible(eq is not None and not sin_gastos(p))
        if eq is None or sin_gastos(p):
            motivo = ("Todavía no hay ventas en el período." if not p["ventas"] else
                      "Todavía no hay gastos de estructura cargados: sin ellos no se "
                      "puede calcular cuánto tenés que vender." if sin_gastos(p) else
                      "Con este margen bruto ningún nivel de venta cubre los gastos: "
                      "primero hay que mejorar precios o costos.")
            self.lbl_eq_mes.setText(motivo)
            return

        cuando = f"en {periodo.lower()}" if un_mes else f"por mes, promedio de {periodo.lower()}"
        self.lbl_eq_mes.setText(
            f"<span style='font-size:{escala.px(22)}px; font-weight:800; color:{c['ambar']}'>"
            f"{monto(eq['por_mes'])}</span>&nbsp;&nbsp;"
            f"<span style='color:{c['texto_sec']}'>de ventas en total ({cuando}).</span>")

        self.d_por_dia.set_datos(monto(eq["por_dia"]), "en total, por cada día que vendés")
        actual = vendido["ventas"] / vendido["meses"] / dias
        alcanza = actual >= eq["por_dia"]
        que_es = ("venderías por día, según la proyección" if vendido["estimado"]
                  else f"vendiste por día en {vendido['etiqueta'].lower()}")
        self.d_hoy.set_datos(
            monto(actual),
            que_es + (" ✓" if alcanza else f": faltan {monto(eq['por_dia'] - actual)}"))
        self.d_hoy.aplicar_tema("exito" if alcanza else "peligro")
        if eq["ventas_mes"] is None:
            self.d_ventas_mes.set_datos("¿?", "ventas en el mes: cargá arriba el importe promedio")
            self.d_ventas_dia.set_datos("¿?", "ventas por día")
        else:
            self.d_ventas_mes.set_datos(
                cantidad(ventas_redondeadas(eq["ventas_mes"])), "ventas en el mes")
            self.d_ventas_dia.set_datos(
                cantidad(ventas_redondeadas(eq["ventas_dia"])),
                f"ventas por día ({cantidad(eq['ventas_dia'], 1)} en promedio)")

        pct = formatear_porcentaje(p["margen_bruto"] * 100)
        de_100 = pesos_de_100(kpi.de_cada_100(p["bruto"], p["ventas"]))
        lineas = [f"<b>De dónde sale:</b> tenés {monto(eq['gastos_por_mes'])} de gastos de "
                  f"estructura {'en el mes' if un_mes else 'por mes'} y de cada $100 que "
                  f"vendés te quedan {de_100} para pagarlos.",
                  f"{monto(eq['gastos_por_mes'])} de gastos ÷ {pct} de margen bruto = "
                  f"{monto(eq['por_mes'])} {'en el mes' if un_mes else 'por mes'}",
                  f"{monto(eq['por_mes'])} ÷ {dias} días = {monto(eq['por_dia'])} por día"]
        if eq["ventas_mes"] is not None:
            lineas.append(f"{monto(eq['por_mes'])} ÷ {monto(venta_promedio)} por "
                          f"venta = {cantidad(ventas_redondeadas(eq['ventas_mes']))} ventas")
        self.lbl_cuentas.setText("<br>".join(lineas))

    # ------------------------------------------------------------ tema

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        _estilo_tarjeta(self.card_eq)
        self.card_eq.setMaximumWidth(px(980))
        etiqueta = f"color: {c['texto']}; font-size: {px(12)}px; font-weight: 600;"
        self.lbl_venta_prom.setStyleSheet(etiqueta)
        self.lbl_dias.setStyleSheet(etiqueta)
        entrada = (
            f"border: 1px solid {c['borde']}; border-radius: 9px; padding: 5px 10px;"
            f" background: {c['input_bg']}; color: {c['texto']}; font-size: {px(13)}px;")
        self.spin_venta.setStyleSheet(f"QDoubleSpinBox {{ {entrada} }}"
                                      f"QDoubleSpinBox:focus {{ border-color: {c['primario']}; }}")
        self.spin_venta.setMinimumWidth(px(150))
        self.spin_venta.setMaximumWidth(px(220))
        self.lbl_ayuda_venta.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(12)}px;")
        self.spin_dias.setStyleSheet(f"QSpinBox {{ {entrada} }}"
                                     f"QSpinBox:focus {{ border-color: {c['primario']}; }}")
        self.spin_dias.setFixedWidth(max(44, px(52)))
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
            f"color: {c['texto_sec']}; font-size: {px(12)}px; padding-top: {px(4)}px;"
            f" border-top: 1px solid {c['borde_suave']};")
        if self._ultimo is not None:
            self.pintar(*self._ultimo)
