from backend.empresa import Empresa
from backend.unidadDeNegocio import UnidadDeNegocio
from backend.rubro import Rubro, ComponenteCosto

from backend.helpers_json import leer_json, guardar_json, RepoEmpresa
from backend.item_empresa import Item_empresa
import json
import os



class GestorEmpresas:

    def __init__(self, repo):
        self.repo = repo
        self.empresas = self.repo.cargar_empresa()

# -------- JSON -------- 

    def cargar_empresas(self):
        data = self.obtener_todo_el_json()
        return [Empresa(e) for e in data.get("empresas", [])]


    def obtener_todo_el_json(self):
        return leer_json()


# -------- CREAR OBJETOS DEL JSON --------

    def crear_nueva_empresa(self, nombre, margen = 0.0, rentabilidad=0.0):
        data = self.obtener_todo_el_json()
        nueva_empresa = Empresa({
            "nombre": nombre,
            "margen": margen,
            "rent_neta_deseada_mensual": rentabilidad,
            "id": self.generar_id_empresa(data),
            "unidades_de_negocio": [],
            "rubros": []
        })
        self.empresas.append(nueva_empresa)
        self.guardar_estado()
        return nueva_empresa



    def crear_unidad_para_empresa(self, id_empresa, nombre_unidad, ventas, costos, ventas_reales):
        empresa = self.buscar_empresa(id_empresa)
    
        id_unidad = empresa.generar_id(empresa.unidades)
        nueva_unidad = empresa.agregar_unidad(nombre_unidad, id_unidad, ventas, costos, ventas_reales)
        self.guardar_estado()        
        return nueva_unidad


    def crear_rubro_para_empresa(self, id_empresa, nombre, incidencia):
        empresa = self.buscar_empresa(id_empresa)
        if not empresa: 
            raise Exception("Rubro no encontrado")
            
        id_rubro = empresa.generar_id(empresa.rubros)
        nuevo_rubro = empresa.agregar_rubro(nombre, id_rubro, incidencia)

        self.guardar_estado()
        return nuevo_rubro
    
    
    
    def crear_cuenta_contable_para_empresa(self, id_empresa, nombre_cuenta, gastos=None):
        empresa = self.buscar_empresa(id_empresa)
        if not empresa:
            raise Exception("No se pudo crear cuenta contable")

        nuevo_id = empresa.generar_id(empresa.cuentas_contables)

        nueva_cuenta = empresa.agregar_cuenta_contable(nombre_cuenta, nuevo_id, gastos)

        self.guardar_estado()
        return nueva_cuenta

    def crear_componente_costo_para_empresa(self, id_empresa, nombre):
        empresa = self.buscar_empresa(id_empresa)
        if not empresa:
            raise Exception("No se pudo crear componente de costo")

        nuevo_id = empresa.generar_id(empresa.componentes_costo)
        nuevo = empresa.agregar_componente_costo(nombre, nuevo_id)

        self.guardar_estado()
        return nuevo



    def crear_elemento_para_rubro(self, empresa, id_rubro, nombre, incidencia, costo_ene, costo_dic):
        
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        if not rubro: 
            raise Exception("Rubro no encontrado")
        
        id_elemento = rubro.generar_id()

        nuevo_elemento = rubro.agregar_elemento(
            nombre,
            id_elemento,
            incidencia,
            costo_ene,
            costo_dic
        )
        
        self.guardar_estado()
        return nuevo_elemento



# -------- GENERACION DE ID --------:

    def generar_id_empresa(self, data):
        
        ids = [e["id"] for e in data["empresas"]]
        return max(ids) + 1 if ids else 1


# -------- BUSQUEDAS ITEMS Y EMPRESAS --------

    def buscar_empresa(self, id):
        for e in self.empresas:
            if e.id == id:
                return e
        raise Exception("Empresa no encontrada")


    def buscar_item_de_empresa(self, id, lista_items):
        for e in self.empresas:
            item = e.buscar_item(id, lista_items)
        
        return item
    

    # ELIMINACIONES
    def eliminar_empresa(self, id_empresa):
        self.empresas = [e for e in self.empresas if e.id != id_empresa]
        self.guardar_estado()


    def eliminar_item_de_empresa(self, id_empresa, coleccion, id_item):        
        empresa = self.buscar_empresa(id_empresa)
        if empresa:

            eliminado = empresa.eliminar_de_coleccion(coleccion, id_item)    
            if eliminado:
                self.guardar_estado()
            return eliminado


    def actualizar_campo_elemento(self, rubro, id_elemento, campo, valor):        
        elemento = next((e for e in rubro.elementos if e.id == id_elemento), None)
        if elemento is None:
            raise Exception("Elemento no encontrado")
        setattr(elemento, campo, valor)
        self.guardar_estado()
        return True

    def eliminar_elemento_de_rubro(self, id_rubro, id_elemento, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        rubro.eliminar_elemento(id_elemento)
        self.guardar_estado()

    def actualizar_incidencia_rubro(self, id_rubro, incidencia, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        # rubro.incidencia = incidencia
        rubro.cambiarse_incidencia(incidencia)
        self.guardar_estado()


    # -------- RENOMBRAR --------


    def renombrar_empresa(self, id_empresa, nombre):
        empresa = self.buscar_empresa(id_empresa)
        # empresa.nombre = nombre
        empresa.cambiarse_nombre(nombre)
        self.guardar_estado()


    def renombrar_item_empresa(self, empresa, id_item, lista_item, nombre):
        item = empresa.buscar_item(id_item, lista_item)
        item.cambiarse_nombre(nombre)
        self.guardar_estado()
        

    def renombrar_elemento(self, empresa, id_rubro, id_elemento, nombre):
        rubro = self.buscar_item_de_empresa(id_rubro, empresa.rubros)
        rubro.renombrar_elemento(id_elemento, nombre)
        self.guardar_estado()


    def guardar_estado(self):
        self.repo.guardar_empresas(self.empresas)


    def calcular_proyeccion(self, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        empresa.calcular_proyeccion()

    def obtener_total_ventas_pasadas(self, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        return empresa.total_anio_pasado()
    

    def cant_unidades(self, id_empresa):
        empresa = self.buscar_empresa(id_empresa)
        return len(empresa.unidades)

    def obtener_venta_proyectada(self, id_empresa, unidad, inflaciones_mes_a_mes, crecimiento):
        empresa = self.buscar_empresa(id_empresa)
        return empresa.calcular_venta_proyectada_mes_por_mes(unidad, inflaciones_mes_a_mes, crecimiento)
    


    # def compartir_una_empresa(self, id_empresa, path_destino):
    #     # leo el json y parseo mi empresa (busqueda)
    #     empresa_a_exportar = self.repo.filtrar_empresa(id_empresa)


    #     self.crear_archivo_empresa_externa(empresa_a_exportar, path_destino)


    #     # a donde quiero exportarlo -> creo archivo llamado "EMPRESA EJEMPLO - EXPORTADO"

    # def crear_archivo_empresa_externa(self, empresa, path_destino):
    #     nombre_archivo = empresa["nombre"]
    #     with open(path_destino, "w", encoding="utf-8") as f:
    #         json.dump(empresa, f, indent=4)



    # def cargar_empresa_externa(self):
    #     # selecciono la ruta del archivo navegando carpetas de mi computadora
    #     # me fijo que el archivo que estoy leyendo tenga la estructura que necesito y atajo el error en caso de haber uno
    #     # parseo el json externo para poder insertarlo en el mio
    #     # abro el json, elimino ultimo } y pongo , nueva_empresa
    #     pass