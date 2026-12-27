"""
Panel de inflacion mes a mes: trece tarjetas (Dic del año anterior + Ene..Dic).

`SeccionControlesProyeccion` y `SeccionInflacionReal` compartian ~130 lineas
identicas: el armado de las trece tarjetas, `_refrescar_barras()` palabra por
palabra, `_poblar_meses()` casi igual y el mismo QSS de `#PanelControles`.

Lo unico que las diferencia es de donde leen los valores, con que color los
pintan y a que metodo del controlador escriben. Eso es lo que declaran las
subclases; el resto lo pone esta clase.
"""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout,
    QWidget,
)

from helpers.calendario import MESES_DEL_ANIO, anio_anterior_de, etiqueta_mes
from ui.helpers.tema import tema
from ui.helpers.escala import escala
from ui.widgets.grilla_fluida import FilaFluida

#: Alto "sin tope" de Qt (QWIDGETSIZE_MAX), para soltar un alto fijo previo.
SIN_TOPE_DE_ALTO = 16777215

#: Trece casilleros: diciembre del año anterior + los doce meses del año.
CASILLEROS = MESES_DEL_ANIO + 1
#: El casillero 0 es diciembre del año pasado, la semilla con que arranca enero.
CASILLERO_DIC_ANTERIOR = 0


class _BarraMini(QWidget):
    """Barra horizontal chica: visualiza el valor de un mes respecto del maximo."""

    def __init__(self):
        super().__init__()
        self._ratio = 0.0
        self._color = "#6d5df6"
        self._track = "#e8eaf3"
        self.setFixedHeight(6)
        self.setMinimumWidth(20)

    def set_ratio(self, ratio):
        self._ratio = max(0.0, min(1.0, ratio))
        self.update()

    def set_colores(self, color, track):
        self._color, self._track = color, track
        self.update()

    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing, True)
        pintor.setPen(Qt.NoPen)
        ancho, alto = self.width(), self.height()
        radio = alto / 2
        pintor.setBrush(QColor(self._track))
        pintor.drawRoundedRect(QRectF(0, 0, ancho, alto), radio, radio)
        if self._ratio > 0:
            pintor.setBrush(QColor(self._color))
            pintor.drawRoundedRect(
                QRectF(0, 0, max(alto, ancho * self._ratio), alto), radio, radio)
        pintor.end()


class TarjetaMes(QFrame):
    """Tarjeta de un mes: nombre + % editable + mini-barra visual."""

    def __init__(self, on_editar):
        super().__init__()
        self.setObjectName("TarjetaMes")
        # Rol de color del valor dentro de la paleta. En Presupuesto Real se usa
        # "texto_ter" (proyectado, gris) o "peligro" (real cargado, rojo).
        self._rol_color = "primario"
        self._on_editar = on_editar
        self._editado = False   # True solo si el usuario cambio el valor a mano

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 7, 8, 8)
        lay.setSpacing(4)

        self.lbl_mes = QLabel()
        self.lbl_mes.setAlignment(Qt.AlignLeft)

        self.spin = QDoubleSpinBox()
        self.spin.setRange(-100.0, 10000.0)
        self.spin.setDecimals(2)
        self.spin.setSuffix("%")
        self.spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignLeft)
        # valueChanged solo se dispara por interaccion del usuario (set_valor
        # bloquea las señales): asi distinguimos una edicion real de un foco.
        self.spin.valueChanged.connect(self._marcar_editado)
        self.spin.editingFinished.connect(self._al_terminar)

        self.barra = _BarraMini()

        lay.addWidget(self.lbl_mes)
        lay.addWidget(self.spin)
        lay.addWidget(self.barra)

    def set_mes(self, texto):
        self.lbl_mes.setText(texto)

    def set_bloqueado(self, origen):
        """
        Con `origen` (un `datos_externos.Origen`) el valor vino de afuera (INDEC,
        planilla de la consultora): queda de solo lectura, con un candado y la
        fuente en el tooltip. Con None vuelve a ser editable.
        """
        bloqueado = origen is not None
        self.spin.setReadOnly(bloqueado)
        self.spin.setFocusPolicy(Qt.NoFocus if bloqueado else Qt.StrongFocus)
        texto = self.lbl_mes.text().replace(" 🔒", "")
        self.lbl_mes.setText(texto + " 🔒" if bloqueado else texto)
        self.setToolTip(origen.describir() + ". No se puede editar." if bloqueado else "")

    def set_valor(self, valor):
        self.spin.blockSignals(True)
        self.spin.setValue(valor)
        self.spin.blockSignals(False)
        self._editado = False

    def valor(self):
        return self.spin.value()

    def _marcar_editado(self, *_):
        self._editado = True

    def _al_terminar(self):
        # Solo avisa si el usuario cambio el valor (no en cada cambio de foco).
        if self._editado:
            self._editado = False
            self._on_editar(self.spin.value())

    def set_ratio(self, ratio):
        self.barra.set_ratio(ratio)

    def set_rol_color(self, rol):
        """Cambia el color del valor (rol de la paleta) y re-aplica el estilo."""
        if rol == self._rol_color:
            return          # mismo color: no hace falta rehacer el QSS
        self._rol_color = rol
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        color = c.get(self._rol_color, c["primario"])
        # Ancho mínimo para que el valor (p. ej. "136.72%") siempre entre: así la
        # tarjeta no se deforma cuando hay poco espacio (pantalla chica o mucho
        # zoom del sistema). Cuando no entran las 13, la fila scrollea en horizontal.
        self.setMinimumWidth(escala.px(66))
        self.setStyleSheet(f"""
            #TarjetaMes {{ background: {c['superficie_alt']}; border: 1px solid {c['borde']};
                border-radius: 10px; }}
        """)
        self.lbl_mes.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(10)}px; font-weight: 700; "
            f"letter-spacing: 0.5px; background: transparent; border: none;")
        self.spin.setStyleSheet(
            f"QDoubleSpinBox {{ border: none; background: transparent; color: {color}; "
            f"font-size: {escala.px(14)}px; font-weight: 700; padding: 0; }}")
        self.barra.set_colores(color, c["borde"])


