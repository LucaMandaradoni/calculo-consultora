"""
`ItemIdentificable`: raiz de todo lo que la empresa guarda en una coleccion.

Unidades, cuentas contables, componentes de costo, rubros y elementos de rubro
repetian los mismos tres elementos: el par `id` / `nombre`, el metodo
`cambiarse_nombre()` y el fragmento `{"id": ..., "nombre": ...}` de `to_dict()`.
"""

from backend.serie_mensual import SerieMensual


class ItemIdentificable:
    """
    Item con identidad (`id`) y nombre. Las subclases extienden `to_dict()`
    llamando a `super().to_dict()` y agregando lo suyo.
    """

    #: Nombre que toma el item cuando el dato no trae ninguno.
    NOMBRE_POR_DEFECTO = "Sin Nombre"

    #: Como se lo nombra en la interfaz.
    ETIQUETA = "Item"

    #: Prefijo de `referencia()`. Solo lo definen los items que un escenario
    #: puede ajustar: unidades, componentes de costo y cuentas contables.
    TIPO = None

    def __init__(self, data):
        self.id = data.get("id")
        self.nombre = data.get("nombre", self.NOMBRE_POR_DEFECTO)

    def to_dict(self):
        return {"id": self.id, "nombre": self.nombre}

    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo

    def nombre_de_tabla(self):
        return self.ETIQUETA

    def referencia(self):
        """
        "unidad:3". Unidades y componentes numeran sus ids por separado, asi que
        el id solo no alcanza para saber de que item se habla.
        """
        return f"{self.TIPO}:{self.id}"

    def __repr__(self):
        return f"{type(self).__name__}(nombre='{self.nombre}')"

    # -- utilidad compartida por los items que guardan series de 12 meses --

    @staticmethod
    def _serie(data, clave):
        """Lee una serie mensual del dict de datos, normalizada a 12 meses."""
        return SerieMensual.desde(data.get(clave))
