"""
Exporta una empresa a un Excel como la planilla original de Marcelo: las mismas
hojas economicas, las mismas secciones y los meses en las mismas columnas.

- Van solo VALORES, sin formulas (pedido de la contadora): asi se ven igual en
  cualquier programa y no se rompen al mover los datos.
- Hay una fila por unidad, costo o cuenta cargada. La original tenia un cupo
  fijo (13 unidades, 45 cuentas) y renglones vacios.
- No estan las hojas financieras: la app no tiene plazos de cobranza ni caja.

Los numeros salen de `Proyector` y de las categorias, los mismos que usan las
pantallas: aca no se calcula ninguna regla de la proyeccion.
"""

import io
import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from backend import estilos_excel as e
from backend.categoria import COSTOS, GASTOS, TODAS, VENTAS
from backend.escenario_inflacion import a_fraccion
from backend.proyector import MESES_DE_GASTO_ANUAL
from backend.serie_mensual import SerieMensual
from helpers.calendario import MES_DICIEMBRE, MESES_DEL_ANIO

MESES = range(MESES_DEL_ANIO)
NOMBRES_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                 "septiembre", "octubre", "noviembre", "diciembre")

#: Columnas de los presupuestos, como en la original: enero en D, totales en P-R.
COL_ENERO, COL_TOTAL, COL_ANIO, COL_PORCENTAJE = 4, 16, 17, 18


def nombre_de_archivo(empresa):
    """Nombre sugerido, sin los caracteres que Windows no acepta en un archivo."""
    nombre = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", empresa.nombre)
    nombre = " ".join(nombre.split()) or "Empresa"
    que = "Plan" if empresa.es_plan else "Presupuesto"
    return f"{nombre} - {que} {empresa.anio_base}.xlsx"


def exportar(empresa, ruta):
    """
    Escribe la planilla de `empresa` en `ruta`. Se arma entera en memoria antes
    de tocar el disco: si algo falla, no queda un archivo a medio escribir.
    """
    contenido = io.BytesIO()
    armar_libro(empresa).save(contenido)
    with open(ruta, "wb") as archivo:
        archivo.write(contenido.getvalue())


def armar_libro(empresa):
    libro = Workbook()
    libro.remove(libro.active)
    proyectado = _Presupuesto(empresa, real=False)
    real = _Presupuesto(empresa, real=True)

    _hoja_proyeccion_anual(_Hoja(libro, "Proyección anual"), empresa)
    _hoja_presupuesto(_Hoja(libro, "Presupuesto económico"), empresa, proyectado)
    _hoja_inflacion_rubro(_Hoja(libro, "Inflación del rubro"), empresa)
    _hoja_inflacion_promedio(_Hoja(libro, "Inflación Promedio"), empresa)
    _hoja_gastos(_Hoja(libro, "gastos de la estructura"), empresa)
    _hoja_presupuesto(_Hoja(libro, "presupuesto económico real"), empresa, real)
    _hoja_desvios(_Hoja(libro, "desvíos presp económico"), empresa, proyectado, real)
    _hoja_graficos(_Hoja(libro, "Gráficos"), proyectado, real)
    return libro


# ------------------------------------------------------------------- numeros


class _Presupuesto:
    """
    Las series que van en «Presupuesto económico» o, con `real`, en el real: lo
    cargado pisa a la proyeccion, que en ese caso usa la inflacion real.
    """

    def __init__(self, empresa, real):
        self.empresa = empresa
        self.real = real
        self.proyector = empresa.proyector(empresa.escenario_real() if real else None)
        self.items = {categoria: self._items(categoria) for categoria in TODAS}
        self.series = {
            categoria: [self._serie(categoria, item) for item in items]
            for categoria, items in self.items.items()
        }
        self.totales = {
            categoria: SerieMensual.sumatoria(series, lambda serie: serie)
            for categoria, series in self.series.items()
        }
        self.bruto = self.totales[VENTAS] - self.totales[COSTOS]
        self.neta = self.bruto - self.totales[GASTOS]

    def _items(self, categoria):
        """Las unidades que no tienen un costo propio no llevan renglon en costos."""
        items = list(categoria.items(self.empresa))
        if categoria is not COSTOS:
            return items
        propios = list(self.empresa.componentes_costo)
        return [i for i in items if i in propios or i.costos.carga_pasada.es_porcentual()
                or any(i.costos.pasado) or any(i.costos.real)]

    def _serie(self, categoria, item):
        proyectada = SerieMensual.desde(categoria.proyectar(self.proyector, item))
        if not self.real:
            return proyectada
        return SerieMensual.superpuesta(categoria.serie_real(item), proyectada)

    def meses_cargados(self, categoria, item):
        return SerieMensual.desde(categoria.serie_real(item)).meses_con_dato() if self.real else []

    def inflaciones(self):
        """(diciembre anterior, enero..diciembre) en %, con None si falta el dato real."""
        if self.real:
            return (self.empresa.dic_anterior_real_efectivo(),
                    _con_huecos(self.empresa.inflaciones_mensuales_reales))
        return self.empresa.inflacion_dic_anterior, self.empresa.inflaciones_mensuales


