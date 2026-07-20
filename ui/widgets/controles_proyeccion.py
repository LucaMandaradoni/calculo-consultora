import datetime

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QRectF
from PySide6.QtGui import QColor, QBrush, QPainter
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QDoubleSpinBox,
    QTableView,
    QHeaderView,
    QFrame,
    QAbstractItemView,
)

from ui.helpers.tema import tema

_ANO_ACTUAL = datetime.date.today().year
_ANO_ANTERIOR = _ANO_ACTUAL - 1

from helpers.helper import*

_MESES_CORTOS = MESES_NOMBRES


class _BarraMini(QWidget):
    """Barra horizontal chica: visualiza el valor de un mes respecto del máximo."""

    def __init__(self):
        super().__init__()
        self._ratio = 0.0
        self._color = "#6d5df6"
        self._track = "#e8eaf3"
        self.setFixedHeight(6)
        self.setMinimumWidth(20)

    def set_ratio(self, r):
        self._ratio = max(0.0, min(1.0, r))
        self.update()

    def set_colores(self, color, track):
        self._color, self._track = color, track
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        w, h = self.width(), self.height()
        r = h / 2
        p.setBrush(QColor(self._track))
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)
        if self._ratio > 0:
            fw = max(h, w * self._ratio)
            p.setBrush(QColor(self._color))
            p.drawRoundedRect(QRectF(0, 0, fw, h), r, r)
        p.end()


class TarjetaMes(QFrame):
    """Tarjeta de un mes: nombre + % editable + mini-barra visual."""

    def __init__(self, on_editar):
        super().__init__()
        self.setObjectName("TarjetaMes")
        # Rol de color del valor dentro de la paleta del tema. En Presupuesto Real
        # se usa "texto_ter" (proyectado, gris) o "peligro" (real cargado, rojo).
        self._rol_color = "primario"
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
        self.spin.editingFinished.connect(lambda: on_editar(self.spin.value()))

        self.barra = _BarraMini()

        lay.addWidget(self.lbl_mes)
        lay.addWidget(self.spin)
        lay.addWidget(self.barra)

    def set_mes(self, texto):
        self.lbl_mes.setText(texto)

    def set_valor(self, v):
        self.spin.blockSignals(True)
        self.spin.setValue(v)
        self.spin.blockSignals(False)

    def set_ratio(self, r):
        self.barra.set_ratio(r)

    def set_rol_color(self, rol):
        """Cambia el color del valor (rol de la paleta) y re-aplica el estilo."""
        self._rol_color = rol
        self.aplicar_tema()

    def aplicar_tema(self):
        c = tema.c
        color = c.get(self._rol_color, c["primario"])
        self.setStyleSheet(f"""
            #TarjetaMes {{ background: {c['superficie_alt']}; border: 1px solid {c['borde']};
                border-radius: 10px; }}
        """)
        self.lbl_mes.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: 10px; font-weight: 700; "
            f"letter-spacing: 0.5px; background: transparent; border: none;"
        )
        self.spin.setStyleSheet(
            f"QDoubleSpinBox {{ border: none; background: transparent; color: {color}; "
            f"font-size: 14px; font-weight: 700; padding: 0; }}"
        )
        self.barra.set_colores(color, c["borde"])

# Los 13 encabezados (Dic año anterior → Ene…Nov → Dic año actual) se construyen
# dinámicamente a partir del año base de la empresa en TablaInflacionMensualModel._headers.


