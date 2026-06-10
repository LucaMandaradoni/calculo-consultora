import datetime

from backend.gestorEmpresa import GestorEmpresas
from backend.empresa import Empresa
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


    # RENOMBRAR (validan nombre no vacío; devuelven True si se aplicó)

    def renombrar_empresa(self, id_empresa, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_empresa(id_empresa, nombre.strip())
        self.empresa_lista_cambiada.emit()
        return True

    def renombrar_unidad(self, id_unidad, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_unidad(id_unidad, nombre.strip())
        self.estructura_empresa_cambiada.emit()
        return True

    def renombrar_cuenta_contable(self, id_cuenta, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_cuenta_contable(id_cuenta, nombre.strip())
        self.estructura_empresa_cambiada.emit()
        return True

    def renombrar_rubro(self, id_rubro, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_rubro(id_rubro, nombre.strip())
        self.estructura_empresa_cambiada.emit()
        return True

    def renombrar_elemento(self, id_rubro, id_elemento, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_elemento(id_rubro, id_elemento, nombre.strip())
        self.estructura_empresa_cambiada.emit()
        return True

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
        empresa.cotizacion_dolar = valor
        self.reflejar_cambio_en_proyeccion(empresa)


    def actualizar_ganancia(self, empresa, valor):
        empresa.rent_neta_deseada_mensual = valor
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_moneda_ganancia(self, empresa, moneda):
        empresa.moneda_ganancia = moneda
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

    # --- Modo de los COSTOS REALES (independiente del modo base) ---

    def actualizar_modo_costos_reales(self, empresa, unidad, modo):
        if modo == "porcentaje":
            unidad.usar_costos_reales_porcentaje(unidad.porcentaje_costos_reales)
        else:
            unidad.usar_costos_reales_manual()
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

    def actualizar_porcentaje_costos_reales(self, empresa, unidad, porcentaje):
        unidad.porcentaje_costos_reales = porcentaje
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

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


    # SEGUIMIENTO DE DATOS REALES (recordatorio de carga)

    def meses_finalizados(self, empresa):
        """
        Indices (0..11) de los meses ya finalizados del año BASE de la empresa.
        - Si el año base ya es pasado (anio_base < año calendario): los 12 meses.
        - Si es el año en curso: los meses ya transcurridos (range(mes_actual-1)).
        - Si fuese futuro: ninguno.
        """
        if empresa is None:
            return []
        hoy = datetime.date.today()
        if empresa.anio_base < hoy.year:
            return list(range(12))
        if empresa.anio_base == hoy.year:
            return list(range(hoy.month - 1))      # 0..mes_actual-2
        return []

    def _mes_tiene_dato_real(self, empresa, mes):
        for u in empresa.unidades:
            if mes < len(u.ventas_reales) and u.ventas_reales[mes]:
                return True
            costos_reales = getattr(u, "costos_reales", [])
            if mes < len(costos_reales) and costos_reales[mes]:
                return True
        for c in empresa.cuentas_contables:
            gastos_reales = getattr(c, "gastos_reales", [])
            if mes < len(gastos_reales) and gastos_reales[mes]:
                return True
        return False

    def meses_pendientes_datos_reales(self, empresa):
        """
        Meses ya finalizados del año en curso que todavía no tienen ningún
        dato real cargado (ni ventas, ni costos, ni gastos).
        """
        if empresa is None:
            return []
        return [
            mes for mes in self.meses_finalizados(empresa)
            if not self._mes_tiene_dato_real(empresa, mes)
        ]

    # alias semántico para el diálogo de cierre de año
    def meses_finalizados_sin_dato(self, empresa):
        """Meses finalizados sin ningún real (usado para avisar antes de cerrar)."""
        return self.meses_pendientes_datos_reales(empresa)


    # CIERRE DE AÑO / HISTORIAL

    def debe_cerrar_anio(self, empresa):
        """True si el año base de la empresa quedó por detrás del calendario."""
        if empresa is None:
            return False
        return empresa.anio_base < datetime.date.today().year

    def cerrar_anio(self, empresa):
        """
        Cierra el ejercicio: archiva el año en el historial, mueve los reales a
        'año pasado', deja los reales en blanco y avanza el año base.
        """
        empresa.cerrar_anio()
        self.gestor.guardar_estado()
        self.estructura_empresa_cambiada.emit()

    def anios_historial(self, empresa):
        """Años cerrados disponibles en el historial (más reciente primero)."""
        if empresa is None:
            return []
        anios = [h.get("anio") for h in empresa.historial if h.get("anio") is not None]
        return sorted(anios, reverse=True)

    def empresa_historica(self, empresa, anio):
        """
        Reconstruye una Empresa (transitoria, solo lectura) a partir del snapshot
        del año pedido. No se agrega al gestor: sirve únicamente para renderizar.
        """
        if empresa is None:
            return None
        for h in empresa.historial:
            if h.get("anio") == anio:
                return Empresa(h)
        return None


    # SERIES COMPARATIVAS (real vs proyectado) PARA GRAFICOS

    @staticmethod
    def _serie_total(items, fn_por_item):
        """Suma mes a mes (12) de una serie obtenida por item."""
        total = [0.0] * 12
        for item in items:
            valores = fn_por_item(item) or []
            for mes in range(12):
                if mes < len(valores):
                    total[mes] += valores[mes]
        return total

    def _items_y_funciones(self, empresa, categoria):
        """
        Devuelve (items, real_fn, proy_fn) por categoría. Centraliza qué valor real
        y qué valor proyectado le corresponde a cada item, para que TODAS las series
        (real, proyectada, overlay) usen exactamente lo mismo que muestran las tablas.
        Los costos reales pasan por obtener_costos_reales() (respeta modo manual/%).
        """
        if categoria == "ventas":
            return (empresa.unidades,
                    lambda u: u.ventas_reales,
                    lambda u: empresa.proyectar_ventas(u))
        if categoria == "costos":
            return (empresa.unidades,
                    lambda u: u.obtener_costos_reales(),
                    lambda u: empresa.proyectar_costos(u))
        if categoria == "gastos":
            return (empresa.cuentas_contables,
                    lambda c: getattr(c, "gastos_reales", []),
                    lambda c: empresa.proyectar_gastos(c))
        return ([], lambda x: [], lambda x: [])

    def serie_proyectada_total(self, empresa, categoria):
        """Serie proyectada agregada (12 meses) para 'ventas' | 'costos' | 'gastos'."""
        items, _real_fn, proy_fn = self._items_y_funciones(empresa, categoria)
        return self._serie_total(items, proy_fn)

    def serie_real_total(self, empresa, categoria):
        """Serie real agregada (12 meses); 0 en los meses todavía no cargados."""
        items, real_fn, _proy_fn = self._items_y_funciones(empresa, categoria)
        return self._serie_total(items, real_fn)

    def serie_overlay_total(self, empresa, categoria):
        """
        Serie agregada (12 meses) con overlay POR ITEM: para cada unidad/cuenta usa
        su dato REAL cuando existe (>0) y su proyección cuando todavía no lo tiene,
        y recién después suma. Es EXACTAMENTE lo que muestran las tablas de la tab
        «Presupuesto Real» en su fila TOTAL (por eso el % Fact de ventas da 100%).

        Hacerlo a nivel agregado (sumar reales y recién ahí decidir) daba un total
        más chico cuando algunas unidades tenían real y otras no en el mismo mes:
        descartaba la proyección de las no cargadas y el % superaba el 100%.
        """
        items, real_fn, proy_fn = self._items_y_funciones(empresa, categoria)
        total = [0.0] * 12
        for item in items:
            real = real_fn(item) or []
            proy = proy_fn(item) or []
            for m in range(12):
                rv = real[m] if m < len(real) else 0
                pv = proy[m] if m < len(proy) else 0
                total[m] += rv if rv > 0 else pv
        return total

    def facturacion_anual_proyectada(self, empresa):
        """Total anual de ventas proyectadas (denominador de los % de participación)."""
        return sum(self.serie_proyectada_total(empresa, "ventas"))

    def facturacion_anual_real(self, empresa):
        """Total anual de ventas con overlay real (denominador de los % en la tab real)."""
        return sum(self.serie_overlay_total(empresa, "ventas"))

    def resumen_series(self, empresa, modo):
        """
        Devuelve {'ventas','costos','gastos'} con la serie de 12 meses según el
        modo: 'proyectado' (todo proyectado) o 'real' (overlay real/proyectado).
        Se usa para armar la tabla Resumen (resultado bruto y renta neta).
        """
        if modo == "real":
            fuente = self.serie_overlay_total
        else:
            fuente = self.serie_proyectada_total
        return {
            "ventas": fuente(empresa, "ventas"),
            "costos": fuente(empresa, "costos"),
            "gastos": fuente(empresa, "gastos"),
        }

    def comparativa_real_vs_proyectado(self, empresa, categoria):
        """
        Devuelve dict con proyectado/real/meses_con_real y los acumulados de los
        meses que tienen dato real (para medir el desvío de forma comparable).
        """
        proyectada = self.serie_proyectada_total(empresa, categoria)
        real = self.serie_real_total(empresa, categoria)
        meses_con_real = [m for m in range(12) if real[m] > 0]

        acum_proy = sum(proyectada[m] for m in meses_con_real)
        acum_real = sum(real[m] for m in meses_con_real)
        desvio_abs = acum_real - acum_proy
        desvio_pct = (desvio_abs / acum_proy * 100) if acum_proy else 0.0

        return {
            "proyectada": proyectada,
            "real": real,
            "meses_con_real": meses_con_real,
            "acum_proyectado": acum_proy,
            "acum_real": acum_real,
            "desvio_abs": desvio_abs,
            "desvio_pct": desvio_pct,
        }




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
    


