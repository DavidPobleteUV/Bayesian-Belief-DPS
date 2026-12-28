# COLA: espera a que termine la familia 4 y lanza el DPS con ventana MOVIL.
#
# ─── QUE HUECO LLENA ───────────────────────────────────────────────────────
# El DPS corrido hasta ahora tiene `modo: historica`: la referencia con que se
# estandariza el indice se calcula una vez sobre el registro observado y queda
# congelada. La rama MOVIL —la referencia se recalcula en cada corte con la
# ventana corrediza— no existe para la familia 5, de modo que la serie del DPS
# en los graficos es comparable con las reglas `f` y NO con las `m`.
#
# ─── POR QUE IMPORTA, MEDIDO ───────────────────────────────────────────────
# La movil NO es simplemente peor. En el plano J2 (deficit) vs J4 (costo) pierde
# de forma sistematica:
#     familia 2, deficit cero    52.05 fija   contra  52.47 movil
#     familia 3, deficit cero    30.80 fija   contra  31.25 movil
# Pero en el plano J4 vs J7 (trabajo agricola) NO QUEDA DOMINADA: la familia 2
# movil alcanza 30.38 MUSD con 4934 jornadas, y la fija no tiene ningun punto
# con J4 <= 30.38 y J7 >= 4934 a la vez (su punto vecino es 28.38 con 4878).
#
# El mecanismo es coherente: reestandarizar con ventana corrediza va normalizando
# la sequia, el gatillo se atrasa, se traspasa menos agua y queda mas trabajo
# agricola en pie, al precio de mas deficit y mas costo. O sea que la movil es
# una politica mas conservadora con el agricultor, no una mal calibrada.
#
# La pregunta que esta corrida responde: si esa ventaja distributiva sobrevive
# cuando la forma de la regla deja de ser un umbral unico. Dos salidas posibles:
#     la reproduce  ->  es una propiedad del OBSERVABLE reestandarizado
#     no la reproduce -> era un artefacto de la rigidez del umbral
#
# ─── POR QUE DESPUES DE LA FAMILIA 4 Y NO AHORA ────────────────────────────
# El 4.2f reparte 1452 celdas entre 5 procesos. Las semillas del DPS van una por
# nucleo y cada una pide un hilo de torch. Lanzarlas encima solo las haria
# competir por 6 nucleos fisicos: mas lento en total, no mas rapido.
#
# Se vigila el PROCESO de `decreto_sequia` y ADEMAS la aparicion del .npz de la
# familia 4. Solo el proceso no basta: el lanzador padre termina antes que sus
# hijos, y entre el 3.3f y el 4.2f hay un hueco de segundos en que no hay ningun
# proceso corriendo y la cola arrancaria en medio de la familia 3.
#
# ─── COSTO ─────────────────────────────────────────────────────────────────
# 405 min (6.8 h) por semilla, MEDIDO en las semillas 42 y 43 historicas. Dos
# semillas en paralelo, una por nucleo: ~6.8 h de reloj, no 13.6.
#
# ─── NO SE LANZA DESDE LA SESION DE CLAUDE ─────────────────────────────────
# El teardown mata el arbol de procesos y ya se perdieron dos entrenamientos
# asi. Va por tarea del Programador. Al desconectar el RDP usar `tscon`.
#
# Uso:  .\encolar_dps_movil.ps1 -RegistrarTarea   # crea la tarea y sale
#       .\encolar_dps_movil.ps1 -SoloListar       # dice que esta y que falta
param(
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [switch]$Todas,
    [int]$Evaluaciones = 1000,
    [int]$EsperaMaxMin = 600
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$out = "$dps\results\experimento_decreto"
$dout = "$dps\runs_weap\dps_decretado"
New-Item -ItemType Directory -Force "$out\logs", $dout | Out-Null
Set-Location $dps

# El .npz que marca el fin de la cola anterior (familia 4, gatillo pozos).
$centinela = "$out\crec_obra_bsat_fija.npz"

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_cola_dps_movil.txt" -Append | Out-Host
}
function Corriendo {
    @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -match 'decreto_sequia' }).Count
}

