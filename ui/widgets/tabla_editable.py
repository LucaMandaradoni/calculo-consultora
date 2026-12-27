"""
`TablaEditable`: una QTableView que se maneja como una planilla de Excel.

- Se selecciona por CELDA (no por fila entera) y se arrastra el mouse —o se usa
  Shift + flechas— para elegir un rango.
- Ctrl+C / Ctrl+X / Ctrl+V copian, cortan y pegan con el mismo formato que usa
  Excel en el portapapeles (columnas separadas por tab, filas por salto de
  línea), así que se puede ir y venir entre la app y una planilla.
- Si lo pegado trae más meses de los que se ven, se cargan también los ocultos.
  Y si trae más filas de las que hay, se crean las que faltan (donde se puede).
- Clic derecho (o la tecla Menú / Shift+F10) abre el menú de siempre: Cortar,
  Copiar, Pegar y, si la tabla lo permite, «Eliminar <unidad / cuenta / …>».
- Supr borra el contenido de las celdas elegidas (los números quedan en 0).
"""

import csv
import io
import re
from contextlib import nullcontext

from PySide6.QtCore import QItemSelection, QItemSelectionModel, QLocale, QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemDelegate, QAbstractItemView, QApplication, QMenu, QTableView,
)

from ui.helpers.formato import parsear_numero

#: Nombre de la fila de totales de una planilla («Total», «TOTALES», «Total general»).
_ES_TOTAL = re.compile(r"\s*total(es)?(\s+general)?\s*:?\s*$", re.IGNORECASE)


def _es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def texto_para_excel(valor_edicion, texto_visible):
    """
    Lo que va al portapapeles por cada celda. Los números van SIN separador de
    miles y con el separador decimal de la configuración regional de la
    computadora (la misma que usa Excel), así Excel los toma como números. Los
    porcentajes van tal como se ven («12,5%»): Excel también los entiende.
    """
    texto_visible = "" if texto_visible is None else str(texto_visible)
    if texto_visible.strip().endswith("%") or not _es_numero(valor_edicion):
        return texto_visible
    valor = float(valor_edicion)
    if valor.is_integer():
        return str(int(valor))
    # Redondeo a 6 decimales: evita arrastrar el ruido del punto flotante
    # (172805204.05 y no 172805204.0500000119).
    texto = f"{round(valor, 6):.6f}".rstrip("0").rstrip(".")
    decimal = QLocale.system().decimalPoint() or ","
    return texto.replace(".", decimal)


def leer_bloque(texto):
    """
    Texto del portapapeles -> lista de filas (listas de celdas). Respeta las
    comillas que pone Excel cuando una celda tiene saltos de línea, y descarta
    la línea vacía que Excel agrega al final.
    """
    if not texto:
        return []
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    filas = list(csv.reader(io.StringIO(texto), delimiter="\t"))
    while filas and not any(c.strip() for c in filas[-1]):
        filas.pop()
    return filas