def _con_huecos(valores):
    """Doce valores en los que None sigue siendo «sin dato» (no un cero)."""
    valores = list(valores or [])[:MESES_DEL_ANIO]
    return valores + [None] * (MESES_DEL_ANIO - len(valores))


def _division(parte, total):
    return parte / total if total else 0


# --------------------------------------------------------------------- hojas


class _Hoja:
    """Una hoja del libro, con lo que se repite al escribir filas de 12 meses."""

    def __init__(self, libro, titulo):
        self.hoja = libro.create_sheet(titulo)
        self.hoja.sheet_view.showGridLines = False
        self.hoja.page_setup.orientation = "landscape"
        self.hoja.page_setup.fitToHeight = 0
        self.hoja.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    def anchos(self, anchos):
        for columna, ancho in anchos.items():
            self.hoja.column_dimensions[columna].width = ancho

    def alto(self, fila, alto):
        self.hoja.row_dimensions[fila].height = alto

    def poner(self, fila, columna, valor, estilo=e.NORMAL):
        celda = self.hoja.cell(fila, columna)
        if isinstance(valor, str):
            celda.value = ILLEGAL_CHARACTERS_RE.sub("", valor)
            celda.data_type = "s"       # un nombre que empieza con «=» no es una formula
        else:
            celda.value = valor
        e.aplicar(celda, estilo)

    def meses(self, fila, valores, estilo, desde=COL_ENERO, en_rojo=()):
        for mes, valor in enumerate(valores):
            rojo = {"letra": e.ROJO} if mes in en_rojo else {}
            self.poner(fila, desde + mes, valor, {**estilo, **rojo})

    def encabezado(self, fila, anio, estilo=e.MES, desde=COL_ENERO):
        self.meses(fila, [datetime(anio, mes + 1, 1) for mes in MESES], estilo, desde)

    def totales(self, fila, serie, ventas, estilo=e.IMPORTE, estilo_anio=e.IMPORTE):
        """Total del año, repetido como en la original, y su % sobre las ventas."""
        total = SerieMensual.desde(serie).total()
        self.poner(fila, COL_TOTAL, total, estilo)
        self.poner(fila, COL_ANIO, total, estilo_anio)
        self.poner(fila, COL_PORCENTAJE, _division(total, ventas), e.FRACCION)


def _hoja_presupuesto(h, empresa, p):
    """«Presupuesto económico» y «presupuesto económico real»: misma forma."""
    anio = empresa.anio_base
    h.anchos({"A": 52, "B": 11, "C": 13, "R": 12,
              **{get_column_letter(c): 22 for c in range(COL_ENERO, COL_PORCENTAJE)}})
    h.hoja.freeze_panes = "B1"
    if p.real:
        h.poner(2, 1, "En rojo: dato real (cargado, o costo calculado con su % "
                "sobre las ventas reales). En negro: estimado.", e.NOTA)

    fila = _ventas_del_anio_pasado(h, empresa, 4)
    fila = _inflacion_y_crecimiento(h, empresa, p, fila + 2)
    fila = _ventas_del_anio(h, p, fila + 1, anio)
    fila = _costos(h, p, fila + 1)

    ventas = p.totales[VENTAS].total()
    _fila_resultado(h, fila + 1, "Resultado Bruto", p.bruto, ventas)
    fila = _gastos(h, p, fila + 3)
    _fila_resultado(h, fila + 1, "Rentabilidad Neta", p.neta, ventas)


