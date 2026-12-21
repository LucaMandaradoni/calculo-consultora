"""
Escenarios de simulacion: «¿que pasa si...?» sobre la proyeccion de la empresa.

Un escenario NO copia los datos de la empresa. Guarda solo una lista de
AJUSTES sobre la proyeccion base, por ejemplo:

    - Gastos de estructura −10 % desde abril
    - Ventas de «Servicios» +5 % de julio a diciembre
    - Inflacion +2 puntos por mes desde marzo

Asi, si se corrigen los datos de la empresa (ventas del año pasado, costos,
inflacion), todos los escenarios se recalculan solos sobre la base nueva.

Como se aplica cada ajuste:

    ventas     -> multiplica la venta proyectada de cada unidad alcanzada.
    costos     -> multiplica el costo proyectado de cada item alcanzado. Los
                  costos en modo «% sobre ventas» se calculan sobre las ventas
                  YA AJUSTADAS (las de la propia unidad, o las totales para un
                  componente): si el escenario baja las ventas, baja el costo.
    gastos     -> multiplica el gasto proyectado de cada cuenta alcanzada.
    inflacion  -> suma puntos a la inflacion mensual proyectada (3 % + 2 puntos
                  = 5 %). Mueve ventas, costos mes a mes y gastos, igual que
                  si se hubiera cargado esa inflacion en la proyeccion.

Varios ajustes sobre lo mismo se acumulan (−10 % y −5 % dan −14,5 %; los
puntos de inflacion se suman).
"""

from backend.item_empresa import ItemIdentificable
from backend.serie_mensual import SerieMensual
from helpers.calendario import MESES_DEL_ANIO

VENTAS = "ventas"
COSTOS = "costos"
GASTOS = "gastos"
INFLACION = "inflacion"

QUE_AJUSTA = {
    VENTAS: "Ventas",
    COSTOS: "Costos",
    GASTOS: "Gastos de estructura",
    INFLACION: "Inflación",
}

#: Prefijo de la referencia a un item ("unidad:3"). Las unidades y los
#: componentes de costo tienen ids independientes, por eso hace falta el tipo.
TIPO_UNIDAD = "unidad"
TIPO_COMPONENTE = "componente"
TIPO_CUENTA = "cuenta"

MESES_LARGOS = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def referencia(tipo, id_item):
    return f"{tipo}:{id_item}"


def _numero(texto, por_defecto=0.0):
    try:
        return float(texto)
    except (TypeError, ValueError):
        return por_defecto


def _formatear_numero(valor):
    """10.0 -> "10", 2.5 -> "2,5" (coma decimal, como lo lee Marcelo)."""
    texto = f"{abs(valor):.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


