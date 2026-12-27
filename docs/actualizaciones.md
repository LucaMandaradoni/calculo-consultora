# Actualizaciones de la app

## Cómo le llega una versión nueva a un cliente

1. **Se mergea un PR a `main`.** GitHub compila y publica una versión **de prueba**
   (*Pre-release* en [Releases](https://github.com/LucaMandaradoni/calculo-consultora/releases)).
   Los clientes no se enteran.
2. **Se prueba.** Se descarga `ConsultoraPro_Setup.exe` de esa versión y se instala.
3. **Se aprueba.** En [Actions › Publicar a clientes](https://github.com/LucaMandaradoni/calculo-consultora/actions/workflows/publicar-a-clientes.yml)
   → *Run workflow*. Se puede dejar la versión vacía (toma la última) y escribir las novedades.
4. **El cliente abre la app**, ve «Hay una versión nueva» y toca **Actualizar**. La app descarga
   el instalador, comprueba que llegó entero, copia los datos, se cierra, se actualiza y se
   vuelve a abrir. Sin internet no pasa nada: se ofrece la próxima vez.

También se puede consultar a mano desde el menú de la empresa › **Buscar actualizaciones**.

## Qué tener en cuenta

- **La primera vez es a mano.** Las versiones hasta la 1.1.82 no saben actualizarse: cada cliente
  tiene que instalar una vez la primera que incluya esta función. Si tenía la vieja en
  «Archivos de programa», el instalador ofrece quitarla (ahí sí pide administrador, por única vez).
- **De la 1.1.92 a la 1.1.100, algunas PC no se enteran de las versiones nuevas**, porque Windows
  guarda un certificado vencido que cortaba la consulta a GitHub (ver `helpers/red.py`). Si no
  aparece el aviso, hay que instalar a mano una vez una versión posterior. Para diagnosticar:
  `%APPDATA%\ConsultoraPro\actualizacion\ultima-falla.txt`.
- **El repositorio tiene que seguir siendo público**, porque la app baja la versión sin usuario ni
  clave. Para hacer privado el código hay que publicar las descargas en otro repositorio público
  y cambiar `REPOSITORIO` en `backend/actualizaciones.py` *antes*, y esperar a que los clientes
  se actualicen.
- **No se vuelve atrás.** Si una versión aprobada sale mal, se corrige y se aprueba otra más nueva.
- **El instalador no está firmado.** En la instalación a mano Windows puede mostrar «Windows
  protegió su PC», y algún antivirus puede frenar también la actualización.
- **La versión portable (.zip) no se actualiza sola**: el botón abre la página de descarga.

## El nombre «Consultora Pro»

Hasta la 1.1.92 el programa se llamaba así. Al cambiarlo quedaron a propósito con el nombre
anterior el instalador (`ConsultoraPro_Setup.exe`), el ejecutable, el `AppId` de `installer.iss`
y la carpeta de datos: si se cambian, las apps instaladas dejan de encontrar las actualizaciones,
se instala un segundo programa o se pierden de vista los datos.

## Copias de seguridad

Antes de cada actualización los datos se copian a
`%APPDATA%\ConsultoraPro\respaldos\antes-de-<versión>-<fecha>` (quedan las últimas 5). Para
recuperar una: cerrar la app y copiar esos archivos a `%APPDATA%\ConsultoraPro`.

Si una actualización falla, el detalle está en `%APPDATA%\ConsultoraPro\actualizacion\instalacion.log`.
