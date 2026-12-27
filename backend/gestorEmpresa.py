import json

from backend.coleccion import Coleccion
from backend.empresa import Empresa


class GestorEmpresas:
    """
    Duenio de la lista de empresas y de su persistencia. Cada operacion que
    modifica el modelo termina guardando el estado.
    """

    def __init__(self, repo):
        self.repo = repo
        self.empresas = Coleccion(self.repo.cargar_empresa())

    def guardar_estado(self):
        self.repo.guardar_empresas(self.empresas)

    # ------------------------------- busquedas -------------------------------

    def buscar_empresa(self, id):
        return self.empresas.buscar(id)

    # ------------------------- altas, bajas y cambios -------------------------
    # Sirven para cualquier coleccion: empresas, unidades, cuentas, rubros, ...

    def agregar(self, coleccion, item):
        coleccion.agregar(item)
        self.guardar_estado()
        return item

    def eliminar(self, coleccion, id_item):
        eliminado = coleccion.eliminar(id_item)
        if eliminado:
            self.guardar_estado()
        return eliminado

    def renombrar(self, item, nombre):
        item.cambiarse_nombre(nombre)
        self.guardar_estado()

    def actualizar_campo(self, item, campo, valor):
        setattr(item, campo, valor)
        self.guardar_estado()

    # --------------------------- empresas nuevas ----------------------------

    def crear_nueva_empresa(self, nombre, margen=0.0, rentabilidad=0.0):
        return self.agregar(self.empresas, Empresa({
            "nombre": nombre,
            "margen": margen,
            "rent_neta_deseada_mensual": rentabilidad,
        }))

    def agregar_empresa_desde_datos(self, datos, nombre=None):
        """Suma una empresa armada desde su dict guardado (p. ej. el ejemplo)."""
        datos = json.loads(json.dumps(datos))   # copia profunda
        if nombre:
            datos["nombre"] = nombre
        return self.agregar(self.empresas, Empresa(datos))

    # -------------------------------- consultas -------------------------------

    def calcular_proyeccion(self, id_empresa):
        self.buscar_empresa(id_empresa).calcular_proyeccion()

    def obtener_total_ventas_pasadas(self, id_empresa):
        return self.buscar_empresa(id_empresa).total_anio_pasado()

    def cant_unidades(self, id_empresa):
        return len(self.buscar_empresa(id_empresa).unidades)