class TablaEditable(QTableView):

    #: Último bloque copiado desde la app: puede traer «Total» y porcentajes.
    _bloque_copiado = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectItems)
        #: Fábrica de un context manager que agrupa muchas ediciones en una sola
        #: (el `en_lote` del controlador). Sin él, cada celda pegada recalcula y
        #: guarda por su cuenta.
        self.agrupar_cambios = nullcontext
        #: `opcion_eliminar(fila)` -> (texto, habilitada) o None para no mostrar
        #: la opción; `eliminar_fila(fila)` hace la baja (con su confirmación).
        self.opcion_eliminar = None
        self.eliminar_fila = None
        #: Se llama si lo pegado cae en columnas ocultas, para que queden a la vista.
        self.mostrar_columnas_ocultas = None
        #: `agregar_filas(cantidad)` crea filas al final. None: la tabla no crece.
        self.agregar_filas = None

    # =====================================================
    # ENTER BAJA A LA FILA SIGUIENTE (como en Excel)
    # =====================================================

    def closeEditor(self, editor, hint):
        super().closeEditor(editor, hint)
        # Enter confirma con `SubmitModelCache`; Tab ya pasa solo a la celda de
        # al lado. Así se carga una columna entera sin tocar el mouse.
        if hint != QAbstractItemDelegate.SubmitModelCache:
            return
        actual = self.currentIndex()
        if not actual.isValid():
            return
        fila = actual.row() + 1
        while fila < self.model().rowCount() and self.isRowHidden(fila):
            fila += 1
        siguiente = self.model().index(fila, actual.column())
        if siguiente.isValid():
            self.setCurrentIndex(siguiente)

    # =====================================================
    # TECLADO
    # =====================================================

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Copy):
            self.copiar_seleccion()
            return
        if event.matches(QKeySequence.Cut):
            self.cortar_seleccion()
            return
        if event.matches(QKeySequence.Paste):
            self.pegar_seleccion()
            return
        if event.key() == Qt.Key_Delete and self.state() != QAbstractItemView.EditingState:
            self.borrar_seleccion()
            return
        super().keyPressEvent(event)

    # =====================================================
    # SELECCIÓN
    # =====================================================

    def _filas_visibles(self, desde=0, hasta=None):
        modelo = self.model()
        hasta = modelo.rowCount() - 1 if hasta is None else hasta
        return [f for f in range(desde, hasta + 1) if not self.isRowHidden(f)]

    def _columnas_visibles(self, desde=0, hasta=None):
        modelo = self.model()
        hasta = modelo.columnCount() - 1 if hasta is None else hasta
        return [c for c in range(desde, hasta + 1) if not self.isColumnHidden(c)]

    def _celdas_elegidas(self):
        """Celdas seleccionadas y visibles (las ocultas por el período no cuentan)."""
        return [i for i in self.selectedIndexes()
                if not self.isRowHidden(i.row()) and not self.isColumnHidden(i.column())]

    def _rectangulo_elegido(self):
        """(filas, columnas) visibles del rectángulo que encierra la selección."""
        celdas = self._celdas_elegidas()
        if not celdas:
            actual = self.currentIndex()
            if not actual.isValid():
                return [], []
            celdas = [actual]
        filas = [i.row() for i in celdas]
        columnas = [i.column() for i in celdas]
        return (self._filas_visibles(min(filas), max(filas)),
                self._columnas_visibles(min(columnas), max(columnas)))

    def _es_editable(self, index):
        return index.isValid() and bool(self.model().flags(index) & Qt.ItemIsEditable)

    # =====================================================
    # COPIAR / CORTAR
    # =====================================================

    def copiar_seleccion(self):
        filas, columnas = self._rectangulo_elegido()
        if not filas or not columnas:
            return
        elegidas = {(i.row(), i.column()) for i in self._celdas_elegidas()}
        modelo = self.model()
        lineas = []
        for fila in filas:
            celdas = []
            for col in columnas:
                index = modelo.index(fila, col)
                if elegidas and (fila, col) not in elegidas:
                    celdas.append("")
                    continue
                celdas.append(texto_para_excel(index.data(Qt.EditRole),
                                               index.data(Qt.DisplayRole)))
            lineas.append("\t".join(c.replace("\t", " ").replace("\n", " ") for c in celdas))
        texto = "\n".join(lineas) + "\n"
        TablaEditable._bloque_copiado = leer_bloque(texto)
        QApplication.clipboard().setText(texto)

    def cortar_seleccion(self):
        self.copiar_seleccion()
        self.borrar_seleccion()

    # =====================================================
    # PEGAR
    # =====================================================

    def pegar_seleccion(self):
        bloque = leer_bloque(QApplication.clipboard().text())
        if not bloque:
            return
        filas, columnas = self._rectangulo_elegido()
        if not filas or not columnas:
            return

        modelo = self.model()
        if len(bloque) == 1 and len(bloque[0]) == 1 and len(self._celdas_elegidas()) > 1:
            # Un solo valor sobre un rango: se repite en cada celda (como Excel).
            destinos = [(i, bloque[0][0]) for i in self._celdas_elegidas()]
            filas_pegadas, columnas_pegadas = filas, columnas
        else:
            # Un bloque: arranca en la esquina superior izquierda de lo elegido y
            # se extiende hacia abajo (sin la fila TOTAL) y hacia la derecha.
            bloque = self._hacer_lugar(filas[0], columnas[0], bloque)
            filas_pegadas = self._filas_para_pegar(filas[0])[:len(bloque)]
            columnas_pegadas = self._columnas_para_pegar(columnas[0], bloque)
            destinos = []
            for r, fila in enumerate(filas_pegadas):
                for c, col in enumerate(columnas_pegadas):
                    if c < len(bloque[r]):
                        destinos.append((modelo.index(fila, col), bloque[r][c]))

        with self.agrupar_cambios():
            for index, texto in destinos:
                self._escribir(index, texto)

        if self.mostrar_columnas_ocultas and any(map(self.isColumnHidden, columnas_pegadas)):
            self.mostrar_columnas_ocultas()
        self._seleccionar(filas_pegadas, columnas_pegadas)

    def _filas_para_pegar(self, desde):
        return [f for f in self._filas_visibles(desde) if not self._es_fila_total(f)]

    def _hacer_lugar(self, desde, columna, bloque):
        """
        Crea las filas que faltan para que entre `bloque` y lo devuelve listo para
        pegar. De las filas que sobran se descartan las vacías y la «Total» del
        Excel: como una fila más, duplicaría los importes.
        """
        lugar = len(self._filas_para_pegar(desde))
        if self.agregar_filas is None or len(bloque) <= lugar:
            return bloque

        def sirve(fila):
            es_total = columna == 0 and _ES_TOTAL.match(fila[0])
            return any(c.strip() for c in fila) and not es_total

        sobrantes = [fila for fila in bloque[lugar:] if sirve(fila)]
        if sobrantes:
            self.agregar_filas(len(sobrantes))
            # Las filas nuevas rearman la tabla y se pierde la celda actual.
            self.setCurrentIndex(self.model().index(desde, columna))
        return bloque[:lugar] + sobrantes

    def _columnas_para_pegar(self, desde, bloque):
        """
        Columnas donde cae `bloque`: las VISIBLES desde `desde`. Pero si trae más
        meses de los que se ven (los doce, con la vista en un semestre), van
        también los ocultos: antes la mitad del año se perdía sin aviso.
        """
        modelo = self.model()
        ancho = max(len(fila) for fila in bloque)
        no_trae = getattr(modelo, "columnas_que_no_trae", lambda *_: [])(desde, bloque)
        todas = [c for c in range(desde, modelo.columnCount()) if c not in no_trae]
        visibles = [c for c in todas if not self.isColumnHidden(c)]
        mes_de = getattr(modelo, "mes_de_columna", None)
        if mes_de is None:
            return visibles[:ancho]
        # Lo copiado de la app puede incluir «Total» y los %; lo de Excel, no.
        lugar = len(visibles)
        if bloque != TablaEditable._bloque_copiado:
            ultimo_mes = max((c for c in visibles if mes_de(c) is not None), default=-1)
            lugar = sum(c <= ultimo_mes for c in visibles)
        return (visibles if ancho <= lugar else todas)[:ancho]

    def _es_fila_total(self, fila):
        es_total = getattr(self.model(), "es_fila_total", None)
        return bool(es_total and es_total(fila))

    def _escribir(self, index, texto):
        if not self._es_editable(index):
            return
        actual = index.data(Qt.EditRole)
        if isinstance(actual, str):
            # Columna de texto (el nombre): se pega tal cual, aunque parezca número.
            if texto.strip():
                self.model().setData(index, texto.strip(), Qt.EditRole)
            return
        # Convertir el formato de Excel del cliente ($ 88.480.169,48) al número que
        # la app necesita. Una celda vacía en Excel deja la celda en 0.
        numero = parsear_numero(texto)
        if numero is None and not texto.strip():
            numero = 0
        valor = numero if numero is not None else texto.strip()
        self.model().setData(index, valor, Qt.EditRole)

    def _seleccionar(self, filas, columnas):
        modelo = self.model()
        if not filas or not columnas:
            return
        rango = QItemSelection(modelo.index(filas[0], columnas[0]),
                               modelo.index(filas[-1], columnas[-1]))
        self.selectionModel().select(rango, QItemSelectionModel.ClearAndSelect)

    # =====================================================
    # BORRAR CONTENIDO (Supr)
    # =====================================================

    def borrar_seleccion(self):
        """
        Deja en 0 las celdas numéricas editables elegidas. Los nombres no se
        tocan (antes Supr sobre la columna de nombres renombraba el ítem a «0»).
        """
        celdas = [i for i in self._celdas_elegidas() or [self.currentIndex()]
                  if self._es_editable(i) and _es_numero(i.data(Qt.EditRole))]
        if not celdas:
            return
        with self.agrupar_cambios():
            for index in celdas:
                self.model().setData(index, 0, Qt.EditRole)

    # =====================================================
    # MENÚ DE CLIC DERECHO
    # =====================================================

    def contextMenuEvent(self, event):
        if event.reason() == event.Reason.Mouse:
            index = self.indexAt(event.pos())
            posicion = event.globalPos()
        else:
            # Tecla Menú o Shift+F10: el menú sale sobre la celda actual.
            index = self.currentIndex()
            rect = self.visualRect(index)
            posicion = self.viewport().mapToGlobal(
                rect.center() if index.isValid() else QPoint(0, 0))
        self.mostrar_menu(index, posicion)
        event.accept()

    def mostrar_menu(self, index, posicion):
        """
        Arma y muestra el menú contextual. Lo usa también la columna congelada
        (los nombres), que es otra vista superpuesta a esta.
        """
        if index.isValid() and not self.selectionModel().isSelected(index):
            # Clic derecho fuera de la selección: pasa a ser la celda elegida,
            # como en Excel.
            self.setCurrentIndex(index)

        celdas = self._celdas_elegidas()
        hay_editables = any(self._es_editable(i) for i in celdas)
        hay_texto = bool(QApplication.clipboard().text())

        # El menú cuelga de la ventana y no de la tabla: algunas tablas viven en
        # tarjetas con hoja de estilo propia y el menú la heredaría (sin fondo).
        menu = QMenu(self.window())
        cortar = menu.addAction("✂️  Cortar", self.cortar_seleccion)
        cortar.setShortcut(QKeySequence.Cut)
        cortar.setEnabled(hay_editables)
        copiar = menu.addAction("📋  Copiar", self.copiar_seleccion)
        copiar.setShortcut(QKeySequence.Copy)
        copiar.setEnabled(bool(celdas))
        pegar = menu.addAction("📥  Pegar", self.pegar_seleccion)
        pegar.setShortcut(QKeySequence.Paste)
        pegar.setEnabled(hay_editables and hay_texto)

        fila = index.row() if index.isValid() else None
        if (fila is not None and self.opcion_eliminar and self.eliminar_fila
                and not self._es_fila_total(fila)):
            opcion = self.opcion_eliminar(fila)
            if opcion:
                texto, habilitada = opcion
                menu.addSeparator()
                eliminar = menu.addAction(f"🗑  {texto}", lambda: self.eliminar_fila(fila))
                eliminar.setEnabled(habilitada)

        menu.exec(posicion)
