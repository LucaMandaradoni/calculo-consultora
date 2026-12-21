# IPC, dólar blue e inflación del rubro

La app trae sola estos valores cada vez que se abre. No hace falta servidor.

| Dato | De dónde sale | Respaldo |
|---|---|---|
| IPC mensual (inflación real) | API de Series de Tiempo de datos.gob.ar (INDEC) | ArgentinaDatos |
| Dólar blue (venta) | DolarApi | Bluelytics |
| Inflación del rubro | Planilla de la consultora | (la última copia) |

**La planilla de la consultora pisa a todo lo demás.** Sirve también como plan B
si una API deja de andar: se carga el IPC o el dólar ahí y listo.

Lo último que se trajo queda guardado en `datos_externos.json` (carpeta de datos
del usuario). Sin internet se usa esa copia, y arriba a la derecha se ve
«⚠️ Datos del dd/mm/aaaa». Con un clic ahí se vuelve a consultar; el tooltip
dice qué fuente falló.

## Qué ve el cliente

- La **inflación real** (Presupuesto Real) queda bloqueada 🔒: se completa sola
  a medida que el INDEC publica cada mes (alrededor del 12-15 del mes siguiente).
- **Diciembre del año anterior** también se completa solo (en Proyección y en
  Presupuesto Real).
- El **dólar** se actualiza solo y no se edita.
- La **inflación proyectada** de cada mes sigue siendo editable, salvo los meses
  que cargue la consultora en la planilla (`ipc_proyectado`).
- **Inflación del rubro**: en Proyección Económica, el selector ofrece
  «Consultora: <rubro>» por cada rubro de la planilla. Se usa la del año
  anterior al proyectado (para proyectar 2027, la de 2026).

## Cómo la carga la contadora (una sola vez)

1. Crear una Google Sheet con esta primera fila de títulos:

   | dato | periodo | rubro | valor |
   |---|---|---|---|
   | inflacion_rubro | 2026 | Gastronomía | 35 |
   | inflacion_rubro | 2026 | Comercio | 28,5 |
   | ipc | 11/2026 | | 2,4 |
   | ipc_proyectado | 01/2027 | | 2 |
   | dolar_blue | | | 1690 |

   Solo `inflacion_rubro` es necesaria. Las otras filas son opcionales y pisan a
   las APIs (por ejemplo, si el INDEC todavía no aparece en la API). Las filas
   que no se entienden se ignoran, así que se pueden dejar notas.
   Los números pueden ir con coma o con punto; el período como `11/2026`,
   `2026-11` o `nov-2026`.

2. **Archivo → Compartir → Publicar en la web**, elegir la hoja, formato
   **Valores separados por comas (.csv)** y **Publicar**. Copiar el link.

3. Pegar el link en `config/fuentes.json`, en `planilla_consultora_csv`, y
   publicar una versión nueva (el instalador lo lleva adentro).
   Desde ahí, cada vez que la contadora cambia la planilla, los clientes lo
   reciben la próxima vez que abren la app (Google tarda hasta 5 minutos en
   actualizar el CSV publicado).

## La copia de la consultora

En la carpeta de datos (`%APPDATA%\ConsultoraPro`) se puede crear un
`fuentes.json` propio que pisa al del programa. Con

```json
{ "permitir_editar_inflacion": true }
```

esa instalación puede editar a mano la inflación real y el dólar (lo que
traen las fuentes se vuelve a aplicar al abrir). Sirve también para probar otra
planilla sin publicar una versión: `{ "planilla_consultora_csv": "https://..." }`.
