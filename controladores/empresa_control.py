from backend.gestorEmpresa import GestorEmpresas
from PySide6.QtCore import QObject, Signal
class EmpresaController(QObject):
    
    
    '''            
        no debo pensarlo como: Que funciones tiene mi gestor?        
    # '''

    # data_changed = Signal()         
    # valor_actualizado = Signal()    

    # Seniales!!!
    empresa_lista_cambiada = Signal()       #refrescar selector
    estructura_empresa_cambiada = Signal()  #refrescar tablas (filas nuevas)
    valor_unidades_cambiado = Signal()      #refrescar totales y kpis





    def __init__(self, gestor):
        super().__init__()
        self.gestor = gestor
        


    # CREACION
    def crear_empresa(self, nombre, margen, rentabilidad):
        if not nombre:
            raise ValueError("El nombre no puede estar vacío")

        if not margen:
            margen = 0

        if not rentabilidad:
            rentabilidad = 0
        
        
        nueva = self.gestor.crear_nueva_empresa(nombre, margen, rentabilidad) 
        # self.gestor.guardar_estado()
        self.empresa_lista_cambiada.emit()

        return nueva
    

    def crear_unidad(self, id_empresa, nombre, ventas_pasadas, costos, ventas_reales):

        if not nombre:
            nombre = "Sin nombre"
        
        if len(ventas_pasadas) == 0:
            ventas_pasadas = []

        if len(ventas_reales) == 0:
            ventas_reales = []

        if len(costos) == 0:
            costos = []

        nueva_unidad = self.gestor.crear_unidad_para_empresa(id_empresa, nombre, ventas_pasadas, costos, ventas_reales)

        # self.gestor.guardar_estado()
        self.estructura_empresa_cambiada.emit()
     

        return nueva_unidad


    def crear_cuenta_contable(self, id_empresa, nombre, gastos):

        if not nombre:
            nombre = "Sin nombre"
            
        if not gastos or len(gastos) == 0:
            gastos = [0.0] * 12


        nueva_cuenta = self.gestor.crear_cuenta_contable_para_empresa(id_empresa, nombre, gastos)

        # self.gestor.guardar_estado()
        self.estructura_empresa_cambiada.emit()
     

        return nueva_cuenta


    def crear_rubro(self, id_empresa, nombre, incidencia):
        if not nombre:
            nombre = "Sin nombre"

        if not incidencia:
            incidencia = 0.0
        
        nuevo_rubro = self.gestor.crear_rubro_para_empresa(id_empresa, nombre, incidencia)
        # self.gestor.guardar_estado()
        self.estructura_empresa_cambiada.emit()


    def crear_elemento(self, id_rubro, nombre, incidencia, costo_ene, costo_dic):
        if not nombre:
            nombre = "Sin nombre"

        if not incidencia:
            incidencia = 0.0

        if not costo_ene:
            costo_ene = 0.0

        if not costo_dic:
            costo_dic = 0.0
        
        nuevo_rubro = self.gestor.crear_elemento_para_rubro(id_rubro, nombre, incidencia, costo_ene, costo_dic)
        # self.gestor.guardar_estado()
        self.estructura_empresa_cambiada.emit()

    # GETTERS
    def obtener_empresas(self):
        return self.gestor.empresas


    def obtener_unidades(self, id_empresa):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return empresa.unidades


    def obtener_rubros(self):
        pass


    def obtener_nombres_empresas(self):
        return [e.nombre for e in self.gestor.empresas]


    
    def obtener_datos_unidades_para_tablas_de_empresa(self, unaEmpresa):
        empresa = self.gestor.buscar_empresa(unaEmpresa.id)

        return [
            {"nombre": u.nombre,
             "ventas_pasadas":u.ventas_pasadas,
             "costos": u.obtener_costos(),
             "ventas_reales": u.ventas_reales
            }
            for u in empresa.unidades
        ]



    def obtener_ventas_mensuales_proyectadas(self, unaEmpresa):
        ventas = unaEmpresa.proyeccion.get("ventas_mensuales", 0)
        if isinstance(ventas, list):
            return ventas[0] if len(ventas) > 0 else 0
        return ventas
    
    def obtener_ventas_anuales_proyectadas(self, unaEmpresa):
        ventas = unaEmpresa.proyeccion.get("ventas_anuales", 0)
        # Las ventas anuales NO deberían ser una lista, deberían ser el total (Float)
        if isinstance(ventas, list):
            return sum(ventas) # Si es lista, sumamos todo
        return ventas

    def obtener_total_facturado_ventas_pasadas(self, id_empresa):
        return self.gestor.obtener_total_ventas_pasadas(id_empresa)
        
    def cantidad_unidades(self, id_empresa):
        return self.gestor.cant_unidades(id_empresa)


    # KEYS DE LAS TABLAS
    def ventas_pasadas_key(self):
        return "ventas_pasadas"
    
    def costos_key(self):
        return "costos"

    def ventas_reales_key(self):
        return "ventas_reales"


    def gastos_pasados_key(self):
        return "cuentas_contables"



    # ELIMINACIONES

    def actualizar_campo_elemento(self, id_rubro, id_elemento, campo, valor):
        ok = self.gestor.actualizar_campo_elemento(id_rubro, id_elemento, campo, valor)
        if ok:
            self.estructura_empresa_cambiada.emit()
        return ok

    def eliminar_elemento(self, id_rubro, id_elemento):
        self.gestor.eliminar_elemento_de_rubro(id_rubro, id_elemento)
        self.estructura_empresa_cambiada.emit()

    def actualizar_incidencia_rubro(self, id_empresa, id_rubro, incidencia):
        self.gestor.actualizar_incidencia_rubro(id_rubro, incidencia)
        self.estructura_empresa_cambiada.emit()

    def eliminar_empresa(self, id):
        self.gestor.eliminar_empresa(id)

    def eliminar_de_empresa(self, id_empresa, coleccion, id_item):
        self.gestor.eliminar_item_de_empresa(id_empresa, coleccion, id_item)
        self.estructura_empresa_cambiada.emit()

    # def eliminar_unidad(self, id_empresa, id_unidad):
    #     self.gestor.eliminar_unidad(id_empresa, id_unidad)
    #     self.estructura_empresa_cambiada.emit()
        

    # def eliminar_cuenta_contable(self, id_empresa, id_cuenta):
    #     self.gestor.eliminar_cuenta_contable(id_empresa, id_cuenta)
    #     self.estructura_empresa_cambiada.emit()

    # INTERACCIONES CON UI



    def actualizar_valor_unidad(self, empresa, fila, campo, mes, valor):
        unidades = self.obtener_unidades(empresa.id)
        unidad = unidades[fila]

        valores = getattr(unidad, campo)

        valores += [0] * (12 - len(valores))
        valores[mes] = valor

        setattr(unidad, campo, valores)

        self.reflejar_cambio_en_proyeccion(empresa)

        # empresa.calcular_proyeccion()
        # self.gestor.guardar_estado()
        # self.valor_unidades_cambiado.emit()


    def actualizar_margen(self, empresa, nuevo_valor):
        empresa.margen = nuevo_valor
        self.reflejar_cambio_en_proyeccion(empresa)


    def actualizar_gasto(self, empresa, valor):
        empresa.gasto_mensual_valor = valor
        self.reflejar_cambio_en_proyeccion(empresa)
 
    def actualizar_dolar(self, empresa, valor):
        empresa.gasto_mensual_valor = valor
        self.reflejar_cambio_en_proyeccion(empresa)


    def actualizar_ganancia(self, empresa, valor):
        empresa.rent_neta_deseada_mensual = valor
        self.reflejar_cambio_en_proyeccion(empresa)


    def reflejar_cambio_en_proyeccion(self, empresa):
        empresa.calcular_proyeccion()
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()


    def actualizar_valor_generico(self, empresa, objeto, atributo, mes, valor):
        """
        Actualiza cualquier atributo de lista (meses) en cualquier objeto (Unidad o Cuenta)
        """
        try:
            # Obtenemos la lista actual (ej: unidad.ventas_pasadas)
            valores = getattr(objeto, atributo)
            
            # Aseguramos que tenga 12 meses
            if len(valores) < 12:
                valores = valores + [0.0] * (12 - len(valores))
                
            valores[mes] = valor
            # Guardamos el cambio en el objeto
            setattr(objeto, atributo, valores)
            
            # Ejecutamos la lógica de refresco global
            self.reflejar_cambio_en_proyeccion(empresa)
            return True
        except Exception as e:
            print(f"Error al actualizar: {e}")
            return False

    def actualizar_modo_costos(self, empresa, unidad, modo):

        if modo == "manual":
            unidad.usar_costos_manual()

        else:
            unidad.usar_costos_porcentaje(
                unidad.porcentaje_costo
            )

        self.gestor.guardar_estado()


    def actualizar_porcentaje_costo(
        self,
        empresa,
        unidad,
        porcentaje
    ):

        unidad.porcentaje_costo = porcentaje

        self.gestor.guardar_estado()

    def obtener_venta_proyectada(
            self,
            empresa,
            unidad,
            inflaciones_mes_a_mes=None,
            crecimiento=None,
            ):

        return empresa.proyectar_ventas(unidad)


    def obtener_costo_proyectado(self, empresa, unidad):
        return empresa.proyectar_costos(unidad)


    def obtener_gasto_proyectado(self, empresa, cuenta):
        return empresa.proyectar_gastos(cuenta)


    # PARAMETROS DE PROYECCION (INFLACION)

    def actualizar_inflacion_mensual(self, empresa, mes, valor):
        inflaciones = empresa.inflaciones_mensuales
        if len(inflaciones) < 12:
            inflaciones = inflaciones + [0.0] * (12 - len(inflaciones))
        inflaciones[mes] = valor
        empresa.inflaciones_mensuales = inflaciones
        self.reflejar_cambio_en_proyeccion(empresa)
        return True

    def actualizar_inflacion_dic_anterior(self, empresa, valor):
        empresa.inflacion_dic_anterior = valor
        self.reflejar_cambio_en_proyeccion(empresa)
        return True

    def actualizar_modo_inflacion_rubro(self, empresa, modo):
        empresa.modo_inflacion_rubro = modo
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

    def actualizar_inflacion_rubro_manual(self, empresa, valor):
        empresa.inflacion_rubro_manual = valor
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

    def obtener_inflacion_rubro_calculada(self, empresa):
        """Inflacion del rubro calculada (suma de rubros), en %."""
        return empresa.calcular_inflacion_del_rubro()




    def actualizar_crecimiento_unidad(
        self,
        empresa,
        unidad,
        crecimiento
    ):

        unidad.crecimiento = crecimiento

        self.gestor.guardar_estado()

        self.valor_unidades_cambiado.emit()

        return True
    


