from PySide6.QtWidgets import (
    QStyledItemDelegate,
    QComboBox
)

from PySide6.QtCore import Qt


class ModoCostoDelegate(QStyledItemDelegate):

    OPCIONES = [
        ("Mes a mes", "manual"),
        ("% sobre ventas", "porcentaje")
    ]

    # =====================================
    # CREAR EDITOR
    # =====================================

    def createEditor(self, parent, option, index):

        combo = QComboBox(parent)
        combo.setFrame(False)

        for texto, valor in self.OPCIONES:
            combo.addItem(texto, valor)


        combo.currentIndexChanged.connect(
            self.commitAndCloseEditor
        )

        return combo


    def commitAndCloseEditor(self):

        editor = self.sender()

        self.commitData.emit(editor)

        self.closeEditor.emit(editor)


    def setEditorData(self, editor, index):

        valor_actual = index.model().data(index, Qt.EditRole)

        for i in range(editor.count()):

            if editor.itemData(i) == valor_actual:
                editor.setCurrentIndex(i)
                return

    # =====================================
    # GUARDAR EN MODELO
    # =====================================

    def setModelData(self, editor, model, index):

        valor = editor.currentData()

        model.setData(index, valor, Qt.EditRole)