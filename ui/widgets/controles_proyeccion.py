"""Los dos paneles de inflacion: el de la proyeccion y el del presupuesto real."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QVBoxLayout,
)

from helpers.calendario import MESES_DEL_ANIO, anio_anterior_de, anio_de
from ui.helpers.escala import escala
from ui.helpers.formato import formatear_porcentaje
from ui.helpers.tema import tema
from ui.widgets.panel_inflacion import (
    CASILLERO_DIC_ANTERIOR, PanelInflacionMensual,
)

MODO_CALCULADA = "calculada"
MODO_MANUAL = "manual"
MODO_CONSULTORA = "consultora"
PREFIJO_CONSULTORA = MODO_CONSULTORA + ":"


def _origen(empresa, clave):
    """Origen del valor si vino de afuera y no se puede editar; si no, None."""
    if empresa is None or not empresa.es_externo(clave):
        return None
    return empresa.origen_externo[clave]


AVISO_DATOS_EXTERNOS = ("🔒 Los meses con candado vienen del INDEC o de la consultora "
                        "y se actualizan solos.")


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
        self.combo_modo.addItem("Calculada (pestaña Inflación del Rubro)", MODO_CALCULADA)
        self.combo_modo.addItem("Valor manual", MODO_MANUAL)
        self.combo_modo.currentIndexChanged.connect(self._cambio_modo)

        self.spin_manual = QDoubleSpinBox()
        self.spin_manual.setRange(-100.0, 10000.0)
        self.spin_manual.setDecimals(2)
        self.spin_manual.setSuffix(" %")
        self.spin_manual.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.spin_manual.editingFinished.connect(self._cambio_manual)

        self.lbl_calculada = QLabel("0.00 %")
        return [self.lbl_rubro, self.combo_modo, self.spin_manual, self.lbl_calculada]

    def aplicar_tema_propio(self):
        c = tema.c
        px = escala.px
        self.lbl_rubro.setStyleSheet(
            f"font-weight: 600; font-size: {px(12)}px; color: {c['texto']};")
        self.combo_modo.setStyleSheet(f"font-size: {px(12)}px;")
        self.spin_manual.setStyleSheet(f"font-size: {px(12)}px;")
        self.spin_manual.setFixedWidth(max(100, px(120)))
        self.lbl_calculada.setStyleSheet(
            f"color: {c['primario']}; font-weight: 700; font-size: {escala.px(14)}px; "
            f"background: {c['primario_suave']}; border-radius: 7px; padding: 4px 10px;")

    # ---------------------------------- datos ----------------------------------

    def titulo(self):
        return f"Proyección económica {anio_de(self.empresa)}"

    def leyenda(self):
        texto = (f"Inflación mensual  —  {anio_anterior_de(self.empresa)} / {anio_de(self.empresa)}\n"
                 "(diciembre del año anterior arranca la proyección de enero)")
        if any(self.origen_de(i) for i in range(MESES_DEL_ANIO + 1)):
            texto += "\n" + AVISO_DATOS_EXTERNOS
        return texto

    def origen_de(self, indice):
        return _origen(self.empresa, ("proyectada", indice))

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
        # Las opciones de la consultora dependen de lo que trajo su planilla: se
        # rearman en cada refresco. El dato es "consultora:<rubro>" (un texto:
        # QVariant no conserva las tuplas y findData no las encontraba).
        while self.combo_modo.count() > 2:
            self.combo_modo.removeItem(2)
        rubros = list(self.controller.rubros_consultora())
        elegido = empresa.rubro_actividad
        if empresa.modo_inflacion_rubro == MODO_CONSULTORA and elegido and elegido not in rubros:
            rubros.append(elegido)   # sin conexion y sin copia: se muestra igual
        for rubro in rubros:
            self.combo_modo.addItem(f"Consultora: {rubro}", PREFIJO_CONSULTORA + rubro)
        if empresa.modo_inflacion_rubro == MODO_CONSULTORA:
            indice = self.combo_modo.findData(PREFIJO_CONSULTORA + elegido)
        else:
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
            return
        if self.empresa.modo_inflacion_rubro == MODO_CONSULTORA:
            efectiva = self.empresa.inflacion_rubro_consultora
            origen = self.empresa.origen_externo.get("rubro")
            anio = self.empresa.anio_inflacion_rubro_consultora
            tooltip = (f"Inflación del rubro {self.empresa.rubro_actividad}"
                       + (f" ({anio})" if anio else "")
                       + ", cargada por la consultora. ")
            tooltip += (origen.describir() + "." if origen
                        else "Sin dato nuevo: se usa el último que se trajo.")
            self.lbl_calculada.setToolTip(tooltip)
            texto = formatear_porcentaje(efectiva, decimales=2).replace("%", " %")
            self.lbl_calculada.setText("🔒 " + texto)
        else:
            efectiva = self.controller.obtener_inflacion_rubro_calculada(self.empresa)
            self.lbl_calculada.setToolTip("Calculada en la pestaña Inflación del Rubro.")
            self.lbl_calculada.setText(formatear_porcentaje(efectiva, decimales=2).replace("%", " %"))


    def _cambio_modo(self):
        if self.empresa is None:
            return
        dato = self.combo_modo.currentData()
        if dato.startswith(PREFIJO_CONSULTORA):
            self.controller.elegir_rubro_consultora(
                self.empresa, dato[len(PREFIJO_CONSULTORA):])
        else:
            self.controller.actualizar_modo_inflacion_rubro(self.empresa, dato)
        self._actualizar_visibilidad()
        self.notificar_cambio()

    def _cambio_manual(self):
        if self.empresa is None:
            return
        self.controller.actualizar_inflacion_rubro_manual(
            self.empresa, self.spin_manual.value())
        self.notificar_cambio()


class _SinPublicar:
    """Casillero bloqueado que todavia no tiene dato oficial."""

    @staticmethod
    def describir():
        return ("Todavía no hay dato oficial de este mes: se usa la inflación "
                "proyectada hasta que el INDEC lo publique")


_SIN_PUBLICAR = _SinPublicar()


class SeccionInflacionReal(PanelInflacionMensual):
    """
    Panel de la tab «Presupuesto Real»: la inflacion mes a mes REAL.

    Muestra la PROYECTADA en gris; cuando el usuario carga la real de un mes, ese
    valor pasa a ROJO y con el se recalculan los valores proyectados (grises) de
    las tablas. No incluye la inflacion del rubro: esa se define en Proyeccion.
    """

    ICONO = "📊"

    def titulo(self):
        return f"Proyección vs realidad {anio_de(self.empresa)}"

    def leyenda(self):
        if self.empresa is not None and not self.empresa.edicion_externa_permitida:
            return (f"Inflación mensual real (IPC INDEC) — {anio_anterior_de(self.empresa)} / {anio_de(self.empresa)}\n"
                    "En gris la proyectada; en rojo la real, que llega sola cuando el "
                    "INDEC la publica (o la carga la consultora) y recalcula las tablas.")
        return (f"Inflación mensual real — {anio_anterior_de(self.empresa)} / {anio_de(self.empresa)}\n"
                "En gris la proyectada; escribí la real de un mes y queda en rojo "
                "(con ella se recalculan los valores proyectados de las tablas).")

    def origen_de(self, indice):
        origen = _origen(self.empresa, ("real", indice))
        if origen is None and self.empresa is not None \
                and not self.empresa.edicion_externa_permitida:
            # La inflacion real no la carga el cliente: los meses que todavia no
            # publico el INDEC tambien quedan bloqueados (pedido de la contadora).
            return _SIN_PUBLICAR
        return origen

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

    def texto_resumen(self, valores):
        cargados = sum(1 for es_real in getattr(self, "_es_real", [])[1:] if es_real)
        if not cargados:
            return "Sin inflación real cargada (se usa la proyectada)"
        return f"Inflación real cargada en {cargados} de 12 meses"
