"""
Operaciones sobre colecciones de items identificables (todo lo que tiene `id`).

Estas tres operaciones estaban repetidas por todo el backend:
  - generar el proximo id   -> Empresa.generar_id, Rubro.generar_id,
                               GestorEmpresas.generar_id_empresa
  - buscar por id           -> Empresa.buscar_item, Empresa.buscar_unidad,
                               Rubro.renombrar_elemento, GestorEmpresas.buscar_empresa,
                               GestorEmpresas.actualizar_campo_elemento
  - eliminar por id         -> Empresa.eliminar_de_coleccion, Rubro.eliminar_elemento,
                               GestorEmpresas.eliminar_empresa
"""


class ItemNoEncontrado(Exception):
    """No existe un item con ese id en la coleccion."""


def siguiente_id(items):
    """Proximo id libre: uno mas que el maximo existente (1 si esta vacia)."""
    ids = [item.id for item in items if item.id is not None]
    return max(ids) + 1 if ids else 1


def buscar_por_id(items, id_buscado, descripcion="Item"):
    """Devuelve el item con ese id, o levanta ItemNoEncontrado."""
    for item in items:
        if item.id == id_buscado:
            return item
    raise ItemNoEncontrado(f"{descripcion} no encontrado (id={id_buscado})")


def buscar_por_id_o_none(items, id_buscado):
    """Variante sin excepcion, para los casos en que ausente es un resultado valido."""
    for item in items:
        if item.id == id_buscado:
            return item
    return None


def quitar_por_id(coleccion, id_item):
    """
    Elimina en el lugar el item con ese id (muta la lista recibida, para que las
    referencias que otros objetos tengan a esa misma lista sigan siendo validas).
    Devuelve True si efectivamente elimino algo.
    """
    cantidad_original = len(coleccion)
    coleccion[:] = [item for item in coleccion if item.id != id_item]
    return len(coleccion) < cantidad_original