class Ajuste:
    """Un cambio sobre la proyeccion base, en un rango de meses."""

    def __init__(self, que, valor, desde_mes=0, hasta_mes=MESES_DEL_ANIO - 1, item=None):
        if que not in QUE_AJUSTA:
            raise ValueError(f"No se puede ajustar «{que}»")
        self.que = que
        # % de cambio (−10 = baja 10 %) o, para inflacion, puntos por mes.
        self.valor = float(valor)
        self.desde_mes = max(0, min(int(desde_mes), MESES_DEL_ANIO - 1))
        self.hasta_mes = max(self.desde_mes, min(int(hasta_mes), MESES_DEL_ANIO - 1))
        # None = todos los items de la categoria; si no, "tipo:id".
        self.item = None if que == INFLACION else item

    @classmethod
    def desde_dict(cls, data):
        return cls(
            que=data.get("que", VENTAS),
            valor=_numero(data.get("valor")),
            desde_mes=data.get("desde_mes", 0),
            hasta_mes=data.get("hasta_mes", MESES_DEL_ANIO - 1),
            item=data.get("item"),
        )

    def to_dict(self):
        return {
            "que": self.que,
            "valor": self.valor,
            "desde_mes": self.desde_mes,
            "hasta_mes": self.hasta_mes,
            "item": self.item,
        }

    def aplica_en(self, mes):
        return self.desde_mes <= mes <= self.hasta_mes

    def alcanza_a(self, ref):
        return self.item is None or self.item == ref

    def factor(self):
        return 1 + self.valor / 100

    # ------------------------------------------------------------ descripcion

    def texto_meses(self):
        desde, hasta = self.desde_mes, self.hasta_mes
        if desde == 0 and hasta == MESES_DEL_ANIO - 1:
            return "todo el año"
        if hasta == MESES_DEL_ANIO - 1:
            return f"desde {MESES_LARGOS[desde]}"
        if desde == hasta:
            return f"solo en {MESES_LARGOS[desde]}"
        return f"de {MESES_LARGOS[desde]} a {MESES_LARGOS[hasta]}"

    def texto_valor(self):
        signo = "+" if self.valor >= 0 else "−"
        numero = _formatear_numero(self.valor)
        if self.que == INFLACION:
            unidad = "punto" if abs(self.valor) == 1 else "puntos"
            return f"{signo}{numero} {unidad} por mes"
        return f"{signo}{numero} %"

    def describir(self, nombre_item=None):
        """«Gastos de estructura: Alquiler −10 % desde abril»."""
        que = QUE_AJUSTA[self.que]
        if self.item is not None:
            que = f"{que} de «{nombre_item or 'un ítem que ya no existe'}»"
        return f"{que} {self.texto_valor()} {self.texto_meses()}"

    def explicar(self, nombre_item=None):
        """
        El ajuste dicho en criollo, para quien no sabe qué es «−10 %»:
        «Los gastos de estructura bajan un 10 % desde abril».
        """
        numero = _formatear_numero(abs(self.valor))
        meses = self.texto_meses()
        if self.que == INFLACION:
            if self.valor == 0:
                return f"La inflación queda igual que la proyectada {meses}"
            mas = "más alta" if self.valor > 0 else "más baja"
            unidad = "punto" if abs(self.valor) == 1 else "puntos"
            return (f"La inflación es {numero} {unidad} {mas} cada mes {meses} "
                    f"(si se esperaba 3 %, sería {_formatear_numero(max(0, 3 + self.valor))} %)")
        sujetos = {
            VENTAS: ("Las ventas", "Las ventas de «{}»"),
            COSTOS: ("Los costos", "Los costos de «{}»"),
            GASTOS: ("Los gastos de estructura", "El gasto «{}»"),
        }
        general, de_item = sujetos[self.que]
        sujeto = general if self.item is None else de_item.format(
            nombre_item or "un ítem que ya no existe")
        plural = self.item is None or self.que != GASTOS
        if self.valor == 0:
            verbo = "quedan igual" if plural else "queda igual"
            return f"{sujeto} {verbo} {meses}"
        if self.valor > 0:
            verbo = "suben" if plural else "sube"
        else:
            verbo = "bajan" if plural else "baja"
        return f"{sujeto} {verbo} un {numero} % {meses}"

    def __repr__(self):
        return f"Ajuste({self.describir()})"


