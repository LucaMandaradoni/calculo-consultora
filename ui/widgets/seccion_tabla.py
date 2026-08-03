"""
`SeccionTablaMensual`: titulo + descripcion + tabla + botonera.

Vivia dentro de `ui/tabs/carga_datos.py`, y las otras cuatro tabs tenian que
importarla desde ahi (una tab dependiendo de otra solo para reusar un widget).
Como es un widget y no una pantalla, su lugar es `ui/widgets/`.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

from ui.helpers.escala import escala
from ui.helpers.estilos import estilos_zoom_contenido
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.tablas.columnas import ColumnaModoCosto, ColumnaPorcentajeCosto
from ui.widgets.columna_congelada import congelar_primera_columna
from ui.widgets.delegado_resaltado import DelegadoCeldaActual
from ui.widgets.selector_costo import ModoCostoDelegate, PorcentajeCostoDelegate
from ui.widgets.tabla_editable import TablaEditable

#: Ancho minimo de columna y alto de fila, sin escalar (se escalan con el zoom).
ANCHO_MINIMO_COLUMNA = 46
ALTO_DE_FILA = 36
#: Cuántas filas se ven antes de que la tabla haga scroll vertical por dentro.
#: Acota el alto para que la tabla no crezca sin fin: así su barra de scroll
#: horizontal queda siempre cerca de las filas y no se va al fondo de la pantalla.
MAX_FILAS_VISIBLES = 14

DISPARADORES_DE_EDICION = (
    QAbstractItemView.DoubleClicked
    | QAbstractItemView.EditKeyPressed
    | QAbstractItemView.AnyKeyPressed
)


class SeccionTablaMensual(QWidget):
    """Una tabla mensual con su encabezado y, opcionalmente, su botonera."""

    def __init__(self, titulo, model, descripcion=None, acciones=None):
        super().__init__()
        self.model = model
        self._zoom_aplicado = None   # escala con la que se estiló por última vez

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        self.label = QLabel(titulo)
        self.descripcion = QLabel(descripcion or "")
        self.descripcion.setWordWrap(True)

        self.tabla = self._crear_tabla(model)

        layout.addWidget(self.label)
        layout.addWidget(self.descripcion)
        layout.addWidget(self.tabla)

        self.acciones = acciones
        if acciones:
            layout.addWidget(acciones)

        # La tabla mide lo que su contenido (no se estira): el espacio de sobra va
        # ACÁ, al fondo, para que la tabla quede pegada al título y su scroll
        # horizontal a mano. Sin este stretch, la tabla (política Expanding) se
        # iba al fondo de la pestaña dejando un hueco enorme arriba.
        layout.addStretch(1)

        # OJO con el orden: un widget sin padre ES una ventana, asi que tocarle la
        # visibilidad antes de meterlo en el layout lo hace aparecer un instante
        # como un cartelito suelto en pantalla. Todo lo que dependa de mostrar u
        # ocultar va DESPUES de que el layout adopte a los widgets.
        self.descripcion.setVisible(bool(descripcion))
        # La columna de nombres queda fija al scrollear horizontalmente. Se congela
        # con la tabla ya dentro del layout, por el mismo motivo.
        self._congelador = congelar_primera_columna(self.tabla)

        tema.cambiado.connect(self._aplicar_tema)
        # El zoom NO se conecta acá: lo orquesta la ventana principal, que re-estila
        # sólo la página visible (ver MainWindow._reestilar_pagina_para_zoom). Así
        # un paso de zoom no recalcula las tablas de las 7 páginas a la vez.
        self._aplicar_tema()
        self._aplicar_zoom()

    def _crear_tabla(self, model):
        tabla = TablaEditable()
        tabla.setModel(model)
        tabla.setEditTriggers(DISPARADORES_DE_EDICION)
        tabla.setSelectionMode(QAbstractItemView.ExtendedSelection)
        tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        # La tabla no crece sin límite: se le fija el alto al contenido (hasta un
        # máximo), así su scroll horizontal queda pegado a las filas. Si sobran
        # filas, scrollean por dentro con la barra vertical.
        tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabla.setAlternatingRowColors(True)
        tabla.setShowGrid(True)
        tabla.verticalHeader().setVisible(False)
        # Ancho: llena la pestaña. Alto: exactamente el del contenido (no se
        # estira), lo fija _ajustar_altura. Así el stretch del layout empuja el
        # espacio sobrante hacia abajo y la tabla queda arriba.
        tabla.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # Delegate por defecto: resalta con un recuadro la celda actual (clave en
        # modo oscuro). Se pone ANTES de congelar la columna, para que la vista
        # congelada lo herede y los nombres también muestren el recuadro.
        tabla.setItemDelegate(DelegadoCeldaActual(tabla))

        # Los delegates de columna van por TIPO de columna: el modelo sabe donde
        # esta cada una, asi que agregar o mover columnas no rompe nada. Ambos
        # heredan del de resaltado, así que también dibujan el recuadro.
        self._instalar_delegate(tabla, ColumnaModoCosto, ModoCostoDelegate)
        # «% Costo» necesita un editor con decimales, para porcentajes < 1%.
        self._instalar_delegate(tabla, ColumnaPorcentajeCosto, PorcentajeCostoDelegate)

        self._ajustador = hacer_tabla_proporcional(tabla)
        return tabla

    def _instalar_delegate(self, tabla, tipo_columna, tipo_delegate):
        indice = self.model.indice_de(tipo_columna)
        if indice is not None:
            tabla.setItemDelegateForColumn(indice, tipo_delegate(tabla))

    def _aplicar_tema(self):
        c = tema.c
        self.label.setStyleSheet(
            f"font-size: {escala.px(18)}px; font-weight: 700; color: {c['texto']}; "
            f"margin-bottom: 6px;")
        self.descripcion.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: {escala.px(13)}px; margin-bottom: 4px;")

    def _aplicar_zoom(self):
        """Escala el alto de fila y el ancho mínimo de columna con el zoom."""
        self._zoom_aplicado = escala.factor
        # El overlay (fuentes de tabla/encabezado) se aplica ACÁ, a la sección, y
        # no a toda la página: re-pulir las 4 sub-pestañas costaba ~190 ms; sólo la
        # visible ~50. Cada sección se estila sola cuando se muestra (showEvent).
        self.setStyleSheet(estilos_zoom_contenido())
        self.tabla.verticalHeader().setDefaultSectionSize(escala.px(ALTO_DE_FILA))
        self.tabla.horizontalHeader().setMinimumSectionSize(escala.px(ANCHO_MINIMO_COLUMNA))
        self._aplicar_tema()          # los títulos también escalan
        self._ajustador.programar()
        self._ajustar_altura()
        # La columna congelada se resincroniza DESPUÉS de fijar el alto de fila
        # nuevo, para que sus filas queden alineadas con las del original.
        self._congelador.sincronizar()

    def showEvent(self, evento):
        # Si el zoom cambió mientras esta sección estaba en una sub-pestaña oculta,
        # el re-estilado del zoom la salteó (para no medir tablas que no se ven).
        # Al mostrarse, se pone al día con la escala actual.
        super().showEvent(evento)
        if self._zoom_aplicado != escala.factor:
            self._aplicar_zoom()

    # -------------------------------- contenido -------------------------------

    def set_titulo(self, titulo):
        self.label.setText(titulo)

    def set_descripcion(self, texto):
        self.descripcion.setText(texto)
        self.descripcion.setVisible(bool(texto))

    def solo_lectura(self):
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        return self

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)

        # El selector de modo se muestra siempre desplegado (sin doble clic), pero
        # SÓLO si la tabla es editable: en la de costos proyectados (sólo lectura)
        # el modo se ve como texto, no como combo.
        col_modo = self.model.indice_de(ColumnaModoCosto)
        if col_modo is not None and getattr(self.model, "set_modo_fn", None) is not None:
            for fila in range(len(self.model.items)):
                self.tabla.openPersistentEditor(self.model.index(fila, col_modo))

        # Re-ajustar los anchos al contenido nuevo (numeros mas largos, etc.).
        self._ajustador.programar()
        self._ajustar_altura()
        # Con los editores ya abiertos (que pueden agrandar las filas), la columna
        # congelada copia el alto REAL de cada fila y queda alineada con el original.
        self._congelador.sincronizar()

    def _ajustar_altura(self):
        """
        Fija el alto de la tabla a lo que ocupan sus filas (hasta un máximo), de
        modo que la barra de scroll horizontal quede inmediatamente debajo de las
        filas y no al fondo de un recuadro alto con espacio vacío.
        """
        tabla = self.tabla
        filas = min(self.model.rowCount(), MAX_FILAS_VISIBLES)
        # Alto REAL de cada fila (no el teórico): a mucho zoom del sistema el editor
        # del combo «Modo» agranda las filas, y hay que contar ese alto de más.
        alto = tabla.horizontalHeader().height() + 2 * tabla.frameWidth()
        alto += sum(tabla.rowHeight(fila) for fila in range(filas))
        # Estas tablas casi siempre desbordan a lo ancho (13+ columnas), así que
        # se reserva el alto de la barra horizontal para que entre pegada abajo.
        alto += tabla.horizontalScrollBar().sizeHint().height()
        tabla.setFixedHeight(alto)

    def obtener_item_seleccionado(self):
        seleccionadas = self.tabla.selectionModel().selectedRows()
        if not seleccionadas:
            return None
        fila = seleccionadas[0].row()
        if self.model.es_fila_total(fila):
            return None
        return self.model.items[fila]
