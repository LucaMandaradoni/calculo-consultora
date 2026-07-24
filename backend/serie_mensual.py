"""
`SerieMensual`: los 12 valores de un año (Ene..Dic) como un objeto con
comportamiento, en vez de una lista suelta que cada modulo tenia que cuidar.

Antes, "una serie de 12 meses" era una `list` y cada usuario repetia las mismas
defensas: rellenar hasta 12, chequear `if mes < len(valores)`, sumar mes a mes
con un doble for, aplicar la regla de overlay (real si esta cargado, si no el
proyectado). Eso estaba copiado en `Empresa` (x3), `EmpresaController` (x2) y en
casi todos los modelos de tabla.

Ademas arregla un bug latente: `normalizar_largo_12()` devolvia una lista nueva
pero NO mutaba, y dos llamadores descartaban el retorno, con lo cual cualquier
serie de menos de 12 meses hacia crashear a la app con IndexError. Aca el largo
es un invariante de construccion: una SerieMensual SIEMPRE tiene 12 valores.
"""

from helpers.calendario import MESES_DEL_ANIO


class SerieMensual:
    """
    Valor inmutable: las transformaciones devuelven una serie nueva.
    Se comporta como una secuencia de 12 numeros (indexable, iterable, sumable),
    asi que puede usarse donde antes habia una lista.
    """

    __slots__ = ("_valores",)

    def __init__(self, valores=None):
        self._valores = self._normalizados(valores)

    # ------------------------------------------------------------ construccion

    @staticmethod
    def _normalizados(valores):
        """Lleva cualquier entrada (None, lista corta, larga, con None) a 12 floats."""
        if valores is None:
            return [0.0] * MESES_DEL_ANIO
        crudos = list(valores)[:MESES_DEL_ANIO]
        completos = [float(v) if v is not None else 0.0 for v in crudos]
        completos += [0.0] * (MESES_DEL_ANIO - len(completos))
        return completos

    @classmethod
    def cero(cls):
        return cls()

    @classmethod
    def desde(cls, valores):
        """Constructor tolerante: acepta None, lista de cualquier largo u otra serie."""
        if isinstance(valores, cls):
            return valores
        return cls(valores)

    @classmethod
    def sumatoria(cls, items, obtener_serie):
        """
        Suma mes a mes la serie de cada item. Reemplaza el doble for que estaba
        repetido en `total_mensual_ventas_pasadas`, `total_mensual_ventas_reales`,
        `total_gastos_fijos` y `EmpresaController._serie_total`.
        """
        total = [0.0] * MESES_DEL_ANIO
        for item in items:
            serie = cls.desde(obtener_serie(item))
            for mes in range(MESES_DEL_ANIO):
                total[mes] += serie[mes]
        return cls(total)

    @classmethod
    def superpuesta(cls, principal, respaldo):
        """
        Overlay mes a mes: usa el valor de `principal` cuando hay dato cargado
        (distinto de cero) y el de `respaldo` cuando todavia no lo hay.

        Es la regla "dato real en rojo sobre proyeccion en gris" que estaba
        implementada por separado en `serie_overlay_total`, `TablaCostosModel`
        y `TablaRealVsProyeccionModel`.

        "Hay dato" es distinto de cero, NO mayor que cero: un valor negativo
        (un anticipo, una nota de credito) tambien es un dato real cargado.
        Las tablas ya lo tomaban asi y el controlador no, con lo cual el Resumen
        mostraba un numero distinto al de la tabla de al lado y el % Fact. de la
        fila TOTAL de ventas daba 99,5% en vez del 100% que el codigo declaraba.
        """
        principal, respaldo = cls.desde(principal), cls.desde(respaldo)
        return cls([
            principal[mes] if principal[mes] else respaldo[mes]
            for mes in range(MESES_DEL_ANIO)
        ])

    # ------------------------------------------------------- protocolo secuencia

    def __len__(self):
        return MESES_DEL_ANIO

    def __getitem__(self, indice):
        return self._valores[indice]

    def __iter__(self):
        return iter(self._valores)

    def __eq__(self, otra):
        if isinstance(otra, SerieMensual):
            return self._valores == otra._valores
        if isinstance(otra, (list, tuple)):
            return self._valores == list(otra)
        return NotImplemented

    def __hash__(self):
        return hash(tuple(self._valores))

    def __add__(self, otra):
        return self.combinada(otra, lambda a, b: a + b)

    def __sub__(self, otra):
        return self.combinada(otra, lambda a, b: a - b)

    def __repr__(self):
        return f"SerieMensual(total={self.total():.2f})"

    # ------------------------------------------------------------- consultas

    def lista(self):
        """Copia como lista de Python (para serializar a JSON)."""
        return list(self._valores)

    def mes(self, indice):
        return self._valores[indice]

    def total(self):
        return sum(self._valores)

    def promedio_mensual(self):
        return self.total() / MESES_DEL_ANIO

    def esta_vacia(self):
        return not any(self._valores)

    def tiene_dato_en(self, mes):
        return bool(self._valores[mes])

    def meses_con_dato(self):
        return [m for m in range(MESES_DEL_ANIO) if self._valores[m]]

    # -------------------------------------------------- transformaciones (nuevas)

    def con_mes(self, indice, valor):
        """Serie nueva con un mes reemplazado (no muta la original)."""
        valores = self.lista()
        valores[indice] = float(valor)
        return SerieMensual(valores)

    def combinada(self, otra, operacion):
        otra = SerieMensual.desde(otra)
        return SerieMensual([
            operacion(self._valores[m], otra[m]) for m in range(MESES_DEL_ANIO)
        ])

    def escalada(self, factor):
        """Multiplica por un escalar o, si `factor` es una serie, mes contra mes."""
        if isinstance(factor, (int, float)):
            return SerieMensual([v * factor for v in self._valores])
        return self.combinada(factor, lambda a, b: a * b)

    def porcentaje_de(self, porcentaje):
        """Aplica un porcentaje (35 -> 35%) a cada mes."""
        return self.escalada(porcentaje / 100)

    def redondeada(self, decimales=2):
        return SerieMensual([round(v, decimales) for v in self._valores])

    def acumulada_compuesta(self):
        """
        Factores de crecimiento compuesto: factor[k] = factor[k-1] * (1 + valor[k]).
        La usan los gastos, que arrancan en enero y acumulan hasta cada mes.
        """
        factores, acumulado = [], 1.0
        for valor in self._valores:
            acumulado *= (1 + valor)
            factores.append(acumulado)
        return SerieMensual(factores)

    def desplazada_con(self, semilla):
        """
        Corre la serie un mes hacia adelante y arranca con `semilla`:
        [semilla, v0, v1, ..., v10]. Modela "cada mes usa la inflacion del mes
        anterior; enero arranca con diciembre del año pasado".
        """
        return SerieMensual([float(semilla)] + self._valores[:MESES_DEL_ANIO - 1])


class CampoSerie:
    """
    Descriptor para atributos que guardan una serie mensual.

    Convierte en el momento de asignar, asi que el atributo SIEMPRE tiene 12
    meses aunque el JSON traiga una lista corta o alguien le asigne una lista
    pelada desde afuera. El invariante deja de depender de que cada llamador se
    acuerde de normalizar.

        class CuentaContable:
            gastos_reales = CampoSerie()
    """

    __slots__ = ("_privado",)

    def __set_name__(self, duenio, nombre):
        self._privado = "_" + nombre

    def __get__(self, instancia, tipo=None):
        if instancia is None:
            return self
        return getattr(instancia, self._privado)

    def __set__(self, instancia, valor):
        setattr(instancia, self._privado, SerieMensual.desde(valor))
