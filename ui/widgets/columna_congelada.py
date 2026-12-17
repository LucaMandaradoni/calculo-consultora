"""
Congela la primera columna (la de los nombres) de una QTableView, de modo que al
hacer scroll horizontal esa columna quede fija y no se pierda de vista a qué fila
corresponde cada dato.

Se implementa superponiendo una segunda vista (`frozen`) que muestra únicamente la
columna 0, sincronizada con la tabla original (mismo modelo y selección, mismo
scroll vertical, mismo alto de fila y ancho de la columna 0). Está basado en el
ejemplo «Frozen Column» de Qt, adaptado para reutilizarse en cualquier tabla.
"""

from PySide6.QtCore import Qt, QObject, QEvent
from PySide6.QtWidgets import QTableView, QHeaderView

from ui.helpers.tema import tema


class _CongeladorColumna(QObject):
    def __init__(self, tabla):
        super().__init__(tabla)
        self.tabla = tabla
        self.frozen = QTableView(tabla)
        self._configurar()
        self._conectar()
        self._actualizar_geometria()

    def _configurar(self):
        t, f = self.tabla, self.frozen
        f.setModel(t.model())
        f.setSelectionModel(t.selectionModel())
        f.setFocusPolicy(Qt.NoFocus)
        f.setEditTriggers(t.editTriggers())
        f.setSelectionBehavior(t.selectionBehavior())
        f.setSelectionMode(t.selectionMode())
        f.setShowGrid(t.showGrid())
        f.setAlternatingRowColors(t.alternatingRowColors())

        # El encabezado vertical (números de fila) de Qt ya queda fijo al scrollear
        # horizontal, así que la vista congelada NO dibuja el suyo: sólo se corre
        # hacia la derecha para arrancar justo después de él (ver _actualizar_geometria).
        vh = f.verticalHeader()
        vh.setVisible(False)
        vh.setDefaultSectionSize(t.verticalHeader().defaultSectionSize())

        # La única columna visible (la 0) estira para llenar SIEMPRE el ancho de la
        # vista congelada, así no queda ninguna franja por la que se cuele el fondo.
        f.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        f.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        f.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        f.setFrameShape(QTableView.NoFrame)

        # Que la columna congelada resalte la celda actual igual que el original:
        # usa el MISMO tipo de delegate por defecto (el que dibuja el recuadro), pero
        # una INSTANCIA propia. Compartir la instancia con el original conectaba las
        # señales commitData/closeEditor del delegate a AMBAS vistas: al commitear un
        # editor de la principal, la congelada —que no es su dueña— recibía la señal
        # y Qt escupía «commitData called with an editor that does not belong to this
        # view». El delegate se guía por `option.widget`, así que una instancia propia
        # dibuja el recuadro igual sin recibir los commits ajenos.
        defecto = t.itemDelegate()
        if defecto is not None:
            f.setItemDelegate(type(defecto)(f))
        propio_col0 = t.itemDelegateForColumn(0)
        if propio_col0 is not None:
            f.setItemDelegateForColumn(0, type(propio_col0)(f))

        self._ocultar_columnas()
        t.viewport().stackUnder(f)
        f.show()
        f.raise_()

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        # Fondo OPACO (base + alterna): sin esto las filas base quedan transparentes
        # con el QSS global y se cuela la columna que pasa por debajo al scrollear.
        c = tema.c
        self.frozen.setStyleSheet(f"""
            QTableView {{
                border: none;
                background-color: {c['superficie']};
                alternate-background-color: {c['superficie_alt']};
                gridline-color: {c['borde_suave']};
                color: {c['texto']};
                selection-background-color: {c['seleccion']};
                selection-color: {c['texto']};
            }}
        """)

    def _ocultar_columnas(self):
        modelo = self.tabla.model()
        if modelo is None:
            return
        for col in range(modelo.columnCount()):
            self.frozen.setColumnHidden(col, col != 0)

    def _conectar(self):
        t, f = self.tabla, self.frozen
        # Scroll vertical sincronizado en ambos sentidos.
        t.verticalScrollBar().valueChanged.connect(f.verticalScrollBar().setValue)
        f.verticalScrollBar().valueChanged.connect(t.verticalScrollBar().setValue)
        # Ancho de la columna 0 y alto de filas.
        t.horizontalHeader().sectionResized.connect(self._on_col_resized)
        t.verticalHeader().sectionResized.connect(self._on_row_resized)
        # Reenviar clicks/doble-clicks al main (renombres, selección, etc.).
        f.doubleClicked.connect(t.doubleClicked)
        f.clicked.connect(t.clicked)

        modelo = t.model()
        if modelo is not None:
            modelo.modelReset.connect(self._on_modelo_cambiado)
            modelo.layoutChanged.connect(self._on_modelo_cambiado)

        t.installEventFilter(self)
        t.viewport().installEventFilter(self)
        f.viewport().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.frozen.viewport():
            return self._evento_de_la_congelada(event)
        if event.type() in (QEvent.Resize, QEvent.Show):
            self._actualizar_geometria()
        return False

    def _evento_de_la_congelada(self, event):
        """
        La columna congelada tapa a la de nombres del original, así que los
        clics sobre los nombres llegan acá. El foco pasa a la tabla (para que
        Ctrl+C/Ctrl+V y Supr funcionen) y el clic derecho abre SU menú.
        """
        if event.type() == QEvent.MouseButtonPress:
            self.tabla.setFocus(Qt.MouseFocusReason)
        elif event.type() == QEvent.ContextMenu and hasattr(self.tabla, "mostrar_menu"):
            self.tabla.setFocus(Qt.MouseFocusReason)
            self.tabla.mostrar_menu(self.frozen.indexAt(event.pos()), event.globalPos())
            return True
        return False

    def _on_col_resized(self, logico, viejo, nuevo):
        if logico == 0:
            self.frozen.setColumnWidth(0, nuevo)
            self._actualizar_geometria()

    def _on_row_resized(self, fila, viejo, nuevo):
        self.frozen.setRowHeight(fila, nuevo)

    def _on_modelo_cambiado(self):
        self._ocultar_columnas()
        self.frozen.setColumnWidth(0, self.tabla.columnWidth(0))
        self._actualizar_geometria()

    def sincronizar(self):
        """
        Vuelve a copiar del original el alto de fila y el ancho de la columna 0.
        La llama la sección cuando cambia el zoom o tras refrescar los datos.
        """
        self.frozen.verticalHeader().setDefaultSectionSize(
            self.tabla.verticalHeader().defaultSectionSize())
        self.frozen.setColumnWidth(0, self.tabla.columnWidth(0))
        self._actualizar_geometria()

    def _copiar_alturas(self):
        """
        Copia el alto EXACTO del header y de cada fila del original a la vista
        congelada. Es lo que mantiene los nombres alineados con sus filas aunque
        el original tenga filas más altas que su `defaultSectionSize` —p. ej. la
        tabla de costos, donde el editor del combo «Modo» agranda la fila con
        mucho zoom del sistema (DPI alto): antes la columna congelada se quedaba
        con el alto teórico y los nombres no coincidían con las filas.
        """
        t, f = self.tabla, self.frozen
        f.horizontalHeader().setFixedHeight(t.horizontalHeader().height())
        modelo = t.model()
        for fila in range(modelo.rowCount() if modelo else 0):
            # Las filas ocultas del original (la TOTAL, que va en un pie aparte)
            # también se ocultan acá, para que los nombres no se desfasen.
            f.setRowHidden(fila, t.isRowHidden(fila))
            if not t.isRowHidden(fila):
                f.setRowHeight(fila, t.rowHeight(fila))

    def _actualizar_geometria(self):
        t, f = self.tabla, self.frozen
        self._copiar_alturas()

        x = t.frameWidth()
        if t.verticalHeader().isVisible():
            x += t.verticalHeader().width()
        ancho = t.columnWidth(0)

        # Alto = header + filas reales, pero sin pasar el alto del viewport (cuando
        # hay más filas que espacio, la vista scrollea). Así NO se dibuja un
        # rectángulo vacío por debajo de la última fila (que además empujaba el
        # scroll horizontal hacia abajo).
        header_h = t.horizontalHeader().height() if t.horizontalHeader().isVisible() else 0
        modelo = t.model()
        n = modelo.rowCount() if modelo else 0
        alto_filas = sum(t.rowHeight(r) for r in range(n) if not t.isRowHidden(r))
        alto_datos = header_h + alto_filas
        alto_max = t.viewport().height() + header_h
        alto = min(alto_datos, alto_max)

        f.setColumnWidth(0, ancho)
        f.setGeometry(x, t.frameWidth(), ancho, alto)
        # Reflejar el estado del header (visible/oculto) por si cambió.
        f.horizontalHeader().setVisible(t.horizontalHeader().isVisible())


def congelar_primera_columna(tabla):
    """Congela la primera columna de `tabla` cuando hay scroll horizontal."""
    return _CongeladorColumna(tabla)