def _ventas_del_anio_pasado(h, empresa, fila):
    total = empresa.total_mensual_ventas_pasadas()
    h.encabezado(fila, empresa.anio_base - 1)
    h.poner(fila, COL_TOTAL, "Totales", e.DERECHA)
    h.poner(fila, COL_ANIO, f"Año {empresa.anio_base - 1}", {"alinear": "right"})
    verde = {**e.IMPORTE_NEGRITA, "letra": e.VERDE}
    for unidad in empresa.unidades:
        fila += 1
        h.poner(fila, 1, unidad.nombre, {"tamanio": 11, "fondo": "FFF2CC", "borde": "caja"})
        h.meses(fila, unidad.ventas.pasado, e.CARGA)
        h.totales(fila, unidad.ventas.pasado, total.total(), verde)
    fila += 1
    h.poner(fila, 1, "Total", e.DERECHA)
    h.meses(fila, total, e.TOTAL)
    h.totales(fila, total, total.total(), {**verde, "borde": "marco"})
    return fila + 1


def _inflacion_y_crecimiento(h, empresa, p, fila):
    diciembre, mensuales = p.inflaciones()
    h.poner(fila, 3, datetime(empresa.anio_base - 1, MES_DICIEMBRE + 1, 1), e.MES_NEGRITA)
    h.meses(fila, NOMBRES_MESES, {"alinear": "right"})
    fila += 1
    h.poner(fila, 1, "Inflación mensual", e.DERECHA)
    h.poner(fila, 3, a_fraccion(diciembre), e.PARAMETRO)
    h.meses(fila, [None if v is None else a_fraccion(v) for v in mensuales], e.PARAMETRO)

    fila += 2
    titulo = {**e.NEGRITA, "fondo": e.NEGRO, "letra": e.BLANCO, "ajustar": True, "alinear": "center"}
    h.alto(fila, 34)
    h.poner(fila, COL_ENERO, "Inflación estimada del rubro", titulo)
    h.poner(fila + 1, 1, "Crecimiento por encima de la inflación", e.DERECHA)
    h.poner(fila + 1, COL_ENERO, empresa.inflacion_rubro_efectiva(), {**e.PARAMETRO, "fondo": "00FF00"})
    for i, unidad in enumerate(empresa.unidades, start=1):
        h.poner(fila, COL_ENERO + i, unidad.nombre, titulo)
        h.poner(fila + 1, COL_ENERO + i, a_fraccion(unidad.crecimiento), e.PARAMETRO)
    return fila + 2


def _ventas_del_anio(h, p, fila, anio):
    h.poner(fila, 1, "Venta real mes x mes" if p.real else "Venta proyectada mes x mes", e.TITULO)
    h.alto(fila, 30)
    h.encabezado(fila, anio, e.MES_NEGRITA)
    h.poner(fila, COL_TOTAL, "totales", e.DERECHA)
    h.poner(fila, COL_ANIO, f"Año {anio}", {"alinear": "right"})
    total = p.totales[VENTAS]
    estilo = {**e.IMPORTE_NEGRITA, **({"fondo": e.BEIGE} if p.real else {})}
    for unidad, serie in zip(p.items[VENTAS], p.series[VENTAS]):
        fila += 1
        h.poner(fila, 1, unidad.nombre, e.NOMBRE)
        h.poner(fila, 2, _division(serie.total(), total.total()), {**e.FRACCION, "tamanio": 10, "borde": "caja"})
        h.meses(fila, serie, estilo, en_rojo=p.meses_cargados(VENTAS, unidad))
        h.totales(fila, serie, total.total(), e.IMPORTE_NEGRITA)
    fila += 1
    _fila_total(h, fila, "Facturación estimada total", total, total.total())
    return fila + 1


def _costos(h, p, fila):
    h.poner(fila, 1, "Costos x unidad de negocio", e.TITULO)
    h.alto(fila, 26)
    ventas = p.totales[VENTAS].total()
    for item, serie in zip(p.items[COSTOS], p.series[COSTOS]):
        fila += 1
        carga = item.costos.carga_pasada
        h.poner(fila, 1, item.nombre, {**e.NEGRITA, "tamanio": 10})
        h.poner(fila, 2, a_fraccion(carga.porcentaje) if carga.es_porcentual() else None, e.PARAMETRO)
        h.meses(fila, serie, e.CARGA, en_rojo=p.meses_cargados(COSTOS, item))
        h.totales(fila, serie, ventas)
    fila += 1
    _fila_total(h, fila, "Total Costos", p.totales[COSTOS], ventas)
    return fila + 1


