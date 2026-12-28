# ============================================================================
# RECALCULAR TODO LO QUE USA LA REFERENCIA MOVIL, con el TRINQUETE puesto
#
# POR QUE. Hasta el 03-12-2026 `referencias_moviles` aceptaba cualquier
# reajuste de la gamma, tambien los que ENDURECIAN la regla. Reajustar mueve
# dos cosas a la vez: la media baja —el clima se seca— pero la dispersion se
# encoge mas rapido todavia, y en el reajuste de 2030 el segundo efecto ganaba
# por medio milimetro: la referencia movil terminaba exigiendo 110,1 mm contra
# los 109,6 de la fija, o sea el decreto se volvia MAS exigente por haber
# actualizado la normal. Eso no es lo que una normal movil pretende hacer.
#
# Desde ahora la referencia efectiva de cada corte es la que exige MENOS mm
# entre la nueva y la vigente: la exigencia solo puede aflojarse.
#
# QUE NO ENTRA AQUI. Todo lo de referencia FIJA. `referencias_moviles` no se
# llama en modo `historica`, de modo que ni las rejillas `*_fija.npz` ni las
# redes del DPS lanzadas sin `--modo movil` cambian en un solo digito. Las 4
# redes de `PlantaAcotada2` que corren ahora mismo son de ese tipo: NO hay que
# relanzarlas.
#
# LOS VIEJOS NO SE BORRAN: se renombran con `_sin_trinquete` para poder medir
# cuanto movio el cambio en vez de tener que creerlo.
#
# Uso (desde una consola normal, NO desde la sesion de Claude):
#   .\recalcular_movil_trinquete.ps1 -RegistrarTarea
#   Start-ScheduledTask -TaskName 'MovilTrinquete'
# ============================================================================
param(
    [int]$Workers = 5,
    # Saltarse el DPS movil, que son ~6,8 h y es lo ultimo que hace falta.
    [switch]$SinDPS,
    [switch]$RegistrarTarea
)
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$ed  = "$dps\results\experimento_decreto"
$pa  = "$dps\results\experimento_planta_acotada"
$log = "$dps\results\logs_trinquete"
New-Item -ItemType Directory -Force $log | Out-Null
Set-Location $dps

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$log\serie.txt" -Append | Out-Host
}

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\recalcular_movil_trinquete.ps1`" -Workers $Workers" +
           $(if ($SinDPS) { ' -SinDPS' } else { '' })
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -ExecutionTimeLimit ([TimeSpan]::FromHours(36)) -StartWhenAvailable
    Register-ScheduledTask -TaskName 'MovilTrinquete' -Action $acc `
        -Settings $cfg -Force `
        -Description 'Recalcula rejillas y DPS de referencia movil con trinquete' |
        Out-Null
    Log "tarea 'MovilTrinquete' registrada. Arrancarla con:"
    Log "   Start-ScheduledTask -TaskName 'MovilTrinquete'"
    exit 0
}

# ─── 1. APARTAR LO VIEJO ───────────────────────────────────────────────────
# Renombrar y no borrar: el `if (Test-Path) { se salta }` de cada lanzador es
# lo que decide si recomputa, de modo que mover el archivo ES la orden de
# recalcular, y ademas queda el original para comparar.
$viejos = @(
    "$ed\superficie_spi12_movil.npz",
    "$ed\obra_spi48_movil.npz",
    "$ed\obra_bsat_movil.npz",
    "$ed\cap_obra_spi48_movil.npz",
    "$ed\cap_obra_bsat_movil.npz",
    "$pa\planta_acotada_acuerdo_movil.npz"
)
Log "================================================================"
Log "RECALCULO DE LA REFERENCIA MOVIL CON TRINQUETE   workers: $Workers"
foreach ($v in $viejos) {
    if (-not (Test-Path $v)) { Log "  (no existe) $(Split-Path $v -Leaf)"; continue }
    $d = [IO.Path]::ChangeExtension($v, $null).TrimEnd('.') + '_sin_trinquete.npz'
    if (Test-Path $d) { Remove-Item $d -Force }
    Move-Item $v $d -Force
    Log "  apartado -> $(Split-Path $d -Leaf)"
}
# Los .partN.npz de una fusion anterior envenenarian la corrida nueva: el
# lanzador los reusa tal cual si estan, y son de la regla vieja.
Get-ChildItem "$pa\*.part*.npz", "$ed\*.part*.npz" -ErrorAction SilentlyContinue |
    ForEach-Object { Remove-Item $_.FullName -Force; Log "  borrado $($_.Name)" }
Log "================================================================"

# ─── 2. LA SUPERFICIE DEL ACUERDO ──────────────────────────────────────────
# Primero esta: es la que leen las curvas punteadas de la fig1c de seis lineas,
# que es lo que esta sobre la mesa ahora.
Log "[1/4] superficie_spi12_movil  (~1,6 h)"
$t = Get-Date
& powershell -NoProfile -ExecutionPolicy Bypass -File "$dps\lanzar_8_casos.ps1" `
    -Modo movil -Workers $Workers *> "$log\8casos_movil.txt"
