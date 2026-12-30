from contextlib import contextmanager
from copy import deepcopy
from functools import wraps

from PySide6.QtCore import QObject, Signal

from backend.categoria import COSTOS, GASTOS, TODAS, categoria_economica
from backend.componenteCosto import ComponenteCosto
from backend.cuentaContable import CuentaContable
from backend.empresa import Empresa
from backend.helpers_json import leer_empresa_de_ejemplo
from backend import escenario_simulado as simulacion
from backend.rubro import ElementoRubro, Rubro
from backend.serie_mensual import SerieMensual
from backend.unidadDeNegocio import UnidadDeNegocio
from helpers.calendario import (
    MES_NOVIEMBRE, MESES_DEL_ANIO, anio_actual, indices_meses_finalizados,
    meses_transcurridos,
)

#: Mes (1..12) desde el que se ofrece planificar el año siguiente: octubre.
MES_PARA_PLANIFICAR = 10


def recalcula_proyeccion(metodo):
    """
    Toda edicion de un parametro economico termina igual: recalcular la
    proyeccion, persistir y avisarle a la UI. Antes esas tres lineas estaban
    copiadas al final de cada setter del controlador.
    """
    @wraps(metodo)
    def envoltorio(self, empresa, *args, **kwargs):
        resultado = metodo(self, empresa, *args, **kwargs)
        self.reflejar_cambio_en_proyeccion(empresa)
        return resultado
    return envoltorio


def notifica_cambio_de_valores(metodo):
    """Variante para cambios que no alteran la proyeccion pero si lo que se ve."""
    @wraps(metodo)
    def envoltorio(self, empresa, *args, **kwargs):
        resultado = metodo(self, empresa, *args, **kwargs)
        self._avisar_cambio_de_valores()
        return resultado
    return envoltorio


def notifica_cambio_de_estructura(metodo):
    """
    Para altas, bajas y renombres: cambia la cantidad de filas de las tablas.
    Si el metodo devuelve False (validacion que no paso), no avisa nada.
    """
    @wraps(metodo)
    def envoltorio(self, *args, **kwargs):
        resultado = metodo(self, *args, **kwargs)
        if resultado is not False:
            self._avisar_cambio_de_estructura()
        return resultado
    return envoltorio


