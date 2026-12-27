"""
Tab «Escenarios»: simular «¿qué pasa si...?» sin tocar los datos de la empresa.

Cada escenario guarda sólo AJUSTES sobre la proyección base («Gastos de
estructura −10 % desde abril», «Ventas +5 % todo el año», ...). La pantalla
muestra, para el escenario elegido, cómo cambian las ventas, los costos, los
gastos y la renta neta comparados contra la proyección de siempre.
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QScrollArea,
    QSizePolicy, QTabWidget, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout,
    QWidget,
)

from backend import escenario_simulado as simulacion
from helpers.calendario import MESES_DEL_ANIO, etiqueta_mes
from ui.helpers.escala import escala
from ui.helpers.estilos import (
    estilo_boton_peligro, estilo_boton_primario, estilo_boton_secundario,
    estilo_combo, estilo_input, estilos_zoom_contenido,
)
from ui.helpers.formato import formatear_monto
from ui.helpers.periodo import periodo
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.widgets.boton_ayuda import BotonAyuda
from ui.widgets.grilla_fluida import GrillaFluida
from ui.widgets.selector_periodo import SelectorPeriodo

SUBTITULO = (
    "Probá cambios sin tocar los datos cargados. Un escenario guarda sólo los "
    "ajustes (por ejemplo «gastos −10 % desde abril») y se compara contra la "
    "proyección de siempre. Si corregís los datos de la empresa, los escenarios "
    "se recalculan solos."
)

SIN_ESCENARIOS = (
    "Todavía no hay escenarios.\n\n"
    "Creá uno con «➕ Nuevo» (Ctrl+Shift+N) para probar, por ejemplo, qué pasa "
    "si bajan los gastos de estructura o si suben las ventas."
)

QUE_ES_UN_AJUSTE = (
    "Son cambios de prueba: «¿qué pasaría si…?». Tus datos cargados no se tocan; "
    "abajo ves cómo quedaría el año si pasara esto."
)

SIN_AJUSTES = (
    "Este escenario todavía no tiene ajustes, así que da igual que la base.\n"
    "Agregá uno con «➕ Agregar ajuste» (Ctrl+N)."
)

# (etiqueta, clave en el estado de resultados, es_resultado, mas_es_mejor)
FILAS_COMPARACION = [
    ("Ventas", "ventas", False, True),
    ("Costos", "costos", False, False),
    ("Resultado bruto", "bruto", True, True),
    ("Gastos de estructura", "gastos", False, False),
    ("Renta neta", "neta", True, True),
]


def _monto(valor):
    texto = formatear_monto(abs(valor))
    return f"−${texto}" if valor < 0 else f"${texto}"


def _diferencia(valor):
    if abs(valor) < 0.5:
        return "$0"
    signo = "+" if valor > 0 else "−"
    return f"{signo}${formatear_monto(abs(valor))}"


def _variacion(base, nuevo):
    if not base:
        return "—"
    pct = (nuevo - base) / abs(base) * 100
    if abs(pct) < 0.05:
        return "0,0 %"
    return f"{pct:+.1f} %".replace(".", ",").replace("-", "−")


def resumen_en_palabras(base, esc):
    """
    Lo que significa el escenario, dicho para el dueño de una pyme. Devuelve
    (titular, tono, frases): tono es "exito", "peligro" o None (no cambia).
    """
    dif_neta = esc["neta"] - base["neta"]
    if abs(dif_neta) < 0.5:
        titular, tono = "Con estos cambios, la ganancia del año no se mueve.", None
    elif esc["neta"] < 0 <= base["neta"]:
        titular = f"Con estos cambios pasarías a perder plata: {_monto(-esc['neta'])} en el año."
        tono = "peligro"
    elif esc["neta"] >= 0 > base["neta"]:
        titular = f"Con estos cambios dejarías de perder plata y ganarías {_monto(esc['neta'])}."
        tono = "exito"
    elif dif_neta > 0:
        titular = f"Con estos cambios ganarías {_monto(dif_neta)} más en el año."
        tono = "exito"
    else:
        titular = f"Con estos cambios ganarías {_monto(-dif_neta)} menos en el año."
        tono = "peligro"

    frases = []
    if esc["neta"] >= 0:
        frases.append(f"Al final del año te quedarían <b>{_monto(esc['neta'])}</b> "
                      f"(con la proyección de hoy: {_monto(base['neta'])}).")
    else:
        frases.append(f"Al final del año perderías <b>{_monto(-esc['neta'])}</b> "
                      f"(con la proyección de hoy: {_monto(base['neta'])}).")
    if esc["ventas"] and base["ventas"]:
        de_100_esc = esc["neta"] / esc["ventas"] * 100
        de_100_base = base["neta"] / base["ventas"] * 100
        if abs(de_100_esc - de_100_base) >= 0.05:
            frases.append(f"De cada $100 que vendas te quedarían {_pesos(de_100_esc)}, "
                          f"en vez de {_pesos(de_100_base)}.")
    dif_ventas = esc["ventas"] - base["ventas"]
    if abs(dif_ventas) >= 0.5:
        cuanto = "más" if dif_ventas > 0 else "menos"
        frases.append(f"Venderías {_monto(abs(dif_ventas))} {cuanto} en el año.")
    dif_salidas = (esc["costos"] + esc["gastos"]) - (base["costos"] + base["gastos"])
    if abs(dif_salidas) >= 0.5:
        cuanto = "más" if dif_salidas > 0 else "menos"
        frases.append(f"Entre costos y gastos se irían {_monto(abs(dif_salidas))} {cuanto}.")
    frases.append("Es sólo una simulación: para que pase de verdad, hay que lograr esos "
                  "cambios en el negocio.")
    return titular, tono, frases


def _pesos(valor):
    """«$12» de cada $100 (con un decimal si es menos de $10)."""
    signo = "−" if valor < 0 else ""
    valor = abs(valor)
    if valor >= 9.95:
        return f"{signo}${round(valor)}"
    return f"{signo}${valor:.1f}".replace(".", ",")


# ---------------------------------------------------------------- gráfico


class ComparacionBarras(QWidget):
    """
    Antes y después, renglón por renglón: una barra gris con la proyección de
    hoy y una de color con el escenario, a la misma escala. Dibujada a mano
    (como la cascada del tablero) para que siga el tema y el zoom.
    """

    # (etiqueta, clave, mas_es_mejor)
    FILAS = [
        ("Ventas", "ventas", True),
        ("Costos", "costos", False),
        ("Gastos de estructura", "gastos", False),
        ("Te queda", "neta", True),
    ]

    def __init__(self):
        super().__init__()
        self.base = None
        self.esc = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.aplicar_zoom()

    def _alto_fila(self):
        return escala.px(46)

    def _alto_leyenda(self):
        return escala.px(24)

    def aplicar_zoom(self):
        self.setFixedHeight(self._alto_leyenda() + self._alto_fila() * len(self.FILAS))
        self.update()

    def set_datos(self, base, esc):
        self.base, self.esc = base, esc
        self.update()

    def paintEvent(self, _evento):
        if self.base is None:
            return
        c = tema.c
        px = escala.px
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fuente = QFont(self.font())
        fuente.setPixelSize(px(13))
        negrita = QFont(fuente)
        negrita.setBold(True)
        chica = QFont(fuente)
        chica.setPixelSize(px(11))

        # Leyenda
        p.setFont(chica)
        x = 0
        for texto, color in (("Proyección de hoy", c["texto_ter"]),
                             ("Con el escenario", c["primario"])):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x, px(6), px(12), px(10)), 2, 2)
            p.setPen(QColor(c["texto_sec"]))
            ancho = QFontMetrics(chica).horizontalAdvance(texto)
            p.drawText(QRectF(x + px(16), 0, ancho + px(4), px(22)),
                       Qt.AlignVCenter | Qt.AlignLeft, texto)
            x += px(16) + ancho + px(18)

        ancho_etiqueta = px(150)
        ancho_valor = px(190)
        x0 = ancho_etiqueta
        ancho_barras = max(self.width() - ancho_etiqueta - ancho_valor - px(12), px(40))
        valores = [v for _e, clave, _m in self.FILAS for v in (self.base[clave], self.esc[clave])]
        minimo = min([0.0] + valores)
        maximo = max([1.0] + valores)
        rango = maximo - minimo

        def xv(valor):
            return x0 + (valor - minimo) / rango * ancho_barras

        cero = xv(0.0)
        alto = self._alto_fila()
        alto_barra = alto * 0.26
        for i, (etiqueta, clave, mas_es_mejor) in enumerate(self.FILAS):
            y = self._alto_leyenda() + i * alto
            b, e = self.base[clave], self.esc[clave]
            dif = e - b
            resaltada = clave == "neta"
            p.setFont(negrita if resaltada else fuente)
            p.setPen(QColor(c["texto"] if resaltada else c["texto_sec"]))
            p.drawText(QRectF(0, y, ancho_etiqueta - px(8), alto),
                       Qt.AlignVCenter | Qt.AlignLeft, etiqueta)
            color_esc = QColor(c["primario"])
            if resaltada:
                color_esc = QColor(c["exito"] if e >= 0 else c["peligro"])
            for j, (valor, color) in enumerate(((b, QColor(c["texto_ter"])), (e, color_esc))):
                izquierda, derecha = sorted((cero, xv(valor)))
                barra = QRectF(izquierda, y + alto * 0.18 + j * (alto_barra + px(3)),
                               max(derecha - izquierda, 2.0), alto_barra)
                p.setPen(Qt.NoPen)
                p.setBrush(color)
                p.drawRoundedRect(barra, px(3), px(3))
            # Valor con el escenario y diferencia
            p.setFont(negrita)
            p.setPen(QColor(c["texto"]))
            p.drawText(QRectF(self.width() - ancho_valor, y, ancho_valor, alto * 0.55),
                       Qt.AlignRight | Qt.AlignBottom, _monto(e))
            if abs(dif) < 0.5:
                texto, color = "igual que hoy", c["texto_ter"]
            else:
                texto = f"{_diferencia(dif)} ({_variacion(b, e)})"
                color = c["exito"] if (dif > 0) == mas_es_mejor else c["peligro"]
            p.setFont(chica)
            p.setPen(QColor(color))
            p.drawText(QRectF(self.width() - ancho_valor, y + alto * 0.55, ancho_valor,
                              alto * 0.45),
                       Qt.AlignRight | Qt.AlignTop, texto)
        # Línea del cero si hay negativos
        if minimo < 0:
            pen = QPen(QColor(c["borde"]))
            pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.drawLine(int(cero), self._alto_leyenda(), int(cero), self.height())
        p.end()


class ResumenEscenario(QWidget):
    """Sub-pestaña «En simple»: qué significa el escenario, en palabras y en un gráfico."""

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)

        self.card_texto = QFrame()
        self.card_texto.setObjectName("TarjetaResumen")
        lt = QVBoxLayout(self.card_texto)
        lt.setContentsMargins(16, 12, 16, 12)
        lt.setSpacing(6)
        # Los ajustes no se repiten acá: ya se leen en la lista de arriba.
        self.lbl_titulo_texto = QLabel("¿Qué significa este escenario?")
        self.lbl_titular = QLabel()
        self.lbl_titular.setWordWrap(True)
        self.lbl_frases = QLabel()
        self.lbl_frases.setWordWrap(True)
        for lbl in (self.lbl_titulo_texto, self.lbl_titular, self.lbl_frases):
            lt.addWidget(lbl)
        lt.addStretch()

        self.card_grafico = QFrame()
        self.card_grafico.setObjectName("TarjetaResumen")
        lg = QVBoxLayout(self.card_grafico)
        lg.setContentsMargins(16, 12, 16, 12)
        lg.setSpacing(6)
        self.lbl_titulo_grafico = QLabel("Antes y después, en el año")
        self.grafico = ComparacionBarras()
        lg.addWidget(self.lbl_titulo_grafico)
        lg.addWidget(self.grafico)
        lg.addStretch()
        # Con zoom alto, el gráfico pasa debajo del texto.
        lay.addWidget(GrillaFluida((self.card_texto, self.card_grafico), (2, 1),
                                   ancho_minimo=370))
        lay.addStretch()
        self._tono = None

    def pintar(self, base, esc):
        titular, self._tono, frases = resumen_en_palabras(base, esc)
        self.lbl_titular.setText(titular)
        self.lbl_frases.setText("<br>".join(frases))
        self.grafico.set_datos(base, esc)
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        px = escala.px
        for card in (self.card_texto, self.card_grafico):
            card.setStyleSheet(
                f"#TarjetaResumen {{ background: {c['superficie']}; border: 1px solid {c['borde']};"
                f" border-radius: 14px; }}")
        for lbl in (self.lbl_titulo_texto, self.lbl_titulo_grafico):
            lbl.setStyleSheet(f"color: {c['texto']}; font-size: {px(15)}px; font-weight: 800;")
        color = c[self._tono] if self._tono else c["texto"]
        self.lbl_titular.setStyleSheet(
            f"color: {color}; font-size: {px(15)}px; font-weight: 700;")
        self.lbl_frases.setStyleSheet(f"color: {c['texto']}; font-size: {px(13)}px;")
        self.grafico.aplicar_zoom()


# ---------------------------------------------------------------- diálogo


class DialogoAjuste(QDialog):
    """Formulario simple para armar un ajuste, con la frase final de vista previa."""

    def __init__(self, controller, empresa, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.empresa = empresa
        self.setWindowTitle("Agregar ajuste")
        self.setMinimumWidth(460)

        lay = QVBoxLayout(self)
        lay.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.combo_que = QComboBox()
        for clave, texto in simulacion.QUE_AJUSTA.items():
            self.combo_que.addItem(texto, clave)
        form.addRow("¿Qué querés cambiar?", self.combo_que)

        self.lbl_item = QLabel("¿De qué?")
        self.combo_item = QComboBox()
        form.addRow(self.lbl_item, self.combo_item)

        self.spin_valor = QDoubleSpinBox()
        self.spin_valor.setDecimals(1)
        self.spin_valor.setRange(-100.0, 1000.0)
        self.spin_valor.setSingleStep(1.0)
        self.spin_valor.setValue(-10.0)
        self.lbl_valor = QLabel("Cambio")
        form.addRow(self.lbl_valor, self.spin_valor)

        self.combo_desde = QComboBox()
        self.combo_hasta = QComboBox()
        for mes, nombre in enumerate(simulacion.MESES_LARGOS):
            self.combo_desde.addItem(nombre.capitalize(), mes)
        self._repoblar_hasta()
        form.addRow("Desde", self.combo_desde)
        form.addRow("Hasta", self.combo_hasta)
        lay.addLayout(form)

        self.lbl_ayuda = QLabel()
        self.lbl_ayuda.setWordWrap(True)
        lay.addWidget(self.lbl_ayuda)

        self.lbl_preview = QLabel()
        self.lbl_preview.setWordWrap(True)
        lay.addWidget(self.lbl_preview)

        botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botones.button(QDialogButtonBox.Ok).setText("Agregar")
        botones.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        lay.addWidget(botones)

        self.combo_que.currentIndexChanged.connect(self._cambio_que)
        self.combo_desde.currentIndexChanged.connect(self._repoblar_hasta)
        for senal in (self.combo_item.currentIndexChanged, self.spin_valor.valueChanged,
                      self.combo_desde.currentIndexChanged, self.combo_hasta.currentIndexChanged):
            senal.connect(self._actualizar_preview)

        c = tema.c
        self.setStyleSheet(estilo_input() + estilo_combo())
        self.lbl_ayuda.setStyleSheet(f"color: {c['texto_sec']}; font-size: 12px;")
        self.lbl_preview.setStyleSheet(
            f"background: {c['primario_suave']}; color: {c['texto']}; border-radius: 9px; "
            f"padding: 10px 12px; font-size: 14px; font-weight: 600;")
        self._cambio_que()

    def _cambio_que(self):
        que = self.combo_que.currentData()
        es_inflacion = que == simulacion.INFLACION
        self.combo_item.blockSignals(True)
        self.combo_item.clear()
        self.combo_item.addItem("Todos", None)
        for texto, ref in self.controller.opciones_de_items(self.empresa, que):
            self.combo_item.addItem(texto, ref)
        self.combo_item.blockSignals(False)
        self.lbl_item.setVisible(not es_inflacion)
        self.combo_item.setVisible(not es_inflacion)

        if es_inflacion:
            self.lbl_valor.setText("Puntos por mes")
            self.spin_valor.setSuffix(" puntos")
            self.spin_valor.setRange(-50.0, 100.0)
            self.lbl_ayuda.setText(
                "Se suman a la inflación mensual proyectada (3 % + 2 puntos = 5 %). "
                "Usá un número negativo para simular menos inflación.")
        else:
            self.lbl_valor.setText("Cambio")
            self.spin_valor.setSuffix(" %")
            self.spin_valor.setRange(-100.0, 1000.0)
            self.lbl_ayuda.setText(
                "Negativo para bajar (−10 % = recorte del 10 %), positivo para subir.")
        self._actualizar_preview()

    def _repoblar_hasta(self):
        """
        «Hasta» sólo ofrece el mes de «Desde» en adelante, así no se puede armar
        un rango al revés. Conserva el mes elegido si sigue siendo válido; si
        no, pasa a diciembre.
        """
        desde = self.combo_desde.currentData() or 0
        anterior = self.combo_hasta.currentData()
        self.combo_hasta.blockSignals(True)
        self.combo_hasta.clear()
        for mes in range(desde, MESES_DEL_ANIO):
            self.combo_hasta.addItem(simulacion.MESES_LARGOS[mes].capitalize(), mes)
        elegido = anterior if anterior is not None and anterior >= desde else MESES_DEL_ANIO - 1
        self.combo_hasta.setCurrentIndex(elegido - desde)
        self.combo_hasta.blockSignals(False)

    def _meses(self):
        return self.combo_desde.currentData(), self.combo_hasta.currentData()

    def _actualizar_preview(self):
        ajuste = self.ajuste()
        nombre = self.combo_item.currentText() if ajuste.item is not None else None
        self.lbl_preview.setText(f"➜  {ajuste.describir(nombre)}")

    def ajuste(self):
        desde, hasta = self._meses()
        return simulacion.Ajuste(
            self.combo_que.currentData(), self.spin_valor.value(),
            desde, hasta, self.combo_item.currentData())


# ---------------------------------------------------------------- tarjetas


class TarjetaResultado(QFrame):
    """Base → escenario de un número clave, con la diferencia en color."""

    def __init__(self, titulo):
        super().__init__()
        self.setObjectName("TarjetaEscenario")
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(3)
        self.lbl_titulo = QLabel(titulo.upper())
        self.lbl_valor = QLabel("—")
        self.lbl_base = QLabel("")
        self.lbl_delta = QLabel("")
        for lbl in (self.lbl_titulo, self.lbl_valor, self.lbl_base, self.lbl_delta):
            lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            lay.addWidget(lbl)
        self._color_delta = "texto_sec"

    def set_datos(self, valor, base, delta, positivo):
        self.lbl_valor.setText(valor)
        self.lbl_base.setText(f"Base: {base}")
        self.lbl_delta.setText(delta)
        if positivo is None:
            self._color_delta = "texto_sec"
        else:
            self._color_delta = "exito" if positivo else "peligro"
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(
            f"#TarjetaEscenario {{ background: {c['superficie']}; border: 1px solid {c['borde']}; "
            f"border-radius: 14px; }}")
        self.lbl_titulo.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(11)}px; font-weight: 700; "
            f"letter-spacing: 0.5px;")
        valor_px = self._tamanio_que_entra(self.lbl_valor.text(), escala.px(22), 800)
        delta_px = self._tamanio_que_entra(self.lbl_delta.text(), escala.px(13), 700)
        self.lbl_valor.setStyleSheet(
            f"color: {c['texto']}; font-size: {valor_px}px; font-weight: 800;")
        self.lbl_base.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(12)}px;")
        self.lbl_delta.setStyleSheet(
            f"color: {c[self._color_delta]}; font-size: {delta_px}px; font-weight: 700;")

    def _tamanio_que_entra(self, texto, tamanio, peso):
        """
        Con zoom alto, un monto de diez cifras no entra en la tarjeta y se cortaba.
        Se achica la letra (hasta un mínimo) para que el número se lea entero.
        """
        disponible = self.width() - 32
        if disponible <= 0 or not texto:
            return tamanio
        fuente = QFont(self.font())
        fuente.setWeight(QFont.Weight(peso))
        while tamanio > 11:
            fuente.setPixelSize(tamanio)
            if QFontMetrics(fuente).horizontalAdvance(texto) <= disponible:
                break
            tamanio -= 1
        return tamanio

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if evento.oldSize().width() != evento.size().width():
            self.aplicar_tema()


# ---------------------------------------------------------------- tab


class TabEscenarios(QWidget):

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(4, 4, 4, 4)
        raiz.setSpacing(8)

        # El título de la página ya está en la barra de arriba; la explicación
        # (antes un párrafo de dos líneas) va en el «?» junto a «Mis escenarios».
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(16)
        cuerpo.addWidget(self._crear_panel_lista())
        cuerpo.addWidget(self._crear_panel_detalle(), stretch=1)
        raiz.addLayout(cuerpo, stretch=1)

        tema.cambiado.connect(self._aplicar_tema)
        escala.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    # ------------------------------------------------------------- atajos

    def atajo_nuevo_ajuste(self):
        """Ctrl+N: agrega un ajuste al escenario elegido (o crea el primero)."""
        if self._escenario_actual() is None:
            self._nuevo()
        else:
            self._agregar_ajuste()

    def atajo_nuevo_escenario(self):
        """Ctrl+Shift+N."""
        self._nuevo()

    # ------------------------------------------------------------- armado

    def _crear_panel_lista(self):
        self.panel_lista = QFrame()
        self.panel_lista.setObjectName("PanelEscenarios")
        lay = QVBoxLayout(self.panel_lista)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        cab = QHBoxLayout()
        cab.setSpacing(6)
        self.lbl_lista = QLabel("Mis escenarios")
        self.ayuda = BotonAyuda(SUBTITULO)
        cab.addWidget(self.lbl_lista)
        cab.addWidget(self.ayuda)
        cab.addStretch()
        lay.addLayout(cab)

        # Los botones van ARRIBA de la lista: en una notebook, abajo quedaban
        # fuera de la pantalla. Nuevo a la vista; el resto en el menú «⋯».
        acciones = QHBoxLayout()
        acciones.setSpacing(6)
        self.btn_nuevo = QPushButton("➕  Nuevo")
        self.btn_nuevo.setToolTip("Nuevo escenario (Ctrl+Shift+N)")
        self.btn_nuevo.clicked.connect(self._nuevo)
        self.btn_mas = QToolButton()
        self.btn_mas.setText("⋯")
        self.btn_mas.setToolTip("Duplicar, renombrar o eliminar el escenario")
        self.btn_mas.setPopupMode(QToolButton.InstantPopup)
        self.menu_mas = QMenu(self.btn_mas)
        self.acc_duplicar = self.menu_mas.addAction("⧉  Duplicar", self._duplicar)
        self.acc_renombrar = self.menu_mas.addAction("✏️  Renombrar", self._renombrar)
        self.menu_mas.addSeparator()
        self.acc_eliminar = self.menu_mas.addAction("🗑  Eliminar", self._eliminar)
        self.btn_mas.setMenu(self.menu_mas)
        acciones.addWidget(self.btn_nuevo, stretch=1)
        acciones.addWidget(self.btn_mas)
        lay.addLayout(acciones)

        self.lista = QListWidget()
        self.lista.setSelectionMode(QAbstractItemView.SingleSelection)
        self.lista.currentRowChanged.connect(self._mostrar_escenario_actual)
        self.lista.itemDoubleClicked.connect(lambda _item: self._renombrar())
        lay.addWidget(self.lista, stretch=1)

        for b in (self.btn_nuevo, self.btn_mas):
            b.setCursor(Qt.PointingHandCursor)
        return self.panel_lista

    def _crear_panel_detalle(self):
        detalle = QWidget()
        lay = QVBoxLayout(detalle)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        self.lbl_vacio = QLabel(SIN_ESCENARIOS)
        self.lbl_vacio.setAlignment(Qt.AlignCenter)
        self.lbl_vacio.setWordWrap(True)
        lay.addWidget(self.lbl_vacio)

        self.contenido = QWidget()
        cont = QVBoxLayout(self.contenido)
        cont.setContentsMargins(0, 0, 0, 0)
        cont.setSpacing(8)

        # --- ajustes ---
        self.panel_ajustes = QFrame()
        self.panel_ajustes.setObjectName("PanelAjustes")
        pa = QVBoxLayout(self.panel_ajustes)
        pa.setContentsMargins(14, 10, 14, 8)
        pa.setSpacing(8)
        cab = QHBoxLayout()
        self.lbl_ajustes = QLabel("Ajustes")
        self.lbl_ajustes.setWordWrap(True)
        self.btn_agregar = QPushButton("➕  Agregar ajuste")
        self.btn_agregar.setCursor(Qt.PointingHandCursor)
        self.btn_agregar.clicked.connect(self._agregar_ajuste)
        cab.addWidget(self.lbl_ajustes, stretch=1)
        cab.addWidget(self.btn_agregar)
        pa.addLayout(cab)
        self.lbl_que_es = QLabel(QUE_ES_UN_AJUSTE)
        self.lbl_que_es.setWordWrap(True)
        pa.addWidget(self.lbl_que_es)
        self.lbl_sin_ajustes = QLabel(SIN_AJUSTES)
        self.lbl_sin_ajustes.setWordWrap(True)
        pa.addWidget(self.lbl_sin_ajustes)
        # Con muchos ajustes, la lista scrollea por dentro (tope de ~3 filas) en
        # vez de empujar los resultados fuera de la pantalla.
        caja = QWidget()
        self.caja_ajustes = QVBoxLayout(caja)
        self.caja_ajustes.setContentsMargins(0, 0, 0, 0)
        self.caja_ajustes.setSpacing(6)
        self.caja_ajustes.addStretch(0)
        self.scroll_ajustes = QScrollArea()
        self.scroll_ajustes.setWidget(caja)
        self.scroll_ajustes.setWidgetResizable(True)
        self.scroll_ajustes.setFrameShape(QScrollArea.NoFrame)
        self.scroll_ajustes.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_ajustes.viewport().setAutoFillBackground(False)
        self.scroll_ajustes.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }")
        pa.addWidget(self.scroll_ajustes)
        cont.addWidget(self.panel_ajustes)

        # --- tarjetas ---
        # En «En simple» las tarjetas se ocultan: el gráfico antes/después ya
        # muestra esos números y así todo entra sin scroll en una notebook.
        self.card_neta = TarjetaResultado("Renta neta anual")
        self.card_margen = TarjetaResultado("Margen neto")
        self.card_ventas = TarjetaResultado("Ventas anuales")
        self.card_gastos = TarjetaResultado("Costos + gastos")
        self.tarjetas = (self.card_neta, self.card_margen, self.card_ventas, self.card_gastos)
        # Con zoom alto, de a dos por fila en vez de achicar la letra.
        self.panel_tarjetas = GrillaFluida(self.tarjetas, (4, 2, 1), ancho_minimo=185)
        cont.addWidget(self.panel_tarjetas)

        # --- comparación anual y mes a mes, como sub-pestañas (antes apiladas:
        # la de mes a mes quedaba fuera de la pantalla) ---
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.lbl_tabla = QLabel()      # (se conserva para el estilo de títulos)
        self.lbl_mensual = QLabel()
        # Primero, el escenario explicado en palabras y en un gráfico.
        self.resumen = ResumenEscenario()
        self.tabs.addTab(self.resumen, "En simple")
        self.tabla = self._tabla_solo_lectura(
            len(FILAS_COMPARACION) + 1,
            ["Base", "Escenario", "Diferencia", "Variación"])
        self.tabla.setVerticalHeaderLabels(
            [f[0] for f in FILAS_COMPARACION] + ["Margen neto"])
        self.tabs.addTab(self.tabla, "Comparación anual")

        self.tabla_mensual = self._tabla_solo_lectura(
            3, [etiqueta_mes(m) for m in range(MESES_DEL_ANIO)])
        self.tabla_mensual.setVerticalHeaderLabels(["Base", "Escenario", "Diferencia"])
        # Los montos no se cortan: si no entran, la tabla scrollea de costado.
        # Anchos como en el resto de las tablas: cada columna mide lo que su
        # número más largo (nunca se corta con «…») y el lugar que sobra se
        # reparte parejo. Antes se estiraban a la fuerza al ancho disponible y,
        # con zoom alto, los montos no entraban y se veían puntos suspensivos.
        self._ajustadores = [hacer_tabla_proporcional(t)
                             for t in (self.tabla, self.tabla_mensual)]
        self.tabs.addTab(self.tabla_mensual, "Renta neta mes a mes")
        # Mismo selector de semestre que las otras tablas: con montos completos
        # los doce meses no entran a lo ancho en una notebook.
        self.selector_periodo = SelectorPeriodo()
        self.tabs.setCornerWidget(self.selector_periodo, Qt.TopRightCorner)
        # En «En simple» no hay meses que elegir: el selector sólo confunde.
        self.tabs.currentChanged.connect(self._al_cambiar_subpestania)
        self._al_cambiar_subpestania()
        periodo.cambiado.connect(self._aplicar_periodo)
        self._aplicar_periodo()
        cont.addWidget(self.tabs)

        lay.addWidget(self.contenido)
        lay.addStretch()
        return detalle

    def _al_cambiar_subpestania(self, *_):
        # En «En simple» no hay meses que elegir (el selector sólo confunde) y
        # las tarjetas repetirían lo que ya dice el gráfico.
        en_simple = self.tabs.currentWidget() is self.resumen
        self.selector_periodo.setVisible(not en_simple)
        self.panel_tarjetas.setVisible(not en_simple)

    def _aplicar_periodo(self):
        for mes in range(MESES_DEL_ANIO):
            self.tabla_mensual.setColumnHidden(mes, not periodo.muestra(mes))
        self._reajustar_anchos()

    def _reajustar_anchos(self):
        for ajustador in getattr(self, "_ajustadores", ()):
            ajustador.programar()

    @staticmethod
    def _tabla_solo_lectura(filas, columnas):
        tabla = QTableWidget(filas, len(columnas))
        tabla.setHorizontalHeaderLabels(columnas)
        tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabla.setSelectionMode(QAbstractItemView.NoSelection)
        tabla.setFocusPolicy(Qt.NoFocus)
        tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabla.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        return tabla

    def _ajustar_alto(self, tabla):
        alto_fila = escala.px(34)
        tabla.verticalHeader().setDefaultSectionSize(alto_fila)
        # Se reserva lugar para la barra de scroll horizontal (tabla mensual).
        barra = tabla.horizontalScrollBar().sizeHint().height()
        alto = tabla.horizontalHeader().height() + alto_fila * tabla.rowCount() + barra + 4
        tabla.setFixedHeight(alto)

    # ------------------------------------------------------------- tema

    def _aplicar_tema(self):
        c = tema.c
        self.ayuda.aplicar_tema()
        self.selector_periodo.aplicar_tema()
        panel = (f"background: {c['superficie']}; border: 1px solid {c['borde']}; "
                 f"border-radius: 14px;")
        self.panel_lista.setStyleSheet(f"#PanelEscenarios {{ {panel} }}")
        self.panel_ajustes.setStyleSheet(f"#PanelAjustes {{ {panel} }}")
        subtitulo = f"color: {c['texto']}; font-size: {escala.px(15)}px; font-weight: 700;"
        for lbl in (self.lbl_lista, self.lbl_ajustes, self.lbl_tabla, self.lbl_mensual):
            lbl.setStyleSheet(subtitulo)
        self.lista.setStyleSheet(f"""
            QListWidget {{ background: {c['superficie_alt']}; border: 1px solid {c['borde']};
                border-radius: 10px; color: {c['texto']}; font-size: {escala.px(14)}px;
                padding: 4px; outline: none; }}
            QListWidget::item {{ padding: 8px 8px; border-radius: 8px; }}
            QListWidget::item:selected {{ background: {c['primario']}; color: {c['sobre_primario']}; }}
            QListWidget::item:hover:!selected {{ background: {c['hover']}; }}
        """)
        self.btn_nuevo.setStyleSheet(estilo_boton_primario(escala.px))
        self.btn_agregar.setStyleSheet(estilo_boton_primario(escala.px))
        # La lista crece con el zoom sólo lo que piden su título y sus botones.
        self.panel_lista.setFixedWidth(max(240, self.panel_lista.minimumSizeHint().width()))
        self.btn_mas.setStyleSheet(
            f"QToolButton {{ background: {c['superficie_alt']}; color: {c['texto']}; "
            f"border: 1px solid {c['borde']}; border-radius: 10px; font-size: {escala.px(16)}px; "
            f"font-weight: 800; padding: 4px 10px; }}"
            f"QToolButton::menu-indicator {{ image: none; width: 0; }}"
            f"QToolButton:focus, QToolButton:hover {{ border-color: {c['primario']}; }}")
        self.lbl_vacio.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(14)}px;")
        self.lbl_sin_ajustes.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(13)}px;")
        self.lbl_que_es.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(12)}px;")
        self.resumen.aplicar_tema()
        for card in self.tarjetas:
            card.aplicar_tema()
        # Fuentes de las tablas a la escala del zoom, y el encabezado vertical
        # (Ventas, Costos… / Base, Escenario…) con poco relleno: el relleno del
        # estilo global no entraba en las filas bajas del 70 % y el texto
        # desaparecía.
        estilo_tablas = estilos_zoom_contenido() + (
            f"QHeaderView::section:vertical {{ padding: 0 {escala.px(10)}px; }}")
        for tabla in (self.tabla, self.tabla_mensual):
            tabla.setStyleSheet(estilo_tablas)
            tabla.horizontalHeader().setMinimumSectionSize(escala.px(46))
            self._ajustar_alto(tabla)
        self._pintar_ajustes()
        self._pintar_resultados()

    # ------------------------------------------------------------- datos

    def refrescar(self, empresa):
        cambio_de_empresa = empresa is not self.empresa
        self.empresa = empresa
        elegido = None if cambio_de_empresa else self._escenario_actual()
        self._repoblar_lista(elegido)

    def _repoblar_lista(self, elegido=None):
        escenarios = self.controller.obtener_escenarios(self.empresa)
        self.lista.blockSignals(True)
        self.lista.clear()
        fila_elegida = 0
        for i, esc in enumerate(escenarios):
            item = QListWidgetItem(esc.nombre)
            item.setData(Qt.UserRole, esc)
            self.lista.addItem(item)
            if esc is elegido:
                fila_elegida = i
        if escenarios:
            self.lista.setCurrentRow(fila_elegida)
        self.lista.blockSignals(False)
        self._mostrar_escenario_actual()

    def _escenario_actual(self):
        item = self.lista.currentItem()
        return item.data(Qt.UserRole) if item is not None else None

    def _mostrar_escenario_actual(self, *_):
        hay = self._escenario_actual() is not None
        self.lbl_vacio.setVisible(not hay)
        self.contenido.setVisible(hay)
        self.btn_mas.setEnabled(hay)
        self._pintar_ajustes()
        self._pintar_resultados()

    def _pintar_ajustes(self):
        while self.caja_ajustes.count() > 1:          # el último es el stretch
            widget = self.caja_ajustes.takeAt(0).widget()
            if widget is not None:
                widget.deleteLater()
        escenario = self._escenario_actual()
        if escenario is None:
            return
        self.lbl_ajustes.setText(f"Ajustes de «{escenario.nombre}»")
        self.lbl_sin_ajustes.setVisible(not escenario.ajustes)
        c = tema.c
        for indice, ajuste in enumerate(escenario.ajustes):
            fila = QFrame()
            fila.setObjectName("FilaAjuste")
            # Alto fijo: si no, con muchos ajustes el scroll de adentro los
            # aplastaba (texto y «Quitar» cortados) en vez de scrollear.
            fila.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            fila.setStyleSheet(
                f"#FilaAjuste {{ background: {c['superficie_alt']}; border-radius: 9px; }}")
            fl = QHBoxLayout(fila)
            fl.setContentsMargins(12, 6, 6, 6)
            texto = QLabel(f"•  {self.controller.explicar_ajuste(self.empresa, ajuste)}")
            texto.setToolTip(self.controller.describir_ajuste(self.empresa, ajuste))
            texto.setWordWrap(True)
            texto.setStyleSheet(
                f"color: {c['texto']}; font-size: {escala.px(14)}px; background: transparent;")
            quitar = QPushButton("Quitar")
            quitar.setToolTip("Quitar este ajuste del escenario")
            quitar.setCursor(Qt.PointingHandCursor)
            quitar.setStyleSheet(
                f"QPushButton {{ border: 1px solid {c['borde']}; border-radius: 8px; "
                f"color: {c['texto_sec']}; background: {c['superficie']}; padding: 4px 10px; "
                f"font-size: {escala.px(12)}px; font-weight: 600; }}"
                f"QPushButton:hover {{ background: {c['peligro_suave']}; color: {c['peligro']}; }}")
            quitar.clicked.connect(lambda _c=False, i=indice: self._quitar_ajuste(i))
            fl.addWidget(texto, stretch=1)
            fl.addWidget(quitar)
            self.caja_ajustes.insertWidget(self.caja_ajustes.count() - 1, fila)
        self._ajustar_alto_ajustes(len(escenario.ajustes))

    def _ajustar_alto_ajustes(self, cantidad):
        """Alto de hasta 3 filas de ajustes, medido de las filas reales (su alto
        depende del zoom y del botón «Quitar»); el resto scrollea por dentro."""
        filas = [self.caja_ajustes.itemAt(i).widget() for i in range(min(cantidad, 3))]
        alto = sum(f.sizeHint().height() for f in filas if f is not None)
        alto += self.caja_ajustes.spacing() * max(0, len(filas) - 1)
        self.scroll_ajustes.setFixedHeight(alto)
        self.scroll_ajustes.setVisible(cantidad > 0)

    def _pintar_resultados(self):
        escenario = self._escenario_actual()
        if escenario is None or self.empresa is None:
            return
        comp = self.controller.comparar_escenario(self.empresa, escenario)
        base, esc = comp["base"], comp["escenario"]
        self.resumen.pintar(base, esc)

        def tarjeta(card, clave, mas_es_mejor=True, base_v=None, esc_v=None):
            b = base[clave] if base_v is None else base_v
            e = esc[clave] if esc_v is None else esc_v
            dif = e - b
            positivo = None if abs(dif) < 0.5 else ((dif > 0) == mas_es_mejor)
            card.set_datos(_monto(e), _monto(b),
                           f"{_diferencia(dif)}  ({_variacion(b, e)})", positivo)

        tarjeta(self.card_neta, "neta")
        tarjeta(self.card_ventas, "ventas")
        tarjeta(self.card_gastos, None, mas_es_mejor=False,
                base_v=base["costos"] + base["gastos"], esc_v=esc["costos"] + esc["gastos"])
        dif_margen = esc["margen_neto"] - base["margen_neto"]
        self.card_margen.set_datos(
            self._pct(esc["margen_neto"]), self._pct(base["margen_neto"]),
            f"{dif_margen:+.1f} puntos".replace(".", ",").replace("-", "−"),
            None if abs(dif_margen) < 0.05 else dif_margen > 0)

        c = tema.c
        for fila, (_etq, clave, es_resultado, mas_es_mejor) in enumerate(FILAS_COMPARACION):
            b, e = base[clave], esc[clave]
            dif = e - b
            color = None
            if abs(dif) >= 0.5:
                color = c["exito"] if (dif > 0) == mas_es_mejor else c["peligro"]
            self._celda(self.tabla, fila, 0, _monto(b), negrita=es_resultado)
            self._celda(self.tabla, fila, 1, _monto(e), negrita=es_resultado)
            self._celda(self.tabla, fila, 2, _diferencia(dif), color=color, negrita=True)
            self._celda(self.tabla, fila, 3, _variacion(b, e), color=color)
        fila = len(FILAS_COMPARACION)
        color = None
        if abs(dif_margen) >= 0.05:
            color = c["exito"] if dif_margen > 0 else c["peligro"]
        self._celda(self.tabla, fila, 0, self._pct(base["margen_neto"]), negrita=True)
        self._celda(self.tabla, fila, 1, self._pct(esc["margen_neto"]), negrita=True)
        self._celda(self.tabla, fila, 2,
                    f"{dif_margen:+.1f} pts".replace(".", ",").replace("-", "−"),
                    color=color, negrita=True)
        self._celda(self.tabla, fila, 3, "")

        for mes in range(MESES_DEL_ANIO):
            b, e = base["neta_mensual"][mes], esc["neta_mensual"][mes]
            dif = e - b
            color = None if abs(dif) < 0.5 else (c["exito"] if dif > 0 else c["peligro"])
            self._celda(self.tabla_mensual, 0, mes, _monto(b))
            self._celda(self.tabla_mensual, 1, mes, _monto(e), negrita=True)
            self._celda(self.tabla_mensual, 2, mes, _diferencia(dif), color=color)
        self._reajustar_anchos()

    @staticmethod
    def _pct(valor):
        return f"{valor:.1f} %".replace(".", ",").replace("-", "−")

    @staticmethod
    def _celda(tabla, fila, col, texto, color=None, negrita=False):
        item = QTableWidgetItem(texto)
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        if color is not None:
            item.setForeground(QBrush(QColor(color)))
        if negrita:
            fuente = item.font()
            fuente.setBold(True)
            item.setFont(fuente)
        tabla.setItem(fila, col, item)

    # ------------------------------------------------------------- acciones

    def _pedir_nombre(self, titulo, sugerido=""):
        nombre, ok = QInputDialog.getText(self, titulo, "Nombre del escenario:", text=sugerido)
        if not ok or not nombre.strip():
            return None
        return nombre.strip()

    def _nuevo(self):
        if self.empresa is None:
            return
        nombre = self._pedir_nombre("Nuevo escenario", "Recorte de gastos")
        if nombre is None:
            return
        nuevo = self.controller.crear_escenario(self.empresa, nombre)
        self._repoblar_lista(nuevo)

    def _duplicar(self):
        actual = self._escenario_actual()
        if actual is None:
            return
        nombre = self._pedir_nombre("Duplicar escenario", f"{actual.nombre} (copia)")
        if nombre is None:
            return
        nuevo = self.controller.crear_escenario(self.empresa, nombre, copiar_de=actual)
        self._repoblar_lista(nuevo)

    def _renombrar(self):
        actual = self._escenario_actual()
        if actual is None:
            return
        nombre = self._pedir_nombre("Renombrar escenario", actual.nombre)
        if nombre and self.controller.renombrar_escenario(actual, nombre):
            self._repoblar_lista(actual)

    def _eliminar(self):
        actual = self._escenario_actual()
        if actual is None:
            return
        resp = QMessageBox.question(
            self, "Eliminar escenario",
            f"¿Eliminar el escenario «{actual.nombre}»?\n\n"
            "Los datos de la empresa no cambian: sólo se borra esta simulación.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if resp == QMessageBox.Yes:
            self.controller.eliminar_escenario(self.empresa, actual)
            self._repoblar_lista()

    def _agregar_ajuste(self):
        actual = self._escenario_actual()
        if actual is None:
            return
        dialogo = DialogoAjuste(self.controller, self.empresa, self)
        if dialogo.exec() != QDialog.Accepted:
            return
        ajuste = dialogo.ajuste()
        self.controller.agregar_ajuste(
            actual, ajuste.que, ajuste.valor, ajuste.desde_mes, ajuste.hasta_mes, ajuste.item)
        self._mostrar_escenario_actual()

    def _quitar_ajuste(self, indice):
        actual = self._escenario_actual()
        if actual is not None and self.controller.quitar_ajuste(actual, indice):
            self._mostrar_escenario_actual()
