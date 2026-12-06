from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QStackedWidget, QMainWindow, QButtonGroup,
    QFrame, QPushButton, QInputDialog, QMessageBox,
    QGraphicsDropShadowEffect, QSizePolicy, QScrollArea,
    QAbstractSpinBox, QApplication, QLineEdit,
)
from PySide6.QtCore import QEvent, Qt, QSize
from PySide6.QtGui import QColor

from ui.tabs.carga_datos import TabCargaDatos
from ui.tabs.ventas_pasadas import TabVentasPasadas
from ui.tabs.proyeccion_economica import TabProyeccion
from ui.tabs.presupuesto_real import TabPresupuestoEconomicoReal
from ui.tabs.graficos import TabGraficos
from ui.tabs.inflacion_rubro import TabInflacionRubro
from ui.tabs.historial import TabHistorial
from ui.tabs.escenarios import TabEscenarios
from ui.helpers.avisos import listar_meses
from helpers.calendario import anio_actual, anio_pasado
from ui.helpers.tema import tema
from ui.helpers.estilos import (
    estilo_boton_primario, estilo_boton_peligro, estilo_boton_secundario,
    estilos_zoom_contenido,
)
from ui.widgets.switch import Switch
from ui.widgets.sparkline import Sparkline
from ui.widgets.barra_zoom import BarraZoom
from ui.helpers.formato import formatear_monto
from ui.helpers.escala import escala


# Navegación: (emoji, título, atributo de la página).
# El título de "tab_ventas_pasadas" es dinámico (se ajusta al año pasado).
NAV = [
    ("📥", "Carga de Datos",       "tab_carga"),
    ("📊", f"Ventas {anio_pasado()}", "tab_ventas_pasadas"),
    ("📈", "Proyección Económica", "tab_proyecciones"),
    ("🧪", "Escenarios",           "tab_escenarios"),
    ("🧾", "Presupuesto Real",     "tab_presupuesto_real"),
    ("📉", "Desvíos",              "tab_graficos"),
    ("💸", "Inflación del Rubro",  "tab_inflacion"),
    ("📚", "Historial",            "tab_historial"),
]

