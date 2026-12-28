# COLA: espera a que terminen las semillas del DPS movil y corre el barrido de
# capacidades chicas (0.01 a 0.10 m3/s) en 3.1f y 3.2f.
#
# ─── QUE ESPERA, Y POR QUE DOS CONDICIONES ─────────────────────────────────
# El DPS movil son dos procesos `dps_restringido` lanzados el 30-11-2026 a las
# 19:04, ~6.8 h cada uno, que terminan cerca de las 02:40. Se vigilan DOS cosas:
#
#   1. que no quede ningun proceso `dps_restringido` corriendo
#   2. que existan los DOS .dat de salida
#
# Solo el proceso no basta: si una semilla aborta temprano, los procesos
# desaparecen y la cola arrancaria creyendo que todo salio bien. Solo el archivo
# tampoco: el .dat de checkpoint aparece antes del final.
#
# Si al cumplirse el plazo falta alguno de los .dat, la cola NO se queda colgada:
# corre el barrido igual y lo ANOTA, porque el barrido no depende del DPS —son
# experimentos independientes y lo unico que comparten es la maquina.
#
# ─── POR QUE NO EN PARALELO ────────────────────────────────────────────────
# El DPS usa 2 de los 6 nucleos fisicos (una semilla por nucleo, un hilo de torch
# cada una), asi que tecnicamente sobran 4. Correr el barrido con 3 workers
# encima lo terminaria hacia las 22:30 en vez de las 05:15, a cambio de alargar
# el DPS. Se deja secuencial porque es lo acordado: el DPS movil es el que cierra
# la simetria de la escalera y no conviene ensuciarle el tiempo de corrida, que
# es el unico dato con que se estima el costo de las semillas siguientes.
#
# ─── NO SE LANZA DESDE LA SESION DE CLAUDE ─────────────────────────────────
# El teardown mata el arbol de procesos. Va por tarea del Programador.
#
# Uso:  .\encolar_capacidad_chica.ps1 -RegistrarTarea
#       .\encolar_capacidad_chica.ps1 -SoloListar
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [string]$Capacidades = '0.01 0.02 0.03 0.04 0.05 0.10',
    [int]$EsperaMaxMin = 600
)
$ErrorActionPreference = 'Continue'

$dps  = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$out  = "$dps\results\experimento_decreto"
$dout = "$dps\runs_weap\dps_decretado"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

$dats = @("$dout\acu_completa_movil_seed42.dat",
          "$dout\acu_completa_movil_seed43.dat")
$salidas = @('capmin_obra_spi48_fija', 'capmin_obra_bsat_fija')

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_cola_cap_chica.txt" -Append | Out-Host
}
function DpsCorriendo {
    @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -match 'dps_restringido' }).Count
}

Log "================================================================"
Log "COLA capacidades chicas   workers: $Workers"
Log "  capacidades: $Capacidades"
Log "  procesos dps_restringido en curso: $(DpsCorriendo)"
foreach ($d in $dats) {
    Log ("  {0}: {1}" -f (Split-Path $d -Leaf),
         $(if (Test-Path $d) { 'existe' } else { 'falta' }))
}
foreach ($s in $salidas) {
    if (Test-Path "$out\$s.npz") { Log "  OJO: ya existe $s.npz (se saltaria)" }
}
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\encolar_capacidad_chica.ps1`" -Workers $Workers " +
           "-Capacidades `"$Capacidades`" -EsperaMaxMin $EsperaMaxMin"
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(20)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Cola_capacidad_chica' -Action $acc `
        -Settings $cfg -Force `
        -Description "Espera el DPS movil y corre capacidades 0.01-0.10" |
        Out-Null
    Log "tarea 'Cola_capacidad_chica' registrada. Para arrancarla:"
    Log "   Start-ScheduledTask -TaskName 'Cola_capacidad_chica'"
    exit 0
}

# ─── ESPERAR ───────────────────────────────────────────────────────────────
$t0 = Get-Date
$avisado = $false
while ($true) {
    $faltan = @($dats | Where-Object { -not (Test-Path $_) })
    if ((DpsCorriendo) -eq 0 -and $faltan.Count -eq 0) {
        Log "DPS movil completo ($($dats.Count)/$($dats.Count) .dat) tras " +
            "$([math]::Round(((Get-Date) - $t0).TotalMinutes, 1)) min de espera"
        break
    }
    if (-not $avisado) {
        Log "esperando el DPS movil; revisa cada 5 min"
        $avisado = $true
    }
    if (((Get-Date) - $t0).TotalMinutes -gt $EsperaMaxMin) {
        # No se aborta: el barrido es independiente del DPS y lo unico que
        # comparten es la maquina. Se corre igual y queda anotado.
        Log "PLAZO VENCIDO ($EsperaMaxMin min). procesos: $(DpsCorriendo), " +
            "faltan: $($faltan.Count) .dat"
        if ((DpsCorriendo) -gt 0) {
            Log "ABORTA: el DPS sigue corriendo, no se arranca encima."
            exit 1
        }
        Log "el DPS no corre pero falta(n) $($faltan -join ', '): se corre el"
        Log "   barrido igual, son experimentos independientes. REVISAR el DPS."
        break
    }
    Start-Sleep -Seconds 300
}

# ─── CORRER ────────────────────────────────────────────────────────────────
# Proceso aparte: el lanzador fija sus propias variables de entorno y
# compartir el proceso de PowerShell las mezclaria.
$t = Get-Date
Log "---- lanzando lanzar_capacidad_chica.ps1 ----"
# OJO con el entrecomillado de -Capacidades. `Start-Process -ArgumentList` une
# los elementos con espacios SIN comillarlos, asi que pasar el string
# '0.01 0.02 0.03 0.04 0.05 0.10' como un elemento mas lo parte en seis: al
# lanzador le llega -Capacidades 0.01 y los otros cinco quedan como argumentos
# posicionales sueltos, que PowerShell descarta en silencio. El 30-11-2026 eso
# corrio el barrido con UNA sola capacidad y el .npz salio con 121 celdas en vez
# de 726, sin ningun error. Las comillas internas son obligatorias.
Start-Process -FilePath 'powershell.exe' -WorkingDirectory $dps -Wait `
    -NoNewWindow -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass',
        '-File', "`"$dps\lanzar_capacidad_chica.ps1`"",
        '-Workers', "$Workers", '-Capacidades', "`"$Capacidades`"") | Out-Null
$m = [math]::Round(((Get-Date) - $t).TotalMinutes, 1)
$hay = @($salidas | Where-Object { Test-Path "$out\$_.npz" })
if ($hay.Count -eq $salidas.Count) {
    Log "COLA COMPLETA en $m min ($($hay.Count)/$($salidas.Count))"
} else {
    $f = @($salidas | Where-Object { -not (Test-Path "$out\$_.npz") })
    Log "INCOMPLETA en $m min: falta $($f -join ', ')"
}
Log "Leer con:  python weap_dps\leer_casos.py --familia 3"
Log "   (los dos capmin_* ya estan en FAMILIAS[3] como 3.1f- y 3.2f-)"