class EmpresaController(QObject):

    # Senales
    empresa_lista_cambiada = Signal()       # refrescar selector
    estructura_empresa_cambiada = Signal()  # refrescar tablas (filas nuevas)
    valor_unidades_cambiado = Signal()      # refrescar totales y kpis

    def __init__(self, gestor):
        super().__init__()
        self.gestor = gestor
        # Lo pone DatosExternosController: IPC, dolar e inflacion del rubro que
        # vienen de afuera y se aplican a cada empresa.
        self.datos_externos = None
        # Cambios acumulados mientras dura un `en_lote()` (None = sin lote).
        self._lote = None

    def reflejar_cambio_en_proyeccion(self, empresa):
        if self._lote is not None:
            if not any(e is empresa for e in self._lote["proyeccion"]):
                self._lote["proyeccion"].append(empresa)
            return
        empresa.calcular_proyeccion()
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

    def _avisar_cambio_de_valores(self):
        if self._lote is not None:
            self._lote["valores"] = True
            return
        self.gestor.guardar_estado()
        self.valor_unidades_cambiado.emit()

    def _avisar_cambio_de_estructura(self):
        if self._lote is not None:
            self._lote["estructura"] = True
            return
        # Borrar una cuenta cambia el gasto mensual, y con el el objetivo de venta.
        for empresa in [*self.gestor.empresas, *self.gestor.planes_abiertos()]:
            empresa.calcular_proyeccion()
        self.estructura_empresa_cambiada.emit()

    @contextmanager
    def en_lote(self):
        """
        Agrupa muchas ediciones en una sola: pegar un bloque de Excel escribe una
        celda por vez, y cada una recalculaba la proyección, guardaba el archivo y
        refrescaba las pantallas. Dentro del lote eso se anota y se hace UNA vez
        al salir. (En la tabla de Inflación, además, el refresco reconstruye la
        tabla: hacerlo a mitad del pegado la borraba mientras se escribía.)
        """
        if self._lote is not None:          # lote anidado: manda el de afuera
            yield
            return
        self._lote = {"proyeccion": [], "valores": False, "estructura": False}
        try:
            yield
        finally:
            lote, self._lote = self._lote, None
            for empresa in lote["proyeccion"]:
                self.reflejar_cambio_en_proyeccion(empresa)
            if lote["valores"] and not lote["proyeccion"]:
                self._avisar_cambio_de_valores()
            if lote["estructura"]:
                self._avisar_cambio_de_estructura()

    # ------------------------------- creacion -------------------------------

    def crear_empresa(self, nombre, margen, rentabilidad):
        if not nombre:
            raise ValueError("El nombre no puede estar vacío")
        nueva = self.gestor.crear_nueva_empresa(nombre, margen or 0, rentabilidad or 0)
        self._aplicar_datos_externos(nueva)
        self.empresa_lista_cambiada.emit()
        return nueva

    def crear_empresa_de_ejemplo(self):
        """Agrega la empresa de ejemplo (acrílicos) que viaja con el programa."""
        datos = leer_empresa_de_ejemplo()
        nombre = datos.get("nombre") or "Ejemplo"
        existentes = {e.nombre for e in self.obtener_empresas()}
        if nombre in existentes:
            n = 2
            while f"{nombre} ({n})" in existentes:
                n += 1
            nombre = f"{nombre} ({n})"
        nueva = self.gestor.agregar_empresa_desde_datos(datos, nombre)
        self._aplicar_datos_externos(nueva)
        nueva.calcular_proyeccion()
        self.empresa_lista_cambiada.emit()
        return nueva

    # Cada alta arma su item con sus propios datos; agregarlo es igual para todos.

    @notifica_cambio_de_estructura
    def crear_unidad(self, id_empresa, nombre, ventas_pasadas, costos, ventas_reales):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return self.gestor.agregar(empresa.unidades, UnidadDeNegocio({
            "nombre": nombre or "Sin nombre",
            "ventas_pasadas": ventas_pasadas,
            "costos": costos,
            "ventas_reales": ventas_reales,
        }))

    @notifica_cambio_de_estructura
    def crear_cuenta_contable(self, id_empresa, nombre, gastos):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return self.gestor.agregar(empresa.cuentas_contables, CuentaContable({
            "nombre": nombre or "Sin nombre",
            "gastos_mensuales": gastos,
        }))

    @notifica_cambio_de_estructura
    def crear_componente_costo(self, id_empresa, nombre):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return self.gestor.agregar(empresa.componentes_costo, ComponenteCosto(
            {"nombre": nombre or "Componente"}, empresa))

    @notifica_cambio_de_estructura
    def crear_rubro(self, id_empresa, nombre, incidencia):
        empresa = self.gestor.buscar_empresa(id_empresa)
        return self.gestor.agregar(empresa.rubros, Rubro({
            "nombre": nombre or "Sin nombre",
            "incidencia": incidencia or 0.0,
        }))

    @notifica_cambio_de_estructura
    def crear_elemento(self, rubro, nombre, incidencia, costo_ene, costo_dic):
        return self.gestor.agregar(rubro.elementos, ElementoRubro({
            "nombre": nombre or "Sin nombre",
            "incidencia": incidencia or 0.0,
            "precio_enero": costo_ene or 0.0,
            "precio_diciembre": costo_dic or 0.0,
        }))

    # ------------------------------- eliminacion ------------------------------

    def eliminar_empresa(self, id):
        self.gestor.cerrar_plan(self.gestor.buscar_empresa(id))
        self.gestor.eliminar(self.gestor.empresas, id)

    @notifica_cambio_de_estructura
    def eliminar_item(self, coleccion, item):
        """Saca `item` de la coleccion donde vive (`empresa.unidades`, `rubro.elementos`, ...)."""
        return self.gestor.eliminar(coleccion, item.id)

    # ---------------------------- renombrar y editar ---------------------------

    def renombrar_empresa(self, id_empresa, nombre):
        if not (nombre or "").strip():
            return False
        self.gestor.renombrar(self.gestor.buscar_empresa(id_empresa), nombre.strip())
        self.empresa_lista_cambiada.emit()
        return True

    @notifica_cambio_de_estructura
    def renombrar_item(self, item, nombre):
        """Sirve para cualquier item: unidad, componente, cuenta, rubro o elemento."""
        if not (nombre or "").strip():
            return False
        self.gestor.renombrar(item, nombre.strip())
        return True

    @notifica_cambio_de_estructura
    def actualizar_campo(self, item, campo, valor):
        """Un dato suelto de un rubro o de un elemento (incidencia, precios)."""
        self.gestor.actualizar_campo(item, campo, valor)
        return True

    # --------------------------- parametros economicos ---------------------------

    @recalcula_proyeccion
    def actualizar_margen(self, empresa, valor):
        empresa.cambiar_margen(valor)

    @recalcula_proyeccion
    def actualizar_dolar(self, empresa, valor):
        empresa.cambiar_cotizacion(valor)

    @recalcula_proyeccion
    def usar_dolar_propio(self, empresa, propio):
        empresa.usar_dolar_propio(propio)

    @recalcula_proyeccion
    def actualizar_ganancia(self, empresa, valor):
        empresa.cambiar_renta_deseada(valor)

    @notifica_cambio_de_valores
    def actualizar_venta_promedio(self, empresa, valor):
        empresa.cambiar_venta_promedio(valor)

    @notifica_cambio_de_valores
    def actualizar_dias_venta_mes(self, empresa, dias):
        empresa.cambiar_dias_venta_mes(dias)

    @recalcula_proyeccion
    def actualizar_moneda_ganancia(self, empresa, moneda):
        empresa.cambiar_moneda(moneda)

    @recalcula_proyeccion
    def actualizar_modo_gasto_mensual(self, empresa, modo):
        empresa.cambiar_modo_gasto(modo)

    @recalcula_proyeccion
    def actualizar_gasto_mensual_manual(self, empresa, valor):
        empresa.cambiar_gasto(valor)

    @recalcula_proyeccion
    def actualizar_mes(self, empresa, datos, periodo, mes, valor):
        """
        Escribe un mes de `datos` (`unidad.ventas`, `item.costos`, `cuenta.gastos`).
        `periodo` es PASADO o REAL.
        """
        datos.fijar_mes(periodo, mes, valor)
        return True

    # ------------------------------ modo de costos ------------------------------

    # El modo y el % se eligen solo en «Datos», y de ahi los toman la proyeccion y
    # el presupuesto real. Estas dos tienen que avisar: sin el aviso, las otras
    # pantallas se quedaban mostrando el costo viejo.

    @notifica_cambio_de_valores
    def actualizar_modo_costos(self, empresa, item, modo):
        carga = item.costos.carga_pasada
        if modo == "manual":
            carga.usar_manual()
        else:
            carga.usar_porcentaje(carga.porcentaje)

    @notifica_cambio_de_valores
    def actualizar_porcentaje_costo(self, empresa, item, porcentaje):
        item.costos.carga_pasada.porcentaje = porcentaje

    @notifica_cambio_de_valores
    def actualizar_crecimiento_unidad(self, empresa, item, crecimiento):
        item.crecimiento = crecimiento
        return True

    # -------------------------- parametros de inflacion --------------------------

    @recalcula_proyeccion
    def actualizar_inflacion_mensual(self, empresa, mes, valor):
        empresa.inflaciones_mensuales = self._con_mes(
            empresa.inflaciones_mensuales, mes, valor, relleno=0.0)
        return True

    @recalcula_proyeccion
    def actualizar_inflacion_dic_anterior(self, empresa, valor):
        empresa.inflacion_dic_anterior = valor
        return True

    @recalcula_proyeccion
    def actualizar_inflacion_mensual_real(self, empresa, mes, valor):
        """`valor=None` borra el dato real: el mes vuelve a mostrar la proyeccion."""
        empresa.inflaciones_mensuales_reales = self._con_mes(
            empresa.inflaciones_mensuales_reales, mes, valor, relleno=None)
        return True

    @recalcula_proyeccion
    def actualizar_inflacion_dic_anterior_real(self, empresa, valor):
        empresa.inflacion_dic_anterior_real = valor
        return True

    @notifica_cambio_de_valores
    def actualizar_modo_inflacion_rubro(self, empresa, modo):
        empresa.cambiar_modo_inflacion_rubro(modo)

    @notifica_cambio_de_valores
    def elegir_rubro_consultora(self, empresa, rubro):
        """La inflacion del rubro pasa a ser la que carga la consultora para `rubro`."""
        empresa.elegir_rubro_consultora(rubro)
        self._aplicar_datos_externos(empresa)

    def rubros_consultora(self):
        """Rubros de actividad que la consultora cargo en su planilla."""
        if self.datos_externos is None:
            return []
        return self.datos_externos.datos.rubros()

    @notifica_cambio_de_valores
    def actualizar_inflacion_rubro_manual(self, empresa, valor):
        empresa.cambiar_inflacion_rubro_manual(valor)

    def obtener_inflacion_rubro_calculada(self, empresa):
        """Inflacion del rubro calculada (suma de rubros), en %."""
        return empresa.calcular_inflacion_del_rubro()

    @staticmethod
    def _con_mes(valores, mes, valor, relleno):
        """
        Escribe un mes en una lista de inflaciones. No usa SerieMensual porque la
        serie real admite None ("todavia no cargada"), que no es lo mismo que 0.
        """
        completos = list(valores or [])
        completos += [relleno] * (MESES_DEL_ANIO - len(completos))
        completos[mes] = valor
        return completos

    # -------------------------------- consultas --------------------------------

    def obtener_empresas(self):
        return self.gestor.empresas

    def obtener_unidades(self, id_empresa):
        return self.gestor.buscar_empresa(id_empresa).unidades

    def obtener_ventas_mensuales_proyectadas(self, empresa):
        ventas = empresa.proyeccion.get("ventas_mensuales", 0)
        if isinstance(ventas, list):
            return ventas[0] if ventas else 0
        return ventas

    def obtener_ventas_anuales_proyectadas(self, empresa):
        ventas = empresa.proyeccion.get("ventas_anuales", 0)
        if isinstance(ventas, list):
            return sum(ventas)
        return ventas

    def obtener_total_facturado_ventas_pasadas(self, id_empresa):
        return self.gestor.obtener_total_ventas_pasadas(id_empresa)

    # ------------------------------- proyecciones -------------------------------

    def obtener_venta_proyectada(self, empresa, unidad, escenario=None):
        return empresa.proyectar_ventas(unidad, escenario)

    def obtener_costo_proyectado(self, empresa, item, escenario=None):
        return empresa.proyectar_costos(item, escenario)

    def obtener_gasto_proyectado(self, empresa, cuenta, escenario=None):
        return empresa.proyectar_gastos(cuenta, escenario)

    # Mismas proyecciones pero con la inflacion REAL efectiva: es el fondo gris de
    # la tab «Presupuesto Real», que muta a medida que se carga la inflacion real.

    def obtener_venta_proyectada_real(self, empresa, unidad):
        return empresa.proyectar_ventas(unidad, empresa.escenario_real())

    def obtener_costo_proyectado_real(self, empresa, item):
        return empresa.proyectar_costos(item, empresa.escenario_real())

    def obtener_gasto_proyectado_real(self, empresa, cuenta):
        return empresa.proyectar_gastos(cuenta, empresa.escenario_real())

    # ---------------------------------- series ----------------------------------

    def serie_proyectada_total(self, empresa, categoria, escenario=None):
        """Serie proyectada agregada (12 meses) para 'ventas' | 'costos' | 'gastos'."""
        return empresa.proyector(escenario).total(categoria_economica(categoria))

    def serie_real_total(self, empresa, categoria):
        """Serie real agregada (12 meses); 0 en los meses todavia no cargados."""
        cat = categoria_economica(categoria)
        return SerieMensual.sumatoria(cat.items(empresa), cat.serie_real)

    def serie_pasada_total(self, empresa, categoria):
        """Serie del AÑO PASADO (12 meses)."""
        cat = categoria_economica(categoria)
        return SerieMensual.sumatoria(cat.items(empresa), cat.serie_pasada)

    def serie_overlay_total(self, empresa, categoria, inflacion_real=True):
        """
        Serie agregada con overlay POR ITEM: para cada unidad o cuenta usa su dato
        REAL cuando existe y su proyeccion cuando todavia no lo tiene, y recien
        despues suma. Es exactamente lo que muestra la fila TOTAL de las tablas de
        «Presupuesto Real» (por eso el % Fact. de ventas da 100%).

        Hacerlo al reves (sumar los reales y recien ahi decidir) daba un total mas
        chico cuando algunas unidades tenian real y otras no en el mismo mes.
        """
        cat = categoria_economica(categoria)
        proyector = empresa.proyector(empresa.escenario_real() if inflacion_real else None)
        return SerieMensual.sumatoria(cat.items(empresa), lambda item: SerieMensual.superpuesta(
            cat.serie_real(item), cat.proyectar(proyector, item)))

    def resumen_series(self, empresa, modo):
        """
        {'ventas','costos','gastos'} segun el modo: 'proyectado', 'real' (overlay
        con inflacion real) o 'pasado'. Alimenta la tabla Resumen.
        """
        fuentes = {
            "real": self.serie_overlay_total,
            "pasado": self.serie_pasada_total,
        }
        fuente = fuentes.get(modo, self.serie_proyectada_total)
        return {cat.nombre: fuente(empresa, cat) for cat in TODAS}

    def comparativa_real_vs_proyectado(self, empresa, categoria):
        """
        Proyectado vs real con los acumulados de los meses que ya tienen dato,
        para medir el desvio de forma comparable.
        """
        proyectada = self.serie_proyectada_total(empresa, categoria)
        real = self.serie_real_total(empresa, categoria)
        meses_con_real = [m for m in range(MESES_DEL_ANIO) if real[m] > 0]

        acum_proy = sum(proyectada[m] for m in meses_con_real)
        acum_real = sum(real[m] for m in meses_con_real)
        desvio_abs = acum_real - acum_proy

        return {
            "proyectada": proyectada,
            "real": real,
            "meses_con_real": meses_con_real,
            "acum_proyectado": acum_proy,
            "acum_real": acum_real,
            "desvio_abs": desvio_abs,
            "desvio_pct": (desvio_abs / acum_proy * 100) if acum_proy else 0.0,
        }

    # ------------------------------ tarjetas KPI ------------------------------

    def serie_ventas_pasadas_mensual(self, empresa):
        """Total mes a mes (12) de las ventas del año pasado. Sirve de sparkline."""
        return self.serie_pasada_total(empresa, "ventas")

    def facturacion_anual_proyectada(self, empresa):
        """Total anual de ventas proyectadas (denominador de los % de participacion)."""
        return self.serie_proyectada_total(empresa, "ventas").total()

    def facturacion_anual_real(self, empresa):
        """Total anual de ventas con overlay real (denominador de los % en la tab real)."""
        return self.serie_overlay_total(empresa, "ventas").total()

    def facturacion_anual_pasada(self, empresa):
        """Total anual de ventas del año pasado (denominador de los % en la tab Ventas)."""
        return self.serie_pasada_total(empresa, "ventas").total()

    def variacion_objetivo_vs_pasado(self, empresa):
        """Variacion % del objetivo anual contra lo facturado el año pasado."""
        return self._variacion(empresa.total_anio_pasado(),
                               self.obtener_ventas_anuales_proyectadas(empresa))

    def variacion_historico_vs_anterior(self, empresa):
        """Variacion % del año pasado contra el anterior a ese, segun el historial."""
        previa = self.empresa_historica(empresa, empresa.anio_base - 1)
        if previa is None:
            return None
        return self._variacion(previa.total_anio_pasado(), empresa.total_anio_pasado())

    @staticmethod
    def _variacion(base, actual):
        """Variacion porcentual, o None si no hay base contra la cual comparar."""
        if not base:
            return None
        return (actual - base) / base * 100

    # -------------------- seguimiento de la carga de datos reales --------------------

    def meses_finalizados(self, empresa):
        """Indices (0..11) de los meses ya finalizados del año BASE de la empresa."""
        if empresa is None:
            return []
        return indices_meses_finalizados(empresa.anio_base)

    def faltantes_datos_reales(self, empresa):
        """
        Para los meses ya finalizados, que sigue sin cargarse:
        {"ventas": [meses], "costos": [meses], "gastos": [meses], "inflación": [meses]}
        Un mes falta mientras quede alguna unidad, costo o cuenta sin su dato
        (ver `items_sin_dato_real`), no solo si esta vacio del todo.
        """
        faltantes = {cat.nombre: [] for cat in TODAS}
        faltantes["inflación"] = []
        if empresa is None:
            return faltantes

        meses = self.meses_finalizados(empresa)
        for cat in TODAS:
            faltantes[cat.nombre] = list(self.items_sin_dato_real(empresa, cat, meses))
        faltantes["inflación"] = [
            mes for mes in meses if not self._inflacion_real_cargada(empresa, mes)]
        return faltantes

    def items_sin_dato_real(self, empresa, categoria, meses):
        """
        {mes: [items]} de `meses` a los que les falta cargar algo de `categoria`.

        A un item le falta el dato si no tiene real y la proyeccion esperaba algo:
        el que tampoco se proyecta (una unidad que ese mes no vende) no se reclama.
        Un costo en «% sobre ventas» tampoco, porque sale solo de las ventas; si
        no esta, lo que falta es la venta.

        La lista vacia significa que la categoria entera esta sin cargar y no se
        esperaba nada en particular (una empresa sin datos del año pasado).
        """
        cat = categoria_economica(categoria)
        a_cargar = [item for item in cat.items(empresa)
                    if cat is not COSTOS or not item.costos.carga_pasada.es_porcentual()]
        if cat is COSTOS and not a_cargar and empresa.items_costo():
            return {}
        proyector = empresa.proyector(empresa.escenario_real())
        series = [(item, cat.serie_real(item), cat.proyectar(proyector, item))
                  for item in a_cargar]
        faltan = {}
        for mes in meses:
            items = [item for item, real, esperado in series if esperado[mes] and not real[mes]]
            if items or not self._categoria_cargada(empresa, cat, mes):
                faltan[mes] = items
        return faltan

    def detalle_datos_reales_faltantes(self, empresa):
        """
        Lo mismo que `faltantes_datos_reales` con nombre y apellido, para el
        «Ver detalle» del aviso: {"ventas": [([nombres], [meses]), ...], ...}.
        Junta los items a los que les faltan los mismos meses; sin nombres = a
        toda la categoria.
        """
        detalle = {}
        if empresa is None:
            return detalle
        meses = self.meses_finalizados(empresa)
        for cat in TODAS:
            enteros, por_item = [], {}
            todos = len(list(cat.items(empresa)))
            for mes, items in self.items_sin_dato_real(empresa, cat, meses).items():
                if not items or len(items) == todos:
                    enteros.append(mes)
                    continue
                for item in items:
                    por_item.setdefault(item.referencia(), (item.nombre, []))[1].append(mes)
            grupos = {}
            for nombre, faltan in por_item.values():
                grupos.setdefault(tuple(faltan), []).append(nombre)
            detalle[cat.nombre] = ([([], enteros)] if enteros else []) + [
                (nombres, list(faltan)) for faltan, nombres in grupos.items()]
        return detalle

    def meses_pendientes_datos_reales(self, empresa):
        """Meses finalizados sin NINGUN dato real (ni ventas, ni costos, ni gastos)."""
        if empresa is None:
            return []
        return [
            mes for mes in self.meses_finalizados(empresa)
            if not any(self._categoria_cargada(empresa, cat, mes) for cat in TODAS)
        ]

    def meses_cargados_en_parte(self, empresa):
        """Meses finalizados con algun dato real, pero no todos."""
        faltantes = self.faltantes_datos_reales(empresa)
        incompletos = {mes for cat in TODAS for mes in faltantes[cat.nombre]}
        return sorted(incompletos - set(self.meses_pendientes_datos_reales(empresa)))

    # alias semantico para el dialogo de cierre de año
    def meses_finalizados_sin_dato(self, empresa):
        return self.meses_pendientes_datos_reales(empresa)

    def hay_datos_reales_pendientes(self, empresa):
        """True si falta cargar ventas, costos, gastos o inflacion de un mes finalizado."""
        return any(self.faltantes_datos_reales(empresa).values())

    @staticmethod
    def _categoria_cargada(empresa, categoria, mes):
        return any(categoria.serie_real(item)[mes] for item in categoria.items(empresa))

    @staticmethod
    def _inflacion_real_cargada(empresa, mes):
        reales = empresa.inflaciones_mensuales_reales or []
        return mes < len(reales) and reales[mes] is not None

    # --------------------------- cierre de año / historial ---------------------------

    def debe_cerrar_anio(self, empresa):
        """True si el año base de la empresa quedo por detras del calendario."""
        return empresa is not None and empresa.anio_base < anio_actual()

    @notifica_cambio_de_estructura
    def cerrar_anio(self, empresa):
        """
        Archiva el año en el historial, mueve los reales a 'año pasado', deja los
        reales en blanco y avanza el año base. Si el año nuevo ya tenia un plan,
        sus supuestos pasan a la empresa.

        Primero se ensaya sobre una copia: si algo falla, el error salta ahi y la
        empresa queda como estaba, en vez de con el año cerrado a medias.
        """
        self.gestor.anotar_planes()
        ensayo = Empresa(deepcopy(empresa.to_dict()))
        ensayo.cerrar_anio()
        Empresa(deepcopy(ensayo.to_dict()))     # lo cerrado se puede volver a abrir

        self.gestor.cerrar_plan(empresa)
        empresa.cerrar_anio()
        # Cambio el año: el IPC que corresponde ahora es el del año nuevo.
        self._aplicar_datos_externos(empresa)
        self.gestor.guardar_estado()

    def cierre_deja_gastos_en_cero(self, empresa):
        """
        True si, al cerrar, los gastos proyectados del año nuevo quedarian en cero:
        se proyectan desde noviembre y ese mes no tiene gastos reales.
        """
        return (bool(empresa.cuentas_contables)
                and not self._categoria_cargada(empresa, GASTOS, MES_NOVIEMBRE))

    # ---------------------------- plan del año siguiente ----------------------------

    def plan_abierto(self, empresa):
        """El plan de `empresa` si se esta trabajando en el, o None."""
        return self.gestor.plan_abierto(empresa)

    def conviene_planificar(self, empresa):
        """
        True si vale la pena ofrecer el plan a la vista: ya se empezo, o el año de
        la empresa esta en su ultimo trimestre (o termino). Antes, va en el menu.
        """
        if empresa is None:
            return False
        return (bool(empresa.supuestos_del_plan(empresa.anio_base + 1))
                or meses_transcurridos(empresa.anio_base) >= MES_PARA_PLANIFICAR)

    @notifica_cambio_de_estructura
    def abrir_plan(self, empresa):
        """Pasa a trabajar en el año siguiente. El año en curso sigue abierto."""
        return self.gestor.abrir_plan(empresa, self._poner_datos_externos)

    @notifica_cambio_de_estructura
    def cerrar_plan(self, empresa):
        """Vuelve al año en curso; el plan queda guardado."""
        self.gestor.cerrar_plan(empresa)

    @notifica_cambio_de_estructura
    def reiniciar_plan(self, empresa):
        """Borra lo que se cambio en el plan: vuelve a los supuestos del año en curso."""
        self.gestor.cerrar_plan(empresa)
        empresa.plan_siguiente = None
        return self.gestor.abrir_plan(empresa, self._poner_datos_externos)

    def rehacer_planes(self):
        """Llegaron datos de afuera: los planes abiertos se rearman con ellos."""
        for plan in self.gestor.planes_abiertos():
            self.gestor.abrir_plan(plan.empresa, self._poner_datos_externos)

    def _poner_datos_externos(self, empresa):
        if self.datos_externos is not None:
            self.datos_externos.poner_en(empresa)

    def _aplicar_datos_externos(self, empresa):
        if self.datos_externos is not None:
            self.datos_externos.aplicar_a(empresa)

    def anios_historial(self, empresa):
        """Años cerrados disponibles en el historial (mas reciente primero)."""
        if empresa is None:
            return []
        anios = [h.get("anio") for h in empresa.historial if h.get("anio") is not None]
        return sorted(anios, reverse=True)

    def empresa_historica(self, empresa, anio):
        """
        Reconstruye una Empresa transitoria (solo lectura) desde el snapshot del
        año pedido. No se agrega al gestor: sirve unicamente para renderizar.
        """
        if empresa is None:
            return None
        for snapshot in empresa.historial:
            if snapshot.get("anio") == anio:
                return Empresa(snapshot)
        return None

    # -------------------------------- Excel --------------------------------
    # Se importa al usarlo: openpyxl demora el arranque y se usa cada tanto.

    def nombre_de_exportacion(self, empresa):
        from backend.exportar_excel import nombre_de_archivo
        return nombre_de_archivo(empresa)

    def exportar_a_excel(self, empresa, ruta):
        """Guarda la planilla de la empresa. Si no se puede escribir, lanza OSError."""
        from backend.exportar_excel import exportar
        exportar(empresa, ruta)

    # ------------------------------ escenarios ------------------------------
    # Los escenarios solo guardan ajustes: no cambian la proyeccion ni las otras
    # pantallas, asi que alcanza con persistir (sin avisar a toda la UI).

    def obtener_escenarios(self, empresa):
        return list(empresa.escenarios) if empresa is not None else []

    def crear_escenario(self, empresa, nombre, copiar_de=None):
        datos = copiar_de.to_dict() if copiar_de is not None else {}
        datos["nombre"] = (nombre or "").strip() or "Escenario"
        return self.gestor.agregar(empresa.escenarios, simulacion.EscenarioSimulado(datos))

    def renombrar_escenario(self, escenario, nombre):
        if not (nombre or "").strip():
            return False
        self.gestor.renombrar(escenario, nombre.strip())
        return True

    def eliminar_escenario(self, empresa, escenario):
        return self.gestor.eliminar(empresa.escenarios, escenario.id)

    def agregar_ajuste(self, escenario, que, valor, desde_mes, hasta_mes, item=None):
        ajuste = escenario.agregar_ajuste(
            simulacion.Ajuste(que, valor, desde_mes, hasta_mes, item))
        self.gestor.guardar_estado()
        return ajuste

    def quitar_ajuste(self, escenario, indice):
        quitado = escenario.quitar_ajuste(indice)
        if quitado:
            self.gestor.guardar_estado()
        return quitado

    def opciones_de_items(self, empresa, que):
        """[(texto, referencia)] de los items a los que se puede apuntar un ajuste."""
        if empresa is None or que == simulacion.INFLACION:
            return []
        return [(item.nombre, item.referencia())
                for item in categoria_economica(que).items(empresa)]

    def _nombre_item_de_ajuste(self, empresa, ajuste):
        if ajuste.item is not None:
            for texto, ref in self.opciones_de_items(empresa, ajuste.que):
                if ref == ajuste.item:
                    return texto
        return None

    def describir_ajuste(self, empresa, ajuste):
        return ajuste.describir(self._nombre_item_de_ajuste(empresa, ajuste))

    def explicar_ajuste(self, empresa, ajuste):
        """El ajuste en lenguaje simple («Las ventas suben un 5 % todo el año»)."""
        return ajuste.explicar(self._nombre_item_de_ajuste(empresa, ajuste))

    def comparar_escenario(self, empresa, escenario):
        """Estado de resultados de la base y del escenario, para mostrarlos lado a lado."""
        base = simulacion.estado_de_resultados(simulacion.calcular_resultados(empresa))
        con_escenario = simulacion.estado_de_resultados(
            simulacion.calcular_resultados(empresa, escenario))
        return {"base": base, "escenario": con_escenario}

    # ------------------------------ tablero de KPIs ------------------------------

    def tablero(self, empresa):
        """
        Datos del tablero: las series del año con el dato REAL donde está cargado
        y la proyección donde todavía no (igual que la tabla Resumen real), y qué
        meses ya tienen ventas reales. El último de esos es el «último mes» de
        los indicadores; None si todavía no se cargó ninguno.

        `reales`: las mismas series SOLO con lo cargado, sin completar nada. Es lo
        único que se puede mostrar como «lo que pasó»: con una sola unidad cargada,
        `series` suma también lo proyectado de las otras.

        `incompletos`: {mes real: [categorías]} donde falta cargar algún dato, para
        avisar que lo real está a medias y que el estimado lo completó.
        """
        series = self.resumen_series(empresa, "real")
        ventas_reales = self.serie_real_total(empresa, "ventas")
        meses_reales = [m for m in range(MESES_DEL_ANIO) if ventas_reales[m]]
        reales = {clave: self.serie_real_total(empresa, clave) for clave in series}
        incompletos = {}
        for clave in series:
            for m in self.items_sin_dato_real(empresa, clave, meses_reales):
                incompletos.setdefault(m, []).append(clave)
        return {
            "series": series,
            "reales": reales,
            "meses_reales": meses_reales,
            "ultimo_mes_real": meses_reales[-1] if meses_reales else None,
            "incompletos": incompletos,
        }
