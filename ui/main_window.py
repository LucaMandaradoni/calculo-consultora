from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QStackedWidget, QMainWindow, QButtonGroup,
    QFrame, QPushButton, QInputDialog, QMessageBox,
    QGraphicsDropShadowEffect, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

import datetime

from ui.tabs.carga_datos import TabCargaDatos
from ui.tabs.ventas_pasadas import TabVentasPasadas
from ui.tabs.proyeccion_economica import TabProyeccion
from ui.tabs.presupuesto_real import TabPresupuestoEconomicoReal
from ui.tabs.graficos import TabGraficos
from ui.tabs.inflacion_rubro import TabInflacionRubro
from ui.tabs.historial import TabHistorial
from ui.helpers.avisos import listar_meses
from ui.helpers.estilos import *

_ANO_ANTERIOR = datetime.date.today().year - 1

# Definición de la navegación: (ícono, título corto, atributo de la página)
# El título de "tab_ventas_pasadas" es dinámico (se ajusta al año de la empresa).
NAV = [
    ("📥", "Carga de Datos", "tab_carga"),
    ("📊", f"Ventas {_ANO_ANTERIOR}", "tab_ventas_pasadas"),
    ("📈", "Proyección Económica", "tab_proyecciones"),
    ("🧾", "Presupuesto Real", "tab_presupuesto_real"),
    ("📉", "Desvíos", "tab_graficos"),
    ("💸", "Inflación del Rubro", "tab_inflacion"),
    ("📚", "Historial", "tab_historial"),
]


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        # Empresas a las que ya les ofrecimos cerrar el año en esta sesión
        # (para no repetir el aviso automático si el usuario eligió «Después»).
        self._cierre_ofrecido = set()
        self.setWindowTitle("Consultora Pro")
        self.resize(1320, 860)
        self.setStyleSheet(GLOBAL_STYLES)
        self.crear_ui()
        self.conectar_signals()
        self.refrescar_ui()

    # ------------------------------------------------------------------ UI

    def crear_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._crear_sidebar())
        root.addWidget(self._crear_contenido(), stretch=1)

    def _crear_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(248)
        sidebar.setStyleSheet(f"""
            #Sidebar {{
                background: {COLOR_BLANCO};
                border-right: 1px solid {COLOR_BORDE};
            }}
        """)

        lay = QVBoxLayout(sidebar)
        lay.setContentsMargins(16, 24, 16, 20)
        lay.setSpacing(6)

        # Logo / marca
        marca = QLabel("📊  Consultora")
        marca.setStyleSheet(
            f"font-size: 19px; font-weight: 800; color: {COLOR_PRIMARIO}; padding: 4px 8px 2px 8px;"
        )
        lay.addWidget(marca)

        sub = QLabel("Inteligencia de negocios")
        sub.setStyleSheet(f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px; padding: 0 8px 16px 8px;")
        lay.addWidget(sub)

        # Botones de navegación
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []

        for i, (icono, titulo, _attr) in enumerate(NAV):
            btn = QPushButton(f"  {icono}   {titulo}")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(self._estilo_nav())
            btn.clicked.connect(lambda _checked, idx=i: self._ir_a_pagina(idx))
            self.nav_group.addButton(btn, i)
            self.nav_buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        ayuda = QLabel("v1.0 · Datos guardados localmente")
        ayuda.setStyleSheet(f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 10px; padding: 4px 8px;")
        ayuda.setWordWrap(True)
        lay.addWidget(ayuda)

        return sidebar

    def _estilo_nav(self):
        return f"""
            QPushButton {{
                text-align: left;
                padding: 12px 14px;
                border: none;
                border-radius: 10px;
                color: {COLOR_TEXTO_PRINCIPAL};
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{ background: #f1f5f9; }}
            QPushButton:checked {{
                background: #eff6ff;
                color: {COLOR_PRIMARIO};
                font-weight: 700;
            }}
        """

    def _crear_contenido(self):
        contenido = QWidget()
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(28, 24, 28, 20)
        lay.setSpacing(20)

        lay.addLayout(self._crear_barra_superior())
        lay.addLayout(self._crear_kpis())

        # Stack con las páginas
        self.stack = QStackedWidget()
        self.tab_carga = TabCargaDatos(self.controller)
        self.tab_ventas_pasadas = TabVentasPasadas(self.controller)
        self.tab_proyecciones = TabProyeccion(self.controller)
        self.tab_presupuesto_real = TabPresupuestoEconomicoReal(self.controller)
        self.tab_graficos = TabGraficos(self.controller)
        self.tab_inflacion = TabInflacionRubro(self.controller)
        self.tab_historial = TabHistorial(self.controller)

        for _icono, _titulo, attr in NAV:
            self.stack.addWidget(getattr(self, attr))

        lay.addWidget(self.stack, stretch=1)

        self.nav_buttons[0].setChecked(True)
        return contenido

    def _crear_barra_superior(self):
        barra = QHBoxLayout()
        barra.setSpacing(10)

        cont_selector = QVBoxLayout()
        cont_selector.setSpacing(3)
        lbl_hint = QLabel("EMPRESA SELECCIONADA")
        lbl_hint.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 10px; font-weight: 700; letter-spacing: 1px;"
        )
        cont_selector.addWidget(lbl_hint)

        fila_sel = QHBoxLayout()
        fila_sel.setSpacing(6)
        self.selector_empresa = self.crear_selector_empresa()
        self.selector_empresa.setFixedWidth(300)
        self.selector_empresa.setStyleSheet(self._estilo_combo())

        self.boton_renombrar_empresa = QPushButton("✏️")
        self.boton_renombrar_empresa.setToolTip("Renombrar empresa")
        self.boton_renombrar_empresa.setCursor(Qt.PointingHandCursor)
        self.boton_renombrar_empresa.setFixedSize(40, 40)
        self.boton_renombrar_empresa.setStyleSheet(self._estilo_boton_icono())

        fila_sel.addWidget(self.selector_empresa)
        fila_sel.addWidget(self.boton_renombrar_empresa)
        cont_selector.addLayout(fila_sel)

        barra.addLayout(cont_selector)
        barra.addStretch()

        self.boton_cerrar_anio = QPushButton("🔄  Cerrar año")
        self.boton_cerrar_anio.setCursor(Qt.PointingHandCursor)
        self.boton_cerrar_anio.setToolTip(
            "Cierra el ejercicio: los datos reales pasan a ser el año pasado y "
            "se archiva una copia en el Historial."
        )
        self.boton_cerrar_anio.setStyleSheet(self._estilo_boton_cerrar_anio())

        self.boton_crear_empresa = QPushButton("＋  Nueva empresa")
        self.boton_eliminar_empresa = QPushButton("🗑  Eliminar")
        self.boton_crear_empresa.setCursor(Qt.PointingHandCursor)
        self.boton_eliminar_empresa.setCursor(Qt.PointingHandCursor)
        self.boton_crear_empresa.setStyleSheet(ESTILO_BOTON_PRIMARIO)
        self.boton_eliminar_empresa.setStyleSheet(ESTILO_BOTON_PELIGRO)

        barra.addWidget(self.boton_cerrar_anio)
        barra.addWidget(self.boton_crear_empresa)
        barra.addWidget(self.boton_eliminar_empresa)
        return barra

    def _estilo_boton_cerrar_anio(self):
        return f"""
            QPushButton {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 10px;
                padding: 9px 14px;
                font-size: 13px;
                font-weight: 600;
                color: {COLOR_TEXTO_PRINCIPAL};
            }}
            QPushButton:hover {{ background: #fff7ed; border-color: #fdba74; color: #c2410c; }}
        """

    def _crear_kpis(self):
        fila = QHBoxLayout()
        fila.setSpacing(18)

        card_a, self.label_venta_anual = self.crear_kpi_card(
            "Objetivo de Venta Anual", "🎯", COLOR_PRIMARIO, "#dbeafe"
        )
        card_m, self.label_venta_mensual = self.crear_kpi_card(
            "Objetivo de Venta Mensual", "📆", "#4f46e5", "#e0e7ff"
        )
        card_h, self.label_total_anio_pasado = self.crear_kpi_card(
            "Histórico Año Anterior", "💰", COLOR_EXITO, "#dcfce7"
        )
        fila.addWidget(card_a)
        fila.addWidget(card_m)
        fila.addWidget(card_h)
        return fila

    def crear_kpi_card(self, titulo, icono, color_valor, color_badge):
        frame = QFrame()
        frame.setObjectName("KPICard")
        frame.setStyleSheet(f"""
            #KPICard {{
                background: {COLOR_BLANCO};
                border-radius: 16px;
                border: 1px solid {COLOR_BORDE};
            }}
        """)
        lay = QHBoxLayout(frame)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(14)

        badge = QLabel(icono)
        badge.setFixedSize(46, 46)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            f"background: {color_badge}; border-radius: 23px; font-size: 22px;"
        )
        lay.addWidget(badge)

        texto = QVBoxLayout()
        texto.setSpacing(2)
        lbl_t = QLabel(titulo.upper())
        lbl_t.setStyleSheet(
            f"color: {COLOR_TEXTO_SECUNDARIO}; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;"
        )
        lbl_t.setWordWrap(True)
        lbl_v = QLabel("$0")
        lbl_v.setStyleSheet(f"font-size: 22px; font-weight: 800; color: {color_valor};")
        texto.addWidget(lbl_t)
        texto.addWidget(lbl_v)
        lay.addLayout(texto, stretch=1)

        sombra = QGraphicsDropShadowEffect()
        sombra.setBlurRadius(22)
        sombra.setOffset(0, 4)
        sombra.setColor(QColor(0, 0, 0, 22))
        frame.setGraphicsEffect(sombra)

        return frame, lbl_v

    def _estilo_combo(self):
        return f"""
            QComboBox {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 10px;
                padding: 8px 12px;
                font-size: 14px;
                font-weight: 600;
            }}
            QComboBox::drop-down {{ border: none; width: 24px; }}
        """

    def _estilo_boton_icono(self):
        return f"""
            QPushButton {{
                background: {COLOR_BLANCO};
                border: 1px solid {COLOR_BORDE};
                border-radius: 10px;
                font-size: 15px;
            }}
            QPushButton:hover {{ background: #f1f5f9; }}
        """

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

    # ------------------------------------------------------------ navegación

    def _ir_a_pagina(self, idx):
        self.stack.setCurrentIndex(idx)
        if not self.nav_buttons[idx].isChecked():
            self.nav_buttons[idx].setChecked(True)
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        # Refresca la página que se vuelve visible (cálculo perezoso)
        attr = NAV[idx][2]
        pagina = getattr(self, attr)
        pagina.refrescar(empresa)
        if attr == "tab_carga":
            self.tab_carga.actualizar_avisos(empresa)
        self._actualizar_badges_datos_reales()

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
        self.tab_carga.refrescar(empresa)
        self.tab_ventas_pasadas.refrescar(empresa)
        self.tab_proyecciones.refrescar(empresa)
        self.tab_presupuesto_real.refrescar(empresa)
        self.tab_graficos.refrescar(empresa)
        self.tab_inflacion.refrescar(empresa)
        self.tab_historial.refrescar(empresa)

        self._actualizar_etiquetas_anio(empresa)
        self._actualizar_badges_datos_reales()
        self._ofrecer_cierre_si_corresponde(empresa)

    def actualizar_kpi(self, empresa):
        v_anual = self.controller.obtener_ventas_anuales_proyectadas(empresa)
        v_mensual = self.controller.obtener_ventas_mensuales_proyectadas(empresa)
        v_pasada = self.controller.obtener_total_facturado_ventas_pasadas(empresa.id)

        self.label_venta_anual.setText(f"${v_anual:,.2f}")
        self.label_venta_mensual.setText(f"${v_mensual:,.2f}")
        self.label_total_anio_pasado.setText(f"${v_pasada:,.2f}")

    def actualizar_kpi_actual(self):
        empresa = self.selector_empresa.currentData()
        if empresa:
            self.actualizar_kpi(empresa)

    def _actualizar_badges_datos_reales(self):
        """Agrega/saca el ⚠️ en los botones de Carga y Presupuesto real, y
        ajusta el año del botón «Ventas {año}» al año base de la empresa."""
        pendiente = getattr(self.tab_carga, "hay_datos_pendientes", False)
        empresa = self.selector_empresa.currentData()
        anio_pasado = (empresa.anio_base - 1) if empresa else _ANO_ANTERIOR
        for i, (icono, titulo, _attr) in enumerate(NAV):
            if _attr == "tab_ventas_pasadas":
                titulo = f"Ventas {anio_pasado}"
            texto = f"  {icono}   {titulo}"
            if pendiente and _attr in ("tab_carga", "tab_presupuesto_real"):
                texto += "   ⚠️"
            self.nav_buttons[i].setText(texto)

    # --------------------------------------------------------- cierre de año

    def _actualizar_etiquetas_anio(self, empresa):
        """Sincroniza el texto del botón «Cerrar año» con el año base de la empresa."""
        if empresa is None:
            return
        self.boton_cerrar_anio.setText(f"🔄  Cerrar año {empresa.anio_base}")

    def cerrar_anio_ui(self):
        """Cierre disparado manualmente desde el botón de la barra superior."""
        empresa = self.selector_empresa.currentData()
        self._cerrar_anio_ui(empresa)

    def _ofrecer_cierre_si_corresponde(self, empresa):
        """Si el calendario avanzó respecto al año base, ofrece cerrar (una vez por sesión)."""
        if empresa is None or empresa.id in self._cierre_ofrecido:
            return
        if not self.controller.debe_cerrar_anio(empresa):
            return
        self._cierre_ofrecido.add(empresa.id)
        self._cerrar_anio_ui(empresa)

    def _cerrar_anio_ui(self, empresa):
        """Diálogo de confirmación + ejecución del cierre de año (compartido)."""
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
                f"\n⚠️  Atención: hay meses ya finalizados sin datos reales cargados "
                f"({meses}). Esos meses pasarán al año pasado como 0.\n"
            )
        cuerpo += "\n¿Querés cerrar el año ahora?"

        resp = QMessageBox.question(
            self,
            f"Cerrar año {anio}",
            cuerpo,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resp != QMessageBox.Yes:
            return

        self.controller.cerrar_anio(empresa)
        QMessageBox.information(
            self,
            "Año cerrado",
            f"El ejercicio {anio} se archivó en el Historial.\n"
            f"Ahora estás trabajando sobre el año {empresa.anio_base}."
        )

    def _on_valores_cambiados(self):
        empresa = self.selector_empresa.currentData()
        if empresa is None:
            return
        self.tab_carga.actualizar_avisos(empresa)
        self._actualizar_badges_datos_reales()
