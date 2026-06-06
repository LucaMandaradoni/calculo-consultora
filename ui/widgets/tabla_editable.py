from PySide6.QtWidgets import QTableView
from PySide6.QtGui import QKeySequence
from PySide6.QtCore import Qt

from PySide6.QtWidgets import QApplication


class TablaEditable(QTableView):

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

        filas = texto.split("\n")

        for r, fila in enumerate(filas):

            columnas = fila.split("\t")

            for c, valor in enumerate(columnas):

                index = self.model().index(
                    inicio.row() + r,
                    inicio.column() + c
                )

                if index.isValid():

                    self.model().setData(
                        index,
                        valor,
                        Qt.EditRole
                    )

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