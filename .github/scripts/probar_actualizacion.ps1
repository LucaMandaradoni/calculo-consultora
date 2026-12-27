# Prueba de punta a punta en Windows (la corre build-windows.yml):
#   1. Instala una versión vieja (para toda la PC) y encima el instalador nuevo:
#      tiene que quedar por usuario y sin la vieja. Después la desinstala.
#   2. Instala la 1.1.92 (la última que se llamó «Consultora Pro») y deja que se
#      actualice sola a esta versión: un solo programa, con el nombre nuevo.
#   3. Deja que esta versión se actualice sola a una 999.0.
# En 2 y 3 la app tiene que descargarla de un servidor local, respaldar los
# datos, instalarla y reabrirse.
$ErrorActionPreference = "Stop"
$salida = New-Item -ItemType Directory -Force -Path "prueba-actualizacion"
$nombre = "Proyección económica Ainstein & Asociados"
$nombreCorto = "Proyección Ainstein"
$programas = Join-Path $env:LOCALAPPDATA "Programs"
$claveVieja = "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Consultora Pro_is1"
$desinstalar = "Software\Microsoft\Windows\CurrentVersion\Uninstall"

function Instalar($setup, $registro) {
  $p = Start-Process $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=$salida\$registro" -PassThru -Wait
  if ($p.ExitCode -ne 0) { throw "$setup terminó con código $($p.ExitCode)" }
}

function BajarVersion($tag) {
  $carpeta = Join-Path $env:RUNNER_TEMP $tag
  gh release download $tag --repo $env:GITHUB_REPOSITORY --pattern ConsultoraPro_Setup.exe --dir $carpeta
  if ($LASTEXITCODE -eq 0) { return "$carpeta\ConsultoraPro_Setup.exe" }
  Write-Host "::warning::No se pudo bajar ${tag}: no se prueba actualizar desde esa versión"
}

# Un solo programa instalado y un solo juego de íconos, con el nombre nuevo.
function RevisarNombre($app) {
  $entradas = @(Get-ItemProperty "HKCU:\$desinstalar\*", "HKLM:\$desinstalar\*", "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
    Where-Object { "$($_.DisplayName)" -match "Consultora|Ainstein" })
  if ($entradas.Count -ne 1 -or $entradas[0].DisplayName -ne $nombre) { throw "Programas instalados: $($entradas.DisplayName -join ' | ')" }
  foreach ($lugar in "Desktop", "Programs") {
    $iconos = @(Get-ChildItem ([Environment]::GetFolderPath($lugar)) -Recurse -Filter *.lnk |
      Where-Object BaseName -match "Consultora|Ainstein")
    if ($iconos.Count -ne 1 -or $iconos[0].BaseName -ne $nombreCorto) { throw "Íconos en ${lugar}: $($iconos.FullName -join ' | ')" }
    $destino = (New-Object -ComObject WScript.Shell).CreateShortcut($iconos[0].FullName).TargetPath
    if ($destino -ne "$app\ConsultoraPro.exe") { throw "El ícono de $lugar abre $destino" }
  }
  $descripcion = (Get-Item "$app\ConsultoraPro.exe").VersionInfo.FileDescription
  if ($descripcion -ne $nombre) { throw "El ejecutable se presenta como $descripcion" }
}

$sitio = New-Item -ItemType Directory -Force -Path (Join-Path $env:RUNNER_TEMP "sitio")

