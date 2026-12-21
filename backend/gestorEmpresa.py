import json

from backend.coleccion import buscar_por_id, quitar_por_id, siguiente_id
from backend.empresa import Empresa


class GestorEmpresas:
    """
    Duenio de la lista de empresas y de su persistencia. Cada operacion que
    modifica el modelo termina guardando el estado.
    """

    def __init__(self, repo):
        self.repo = repo
        self.empresas = self.repo.cargar_empresa()

    def guardar_estado(self):
        self.repo.guardar_empresas(self.empresas)

    # ------------------------------- busquedas -------------------------------

    def buscar_empresa(self, id):
        return buscar_por_id(self.empresas, id, "Empresa")

    def buscar_item_de_empresa(self, id, lista_items):
        return buscar_por_id(lista_items, id)

    # --------------------------------- altas ---------------------------------

    def crear_nueva_empresa(self, nombre, margen=0.0, rentabilidad=0.0):
        nueva_empresa = Empresa({
            "nombre": nombre,
            "margen": margen,
            "rent_neta_deseada_mensual": rentabilidad,
            "id": siguiente_id(self.empresas),
            "unidades_de_negocio": [],
            "rubros": [],
        })
        self.empresas.append(nueva_empresa)
        self.guardar_estado()
        return nueva_empresa

    def agregar_empresa_desde_datos(self, datos, nombre=None):
        """Suma una empresa armada desde su dict guardado (p. ej. el ejemplo)."""
        datos = json.loads(json.dumps(datos))   # copia profunda
        datos["id"] = siguiente_id(self.empresas)
        if nombre:
            datos["nombre"] = nombre
        nueva_empresa = Empresa(datos)
        self.empresas.append(nueva_empresa)
        self.guardar_estado()
        return nueva_empresa

    def crear_unidad_para_empresa(self, id_empresa, nombre_unidad, ventas, costos, ventas_reales):
        empresa = self.buscar_empresa(id_empresa)
        nueva_unidad = empresa.agregar_unidad(
            nombre_unidad, empresa.generar_id(empresa.unidades),
            ventas, costos, ventas_reales)
        self.guardar_estado()
        return nueva_unidad

    def crear_rubro_para_empresa(self, id_empresa, nombre, incidencia):
        empresa = self.buscar_empresa(id_empresa)
        nuevo_rubro = empresa.agregar_rubro(
            nombre, empresa.generar_id(empresa.rubros), incidencia)
        self.guardar_estado()
        return nuevo_rubro

    def crear_cuenta_contable_para_empresa(self, id_empresa, nombre_cuenta, gastos=None):
        empresa = self.buscar_empresa(id_empresa)
        nueva_cuenta = empresa.agregar_cuenta_contable(
            nombre_cuenta, empresa.generar_id(empresa.cuentas_contables), gastos)
        self.guardar_estado()
        return nueva_cuenta

    def crear_componente_costo_para_empresa(self, id_empresa, nombre):
        empresa = self.buscar_empresa(id_empresa)
        nuevo = empresa.agregar_componente_costo(
            nombre, empresa.generar_id(empresa.componentes_costo))
        self.guardar_estado()
        return nuevo

    def crear_elemento_para_rubro(self, empresa, id_rubro, nombre, incidencia,
                                  costo_ene, costo_dic):
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        nuevo_elemento = rubro.agregar_elemento(
            nombre, rubro.generar_id(), incidencia, costo_ene, costo_dic)
        self.guardar_estado()
        return nuevo_elemento

    # -------------------------------- bajas ---------------------------------

    def eliminar_empresa(self, id_empresa):
        quitar_por_id(self.empresas, id_empresa)
        self.guardar_estado()

    def eliminar_item_de_empresa(self, id_empresa, coleccion, id_item):
        empresa = self.buscar_empresa(id_empresa)
        eliminado = empresa.eliminar_de_coleccion(coleccion, id_item)
        if eliminado:
            self.guardar_estado()
        return eliminado

    def eliminar_elemento_de_rubro(self, id_rubro, id_elemento, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        rubro.eliminar_elemento(id_elemento)
        self.guardar_estado()

    # ---------------------------- modificaciones ----------------------------

    def actualizar_campo_elemento(self, rubro, id_elemento, campo, valor):
        elemento = buscar_por_id(rubro.elementos, id_elemento, "Elemento")
        setattr(elemento, campo, valor)
        self.guardar_estado()
        return True

    def actualizar_incidencia_rubro(self, id_rubro, incidencia, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        rubro.cambiarse_incidencia(incidencia)
        self.guardar_estado()

    def renombrar_empresa(self, id_empresa, nombre):
        self.buscar_empresa(id_empresa).cambiarse_nombre(nombre)
        self.guardar_estado()

    def renombrar_item_empresa(self, empresa, id_item, lista_item, nombre):
        empresa.buscar_item(id_item, lista_item).cambiarse_nombre(nombre)
        self.guardar_estado()

    def renombrar_elemento(self, empresa, id_rubro, id_elemento, nombre):
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        rubro.renombrar_elemento(id_elemento, nombre)
        self.guardar_estado()

    # -------------------------------- consultas -------------------------------

    def calcular_proyeccion(self, id_empresa):
        self.buscar_empresa(id_empresa).calcular_proyeccion()

    def obtener_total_ventas_pasadas(self, id_empresa):
        return self.buscar_empresa(id_empresa).total_anio_pasado()

    def cant_unidades(self, id_empresa):
        return len(self.buscar_empresa(id_empresa).unidades)
