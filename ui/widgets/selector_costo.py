from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
)

from PySide6.QtCore import Qt

from ui.widgets.delegado_resaltado import DelegadoCeldaActual


class PorcentajeCostoDelegate(DelegadoCeldaActual):
    """
    Editor de la columna «% Costo»: un QDoubleSpinBox que acepta decimales, para
    poder cargar porcentajes menores a 1% (ej. 0,35%). El editor por defecto de Qt
    para un entero es un spinbox de enteros y no dejaba escribir decimales.
    """

    def createEditor(self, parent, option, index):
        spin = QDoubleSpinBox(parent)
        spin.setDecimals(2)
        spin.setRange(0.0, 100000.0)
        spin.setSingleStep(0.5)
        spin.setSuffix(" %")
        spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
        return spin

    def setEditorData(self, editor, index):
        valor = index.model().data(index, Qt.EditRole)
        try:
            editor.setValue(float(valor))
        except (TypeError, ValueError):
            editor.setValue(0.0)

    def setModelData(self, editor, model, index):
        editor.interpretText()
        model.setData(index, editor.value(), Qt.EditRole)


class ModoCostoDelegate(DelegadoCeldaActual):

    OPCIONES = [
        ("Mes a mes", "manual"),
        ("% sobre ventas", "porcentaje")
    ]

    def createEditor(self, parent, option, index):

        combo = QComboBox(parent)
        combo.setFrame(False)

        for texto, valor in self.OPCIONES:
            combo.addItem(texto, valor)


        # combo.currentIndexChanged.connect(
        #     self.commitAndCloseEditor
        # )
        combo.activated.connect(
            self.commitEditor
        )

        return combo


    def commitEditor(self):

        editor = self.sender()

        self.commitData.emit(editor)

        # self.closeEditor.emit(editor)
 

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