class TablaInflacionMensualModel(QAbstractTableModel):
    """
    Una fila × 13 columnas (Dic año anterior → Ene…Nov → Dic año actual).
    Col 0 = diciembre del año anterior (semilla para enero proyectado),
    col 1–12 = Ene…Dic. Toda la fila es editable.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

    def actualizar_datos(self, empresa):
        self.beginResetModel()
        self.empresa = empresa
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 1

    def columnCount(self, parent=QModelIndex()):
        return 13

    def _valor_mensual(self, col):
        if self.empresa is None:
            return 0.0
        if col == 0:
            return self.empresa.inflacion_dic_anterior
        infl = self.empresa.inflaciones_mensuales or [0.0] * 12
        idx = col - 1
        return infl[idx] if idx < len(infl) else 0.0

    def data(self, index, role):
        if not index.isValid() or self.empresa is None:
            return None

        col = index.column()
        valor = self._valor_mensual(col)

        if role == Qt.DisplayRole:
            return f"{valor:.2f}%"

        if role == Qt.EditRole:
            return valor

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.ForegroundRole and valor:
            return QBrush(QColor(tema.c["primario"]))

        return None

    def _headers(self):
        """Encabezados [Dic {anterior}, Ene..Nov, Dic {anio}] según el año base."""
        anio = datetime.date.today().year   # año en curso (real, del SO)
        return [f"Dic {anio - 1}"] + _MESES_CORTOS + [f"Dic {anio}"]

    def headerData(self, section, orientation, role):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self._headers()[section]
        return None

    def flags(self, index):
        if self.empresa is None:
            return Qt.ItemIsEnabled
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

    def setData(self, index, value, role=Qt.EditRole):
        if role != Qt.EditRole or self.empresa is None:
            return False
        try:
            valor = float(str(value).replace(",", ".").replace("%", "").strip())
        except ValueError:
            return False

        col = index.column()
        if col == 0:
            self.controller.actualizar_inflacion_dic_anterior(self.empresa, valor)
        else:
            self.controller.actualizar_inflacion_mensual(self.empresa, col - 1, valor)

        self.dataChanged.emit(index, index, [Qt.DisplayRole])
        return True


class SeccionControlesProyeccion(QFrame):
    """
    Panel superior de la tab de proyección: modo de inflación del rubro
    (calculada / manual) + tabla de inflación mensual de 13 meses.
    """

    def __init__(self, controller, on_cambio=None):
        super().__init__()
        self.controller = controller
        self.on_cambio = on_cambio
        self.empresa = None

        self.setObjectName("PanelControles")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(12)

        # --- Título: 📈 Proyección económica {año} ---
        fila_titulo = QHBoxLayout()
        fila_titulo.setSpacing(9)
        self.lbl_icono_titulo = QLabel("📈")
        self.lbl_titulo = QLabel(f"Proyección económica {_ANO_ACTUAL}")
        fila_titulo.addWidget(self.lbl_icono_titulo)
        fila_titulo.addWidget(self.lbl_titulo)
        fila_titulo.addStretch()
        root.addLayout(fila_titulo)

        # --- Fila: modo de inflación del rubro ---
        fila_rubro = QHBoxLayout()
        fila_rubro.setSpacing(10)

        self.lbl_rubro = QLabel("Inflación del rubro:")

        self.combo_modo = QComboBox()
        self.combo_modo.addItem("Calcular desde la pestaña «Inflación del Rubro»", "calculada")
        self.combo_modo.addItem("Ingresar un valor manual", "manual")
        self.combo_modo.setFixedWidth(330)

        self.spin_manual = QDoubleSpinBox()
        self.spin_manual.setRange(-100.0, 10000.0)
        self.spin_manual.setDecimals(2)
        self.spin_manual.setSuffix(" %")
        self.spin_manual.setFixedWidth(120)

        self.lbl_calculada = QLabel("0.00 %")

        fila_rubro.addWidget(self.lbl_rubro)
        fila_rubro.addWidget(self.combo_modo)
        fila_rubro.addWidget(self.spin_manual)
        fila_rubro.addWidget(self.lbl_calculada)
        fila_rubro.addStretch()

        # --- Cuerpo: [izquierda: label + tarjetas de mes]  [derecha: ¿Sabías que?] ---
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(16)

        izq = QVBoxLayout()
        izq.setSpacing(8)
        izq.addLayout(fila_rubro)

        self.lbl_infl = QLabel()
        self.lbl_infl.setWordWrap(True)
        izq.addWidget(self.lbl_infl)

        # Fila de 13 tarjetas de mes (Dic año anterior + Ene..Dic)
        cont_meses = QWidget()
        fila_meses = QHBoxLayout(cont_meses)
        fila_meses.setContentsMargins(0, 2, 0, 0)
        fila_meses.setSpacing(6)
        self.tarjetas = []
        for i in range(13):
            t = TarjetaMes(on_editar=lambda v, idx=i: self._editar_mes(idx, v))
            self.tarjetas.append(t)
            fila_meses.addWidget(t, stretch=1)
        izq.addWidget(cont_meses)
        izq.addStretch()

        cuerpo.addLayout(izq, stretch=1)
        cuerpo.addWidget(self._crear_sabias_que())
        root.addLayout(cuerpo)

        # Conexiones
        self.combo_modo.currentIndexChanged.connect(self._cambio_modo)
        self.spin_manual.editingFinished.connect(self._cambio_manual)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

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
        lay.addStretch()
        return self.card_sabias

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #PanelControles {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.lbl_icono_titulo.setStyleSheet("font-size: 17px; background: transparent;")
        self.lbl_titulo.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {c['texto']};")
        self.lbl_rubro.setStyleSheet(f"font-weight: 600; color: {c['texto']};")
        self.lbl_calculada.setStyleSheet(
            f"color: {c['primario']}; font-weight: 700; font-size: 14px; "
            f"background: {c['primario_suave']}; border-radius: 7px; padding: 4px 10px;"
        )
        self.lbl_infl.setStyleSheet(f"color: {c['texto_sec']}; font-size: 12px; font-weight: 600;")
        for t in self.tarjetas:
            t.aplicar_tema()

        self.card_sabias.setStyleSheet(f"""
            #CardSabias {{ background: {c['superficie_alt']}; border: 1px solid {c['borde']};
                border-radius: 12px; }}
        """)
        self.sabias_icono.setStyleSheet("font-size: 15px; background: transparent;")
        self.sabias_titulo.setStyleSheet(f"color: {c['texto']}; font-weight: 700; font-size: 13px; background: transparent;")
        self.sabias_texto.setStyleSheet(f"color: {c['texto_sec']}; font-size: 12px; background: transparent;")

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return

        anio = datetime.date.today().year
        self.lbl_titulo.setText(f"Proyección económica {anio}")

        self.combo_modo.blockSignals(True)
        self.spin_manual.blockSignals(True)
        idx = self.combo_modo.findData(empresa.modo_inflacion_rubro)
        if idx >= 0:
            self.combo_modo.setCurrentIndex(idx)
        self.spin_manual.setValue(empresa.inflacion_rubro_manual)
        self.combo_modo.blockSignals(False)
        self.spin_manual.blockSignals(False)

        self.lbl_infl.setText(
            f"Inflación mensual  —  {anio - 1} / {anio}\n"
            f"(diciembre del año anterior arranca la proyección de enero)"
        )

        self._poblar_meses(empresa)
        self._actualizar_visibilidad()

    def _poblar_meses(self, empresa):
        anterior = datetime.date.today().year - 1
        etiquetas = [f"DIC {anterior}"] + [m.upper() for m in _MESES_CORTOS]
        infl = (empresa.inflaciones_mensuales or [0.0] * 12)
        valores = [getattr(empresa, "inflacion_dic_anterior", 0.0)] + [
            infl[i] if i < len(infl) else 0.0 for i in range(12)
        ]
        for tarjeta, etiqueta, valor in zip(self.tarjetas, etiquetas, valores):
            tarjeta.set_mes(etiqueta)
            tarjeta.set_valor(valor)
        self._refrescar_barras()

    def _refrescar_barras(self):
        valores = [t.spin.value() for t in self.tarjetas]
        maximo = max([abs(v) for v in valores] + [0.0001])
        for t, v in zip(self.tarjetas, valores):
            t.set_ratio(abs(v) / maximo if maximo else 0.0)

    def _editar_mes(self, idx, valor):
        if self.empresa is None:
            return
        if idx == 0:
            self.controller.actualizar_inflacion_dic_anterior(self.empresa, valor)
        else:
            self.controller.actualizar_inflacion_mensual(self.empresa, idx - 1, valor)
        self._refrescar_barras()
        self._actualizar_visibilidad()
        self._notificar_cambio()

    def _actualizar_visibilidad(self):
        if self.empresa is None:
            return
        es_manual = self.empresa.modo_inflacion_rubro == "manual"
        self.spin_manual.setVisible(es_manual)
        self.lbl_calculada.setVisible(not es_manual)

        if es_manual:
            efectiva = self.empresa.inflacion_rubro_manual
        else:
            efectiva = self.controller.obtener_inflacion_rubro_calculada(self.empresa)
            self.lbl_calculada.setText(f"{efectiva:.2f} %")

        anio = datetime.date.today().year
        self.sabias_texto.setText(
            f"La inflación del rubro estimada para {anio} es de {efectiva:.2f} %.\n\n"
            "Revisá periódicamente este valor para mantener tus proyecciones actualizadas."
        )

    def _cambio_modo(self):
        if self.empresa is None:
            return
        modo = self.combo_modo.currentData()
        self.controller.actualizar_modo_inflacion_rubro(self.empresa, modo)
        self._actualizar_visibilidad()
        self._notificar_cambio()

    def _cambio_manual(self):
        if self.empresa is None:
            return
        self.controller.actualizar_inflacion_rubro_manual(
            self.empresa, self.spin_manual.value()
        )
        self._notificar_cambio()

    def _notificar_cambio(self, *args):
        if self.on_cambio:
            self.on_cambio()


class SeccionInflacionReal(QFrame):
    """
    Panel de la tab «Presupuesto Real»: inflación mes a mes REAL.

    Muestra la inflación PROYECTADA (la cargada en Proyección Económica) en GRIS.
    Cuando el usuario carga la inflación real de un mes, ese valor pasa a ROJO y
    con él se recalculan los valores proyectados (grises) de las tablas de la tab.
    No incluye la inflación del rubro: esa se define en Proyección Económica.
    """

    def __init__(self, controller, on_cambio=None):
        super().__init__()
        self.controller = controller
        self.on_cambio = on_cambio
        self.empresa = None
        self._valores_mostrados = [0.0] * 13

        self.setObjectName("PanelControles")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(10)

        fila_titulo = QHBoxLayout()
        fila_titulo.setSpacing(9)
        self.lbl_icono_titulo = QLabel("📊")
        self.lbl_titulo = QLabel(f"Proyección vs realidad {_ANO_ACTUAL}")
        fila_titulo.addWidget(self.lbl_icono_titulo)
        fila_titulo.addWidget(self.lbl_titulo)
        fila_titulo.addStretch()
        root.addLayout(fila_titulo)

        self.lbl_infl = QLabel()
        self.lbl_infl.setWordWrap(True)
        root.addWidget(self.lbl_infl)

        cont_meses = QWidget()
        fila_meses = QHBoxLayout(cont_meses)
        fila_meses.setContentsMargins(0, 2, 0, 0)
        fila_meses.setSpacing(6)
        self.tarjetas = []
        for i in range(13):
            t = TarjetaMes(on_editar=lambda v, idx=i: self._editar_mes(idx, v))
            self.tarjetas.append(t)
            fila_meses.addWidget(t, stretch=1)
        root.addWidget(cont_meses)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    # ---- tema ----

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #PanelControles {{
                background: {c['superficie']};
                border: 1px solid {c['borde']};
                border-radius: 12px;
            }}
        """)
        self.lbl_icono_titulo.setStyleSheet("font-size: 17px; background: transparent;")
        self.lbl_titulo.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {c['texto']};")
        self.lbl_infl.setStyleSheet(f"color: {c['texto_sec']}; font-size: 12px; font-weight: 600;")
        for t in self.tarjetas:
            t.aplicar_tema()

    # ---- datos ----

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return
        anio = datetime.date.today().year
        self.lbl_titulo.setText(f"Proyección vs realidad {anio}")
        self.lbl_infl.setText(
            f"Inflación mensual real — {anio - 1} / {anio}\n"
            "En gris la proyectada; escribí la real de un mes y queda en rojo "
            "(con ella se recalculan los valores proyectados de las tablas)."
        )
        self._poblar_meses(empresa)

    def _estado_meses(self, empresa):
        """Devuelve (valores efectivos, flags de 'es real') para los 13 casilleros."""
        efectivas = empresa.inflaciones_mensuales_reales_efectivas()
        reales = empresa.inflaciones_mensuales_reales or [None] * 12

        dic_real = empresa.inflacion_dic_anterior_real
        dic_valor = dic_real if dic_real is not None else empresa.inflacion_dic_anterior

        valores = [dic_valor] + list(efectivas)
        es_real = [dic_real is not None] + [
            (reales[i] is not None if i < len(reales) else False) for i in range(12)
        ]
        return valores, es_real

    def _poblar_meses(self, empresa):
        anterior = datetime.date.today().year - 1
        etiquetas = [f"DIC {anterior}"] + [m.upper() for m in _MESES_CORTOS]
        valores, es_real = self._estado_meses(empresa)

        for tarjeta, etiqueta, valor, real in zip(self.tarjetas, etiquetas, valores, es_real):
            tarjeta.set_mes(etiqueta)
            tarjeta.set_valor(valor)
            tarjeta.set_rol_color("peligro" if real else "texto_ter")

        self._valores_mostrados = list(valores)
        self._refrescar_barras()

    def _refrescar_barras(self):
        valores = [t.spin.value() for t in self.tarjetas]
        maximo = max([abs(v) for v in valores] + [0.0001])
        for t, v in zip(self.tarjetas, valores):
            t.set_ratio(abs(v) / maximo if maximo else 0.0)

    def _editar_mes(self, idx, valor):
        """Carga la inflación REAL del mes. Sólo marca como real si el valor cambió
        respecto del mostrado (así, entrar y salir de un casillero no lo pisa)."""
        if self.empresa is None:
            return
        if abs(valor - self._valores_mostrados[idx]) < 1e-9:
            return

        if idx == 0:
            self.controller.actualizar_inflacion_dic_anterior_real(self.empresa, valor)
        else:
            self.controller.actualizar_inflacion_mensual_real(self.empresa, idx - 1, valor)

        self._poblar_meses(self.empresa)
        if self.on_cambio:
            self.on_cambio()