def _gastos(h, p, fila):
    inflacion = p.proyector.inflacion
    ventas = p.totales[VENTAS].total()
    h.poner(fila, 1, "Inflación mensual", {**e.NEGRITA, "alinear": "center"})
    h.meses(fila, inflacion.mensuales(), {**e.FRACCION, **e.NEGRITA, "letra": e.VERDE})
    fila += 1
    h.poner(fila, 1, "Gastos mensuales", {**e.NEGRITA, "tamanio": 16, "fondo": e.CELESTE})
    h.poner(fila, 2, "acumulada", {**e.NEGRITA, "tamanio": 10, "fondo": e.GRIS})
    h.poner(fila, 3, 1, {**e.FRACCION, **e.NEGRITA})
    h.meses(fila, inflacion.factores_acumulados(), {**e.FRACCION, **e.NEGRITA, "letra": e.ROJO})
    estilo = {**e.IMPORTE_NEGRITA, **({"fondo": e.BEIGE} if p.real else {})}
    for cuenta, serie in zip(p.items[GASTOS], p.series[GASTOS]):
        fila += 1
        h.poner(fila, 1, cuenta.nombre, e.CUENTA)
        h.meses(fila, serie, estilo, en_rojo=p.meses_cargados(GASTOS, cuenta))
        h.totales(fila, serie, ventas)
    fila += 1
    h.poner(fila, 1, "Total Gastos fijos", e.NEGRITA)
    h.meses(fila, p.totales[GASTOS], e.NEGRO_PLENO)
    h.totales(fila, p.totales[GASTOS], ventas, estilo_anio=e.NEGRO_PLENO)
    return fila + 1


def _fila_total(h, fila, nombre, serie, ventas):
    h.poner(fila, 1, nombre, e.TOTAL_NOMBRE)
    h.poner(fila, 2, _division(serie.total(), ventas), {**e.CONTROL, "borde": "total"})
    h.meses(fila, serie, e.TOTAL)
    h.totales(fila, serie, ventas, {**e.IMPORTE_NEGRITA, "borde": "marco"})


def _fila_resultado(h, fila, nombre, serie, ventas):
    h.poner(fila, 1, nombre, e.RESULTADO_NOMBRE)
    h.meses(fila, serie, e.RESULTADO)
    h.totales(fila, serie, ventas, e.RESULTADO)


def _hoja_gastos(h, empresa):
    """Los gastos del año pasado. En esta hoja los meses arrancan en la columna B."""
    enero, col_total = 2, 2 + MESES_DEL_ANIO
    h.anchos({"A": 52, **{get_column_letter(c): 21 for c in range(enero, col_total + 1)},
              get_column_letter(col_total + 1): 12})
    h.hoja.freeze_panes = "B2"
    total = empresa.total_gastos_fijos()
    h.poner(1, 1, None, {"fondo": e.CELESTE_CLARO})
    h.encabezado(1, empresa.anio_base - 1, {**e.MES_NEGRITA, "letra": e.ROJO}, enero)
    h.poner(1, col_total, "Total", e.DERECHA)
    fila = 1
    for cuenta in empresa.cuentas_contables:
        fila += 1
        h.poner(fila, 1, cuenta.nombre, {"tamanio": 11, "fondo": e.BEIGE, "alinear": "right"})
        h.meses(fila, cuenta.gastos.pasado, e.IMPORTE, enero)
        h.poner(fila, col_total, cuenta.gastos.pasado.total(), e.IMPORTE)
        h.poner(fila, col_total + 1, _division(cuenta.gastos.pasado.total(), total.total()), e.FRACCION)
    fila += 1
    h.poner(fila, 1, "Total gasto mensual", {**e.NEGRITA, "borde": "total"})
    h.meses(fila, total, e.TOTAL, enero)
    h.poner(fila, col_total, total.total(), {**e.IMPORTE_NEGRITA, "borde": "marco"})


