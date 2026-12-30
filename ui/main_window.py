from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QStackedWidget, QMainWindow, QButtonGroup,
    QFrame, QPushButton, QInputDialog, QMessageBox,
    QGraphicsDropShadowEffect, QSizePolicy, QScrollArea,
    QAbstractSpinBox, QApplication, QLineEdit, QMenu, QToolButton, QDialog, QFileDialog,
)
from PySide6.QtCore import QEvent, Qt, QSize, QStandardPaths, QUrl
import os
import sys

from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPixmap

from ui.tabs.datos_anio_pasado import TabDatosAnioPasado
from ui.tabs.proyeccion_economica import TabProyeccion
from ui.tabs.presupuesto_real import TabPresupuestoEconomicoReal
from ui.tabs.graficos import TabGraficos
from ui.tabs.tablero import TabTablero
from ui.tabs.inflacion_rubro import TabInflacionRubro
from ui.tabs.historial import TabHistorial
from ui.tabs.escenarios import TabEscenarios
from ui.helpers.avisos import listar_meses, textos_del_plan
from helpers.calendario import anio_anterior_de, anio_pasado
from ui.helpers.tema import tema
from ui.helpers.estilos import (
    estilo_boton_primario, estilo_boton_peligro, estilo_boton_secundario,
    estilos_zoom_contenido,
)
from ui.widgets.switch import Switch
from ui.widgets.sparkline import Sparkline
from ui.widgets.barra_zoom import BarraZoom
from ui.widgets.pila_paginas import PilaPaginas
from ui.widgets.dialogo_bienvenida import DialogoBienvenida
from ui.widgets.aviso_actualizacion import AvisoActualizacion
from ui.widgets.banner_aviso import BannerAviso
from ui.helpers.formato import formatear_monto
from ui.helpers.escala import escala
from ui.helpers.periodo import periodo


# Navegación: (emoji, título, atributo de la página).
# El título de "tab_datos" es dinámico (se ajusta al año pasado). Antes había dos
# páginas con las mismas tablas del año pasado («Carga de Datos» y «Ventas
# {año}»); ahora es una sola.
NAV = [
    # El tablero va primero: es lo que se ve al abrir la empresa (pedido de la
    # contadora: un resumen con ventas, márgenes y punto de equilibrio al entrar).
    ("📊", "Tablero",              "tab_tablero"),
    ("📥", f"Datos {anio_pasado()}", "tab_datos"),
    ("📈", "Proyección Económica", "tab_proyecciones"),
    ("🧪", "Escenarios",           "tab_escenarios"),
    ("🧾", "Presupuesto Real",     "tab_presupuesto_real"),
    ("📉", "Desvíos",              "tab_graficos"),
    ("💸", "Inflación del Rubro",  "tab_inflacion"),
    ("📚", "Historial",            "tab_historial"),
]

# Leyenda de atajos que se muestra debajo de la navegación.
LEYENDA_ATAJOS = ("Ctrl 1–8  páginas   ·   Ctrl Tab  subpestañas\n"
                  "Ctrl + / −  zoom   ·   F1  guía")

#: Logo de la consultora (ui/assets). El isotipo es sólo el dibujo de cuadrados
#: en forma de flecha (isotipo_original.png), con fondo transparente para que se
#: vea sobre la barra oscura.
_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ISOTIPO = os.path.join(_ASSETS, "isotipo.png")
NOMBRE_APLICACION = "Proyección económica Ainstein & Asociados"
NOMBRE_CONSULTORA = "Ainstein & Asociados"
LEMA_CONSULTORA = "Análisis y Consultoría Empresarial"

#: Debajo de este ancho de ventana la barra lateral arranca colapsada (sólo
#: íconos): en una notebook de 1366 px le devuelve ~190 px a las tablas.
ANCHO_PARA_BARRA_COMPLETA = 1440
ANCHO_BARRA = 258
#: Debajo de este ancho, «📅 Planificar 2027» se acorta a «📅 2027».
ANCHO_PARA_BOTON_COMPLETO = 1150
ANCHO_BARRA_COLAPSADA = 72

#: Páginas sin la tira de indicadores (traen sus propios números o no aplican).
PAGINAS_SIN_KPI = ("tab_tablero", "tab_inflacion", "tab_escenarios", "tab_historial")

#: Páginas que en el plan del año siguiente no aplican: todavía no hay datos
#: reales de ese año ni nada cerrado.
PAGINAS_SIN_PLAN = ("tab_presupuesto_real", "tab_graficos", "tab_historial")


class NavButton(QPushButton):
    """Ítem de navegación: emoji + texto + indicador de aviso (⚠️) opcional."""

    def __init__(self, emoji, titulo):
        super().__init__()
        self.emoji = emoji
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(40)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 10, 0)
        lay.setSpacing(11)

        self.lbl_icono = QLabel(emoji)
        self.lbl_icono.setFixedWidth(22)
        self.lbl_texto = QLabel(titulo)
        self.lbl_aviso = QLabel()
        for lbl in (self.lbl_icono, self.lbl_texto, self.lbl_aviso):
            lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.lbl_icono.setStyleSheet("font-size: 16px; background: transparent;")

        lay.addWidget(self.lbl_icono)
        lay.addWidget(self.lbl_texto)
        lay.addStretch()
        lay.addWidget(self.lbl_aviso)

    def set_texto(self, titulo):
        self.lbl_texto.setText(titulo)
        self._titulo = titulo
        self._actualizar_tooltip()

    def set_atajo(self, texto):
        self._atajo = texto
        self._actualizar_tooltip()

    def _actualizar_tooltip(self):
        titulo = getattr(self, "_titulo", self.lbl_texto.text())
        atajo = getattr(self, "_atajo", "")
        texto = f"{titulo}  ({atajo})" if atajo else titulo
        motivo = getattr(self, "_motivo", "")
        self.setToolTip(f"{texto}\n{motivo}" if motivo else texto)

    def set_compacto(self, compacto):
        """Barra colapsada: sólo el ícono, centrado (el título queda en el tooltip)."""
        self.lbl_texto.setVisible(not compacto)
        self.layout().setContentsMargins(0 if compacto else 14, 0, 0 if compacto else 10, 0)
        self.lbl_icono.setAlignment(Qt.AlignCenter)
        self.lbl_icono.setFixedWidth(40 if compacto else 22)

    def set_disponible(self, disponible, motivo=""):
        """Apagado = no se puede abrir; `motivo` lo explica en el tooltip."""
        self._motivo = "" if disponible else motivo
        self.setEnabled(disponible)
        # El emoji no cambia de color: sin esto, con la barra angosta no se nota.
        apagado = None
        if not disponible:
            apagado = QGraphicsOpacityEffect(self.lbl_icono)
            apagado.setOpacity(0.3)
        self.lbl_icono.setGraphicsEffect(apagado)
        self.aplicar_estado()
        self._actualizar_tooltip()

    def set_aviso(self, visible):
        self.lbl_aviso.setText("⚠️" if visible else "")

    def aplicar_estado(self, forzar=False):
        # Reconstruir el QSS de los 8 botones en cada navegación es caro y sólo
        # cambian dos (el que se va y el que llega).
        activo = self.isChecked()
        estado = (activo, self.isEnabled())
        if not forzar and estado == getattr(self, "_estado_pintado", None):
            return
        self._estado_pintado = estado
        c = tema.c
        col = c["side_texto_activo"] if activo else c["side_texto"]
        if not self.isEnabled():
            col = c["side_label"]
        peso = 700 if activo else 500
        self.lbl_texto.setStyleSheet(
            f"color: {col}; font-size: 14px; font-weight: {peso}; background: transparent;"
        )
        self.setStyleSheet(f"""
            NavButton {{
                text-align: left;
                border: none;
                border-radius: 11px;
                background: {c['side_activo'] if activo else 'transparent'};
            }}
            NavButton:hover {{ background: {c['side_activo'] if activo else c['side_hover']}; }}
        """)


