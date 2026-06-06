from backend.empresa import Empresa
from backend.unidadDeNegocio import UnidadDeNegocio
from backend.rubro import Rubro, ComponenteCosto

from backend.helpers_json import leer_json, guardar_json, RepoEmpresa
import json
import os



class GestorEmpresas:

    def __init__(self, repo):
        # self.archivo = "config/empresas.json"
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
            # "gasto_mensual": gasto_mensual,   CALCULADO
            # "dolar_blue": dolar_blue,     VARIABLE GLOBAL
            # "inflacion_del_rubro": 0,     CALCULADO
        })
        self.empresas.append(nueva_empresa)
        # self.guardar_todo_el_json()
        self.guardar_estado()
        return nueva_empresa


    def crear_unidad_para_empresa(self, id_empresa, nombre_unidad, ventas, costos, ventas_reales):
        empresa = self.buscar_empresa(id_empresa)
        id_unidad = self.generar_id_unidad()
        nueva_unidad = empresa.agregar_unidad(nombre_unidad, id_unidad, ventas, costos, ventas_reales)
        # self.guardar_todo_el_json()
        self.guardar_estado()        
        return nueva_unidad


    def crear_rubro_para_empresa(self, id_empresa, nombre, incidencia):
        empresa = self.buscar_empresa(id_empresa)
        if not empresa: 
            raise Exception("Rubro no encontrado")
            # return None
        id_rubro = self.generar_id_rubro()
        nuevo_rubro = empresa.agregar_rubro(nombre, id_rubro, incidencia)

        self.guardar_estado()
        return nuevo_rubro
    
    
    
    def crear_cuenta_contable_para_empresa(self, id_empresa, nombre_cuenta, gastos=None):
        empresa = self.buscar_empresa(id_empresa)
        if not empresa:
            raise Exception("No se pudo crear cuenta contable")
            # return None
        nuevo_id = self.generar_id_cuenta_contable()
        nueva_cuenta = empresa.agregar_cuenta_contable(nombre_cuenta, nuevo_id, gastos)
        # self.guardar_todo_el_json()
        self.guardar_estado()
        return nueva_cuenta



    def crear_elemento_para_rubro(self, id_rubro, nombre, incidencia, costo_ene, costo_dic):
        rubro = self.buscar_rubro(id_rubro)
        if not rubro: 
            raise Exception("Rubro no encontrado")
            # return None    
        id_elemento = self.generar_id_elemento()
        nuevo_elemento = rubro.agregar_elemento(
            nombre,
            id_elemento,
            incidencia,
            costo_ene,
            costo_dic
        )
        # self.guardar_todo_el_json()
        
        self.guardar_estado()
        return nuevo_elemento


        



        
    


# -------- GENERACION DE IDs --------:

    def generar_id_empresa(self, data):
        ids = [e["id"] for e in data["empresas"]]
        return max(ids) + 1 if ids else 1

    def generar_id_unidad(self):
        ids = []

        for empresa in self.empresas:
            for unidad in empresa.unidades:
                ids.append(unidad.id)

        return max(ids) + 1 if ids else 1

    def generar_id_rubro(self):
        ids = []

        for empresa in self.empresas:
            for rubro in empresa.rubros:
                ids.append(rubro.id)

        return max(ids) + 1 if ids else 1


    def generar_id_elemento(self):
        ids = []
        for empresa in self.empresas:
            for rubro in empresa.rubros:
                for elemento in rubro.elementos:
                    ids.append(elemento.id)
        return max(ids) + 1 if ids else 1
    
    
    def generar_id_cuenta_contable(self):
        ids = []
        for empresa in self.empresas:
            for cc in empresa.cuentas_contables:
                ids.append(cc.id)
        return max(ids) + 1 if ids else 1
    

# -------- BUSQUEDA POR ID --------

    def buscar_empresa(self, id):
        for e in self.empresas:
            if e.id == id:
                return e
        raise Exception("Empresa no encontrada")
        # return None
    
    def buscar_unidad(self, id):
        for e in self.empresas:    
            for u in e.unidades:
                if u.id == id:
                    return u
        raise Exception("Unidad no encontrada")
        # return None

    def buscar_rubro(self, id):
        for e in self.empresas: 
            for r in e.rubros:
                if r.id == id:
                    return r
        raise Exception("Rubro no encontrado")
        # return None


    def buscar_cuenta_contable(self, id):
        for e in self.empresas: 
            for cc in e.cuentas_contables:
                if cc.id == id:
                    return cc
        raise Exception("Cuenta contable no encontrada")
        # return None
        


    def eliminar_empresa(self, id_empresa):
        self.empresas = [e for e in self.empresas if e.id != id_empresa]
        self.guardar_estado()


    def eliminar_item_de_empresa(self, id_empresa, coleccion, id_item):
        
        empresa = self.buscar_empresa(id_empresa)

        if empresa:

            eliminado = empresa.eliminar_de_coleccion(coleccion, id_item)
            # empresa.eliminar_item(queItem, id_item)
            
            if eliminado:
                self.guardar_estado()
            return eliminado



    def actualizar_campo_elemento(self, id_rubro, id_elemento, campo, valor):
        rubro = self.buscar_rubro(id_rubro)
        elemento = next((e for e in rubro.elementos if e.id == id_elemento), None)
        if elemento is None:
            raise Exception("Elemento no encontrado")
        setattr(elemento, campo, valor)
        self.guardar_estado()
        return True

    def eliminar_elemento_de_rubro(self, id_rubro, id_elemento):
        rubro = self.buscar_rubro(id_rubro)
        rubro.eliminar_elemento(id_elemento)
        self.guardar_estado()

    def actualizar_incidencia_rubro(self, id_rubro, incidencia):
        rubro = self.buscar_rubro(id_rubro)
        rubro.incidencia = incidencia
        self.guardar_estado()


    # -------- RENOMBRAR --------

    def renombrar_empresa(self, id_empresa, nombre):
        empresa = self.buscar_empresa(id_empresa)
        empresa.nombre = nombre
        self.guardar_estado()

    def renombrar_unidad(self, id_unidad, nombre):
        unidad = self.buscar_unidad(id_unidad)
        unidad.nombre = nombre
        self.guardar_estado()

    def renombrar_cuenta_contable(self, id_cuenta, nombre):
        cuenta = self.buscar_cuenta_contable(id_cuenta)
        cuenta.nombre = nombre
        self.guardar_estado()

    def renombrar_rubro(self, id_rubro, nombre):
        rubro = self.buscar_rubro(id_rubro)
        rubro.nombre = nombre
        self.guardar_estado()

    def renombrar_elemento(self, id_rubro, id_elemento, nombre):
        return self.actualizar_campo_elemento(id_rubro, id_elemento, "nombre", nombre)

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