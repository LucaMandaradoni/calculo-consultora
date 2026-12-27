# Prueba de punta a punta en Windows (la corre build-windows.yml):
#   1. Instala una versión vieja (para toda la PC) y encima el instalador nuevo:
#      tiene que quedar por usuario y sin la vieja.
#   2. Publica en un servidor local una versión 999.0 y abre la app instalada:
#      tiene que descargarla, respaldar los datos, instalarla y reabrirse.
$ErrorActionPreference = "Stop"
$salida = New-Item -ItemType Directory -Force -Path "prueba-actualizacion"
$app = Join-Path $env:LOCALAPPDATA "Programs\Consultora Pro"
$exe = Join-Path $app "ConsultoraPro.exe"
$claveVieja = "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Consultora Pro_is1"

function Instalar($setup, $registro) {
  $p = Start-Process $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=$salida\$registro" -PassThru -Wait
  if ($p.ExitCode -ne 0) { throw "$setup terminó con código $($p.ExitCode)" }
}

# --- 1. instalación por usuario, encima de una vieja -------------------------
$viejo = Join-Path $env:RUNNER_TEMP "viejo"
gh release download v1.1.82 --repo $env:GITHUB_REPOSITORY --pattern ConsultoraPro_Setup.exe --dir $viejo
if ($LASTEXITCODE -eq 0) {
  Instalar "$viejo\ConsultoraPro_Setup.exe" "vieja.log"
  if (-not (Test-Path $claveVieja)) { throw "La versión vieja no quedó donde se esperaba" }
} else {
  Write-Host "::warning::No se pudo bajar v1.1.82: no se prueba el reemplazo de la instalación vieja"
}
Instalar "installer_output\ConsultoraPro_Setup.exe" "nueva.log"
if (-not (Test-Path $exe)) { throw "No se instaló en $app" }
if (Test-Path $claveVieja) { throw "Quedó la instalación vieja" }
$instalada = (Get-Content "$app\_internal\VERSION").Trim()
if ($instalada -ne $env:VERSION) { throw "La app dice ser $instalada y es $env:VERSION" }
Write-Host "Instalada $instalada en $app"

# --- 2. la app se actualiza sola a 999.0 ------------------------------------
$sitio = New-Item -ItemType Directory -Force -Path (Join-Path $env:RUNNER_TEMP "sitio")
$versionReal = Get-Content "dist\ConsultoraPro\_internal\VERSION" -Raw
Set-Content "dist\ConsultoraPro\_internal\VERSION" "999.0"
try { iscc /Q /DMyAppVersion=999.0 /O"$sitio" installer.iss; if ($LASTEXITCODE) { throw "iscc falló" } }
finally { Set-Content "dist\ConsultoraPro\_internal\VERSION" $versionReal -NoNewline }

$setup = Get-Item "$sitio\ConsultoraPro_Setup.exe"
@{
  tag_name = "v999.0"; draft = $false; prerelease = $false; body = "## Novedades`nPrueba"
  assets = @(@{
    name = "ConsultoraPro_Setup.exe"; size = $setup.Length
    digest = "sha256:" + (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
    browser_download_url = "http://127.0.0.1:8123/ConsultoraPro_Setup.exe"
  })
} | ConvertTo-Json -Depth 5 | Set-Content "$sitio\latest.json"
$servidor = Start-Process python -ArgumentList "-m", "http.server", "8123", "--bind", "127.0.0.1", "--directory", "`"$sitio`"" -PassThru

# Datos que ya tenía el usuario (los que dejó la prueba de arranque).
$datos = Join-Path $env:RUNNER_TEMP "datos-actualizacion"
New-Item -ItemType Directory -Force -Path $datos | Out-Null
Copy-Item (Join-Path $env:RUNNER_TEMP "datos-prueba\empresas.json") $datos
$env:CONSULTORA_DATOS = $datos
$env:CONSULTORA_PRUEBA_ACTUALIZAR = "http://127.0.0.1:8123/latest.json"

try {
  Start-Sleep 2
  $vieja = Start-Process $exe -PassThru
  $limite = (Get-Date).AddMinutes(4)
  do {
    Start-Sleep 2
    $actual = (Get-Content "$app\_internal\VERSION" -ErrorAction SilentlyContinue | Out-String).Trim()
    # Terminó cuando la app reabierta leyó y borró la marca de «pendiente».
    $abierta = Get-Process ConsultoraPro -ErrorAction SilentlyContinue | Where-Object Id -ne $vieja.Id
    $listo = $actual -eq "999.0" -and $abierta -and -not (Test-Path "$datos\actualizacion\pendiente.json")
  } until ($listo -or (Get-Date) -gt $limite)
  Start-Sleep 5
  Get-ChildItem $datos -Recurse | Select-Object FullName, Length | Format-Table -AutoSize | Out-String -Width 200
  if (-not $listo) { throw "La app no se actualizó (versión instalada: $actual)" }
  if (-not $vieja.HasExited) { throw "La versión vieja siguió abierta" }
  if (-not (Get-Process ConsultoraPro -ErrorAction SilentlyContinue)) { throw "La app nueva se cerró" }
  if (Test-Path "$datos\errores.log") { throw "Errores: $(Get-Content "$datos\errores.log" -Raw)" }
  if (-not (Select-String "$datos\empresas.json" -Pattern "Empresa de prueba" -Quiet)) { throw "Se perdieron los datos" }
  $copia = Get-ChildItem "$datos\respaldos\antes-de-999.0-*\empresas.json"
  if (-not ($copia -and (Select-String $copia -Pattern "Empresa de prueba" -Quiet))) { throw "Falta la copia de seguridad" }
  Write-Host "Actualización completa: $instalada -> $actual"
} finally {
  Copy-Item "$datos\errores.log", "$datos\actualizacion\instalacion.log" $salida -ErrorAction SilentlyContinue
  # Sólo la app de esta prueba y el servidor que levantamos.
  Get-Process ConsultoraPro -ErrorAction SilentlyContinue | Stop-Process -Force
  $servidor | Stop-Process -Force -ErrorAction SilentlyContinue
}