Log "================================================================"
Log "COLA DPS movil   evaluaciones: $Evaluaciones   todas: $Todas"
Log "  centinela familia 4: $(if (Test-Path $centinela) { 'ya existe' } else { 'falta' })"
Log "  procesos decreto_sequia en curso: $(Corriendo)"
foreach ($s in @(42, 43, 44, 45, 46)) {
    $f = "$dout\acu_completa_movil_seed$s.dat"
    if (Test-Path $f) { Log "  OJO: ya existe acu_completa_movil_seed$s.dat" }
}
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\encolar_dps_movil.ps1`" -Evaluaciones $Evaluaciones " +
           "-EsperaMaxMin $EsperaMaxMin" + $(if ($Todas) { ' -Todas' } else { '' })
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(24)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Cola_DPS_movil' -Action $acc `
        -Settings $cfg -Force `
        -Description "Espera la familia 4 y lanza el DPS con ventana movil" |
        Out-Null
    Log "tarea 'Cola_DPS_movil' registrada. Para arrancarla:"
    Log "   Start-ScheduledTask -TaskName 'Cola_DPS_movil'"
    exit 0
}

# ─── ESPERAR: el centinela Y la maquina libre ──────────────────────────────
# Las dos condiciones, no una. El .npz solo aparece al final del 4.2f, y entre
# corridas hay huecos en que no hay procesos: cualquiera de las dos por si sola
# arrancaria el DPS encima de trabajo en curso.
$t0 = Get-Date
$avisado = $false
while ($true) {
    $listo = (Test-Path $centinela) -and ((Corriendo) -eq 0)
    if ($listo) { break }
    if (-not $avisado) {
        Log "esperando la familia 4 (centinela + maquina libre); revisa cada 2 min"
        $avisado = $true
    }
    if (((Get-Date) - $t0).TotalMinutes -gt $EsperaMaxMin) {
        Log "ABORTA: pasaron $EsperaMaxMin min sin que termine la familia 4."
        Log "   centinela: $(Test-Path $centinela)   procesos: $(Corriendo)"
        Log "   No se arranca encima: competirian por los nucleos."
        exit 1
    }
    Start-Sleep -Seconds 120
}
$esp = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
Log "familia 4 lista y maquina libre tras $esp min de espera"

# ─── LANZAR ────────────────────────────────────────────────────────────────
# El lanzador hace su propia verificacion previa de las once variables de
# entorno y ABORTA con exit 1 si el entorno no es el del decreto, asi que no se
# repite aqui. Va en proceso aparte para no heredarle estas variables.
# Sin -Wait: el lanzador arranca las semillas con Start-Process y sale; las
# semillas sobreviven por si mismas y hacen checkpoint cada 100 evaluaciones.
$a = @('-NoProfile', '-ExecutionPolicy', 'Bypass',
       '-File', "$dps\lanzar_dps_decretado.ps1",
       '-Modo', 'movil', '-Evaluaciones', "$Evaluaciones") +
     $(if ($Todas) { @('-Todas') } else { @() })
Log "lanzando: lanzar_dps_decretado.ps1 -Modo movil -Evaluaciones $Evaluaciones"
$p = Start-Process -FilePath 'powershell.exe' -WorkingDirectory $dps -Wait `
    -NoNewWindow -PassThru -ArgumentList $a
if ($p.ExitCode -ne 0) {
    Log "FALLO: el lanzador salio con codigo $($p.ExitCode) (entorno mal puesto?)"
    Log "   revisa $dout\serie_dps_decretado_movil.txt"
    exit 1
}
Log "semillas del DPS movil lanzadas. Seguirlas con:"
Log "   Get-Content '$dout\acu_completa_movil_seed42.log' -Tail 5 -Wait"
Log "Salida esperada: acu_completa_movil_seed42.dat y _seed43.dat, ~6.8 h."