class EscenarioSimulado(ItemIdentificable):
    """Un «¿que pasa si...?» con nombre, guardado dentro de la empresa."""

    NOMBRE_POR_DEFECTO = "Escenario"
    ETIQUETA = "Escenario"

    def __init__(self, data):
        super().__init__(data)
        self.ajustes = [Ajuste.desde_dict(a) for a in data.get("ajustes", [])]

    def to_dict(self):
        datos = super().to_dict()
        datos["ajustes"] = [a.to_dict() for a in self.ajustes]
        return datos

    def agregar_ajuste(self, ajuste):
        self.ajustes.append(ajuste)
        return ajuste

    def quitar_ajuste(self, indice):
        if 0 <= indice < len(self.ajustes):
            del self.ajustes[indice]
            return True
        return False

    # -------------------------------------------------------------- calculo

    def _factores(self, que, ref):
        """Factor multiplicativo de cada mes para un item."""
        factores = [1.0] * MESES_DEL_ANIO
        for ajuste in self.ajustes:
            if ajuste.que != que or not ajuste.alcanza_a(ref):
                continue
            for mes in range(MESES_DEL_ANIO):
                if ajuste.aplica_en(mes):
                    factores[mes] *= ajuste.factor()
        return SerieMensual(factores)

    def puntos_de_inflacion(self):
        """Puntos que se suman a la inflacion proyectada de cada mes."""
        puntos = [0.0] * MESES_DEL_ANIO
        for ajuste in self.ajustes:
            if ajuste.que != INFLACION:
                continue
            for mes in range(MESES_DEL_ANIO):
                if ajuste.aplica_en(mes):
                    puntos[mes] += ajuste.valor
        return SerieMensual(puntos)

    def resultados(self, empresa):
        """
        Series de 12 meses {'ventas', 'costos', 'gastos'} de la empresa con este
        escenario aplicado. Sin ajustes da exactamente la proyeccion base.
        """
        return calcular_resultados(empresa, self)


def calcular_resultados(empresa, escenario=None):
    """
    Proyeccion de la empresa con un escenario aplicado (o la base si es None).

    Repite la regla de `Empresa.proyectar_costos` («% sobre ventas» = % de las
    ventas proyectadas de la propia unidad, o de las totales si es un
    componente) pero sobre las ventas ya ajustadas.
    """
    inflacion = empresa.escenario_proyectado()
    if escenario is not None:
        puntos = escenario.puntos_de_inflacion()
        if not puntos.esta_vacia():
            inflacion = inflacion.con_puntos_extra(puntos)

    def factores(que, ref):
        if escenario is None:
            return SerieMensual([1.0] * MESES_DEL_ANIO)
        return escenario._factores(que, ref)

    ventas_por_unidad = {
        u.id: empresa.proyectar_ventas(u, inflacion).escalada(factores(VENTAS, referencia(TIPO_UNIDAD, u.id)))
        for u in empresa.unidades
    }
    ventas = SerieMensual.sumatoria(ventas_por_unidad.values(), lambda serie: serie)

    costos = SerieMensual.cero()
    items = [(TIPO_UNIDAD, u) for u in empresa.unidades]
    items += [(TIPO_COMPONENTE, c) for c in empresa.componentes_costo]
    for tipo, item in items:
        if item.costo_base.es_porcentual():
            base = ventas_por_unidad[item.id] if tipo == TIPO_UNIDAD else ventas
            costo = base.porcentaje_de(item.porcentaje_costo)
        else:
            costo = empresa.proyectar_costos(item, inflacion)
        costos = costos + costo.escalada(factores(COSTOS, referencia(tipo, item.id)))

    gastos = SerieMensual.cero()
    for cuenta in empresa.cuentas_contables:
        gasto = empresa.proyectar_gastos(cuenta, inflacion)
        gastos = gastos + gasto.escalada(factores(GASTOS, referencia(TIPO_CUENTA, cuenta.id)))

    return {VENTAS: ventas, COSTOS: costos, GASTOS: gastos}


def estado_de_resultados(series):
    """Totales anuales y por mes del estado de resultados a partir de las series."""
    ventas, costos, gastos = series[VENTAS], series[COSTOS], series[GASTOS]
    bruto = ventas - costos
    neta = bruto - gastos
    total_ventas = ventas.total()
    return {
        "ventas": total_ventas,
        "costos": costos.total(),
        "bruto": bruto.total(),
        "gastos": gastos.total(),
        "neta": neta.total(),
        "margen_neto": (neta.total() / total_ventas * 100) if total_ventas else 0.0,
        "neta_mensual": neta,
    }