def _parte_del_encabezado():
    parte = QWidget()
    fila = QHBoxLayout(parte)
    fila.setContentsMargins(0, 0, 0, 0)
    fila.setSpacing(9)
    return parte, fila


class PanelInflacionMensual(QFrame):
    """
    Base de los paneles de inflacion. Las subclases implementan:

        valores_de(empresa)     -> los 13 numeros a mostrar
        guardar_mes(idx, valor) -> como se persiste la edicion de un casillero

    y opcionalmente `rol_color_de(indice)` y `widgets_del_encabezado()`.
    """

    ICONO = "📈"

    def __init__(self, controller, on_cambio=None):
        super().__init__()
        self.controller = controller
        self.on_cambio = on_cambio
        self.empresa = None
        self.setObjectName("PanelControles")

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(*self.MARGENES)
        self.root.setSpacing(self.ESPACIADO)

        self.root.addWidget(self._crear_encabezado())

        self.lbl_infl = QLabel()
        self.lbl_infl.setWordWrap(True)

        self.tarjetas = [
            TarjetaMes(on_editar=lambda valor, idx=i: self._editar_mes(idx, valor))
            for i in range(CASILLEROS)
        ]
        self._armar_cuerpo()
        self.encabezado.alto_cambiado.connect(self._ajustar_alto_panel)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    MARGENES = (18, 14, 18, 16)
    ESPACIADO = 10

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        # Si cambia el ANCHO (la ventana se redimensiona), la leyenda con word-wrap
        # se reacomoda y el panel necesita otro alto. Se recalcula sólo ante cambio
        # de ancho: los cambios de alto los produce el propio setFixedHeight y no
        # deben re-disparar el cálculo (evita un bucle).
        if evento.oldSize().width() != evento.size().width():
            self._ajustar_alto_panel()

    # ------------------------------- estructura -------------------------------

    def _crear_encabezado(self):
        izquierda, fila = _parte_del_encabezado()
        self.lbl_icono_titulo = QLabel(self.ICONO)
        self.lbl_titulo = QLabel()
        fila.addWidget(self.lbl_icono_titulo)
        fila.addWidget(self.lbl_titulo)
        fila.addStretch()
        partes = [izquierda]
        propios = self.widgets_del_encabezado()
        if propios:
            centro, fila = _parte_del_encabezado()
            for widget in propios:
                fila.addWidget(widget)
            fila.addStretch()
            partes.append(centro)
        # El detalle mes a mes (13 tarjetas) va plegado: en una notebook se comía
        # 160-210 px de alto en cada pantalla. En la línea del título queda un
        # resumen y el botón para desplegarlo.
        derecha, fila = _parte_del_encabezado()
        self.lbl_resumen = QLabel()
        self.btn_meses = QPushButton()
        self.btn_meses.setCheckable(True)
        self.btn_meses.setCursor(Qt.PointingHandCursor)
        self.btn_meses.toggled.connect(self._plegar_desplegar)
        fila.addStretch()
        fila.addWidget(self.lbl_resumen)
        fila.addWidget(self.btn_meses)
        partes.append(derecha)
        self.encabezado = FilaFluida(partes, espacio=9)
        return self.encabezado

    def _plegar_desplegar(self, desplegado):
        self.cuerpo.setVisible(desplegado)
        self.btn_meses.setText("Ocultar meses ▴" if desplegado else "Editar meses ▾")
        self._ajustar_alto_panel()

    def widgets_del_encabezado(self):
        return []

    def contenedor_de_tarjetas(self):
        contenedor = QWidget()
        fila = QHBoxLayout(contenedor)
        fila.setContentsMargins(0, 2, 0, 2)
        fila.setSpacing(6)
        for tarjeta in self.tarjetas:
            fila.addWidget(tarjeta, stretch=1)
        self._fila_tarjetas = contenedor

        # Las 13 tarjetas van dentro de un scroll HORIZONTAL: si no entran (pantalla
        # chica o zoom del sistema alto), en vez de aplastarse aparece una barra y
        # se corren de lado. Con `widgetResizable` el contenido se estira para llenar
        # cuando hay lugar y sólo scrollea cuando el ancho mínimo (las 13 tarjetas
        # con su ancho mínimo) no entra en el viewport.
        scroll = QScrollArea()
        scroll.setWidget(contenedor)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._scroll_tarjetas = scroll
        self._ajustar_alto_tarjetas()
        return scroll

    def _ajustar_alto_tarjetas(self):
        """Fija el alto del scroll al de una tarjeta + la barra horizontal."""
        if not hasattr(self, "_scroll_tarjetas"):
            return
        alto = self.tarjetas[0].sizeHint().height()
        alto += self._scroll_tarjetas.horizontalScrollBar().sizeHint().height() + 4
        self._scroll_tarjetas.setFixedHeight(alto)

    def _armar_cuerpo(self):
        """La leyenda y debajo la fila de tarjetas, en un cuerpo plegable."""
        self.cuerpo = QWidget()
        lay = QVBoxLayout(self.cuerpo)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(self.lbl_infl)
        lay.addWidget(self.contenedor_de_tarjetas())
        self.root.addWidget(self.cuerpo)
        # Recién con el cuerpo dentro del layout se lo puede ocultar.
        self._plegar_desplegar(False)

    # ---------------------------------- tema ----------------------------------

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #PanelControles {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.lbl_icono_titulo.setStyleSheet(f"font-size: {escala.px(17)}px; background: transparent;")
        self.lbl_titulo.setStyleSheet(
            f"font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};")
        self.lbl_resumen.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(12)}px;")
        self.btn_meses.setStyleSheet(f"""
            QPushButton {{ background: {c['superficie_alt']}; color: {c['primario']};
                border: 1px solid {c['borde']}; border-radius: 8px;
                padding: {escala.px(4)}px {escala.px(10)}px; font-weight: 600;
                font-size: {escala.px(12)}px; }}
            QPushButton:hover, QPushButton:focus {{ border-color: {c['primario']}; }}
        """)
        # La leyenda tiene word-wrap: su alto depende de la fuente. Si se cambiara
        # por QSS, el `font()` del widget NO se actualiza y Qt calcularía el alto
        # con la fuente vieja (dejaba el panel enorme con hueco a bajo zoom). Por
        # eso acá la fuente va por `setFont`: así `font()` es la real y el alto
        # (heightForWidth) se calcula bien.
        fuente = QFont(self.lbl_infl.font())
        fuente.setPixelSize(escala.px(12))
        fuente.setWeight(QFont.DemiBold)
        self.lbl_infl.setFont(fuente)
        self.lbl_infl.setStyleSheet(f"color: {c['texto_sec']};")
        for tarjeta in self.tarjetas:
            tarjeta.aplicar_tema()
        # Con el zoom cambia el alto de las tarjetas: reajustar el del scroll.
        self._ajustar_alto_tarjetas()
        self.aplicar_tema_propio()
        self._ajustar_alto_panel()

    def _ajustar_alto_panel(self):
        """
        Fija el alto del panel al que realmente ocupa su contenido.

        Al bajar el zoom, el layout no encoge solo (se queda con el alto de la
        etiqueta a la escala anterior). Con la fuente ya seteada por `setFont`
        (métricas correctas), se fuerza el recálculo del layout y el `sizeHint`
        da el alto justo, que se fija con `setFixedHeight`: el panel queda del
        tamaño de su contenido, sin hueco a bajo zoom ni recorte a alto zoom.
        """
        self.setFixedHeight(SIN_TOPE_DE_ALTO)   # soltar el alto fijo anterior
        # Sólo la leyenda tiene alto dependiente de la fuente (word-wrap); su
        # `updateGeometry` invalida la cadena de sizeHints hasta el panel. No hace
        # falta recorrer los ~40 widgets del panel (era caro en cada paso de zoom).
        self.lbl_infl.updateGeometry()
        self.layout().invalidate()
        self.layout().activate()
        self.setFixedHeight(self.sizeHint().height())

    def aplicar_tema_propio(self):
        """Gancho para los widgets extra de cada subclase."""

    # -------------------------- puntos de extension --------------------------

    def titulo(self):
        raise NotImplementedError

    def leyenda(self):
        raise NotImplementedError

    def valores_de(self, empresa):
        """Los 13 valores (en %) que muestran las tarjetas."""
        raise NotImplementedError

    def guardar_mes(self, indice, valor):
        """Persiste la edicion del casillero `indice` (0 = diciembre anterior)."""
        raise NotImplementedError

    def rol_color_de(self, indice):
        """Color de cada valor. Por defecto, el primario de la paleta."""
        return "primario"

    def origen_de(self, indice):
        """
        `Origen` si el casillero vino de afuera (y por eso no se edita), o None.
        Por defecto ninguno.
        """
        return None

    def al_editar_mes(self):
        """Gancho posterior a una edicion (antes de avisar hacia afuera)."""

    def texto_resumen(self, valores):
        """Lo que se lee en la línea del título con el detalle plegado."""
        meses = valores[1:]
        if not meses:
            return ""
        return (f"Mensual: de {_pct(min(meses))} a {_pct(max(meses))}")

    # --------------------------------- datos ---------------------------------

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return
        self.lbl_titulo.setText(self.titulo())
        self.lbl_infl.setText(self.leyenda())
        self.poblar_meses(empresa)

    def poblar_meses(self, empresa):
        etiquetas = [f"DIC {anio_anterior_de(empresa)}"] + [
            etiqueta_mes(mes) for mes in range(MESES_DEL_ANIO)]
        valores = self.valores_de(empresa)

        for indice, tarjeta in enumerate(self.tarjetas):
            tarjeta.set_mes(etiquetas[indice])
            tarjeta.set_valor(valores[indice])
            tarjeta.set_rol_color(self.rol_color_de(indice))
            tarjeta.set_bloqueado(self.origen_de(indice))
        self._refrescar_barras()

    def _refrescar_barras(self):
        """Cada barra se dibuja proporcional al mes de mayor inflacion."""
        valores = [tarjeta.valor() for tarjeta in self.tarjetas]
        maximo = max([abs(valor) for valor in valores] + [0.0001])
        for tarjeta, valor in zip(self.tarjetas, valores):
            tarjeta.set_ratio(abs(valor) / maximo if maximo else 0.0)
        self.lbl_resumen.setText(self.texto_resumen(valores))

    def _editar_mes(self, indice, valor):
        if self.empresa is None:
            return
        self.guardar_mes(indice, valor)
        self.al_editar_mes()
        self._refrescar_barras()
        self.notificar_cambio()

    def notificar_cambio(self):
        if self.on_cambio:
            self.on_cambio()


def _pct(valor):
    return f"{valor:.2f} %".replace(".", ",")
