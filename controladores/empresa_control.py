import datetime

from backend.gestorEmpresa import GestorEmpresas
from backend.empresa import Empresa
from PySide6.QtCore import QObject, Signal

from helpers.helper import *
class EmpresaController(QObject):
    
    # Seniales!!!
    empresa_lista_cambiada = Signal()       #refrescar selector
    estructura_empresa_cambiada = Signal()  #refrescar tablas (filas nuevas)
    valor_unidades_cambiado = Signal()      #refrescar totales y kpis

    def __init__(self, gestor):
        super().__init__()
        self.gestor = gestor
        
    # ---------------CREACION---------------
    def crear_empresa(self, nombre, margen, rentabilidad):
        if not nombre:
            raise ValueError("El nombre no puede estar vacío")
        if not margen:
            margen = 0
        if not rentabilidad:
            rentabilidad = 0
        nueva = self.gestor.crear_nueva_empresa(nombre, margen, rentabilidad) 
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
        self.estructura_empresa_cambiada.emit()
        return nueva_unidad


    def crear_cuenta_contable(self, id_empresa, nombre, gastos):
        if not nombre:
            nombre = "Sin nombre"
        if not gastos or len(gastos) == 0:
            gastos = [0.0] * 12
        nueva_cuenta = self.gestor.crear_cuenta_contable_para_empresa(id_empresa, nombre, gastos)
        self.estructura_empresa_cambiada.emit()
        return nueva_cuenta

    def crear_componente_costo(self, id_empresa, nombre):
        if not nombre:
            nombre = "Componente"
        nuevo = self.gestor.crear_componente_costo_para_empresa(id_empresa, nombre)
        self.estructura_empresa_cambiada.emit()
        return nuevo

    def crear_rubro(self, id_empresa, nombre, incidencia):
        if not nombre:
            nombre = "Sin nombre"
        if not incidencia:
            incidencia = 0.0
        nuevo_rubro = self.gestor.crear_rubro_para_empresa(id_empresa, nombre, incidencia)
        self.estructura_empresa_cambiada.emit()
        return nuevo_rubro


    def crear_elemento(self, empresa, id_rubro, nombre, incidencia, costo_ene, costo_dic):
        if not nombre:
            nombre = "Sin nombre"
        if not incidencia:
            incidencia = 0.0
        if not costo_ene:
            costo_ene = 0.0
        if not costo_dic:
            costo_dic = 0.0
        nuevo_elemento = self.gestor.crear_elemento_para_rubro(empresa, id_rubro, nombre, incidencia, costo_ene, costo_dic)
        self.estructura_empresa_cambiada.emit()
        return nuevo_elemento

    # GETTERS
    def obtener_empresas(self):
        return self.gestor.empresas


    def obtener_unidades(self, id_empresa):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return empresa.unidades



    def obtener_ventas_mensuales_proyectadas(self, unaEmpresa):
        ventas = unaEmpresa.proyeccion.get("ventas_mensuales", 0)
        if isinstance(ventas, list):
            return ventas[0] if len(ventas) > 0 else 0
        return ventas
    
    def obtener_ventas_anuales_proyectadas(self, unaEmpresa):
        ventas = unaEmpresa.proyeccion.get("ventas_anuales", 0)
        
        if isinstance(ventas, list):
            return sum(ventas) # Si es lista, sumamos todo
        return ventas

    def obtener_total_facturado_ventas_pasadas(self, id_empresa):
        return self.gestor.obtener_total_ventas_pasadas(id_empresa)

    # ---- Datos para las tarjetas KPI (variación % y sparklines) ----

    def serie_ventas_pasadas_mensual(self, empresa):
        """Total mes a mes (12) de las ventas del año pasado. Sirve de sparkline."""
        return self._serie_total(empresa.unidades, lambda u: u.ventas_pasadas)

    def variacion_objetivo_vs_pasado(self, empresa):
        """
        Variación % del objetivo de venta anual respecto del total facturado el
        año pasado. Devuelve None si no hay base para comparar.
        """
        pasado = empresa.total_anio_pasado()
        if not pasado:
            return None
        objetivo = self.obtener_ventas_anuales_proyectadas(empresa)
        return (objetivo - pasado) / pasado * 100

    def variacion_historico_vs_anterior(self, empresa):
        """
        Variación % del histórico del año pasado (anio_base-1) respecto del año
        anterior a ese (anio_base-2), tomado del historial. None si no está.
        """
        prev = self.empresa_historica(empresa, empresa.anio_base - 1)
        if prev is None:
            return None
        base = prev.total_anio_pasado()
        if not base:
            return None
        actual = empresa.total_anio_pasado()
        return (actual - base) / base * 100

    def actualizar_campo_elemento(self, rubro, id_elemento, campo, valor):
        ok = self.gestor.actualizar_campo_elemento(rubro, id_elemento, campo, valor)
        if ok:
            self.estructura_empresa_cambiada.emit()
        return ok

    def actualizar_incidencia_rubro(self, id_empresa, id_rubro, incidencia):
        self.gestor.actualizar_incidencia_rubro(id_rubro, incidencia, id_empresa)
        self.estructura_empresa_cambiada.emit()
        
    # ELIMINACIONES


    def eliminar_empresa(self, id):
        self.gestor.eliminar_empresa(id)

    def eliminar_de_empresa(self, id_empresa, coleccion, id_item):
        self.gestor.eliminar_item_de_empresa(id_empresa, coleccion, id_item)
        self.estructura_empresa_cambiada.emit()

    def eliminar_elemento(self, id_rubro, id_elemento, id_empresa):
        self.gestor.eliminar_elemento_de_rubro(id_rubro, id_elemento, id_empresa)
        self.estructura_empresa_cambiada.emit()


    # ---------------- RENOMBRAR ---------------- 

    def renombrar_empresa(self, id_empresa, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_empresa(id_empresa, nombre.strip())
        self.empresa_lista_cambiada.emit()
        return True

    def renombrar_item(self, id_item, nuevo_nombre, empresa, lista_item):
        '''
        lista_item correspone a unidades, ccs, rubros, etc
        pasar por parametro -> empresa, empresa.unidades, id_unidad, nombre
        '''

        if not nuevo_nombre or not nuevo_nombre.strip():
            return False
        self.gestor.renombrar_item_empresa(empresa, id_item, lista_item, nuevo_nombre)
        self.estructura_empresa_cambiada.emit()
        return True


    def renombrar_elemento(self, empresa, id_rubro, id_elemento, nombre):
        if not nombre or not nombre.strip():
            return False
        self.gestor.renombrar_elemento(empresa, id_rubro, id_elemento, nombre.strip())
        self.estructura_empresa_cambiada.emit()
        return True

    # INTERACCIONES CON UI

    def actualizar_margen(self, empresa, nuevo_valor):
        empresa.cambiar_margen(nuevo_valor)
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_gasto(self, empresa, valor):
        empresa.cambiar_gasto(valor)
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_modo_gasto_mensual(self, empresa, modo):
        empresa.cambiar_modo_gasto(modo)
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_gasto_mensual_manual(self, empresa, valor):
        empresa.cambiar_gasto(valor)
        self.reflejar_cambio_en_proyeccion(empresa)
 
    def actualizar_dolar(self, empresa, valor):
        empresa.cambiar_cotizacion(valor)
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_ganancia(self, empresa, valor):
        empresa.cambiar_renta_deseada(valor)
        self.reflejar_cambio_en_proyeccion(empresa)

    def actualizar_moneda_ganancia(self, empresa, moneda):
        empresa.cambiar_moneda(moneda)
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
            valores = normalizar_largo_12(valores)
                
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


    def obtener_costo_proyectado(self, empresa, item):
        return empresa.proyectar_costos(item)


    def obtener_gasto_proyectado(self, empresa, cuenta):
        return empresa.proyectar_gastos(cuenta)

    # Proyecciones con inflación REAL efectiva (fondo gris de la tab Presupuesto Real)

    def obtener_venta_proyectada_real(self, empresa, unidad):
        return empresa.proyectar_ventas_real(unidad)

    def obtener_costo_proyectado_real(self, empresa, item):
        return empresa.proyectar_costos_real(item)

    def obtener_gasto_proyectado_real(self, empresa, cuenta):
        return empresa.proyectar_gastos_real(cuenta)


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

    # -- Inflación REAL (Presupuesto Real). valor=None borra el real (vuelve a la proyectada) --

    def actualizar_inflacion_mensual_real(self, empresa, mes, valor):
        reales = list(empresa.inflaciones_mensuales_reales or [None] * 12)
        if len(reales) < 12:
            reales = reales + [None] * (12 - len(reales))
        reales[mes] = valor
        empresa.inflaciones_mensuales_reales = reales
        self.reflejar_cambio_en_proyeccion(empresa)
        return True

    def actualizar_inflacion_dic_anterior_real(self, empresa, valor):
        empresa.inflacion_dic_anterior_real = valor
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

    # ---- Faltantes por categoría (ventas / costos / gastos) ----

    def _ventas_cargadas(self, empresa, mes):
        return any(mes < len(u.ventas_reales) and u.ventas_reales[mes] for u in empresa.unidades)

    def _costos_cargados(self, empresa, mes):
        for u in empresa.unidades:
            cr = u.obtener_costos_reales()
            if mes < len(cr) and cr[mes]:
                return True
        return False

    def _gastos_cargados(self, empresa, mes):
        for c in empresa.cuentas_contables:
            gr = getattr(c, "gastos_reales", [])
            if mes < len(gr) and gr[mes]:
                return True
        return False

    def _inflacion_real_cargada(self, empresa, mes):
        reales = empresa.inflaciones_mensuales_reales or []
        return mes < len(reales) and reales[mes] is not None

    def faltantes_datos_reales(self, empresa):
        """
        Para los meses ya finalizados, devuelve qué sigue sin cargar:
        {"ventas": [meses], "costos": [meses], "gastos": [meses], "inflación": [meses]}
        (índices 0..11).
        """
        faltantes = {"ventas": [], "costos": [], "gastos": [], "inflación": []}
        if empresa is None:
            return faltantes
        for mes in self.meses_finalizados(empresa):
            if not self._ventas_cargadas(empresa, mes):
                faltantes["ventas"].append(mes)
            if not self._costos_cargados(empresa, mes):
                faltantes["costos"].append(mes)
            if not self._gastos_cargados(empresa, mes):
                faltantes["gastos"].append(mes)
            if not self._inflacion_real_cargada(empresa, mes):
                faltantes["inflación"].append(mes)
        return faltantes

    def hay_datos_reales_pendientes(self, empresa):
        """True si falta cargar ventas, costos, gastos o inflación de un mes finalizado."""
        f = self.faltantes_datos_reales(empresa)
        return any(f[clave] for clave in f)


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

    def _items_y_funciones(self, empresa, categoria, inflacion_real=False):
        """
        Devuelve (items, real_fn, proy_fn) por categoría. Centraliza qué valor real
        y qué valor proyectado le corresponde a cada item, para que TODAS las series
        (real, proyectada, overlay) usen exactamente lo mismo que muestran las tablas.
        Los costos reales pasan por obtener_costos_reales() (respeta modo manual/%).
        Si `inflacion_real` es True, la proyección usa la inflación REAL efectiva
        (Presupuesto Real): los meses con inflación real cargada mutan el valor gris.
        La tabla de costos incluye unidades + componentes de costo.
        """
        if categoria == "ventas":
            proy = empresa.proyectar_ventas_real if inflacion_real else empresa.proyectar_ventas
            return (empresa.unidades,
                    lambda u: u.ventas_reales,
                    proy)
        if categoria == "costos":
            proy = empresa.proyectar_costos_real if inflacion_real else empresa.proyectar_costos
            return (empresa.items_costo(),
                    lambda i: i.obtener_costos_reales(),
                    proy)
        if categoria == "gastos":
            proy = empresa.proyectar_gastos_real if inflacion_real else empresa.proyectar_gastos
            return (empresa.cuentas_contables,
                    lambda c: getattr(c, "gastos_reales", []),
                    proy)
        return ([], lambda x: [], lambda x: [])

    def serie_proyectada_total(self, empresa, categoria):
        """Serie proyectada agregada (12 meses) para 'ventas' | 'costos' | 'gastos'."""
        items, _real_fn, proy_fn = self._items_y_funciones(empresa, categoria)
        return self._serie_total(items, proy_fn)

    def serie_real_total(self, empresa, categoria):
        """Serie real agregada (12 meses); 0 en los meses todavía no cargados."""
        items, real_fn, _proy_fn = self._items_y_funciones(empresa, categoria)
        return self._serie_total(items, real_fn)

    def serie_overlay_total(self, empresa, categoria, inflacion_real=True):
        """
        Serie agregada (12 meses) con overlay POR ITEM: para cada unidad/cuenta usa
        su dato REAL cuando existe (>0) y su proyección cuando todavía no lo tiene,
        y recién después suma. Es EXACTAMENTE lo que muestran las tablas de la tab
        «Presupuesto Real» en su fila TOTAL (por eso el % Fact de ventas da 100%).
        En esa tab la proyección de fondo (gris) usa la inflación REAL efectiva.

        Hacerlo a nivel agregado (sumar reales y recién ahí decidir) daba un total
        más chico cuando algunas unidades tenían real y otras no en el mismo mes:
        descartaba la proyección de las no cargadas y el % superaba el 100%.
        """
        items, real_fn, proy_fn = self._items_y_funciones(empresa, categoria, inflacion_real)
        total = [0.0] * 12
        for item in items:
            real = real_fn(item) or []
            proy = proy_fn(item) or []
            for m in range(12):
                rv = real[m] if m < len(real) else 0
                pv = proy[m] if m < len(proy) else 0
                total[m] += rv if rv > 0 else pv
        return total

    def serie_pasada_total(self, empresa, categoria):
        """Serie del AÑO PASADO (12 meses): ventas_pasadas / costos / gastos_mes_a_mes."""
        if categoria == "ventas":
            return self._serie_total(empresa.unidades, lambda u: u.ventas_pasadas)
        if categoria == "costos":
            return self._serie_total(empresa.items_costo(), lambda i: i.obtener_costos())
        if categoria == "gastos":
            return self._serie_total(empresa.cuentas_contables, lambda c: c.gastos_mes_a_mes)
        return [0.0] * 12

    def facturacion_anual_proyectada(self, empresa):
        """Total anual de ventas proyectadas (denominador de los % de participación)."""
        return sum(self.serie_proyectada_total(empresa, "ventas"))

    def facturacion_anual_real(self, empresa):
        """Total anual de ventas con overlay real (denominador de los % en la tab real)."""
        return sum(self.serie_overlay_total(empresa, "ventas"))

    def facturacion_anual_pasada(self, empresa):
        """Total anual de ventas del año pasado (denominador de los % en la tab Ventas)."""
        return sum(self.serie_pasada_total(empresa, "ventas"))

    def resumen_series(self, empresa, modo):
        """
        Devuelve {'ventas','costos','gastos'} con la serie de 12 meses según el modo:
        'proyectado' (todo proyectado), 'real' (overlay real sobre proyección con
        inflación real) o 'pasado' (datos del año pasado).
        Se usa para armar la tabla Resumen (resultado bruto y renta neta).
        """
        if modo == "real":
            fuente = self.serie_overlay_total
        elif modo == "pasado":
            fuente = self.serie_pasada_total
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