class KpiCard(QFrame):
    """Tarjeta KPI: badge + título + valor + variación % / leyenda + sparkline."""

    def __init__(self, titulo, emoji, valor_role, acento_role):
        super().__init__()
        self.titulo = titulo
        self.emoji = emoji
        self.valor_role = valor_role      # color del valor grande
        self.acento_role = acento_role    # color de badge/sparkline
        self.setObjectName("KPICard")

        # La tarjeta puede encogerse: no debe imponer un ancho mínimo grande (si no,
        # en pantallas chicas / con escalado de Windows > 100% la ventana se corta).
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)

        self.badge = QLabel(emoji)
        self.badge.setFixedSize(44, 44)
        self.badge.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.badge, alignment=Qt.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(3)
        self.lbl_titulo = QLabel(titulo.upper())
        self.lbl_titulo.setWordWrap(True)
        self.lbl_valor = QLabel("$0")
        # El valor puede achicarse (no fuerza su ancho de texto como mínimo).
        self.lbl_valor.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.lbl_valor.setMinimumWidth(0)
        self.lbl_delta = QLabel("")
        col.addWidget(self.lbl_titulo)
        col.addWidget(self.lbl_valor)
        col.addWidget(self.lbl_delta)
        lay.addLayout(col, stretch=1)

        self.spark = Sparkline()
        self.spark.setMinimumWidth(0)
        self.spark.setMaximumWidth(120)
        self.spark.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        lay.addWidget(self.spark)

        self.sombra = QGraphicsDropShadowEffect()
        self.sombra.setOffset(0, 4)
        self.setGraphicsEffect(self.sombra)

        self.aplicar_tema()

    def resizeEvent(self, event):
        # Priorizamos el NÚMERO: la sparkline (decorativa) sólo se muestra cuando la
        # tarjeta es lo bastante ancha para que el valor entre completo al lado.
        super().resizeEvent(event)
        self.spark.setVisible(self.width() >= 430)

    @staticmethod
    def _px(medida):
        """Acompaña el zoom hasta un tope: son tres por renglón y tienen que entrar."""
        return round(medida * min(max(escala.factor, 1.0), 1.35))

    def _color_suave(self, role):
        return {"primario": "primario_suave", "exito": "exito_suave",
                "ambar": "ambar_suave"}.get(role, "primario_suave")

    def aplicar_tema(self):
        c = tema.c
        acento = c[self.acento_role]
        px = self._px
        self.setStyleSheet(f"""
            #KPICard {{
                background: {c['superficie']};
                border-radius: 16px;
                border: 1px solid {c['borde']};
            }}
        """)
        self.badge.setStyleSheet(
            f"background: {c[self._color_suave(self.acento_role)]}; border-radius: 13px; font-size: 22px;"
        )
        self.lbl_titulo.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {px(11)}px; font-weight: 700; letter-spacing: 0.5px;"
        )
        self.lbl_valor.setStyleSheet(
            f"font-size: {px(23)}px; font-weight: 800; color: {c[self.valor_role]};"
        )
        self.spark.set_color(acento)
        self.sombra.setBlurRadius(24)
        self.sombra.setColor(QColor(0, 0, 0, c["sombra"]))
        self._pintar_delta()

    def _pintar_delta(self):
        self.lbl_delta.setStyleSheet(
            getattr(self, "_delta_qss", "") + f" font-size: {self._px(12)}px;")

    def set_datos(self, valor_texto, delta_pct, leyenda, spark_vals):
        c = tema.c
        self.lbl_valor.setText(valor_texto)
        if delta_pct is not None:
            flecha = "▲" if delta_pct >= 0 else "▼"
            color = c["exito"] if delta_pct >= 0 else c["peligro"]
            self.lbl_delta.setText(f"{flecha} {delta_pct:+.1f}% vs año anterior".replace(".", ","))
            self._delta_qss = f"color: {color}; font-weight: 600;"
        else:
            self.lbl_delta.setText(leyenda or "")
            self._delta_qss = f"color: {c['texto_sec']};"
        self._pintar_delta()
        self.spark.set_valores(spark_vals)