def _hoja_desvios(h, empresa, proyectado, real):
    h.anchos({"A": 52, **{get_column_letter(c): 22 for c in range(COL_ENERO, COL_TOTAL + 1)}})
    h.hoja.freeze_panes = "B5"
    h.poner(2, 1, "Positivo: mejor que lo presupuestado. En rojo: peor.", e.NOTA)
    h.encabezado(4, empresa.anio_base, e.MES_NEGRITA)
    h.poner(4, COL_TOTAL, "totales", e.DERECHA)

    def desvio(fila, nombre, previsto, ocurrido, signo, estilo_nombre, estilo=e.NEGRITA):
        # Vender de mas es bueno; gastar de mas, no: por eso el signo.
        serie = (ocurrido - previsto).escalada(signo).redondeada(2)
        estilo = {**estilo, "formato": e.PESOS_DESVIO}
        h.poner(fila, 1, nombre, estilo_nombre)
        h.meses(fila, serie, estilo)
        h.poner(fila, COL_TOTAL, serie.total(), estilo)

    fila = 4
    secciones = (
        (VENTAS, 1, None, "Facturación total", e.NOMBRE),
        (COSTOS, -1, "Costos x unidad de negocio", "Total Costos", e.DERECHA),
        (GASTOS, -1, "Gastos mensuales", "Total Gastos fijos", {"fondo": e.CELESTE_CLARO}),
    )
    for categoria, signo, titulo, total, estilo_nombre in secciones:
        if titulo:
            fila += 2
            h.poner(fila, 1, titulo, {**e.NEGRITA, "fondo": e.CELESTE})
        filas = zip(proyectado.items[categoria], proyectado.series[categoria], real.series[categoria])
        for item, previsto, ocurrido in filas:
            fila += 1
            desvio(fila, item.nombre, previsto, ocurrido, signo, estilo_nombre)
        fila += 1
        desvio(fila, total, proyectado.totales[categoria], real.totales[categoria], signo,
               e.TOTAL_NOMBRE, e.TOTAL)
    desvio(fila + 2, "Rentabilidad Neta", proyectado.neta, real.neta, 1, e.RESULTADO_NOMBRE, e.RESULTADO)


