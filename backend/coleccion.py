"""
`Coleccion`: una lista de items con identidad (todo lo que hereda de
`ItemIdentificable`), que sabe numerarlos, buscarlos y eliminarlos.

Agregar una unidad, una cuenta, un rubro o un escenario es siempre lo mismo:
darle el proximo id libre y sumarlo a la lista. Cada clase sabe construirse con
sus propios datos y la coleccion las trata a todas igual:

    empresa.unidades.agregar(UnidadDeNegocio({"nombre": "Local centro"}))
    empresa.cuentas_contables.agregar(CuentaContable({"nombre": "Alquiler"}))
    rubro.elementos.agregar(ElementoRubro({"nombre": "Harina"}))
"""

from collections.abc import Sequence


class ItemNoEncontrado(Exception):
    """No existe un item con ese id en la coleccion."""


class Coleccion(Sequence):
    """
    Se recorre y se indexa como una lista, pero solo cambia con `agregar` y
    `eliminar`. Cada coleccion numera sus ids por separado, desde 1.
    """

    def __init__(self, items=()):
        """`items` son los ya guardados: conservan el id que traen."""
        self._items = list(items)
        #: Id mas chico que reciben los items nuevos.
        self.primer_id = 1

    def agregar(self, item):
        """Le pone al item el proximo id libre, lo suma y lo devuelve."""
        item.id = self._proximo_id()
        self._items.append(item)
        return item

    def buscar(self, id_buscado):
        """El item con ese id, o levanta `ItemNoEncontrado`."""
        for item in self._items:
            if item.id == id_buscado:
                return item
        raise ItemNoEncontrado(f"No hay ningún ítem con id={id_buscado}")

    def eliminar(self, id_item):
        """Saca el item con ese id. Devuelve True si efectivamente saco algo."""
        cantidad_original = len(self._items)
        self._items = [item for item in self._items if item.id != id_item]
        return len(self._items) < cantidad_original

    def to_dict(self):
        """Lista de dicts, para guardar en el JSON."""
        return [item.to_dict() for item in self._items]

    def _proximo_id(self):
        """Uno mas que el maximo existente (`primer_id` si esta vacia)."""
        maximo = max((item.id for item in self._items if item.id is not None), default=0)
        return max(maximo + 1, self.primer_id)

    # -------------------------------------------------- protocolo secuencia

    def __len__(self):
        return len(self._items)

    def __getitem__(self, indice):
        return self._items[indice]

    def __repr__(self):
        return f"Coleccion({self._items!r})"
