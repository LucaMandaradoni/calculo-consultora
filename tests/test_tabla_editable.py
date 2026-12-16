"""Copiar, cortar y pegar en las tablas, con el formato de Excel (tabs y saltos)."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QItemSelection, QItemSelectionModel, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QApplication

from ui.widgets.tabla_editable import TablaEditable, leer_bloque

app = QApplication.instance() or QApplication([])


def tabla_de_prueba():
    """3 filas: nombre (texto) + 4 meses (números)."""
    modelo = QStandardItemModel(3, 5)
    for fila, nombre in enumerate(["UA", "UB", "UC"]):
        modelo.setItem(fila, 0, QStandardItem(nombre))
        for col in range(1, 5):
            item = QStandardItem()
            item.setData(float(fila * 10 + col), Qt.EditRole)
            modelo.setItem(fila, col, item)
    tabla = TablaEditable()
    tabla.setModel(modelo)
    return tabla, modelo


def elegir(tabla, fila1, col1, fila2, col2):
    m = tabla.model()
    tabla.setCurrentIndex(m.index(fila1, col1))
    tabla.selectionModel().select(
        QItemSelection(m.index(fila1, col1), m.index(fila2, col2)),
        QItemSelectionModel.ClearAndSelect)


def valor(modelo, fila, col):
    return modelo.index(fila, col).data(Qt.EditRole)


class TestTablaEditable(unittest.TestCase):

    def test_leer_bloque_de_excel(self):
        self.assertEqual(leer_bloque("1\t2\r\n3\t4\r\n"), [["1", "2"], ["3", "4"]])
        self.assertEqual(leer_bloque('"a\nb"\t5\n'), [["a\nb", "5"]])
        self.assertEqual(leer_bloque(""), [])

    def test_seleccion_por_celda(self):
        tabla, _ = tabla_de_prueba()
        elegir(tabla, 0, 1, 1, 2)
        self.assertEqual(len(tabla.selectedIndexes()), 4)

    def test_copiar_rango(self):
        tabla, _ = tabla_de_prueba()
        elegir(tabla, 0, 1, 1, 2)
        tabla.copiar_seleccion()
        self.assertEqual(QApplication.clipboard().text(), "1\t2\n11\t12\n")

    def test_pegar_bloque_con_formato_argentino(self):
        tabla, modelo = tabla_de_prueba()
        QApplication.clipboard().setText("$ 1.234,50\t7\r\n8\t\r\n")
        elegir(tabla, 1, 2, 1, 2)
        tabla.pegar_seleccion()
        self.assertEqual(valor(modelo, 1, 2), 1234.5)
        self.assertEqual(valor(modelo, 1, 3), 7)
        self.assertEqual(valor(modelo, 2, 2), 8)
        self.assertEqual(valor(modelo, 2, 3), 0)       # celda vacía de Excel -> 0

    def test_pegar_saltea_columnas_ocultas(self):
        tabla, modelo = tabla_de_prueba()
        tabla.setColumnHidden(2, True)
        QApplication.clipboard().setText("5\t6\n")
        elegir(tabla, 0, 1, 0, 1)
        tabla.pegar_seleccion()
        self.assertEqual(valor(modelo, 0, 1), 5)
        self.assertEqual(valor(modelo, 0, 2), 2.0)     # oculta: sin tocar
        self.assertEqual(valor(modelo, 0, 3), 6)

    def test_un_valor_sobre_un_rango_se_repite(self):
        tabla, modelo = tabla_de_prueba()
        QApplication.clipboard().setText("9\n")
        elegir(tabla, 0, 1, 2, 1)
        tabla.pegar_seleccion()
        self.assertEqual([valor(modelo, f, 1) for f in range(3)], [9, 9, 9])

    def test_cortar_deja_ceros_y_no_toca_nombres(self):
        tabla, modelo = tabla_de_prueba()
        elegir(tabla, 0, 0, 0, 2)
        tabla.cortar_seleccion()
        self.assertEqual(QApplication.clipboard().text(), "UA\t1\t2\n")
        self.assertEqual(valor(modelo, 0, 0), "UA")
        self.assertEqual(valor(modelo, 0, 1), 0)
        self.assertEqual(valor(modelo, 0, 2), 0)


if __name__ == "__main__":
    unittest.main()
