"""
`EscenarioInflacion`: con que inflacion se proyecta.

La empresa maneja dos juegos de inflacion en paralelo:
  - la PROYECTADA, que carga el usuario a principio de año;
  - la REAL, que va cargando mes a mes y "pisa" a la proyectada donde exista.

Antes eso estaba resuelto duplicando metodos: por cada calculo habia una version
normal y otra `_real` con el mismo cuerpo (`inflaciones_para_ventas`,
`factor_inflacion_acumulada`, `proyectar_ventas`, `proyectar_costos` y
`proyectar_gastos`, mas sus seis pasamanos en el controlador). Ahora el escenario
es un parametro: un solo camino de calculo, dos juegos de numeros.
"""

from backend.serie_mensual import SerieMensual


def a_fraccion(valor):
    """
    Pasa un porcentaje a fraccion: 10 -> 0.10, 0.5 -> 0.005, -10 -> -0.10.

    TODOS los porcentajes de la app se cargan, se guardan y se muestran en puntos
    (10 = 10 %). Antes los valores menores a 1 se tomaban como si ya fueran una
    fraccion: un -10 % se leia como -1000 % y una inflacion de 0,9 % como 90 %.
    """
    return (valor or 0) / 100


class EscenarioInflacion:
    """
    Las inflaciones de un año, ya normalizadas a fraccion.

    `mensuales` son los 12 meses del año proyectado y `dic_anterior` la de
    diciembre del año previo, que es la semilla con la que arranca enero.

    No hace falta subclasificarlo: los dos escenarios comparten el algoritmo
    completo y solo difieren en los numeros de entrada, asi que la variacion se
    modela con constructores con nombre y no con herencia.
    """

    def __init__(self, mensuales, dic_anterior, nombre="proyectado"):
        self.nombre = nombre
        self._mensuales = SerieMensual([a_fraccion(v) for v in SerieMensual.desde(mensuales)])
        self._dic_anterior = a_fraccion(dic_anterior)

    @classmethod
    def proyectado(cls, empresa):
        """La inflacion que el usuario estimo para el año."""
        return cls(empresa.inflaciones_mensuales,
                   empresa.inflacion_dic_anterior,
                   nombre="proyectado")

    @classmethod
    def real(cls, empresa):
        """La inflacion realmente ocurrida, completada con la estimada donde falta."""
        return cls(empresa.inflaciones_mensuales_reales_efectivas(),
                   empresa.dic_anterior_real_efectivo(),
                   nombre="real")

    def con_puntos_extra(self, puntos):
        """
        Escenario nuevo con `puntos` (12 valores, en puntos porcentuales: 2 = 2 %)
        sumados a la inflacion de cada mes. Lo usan los escenarios de simulacion.

        Se suma sobre la fraccion ya normalizada, y no sobre el numero cargado.
        """
        nuevo = EscenarioInflacion([], 0, nombre=f"{self.nombre}+ajuste")
        nuevo._dic_anterior = self._dic_anterior      # ya es fraccion
        puntos = SerieMensual.desde(puntos)
        nuevo._mensuales = SerieMensual([
            self._mensuales[mes] + puntos[mes] / 100 for mes in range(len(puntos))
        ])
        return nuevo

    # ------------------------------------------------------------ consultas

    def mensuales(self):
        """Inflacion de cada mes del año proyectado (Ene..Dic), como fraccion."""
        return self._mensuales

    def para_ventas(self):
        """
        Inflacion que aplica a cada mes de VENTAS y COSTOS. Cada mes usa la del
        mes INMEDIATAMENTE ANTERIOR: enero arranca con diciembre del año pasado,
        febrero usa enero, ..., diciembre usa noviembre.
        """
        return self._mensuales.desplazada_con(self._dic_anterior)

    def factores_acumulados(self):
        """
        Factor de inflacion COMPUESTO, un valor por mes. Solo lo usan los GASTOS:
        arrancan en enero y acumulan hasta cada mes. Replica la fila de
        'inflacion acumulada' del Excel (3.0, 3.09, 3.2136, ...).
        """
        return self._mensuales.acumulada_compuesta()

    def __repr__(self):
        return f"EscenarioInflacion({self.nombre})"
