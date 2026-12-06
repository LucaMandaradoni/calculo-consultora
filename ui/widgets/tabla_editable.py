from PySide6.QtWidgets import QAbstractItemDelegate, QTableView
from PySide6.QtGui import QKeySequence
from PySide6.QtCore import Qt

from PySide6.QtWidgets import QApplication

from ui.helpers.formato import parsear_numero


class TablaEditable(QTableView):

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

        # =========================================
        # COPY
        # =========================================

        if event.matches(QKeySequence.Copy):

            self.copiar_seleccion()

            return

        # =========================================
        # PASTE
        # =========================================

        if event.matches(QKeySequence.Paste):

            self.pegar_seleccion()

            return

        # =========================================
        # DELETE
        # =========================================

        if event.key() == Qt.Key_Delete:

            self.borrar_seleccion()

            return

        super().keyPressEvent(event)

    # =====================================================
    # COPY
    # =====================================================

    def copiar_seleccion(self):

        indexes = self.selectedIndexes()

        if not indexes:
            return

        indexes = sorted(indexes, key=lambda x: (x.row(), x.column()))

        texto = ""

        fila_actual = indexes[0].row()

        fila_texto = []

        for idx in indexes:

            if idx.row() != fila_actual:

                texto += "\t".join(fila_texto) + "\n"

                fila_texto = []

                fila_actual = idx.row()

            valor = idx.data(Qt.DisplayRole)

            fila_texto.append(str(valor))

        texto += "\t".join(fila_texto)

        QApplication.clipboard().setText(texto)

    # =====================================================
    # PASTE
    # =====================================================

    def pegar_seleccion(self):

        texto = QApplication.clipboard().text()

        if not texto:
            return

        inicio = self.currentIndex()

        # Se descartan filas vacías al final (Excel suele agregar un salto extra).
        filas = [f for f in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        while filas and not filas[-1].strip():
            filas.pop()

        for r, fila in enumerate(filas):

            columnas = fila.split("\t")

            for c, celda in enumerate(columnas):

                index = self.model().index(
                    inicio.row() + r,
                    inicio.column() + c
                )

                if not index.isValid():
                    continue

                # Convertir el formato de Excel del cliente ($ 88.480.169,48) al
                # número que la app necesita. Si no es un número (p. ej. la columna
                # de nombres), se pega el texto tal cual.
                numero = parsear_numero(celda)
                valor = numero if numero is not None else celda.strip()

                self.model().setData(index, valor, Qt.EditRole)

    # =====================================================
    # DELETE
    # =====================================================

    def borrar_seleccion(self):

        indexes = self.selectedIndexes()

        for idx in indexes:

            self.model().setData(
                idx,
                0,
                Qt.EditRole
            )