def _hoja_proyeccion_anual(h, empresa):
    """El objetivo de venta. Cada dato queda en la misma celda que en la original."""
    h.anchos({"A": 24, "B": 44, "C": 14, "D": 22, "E": 26, "F": 24, "G": 12,
              "H": 20, "I": 22, "J": 20})
    objetivo = empresa.proyector().objetivo_de_venta()
    venta = objetivo["ventas_anuales"]
    gasto = objetivo.get("gasto_anual", 0)
    bruta = objetivo.get("rent_bruta", 0)
    markup = a_fraccion(empresa.margen)
    costo = 1 / (1 + markup) if markup > 0 else 0
    margen = 1 - costo if markup > 0 else 0
    en_pesos = empresa.moneda_ganancia == "ARS"

    grande = {"tamanio": 14}
    rotulo = {**e.DERECHA, "tamanio": 16}
    importe = {**grande, **e.IMPORTE}
    porcentaje = {**grande, **e.FRACCION}
    dato = {**importe, "fondo": e.GRIS, "borde": "marco"}
    columna = {**grande, "alinear": "center", "ajustar": True}
    centrado = {**importe, "alinear": "center"}
    recuadro = {**dato, "alinear": "center"}

    for fila in range(1, 60):
        h.poner(fila, 7, None, {"fondo": "C6D9F0"})
    h.alto(32, 60)
    celdas = {
        "B9": (f"Año {empresa.anio_base - 1}", {"tamanio": 18, "alinear": "center"}),
        "B12": (empresa.total_anio_pasado(), {**importe, "fondo": "D9D2E9", "borde": "marco"}),
        "B15": (f"Año {empresa.anio_base}", {**e.TITULO, "alinear": "center"}),
        "D22": ("Meses", grande), "E22": ("Promedio mensual", grande),
        "A23": ("Facturación", rotulo), "B23": (venta, importe),
        "C23": (1 if venta else 0, {**porcentaje, "fondo": e.AMARILLO, "letra": e.ROJO}),
        "D23": (MESES_DEL_ANIO, grande), "E23": (venta / MESES_DEL_ANIO, {**importe, **e.NEGRITA}),
        "H31": ("COMPROBACIÓN", e.NEGRITA),
        "D32": ("Costo", columna), "E32": ("Rentabilidad bruta sobre costo", columna),
        "H32": ("Costo", columna), "I32": ("Facturación", columna), "J32": ("Aporte marginal", columna),
        "D33": (100, centrado), "E33": (markup, {**recuadro, **e.FRACCION}),
        "F33": (100 + 100 * markup, centrado), "H33": (100, centrado),
        "I33": (100 + 100 * markup, recuadro), "J33": (100 * markup, recuadro),
        "H34": (costo, e.FRACCION), "I34": (costo + margen, e.FRACCION), "J34": (margen, e.FRACCION),
        "H35": (1, e.FRACCION), "I35": (1 + markup, e.FRACCION), "J35": (markup, e.FRACCION),
        "A37": ("Costo", rotulo), "B37": (venta - bruta if venta else 0, importe), "C37": (costo, porcentaje),
        "A39": ("Rent Bruta", rotulo), "B39": (bruta, importe), "C39": (margen, porcentaje),
        "E52": ("Gasto mensual", grande), "F52": ("Cantidad de meses", grande),
        "A53": ("Gasto", rotulo), "B53": (gasto, importe), "C53": (_division(gasto, venta), porcentaje),
        "E53": (empresa.gasto_mensual(), dato), "F53": (MESES_DE_GASTO_ANUAL, grande),
        "A55": ("Rent neta", rotulo), "B55": (bruta - gasto, {**importe, "borde": "marco"}),
        "C55": (_division(bruta - gasto, venta), porcentaje),
        "A56": ("antes IIGG", {**grande, "alinear": "right"}),
        "B56": (empresa.rent_neta_deseada_mensual, {**importe, "fondo": "CCCCCC"}),
        "C56": ("pesos" if en_pesos else "dólares", grande),
        "A58": ("Valor dólar Blue", {"alinear": "right"}),
        "B58": (empresa.cotizacion_dolar, {**e.IMPORTE, "fondo": "B6D7A8"}),
    }
    if empresa.venta_promedio:
        celdas.update({
            "D25": ("Venta promedio", grande), "E25": ("Cant. de ventas x mes", grande),
            "D26": (empresa.venta_promedio, {**importe, "fondo": "CCCCCC"}),
            "E26": (venta / MESES_DEL_ANIO / empresa.venta_promedio, {**grande, "formato": e.ENTERO}),
        })
    for referencia, (valor, estilo) in celdas.items():
        celda = h.hoja[referencia]
        h.poner(celda.row, celda.column, valor, estilo)


def _hoja_inflacion_rubro(h, empresa):
    h.anchos({"A": 40, "B": 20, "C": 24, "D": 24, "E": 4, "F": 18})
    titulo = {"alinear": "center", "ajustar": True}
    carga = {**e.IMPORTE, "fondo": e.BEIGE}
    total = {**e.IMPORTE, "borde": "total"}
    fila = 1
    for rubro in empresa.rubros:
        fila += 1
        h.poner(fila, 1, "Composición del costo", e.NEGRITA)
        h.hoja.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=4)
        h.poner(fila, 2, rubro.nombre, {**e.NEGRITA, "fondo": e.BEIGE, "alinear": "center"})
        fila += 1
        h.alto(fila, 34)
        for columna, texto in ((2, "Incidencia en el costo"), (3, "Costo del ítem en enero"),
                               (4, "Costo del ítem en diciembre"), (6, "% ponderado")):
            h.poner(fila, columna, texto, titulo)
        for elemento in rubro.elementos:
            fila += 1
            h.poner(fila, 1, elemento.nombre)
            h.poner(fila, 2, a_fraccion(elemento.incidencia), {**carga, **e.FRACCION})
            h.poner(fila, 3, elemento.precio_enero, carga)
            h.poner(fila, 4, elemento.precio_diciembre, carga)
            h.poner(fila, 6, a_fraccion(elemento.calcular_porcentaje_inflacion()), e.FRACCION)
        fila += 1
        h.poner(fila, 1, "Total", e.NEGRITA)
        h.poner(fila, 2, a_fraccion(sum(x.incidencia for x in rubro.elementos)), {**e.CONTROL, "borde": "total"})
        h.poner(fila, 3, sum(x.precio_enero for x in rubro.elementos), total)
        h.poner(fila, 4, sum(x.precio_diciembre for x in rubro.elementos), total)
        h.poner(fila, 6, a_fraccion(rubro.total_porcentajes_elementos()), {**total, **e.FRACCION})
        fila += 1
        h.poner(fila, 1, "Inflación del rubro", e.NEGRITA)
        h.poner(fila, 6, a_fraccion(rubro.inflacion_del_rubro()), {**e.FRACCION, **e.NEGRITA, "borde": "marco"})
        fila += 1


