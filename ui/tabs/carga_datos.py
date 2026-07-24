"""Tab «Carga de Datos»: parametros de la empresa + los datos del año pasado."""

from ui.tabs.anio_pasado import TabAnioPasado
from ui.widgets.secciones import SeccionParametrosEmpresa


class TabCargaDatos(TabAnioPasado):
    """
    Las tres tablas del año pasado con el panel de parametros arriba.
    Es `TabAnioPasado` sin la columna de % (aca todavia no interesa cuanto pesa
    cada linea) y sin Resumen: eso vive en la tab «Ventas del año pasado».
    """

    MUESTRA_PORCENTAJE_FACTURACION = False

    def __init__(self, controller):
        # Bandera que consulta el MainWindow para el aviso de datos pendientes.
        self.hay_datos_pendientes = False
        super().__init__(controller)

    def widgets_encima_de_las_tabs(self):
        self.parametros = SeccionParametrosEmpresa(self.controller)
        return [self.parametros]

    def al_refrescar(self, empresa):
        super().al_refrescar(empresa)
        self.parametros.refrescar(empresa)
        self.actualizar_avisos(empresa)

    def actualizar_avisos(self, empresa):
        """
        Deja registrado si hay meses reales pendientes. El aviso se muestra en la
        navegacion y en la tab «Presupuesto Real», que es donde viven esos datos.
        """
        if empresa is None:
            return
        self.hay_datos_pendientes = self.controller.hay_datos_reales_pendientes(empresa)
