"""
`TabEconomica`: el esqueleto compartido por las cuatro pantallas que muestran
Ventas / Costos / Gastos / Resumen.

`TabProyeccion`, `TabPresupuestoEconomicoReal`, `TabVentasPasadas` y
`TabHistorial` armaban exactamente la misma estructura y repetian el mismo
`refrescar()` (cuatro llamadas seguidas a `seccion_X.refrescar`) y el mismo
`_actualizar_etiquetas_anio()` (tres `setTabText`). Ahora eso vive aca una vez y
cada tab solo declara sus secciones.
"""

from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from helpers.calendario import anio_actual


class TabEconomica(QWidget):
    """
    Arma las sub-pestañas y coordina el refresco. Las subclases implementan
    `crear_secciones()` devolviendo una lista de (titulo_de_pestaña, seccion).
    """

    #: Se antepone al año en el titulo de cada pestaña ("📊  Ventas 2025").
    ICONOS = {}

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        # Sub-pestañas que quedaron viejas por una edicion hecha en otra.
        self._secciones_viejas = set()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)

        for widget in self.widgets_encima_de_las_tabs():
            layout.addWidget(widget)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self._secciones = self.crear_secciones()
        for titulo, seccion in self._secciones:
            self.tabs.addTab(seccion, titulo)
            tabla = getattr(seccion, "tabla", None)
            if hasattr(tabla, "agrupar_cambios"):
                # Pegar un bloque desde Excel recalcula y guarda UNA sola vez.
                tabla.agrupar_cambios = controller.en_lote

        self.tabs.currentChanged.connect(self._refrescar_si_quedo_vieja)

        # Las sub-pestañas se llevan todo el alto que sobra; si se ocultan (p. ej.
        # Historial sin años cerrados), el resto queda arriba y no desparramado.
        layout.addWidget(self.tabs, stretch=1)
        layout.addStretch(0)

    # -------------------------- puntos de extension --------------------------

    def crear_secciones(self):
        """Lista de (titulo, widget). Cada widget debe responder `refrescar(empresa)`."""
        raise NotImplementedError

    def widgets_encima_de_las_tabs(self):
        """Paneles opcionales (banner de avisos, controles de inflacion, ...)."""
        return []

    def anio_de_las_pestanias(self):
        """Año que se muestra en el titulo de las pestañas. None = sin año."""
        return None

    def al_refrescar(self, empresa):
        """Gancho para lo propio de cada tab (avisos, descripciones, ...)."""

    # ------------------------------- secciones -------------------------------

    @property
    def secciones(self):
        return [seccion for _titulo, seccion in self._secciones]

    def refrescar(self, empresa):
        self.empresa = empresa
        if empresa is None:
            return
        self._actualizar_titulos()
        self.al_refrescar(empresa)
        self.refrescar_secciones()

    def refrescar_secciones(self):
        if self.empresa is None:
            return
        for seccion in self.secciones:
            seccion.refrescar(self.empresa)
        self._secciones_viejas.clear()

    # Editar una sub-pestaña mueve los numeros de las demas (el Resumen, los costos
    # en % de las ventas...). En vez de que cada edicion sepa a quien avisarle, se
    # marcan TODAS menos la que esta a la vista (que ya se repinta sola, y
    # recargarla cortaria la edicion) y cada una se recalcula al abrirla. Una
    # sub-pestaña nueva queda cubierta sin hacer nada.

    def al_cambiar_valores(self):
        """La llama la ventana cuando se edita un valor con esta pagina a la vista."""
        actual = self.tabs.currentIndex()
        self._secciones_viejas = {i for i in range(len(self._secciones)) if i != actual}

    def _refrescar_si_quedo_vieja(self, indice):
        if self.empresa is None or indice not in self._secciones_viejas:
            return
        self._secciones_viejas.discard(indice)
        self.secciones[indice].refrescar(self.empresa)

    def _actualizar_titulos(self):
        """Mantiene el año de los titulos al dia con el reloj del sistema."""
        anio = self.anio_de_las_pestanias()
        if anio is None:
            return
        for indice, (titulo, _seccion) in enumerate(self._secciones):
            self.tabs.setTabText(indice, self._titulo_con_anio(titulo, anio))

    @staticmethod
    def _titulo_con_anio(titulo, anio):
        # El Resumen no lleva año: no es de un año puntual sino del conjunto.
        # «Metas y supuestos» tampoco: son de la empresa, no de un año.
        if titulo.strip().endswith(("Resumen", "Metas y supuestos")):
            return titulo
        return f"{titulo} {anio}"


def anio_en_curso():
    """Año que representan los datos "reales" (el año en curso segun el SO)."""
    return anio_actual()