class TiraKpi(QFrame):
    """
    Los tres indicadores en UNA línea (≈30 px), para las páginas de trabajo.
    Las tarjetas grandes (KpiCard) quedan en Proyección › Resumen.
    """

    def __init__(self):
        super().__init__()
        self.setObjectName("TiraKpi")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 5, 14, 5)
        lay.setSpacing(22)
        # La tira nunca ensancha la ventana: la letra se achica para entrar.
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.lbl_anual = QLabel()
        self.lbl_mensual = QLabel()
        self.lbl_historico = QLabel()
        for lbl in (self.lbl_anual, self.lbl_mensual, self.lbl_historico):
            lbl.setTextFormat(Qt.RichText)
            lay.addWidget(lbl)
        self._datos = None
        self.aplicar_tema()

    def set_datos(self, anual, delta_anual, mensual, historico, anio_historico):
        self._datos = (anual, delta_anual, mensual, historico, anio_historico)
        self._pintar()

    def aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #TiraKpi {{ background: {c['superficie']}; border: 1px solid {c['borde']};
                border-radius: 10px; }}
            QLabel {{ color: {c['texto_sec']}; background: transparent; }}
        """)
        self._pintar()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if evento.oldSize().width() != evento.size().width():
            self._ajustar_letra()

    def _ajustar_letra(self):
        """La letra sigue al zoom, pero sólo hasta donde los tres números entran."""
        etiquetas = (self.lbl_anual, self.lbl_mensual, self.lbl_historico)
        disponible = self.width() - 28 - 22 * 2
        for px in range(max(escala.px(13), 13), 12, -1):
            for lbl in etiquetas:
                lbl.setStyleSheet(f"font-size: {px}px;")
            if sum(lbl.sizeHint().width() for lbl in etiquetas) <= disponible:
                break

    def _pintar(self):
        if self._datos is None:
            return
        c = tema.c
        anual, delta, mensual, historico, anio = self._datos

        def valor(texto, color):
            return f"<b style='color:{color}'>{texto}</b>"

        extra = ""
        if delta is not None:
            col = c["exito"] if delta >= 0 else c["peligro"]
            flecha = "▲" if delta >= 0 else "▼"
            extra = f" <span style='color:{col}'>{flecha} {delta:+.1f} %</span>".replace(".", ",")
        self.lbl_anual.setText(f"🎯 Objetivo anual {valor(anual, c['primario'])}{extra}")
        self.lbl_mensual.setText(f"📆 Mensual {valor(mensual, c['exito'])}")
        self.lbl_historico.setText(f"💰 Facturado {anio} {valor(historico, c['texto'])}")
        self._ajustar_letra()


class MainWindow(QMainWindow):
    def __init__(self, controller, datos_externos=None, actualizaciones=None):
        super().__init__()
        self.controller = controller
        # IPC, dólar blue e inflación del rubro traídos de afuera (puede faltar
        # en los tests: entonces no se muestra el indicador).
        self.datos_externos = datos_externos
        # Versiones nuevas de la app (también puede faltar en los tests).
        self.actualizaciones = actualizaciones
        self._cierre_ofrecido = set()
        # Páginas cuyos datos quedaron viejos y hay que recalcular al mostrarlas.
        self._paginas_desactualizadas = set(range(len(NAV)))
        # Páginas que todavía no reflejan el zoom vigente (se re-estilan al abrirlas).
        self._paginas_zoom_desactualizadas = set(range(len(NAV)))
        self.setWindowTitle(NOMBRE_APLICACION)
        self._barra_colapsada = False
        self._barra_elegida_a_mano = False
        # Tamaño mínimo modesto: la ventana puede achicarse para caber en pantallas
        # chicas o con escalado de Windows alto. El contenido ancho scrollea solo.
        self.setMinimumSize(900, 600)
        self.resize(1360, 880)
        self.crear_ui()
        self.conectar_signals()
        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()
        self.refrescar_ui()
        # Al abrir, qué KPIs se ven depende de la página inicial: antes no se
        # calculaba hasta el primer cambio de página, y en «Datos» aparecían las
        # tarjetas grandes que, al volver a la página, desaparecían.
        self._actualizar_kpis_visibles()
        # Atajos de teclado. El filtro va a nivel de aplicación para que funcionen
        # aunque el foco esté en una tabla. Los de una letra (W/S/A/D/E/R) se
        # desactivan mientras se escribe; los de Ctrl y F1 funcionan siempre.
        QApplication.instance().installEventFilter(self)

    #: Atajos de navegación: la columna izquierda se recorre con W (arriba) y
    #: S (abajo); las subpestañas de la página con A y D.
    _PASOS_NAV = {Qt.Key_W: -1, Qt.Key_S: 1}
    _PASOS_SUBTAB = {Qt.Key_A: -1, Qt.Key_D: 1}
    #: Zoom del contenido: E acerca, R aleja.
    _TECLAS_ZOOM = {Qt.Key_E: "aumentar", Qt.Key_R: "disminuir"}

    #: Atajos con Ctrl (los estándar de Windows). Ctrl+1..8 van aparte.
    _ATAJOS_CTRL = {
        Qt.Key_Tab: "subtab_siguiente",
        Qt.Key_Backtab: "subtab_anterior",
        Qt.Key_PageDown: "subtab_siguiente",
        Qt.Key_PageUp: "subtab_anterior",
        Qt.Key_Plus: "zoom_mas",
        Qt.Key_Equal: "zoom_mas",
        Qt.Key_Minus: "zoom_menos",
        Qt.Key_0: "zoom_reset",
        Qt.Key_B: "barra",
        Qt.Key_N: "nuevo",
    }

    def eventFilter(self, obj, event):
        """
        Filtro a nivel de aplicación: corre para CADA evento de CADA widget
        (decenas de miles al navegar). Por eso descarta primero lo que no es una
        tecla de atajo, antes de mirar el foco o los popups, que son consultas
        bastante más caras.
        """
        if event.type() != QEvent.KeyPress:
            return False
        key = event.key()
        mods = event.modifiers() & ~Qt.KeypadModifier

        if mods & Qt.ControlModifier and not mods & Qt.AltModifier:
            return self._atajo_ctrl(key, bool(mods & Qt.ShiftModifier))
        if key == Qt.Key_F1 and not mods:
            if QApplication.activeModalWidget() is None:
                self._mostrar_guia()
                return True
            return False

        es_atajo = (key in self._PASOS_NAV or key in self._PASOS_SUBTAB
                    or key in self._TECLAS_ZOOM)
        if not es_atajo or mods:
            return False

        # Con un desplegable abierto, las teclas son suyas (elegir una opción).
        if QApplication.activePopupWidget() is not None:
            return False
        if QApplication.activeModalWidget() is not None:
            return False
        # Mientras se escribe en un input, los atajos no deben interferir.
        # No se excluye el QComboBox cerrado a propósito: la tabla de costos tiene
        # un combo de «Modo» abierto en cada fila que suele quedarse con el foco,
        # así que excluirlo dejaría la navegación muerta justo ahí.
        if isinstance(QApplication.focusWidget(), (QLineEdit, QAbstractSpinBox)):
            return False

        if key in self._PASOS_NAV:
            self._mover_pagina(self._PASOS_NAV[key])
        elif key in self._PASOS_SUBTAB:
            self._mover_subtab(self._PASOS_SUBTAB[key])
        else:
            getattr(escala, self._TECLAS_ZOOM[key])()
        return True

    def _atajo_ctrl(self, key, shift):
        """Ctrl+1..8, Ctrl+Tab, Ctrl+RePág/AvPág, Ctrl +/−/0, Ctrl+B, Ctrl+N."""
        if QApplication.activePopupWidget() is not None:
            return False
        if QApplication.activeModalWidget() is not None:
            return False
        if shift and key in (Qt.Key_Left, Qt.Key_Right):
            # Semestre de las tablas: Ene–Jun / Jul–Dic / Año.
            if isinstance(QApplication.focusWidget(), (QLineEdit, QAbstractSpinBox)):
                return False     # en un campo de texto, Ctrl+Shift+flecha selecciona palabras
            periodo.mover(1 if key == Qt.Key_Right else -1)
            return True
        if Qt.Key_1 <= key <= Qt.Key_9 and not shift:
            indice = key - Qt.Key_1
            if indice < self.stack.count():
                self._ir_a_pagina(indice)
                return True
            return False
        accion = self._ATAJOS_CTRL.get(key)
        if accion is None:
            return False
        if accion == "subtab_siguiente":
            self._mover_subtab(1, circular=True)
        elif accion == "subtab_anterior":
            self._mover_subtab(-1, circular=True)
        elif accion == "zoom_mas":
            escala.aumentar()
        elif accion == "zoom_menos":
            escala.disminuir()
        elif accion == "zoom_reset":
            escala.restablecer()
        elif accion == "barra":
            self._toggle_barra()
        elif accion == "nuevo":
            # Sólo en Escenarios: Ctrl+N agrega un ajuste, Ctrl+Shift+N un escenario.
            if self.stack.currentWidget() is not self.tab_escenarios:
                return False
            if shift:
                self.tab_escenarios.atajo_nuevo_escenario()
            else:
                self.tab_escenarios.atajo_nuevo_ajuste()
        return True

    def _subtabs_actuales(self):
        """QTabWidget de subpestañas de la página actual, o None si no tiene."""
        pagina = self.stack.currentWidget()
        for attr in ("tabs", "tabs_tablas"):
            sub = getattr(pagina, attr, None)
            if sub is not None:
                return sub
        return None

    def _mover_pagina(self, delta):
        """Sube o baja un ítem en la columna de navegación, sin dar la vuelta."""
        destino = self.stack.currentIndex() + delta
        while (0 <= destino < self.stack.count()
               and not self.nav_buttons[destino].isEnabled()):
            destino += delta        # saltea las que no están disponibles
        if 0 <= destino < self.stack.count():
            self._ir_a_pagina(destino)

    def _mover_subtab(self, delta, circular=False):
        sub = self._subtabs_actuales()
        if sub is None or sub.count() == 0:
            return
        nuevo = sub.currentIndex() + delta
        if circular:
            nuevo %= sub.count()
        if 0 <= nuevo < sub.count():
            sub.setCurrentIndex(nuevo)

    # ------------------------------------------------------------------ UI

    def crear_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._crear_sidebar())
        root.addWidget(self._crear_contenido(), stretch=1)
        # Estado inicial de la primera página (título e indicadores): antes sólo se
        # fijaba al navegar y al abrir se veían la tira y las tarjetas a la vez.
        self.lbl_pagina.setText(self.nav_buttons[0].lbl_texto.text())
        self._actualizar_kpis_visibles()

    # ---- sidebar ----

    def _crear_sidebar(self):
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(ANCHO_BARRA)

        lay = QVBoxLayout(self.sidebar)
        lay.setContentsMargins(16, 22, 16, 16)
        lay.setSpacing(4)

        # Marca: isotipo arriba (con el botón de colapsar) y, debajo, el nombre de
        # la consultora y su lema, como en el logo. A lo ancho no entran los tres
        # en una línea sin achicar demasiado la letra.
        marca_row = QHBoxLayout()
        marca_row.setSpacing(11)
        self.lbl_logo = QLabel()
        logo = QPixmap(ISOTIPO)
        if logo.isNull():
            # Sin el archivo (p. ej. un ejecutable armado sin ui/assets), el emoji.
            self.lbl_logo.setText("📊")
            self.lbl_logo.setFixedSize(38, 38)
            self.lbl_logo.setAlignment(Qt.AlignCenter)
        else:
            dpr = self.devicePixelRatioF() or 1.0
            alto = 40
            escalado = logo.scaledToHeight(int(alto * dpr), Qt.SmoothTransformation)
            escalado.setDevicePixelRatio(dpr)
            self.lbl_logo.setPixmap(escalado)
            self.lbl_logo.setFixedSize(int(escalado.width() / dpr), alto)
            self.setWindowIcon(QIcon(ISOTIPO))
        self.lbl_logo.setToolTip(NOMBRE_CONSULTORA)
        marca_row.addWidget(self.lbl_logo, alignment=Qt.AlignVCenter)
        marca_row.addStretch()
        # Colapsar / expandir la barra (también Ctrl+B).
        self.btn_colapsar = QPushButton("«")
        self.btn_colapsar.setFixedSize(28, 28)
        self.btn_colapsar.setCursor(Qt.PointingHandCursor)
        self.btn_colapsar.setFocusPolicy(Qt.NoFocus)
        self.btn_colapsar.setToolTip("Achicar la barra lateral (Ctrl+B)")
        self.btn_colapsar.clicked.connect(self._toggle_barra)
        marca_row.addWidget(self.btn_colapsar)
        lay.addLayout(marca_row)
        lay.addSpacing(6)

        self.lbl_marca = QLabel(NOMBRE_CONSULTORA)
        self.lbl_biz = QLabel(LEMA_CONSULTORA)
        lay.addWidget(self.lbl_marca)
        lay.addWidget(self.lbl_biz)
        self.fila_marca = marca_row
        lay.addSpacing(14)

        # Selector de empresa (arriba de las tabs)
        self.lbl_empresa_activa = QLabel("EMPRESA ACTIVA")
        lay.addWidget(self.lbl_empresa_activa)
        lay.addSpacing(2)

        fila_sel = QHBoxLayout()
        fila_sel.setSpacing(6)
        self.selector_empresa = self.crear_selector_empresa()
        self.selector_empresa.setMinimumHeight(46)
        self.boton_renombrar_empresa = QPushButton("✏️")
        self.boton_renombrar_empresa.setToolTip("Renombrar empresa")
        self.boton_renombrar_empresa.setCursor(Qt.PointingHandCursor)
        self.boton_renombrar_empresa.setFixedSize(46, 46)
        fila_sel.addWidget(self.selector_empresa, stretch=1)
        fila_sel.addWidget(self.boton_renombrar_empresa)
        lay.addLayout(fila_sel)
        lay.addSpacing(12)

        # Navegación
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for i, (icon_name, titulo, _attr) in enumerate(NAV):
            btn = NavButton(icon_name, titulo)
            btn.set_atajo(f"Ctrl+{i + 1}")
            btn.clicked.connect(lambda _checked, idx=i: self._ir_a_pagina(idx))
            self.nav_group.addButton(btn, i)
            self.nav_buttons.append(btn)
            lay.addWidget(btn)

        # Los atajos ya no son una tecla por pestaña, así que en vez de un keycap
        # en cada ítem va una sola leyenda para toda la navegación.
        lay.addSpacing(8)
        self.lbl_leyenda_atajos = QLabel(LEYENDA_ATAJOS)
        self.lbl_leyenda_atajos.setAlignment(Qt.AlignCenter)
        self.lbl_leyenda_atajos.setWordWrap(True)
        lay.addWidget(self.lbl_leyenda_atajos)

        lay.addStretch()

        # La tarjeta «Potenciá tus resultados» ocupaba ~70 px; la guía rápida
        # queda en este botón chico y en F1.
        self.btn_guia = QPushButton("❔  Guía rápida (F1)")
        self.btn_guia.setCursor(Qt.PointingHandCursor)
        self.btn_guia.setFocusPolicy(Qt.NoFocus)
        self.btn_guia.clicked.connect(self._mostrar_guia)
        lay.addWidget(self.btn_guia)
        lay.addSpacing(8)

        # Toggle de tema
        fila_tema = QHBoxLayout()
        fila_tema.setContentsMargins(6, 0, 4, 0)
        self.lbl_tema = QLabel("Tema")
        self.lbl_tema_icono = QLabel()
        self.switch_tema = Switch()
        self.switch_tema.setChecked(tema.es_oscuro())
        self.switch_tema.toggled.connect(self._toggle_tema)
        fila_tema.addWidget(self.lbl_tema)
        fila_tema.addStretch()
        fila_tema.addWidget(self.lbl_tema_icono)
        fila_tema.addWidget(self.switch_tema)
        lay.addLayout(fila_tema)
        lay.addSpacing(8)

        self.lbl_version = QLabel(self._texto_version())
        self.lbl_version.setWordWrap(True)
        lay.addWidget(self.lbl_version)

        return self.sidebar

    def _texto_version(self):
        version = self.actualizaciones.version if self.actualizaciones is not None else ""
        return (f"Versión {version} · " if version else "") + "Datos guardados localmente"

    # ---- contenido ----

    def _crear_contenido(self):
        contenido = QWidget()
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(18, 10, 18, 10)
        lay.setSpacing(8)

        lay.addLayout(self._crear_topbar())
        if self.actualizaciones is not None:
            lay.addWidget(AvisoActualizacion(self.actualizaciones))
        # Mientras se trabaja en el plan del año siguiente, lo dice siempre.
        self.banner_plan = BannerAviso(ajustar=True)
        lay.addWidget(self.banner_plan)

        # Indicadores: una tira de una línea en las páginas de trabajo, y las
        # tarjetas grandes sólo en Proyección › Resumen (ver _actualizar_kpis_visibles).
        self.tira_kpi = TiraKpi()
        lay.addWidget(self.tira_kpi)

        self.kpi_container = QWidget()
        kpi_lay = QHBoxLayout(self.kpi_container)
        kpi_lay.setContentsMargins(0, 0, 0, 0)
        kpi_lay.setSpacing(18)
        self._crear_kpis(kpi_lay)
        lay.addWidget(self.kpi_container)

        self.stack = PilaPaginas()
        # El ancho mínimo de una página ancha (Proyección) NO debe forzar a crecer a
        # toda la ventana: las tablas anchas ya scrollean solas. Ignorar el ancho de
        # la pila evita que abrir una pestaña estire y corte la ventana.
        _pol = self.stack.sizePolicy()
        _pol.setHorizontalPolicy(QSizePolicy.Ignored)
        self.stack.setSizePolicy(_pol)

        self.tab_tablero = TabTablero(self.controller)
        self.tab_datos = TabDatosAnioPasado(self.controller)
        self.tab_proyecciones = TabProyeccion(self.controller)
        self.tab_escenarios = TabEscenarios(self.controller)
        self.tab_presupuesto_real = TabPresupuestoEconomicoReal(self.controller)
        self.tab_graficos = TabGraficos(self.controller)
        self.tab_inflacion = TabInflacionRubro(self.controller)
        self.tab_historial = TabHistorial(self.controller)

        for _icon, _titulo, attr in NAV:
            self.stack.addWidget(getattr(self, attr))
        self.tab_proyecciones.tabs.currentChanged.connect(self._actualizar_kpis_visibles)

        # La pila va dentro de un scroll VERTICAL sólo como red de seguridad para
        # ventanas muy bajas: a 1366x768 ninguna página lo necesita, porque las
        # tablas toman el alto que queda y scrollean por dentro. Para que eso
        # funcione, la pila mide SÓLO la página visible (ver PilaPaginas): un
        # QStackedWidget toma el alto de la página más alta y hacía scrollear a todas.
        self.scroll_paginas = QScrollArea()
        self.scroll_paginas.setWidgetResizable(True)
        self.scroll_paginas.setFrameShape(QScrollArea.NoFrame)
        self.scroll_paginas.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_paginas.setWidget(self.stack)
        # En Windows el viewport del scroll se pinta con el color Base de la paleta
        # (blanco) y taparía el fondo del tema: lo forzamos transparente.
        self.scroll_paginas.viewport().setAutoFillBackground(False)
        self.stack.setAutoFillBackground(False)
        self.scroll_paginas.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        lay.addWidget(self.scroll_paginas, stretch=1)


        self.nav_buttons[0].setChecked(True)
        return contenido

    def _crear_topbar(self):
        """
        Barra superior de una línea: nombre de la página, zoom y el menú de la
        empresa. Reemplaza al «¡Bienvenido de vuelta!» con tres botones grandes
        (70 px de alto). «Eliminar empresa» ya no está siempre a la vista.
        """
        barra = QHBoxLayout()
        barra.setSpacing(10)

        self.lbl_pagina = QLabel()
        self.lbl_pagina.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        barra.addWidget(self.lbl_pagina, stretch=1)

        # Estado de los datos de afuera (IPC, dólar): fecha del último dato y,
        # con un clic, vuelve a consultar.
        self.btn_datos_externos = QToolButton()
        self.btn_datos_externos.setCursor(Qt.PointingHandCursor)
        self.btn_datos_externos.setAutoRaise(True)
        self.btn_datos_externos.clicked.connect(self._actualizar_datos_externos)
        self.btn_datos_externos.setVisible(self.datos_externos is not None)
        if self.datos_externos is not None:
            self.datos_externos.actualizado.connect(self._pintar_estado_datos_externos)
            self._pintar_estado_datos_externos()
        barra.addWidget(self.btn_datos_externos)

        self.barra_zoom = BarraZoom()
        barra.addWidget(self.barra_zoom)

        # Pasa del año en curso al plan del siguiente, y vuelve.
        self.boton_plan = QToolButton()
        self.boton_plan.setCursor(Qt.PointingHandCursor)
        self.boton_plan.clicked.connect(self.alternar_plan_ui)
        self.boton_plan.hide()
        barra.addWidget(self.boton_plan)

        self.boton_empresa = QToolButton()
        self.boton_empresa.setPopupMode(QToolButton.InstantPopup)
        self.boton_empresa.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.boton_empresa.setCursor(Qt.PointingHandCursor)
        self.boton_empresa.setToolTip("Cambiar, crear, renombrar, exportar a Excel o cerrar el año de la empresa")
        self.menu_empresa = QMenu(self.boton_empresa)
        self.boton_empresa.setMenu(self.menu_empresa)
        self.menu_empresa.aboutToShow.connect(self._armar_menu_empresa)
        barra.addWidget(self.boton_empresa)
        return barra

    def _pintar_estado_datos_externos(self):
        self.btn_datos_externos.setText(self.datos_externos.texto_estado())
        self.btn_datos_externos.setToolTip(self.datos_externos.detalle_estado())

    def _actualizar_datos_externos(self):
        if self.datos_externos is not None:
            self.datos_externos.actualizar()

    def _armar_menu_empresa(self):
        """El menú se arma al abrirlo: así siempre lista las empresas actuales."""
        menu = self.menu_empresa
        menu.clear()
        actual = self.selector_empresa.currentIndex()
        sub = menu.addMenu("🏢  Cambiar de empresa")
        for i in range(self.selector_empresa.count()):
            accion = sub.addAction(self.selector_empresa.itemText(i))
            accion.setCheckable(True)
            accion.setChecked(i == actual)
            accion.triggered.connect(
                lambda _c=False, idx=i: self.selector_empresa.setCurrentIndex(idx))
        menu.addAction("➕  Nueva empresa…", self.crear_empresa_ui)
        menu.addAction("📘  Agregar el ejemplo (acrílicos)", self.crear_empresa_de_ejemplo_ui)
        menu.addAction("✏️  Renombrar…", self.renombrar_empresa_ui)
        menu.addSeparator()
        menu.addAction("📤  Exportar a Excel…", self.exportar_a_excel_ui)
        empresa = self.selector_empresa.currentData()
        anio = f" {empresa.anio_base}" if empresa is not None else ""
        if empresa is not None:
            menu.addAction(self._texto_boton_plan(empresa), self.alternar_plan_ui)
            if self.controller.plan_abierto(empresa) is not None:
                menu.addAction(f"🧹  Empezar de nuevo el Plan {empresa.anio_base + 1}…",
                               self.reiniciar_plan_ui)
        menu.addAction(f"🔄  Cerrar año{anio}…", self.cerrar_anio_ui)
        menu.addSeparator()
        menu.addAction("🗑  Eliminar empresa…", self.eliminar_empresa_ui)
        if self.actualizaciones is not None:
            menu.addSeparator()
            menu.addAction("⬇️  Buscar actualizaciones", self.actualizaciones.buscar)

    def _crear_kpis(self, fila):
        self.card_anual = KpiCard("Objetivo de Venta Anual", "🎯", "primario", "primario")
        self.card_mensual = KpiCard("Objetivo de Venta Mensual", "📆", "exito", "exito")
        self.card_historico = KpiCard("Histórico Año Anterior", "💰", "texto", "ambar")
        self.label_venta_anual = self.card_anual.lbl_valor
        self.label_venta_mensual = self.card_mensual.lbl_valor
        self.label_total_anio_pasado = self.card_historico.lbl_valor
        fila.addWidget(self.card_anual)
        fila.addWidget(self.card_mensual)
        fila.addWidget(self.card_historico)

    # -------------------------------------------------------------- tema

    def _aplicar_tema(self):
        c = tema.c
        self.sidebar.setStyleSheet(f"""
            #Sidebar {{ background: {c['side_bg']}; border-right: 1px solid {c['side_borde']}; }}
        """)
        if self.lbl_logo.pixmap().isNull():
            self.lbl_logo.setStyleSheet(
                f"background: {c['side_activo']}; border-radius: 10px; font-size: 20px;")
        else:
            self.lbl_logo.setStyleSheet("background: transparent;")
        self.lbl_marca.setStyleSheet(f"color: {c['side_marca']}; font-size: 18px; font-weight: 800; background: transparent;")
        self.lbl_biz.setStyleSheet(f"color: {c['side_acento']}; font-size: 11px; font-weight: 600; background: transparent;")
        self.lbl_empresa_activa.setStyleSheet(
            f"color: {c['side_label']}; font-size: 10px; font-weight: 700; letter-spacing: 1.4px; background: transparent;"
        )
        self.selector_empresa.setStyleSheet(self._estilo_selector_sidebar())
        self.boton_renombrar_empresa.setStyleSheet(f"""
            QPushButton {{ background: {c['side_bg_alt']}; border: 1px solid {c['side_borde']};
                border-radius: 11px; font-size: 15px; padding: 0; }}
            QPushButton:hover {{ background: {c['side_hover']}; border-color: {c['side_activo']}; }}
        """)

        for btn in self.nav_buttons:
            btn.aplicar_estado(forzar=True)   # cambió el tema: repintar sí o sí

        self.btn_guia.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {c['side_texto']}; border: 1px solid {c['side_borde']};
                border-radius: 10px; padding: 7px 10px; font-size: 12px; font-weight: 600; }}
            QPushButton:hover {{ background: {c['side_hover']}; }}
        """)
        self.btn_colapsar.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {c['side_texto']}; border: 1px solid {c['side_borde']};
                border-radius: 8px; font-size: 14px; font-weight: 800; padding: 0; }}
            QPushButton:hover {{ background: {c['side_hover']}; }}
        """)
        self.lbl_tema.setStyleSheet(f"color: {c['side_label']}; font-size: 13px; font-weight: 600; background: transparent;")
        self.lbl_tema_icono.setText("🌙" if tema.es_oscuro() else "☀️")
        self.lbl_tema_icono.setStyleSheet("font-size: 15px; background: transparent;")
        self.switch_tema.set_colores(c["side_activo"], "#3a3663")
        self.lbl_version.setStyleSheet(f"color: {c['side_label']}; font-size: 10px; background: transparent;")
        self.lbl_leyenda_atajos.setStyleSheet(
            f"color: {c['side_label']}; font-size: 10px; font-weight: 600; "
            f"letter-spacing: 0.3px; background: transparent;")

        # Topbar
        self.lbl_pagina.setStyleSheet(f"color: {c['texto']}; font-size: 19px; font-weight: 800;")
        estilo_boton = f"""
            QToolButton {{ background: {c['superficie']}; color: {c['texto']};
                border: 1px solid {c['borde']}; border-radius: 10px;
                padding: 5px 12px; font-size: 13px; font-weight: 700; }}
            QToolButton:hover {{ border-color: {c['primario']}; }}
            QToolButton::menu-indicator {{ image: none; width: 0; }}
        """
        self.boton_empresa.setStyleSheet(estilo_boton)
        self.boton_plan.setStyleSheet(estilo_boton)
        self.btn_datos_externos.setStyleSheet(f"""
            QToolButton {{ background: transparent; color: {c['texto_sec']}; border: none;
                padding: 4px 8px; font-size: 12px; font-weight: 600; }}
            QToolButton:hover {{ color: {c['primario']}; }}
        """)
        self.tira_kpi.aplicar_tema()

        for card in (self.card_anual, self.card_mensual, self.card_historico):
            card.aplicar_tema()

    def _estilo_selector_sidebar(self):
        c = tema.c
        return f"""
            QComboBox {{
                background: {c['side_bg_alt']};
                border: 1px solid {c['side_borde']};
                border-radius: 11px;
                padding: 8px 12px;
                color: {c['side_texto_activo']};
                font-size: 13px;
                font-weight: 700;
            }}
            QComboBox:hover {{ border-color: {c['side_activo']}; }}
            QComboBox::drop-down {{ border: none; width: 24px; }}
            QComboBox QAbstractItemView {{
                background: {c['side_bg_alt']};
                color: {c['side_texto_activo']};
                border: 1px solid {c['side_borde']};
                selection-background-color: {c['side_activo']};
                selection-color: #ffffff;
                outline: none;
                padding: 2px;
            }}
            QComboBox QAbstractItemView::item {{
                background: {c['side_bg_alt']};
                color: {c['side_texto_activo']};
                min-height: 24px;
                padding: 3px 6px;
            }}
            QComboBox QAbstractItemView::item:selected,
            QComboBox QAbstractItemView::item:hover {{
                background: {c['side_activo']};
                color: #ffffff;
            }}
        """

    def _toggle_tema(self, checked):
        tema.set_modo("oscuro" if checked else "claro")

    def _mostrar_guia(self):
        QMessageBox.information(
            self, "Guía rápida",
            "1) Elegí o creá una empresa en el menú de arriba a la derecha.\n"
            f"2) En «Datos {anio_anterior_de(self.empresa_activa())}» completá «Metas y supuestos» (ganancia deseada, markup, "
            "dólar) y las ventas, costos y gastos del año pasado.\n"
            "3) Mirá la proyección y compará contra los datos reales en «Presupuesto Real».\n"
            "4) En «Tablero» mirá ventas, márgenes, ganancia y punto de equilibrio, "
            "filtrando por meses.\n"
            "5) En «Escenarios» probá cambios (ej. gastos −10 % desde abril) sin tocar los datos.\n"
            "6) ¿Ya querés pensar el año que viene? «Planificar» (arriba, o en el menú de la "
            "empresa) arma el plan sin cerrar el año en curso.\n"
            "7) Para llevarte los datos, «Exportar a Excel» en el menú de la empresa.\n\n"
            "Teclado:\n"
            "  Ctrl+1 … Ctrl+8   ir a cada página\n"
            "  Ctrl+Tab / Ctrl+Shift+Tab   siguiente / anterior subpestaña\n"
            "  Ctrl+Shift+← / →   ver Ene–Jun, Jul–Dic o el año completo en las tablas\n"
            "  Flechas, Enter (baja una fila) y Tab (columna siguiente) en las tablas\n"
            "  F2 o escribir directo para editar; Esc cancela\n"
            "  Shift + flechas (o arrastrar el mouse) elige un rango de celdas\n"
            "  Ctrl+C / Ctrl+X / Ctrl+V copian, cortan y pegan, también desde y hacia Excel\n"
            "  Supr deja en 0 las celdas elegidas\n"
            "  Clic derecho (o tecla Menú / Shift+F10) sobre una fila: cortar, copiar, pegar o eliminarla\n"
            "  Ctrl+N   nuevo ajuste en Escenarios (Ctrl+Shift+N: nuevo escenario)\n"
            "  Ctrl + / Ctrl − / Ctrl 0   zoom\n"
            "  Ctrl+B   achicar o mostrar la barra lateral\n"
            "  También siguen andando W/S (páginas), A/D (subpestañas) y E/R (zoom).\n\n"
            "Tip: podés cambiar entre modo claro y oscuro con el interruptor de abajo."
        )

    # ------------------------------------------------------------- señales

    def conectar_signals(self):
        self.selector_empresa.currentIndexChanged.connect(self.refrescar_ui)
        self.boton_renombrar_empresa.clicked.connect(self.renombrar_empresa_ui)

        self.controller.empresa_lista_cambiada.connect(self.refrescar_ui)
        self.controller.estructura_empresa_cambiada.connect(self.refrescar_ui)
        self.controller.valor_unidades_cambiado.connect(self.actualizar_kpi_actual)
        self.controller.valor_unidades_cambiado.connect(self._on_valores_cambiados)
        escala.cambiado.connect(self._on_zoom_cambiado)

    # ------------------------------------------------------------ navegación

    def _ir_a_pagina(self, idx):
        if not self.nav_buttons[idx].isEnabled():
            return
        self.stack.setCurrentIndex(idx)
        if not self.nav_buttons[idx].isChecked():
            self.nav_buttons[idx].setChecked(True)
        for btn in self.nav_buttons:
            btn.aplicar_estado()

        self.lbl_pagina.setText(self.nav_buttons[idx].lbl_texto.text())
        self._actualizar_kpis_visibles()

        self._refrescar_pagina(idx)
        self._reestilar_zoom_si_hace_falta(idx)
        self._actualizar_badges_datos_reales()

    def _actualizar_kpis_visibles(self, *_):
        """
        Tarjetas grandes sólo en Proyección › Resumen; en el resto de las páginas
        de trabajo, la tira de una línea; en Inflación, Escenarios e Historial,
        nada (no aplican o traen sus propios números).
        """
        attr = NAV[self.stack.currentIndex()][2]
        en_resumen = (attr == "tab_proyecciones"
                      and self.tab_proyecciones.tabs.currentWidget()
                      is self.tab_proyecciones.seccion_resumen)
        self.kpi_container.setVisible(en_resumen)
        self.tira_kpi.setVisible(not en_resumen and attr not in PAGINAS_SIN_KPI)

    # ------------------------------------------------------- barra lateral

    def _toggle_barra(self):
        self._barra_elegida_a_mano = True
        self._colapsar_barra(not self._barra_colapsada)

    def _colapsar_barra(self, colapsada):
        self._barra_colapsada = colapsada
        self.sidebar.setFixedWidth(ANCHO_BARRA_COLAPSADA if colapsada else ANCHO_BARRA)
        for widget in (self.lbl_marca, self.lbl_biz, self.lbl_empresa_activa,
                       self.selector_empresa, self.boton_renombrar_empresa,
                       self.lbl_leyenda_atajos, self.lbl_tema, self.lbl_tema_icono,
                       self.lbl_version, self.lbl_logo):
            widget.setVisible(not colapsada)
        self.btn_guia.setText("❔" if colapsada else "❔  Guía rápida (F1)")
        self.btn_colapsar.setText("»" if colapsada else "«")
        self.btn_colapsar.setToolTip(
            ("Mostrar" if colapsada else "Achicar") + " la barra lateral (Ctrl+B)")
        margen = 10 if colapsada else 16
        self.sidebar.layout().setContentsMargins(margen, 22, margen, 16)
        for btn in self.nav_buttons:
            btn.set_compacto(colapsada)

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._pintar_texto_boton_plan()
        # En pantallas angostas la barra arranca colapsada, salvo que el usuario
        # la haya abierto o cerrado a mano (Ctrl+B o el botón «/»).
        if not self._barra_elegida_a_mano:
            colapsar = self.width() < ANCHO_PARA_BARRA_COMPLETA
            if colapsar != self._barra_colapsada:
                self._colapsar_barra(colapsar)

    # -------------------------------- zoom perezoso --------------------------------
    # Aplicar el zoom re-estila el subárbol de la página (fuentes de tablas y
    # pestañas + alto de fila). Hacerlo sobre las 8 páginas a la vez costaba
    # segundos (re-polish de todo el árbol). Se re-estila sólo la página visible;
    # las demás quedan marcadas y se re-estilan al abrirlas.

    def _on_zoom_cambiado(self):
        self._paginas_zoom_desactualizadas = set(range(len(NAV)))
        self._reestilar_zoom_si_hace_falta(self.stack.currentIndex())
        self.tira_kpi.aplicar_tema()
        self.banner_plan._aplicar_tema()
        for card in (self.card_anual, self.card_mensual, self.card_historico):
            card.aplicar_tema()

    def _reestilar_zoom_si_hace_falta(self, idx):
        if idx not in self._paginas_zoom_desactualizadas:
            return
        pagina = getattr(self, NAV[idx][2])
        overlay = estilos_zoom_contenido()
        # El overlay (fuentes de tabla + pestañas) NO se aplica a toda la página:
        # re-pulir las sub-pestañas ocultas costaba ~190 ms por paso. Cada sección
        # se aplica el overlay a sí misma (en su _aplicar_zoom), así que acá sólo
        # queda escalar la BARRA de sub-pestañas. Las páginas sin sub-tabs (Inflación
        # del Rubro) sí reciben el overlay entero (son livianas).
        subtabs = getattr(pagina, "tabs", None) or getattr(pagina, "tabs_tablas", None)
        if subtabs is not None:
            subtabs.tabBar().setStyleSheet(overlay)
        else:
            pagina.setStyleSheet(overlay)
        # Los widgets con estilo propio (paneles, títulos, tablas) se re-estilan a
        # la escala nueva. SÓLO los VISIBLES: medir el ancho de tablas de sub-pestañas
        # ocultas es lo más caro y no se ve; cada sección oculta se pone al día sola
        # al mostrarse (ver su showEvent).
        # Una página que se re-estila entera (el Tablero) lo declara con su propio
        # `_aplicar_zoom`; las demás ajustan sus títulos con `_aplicar_tema` y el
        # resto va por sección, en el recorrido de abajo.
        zoom_de_pagina = getattr(pagina, "_aplicar_zoom", None) or getattr(
            pagina, "_aplicar_tema", None)
        if zoom_de_pagina is not None:
            zoom_de_pagina()
        for widget in pagina.findChildren(QWidget):
            if not widget.isVisible():
                continue
            reestilar = getattr(widget, "_aplicar_zoom", None) or getattr(widget, "_aplicar_tema", None)
            if reestilar is not None:
                reestilar()
        self._paginas_zoom_desactualizadas.discard(idx)

    # ---------------------------- refresco perezoso ----------------------------
    # Recalcular una pestaña cuesta caro (proyecciones + medir los anchos de todas
    # las tablas). Antes se rehacía en CADA navegación, aunque nada hubiera
    # cambiado: ir y volver entre dos pestañas pagaba el costo completo las dos
    # veces. Ahora se anota qué páginas quedaron desactualizadas y sólo esas se
    # recalculan, y recién cuando se las va a mostrar.

    def _marcar_paginas_desactualizadas(self):
        self._paginas_desactualizadas = set(range(len(NAV)))

    def _refrescar_pagina(self, idx):
        """
        Recalcula la página `idx` sólo si sus datos quedaron viejos.

        Si una página falla, el error se anota y se avisa como siempre, pero no
        corta lo que venía después (cerrar el año, refrescar el resto).
        """
        if idx not in self._paginas_desactualizadas:
            return
        empresa = self.empresa_activa()
        if empresa is None:
            return
        try:
            getattr(self, NAV[idx][2]).refrescar(empresa)
        except Exception:
            sys.excepthook(*sys.exc_info())
            return      # sigue marcada como vieja: se reintenta al volver a abrirla
        self._paginas_desactualizadas.discard(idx)

    # --------------------------------------------------------------- CRUD

    def crear_empresa_ui(self):
        nombre = self.pedir_dato_a_user("Nueva Empresa", "Ingrese el nombre de la empresa:")
        if not nombre:
            return
        self._agregar_al_selector(self.controller.crear_empresa(nombre, 0, 0))

    def crear_empresa_de_ejemplo_ui(self):
        self._agregar_al_selector(self.controller.crear_empresa_de_ejemplo())

    def _agregar_al_selector(self, empresa):
        self.selector_empresa.addItem(empresa.nombre, empresa)
        self.selector_empresa.setCurrentIndex(self.selector_empresa.count() - 1)

    def ofrecer_primera_empresa(self):
        """
        Primer uso: con la ventana ya a la vista y sin empresas, pide crear la
        primera (o cargar el ejemplo). Antes el cartel salía mientras la ventana
        todavía se estaba armando.
        """
        if self.selector_empresa.count() > 0:
            return
        dialogo = DialogoBienvenida(self, NOMBRE_APLICACION)
        if dialogo.exec() != QDialog.Accepted:
            return
        if dialogo.eleccion == DialogoBienvenida.EJEMPLO:
            self.crear_empresa_de_ejemplo_ui()
        else:
            self._agregar_al_selector(self.controller.crear_empresa(dialogo.nombre(), 0, 0))

    def renombrar_empresa_ui(self):
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        nombre, ok = QInputDialog.getText(
            self, "Renombrar empresa", "Nuevo nombre:", text=empresa.nombre
        )
        if ok and self.controller.renombrar_empresa(empresa.id, nombre):
            self.selector_empresa.setItemText(
                self.selector_empresa.currentIndex(), empresa.nombre
            )
            self._actualizar_etiquetas_anio(empresa)

    def exportar_a_excel_ui(self):
        """Pide dónde guardar la planilla y, una vez escrita, ofrece abrirla."""
        empresa = self.empresa_activa()
        if empresa is None:
            return
        documentos = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        ruta, _filtro = QFileDialog.getSaveFileName(
            self, "Exportar a Excel",
            os.path.join(documentos, self.controller.nombre_de_exportacion(empresa)),
            "Planilla de Excel (*.xlsx)")
        if not ruta:
            return
        if not ruta.lower().endswith(".xlsx"):
            ruta += ".xlsx"
        try:
            self.controller.exportar_a_excel(empresa, ruta)
        except OSError as error:
            detalle = ("Si la planilla está abierta en Excel, cerrala y probá de nuevo."
                       if isinstance(error, PermissionError) else str(error))
            QMessageBox.warning(self, "Exportar a Excel",
                                f"No se pudo guardar «{os.path.basename(ruta)}».\n\n{detalle}")
            return
        aviso = QMessageBox(QMessageBox.Information, "Exportar a Excel",
                            f"Se guardó la planilla de «{empresa.nombre}» en:\n{ruta}",
                            parent=self)
        abrir = aviso.addButton("Abrir planilla", QMessageBox.AcceptRole)
        aviso.addButton("Cerrar", QMessageBox.RejectRole)
        aviso.exec()
        if aviso.clickedButton() is abrir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))

    def eliminar_empresa_ui(self):
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return

        confirmar = QMessageBox.question(
            self,
            "Eliminar empresa",
            f"¿Seguro que querés eliminar la empresa «{empresa.nombre}»?\n\n"
            "Se borrarán todas sus unidades, cuentas, rubros y datos cargados.\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirmar != QMessageBox.Yes:
            return

        self.eliminar_del_selector()
        self.controller.eliminar_empresa(empresa.id)

    def pedir_dato_a_user(self, titulo, texto_cuerpo):
        nombre, ok = QInputDialog.getText(self, titulo, texto_cuerpo)
        if not ok or not nombre.strip():
            return None
        return nombre

    def crear_selector_empresa(self):
        selector = QComboBox()
        # Evita que un nombre largo infle el ancho y aplaste el botón de renombrar.
        selector.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        selector.setMinimumContentsLength(8)
        self.selector_empresa = selector
        for empresa in self.controller.obtener_empresas():
            selector.addItem(empresa.nombre, empresa)
        # Sin empresas, la ventana abre vacía y recién después ofrece crear la
        # primera (ofrecer_primera_empresa, lo llama main.py).
        self.empresa_seleccionada = None
        if selector.count() > 0:
            selector.setCurrentIndex(0)
            self.empresa_seleccionada = selector.currentData()
        return selector

    def eliminar_del_selector(self):
        empresa_index = self.selector_empresa.currentIndex()
        if empresa_index >= 0:
            self.selector_empresa.removeItem(empresa_index)

    # ------------------------------------------------------------ refresco

    def empresa_activa(self):
        """
        Lo que muestran las pantallas: la empresa elegida o, si se está
        planificando el año siguiente, su plan. Cerrar el año, renombrar o
        eliminar van siempre sobre la empresa.
        """
        empresa = self.selector_empresa.currentData()
        return self.controller.plan_abierto(empresa) or empresa

    def refrescar_ui(self):
        elegida = self.selector_empresa.currentData()
        if elegida is None:
            return
        empresa = self.empresa_activa()
        self.empresa_seleccionada = empresa
        self._pintar_plan(elegida)

        self.actualizar_kpi(empresa)
        # Las ocho páginas quedan viejas, pero sólo se recalcula la que está a la
        # vista: las demás esperan a que el usuario las abra.
        self._marcar_paginas_desactualizadas()
        self._refrescar_pagina(self.stack.currentIndex())
        self._reestilar_zoom_si_hace_falta(self.stack.currentIndex())

        self._actualizar_etiquetas_anio(empresa)
        self._actualizar_badges_datos_reales()
        self._ofrecer_cierre_si_corresponde(elegida)

    def actualizar_kpi(self, empresa):
        v_anual = self.controller.obtener_ventas_anuales_proyectadas(empresa)
        v_mensual = self.controller.obtener_ventas_mensuales_proyectadas(empresa)
        v_pasada = self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)

        serie_proy = self.controller.serie_proyectada_total(empresa, "ventas")
        serie_pasada = self.controller.serie_ventas_pasadas_mensual(empresa)

        self.card_anual.set_datos(
            f"${formatear_monto(v_anual)}",
            self.controller.variacion_objetivo_vs_pasado(empresa),
            None, serie_proy,
        )
        self.card_mensual.set_datos(
            f"${formatear_monto(v_mensual)}", None, "Promedio mensual", serie_proy,
        )
        self.card_historico.set_datos(
            f"${formatear_monto(v_pasada)}",
            self.controller.variacion_historico_vs_anterior(empresa),
            f"Total facturado {anio_anterior_de(empresa)}", serie_pasada,
        )
        self.tira_kpi.set_datos(
            f"${formatear_monto(v_anual)}",
            self.controller.variacion_objetivo_vs_pasado(empresa),
            f"${formatear_monto(v_mensual)}",
            f"${formatear_monto(v_pasada)}", anio_anterior_de(empresa),
        )

    def actualizar_kpi_actual(self):
        empresa = self.empresa_activa()
        if empresa:
            self.actualizar_kpi(empresa)

    def _actualizar_badges_datos_reales(self):
        """Muestra el aviso ⚠ en la nav de «Presupuesto Real» si hay meses ya
        finalizados sin datos reales cargados, y ajusta el año de «Ventas {año}»."""
        empresa = self.empresa_activa()
        pendiente = self.controller.hay_datos_reales_pendientes(empresa) if empresa else False
        anterior = anio_anterior_de(empresa)
        for i, (_icon, titulo, attr) in enumerate(NAV):
            if attr == "tab_datos":
                self.nav_buttons[i].set_texto(f"Datos {anterior}")
            self.nav_buttons[i].set_aviso(pendiente and attr == "tab_presupuesto_real")

    # ------------------------------------------------- plan del año siguiente

    def _texto_boton_plan(self, empresa):
        if self.controller.plan_abierto(empresa) is not None:
            return f"↩  Volver a {empresa.anio_base}"
        return f"📅  Planificar {empresa.anio_base + 1}"

    def _pintar_texto_boton_plan(self):
        """En una ventana angosta va corto, para no cortar el título de la página."""
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        texto = self._texto_boton_plan(empresa)
        if self.width() < ANCHO_PARA_BOTON_COMPLETO:
            texto = f"{texto.split()[0]}  {texto.split()[-1]}"
        self.boton_plan.setText(texto)

    def alternar_plan_ui(self):
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        if self.controller.plan_abierto(empresa) is not None:
            self.controller.cerrar_plan(empresa)
        else:
            self.controller.abrir_plan(empresa)

    def reiniciar_plan_ui(self):
        empresa = self.selector_empresa.currentData()
        plan = self.controller.plan_abierto(empresa)
        if plan is None:
            return
        resp = QMessageBox.question(
            self, f"Plan {plan.anio_base}",
            f"Se borra lo que cambiaste en el Plan {plan.anio_base} (inflación, "
            f"crecimiento, metas…) y vuelve a arrancar igual que {empresa.anio_base}.\n\n"
            f"Los datos de {empresa.anio_base} no se tocan. ¿Empezar de nuevo?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if resp == QMessageBox.Yes:
            self.controller.reiniciar_plan(empresa)

    def _pintar_plan(self, empresa):
        """Botón, cartel y páginas disponibles, según se mire el año en curso o el plan."""
        plan = self.controller.plan_abierto(empresa)
        self._pintar_texto_boton_plan()
        self.boton_plan.setToolTip(
            f"Volver a los datos de {empresa.anio_base}. El plan queda guardado."
            if plan is not None else
            f"Armar el {empresa.anio_base + 1} sin cerrar el {empresa.anio_base}")
        self.boton_plan.setVisible(
            plan is not None or self.controller.conviene_planificar(empresa))

        motivo = (f"En el Plan {empresa.anio_base + 1} no se usa: volvé a "
                  f"{empresa.anio_base} para verla.")
        for i, (_icono, _titulo, attr) in enumerate(NAV):
            self.nav_buttons[i].set_disponible(
                plan is None or attr not in PAGINAS_SIN_PLAN, motivo)
        if not self.nav_buttons[self.stack.currentIndex()].isEnabled():
            self._ir_a_pagina([attr for _, _, attr in NAV].index("tab_proyecciones"))

        if plan is None:
            self.banner_plan.actualizar("")
            return
        self.banner_plan.actualizar(*textos_del_plan(
            empresa.anio_base, plan.meses_estimados()))

    # --------------------------------------------------------- cierre de año

    def _actualizar_etiquetas_anio(self, empresa):
        if empresa is None:
            return
        self.boton_empresa.setText(f"🏢  {empresa.nombre}  ▾")

    def cerrar_anio_ui(self):
        empresa = self.selector_empresa.currentData()
        self._cerrar_anio_ui(empresa)

    def _ofrecer_cierre_si_corresponde(self, empresa):
        if empresa is None or empresa.id in self._cierre_ofrecido:
            return
        if not self.controller.debe_cerrar_anio(empresa):
            return
        self._cierre_ofrecido.add(empresa.id)
        self._cerrar_anio_ui(empresa)

    def _cerrar_anio_ui(self, empresa):
        if empresa is None:
            return
        anio = empresa.anio_base

        cuerpo = (
            f"Vas a cerrar el ejercicio {anio}.\n\n"
            f"•  Los datos reales {anio} (ventas, costos y gastos) pasan a ser el "
            f"«año pasado».\n"
            f"•  Las columnas de datos reales quedan en blanco para empezar a cargar {anio + 1}.\n"
            f"•  Se guarda una copia del año {anio} en el Historial.\n"
        )
        pendientes = self.controller.meses_finalizados_sin_dato(empresa)
        if pendientes:
            meses = listar_meses(pendientes)
            cuerpo += (
                f"\n⚠  Atención: hay meses ya finalizados sin datos reales cargados "
                f"({meses}). Esos meses pasarán al año pasado como 0.\n"
            )
        en_parte = self.controller.meses_cargados_en_parte(empresa)
        if en_parte:
            cuerpo += (
                f"\n⚠  Atención: hay meses con datos reales cargados sólo en parte "
                f"({listar_meses(en_parte)}). Lo que falta pasará al año pasado como 0; "
                f"en «Presupuesto Real» podés ver qué es.\n"
            )
        if self.controller.cierre_deja_gastos_en_cero(empresa):
            cuerpo += (
                f"\n⚠  Noviembre {anio} no tiene gastos cargados. Los gastos de "
                f"{anio + 1} se proyectan a partir de ese mes, así que van a dar 0.\n"
            )
        if empresa.supuestos_del_plan(anio + 1):
            cuerpo += f"\nLo que cambiaste en el Plan {anio + 1} se conserva.\n"
        cuerpo += (
            f"\nSi todavía te faltan datos de {anio}, no hace falta cerrar: con "
            f"«Planificar {anio + 1}» podés ir armando el año que viene.\n")
        cuerpo += "\n¿Querés cerrar el año ahora?"

        resp = QMessageBox.question(
            self, f"Cerrar año {anio}", cuerpo,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if resp != QMessageBox.Yes:
            return

        self.controller.cerrar_anio(empresa)
        QMessageBox.information(
            self, "Año cerrado",
            f"El ejercicio {anio} se archivó en el Historial.\n"
            f"Ahora estás trabajando sobre el año {empresa.anio_base}."
        )

    def _on_valores_cambiados(self):
        empresa = self.empresa_activa()
        if empresa is None:
            return
        # Un valor editado repercute en las otras páginas (totales, proyección,
        # desvíos): se marcan para que se recalculen cuando se las abra.
        self._marcar_paginas_desactualizadas()
        # La página a la vista no se recalcula entera (cortaría la edición), pero
        # sus otras sub-pestañas también cambiaron: el Resumen, los costos en %...
        avisar = getattr(self.stack.currentWidget(), "al_cambiar_valores", None)
        if avisar is not None:
            avisar()
        self._actualizar_badges_datos_reales()
