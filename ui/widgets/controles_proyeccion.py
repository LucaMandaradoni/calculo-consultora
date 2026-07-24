"""Los dos paneles de inflacion: el de la proyeccion y el del presupuesto real."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout,
)

from helpers.calendario import MESES_DEL_ANIO, anio_actual, anio_pasado
from ui.helpers.escala import escala
from ui.helpers.formato import formatear_porcentaje
from ui.helpers.tema import tema
from ui.widgets.panel_inflacion import (
    CASILLERO_DIC_ANTERIOR, PanelInflacionMensual,
)

MODO_CALCULADA = "calculada"
MODO_MANUAL = "manual"


class SeccionControlesProyeccion(PanelInflacionMensual):
    """
    Panel de la tab de proyeccion: modo de inflacion del rubro
    (calculada / manual) mas la inflacion mensual de trece meses.
    """

    ICONO = "📈"
    MARGENES = (16, 10, 16, 12)
    ESPACIADO = 8

    # ------------------------------- estructura -------------------------------

    def widgets_del_encabezado(self):
        """El selector de inflacion del rubro va en la misma linea del titulo,
        para no gastar alto de pantalla."""
        self.lbl_rubro = QLabel("Inflación del rubro:")
        self.combo_modo = QComboBox()
        self.combo_modo.addItem("Calcular desde la pestaña «Inflación del Rubro»", MODO_CALCULADA)
        self.combo_modo.addItem("Ingresar un valor manual", MODO_MANUAL)
        self.combo_modo.setFixedWidth(330)
        self.combo_modo.currentIndexChanged.connect(self._cambio_modo)

        self.spin_manual = QDoubleSpinBox()
        self.spin_manual.setRange(-100.0, 10000.0)
        self.spin_manual.setDecimals(2)
        self.spin_manual.setSuffix(" %")
        self.spin_manual.setFixedWidth(120)
        self.spin_manual.editingFinished.connect(self._cambio_manual)

        self.lbl_calculada = QLabel("0.00 %")
        return [self.lbl_rubro, self.combo_modo, self.spin_manual, self.lbl_calculada]

    def _armar_cuerpo(self):
        """A la izquierda las tarjetas; a la derecha la tarjeta «¿Sabías que?»."""
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(16)

        izquierda = QVBoxLayout()
        izquierda.setSpacing(6)
        izquierda.addWidget(self.lbl_infl)
        izquierda.addWidget(self.contenedor_de_tarjetas())
        # La tarjeta «¿Sabías que?» es más alta a zoom alto y estira esta columna:
        # el stretch manda el espacio sobrante ABAJO, así la leyenda y las tarjetas
        # quedan arriba (alineadas con el tope de la tarjeta) y no separadas por un hueco.
        izquierda.addStretch()

        cuerpo.addLayout(izquierda, stretch=1)
        cuerpo.addWidget(self._crear_sabias_que(), alignment=Qt.AlignTop)
        self.root.addLayout(cuerpo)

    def _crear_sabias_que(self):
        self.card_sabias = QFrame()
        self.card_sabias.setObjectName("CardSabias")
        self.card_sabias.setFixedWidth(250)
        lay = QVBoxLayout(self.card_sabias)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)

        fila = QHBoxLayout()
        fila.setSpacing(7)
        self.sabias_icono = QLabel("💡")
        self.sabias_titulo = QLabel("¿Sabías que?")
        fila.addWidget(self.sabias_icono)
        fila.addWidget(self.sabias_titulo)
        fila.addStretch()
        lay.addLayout(fila)

        self.sabias_texto = QLabel()
        self.sabias_texto.setWordWrap(True)
        lay.addWidget(self.sabias_texto)
        return self.card_sabias

    def aplicar_tema_propio(self):
        c = tema.c
        self.lbl_rubro.setStyleSheet(f"font-weight: 600; color: {c['texto']};")
        self.lbl_calculada.setStyleSheet(
            f"color: {c['primario']}; font-weight: 700; font-size: {escala.px(14)}px; "
            f"background: {c['primario_suave']}; border-radius: 7px; padding: 4px 10px;")
        self.card_sabias.setStyleSheet(f"""
            #CardSabias {{ background: {c['superficie_alt']}; border: 1px solid {c['borde']};
                border-radius: 12px; }}
        """)
        self.sabias_icono.setStyleSheet(f"font-size: {escala.px(15)}px; background: transparent;")
        self.sabias_titulo.setStyleSheet(
            f"color: {c['texto']}; font-weight: 700; font-size: {escala.px(13)}px; background: transparent;")
        self.sabias_texto.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(12)}px; background: transparent;")

    # ---------------------------------- datos ----------------------------------

    def titulo(self):
        return f"Proyección económica {anio_actual()}"

    def leyenda(self):
        return (f"Inflación mensual  —  {anio_pasado()} / {anio_actual()}\n"
                "(diciembre del año anterior arranca la proyección de enero)")

    def valores_de(self, empresa):
        inflaciones = empresa.inflaciones_mensuales or []
        return [empresa.inflacion_dic_anterior] + [
            inflaciones[mes] if mes < len(inflaciones) else 0.0
            for mes in range(MESES_DEL_ANIO)
        ]

    def guardar_mes(self, indice, valor):
        if indice == CASILLERO_DIC_ANTERIOR:
            self.controller.actualizar_inflacion_dic_anterior(self.empresa, valor)
        else:
            self.controller.actualizar_inflacion_mensual(self.empresa, indice - 1, valor)

    def refrescar(self, empresa):
        super().refrescar(empresa)
        if empresa is None:
            return
        self._sincronizar_controles_del_rubro(empresa)
        self._actualizar_visibilidad()

    def al_editar_mes(self):
        self._actualizar_visibilidad()

    def _sincronizar_controles_del_rubro(self, empresa):
        self.combo_modo.blockSignals(True)
        self.spin_manual.blockSignals(True)
        indice = self.combo_modo.findData(empresa.modo_inflacion_rubro)
        if indice >= 0:
            self.combo_modo.setCurrentIndex(indice)
        self.spin_manual.setValue(empresa.inflacion_rubro_manual)
        self.combo_modo.blockSignals(False)
        self.spin_manual.blockSignals(False)

    def _actualizar_visibilidad(self):
        """Se muestra el spin (manual) o la etiqueta (calculada), nunca los dos."""
        if self.empresa is None:
            return
        es_manual = self.empresa.modo_inflacion_rubro == MODO_MANUAL
        self.spin_manual.setVisible(es_manual)
        self.lbl_calculada.setVisible(not es_manual)

        if es_manual:
            efectiva = self.empresa.inflacion_rubro_manual
        else:
            efectiva = self.controller.obtener_inflacion_rubro_calculada(self.empresa)
            self.lbl_calculada.setText(formatear_porcentaje(efectiva, decimales=2).replace("%", " %"))

        self.sabias_texto.setText(
            f"La inflación del rubro estimada para {anio_actual()} es de "
            f"{efectiva:.2f} %.\n\nRevisá periódicamente este valor para mantener "
            "tus proyecciones actualizadas.")

    def _cambio_modo(self):
        if self.empresa is None:
            return
        self.controller.actualizar_modo_inflacion_rubro(
            self.empresa, self.combo_modo.currentData())
        self._actualizar_visibilidad()
        self.notificar_cambio()

    def _cambio_manual(self):
        if self.empresa is None:
            return
        self.controller.actualizar_inflacion_rubro_manual(
            self.empresa, self.spin_manual.value())
        self.notificar_cambio()


class SeccionInflacionReal(PanelInflacionMensual):
    """
    Panel de la tab «Presupuesto Real»: la inflacion mes a mes REAL.

    Muestra la PROYECTADA en gris; cuando el usuario carga la real de un mes, ese
    valor pasa a ROJO y con el se recalculan los valores proyectados (grises) de
    las tablas. No incluye la inflacion del rubro: esa se define en Proyeccion.
    """

    ICONO = "📊"

    def titulo(self):
        return f"Proyección vs realidad {anio_actual()}"

    def leyenda(self):
        return (f"Inflación mensual real — {anio_pasado()} / {anio_actual()}\n"
                "En gris la proyectada; escribí la real de un mes y queda en rojo "
                "(con ella se recalculan los valores proyectados de las tablas).")

    def _estado(self, empresa):
        """(valores efectivos, flags de 'es un dato real') para los 13 casilleros."""
        efectivas = empresa.inflaciones_mensuales_reales_efectivas()
        reales = empresa.inflaciones_mensuales_reales or [None] * MESES_DEL_ANIO

        dic_real = empresa.inflacion_dic_anterior_real
        dic_valor = dic_real if dic_real is not None else empresa.inflacion_dic_anterior

        valores = [dic_valor] + list(efectivas)
        es_real = [dic_real is not None] + [
            (reales[mes] is not None if mes < len(reales) else False)
            for mes in range(MESES_DEL_ANIO)
        ]
        return valores, es_real

    def valores_de(self, empresa):
        valores, self._es_real = self._estado(empresa)
        return valores

    def rol_color_de(self, indice):
        # Rojo si el mes tiene inflacion real cargada; gris si es la proyectada.
        return "peligro" if self._es_real[indice] else "texto_ter"

    def guardar_mes(self, indice, valor):
        """Un 0 (o vacio) BORRA el dato real: el mes vuelve a mostrar la proyeccion."""
        nuevo = None if valor == 0 else valor
        if indice == CASILLERO_DIC_ANTERIOR:
            self.controller.actualizar_inflacion_dic_anterior_real(self.empresa, nuevo)
        else:
            self.controller.actualizar_inflacion_mensual_real(self.empresa, indice - 1, nuevo)

    def al_editar_mes(self):
        # Repinta: un mes recien borrado tiene que volver a gris.
        self.poblar_meses(self.empresa)
