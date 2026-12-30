# Proyección económica Ainstein & Asociados

**Aplicación de escritorio para proyección económica y seguimiento presupuestario de empresas.**

Reemplaza la planilla de Excel que una consultora usa para proyectar las ventas, los
costos y los gastos de sus empresas cliente, y para comparar mes a mes lo proyectado
contra lo que realmente pasó. Pensada para que una persona sin conocimientos técnicos
cargue datos, lea resultados y tome decisiones, sin pelearse con fórmulas ni celdas rotas.

![Pantalla principal — Carga de Datos](docs/img/01-carga-datos.png)

---

## ¿Qué resuelve?

Una consultora arma, para cada empresa cliente, un **presupuesto económico anual**: a partir
de las ventas del año pasado proyecta las del año que viene (ajustando por crecimiento e
inflación), estima los costos y los gastos de estructura, y define un objetivo de facturación.
Después, a lo largo del año, **carga los datos reales** y mide los **desvíos**.

Hacer esto en Excel es frágil: fórmulas que se pisan, formatos que se rompen, imposible de
versionar y fácil de equivocarse. Esta app encapsula toda esa lógica en una interfaz guiada,
con la **misma fórmula de inflación validada al centavo contra la planilla de referencia**.

---

## Funcionalidades

| Módulo | Qué hace |
|---|---|
| **Tablero** | Lo primero que se ve al abrir una empresa: ventas, costos, margen bruto %, gastos de estructura, ganancia neta, margen neto % y **punto de equilibrio** (gastos ÷ margen bruto %), del período elegido y del último mes cargado. Filtro de meses (Año · A la fecha · Último mes o desde/hasta), gráfico mensual o acumulado de ventas contra el equilibrio y detalle mes a mes. Usa el dato real donde está cargado y la proyección donde no. Abre en la pestaña **En simple**: tres preguntas respondidas en palabras (¿ganaste plata?, ¿cuánto te deja cada venta?, ¿cubriste todos los gastos?), con lo que ya pasó (si el período mezcla meses reales y proyectados, la respuesta usa solo los meses cerrados y el total va al pie como «cierre estimado»), y debajo adónde va la plata (cascada ventas → costos → margen bruto → gastos → te queda), que abre en **Lo que pasó** (solo los meses cerrados) y con un botón pasa a **Cierre estimado** (con la proyección, en gris y punteado). **¿Cuánto vender?** lleva el punto de equilibrio al día y a cantidad de ventas, con el importe promedio de cada venta y los días que se vende por mes, y lo compara con lo vendido por día en los meses cerrados. Las seis tarjetas con números (cada una con su frase «De cada $100 que vendés…») se ven en **Gráfico** y **Detalle mensual**. |
| **Datos {año anterior}** | Subpestañas: Metas y supuestos (markup, ganancia neta esperada en USD/ARS, cotización del dólar), ventas, costos y gastos de estructura del año pasado, y el Resumen de ese año. |
| **Proyección Económica** | Proyecta ventas, costos y gastos mes a mes. Panel de control de inflación (del rubro + mensual) y subpestaña **Resumen** con el estado de resultados proyectado. |
| **Escenarios** | Simulaciones guardadas del tipo «¿qué pasa si...?»: cada escenario guarda sólo ajustes sobre la proyección (ej. «gastos de estructura −10 % desde abril», «ventas +5 %», «inflación +2 puntos») y muestra la renta neta, el margen y el estado de resultados contra la base. |
| **Presupuesto Real** | Superpone los datos **reales** (en rojo) sobre los **proyectados** (en gris) a medida que se cargan. |
| **Desvíos** | Gráficos de líneas real vs. proyectado para ventas, costos y gastos, con el desvío acumulado en $ y %. |
| **Inflación del Rubro** | Calcula la inflación ponderada del rubro a partir de sus elementos (precio enero/diciembre + incidencia). |
| **Historial** | Archivo de solo lectura de los años ya cerrados. |
| **Exportar a Excel** | En el menú de la empresa: guarda una planilla con las hojas económicas de la planilla original (proyección anual, presupuesto económico y real, desvíos, gastos, inflación y gráficos), una fila por ítem cargado y sólo valores, sin fórmulas. |
| **Teclado** | Ctrl+1…8 páginas, Ctrl+Tab subpestañas, Ctrl+Shift+← / → semestre de las tablas, Ctrl + / − zoom (hasta 220 %: las tarjetas pasan a más filas y la página scrollea, sin cortar textos), Ctrl+B barra lateral, F1 guía. En las tablas, Enter baja a la fila siguiente. |
| **Plan del año siguiente** | «Planificar {año}» (arriba, desde octubre, o en el menú de la empresa) arma el año que viene sin cerrar el actual: usa los datos reales y completa con lo proyectado los meses que faltan. Los supuestos del plan (inflación, crecimiento, metas, % de costos) son propios y no tocan el año en curso; el plan se actualiza al cargar otro mes y, al cerrar el año, esos supuestos se conservan. |
| **Cierre de año** | Al cambiar de año, los datos reales pasan a ser el «año pasado», se vacían los reales y se guarda una foto inmutable en el Historial. |

