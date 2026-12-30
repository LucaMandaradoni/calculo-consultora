"""Con mucho zoom en una pantalla chica, el tablero no corta números ni textos."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from backend import indicadores as kpi
from ui.helpers.escala import escala
from ui.tabs.tablero import TabTablero
from ui.tabs.tablero_simple import PaginaCuantoVender
from ui.widgets.grilla_fluida import FilaFluida, GrillaFluida

ANCHO, ALTO = 1258, 640     # lo que queda para la página en una notebook de 1366x768


class _Empresa:
    nombre = "Prueba"
    anio_base = 2026
    venta_promedio = 250_000.0
    dias_venta_mes = 26


class _Control:
    def tablero(self, _empresa):
        series = {"ventas": [272_287_614.0] * 12, "costos": [82_709_621.0] * 12,
                  "gastos": [76_506_619.0] * 12}
        return {"series": series, "reales": series,
                "meses_reales": [0, 1, 2], "ultimo_mes_real": 2, "incompletos": {}}


def _cortados(pagina):
    """Textos visibles que no entran en su etiqueta."""
    malos = []
    for lbl in pagina.findChildren(QLabel):
        if not lbl.isVisible() or not lbl.text():
            continue
        if lbl.wordWrap():
            corto = (lbl.heightForWidth(lbl.width()) > lbl.height() + 1
                     or lbl.minimumSizeHint().width() > lbl.width() + 1)
        else:
            corto = lbl.sizeHint().width() > lbl.width() + 1
        if corto:
            malos.append(lbl.text())
    return malos


class _ConZoom(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        anterior = escala.factor
        self.addCleanup(setattr, escala, "factor", anterior)

    def asentar(self):
        for _ in range(6):
            self.app.processEvents()


class TestTableroConZoom(_ConZoom):

    def test_no_se_corta_ningun_texto(self):
        tab = TabTablero(_Control())
        tab.resize(ANCHO, ALTO)
        tab.show()
        tab.refrescar(_Empresa())
        columnas = {}
        for zoom in (1.0, 1.5, 2.0, 2.2, 1.0):
            escala.factor = zoom
            tab._aplicar_zoom()
            for i in range(tab.tabs.count()):
                tab.tabs.setCurrentIndex(i)
                self.asentar()
                with self.subTest(zoom=zoom, pestania=tab.tabs.tabText(i)):
                    self.assertEqual(_cortados(tab), [])
            columnas.setdefault(zoom, []).append(tab.panel_tarjetas.columnas)
        # Con más zoom, menos tarjetas por fila; al volver al 100 %, las del principio.
        # (Cuántas son depende de la letra de cada sistema.)
        self.assertLess(columnas[2.2][0], columnas[1.0][0])
        self.assertEqual(columnas[1.0][0], columnas[1.0][1])


class TestGrillas(_ConZoom):

    @staticmethod
    def _caja(ancho):
        caja = QWidget()
        caja.setMinimumSize(ancho, 20)
        return caja

    @staticmethod
    def _dentro_de_una_ventana(widget):
        ventana = QWidget()
        lay = QVBoxLayout(ventana)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(widget)
        ventana.show()
        return ventana

    def test_columnas_segun_el_ancho(self):
        grilla = GrillaFluida([self._caja(100) for _ in range(6)], (6, 3, 2, 1), espacio=10)
        ventana = self._dentro_de_una_ventana(grilla)
        for ancho, columnas in ((650, 6), (649, 3), (320, 3), (210, 2), (120, 1), (700, 6)):
            ventana.resize(ancho, 50)
            self.asentar()
            self.assertEqual(grilla.columnas, columnas, ancho)

    def test_la_parte_que_no_entra_baja_de_renglon(self):
        fila = FilaFluida([self._caja(100), self._caja(200), self._caja(100)], espacio=10)
        ventana = self._dentro_de_una_ventana(fila)
        for ancho, renglones in ((420, [3]), (400, [2, 1]), (250, [1, 1, 1])):
            ventana.resize(ancho, 50)
            self.asentar()
            self.assertEqual([len(r) for r in fila.renglones], renglones)


class TestCuantoVender(_ConZoom):

    def pagina(self, p, vendido):
        pagina = PaginaCuantoVender()
        pagina.show()
        pagina.pintar(p, 12, "Ene–dic 2026", 25, 100.0, vendido)
        return pagina

    def test_compara_con_lo_vendido_en_los_meses_cerrados(self):
        # Año: 12.000 de ventas (con proyección), 50 % de margen, 3.000 de gastos.
        # Hay que vender 500 por mes; en los 2 meses cerrados se vendieron 400.
        pagina = self.pagina(kpi.indicadores(12_000, 6_000, 3_000), {
            "ventas": 800, "meses": 2, "etiqueta": "Ene–feb 2026", "estimado": False})
        self.assertIn("$500", pagina.lbl_eq_mes.text())
        self.assertEqual(pagina.d_por_dia.lbl_valor.text(), "$20")
        self.assertEqual(pagina.d_hoy.lbl_valor.text(), "$16")
        self.assertIn("ene–feb 2026: faltan $4", pagina.d_hoy.lbl_texto.text())
        self.assertEqual(pagina.d_ventas_mes.lbl_valor.text(), "5")

    def test_sin_meses_cerrados_aclara_que_es_proyeccion(self):
        pagina = self.pagina(kpi.indicadores(12_000, 6_000, 3_000), {
            "ventas": 12_000, "meses": 12, "etiqueta": "Ene–dic 2026", "estimado": True})
        self.assertIn("según la proyección", pagina.d_hoy.lbl_texto.text())

    def test_sin_gastos_no_dice_que_hay_que_vender_cero(self):
        pagina = self.pagina(kpi.indicadores(12_000, 6_000, 0), {
            "ventas": 12_000, "meses": 12, "etiqueta": "Ene–dic 2026", "estimado": False})
        self.assertIn("Todavía no hay gastos", pagina.lbl_eq_mes.text())
        self.assertFalse(pagina.panel_datos.isVisible())


if __name__ == "__main__":
    unittest.main()
