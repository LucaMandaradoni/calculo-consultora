from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QLabel, QDoubleSpinBox, QPushButton, QMessageBox, QFrame, QButtonGroup,
)

from helpers.calendario import anio_anterior_de
from ui.helpers.formato import formatear_monto
from ui.helpers.tema import tema
from ui.helpers.escala import escala




MAX_VALOR = 99999999999999.0


class SeccionParametrosEmpresa(QFrame):
    """Panel-tarjeta con los parámetros de la empresa (grilla 2×2)."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        self.setObjectName("PanelParametros")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(12)

        # Título con icono de engranaje
        fila_titulo = QHBoxLayout()
        fila_titulo.setSpacing(9)
        self.lbl_icono_titulo = QLabel("⚙️")
        self.titulo = QLabel("Metas y supuestos")
        fila_titulo.addWidget(self.lbl_icono_titulo)
        fila_titulo.addWidget(self.titulo)
        fila_titulo.addStretch()
        root.addLayout(fila_titulo)

        # Dos parámetros por renglón, o uno si con el zoom no entran (_acomodar).
        self.grid = grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(12)
        self._por_renglon = 0

        self.input_ganancia = QDoubleSpinBox()
        self.input_dolar = QDoubleSpinBox()
        self.input_gasto = QDoubleSpinBox()
        self.input_margen = QDoubleSpinBox()

        for sp in (self.input_ganancia, self.input_dolar, self.input_gasto, self.input_margen):
            sp.setButtonSymbols(QDoubleSpinBox.NoButtons)

        self.input_ganancia.setRange(0, MAX_VALOR)
        self.input_ganancia.setPrefix("US$ ")
        self.input_dolar.setRange(0, MAX_VALOR)
        self.input_dolar.setPrefix("$ ")
        self.input_gasto.setRange(0, MAX_VALOR)
        self.input_gasto.setPrefix("$ ")
        self.input_margen.setRange(0, 10000)
        self.input_margen.setSuffix(" %")

        self.btn_info_markup = self._boton_info()
        self.btn_info_gasto = self._boton_info()

        # Toggle US$ / ARS (ganancia)
        self.btn_usd = self._boton_pill("US$")
        self.btn_ars = self._boton_pill("ARS")
        self._grupo_moneda = QButtonGroup(self)
        self._grupo_moneda.setExclusive(True)
        self._grupo_moneda.addButton(self.btn_usd, 0)
        self._grupo_moneda.addButton(self.btn_ars, 1)
        self.btn_usd.setChecked(True)

        # Toggle Automático / Manual (gasto mensual)
        self.btn_gasto_auto = self._boton_pill("Automático")
        self.btn_gasto_manual = self._boton_pill("Manual")
        self._grupo_gasto = QButtonGroup(self)
        self._grupo_gasto.setExclusive(True)
        self._grupo_gasto.addButton(self.btn_gasto_auto, 0)
        self._grupo_gasto.addButton(self.btn_gasto_manual, 1)
        self.btn_gasto_auto.setChecked(True)

        # Toggle Automático / Propia (dólar): el candado del dólar blue
        self.btn_dolar_auto = self._boton_pill("🔒 Automático")
        self.btn_dolar_propio = self._boton_pill("🔓 Propia")
        self.btn_dolar_auto.setToolTip(
            "Usa el dólar blue que la app trae sola cada vez que se abre.")
        self.btn_dolar_propio.setToolTip(
            "Desbloquea el valor para cargar la cotización que quieras. "
            "No se pisa al abrir la app; volvé a «Automático» cuando quieras.")
        self._grupo_dolar = QButtonGroup(self)
        self._grupo_dolar.setExclusive(True)
        self._grupo_dolar.addButton(self.btn_dolar_auto, 0)
        self._grupo_dolar.addButton(self.btn_dolar_propio, 1)
        self.btn_dolar_auto.setChecked(True)

        # Fila 0: Ganancia (+toggle moneda) | Markup
        caja_ganancia, col_ganancia = self._caja()
        self.lbl_ganancia = self._lbl("Ganancia neta esperada (mensual)")
        col_ganancia.addWidget(self.lbl_ganancia)
        col_ganancia.addLayout(self._toggle(self.btn_usd, self.btn_ars))
        self.lbl_markup = self._lbl("Markup")

        # Fila 1: Dólar (+candado auto/propia) | Gasto mensual (+toggle auto/manual)
        caja_dolar, col_dolar = self._caja()
        self.lbl_dolar = self._lbl("Cotización dólar blue")
        col_dolar.addWidget(self.lbl_dolar)
        col_dolar.addLayout(self._toggle(self.btn_dolar_auto, self.btn_dolar_propio))
        caja_gasto, col_gasto = self._caja()
        self.lbl_gasto = self._lbl("Gasto mensual")
        col_gasto.addWidget(self.lbl_gasto)
        col_gasto.addLayout(self._toggle(self.btn_gasto_auto, self.btn_gasto_manual))
        self._parametros = [
            (caja_ganancia, self.input_ganancia),
            (self.lbl_markup, self._con_boton(self.input_margen, self.btn_info_markup)),
            (caja_dolar, self.input_dolar),
            (caja_gasto, self._con_boton(self.input_gasto, self.btn_info_gasto)),
        ]
        self._ubicar(2)

        root.addLayout(grid)

        self.lbl_hint_gasto = QLabel()
        self.lbl_hint_gasto.setWordWrap(True)
        root.addWidget(self.lbl_hint_gasto)

        # Conexiones
        self.btn_info_markup.clicked.connect(self.mostrar_info_markup)
        self.btn_info_gasto.clicked.connect(self.mostrar_info_gasto_mensual)

        self.input_margen.valueChanged.connect(lambda v: self.actualizar_valor_empresa(self.controller.actualizar_margen, v))
        self.input_dolar.valueChanged.connect(lambda v: self.actualizar_valor_empresa(self.controller.actualizar_dolar, v))
        self.input_ganancia.valueChanged.connect(lambda v: self.actualizar_valor_empresa(self.controller.actualizar_ganancia, v))
        self.input_gasto.valueChanged.connect(self._on_gasto_editado)

        self.btn_usd.clicked.connect(lambda: self._cambiar_moneda("USD"))
        self.btn_ars.clicked.connect(lambda: self._cambiar_moneda("ARS"))
        self.btn_dolar_auto.clicked.connect(lambda: self._usar_dolar_propio(False))
        self.btn_dolar_propio.clicked.connect(lambda: self._usar_dolar_propio(True))
        self.btn_gasto_auto.clicked.connect(lambda: self._cambiar_modo_gasto("auto"))
        self.btn_gasto_manual.clicked.connect(lambda: self._cambiar_modo_gasto("manual"))

        self.controller.valor_unidades_cambiado.connect(self._refrescar_gasto_calculado)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    # ---- constructores de estilo ----

    def _boton_info(self):
        b = QPushButton("?")
        b.setCursor(Qt.PointingHandCursor)
        return b

    def _boton_pill(self, texto):
        b = QPushButton(texto)
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        return b

    def _toggle(self, btn_a, btn_b):
        fila = QHBoxLayout()
        fila.setSpacing(0)
        fila.addWidget(btn_a)
        fila.addWidget(btn_b)
        fila.addStretch()
        return fila

    def _lbl(self, texto):
        lbl = QLabel(texto)
        lbl.setProperty("rol", "param")
        return lbl

    def _con_boton(self, input_widget, boton):
        caja = QWidget()
        fila = QHBoxLayout(caja)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(6)
        fila.addWidget(input_widget, stretch=1)
        fila.addWidget(boton)
        return caja

    @staticmethod
    def _caja():
        caja = QWidget()
        lay = QVBoxLayout(caja)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5)
        return caja, lay

    # ---- acomodo ----

    def _ubicar(self, por_renglon):
        for etiqueta, campo in self._parametros:
            self.grid.removeWidget(etiqueta)
            self.grid.removeWidget(campo)
        for i, (etiqueta, campo) in enumerate(self._parametros):
            fila, col = i // por_renglon, 2 * (i % por_renglon)
            self.grid.addWidget(etiqueta, fila, col)
            self.grid.addWidget(campo, fila, col + 1)
        self.grid.setColumnStretch(1, 1)
        self.grid.setColumnStretch(3, 1 if por_renglon == 2 else 0)
        self._por_renglon = por_renglon

    def _acomodar(self):
        """Con zoom alto, un parámetro por renglón en vez de textos cortados."""
        etiquetas = [e.sizeHint().width() for e, _campo in self._parametros]
        campos = [c.sizeHint().width() for _etiqueta, c in self._parametros]
        necesario = (max(etiquetas[::2]) + max(campos[::2]) + max(etiquetas[1::2])
                     + max(campos[1::2]) + 3 * self.grid.horizontalSpacing())
        margenes = self.layout().contentsMargins()
        disponible = self.width() - margenes.left() - margenes.right()
        por_renglon = 2 if necesario <= disponible else 1
        if por_renglon != self._por_renglon:
            self._ubicar(por_renglon)

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._acomodar()

    def event(self, evento):
        resultado = super().event(evento)
        if evento.type() == QEvent.LayoutRequest:
            self._acomodar()
        return resultado

    # ---- tema ----

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #PanelParametros {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 14px;
            }}
        """)
        self.lbl_icono_titulo.setStyleSheet(f"font-size: {escala.px(16)}px; background: transparent;")
        self.titulo.setStyleSheet(f"font-size: {escala.px(15)}px; font-weight: 700; color: {c['texto']};")

        for lbl in (self.lbl_ganancia, self.lbl_markup, self.lbl_dolar, self.lbl_gasto):
            lbl.setStyleSheet(f"color: {c['texto']}; font-size: {escala.px(13)}px; font-weight: 600;")

        estilo_input = f"""
            QDoubleSpinBox {{
                border: 1px solid {c['borde']};
                border-radius: 9px;
                padding: 8px 11px;
                background: {c['input_bg']};
                color: {c['texto']};
                font-size: {escala.px(13)}px;
                min-height: 20px;
            }}
            QDoubleSpinBox:focus {{ border: 1px solid {c['primario']}; }}
            QDoubleSpinBox:read-only {{ background: {c['superficie_alt']}; color: {c['texto_sec']}; }}
        """
        for sp in (self.input_ganancia, self.input_dolar, self.input_gasto, self.input_margen):
            sp.setStyleSheet(estilo_input)

        lado = escala.px(26)
        for boton in (self.btn_info_markup, self.btn_info_gasto):
            boton.setFixedSize(lado, lado)
        for boton in (self.btn_usd, self.btn_ars, self.btn_gasto_auto, self.btn_gasto_manual,
                      self.btn_dolar_auto, self.btn_dolar_propio):
            boton.setFixedHeight(escala.px(32))
        estilo_info = f"""
            QPushButton {{
                font-size: {escala.px(13)}px;
                border: 1px solid {c['borde']};
                border-radius: {lado // 2}px;
                background: {c['superficie']};
                color: {c['primario']};
                font-weight: 700;
                padding: 0;
            }}
            QPushButton:hover {{ background: {c['primario_suave']}; }}
        """
        self.btn_info_markup.setStyleSheet(estilo_info)
        self.btn_info_gasto.setStyleSheet(estilo_info)

        self._estilizar_toggle(self.btn_usd, self.btn_ars)
        self._estilizar_toggle(self.btn_gasto_auto, self.btn_gasto_manual)
        self._estilizar_toggle(self.btn_dolar_auto, self.btn_dolar_propio)

        self.lbl_hint_gasto.setStyleSheet(f"color: {c['texto_sec']}; font-size: {escala.px(11)}px;")
        self._actualizar_hint_gasto()

    def _estilizar_toggle(self, btn_izq, btn_der):
        c = tema.c
        base = f"""
            QPushButton {{
                border: 1px solid {c['borde']};
                padding: 4px 12px;
                font-size: {escala.px(12)}px;
                font-weight: 600;
                background: {c['superficie']};
                color: {c['texto_sec']};
            }}
            QPushButton:checked {{
                background: {c['primario']};
                color: {c['sobre_primario']};
                border-color: {c['primario']};
            }}
            QPushButton:hover:!checked {{ background: {c['hover']}; }}
        """
        btn_izq.setStyleSheet(base + "QPushButton { border-radius: 8px 0 0 8px; border-right: none; }")
        btn_der.setStyleSheet(base + "QPushButton { border-radius: 0 8px 8px 0; }")

    # ---- refresco de datos ----

    def refrescar(self, empresa):
        self.empresa = empresa
        if not empresa:
            return

        for sp in (self.input_margen, self.input_gasto, self.input_dolar, self.input_ganancia):
            sp.blockSignals(True)

        self.input_margen.setValue(empresa.margen)
        self.input_ganancia.setValue(empresa.rent_neta_deseada_mensual)
        self.input_gasto.setValue(empresa.gasto_mensual())
        self.input_dolar.setValue(getattr(empresa, "cotizacion_dolar", 0.0))
        self._bloquear_dolar(empresa)

        moneda = getattr(empresa, "moneda_ganancia", "USD")
        self._aplicar_moneda_ui(moneda)
        modo_gasto = getattr(empresa, "modo_gasto_mensual", "auto")
        self._aplicar_modo_gasto_ui(modo_gasto)

        for sp in (self.input_margen, self.input_gasto, self.input_dolar, self.input_ganancia):
            sp.blockSignals(False)

    def _bloquear_dolar(self, empresa):
        """
        Por defecto se usa el dólar blue que se trae solo al abrir la app, con
        candado. «Propia» lo desbloquea para cargar otra cotización.
        """
        propio = empresa.dolar_propio
        for btn, marcado in ((self.btn_dolar_auto, not propio),
                             (self.btn_dolar_propio, propio)):
            btn.blockSignals(True)
            btn.setChecked(marcado)
            btn.blockSignals(False)
        bloqueado = empresa.es_externo("dolar")
        self.input_dolar.setReadOnly(bloqueado)
        self.input_dolar.setFocusPolicy(Qt.NoFocus if bloqueado else Qt.StrongFocus)
        origen = empresa.origen_externo.get("dolar")
        automatico = empresa.dolar_automatico
        if propio:
            tooltip = "Cotización propia: no se pisa al abrir la app."
            if automatico is not None:
                tooltip += f" El dólar blue de hoy es $ {formatear_monto(automatico)}."
        elif origen:
            tooltip = origen.describir() + ". Se actualiza solo cada vez que se abre la app."
        else:
            tooltip = ("Todavía no se pudo traer el dólar blue (¿sin internet?): "
                       "podés cargarlo a mano mientras tanto.")
        self.input_dolar.setToolTip(tooltip)
        self.lbl_dolar.setToolTip(tooltip)

    def _usar_dolar_propio(self, propio):
        if not self.empresa:
            return
        self.controller.usar_dolar_propio(self.empresa, propio)
        self.input_dolar.blockSignals(True)
        self.input_dolar.setValue(self.empresa.cotizacion_dolar)
        self.input_dolar.blockSignals(False)
        self._bloquear_dolar(self.empresa)
        if propio:
            self.input_dolar.setFocus()
            self.input_dolar.selectAll()

    def _cambiar_moneda(self, moneda):
        if not self.empresa:
            return
        self._aplicar_moneda_ui(moneda)
        self.controller.actualizar_moneda_ganancia(self.empresa, moneda)

    def _aplicar_moneda_ui(self, moneda):
        self.btn_usd.blockSignals(True)
        self.btn_ars.blockSignals(True)
        if moneda == "ARS":
            self.btn_ars.setChecked(True)
            self.input_ganancia.setPrefix("$ ")
        else:
            self.btn_usd.setChecked(True)
            self.input_ganancia.setPrefix("US$ ")
        self.btn_usd.blockSignals(False)
        self.btn_ars.blockSignals(False)

    def _cambiar_modo_gasto(self, modo):
        if not self.empresa:
            return
        self.controller.actualizar_modo_gasto_mensual(self.empresa, modo)
        self._aplicar_modo_gasto_ui(modo)

    def _aplicar_modo_gasto_ui(self, modo):
        manual = modo == "manual"
        self.btn_gasto_auto.blockSignals(True)
        self.btn_gasto_manual.blockSignals(True)
        self.btn_gasto_manual.setChecked(manual)
        self.btn_gasto_auto.setChecked(not manual)
        self.btn_gasto_auto.blockSignals(False)
        self.btn_gasto_manual.blockSignals(False)

        self.input_gasto.setReadOnly(not manual)
        self.input_gasto.blockSignals(True)
        if self.empresa:
            self.input_gasto.setValue(self.empresa.gasto_mensual())
        self.input_gasto.blockSignals(False)
        self.input_gasto.setStyleSheet(self.input_gasto.styleSheet())  # refrescar estado :read-only
        self._actualizar_hint_gasto()

    def _on_gasto_editado(self, valor):
        # Sólo persiste cuando el modo es manual (en auto el input es read-only).
        if self.empresa and getattr(self.empresa, "modo_gasto_mensual", "auto") == "manual":
            self.controller.actualizar_gasto_mensual_manual(self.empresa, valor)

    def _actualizar_hint_gasto(self):
        anterior = anio_anterior_de(self.empresa)
        modo = getattr(self.empresa, "modo_gasto_mensual", "auto") if self.empresa else "auto"
        if modo == "manual":
            texto = "✎ Modo manual: escribí el gasto mensual que quieras usar en la proyección."
        else:
            texto = (f"Automático: se calcula con el total de gastos de noviembre "
                     f"de {anterior} (pestaña «Gastos estructura»).")
        self.lbl_hint_gasto.setText(texto)

    def _refrescar_gasto_calculado(self):
        """Mantiene sincronizado el gasto mensual (sólo en modo automático)."""
        if not self.empresa or getattr(self.empresa, "modo_gasto_mensual", "auto") != "auto":
            return
        self.input_gasto.blockSignals(True)
        self.input_gasto.setValue(self.empresa.gasto_mensual())
        self.input_gasto.blockSignals(False)

    def obtener_empresa_actual(self):
        return self.empresa

    def actualizar_valor_empresa(self, metodo_controller, valor):
        if self.empresa:
            metodo_controller(self.empresa, valor)

    def mostrar_info_markup(self):
        # Parentar a la ventana principal: este panel tiene stylesheet propio y el
        # diálogo lo heredaría (quedaría con fondo negro en modo claro).
        QMessageBox.information(
            self.window(), "¿Qué es el markup?",
            "El markup es el porcentaje que se le suma al costo para definir el "
            "precio de venta.\n\nEjemplo: costo $100 + markup 50% → precio $150."
        )

    def mostrar_info_gasto_mensual(self):
        anterior = anio_anterior_de(self.empresa)
        QMessageBox.information(
            self.window(), "Gasto mensual",
            "Podés elegir cómo se define:\n\n"
            "•  AUTOMÁTICO: se toma el total de los gastos de la estructura del mes "
            f"de noviembre de {anterior}. Si cambiás esos gastos, se actualiza solo.\n\n"
            "•  MANUAL: escribís vos el valor que quieras usar en la proyección."
        )