### Presupuesto real: lo proyectado vs. lo que pasó

Los costos pueden cargarse mes a mes o como **«% sobre ventas»** para que se calculen solos. El modo y el % se eligen una sola vez, en **Datos {año anterior}**, y de ahí los toman la proyección y el presupuesto real: el costo real de cada mes se completa con ese % de las ventas reales, y si se carga un importe a mano, vale el importe.
Los valores reales reemplazan a la estimación y se resaltan en rojo.

![Presupuesto real](docs/img/03-presupuesto-real.png)

### Estado de resultados y desvíos

El **Resumen** arma el estado de resultados (ventas − costos = resultado bruto; − gastos =
rentabilidad neta), y **Desvíos** lo muestra gráficamente.

![Resumen — estado de resultados](docs/img/04-resumen.png)
![Desvíos real vs. proyectado](docs/img/05-desvios.png)

---

## Cómo funciona la proyección

![Proyección económica](docs/img/02-proyeccion.png)

El motor de cálculo (en [`backend/proyector.py`](backend/proyector.py)) está **validado al centavo
contra la planilla de Excel de referencia**. Resumido:

- **Ventas y Costos** (por unidad de negocio):
  ```
  proyección[mes] = base[mes] × (1 + crecimiento) × (1 + inflación_del_rubro) × (1 + inflación_del_mes_anterior)
  ```
  La inflación mensual se aplica **por mes** (no acumulada): enero arranca con la inflación de
  diciembre del año anterior, febrero con la de enero, y así sucesivamente.

- **Gastos de estructura** (por cuenta contable):
  ```
  proyección[mes] = gasto_de_noviembre × factor_de_inflación_acumulada[mes]
  ```
  donde el factor compone la inflación mensual (Ene→Dic).

- **Inflación del rubro**: `Σ(precio_dic / precio_ene × incidencia)` de cada elemento, ponderada
  por la incidencia del rubro. Puede calcularse así o ingresarse a mano.

![Inflación del rubro](docs/img/06-inflacion.png)

---

## Instalación y uso

Requiere **Python 3.10+**.

```bash
# 1. Clonar
git clone git@github.com:LucaMandaradoni/calculo-consultora.git
cd calculo-consultora

# 2. Crear entorno virtual e instalar dependencias
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Ejecutar
python main.py
```

Las dependencias son **PySide6** (interfaz), **openpyxl** (exportar a Excel) y **certifi** (ver [`requirements.txt`](requirements.txt)).

### Generar un ejecutable (opcional)

