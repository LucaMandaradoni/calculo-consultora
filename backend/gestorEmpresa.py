import json

from backend.anio_siguiente import AnioSiguiente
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
        # Años siguientes que se estan mirando: {id de la empresa: AnioSiguiente}.
        self._siguientes = {}

    def guardar_estado(self):
        self.anotar_anios_siguientes()
        self.repo.guardar_empresas(self.empresas)

    # ------------------------------- busquedas -------------------------------

    def buscar_empresa(self, id):
        """La empresa con ese id, o el año siguiente abierto que lo tenga."""
        for siguiente in self._siguientes.values():
            if siguiente.id == id:
                return siguiente
        return self.empresas.buscar(id)

    # ----------------------------- año siguiente -----------------------------

    def anotar_anios_siguientes(self):
        """Pasa a cada empresa lo que se cambio en su año siguiente (sin guardar)."""
        for siguiente in self._siguientes.values():
            siguiente.anotar_cambios()

    def siguientes_abiertos(self):
        return list(self._siguientes.values())

    def siguiente_abierto(self, empresa):
        """El año siguiente de `empresa` si se lo esta mirando, o None."""
        return self._siguientes.get(empresa.id) if empresa is not None else None

    def abrir_siguiente(self, empresa, aplicar_externos):
        """Arma (o rearma) el año siguiente con los datos de hoy de la empresa."""
        self.anotar_anios_siguientes()
        self._siguientes[empresa.id] = AnioSiguiente(empresa, aplicar_externos)
        return self._siguientes[empresa.id]

    def cerrar_siguiente(self, empresa):
        """Deja de mirarlo. Lo que se cambio en el queda guardado en la empresa."""
        if empresa.id in self._siguientes:
            self.guardar_estado()
            del self._siguientes[empresa.id]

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