Log "   exit $LASTEXITCODE en $([math]::Round(((Get-Date)-$t).TotalMinutes,1)) min  " +
    "-> $(if (Test-Path "$ed\superficie_spi12_movil.npz") { 'OK' } else { 'FALTA' })"

# ─── 3. LA REJILLA DE LA PLANTA ACOTADA ────────────────────────────────────
# `-SoloRejilla` evita que el lanzador siga a las cuatro redes: esas son de
# referencia fija y ya estan corriendo.
Log "[2/4] planta_acotada_acuerdo_movil  (~45 min)"
$t = Get-Date
& powershell -NoProfile -ExecutionPolicy Bypass `
    -File "$dps\lanzar_planta_acotada.ps1" -SoloRejilla -Workers $Workers `
    *> "$log\acotada_movil.txt"
Log "   exit $LASTEXITCODE en $([math]::Round(((Get-Date)-$t).TotalMinutes,1)) min  " +
    "-> $(if (Test-Path "$pa\planta_acotada_acuerdo_movil.npz") { 'OK' } else { 'FALTA' })"

# ─── 4. LAS REJILLAS DE OBRA ───────────────────────────────────────────────
Log "[3/4] obra_*_movil"
$t = Get-Date
& powershell -NoProfile -ExecutionPolicy Bypass `
    -File "$dps\lanzar_obra_bsat_movil.ps1" *> "$log\obra_movil.txt"
Log "   exit $LASTEXITCODE en $([math]::Round(((Get-Date)-$t).TotalMinutes,1)) min"
foreach ($n in 'obra_spi48_movil', 'obra_bsat_movil',
                'cap_obra_spi48_movil', 'cap_obra_bsat_movil') {
    Log "   $n : $(if (Test-Path "$ed\$n.npz") { 'OK' } else { 'FALTA' })"
}

# ─── 5. EL DPS MOVIL ───────────────────────────────────────────────────────
if ($SinDPS) { Log "[4/4] DPS movil: omitido por -SinDPS"; Log 'COMPLETO'; exit 0 }
Log "[4/4] DPS movil, semillas 42 y 43  (~6,8 h)"
foreach ($s in 42, 43) {
    $f = "$dps\runs_weap\dps_decretado\acu_completa_movil_seed$s.dat"
    if (Test-Path $f) {
        $d = $f -replace '\.dat$', '_sin_trinquete.dat'
        if (Test-Path $d) { Remove-Item $d -Force }
        Move-Item $f $d -Force
        Log "   apartado -> $(Split-Path $d -Leaf)"
    }
}
$t = Get-Date
& powershell -NoProfile -ExecutionPolicy Bypass `
    -File "$dps\encolar_dps_movil.ps1" *> "$log\dps_movil.txt"
Log "   exit $LASTEXITCODE en $([math]::Round(((Get-Date)-$t).TotalHours,1)) h"
Log 'COMPLETO'