# Leyenda de atajos que se muestra debajo de la navegación.
LEYENDA_ATAJOS = "W / S  navegar   ·   A / D  subpestañas\nE / R  zoom"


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

    def set_aviso(self, visible):
        self.lbl_aviso.setText("⚠️" if visible else "")

    def aplicar_estado(self, forzar=False):
        # Reconstruir el QSS de los 7 botones en cada navegación es caro y sólo
        # cambian dos (el que se va y el que llega).
        activo = self.isChecked()
        if not forzar and activo == getattr(self, "_estado_pintado", None):
            return
        self._estado_pintado = activo
        c = tema.c
        col = c["side_texto_activo"] if activo else c["side_texto"]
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

    def _color_suave(self, role):
        return {"primario": "primario_suave", "exito": "exito_suave",
                "ambar": "ambar_suave"}.get(role, "primario_suave")

    def aplicar_tema(self):
        c = tema.c
        acento = c[self.acento_role]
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
            f"color: {c['texto_sec']}; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;"
        )
        self.lbl_valor.setStyleSheet(
            f"font-size: 23px; font-weight: 800; color: {c[self.valor_role]};"
        )
        self.spark.set_color(acento)
        self.sombra.setBlurRadius(24)
        self.sombra.setColor(QColor(0, 0, 0, c["sombra"]))
        self._pintar_delta()

    def _pintar_delta(self):
        self.lbl_delta.setStyleSheet(getattr(self, "_delta_qss", ""))

    def set_datos(self, valor_texto, delta_pct, leyenda, spark_vals):
        c = tema.c
        self.lbl_valor.setText(valor_texto)
        if delta_pct is not None:
            flecha = "▲" if delta_pct >= 0 else "▼"
            color = c["exito"] if delta_pct >= 0 else c["peligro"]
            self.lbl_delta.setText(f"{flecha} {delta_pct:+.1f}% vs año anterior")
            self._delta_qss = f"color: {color}; font-size: 12px; font-weight: 600;"
        else:
            self.lbl_delta.setText(leyenda or "")
            self._delta_qss = f"color: {c['texto_sec']}; font-size: 12px;"
        self._pintar_delta()
        self.spark.set_valores(spark_vals)


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self._cierre_ofrecido = set()
        # Páginas cuyos datos quedaron viejos y hay que recalcular al mostrarlas.
        self._paginas_desactualizadas = set(range(len(NAV)))
        # Páginas que todavía no reflejan el zoom vigente (se re-estilan al abrirlas).
        self._paginas_zoom_desactualizadas = set(range(len(NAV)))
        self.setWindowTitle("Consultora")
        # Tamaño mínimo modesto: la ventana puede achicarse para caber en pantallas
        # chicas o con escalado de Windows alto. El contenido ancho scrollea solo.
        self.setMinimumSize(900, 600)
        self.resize(1360, 880)
        self.crear_ui()
        self.conectar_signals()
        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()
        self.refrescar_ui()
        # Atajos de teclado (W/S navegan, A/D mueven subpestañas). El filtro va a
        # nivel de aplicación para que funcionen aunque el foco esté en una tabla,
        # pero se desactivan mientras se escribe para no pisar la escritura.
        QApplication.instance().installEventFilter(self)

    #: Atajos de navegación: la columna izquierda se recorre con W (arriba) y
    #: S (abajo); las subpestañas de la página con A y D.
    _PASOS_NAV = {Qt.Key_W: -1, Qt.Key_S: 1}
    _PASOS_SUBTAB = {Qt.Key_A: -1, Qt.Key_D: 1}
    #: Zoom del contenido: E acerca, R aleja.
    _TECLAS_ZOOM = {Qt.Key_E: "aumentar", Qt.Key_R: "disminuir"}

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
        es_atajo = (key in self._PASOS_NAV or key in self._PASOS_SUBTAB
                    or key in self._TECLAS_ZOOM)
        if not es_atajo or event.modifiers():
            return False

        # Con un desplegable abierto, las teclas son suyas (elegir una opción).
        if QApplication.activePopupWidget() is not None:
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
        if 0 <= destino < self.stack.count():
            self._ir_a_pagina(destino)

    def _mover_subtab(self, delta):
        sub = self._subtabs_actuales()
        if sub is None:
            return
        nuevo = sub.currentIndex() + delta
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

    # ---- sidebar ----

    def _crear_sidebar(self):
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(258)

        lay = QVBoxLayout(self.sidebar)
        lay.setContentsMargins(16, 22, 16, 16)
        lay.setSpacing(4)

        # Marca: emoji + "Consultora" / "BIZ-T"
        marca_row = QHBoxLayout()
        marca_row.setSpacing(11)
        self.lbl_logo = QLabel("📊")
        self.lbl_logo.setFixedSize(38, 38)
        self.lbl_logo.setAlignment(Qt.AlignCenter)
        marca_row.addWidget(self.lbl_logo)

        marca_col = QVBoxLayout()
        marca_col.setSpacing(0)
        self.lbl_marca = QLabel("Consultora")
        self.lbl_biz = QLabel("BIZ-T")
        marca_col.addWidget(self.lbl_marca)
        marca_col.addWidget(self.lbl_biz)
        marca_row.addLayout(marca_col)
        marca_row.addStretch()
        lay.addLayout(marca_row)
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

        # Tarjeta promo
        self.promo = self._crear_promo()
        lay.addWidget(self.promo)
        lay.addSpacing(10)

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

        self.lbl_version = QLabel("v1.0 · Datos guardados localmente")
        self.lbl_version.setWordWrap(True)
        lay.addWidget(self.lbl_version)

        return self.sidebar

    def _crear_promo(self):
        promo = QFrame()
        promo.setObjectName("Promo")
        pl = QVBoxLayout(promo)
        pl.setContentsMargins(15, 13, 15, 13)
        pl.setSpacing(7)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.promo_icono = QLabel("🚀")
        self.promo_icono.setStyleSheet("font-size: 16px; background: transparent;")
        self.promo_titulo = QLabel("Potenciá tus\nresultados")
        self.promo_titulo.setStyleSheet("color: #ffffff; font-size: 14px; font-weight: 700; background: transparent;")
        top.addWidget(self.promo_icono, alignment=Qt.AlignTop)
        top.addWidget(self.promo_titulo, stretch=1)
        pl.addLayout(top)

        self.promo_desc = QLabel("Proyectá con confianza y tomá mejores decisiones.")
        self.promo_desc.setWordWrap(True)
        self.promo_desc.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 11px; background: transparent;")
        pl.addWidget(self.promo_desc)

        self.promo_btn = QPushButton("Ver guía rápida")
        self.promo_btn.setCursor(Qt.PointingHandCursor)
        self.promo_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.18);
                color: #ffffff;
                border: none;
                border-radius: 9px;
                padding: 8px 12px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.28); }
        """)
        self.promo_btn.clicked.connect(self._mostrar_guia)
        pl.addWidget(self.promo_btn)
        return promo

    # ---- contenido ----

    def _crear_contenido(self):
        contenido = QWidget()
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(28, 22, 28, 18)
        lay.setSpacing(18)

        lay.addLayout(self._crear_topbar())

        self.kpi_container = QWidget()
        kpi_lay = QHBoxLayout(self.kpi_container)
        kpi_lay.setContentsMargins(0, 0, 0, 0)
        kpi_lay.setSpacing(18)
        self._crear_kpis(kpi_lay)
        lay.addWidget(self.kpi_container)

        self.stack = QStackedWidget()
        # El ancho mínimo de una página ancha (Proyección) NO debe forzar a crecer a
        # toda la ventana: las tablas anchas ya scrollean solas. Ignorar el ancho de
        # la pila evita que abrir una pestaña estire y corte la ventana.
        _pol = self.stack.sizePolicy()
        _pol.setHorizontalPolicy(QSizePolicy.Ignored)
        self.stack.setSizePolicy(_pol)

        self.tab_carga = TabCargaDatos(self.controller)
        self.tab_ventas_pasadas = TabVentasPasadas(self.controller)
        self.tab_proyecciones = TabProyeccion(self.controller)
        self.tab_escenarios = TabEscenarios(self.controller)
        self.tab_presupuesto_real = TabPresupuestoEconomicoReal(self.controller)
        self.tab_graficos = TabGraficos(self.controller)
        self.tab_inflacion = TabInflacionRubro(self.controller)
        self.tab_historial = TabHistorial(self.controller)

        for _icon, _titulo, attr in NAV:
            self.stack.addWidget(getattr(self, attr))

        # La pila va dentro de un scroll VERTICAL: si la ventana es baja (pantallas
        # chicas o escalado de Windows alto), el contenido scrollea en vez de cortarse.
        # El scroll horizontal queda apagado porque las tablas anchas scrollean solas.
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

        # Barra de zoom fija al pie del contenido (no de la barra lateral).
        self.barra_zoom = BarraZoom()
        lay.addWidget(self.barra_zoom)

        self.nav_buttons[0].setChecked(True)
        return contenido

    def _crear_topbar(self):
        barra = QHBoxLayout()
        barra.setSpacing(10)

        titulos = QVBoxLayout()
        titulos.setSpacing(2)
        self.lbl_bienvenida = QLabel("¡Bienvenido de vuelta!")
        self.lbl_subtitulo = QLabel("Acá tenés el resumen de tu empresa y proyecciones.")
        # Los títulos pueden achicarse para no forzar el ancho de la ventana.
        for _l in (self.lbl_bienvenida, self.lbl_subtitulo):
            _l.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        titulos.addWidget(self.lbl_bienvenida)
        titulos.addWidget(self.lbl_subtitulo)
        barra.addLayout(titulos, stretch=1)
        barra.addStretch()

        self.boton_cerrar_anio = QPushButton("🔄  Cerrar año")
        self.boton_cerrar_anio.setCursor(Qt.PointingHandCursor)
        self.boton_cerrar_anio.setToolTip(
            "Cierra el ejercicio: los datos reales pasan a ser el año pasado y "
            "se archiva una copia en el Historial."
        )
        self.boton_crear_empresa = QPushButton("➕  Nueva empresa")
        self.boton_eliminar_empresa = QPushButton("🗑  Eliminar empresa")
        for b in (self.boton_crear_empresa, self.boton_eliminar_empresa):
            b.setCursor(Qt.PointingHandCursor)

        barra.addWidget(self.boton_cerrar_anio)
        barra.addWidget(self.boton_crear_empresa)
        barra.addWidget(self.boton_eliminar_empresa)
        return barra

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
        self.lbl_logo.setStyleSheet(
            f"background: {c['side_activo']}; border-radius: 10px; font-size: 20px;"
        )
        self.lbl_marca.setStyleSheet(f"color: {c['side_marca']}; font-size: 19px; font-weight: 800; background: transparent;")
        self.lbl_biz.setStyleSheet(f"color: {c['side_acento']}; font-size: 13px; font-weight: 800; letter-spacing: 1px; background: transparent;")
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

        # Promo
        self.promo.setStyleSheet(f"""
            #Promo {{
                border-radius: 14px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {c['side_promo_1']}, stop:1 {c['side_promo_2']});
            }}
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
        self.lbl_bienvenida.setStyleSheet(f"color: {c['texto']}; font-size: 22px; font-weight: 800;")
        self.lbl_subtitulo.setStyleSheet(f"color: {c['texto_sec']}; font-size: 13px;")
        self.boton_cerrar_anio.setStyleSheet(estilo_boton_secundario())
        self.boton_crear_empresa.setStyleSheet(estilo_boton_primario())
        self.boton_eliminar_empresa.setStyleSheet(estilo_boton_peligro())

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
            "1) Elegí o creá una empresa arriba a la izquierda.\n"
            "2) Cargá los datos del año pasado (ventas, costos, gastos) en «Carga de Datos».\n"
            "3) Definí los parámetros (ganancia deseada, markup, dólar).\n"
            "4) Mirá la proyección y compará contra los datos reales en «Presupuesto Real».\n"
            "5) En «Escenarios» probá cambios (ej. gastos −10 % desde abril) sin tocar los datos.\n\n"
            "Tip: podés cambiar entre modo claro y oscuro con el interruptor de abajo."
        )

    # ------------------------------------------------------------- señales

    def conectar_signals(self):
        self.selector_empresa.currentIndexChanged.connect(self.refrescar_ui)
        self.boton_crear_empresa.clicked.connect(self.crear_empresa_ui)
        self.boton_eliminar_empresa.clicked.connect(self.eliminar_empresa_ui)
        self.boton_renombrar_empresa.clicked.connect(self.renombrar_empresa_ui)
        self.boton_cerrar_anio.clicked.connect(self.cerrar_anio_ui)

        self.controller.empresa_lista_cambiada.connect(self.refrescar_ui)
        self.controller.estructura_empresa_cambiada.connect(self.refrescar_ui)
        self.controller.valor_unidades_cambiado.connect(self.actualizar_kpi_actual)
        self.controller.valor_unidades_cambiado.connect(self._on_valores_cambiados)
        escala.cambiado.connect(self._on_zoom_cambiado)

    # ------------------------------------------------------------ navegación

    def _ir_a_pagina(self, idx):
        self.stack.setCurrentIndex(idx)
        if not self.nav_buttons[idx].isChecked():
            self.nav_buttons[idx].setChecked(True)
        for btn in self.nav_buttons:
            btn.aplicar_estado()

        # Las KPI cards no se muestran en la tab de Inflación (poco espacio, dato no relevante)
        # (ni en Escenarios, que trae sus propias tarjetas de resultados).
        self.kpi_container.setVisible(NAV[idx][2] not in ("tab_inflacion", "tab_escenarios"))

        self._refrescar_pagina(idx)
        self._reestilar_zoom_si_hace_falta(idx)
        self._actualizar_badges_datos_reales()

    # -------------------------------- zoom perezoso --------------------------------
    # Aplicar el zoom re-estila el subárbol de la página (fuentes de tablas y
    # pestañas + alto de fila). Hacerlo sobre las 7 páginas a la vez costaba
    # segundos (re-polish de todo el árbol). Se re-estila sólo la página visible;
    # las demás quedan marcadas y se re-estilan al abrirlas.

    def _on_zoom_cambiado(self):
        self._paginas_zoom_desactualizadas = set(range(len(NAV)))
        self._reestilar_zoom_si_hace_falta(self.stack.currentIndex())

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
        """Recalcula la página `idx` sólo si sus datos quedaron viejos."""
        if idx not in self._paginas_desactualizadas:
            return
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        getattr(self, NAV[idx][2]).refrescar(empresa)
        self._paginas_desactualizadas.discard(idx)

    # --------------------------------------------------------------- CRUD

    def crear_empresa_ui(self):
        nombre = self.pedir_dato_a_user("Nueva Empresa", "Ingrese el nombre de la empresa:")
        if not nombre:
            return
        nueva_empresa = self.controller.crear_empresa(nombre, 0, 0)
        self.selector_empresa.addItem(nueva_empresa.nombre, nueva_empresa)
        self.selector_empresa.setCurrentIndex(self.selector_empresa.count() - 1)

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
        for empresa in self.controller.obtener_empresas():
            selector.addItem(empresa.nombre, empresa)
        if selector.count() > 0:
            selector.setCurrentIndex(0)
            self.empresa_seleccionada = selector.currentData()
        else:
            self.crear_empresa_ui()
        return selector

    def eliminar_del_selector(self):
        empresa_index = self.selector_empresa.currentIndex()
        if empresa_index >= 0:
            self.selector_empresa.removeItem(empresa_index)

    # ------------------------------------------------------------ refresco

    def refrescar_ui(self):
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        self.empresa_seleccionada = empresa

        self.actualizar_kpi(empresa)
        # Las siete páginas quedan viejas, pero sólo se recalcula la que está a la
        # vista: las demás esperan a que el usuario las abra.
        self._marcar_paginas_desactualizadas()
        self._refrescar_pagina(self.stack.currentIndex())
        self._reestilar_zoom_si_hace_falta(self.stack.currentIndex())

        self._actualizar_etiquetas_anio(empresa)
        self._actualizar_badges_datos_reales()
        self._ofrecer_cierre_si_corresponde(empresa)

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
            f"Total facturado {anio_pasado()}", serie_pasada,
        )

    def actualizar_kpi_actual(self):
        empresa = self.selector_empresa.currentData()
        if empresa:
            self.actualizar_kpi(empresa)

    def _actualizar_badges_datos_reales(self):
        """Muestra el aviso ⚠ en la nav de «Presupuesto Real» si hay meses ya
        finalizados sin datos reales cargados, y ajusta el año de «Ventas {año}»."""
        empresa = self.selector_empresa.currentData()
        pendiente = self.controller.hay_datos_reales_pendientes(empresa) if empresa else False
        anterior = anio_pasado()
        for i, (_icon, titulo, attr) in enumerate(NAV):
            if attr == "tab_ventas_pasadas":
                self.nav_buttons[i].set_texto(f"Ventas {anterior}")
            self.nav_buttons[i].set_aviso(pendiente and attr == "tab_presupuesto_real")

    # --------------------------------------------------------- cierre de año

    def _actualizar_etiquetas_anio(self, empresa):
        if empresa is None:
            return
        self.boton_cerrar_anio.setText(f"🔄  Cerrar año {empresa.anio_base}")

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
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        # Un valor editado repercute en las otras páginas (totales, proyección,
        # desvíos): se marcan para que se recalculen cuando se las abra.
        self._marcar_paginas_desactualizadas()
        self.tab_carga.actualizar_avisos(empresa)
        self._actualizar_badges_datos_reales()