El proyecto se empaqueta con [PyInstaller](https://pyinstaller.org/) usando
[`main.spec`](main.spec):

```bash
pip install pyinstaller
pyinstaller main.spec
# El ejecutable queda en dist/main/
```

---

## Persistencia

Todos los datos se guardan localmente en **`config/empresas.json`** (no hay base de datos ni
servidor). Cada cambio se persiste automáticamente. El archivo es portable: copiándolo se
migran todas las empresas con su historial.

---

## Estructura del proyecto

Arquitectura **MVC** con separación clara de capas:

```
backend/            Modelos de dominio (lógica pura, sin Qt)
  empresa.py          Empresa: sus datos, totales, cierre de año e historial
  plan_anual.py       Plan del año siguiente (cierre sobre una copia)
  supuestos.py        Lo que el plan cambia respecto del año en curso
  proyector.py        Motor de proyección (lee la empresa, no la modifica)
  unidadDeNegocio.py  Unidad de negocio (ventas, costos, datos reales)
  pasado_y_real.py    Par año pasado / real que usan ventas, costos y gastos
  cuentaContable.py   Cuenta contable (gastos de estructura)
  coleccion.py        Lista de ítems con id: agregar, buscar, eliminar
  rubro.py            Rubro de inflación + sus elementos
  exportar_excel.py   Planilla de Excel con el formato de la original
  gestorEmpresa.py    Alta/baja/búsqueda de entidades
  helpers_json.py     Lectura/escritura del JSON

controladores/
  empresa_control.py  Único controlador. Orquesta dominio↔UI y emite señales

ui/
  main_window.py      Ventana raíz (sidebar + KPIs + páginas)
  tabs/               Cada pantalla (carga, proyección, presupuesto real, desvíos…)
  tablas/             Modelos QAbstractTableModel de cada tabla
  widgets/            Componentes reutilizables (secciones, controles, banners)
  helpers/            Utilidades sin Qt (formato de montos, anchos, estilos)

config/empresas.json  Persistencia
main.py               Punto de entrada
```

La UI nunca llama directo al gestor: reacciona a las **señales** del controlador
(`estructura_empresa_cambiada`, `valor_unidades_cambiado`, `empresa_lista_cambiada`).

---

## Stack técnico

- **Python 3.10+**
- **PySide6** (Qt for Python) — interfaz, modelos de tabla, gráficos (QtCharts)
- **JSON** como almacenamiento local
- **PyInstaller** para distribución

---

## Estado y limitaciones conocidas

- La app es de **un solo usuario y local**; no hay sincronización ni multiusuario.
- La normalización de porcentaje a fracción no admite inflaciones menores a 1 % (ej. 0,5 %).
- Todavía **no hay tests automatizados**: el motor de proyección está validado manualmente
  contra el Excel de referencia.

---

## Autor

Luca Mandaradoni — [github.com/LucaMandaradoni](https://github.com/LucaMandaradoni)

---

## IPC, dólar blue e inflación del rubro

Se traen solos al abrir la app (INDEC vía datos.gob.ar, DolarApi y una Google
Sheet de la consultora), con copia local para usar sin internet. Detalle y
cómo carga la contadora la planilla: [docs/datos-externos.md](docs/datos-externos.md).

## Actualizaciones

La app avisa cuando hay una versión nueva y se actualiza con un botón. A los clientes
les llega sólo la versión aprobada con el workflow «Publicar a clientes»:
[docs/actualizaciones.md](docs/actualizaciones.md).

## Dónde se guardan los datos

Los datos (`empresas.json`, `preferencias.json`) se guardan en la carpeta del usuario,
no junto al programa (Windows no deja escribir en «Archivos de programa»):

- Windows: `%APPDATA%\ConsultoraPro`
- macOS: `~/Library/Application Support/ConsultoraPro`
- Linux: `~/.local/share/ConsultoraPro`

La primera vez que se abre esta versión, si esa carpeta está vacía se copian los
archivos de la carpeta `config/` vieja (que queda intacta como respaldo). Para usar
otra carpeta, definí la variable de entorno `CONSULTORA_DATOS`.

## Pruebas

```
python -m unittest discover -s tests -t .
```
