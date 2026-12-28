# DPS REAL, comparable con las superficies del decreto.
#
# ─── QUE LLENA ESTE EXPERIMENTO ────────────────────────────────────────────
# El peldaño hueco de la escalera. `decreto_sequia.py` enumera una FORMA de regla
# fijada de antemano —un corte unico, igual en todo el horizonte y en todos los
# escenarios— y optimiza un parametro dentro de ella. Un DPS optimiza una FUNCION
# de decision, y puede expresar cosas que la regla no: un umbral que se endurece
# con los anios, una respuesta que depende de cuanta infraestructura ya existe,
# histeresis entre encender y apagar.
#
# La diferencia acota lo que se puede concluir:
#     pierde la regla  ->  "la regla del decreto es demasiado rigida"
#     pierde la red    ->  "el indice no tiene informacion accionable aqui"
# La segunda es la afirmacion general, y es la que falta en el paper.
#
# ─── POR QUE NO SE USA lanzar_restringido.ps1 ──────────────────────────────
# Ese fija SOLO DPS_DATA_DIR y DPS_CIERRE, y deja todo el resto en los valores
# por omision de config_weap, que NO son los del experimento del decreto:
#
#                        decreto        omision del DPS
#   conjunto climatico   gcm_seq (12)   gcm
#   capacidad continua   1              False
#   tarifa del Acuerdo   1000 + 200     1200 + 300
#
# Con esas tres diferencias el DPS seria robusto sobre otro ensamble y con otro
# precio, y compararlo con las superficies como peldanos de la misma escalera
# seria invalido. Aqui se fijan las ONCE variables, no dos.
#
# NO HAY QUE TOCAR `n_climate`. En dps_restringido.py:538 y en
# decreto_sequia.py:425 esta escrito `n_climate=5`, pero scenario_builder.py:204
# lo ignora cuando DPS_SOW_SOLO_CLIMA=1 y DPS_CLIMATE_SET esta puesto:
#     n_cl = len(DPS_CLIMATE_RUNS) if DPS_SOW_SOLO_CLIMA and DPS_CLIMATE_RUNS
#            else n_climate
# Por eso el decreto llama con 5 y produce 12 mundos. La VERIFICACION PREVIA de
# mas abajo lo comprueba antes de quemar horas, en vez de confiar en esto.
#
# ─── COSTO, MEDIDO SOBRE ESTE EXPERIMENTO ──────────────────────────────────
# MEDIDO el 30-11-2026 en las semillas 42 y 43 con 12 mundos: `elapsed` de los
# .dat da 24317 s = **405 min (6.8 h) por semilla**, o 24.3 s por evaluacion.
#
# No se estima escalando por mundo. La extrapolacion anterior —5.45 s/mundo de
# los logs de octubre con 5 mundos, por 12 mundos, ~65 s/eval y ~18 h— daba 2.7
# veces el costo real, porque el emulador evalua los 12 mundos EN LOTE: el costo
# por evaluacion crece mucho menos que linealmente con el numero de mundos.
#
# Las semillas corren una por nucleo, asi que N semillas en paralelo cuestan
# ~6.8 h de reloj, no 6.8N.
#
# LA PRUEBA ES ASIMETRICA, y conviene explotarlo. Para REFUTAR que el indice es
# inutil basta UNA semilla que supere a la regla: es una prueba de existencia.
# Para SOSTENER el resultado negativo hacen falta varias, porque una sola que no
# encuentre nada puede ser mala suerte del optimizador. De ahi los dos modos:
#     (omision)  2 semillas, ~6.8 h  -> resuelve la existencia
#     -Todas     5 semillas, ~6.8 h  -> el estandar del frente h512, si sale
#                                        negativo y hay que sostenerlo
#
# ─── ESTO NO SE LANZA DESDE LA SESION DE CLAUDE ────────────────────────────
# El teardown de la aplicacion mata el arbol de procesos y ya se perdieron dos
# entrenamientos asi. Con -RegistrarTarea queda como tarea del Programador, que
# sobrevive al cierre de la sesion y del RDP. Al desconectar el RDP usar `tscon`.
#
# Uso:  .\lanzar_dps_decretado.ps1 -SoloVerificar   # chequea y no corre nada
#       .\lanzar_dps_decretado.ps1 -RegistrarTarea  # crea la tarea programada
#       .\lanzar_dps_decretado.ps1                  # corre aqui (se pierde al cerrar)
param(
    [ValidateSet('historica', 'movil')][string]$Modo = 'historica',
    [switch]$Todas,
    [switch]$SoloVerificar,
    [switch]$RegistrarTarea,
    [int]$Evaluaciones = 1000
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\dps_decretado"
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

# ─── LAS ONCE VARIABLES, iguales a lanzar_8_casos.ps1 ──────────────────────
$env:DPS_DATA_DIR        = ''        # h512 completo, el checkpoint vigente
$env:DPS_CIERRE          = '1'
$env:DPS_SOW_SOLO_CLIMA  = '1'       # con esta, DPS_CLIMATE_SET manda los mundos
$env:DPS_CLIMATE_SET     = 'gcm_seq' # 12 mundos: 8 GCM + 4 sequias sinteticas
$env:DPS_SOW_POP_SET     = '0.005'
$env:DPS_ROBUSTEZ        = 'semidesv'
$env:DPS_BSAT            = '1'
$env:DPS_TORCH_THREADS   = '1'
$env:DPS_CAP_CONTINUA    = '1'
$env:DPS_CAPEX_FORMA     = 'afin'
$env:DPS_ESTADO_SEPARADO = '0'
$env:DPS_ACUERDO_TARIFA      = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
$env:DPS_ACUERDO_CAP_LPS = '25'      # liberarlo no entrega nada: maximo real 24.6 L/s
$env:DPS_ACUERDO_K       = '0'
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA, Env:\DPS_BSAT_REF `
    -ErrorAction SilentlyContinue

$semillas = if ($Todas) { @(42, 43, 44, 45, 46) } else { @(42, 43) }
$suf = if ($Modo -eq 'movil') { '_movil' } else { '' }

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_dps_decretado$suf.txt" -Append | Out-Host
}

# ─── VERIFICACION PREVIA ───────────────────────────────────────────────────
# Comprueba, en el MISMO entorno que verian las semillas, que el ensamble son 12
# mundos y que la tarifa es la decretada. Vale la pena: un entorno mal puesto no
# falla, corre 18 h y devuelve un resultado incomparable.
Log "verificando la configuracion que verian las semillas..."
# Va por archivo y no por `python -c`: PowerShell le quita las comillas dobles
# al pasar un bloque multilinea a un ejecutable nativo, y
# `sys.path.insert(0, ".")` llegaba como `sys.path.insert(0, .)`.
$chk = & $py weap_dps\verifica_entorno.py 2>&1
$chk | Where-Object { $_ -match '^[A-Z0-9]+ ' } | ForEach-Object { Log "   $_" }

$esperado = @{ 'MUNDOS' = '12'; 'TARIFA' = '1000'; 'TRANSAC' = '200';
               'J4ACU' = '1200'; 'CAPCONT' = 'True'; 'CAPEX' = 'afin';
               'ROBUST' = 'semidesv' }
$malos = @()
foreach ($k in $esperado.Keys) {
    $linea = $chk | Where-Object { $_ -match "^$k " } | Select-Object -First 1
    $val = if ($linea) { ($linea -split ' ', 2)[1].Trim() } else { '(ausente)' }
    if ($val -ne $esperado[$k]) { $malos += "$k = $val, se esperaba $($esperado[$k])" }
}
if ($malos) {
    Log "ABORTA: la configuracion no es la del experimento del decreto."
    $malos | ForEach-Object { Log "   $_" }
    exit 1
}
Log "configuracion OK: 12 mundos, Acuerdo decretado 1000+200, capacidad continua."

# 24.3 s/eval MEDIDO con 12 mundos, no extrapolado por mundo (ver encabezado).
$hs = [math]::Round($Evaluaciones * 24.3 / 3600.0, 1)
Log "semillas: $($semillas -join ', ')   evaluaciones: $Evaluaciones"
Log "costo estimado: ~$hs h de reloj (las semillas van en paralelo, una por nucleo)"
if ($SoloVerificar) { Log "solo verificacion, no se lanza nada"; exit 0 }

# ─── TAREA PROGRAMADA ──────────────────────────────────────────────────────
if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File `"$dps\lanzar_dps_decretado.ps1`" " +
           "-Modo $Modo -Evaluaciones $Evaluaciones" + $(if ($Todas) { ' -Todas' } else { '' })
    $nom = "DPS_decretado$suf"
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(72)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName $nom -Action $acc -Settings $cfg `
        -Description "DPS restringido, 12 mundos, Acuerdo decretado 1000+200" `
        -Force | Out-Null
    Log "tarea '$nom' registrada. Para arrancarla ahora:"
    Log "   Start-ScheduledTask -TaskName '$nom'"
    Log "Para seguirla:  Get-Content '$out\acu_completa${suf}_seed42.log' -Tail 5 -Wait"
    exit 0
}

