"""
Rubros de costo y sus elementos: de aca sale la inflacion del rubro.

NOTA: la clase que antes vivia aca se llamaba `ComponenteCosto`, igual que la de
`backend/componenteCosto.py`, pero modelaba otra cosa por completo (un insumo
con precio de enero y de diciembre, no una fila de la tabla de costos). Se la
renombro a `ElementoRubro`, que es como la llama el dominio y la interfaz.
"""

from backend.coleccion import Coleccion
from backend.item_empresa import ItemIdentificable


class ElementoRubro(ItemIdentificable):
    """
    Insumo dentro de un rubro. Su encarecimiento durante el año se mide
    comparando el precio de diciembre contra el de enero, ponderado por cuanto
    pesa ese insumo dentro del rubro (`incidencia`).
    """

    NOMBRE_POR_DEFECTO = None
    ETIQUETA = "Elemento"

    def __init__(self, data):
        super().__init__(data)
        self.incidencia = data.get("incidencia", 0)
        self.precio_enero = data.get("precio_enero", 0)
        self.precio_diciembre = data.get("precio_diciembre", 0)

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "incidencia": self.incidencia,
            "precio_enero": self.precio_enero,
            "precio_diciembre": self.precio_diciembre,
        })
        return datos

    def calcular_porcentaje_inflacion(self):
        if self.precio_enero == 0:
            return 0
        return self.precio_diciembre / self.precio_enero * self.incidencia


class Rubro(ItemIdentificable):
    """Grupo de insumos (materias primas, servicios, ...) con sus elementos."""

    NOMBRE_POR_DEFECTO = None
    ETIQUETA = "Rubro"

    def __init__(self, data):
        super().__init__(data)
        self.incidencia = data.get("incidencia", 0)
        self.elementos = Coleccion(ElementoRubro(e) for e in data.get("elementos", []))

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "incidencia": self.incidencia,
            # El rubro le pide a sus hijos que se conviertan a dict
            "elementos": self.elementos.to_dict(),
        })
        return datos

    # ---------------------------- inflacion ----------------------------

    def total_porcentajes_elementos(self):
        return sum(el.calcular_porcentaje_inflacion() for el in self.elementos)

    def inflacion_del_rubro(self):
        return self.total_porcentajes_elementos() - 100

    def aporte_ponderado(self):
        """Contribucion de este rubro a la inflacion total: incidencia% x inflacion_rubro%."""
        if self.incidencia == 0:
            return 0.0
        return self.inflacion_del_rubro() * (self.incidencia / 100)

    def calcular_inflacion(self):
        return self.aporte_ponderado()


# Compatibilidad: el nombre viejo apuntaba a lo que hoy es ElementoRubro.
ComponenteCosto = ElementoRubro
