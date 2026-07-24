"""
`SeccionTablaMensual`: titulo + descripcion + tabla + botonera.

Vivia dentro de `ui/tabs/carga_datos.py`, y las otras cuatro tabs tenian que
importarla desde ahi (una tab dependiendo de otra solo para reusar un widget).
Como es un widget y no una pantalla, su lugar es `ui/widgets/`.
"""

from PySide6.QtWidgets import QAbstractItemView, QLabel, QVBoxLayout, QWidget

from ui.helpers.tablas import hacer_tabla_proporcional
from ui.helpers.tema import tema
from ui.tablas.columnas import ColumnaModoCosto, ColumnaPorcentajeCosto
from ui.widgets.columna_congelada import congelar_primera_columna
from ui.widgets.selector_costo import ModoCostoDelegate, PorcentajeCostoDelegate
from ui.widgets.tabla_editable import TablaEditable

#: Ancho minimo de columna y alto de fila, para que nada quede cortado.
ANCHO_MINIMO_COLUMNA = 46
ALTO_DE_FILA = 36
#: Alto minimo modesto: la app tiene que entrar en pantallas bajas o con
#: escalado de Windows alto; las filas de sobra scrollean dentro de la tabla.
ALTO_MINIMO_TABLA = 170

DISPARADORES_DE_EDICION = (
    QAbstractItemView.DoubleClicked
    | QAbstractItemView.EditKeyPressed
    | QAbstractItemView.AnyKeyPressed
)


class SeccionTablaMensual(QWidget):
    """Una tabla mensual con su encabezado y, opcionalmente, su botonera."""

    def __init__(self, titulo, model, descripcion=None, acciones=None):
        super().__init__()
        self.model = model

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        self.label = QLabel(titulo)
        self.descripcion = QLabel(descripcion or "")
        self.descripcion.setWordWrap(True)

        self.tabla = self._crear_tabla(model)

        layout.addWidget(self.label)
        layout.addWidget(self.descripcion)
        layout.addWidget(self.tabla)

        self.acciones = acciones
        if acciones:
            layout.addWidget(acciones)

        # OJO con el orden: un widget sin padre ES una ventana, asi que tocarle la
        # visibilidad antes de meterlo en el layout lo hace aparecer un instante
        # como un cartelito suelto en pantalla. Todo lo que dependa de mostrar u
        # ocultar va DESPUES de que el layout adopte a los widgets.
        self.descripcion.setVisible(bool(descripcion))
        # La columna de nombres queda fija al scrollear horizontalmente. Se congela
        # con la tabla ya dentro del layout, por el mismo motivo.
        congelar_primera_columna(self.tabla)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _crear_tabla(self, model):
        tabla = TablaEditable()
        tabla.setModel(model)
        tabla.setEditTriggers(DISPARADORES_DE_EDICION)
        tabla.setSelectionMode(QAbstractItemView.ExtendedSelection)
        tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabla.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        tabla.setAlternatingRowColors(True)
        tabla.setShowGrid(True)
        tabla.setMinimumHeight(ALTO_MINIMO_TABLA)
        tabla.verticalHeader().setVisible(False)
        tabla.verticalHeader().setDefaultSectionSize(ALTO_DE_FILA)

        # Los delegates se ubican por TIPO de columna: el modelo sabe donde esta
        # cada una, asi que agregar o mover columnas no rompe nada.
        self._instalar_delegate(tabla, ColumnaModoCosto, ModoCostoDelegate)
        # «% Costo» necesita un editor con decimales, para porcentajes < 1%.
        self._instalar_delegate(tabla, ColumnaPorcentajeCosto, PorcentajeCostoDelegate)

        # Cada columna al ancho de su contenido y el sobrante repartido parejo.
        tabla.horizontalHeader().setMinimumSectionSize(ANCHO_MINIMO_COLUMNA)
        self._ajustador = hacer_tabla_proporcional(tabla)
        return tabla

    def _instalar_delegate(self, tabla, tipo_columna, tipo_delegate):
        indice = self.model.indice_de(tipo_columna)
        if indice is not None:
            tabla.setItemDelegateForColumn(indice, tipo_delegate(tabla))

    def _aplicar_tema(self):
        c = tema.c
        self.label.setStyleSheet(
            f"font-size: 18px; font-weight: 700; color: {c['texto']}; margin-bottom: 6px;")
        self.descripcion.setStyleSheet(
            f"color: {c['texto_sec']}; font-size: 13px; margin-bottom: 4px;")

    # -------------------------------- contenido -------------------------------

    def set_titulo(self, titulo):
        self.label.setText(titulo)

    def set_descripcion(self, texto):
        self.descripcion.setText(texto)
        self.descripcion.setVisible(bool(texto))

    def solo_lectura(self):
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        return self

    def refrescar(self, empresa):
        self.model.actualizar_datos(empresa)

        # El selector de modo se muestra siempre desplegado (sin doble clic).
        col_modo = self.model.indice_de(ColumnaModoCosto)
        if col_modo is not None:
            for fila in range(len(self.model.items)):
                self.tabla.openPersistentEditor(self.model.index(fila, col_modo))

        # Re-ajustar los anchos al contenido nuevo (numeros mas largos, etc.).
        # Se PIDE el ajuste: si llegan varios seguidos, se hace una sola medicion.
        self._ajustador.programar()

    def obtener_item_seleccionado(self):
        seleccionadas = self.tabla.selectionModel().selectedRows()
        if not seleccionadas:
            return None
        fila = seleccionadas[0].row()
        if self.model.es_fila_total(fila):
            return None
        return self.model.items[fila]