# Abre la app instalada en $app y espera a que se actualice sola con $setup.
function ActualizarSola($app, $setup, $version) {
  Copy-Item $setup "$sitio\ConsultoraPro_Setup.exe" -Force
  $archivo = Get-Item "$sitio\ConsultoraPro_Setup.exe"
  @{
    tag_name = "v$version"; draft = $false; prerelease = $false; body = "## Novedades`nPrueba"
    assets = @(@{
      name = "ConsultoraPro_Setup.exe"; size = $archivo.Length
      digest = "sha256:" + (Get-FileHash $archivo -Algorithm SHA256).Hash.ToLower()
      browser_download_url = "http://127.0.0.1:8123/ConsultoraPro_Setup.exe"
    })
  } | ConvertTo-Json -Depth 5 | Set-Content "$sitio\latest.json"

  # Datos que ya tenía el usuario (los que dejó la prueba de arranque).
  $datos = Join-Path $env:RUNNER_TEMP "datos-hacia-$version"
  New-Item -ItemType Directory -Force -Path $datos | Out-Null
  Copy-Item (Join-Path $env:RUNNER_TEMP "datos-prueba\empresas.json") $datos
  $env:CONSULTORA_DATOS = $datos
  $env:CONSULTORA_PRUEBA_ACTUALIZAR = "http://127.0.0.1:8123/latest.json"

  try {
    $vieja = Start-Process "$app\ConsultoraPro.exe" -PassThru
    $limite = (Get-Date).AddMinutes(4)
    do {
      Start-Sleep 2
      $actual = (Get-Content "$app\_internal\VERSION" -ErrorAction SilentlyContinue | Out-String).Trim()
      # Terminó cuando la app reabierta leyó y borró la marca de «pendiente».
      $abierta = Get-Process ConsultoraPro -ErrorAction SilentlyContinue | Where-Object Id -ne $vieja.Id
      $listo = $actual -eq $version -and $abierta -and -not (Test-Path "$datos\actualizacion\pendiente.json")
    } until ($listo -or (Get-Date) -gt $limite)
    Start-Sleep 5
    Get-ChildItem $datos -Recurse | Select-Object FullName, Length | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
    if (-not $listo) { throw "La app no se actualizó (versión instalada: $actual)" }
    if (-not $vieja.HasExited) { throw "La versión vieja siguió abierta" }
    if (-not (Get-Process ConsultoraPro -ErrorAction SilentlyContinue)) { throw "La app nueva se cerró" }
    if (Test-Path "$datos\errores.log") { throw "Errores: $(Get-Content "$datos\errores.log" -Raw)" }
    if (-not (Select-String "$datos\empresas.json" -Pattern "Empresa de prueba" -Quiet)) { throw "Se perdieron los datos" }
    $copia = Get-ChildItem "$datos\respaldos\antes-de-$version-*\empresas.json"
    if (-not ($copia -and (Select-String $copia -Pattern "Empresa de prueba" -Quiet))) { throw "Falta la copia de seguridad" }
    RevisarNombre $app
    Write-Host "Actualización completa a $actual en $app"
  } finally {
    foreach ($registro in "$datos\errores.log", "$datos\actualizacion\instalacion.log") {
      Copy-Item $registro "$salida\$version-$(Split-Path $registro -Leaf)" -ErrorAction SilentlyContinue
    }
    # Sólo la app de esta prueba.
    Get-Process ConsultoraPro -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep 2
  }
}

# --- 1. instalación por usuario, encima de una vieja -------------------------
$nueva = Get-Item "installer_output\ConsultoraPro_Setup.exe"
$app = Join-Path $programas "Proyeccion Ainstein"
$vieja = BajarVersion "v1.1.82"
if ($vieja) {
  Instalar $vieja "1.1.82.log"
  if (-not (Test-Path $claveVieja)) { throw "La versión vieja no quedó donde se esperaba" }
}
Instalar $nueva "nueva.log"
if (-not (Test-Path "$app\ConsultoraPro.exe")) { throw "No se instaló en $app" }
if (Test-Path $claveVieja) { throw "Quedó la instalación vieja" }
$instalada = (Get-Content "$app\_internal\VERSION").Trim()
if ($instalada -ne $env:VERSION) { throw "La app dice ser $instalada y es $env:VERSION" }
RevisarNombre $app
Write-Host "Instalada $instalada en $app"

$servidor = Start-Process python -ArgumentList "-m", "http.server", "8123", "--bind", "127.0.0.1", "--directory", "`"$sitio`"" -PassThru
try {
  Start-Sleep 2

  # --- 2. de «Consultora Pro» 1.1.92 a esta versión --------------------------
  $anterior = BajarVersion "v1.1.92"
  if ($anterior) {
    Start-Process "$app\unins000.exe" -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait
    if (Test-Path "$app\ConsultoraPro.exe") { throw "No se desinstaló" }
    Instalar $anterior "1.1.92.log"
    $app = Join-Path $programas "Consultora Pro"
    if (-not (Test-Path "$app\ConsultoraPro.exe")) { throw "La 1.1.92 no quedó en $app" }
    ActualizarSola $app $nueva $env:VERSION
  }

  # --- 3. de esta versión a una 999.0 ----------------------------------------
  $versionReal = Get-Content "dist\ConsultoraPro\_internal\VERSION" -Raw
  $futura = New-Item -ItemType Directory -Force -Path (Join-Path $env:RUNNER_TEMP "futura")
  Set-Content "dist\ConsultoraPro\_internal\VERSION" "999.0"
  try { iscc /Q /DMyAppVersion=999.0 /O"$futura" installer.iss; if ($LASTEXITCODE) { throw "iscc falló" } }
  finally { Set-Content "dist\ConsultoraPro\_internal\VERSION" $versionReal -NoNewline }
  ActualizarSola $app "$futura\ConsultoraPro_Setup.exe" "999.0"
} finally {
  $servidor | Stop-Process -Force -ErrorAction SilentlyContinue
}