def _hoja_inflacion_promedio(h, empresa):
    h.anchos({"A": 48, "B": 24, "C": 24, "D": 4, "E": 18})
    titulo = {"alinear": "center", "ajustar": True}
    h.alto(2, 50)
    h.poner(2, 2, "Incidencia de este rubro en el total de facturación", titulo)
    h.poner(2, 3, "Inflación x rubro o categoría de producto", titulo)
    h.poner(2, 5, "Aporte a la inflación", titulo)
    fila = 2
    for rubro in empresa.rubros:
        fila += 1
        h.poner(fila, 1, rubro.nombre)
        h.poner(fila, 2, a_fraccion(rubro.incidencia), {**e.FRACCION, "fondo": e.BEIGE})
        h.poner(fila, 3, a_fraccion(rubro.inflacion_del_rubro()), e.FRACCION)
        h.poner(fila, 5, a_fraccion(rubro.aporte_ponderado()), e.FRACCION)
    fila += 1
    h.poner(fila, 1, "Total", e.NEGRITA)
    h.poner(fila, 2, a_fraccion(sum(r.incidencia for r in empresa.rubros)), e.CONTROL)
    h.poner(fila, 5, a_fraccion(empresa.calcular_inflacion_del_rubro()), {**e.FRACCION, **e.NEGRITA, "borde": "marco"})
    # La empresa puede usar una inflacion cargada a mano o la de la consultora.
    h.poner(fila + 2, 1, "Inflación del rubro usada en la proyección", e.NEGRITA)
    h.poner(fila + 2, 5, empresa.inflacion_rubro_efectiva(), {**e.FRACCION, **e.NEGRITA})


def _hoja_graficos(h, proyectado, real):
    h.anchos({"A": 24, **{get_column_letter(c): 17 for c in range(2, 2 + MESES_DEL_ANIO)}})
    secciones = (("Ventas", VENTAS, "A14"), ("Costos", COSTOS, "G14"), ("Gastos", GASTOS, "A33"))
    for i, (titulo, categoria, lugar) in enumerate(secciones):
        fila = 1 + i * 4
        h.poner(fila, 1, titulo, e.NEGRITA)
        h.meses(fila, NOMBRES_MESES, e.DERECHA, 2)
        h.poner(fila + 1, 1, f"{titulo} proy")
        h.meses(fila + 1, proyectado.totales[categoria], {**e.IMPORTE, "tamanio": 10}, 2)
        h.poner(fila + 2, 1, f"{titulo} reales")
        h.meses(fila + 2, real.totales[categoria], {**e.IMPORTE, "tamanio": 10}, 2)
        h.hoja.add_chart(_grafico(h.hoja, titulo, fila), lugar)


def _grafico(hoja, titulo, fila):
    ultima = 1 + MESES_DEL_ANIO
    grafico = LineChart()
    grafico.title = f"{titulo}: proyección y real"
    grafico.height, grafico.width = 9, 20
    grafico.add_data(Reference(hoja, min_col=1, max_col=ultima, min_row=fila + 1, max_row=fila + 2),
                     from_rows=True, titles_from_data=True)
    grafico.set_categories(Reference(hoja, min_col=2, max_col=ultima, min_row=fila))
    for serie, color in zip(grafico.series, ("9E9E9E", "C00000")):
        serie.graphicalProperties.line.solidFill = color
        serie.smooth = False
    # Sin esto, Excel dibuja el titulo sobre las lineas y no muestra los ejes.
    grafico.legend.position = "b"
    grafico.legend.overlay = grafico.title.overlay = False
    grafico.x_axis.delete = grafico.y_axis.delete = False
    grafico.y_axis.number_format = e.ENTERO
    grafico.roundedCorners = False
    return grafico
