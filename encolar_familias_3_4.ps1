# COLA: completa la familia 3 y despues corre la familia 4.
#
# ─── QUE ENCADENA ──────────────────────────────────────────────────────────
#   1. lanzar_regla_con_capacidad.ps1   familia 3 completa, 6 configuraciones.
#                                       Las ya hechas las SALTA por su guarda,
#                                       asi que corre solo 3.1m, 3.2m y 3.3f.
#   2. lanzar_obra_creciente.ps1        familia 4, el 4.2f (gatillo pozos).
#
# ─── POR QUE UNA COLA Y NO DOS TAREAS A LA VEZ ─────────────────────────────
# Cada lanzador reparte sus celdas entre $Workers procesos, de modo que el
# paralelismo esta DENTRO de la corrida. Correr los dos a la vez solo los haria
# competir por los mismos nucleos, y sobre 6 fisicos con 5 workers cada uno
# quedaria la maquina a 10 procesos computando: mas lento en total, no mas rapido.
#
# ─── LA ESPERA INICIAL ─────────────────────────────────────────────────────
# Al arrancar hay una corrida en curso (el 3.2f). Esperar a que los procesos de
# `decreto_sequia` desaparezcan es mas robusto que mirar el estado de la tarea:
# el lanzador padre termina antes que sus hijos y la tarea figura `Ready` con
# trabajo todavia corriendo, que es como se veria un falso «ya acabo».
#
# Se vigila el PROCESO y no el archivo de salida porque el .npz aparece recien al
# final: un chequeo por archivo arrancaria la cola encima de la corrida en curso.
#
# ─── NO SE LANZA DESDE LA SESION DE CLAUDE ─────────────────────────────────
# El teardown mata el arbol de procesos. Va por tarea del Programador.
#
# Uso:  .\encolar_familias_3_4.ps1 -RegistrarTarea
#       .\encolar_familias_3_4.ps1 -SoloListar
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [int]$EsperaMaxMin = 180
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$out = "$dps\results\experimento_decreto"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_cola_3_4.txt" -Append | Out-Host
}

$pasos = @(
    @{ n = 'familia 3 (capacidad elegible)'; s = 'lanzar_regla_con_capacidad.ps1'
       o = @('cap_obra_spi48_fija', 'cap_obra_spi48_movil', 'cap_obra_bsat_fija',
             'cap_obra_bsat_movil', 'cap_obra_sgi', 'cap_obra_spi48_o_sgi') }
    @{ n = 'familia 4 (obra creciente)';     s = 'lanzar_obra_creciente.ps1'
       o = @('crec_obra_bsat_fija') }
)

Log "================================================================"
Log "COLA familias 3 y 4   workers: $Workers"
foreach ($p in $pasos) {
    $hay = @($p.o | Where-Object { Test-Path "$out\$_.npz" })
    Log ("  {0,-32} {1} de {2} ya estan" -f $p.n, $hay.Count, $p.o.Count)
}
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\encolar_familias_3_4.ps1`" -Workers $Workers " +
           "-EsperaMaxMin $EsperaMaxMin"
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(12)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Cola_familias_3_4' -Action $acc `
        -Settings $cfg -Force `
        -Description "Completa familia 3 y corre familia 4" | Out-Null
    Log "tarea 'Cola_familias_3_4' registrada."
    exit 0
}

# ─── ESPERAR A QUE SE LIBERE LA MAQUINA ────────────────────────────────────
function Corriendo {
    @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -match 'decreto_sequia' }).Count
}
$t0 = Get-Date
$n = Corriendo
if ($n -gt 0) { Log "esperando: hay $n procesos de decreto_sequia en curso" }
while ((Corriendo) -gt 0) {
    if (((Get-Date) - $t0).TotalMinutes -gt $EsperaMaxMin) {
        Log "ABORTA: pasaron $EsperaMaxMin min y la corrida previa sigue."
        Log "   No se arranca encima: competirian por los nucleos."
        exit 1
    }
    Start-Sleep -Seconds 60
}
if ($n -gt 0) {
    Log "libre tras $([math]::Round(((Get-Date) - $t0).TotalMinutes, 1)) min de espera"
}

# ─── CORRER, uno por proceso ───────────────────────────────────────────────
# Proceso separado por lanzador: cada uno fija variables de entorno distintas y
# compartir el proceso de PowerShell las mezclaria entre corridas.
$ok = 0
foreach ($p in $pasos) {
    $t = Get-Date
    Log "---- $($p.n) ----"
    Start-Process -FilePath 'powershell.exe' -WorkingDirectory $dps -Wait `
        -NoNewWindow -ArgumentList @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass',
            '-File', "$dps\$($p.s)", '-Workers', "$Workers") | Out-Null
    $m = [math]::Round(((Get-Date) - $t).TotalMinutes, 1)
    $hay = @($p.o | Where-Object { Test-Path "$out\$_.npz" })
    if ($hay.Count -eq $p.o.Count) {
        Log "$($p.n) OK en $m min ($($hay.Count)/$($p.o.Count))"; $ok++
    } else {
        $falta = @($p.o | Where-Object { -not (Test-Path "$out\$_.npz") })
        Log "$($p.n) INCOMPLETO en $m min: falta $($falta -join ', ')"
    }
}
Log "COLA COMPLETA: $ok de $($pasos.Count) pasos"
