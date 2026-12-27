"""
`SeccionTablaMensual`: titulo + descripcion + tabla + botonera.

Vivia dentro de `ui/tabs/carga_datos.py`, y las otras cuatro tabs tenian que
importarla desde ahi (una tab dependiendo de otra solo para reusar un widget).
Como es un widget y no una pantalla, su lugar es `ui/widgets/`.
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLabel, QSizePolicy, QTableView, QVBoxLayout,
    QWidget,
)

from ui.helpers.escala import escala
from ui.helpers.estilos import estilos_zoom_contenido
from ui.helpers.periodo import aplicar_periodo, periodo
from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.tablas.columnas import ColumnaModoCosto, ColumnaPorcentajeCosto
from ui.widgets.boton_ayuda import BotonAyuda
from ui.widgets.selector_periodo import SelectorPeriodo
from ui.widgets.columna_congelada import congelar_primera_columna
from ui.widgets.delegado_resaltado import DelegadoCeldaActual
from ui.widgets.selector_costo import ModoCostoDelegate, PorcentajeCostoDelegate
from ui.widgets.tabla_editable import TablaEditable

#: Ancho minimo de columna y alto de fila, sin escalar (se escalan con el zoom).
ANCHO_MINIMO_COLUMNA = 46
ALTO_DE_FILA = 32
#: Filas que la tabla muestra como mínimo aunque la ventana sea muy baja. Con
#: más filas que lugar, la tabla scrollea POR DENTRO (flechas del teclado o dos
#: dedos en el touchpad): la página nunca scrollea.
MIN_FILAS_VISIBLES = 3

DISPARADORES_DE_EDICION = (
    QAbstractItemView.DoubleClicked
    | QAbstractItemView.EditKeyPressed
    | QAbstractItemView.AnyKeyPressed
)


class SeccionTablaMensual(QWidget):
    """
    Una tabla mensual con su encabezado y, opcionalmente, su botonera.

    `eliminar` agrega «Eliminar …» al menú de clic derecho de la tabla: es un par
    (`opcion(item)`, `accion(item)`). `opcion` devuelve (texto, habilitada) o
    None si para ese ítem no corresponde; `accion` hace la baja.
    """

    def __init__(self, titulo, model, descripcion=None, acciones=None, eliminar=None):
        super().__init__()
        self.model = model
        self._zoom_aplicado = None   # escala con la que se estiló por última vez

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # Encabezado en UNA línea: título y un «?» con la
        # explicación (antes era un párrafo de 2-3 líneas encima de la tabla).
        self.label = QLabel(titulo)
        self.ayuda = BotonAyuda(descripcion)
        cabecera = QHBoxLayout()
        cabecera.setSpacing(8)
        cabecera.addWidget(self.label)
        cabecera.addWidget(self.ayuda)
        cabecera.addStretch(1)
        self.selector_periodo = SelectorPeriodo()
        cabecera.addWidget(self.selector_periodo)

        self.tabla = self._crear_tabla(model)
        # Si lo pegado sigue en meses ocultos, se pasa a ver el año completo.
        self.tabla.mostrar_columnas_ocultas = lambda: periodo.set_clave("anio")
        if eliminar:
            self._configurar_eliminar(*eliminar)
        # La fila TOTAL va en una vista aparte, pegada debajo de la tabla: así
        # queda siempre a la vista aunque las filas scrolleen por dentro.
        self.pie = self._crear_pie(model)
        self.tabla.vistas_que_comparten_columnas = (self.pie,)

        layout.addLayout(cabecera)
        # Tabla y pie pegados (sin el espaciado del resto de la sección).
        bloque = QVBoxLayout()
        bloque.setSpacing(0)
        bloque.addWidget(self.tabla, stretch=1)
        bloque.addWidget(self.pie)
        layout.addLayout(bloque, stretch=1)

        self.acciones = acciones
        if acciones:
            layout.addWidget(acciones)
        # La tabla se estira hasta el alto de su contenido (ver _ajustar_altura);
        # si sobra lugar, queda abajo de todo y no entre la tabla y su TOTAL.
        layout.addStretch(0)

        # OJO con el orden: un widget sin padre ES una ventana, asi que tocarle la
        # visibilidad antes de meterlo en el layout lo hace aparecer un instante
        # como un cartelito suelto en pantalla. La columna de nombres queda fija
        # al scrollear horizontalmente; se congela con la tabla ya en el layout.
        self._congelador = congelar_primera_columna(self.tabla)
        self._congelador_pie = congelar_primera_columna(self.pie)
        self._sincronizar_pie()
        periodo.cambiado.connect(self._aplicar_periodo)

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
        # Selección por celda y por rangos, como en Excel (lo arma TablaEditable).
        tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        # Si sobran filas, scrollean por dentro con la barra vertical.
        tabla.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        # La barra horizontal la muestra el pie (la fila TOTAL), así queda debajo
        # del total y no entre las filas y el total. La tabla igual se desplaza
        # de costado con las flechas, sincronizada con el pie.
        tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tabla.setAlternatingRowColors(True)
        tabla.setShowGrid(True)
        tabla.verticalHeader().setVisible(False)
        # Ancho: llena la pestaña. Alto: el que haya, hasta el de su contenido
        # (_ajustar_altura fija ese tope y un mínimo de pocas filas).
        tabla.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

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

    def _crear_pie(self, model):
        """Vista de una sola fila (la TOTAL) que acompaña a la tabla."""
        pie = _VistaPie()
        pie.setModel(model)
        pie.setItemDelegate(DelegadoCeldaActual(pie))
        pie.setSelectionMode(QAbstractItemView.NoSelection)
        pie.setEditTriggers(QAbstractItemView.NoEditTriggers)
        pie.setFocusPolicy(Qt.NoFocus)
        pie.setShowGrid(True)
        pie.horizontalHeader().setVisible(False)
        pie.verticalHeader().setVisible(False)
        pie.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        pie.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        pie.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        pie.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        t = self.tabla
        t.horizontalHeader().sectionResized.connect(
            lambda col, _viejo, nuevo: pie.setColumnWidth(col, nuevo))
        t.horizontalScrollBar().valueChanged.connect(pie.horizontalScrollBar().setValue)
        pie.horizontalScrollBar().valueChanged.connect(t.horizontalScrollBar().setValue)
        t.horizontalScrollBar().rangeChanged.connect(lambda *_: self._alinear_pie())
        for senial in (model.modelReset, model.layoutChanged, model.rowsInserted,
                       model.rowsRemoved):
            senial.connect(self._sincronizar_pie)
        return pie

    def _aplicar_periodo(self):
        """Muestra sólo los meses del período elegido (semestre o año)."""
        aplicar_periodo(self.model, (self.tabla, self.pie))
        self._ajustador.programar()

    def _sincronizar_pie(self):
        """La tabla oculta su fila TOTAL; el pie muestra sólo esa."""
        filas = self.model.rowCount()
        hay_total = filas > 0 and self.model.es_fila_total(filas - 1)
        alto_fila = self.tabla.verticalHeader().defaultSectionSize()
        for fila in range(filas):
            es_total = hay_total and fila == filas - 1
            self.tabla.setRowHidden(fila, es_total)
            self.pie.setRowHidden(fila, not es_total)
            # Al volver a mostrarse, una fila oculta recupera el alto que tenía al
            # ocultarse. Con la empresa todavía vacía, la fila 0 ES la TOTAL (y se
            # oculta) con el alto de antes del zoom; cuando llegan los datos pasa a
            # ser la primera fila y quedaba más baja que las demás. Se le fija el
            # mismo alto que al resto.
            if not es_total and self.tabla.rowHeight(fila) != alto_fila:
                self.tabla.setRowHeight(fila, alto_fila)
        self.pie.setVisible(hay_total)
        aplicar_periodo(self.model, (self.tabla, self.pie))
        for col in range(self.model.columnCount()):
            self.pie.setColumnWidth(col, self.tabla.columnWidth(col))
        if hay_total:
            self.pie.setRowHeight(filas - 1, alto_fila)
        self._alto_fila_pie = alto_fila
        self._alinear_pie()
        if hasattr(self, "_congelador_pie"):
            self._congelador.sincronizar()
            self._congelador_pie.sincronizar()

    def _alinear_pie(self):
        """Con barra vertical en la tabla, el pie deja el mismo margen a la derecha
        para que sus columnas queden alineadas con las de arriba. Si la tabla no
        entra a lo ancho, el pie suma el alto de la barra horizontal."""
        if not hasattr(self, "_alto_fila_pie"):
            return
        barra_v = self.tabla.verticalScrollBar()
        self.pie.margen_derecho(barra_v.width() if barra_v.isVisible() else 0)
        desborda = self.tabla.horizontalScrollBar().maximum() > 0
        alto = self._alto_fila_pie + 2 * self.pie.frameWidth()
        if desborda:
            alto += self.pie.horizontalScrollBar().sizeHint().height()
        self.pie.setFixedHeight(alto)
        self.pie.horizontalScrollBar().setValue(self.tabla.horizontalScrollBar().value())

    def _instalar_delegate(self, tabla, tipo_columna, tipo_delegate):
        indice = self.model.indice_de(tipo_columna)
        if indice is not None:
            tabla.setItemDelegateForColumn(indice, tipo_delegate(tabla))

    def _aplicar_tema(self):
        c = tema.c
        self.label.setStyleSheet(
            f"font-size: {escala.px(16)}px; font-weight: 700; color: {c['texto']};")
        self.ayuda.aplicar_tema()
        self.selector_periodo.aplicar_tema()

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
        if hasattr(self.acciones, "_aplicar_tema"):
            self.acciones._aplicar_tema()
        self._ajustador.programar()
        self._ajustar_altura()
        # La columna congelada se resincroniza DESPUÉS de fijar el alto de fila
        # nuevo, para que sus filas queden alineadas con las del original.
        self._sincronizar_pie()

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
        self.ayuda.set_texto(texto)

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
        self._sincronizar_pie()
        self._ajustar_altura()
        # Con los editores ya abiertos (que pueden agrandar las filas), la columna
        # congelada copia el alto REAL de cada fila y queda alineada con el original.
        self._sincronizar_pie()

    def _ajustar_altura(self):
        """
        La tabla crece hasta el alto de todas sus filas y no más (así no queda un
        recuadro vacío debajo), y nunca baja de unas pocas filas. Entre esos dos
        topes toma el alto que le deje la ventana: si no entran todas las filas,
        scrollean por dentro y la página queda quieta.
        """
        tabla = self.tabla
        visibles = [f for f in range(self.model.rowCount()) if not tabla.isRowHidden(f)]
        base = tabla.horizontalHeader().height() + 2 * tabla.frameWidth()
        # Alto REAL de cada fila (no el teórico): a mucho zoom del sistema el editor
        # del combo «Modo» agranda las filas, y hay que contar ese alto de más.
        alturas = [tabla.rowHeight(f) for f in visibles]
        tabla.setMaximumHeight(base + sum(alturas))
        tabla.setMinimumHeight(base + sum(alturas[:MIN_FILAS_VISIBLES]))

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._alinear_pie()

    def elegir_item(self, item):
        """Deja elegido el nombre de `item`, a la vista y con el teclado en la tabla."""
        fila = next((f for f, otro in enumerate(self.model.items) if otro is item), None)
        if fila is None:
            return
        self.tabla.setCurrentIndex(self.model.index(fila, 0))
        self.tabla.setFocus()
        # La tabla recién toma su alto nuevo cuando Qt acomoda la ventana.
        QTimer.singleShot(0, self.tabla, lambda: self.tabla.scrollTo(
            self.model.index(fila, 0), QAbstractItemView.PositionAtTop))

    def item_de_fila(self, fila):
        if fila is None or fila < 0 or self.model.es_fila_total(fila):
            return None
        return self.model.items[fila]

    def _configurar_eliminar(self, opcion, accion):
        def opcion_de_fila(fila):
            item = self.item_de_fila(fila)
            return opcion(item) if item is not None else None

        def eliminar_fila(fila):
            item = self.item_de_fila(fila)
            if item is not None:
                accion(item)

        self.tabla.opcion_eliminar = opcion_de_fila
        self.tabla.eliminar_fila = eliminar_fila


class _VistaPie(QTableView):
    """La vista de la fila TOTAL. Sólo agrega un margen derecho ajustable."""

    def margen_derecho(self, pixeles):
        self.setViewportMargins(0, 0, pixeles, 0)