# ─── LANZAR ────────────────────────────────────────────────────────────────
# Los .log anteriores se conservan: la redireccion los truncaria.
Get-ChildItem "$out\acu_completa${suf}_seed*.log", "$out\acu_completa${suf}_seed*.out" `
    -ErrorAction SilentlyContinue | Where-Object Length -gt 0 | ForEach-Object {
        Move-Item $_.FullName "$($_.FullName).$($_.LastWriteTime.ToString('yyyyMMdd_HHmm'))" -Force
    }

$procs = @()
foreach ($sd in $semillas) {
    $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
        -ArgumentList @(
            'weap_dps\dps_restringido.py',
            '--levers', 'act_acuerdo', 'act_desalacion_completa',
            '--modo', $Modo, '--periodo', '26',
            '--evaluations', "$Evaluaciones", '--population', '50',
            '--seed', "$sd", '--lam', '1.0', '--checkpoint_every', '100',
            '--output', "$out\acu_completa${suf}_seed$sd.dat") `
        -RedirectStandardOutput "$out\acu_completa${suf}_seed$sd.out" `
        -RedirectStandardError  "$out\acu_completa${suf}_seed$sd.log"
    Log "lanzada semilla $sd (pid $($procs[-1].Id))"
    Start-Sleep -Seconds 5
}
Log "$($procs.Count) semillas corriendo. Checkpoint cada 100 evaluaciones, asi que"
Log "una interrupcion pierde a lo mas 100 (~40 min a 24.3 s/eval) y se reanuda sola."
