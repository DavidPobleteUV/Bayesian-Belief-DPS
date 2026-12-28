# TEST ANIDADO, REPLICAS ADICIONALES
#
# POR QUE ESTE SCRIPT Y NO `lanzar_test_sin_mascara.ps1`. Aquel usa el MISMO
# numero para tres cosas: la semilla del algoritmo (--seed), el nombre del .dat
# y cual frente base se inyecta. Eso impide agregar una replica, porque una
# semilla nueva no tiene frente base propio a 8500 nfe (desde cero serian ~76 h).
# Aca la semilla del buscador y el frente de partida son parametros separados.
#
# EL DISENO, igual que antes: dos ramas con el MISMO presupuesto y el MISMO
# frente de partida; lo unico que las distingue es la libertad de mover los 10
# pesos que conectan una palanca con el estado de la otra.
#   rama nomask : DPS_ESTADO_SEPARADO=0, --desde el .dat _cero
#   rama ctrl   : DPS_ESTADO_SEPARADO=1, --desde el .dat original
#
# QUE AGREGA. Medido 17-12-2026: el delta nomask menos ctrl dio +1,42 pp
# partiendo del frente de la semilla 42 y +0,31 pp del de la 7. Mismo signo,
# magnitud cuatro veces distinta. Con una replica por cada frente de partida
# (123 sobre el de 42, 2024 sobre el de 7) quedan DOS mediciones por frente, y
# recien ahi se puede separar el ruido del buscador del efecto del punto de
# partida.
#
# PRESUPUESTO. 144 eval/h medidos anoche con 4 procesos en paralelo. 1460
# evaluaciones cierran en 9960 nfe, el mismo punto final que las ramas ya
# medidas, en ~10,1 h.
param(
    [int]$Extra = 1460,
    [string]$Etiqueta = 'rep3',
    # Evaluaciones que ya trae el .dat de partida.
    [int]$Base = 8500,
    # semilla del buscador : semilla cuyo frente base se inyecta
    [hashtable]$Pares = @{ 123 = 42; 2024 = 7 }
)

$ErrorActionPreference = 'Stop'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\planta_acotada"
$log = "$dps\results\experimento_planta_acotada\logs\test_$Etiqueta.txt"
$NFE = $Base + $Extra

function Log($m) {
    $s = "$(Get-Date -f 'yyyy-MM-dd HH:mm:ss')  $m"
    Write-Host $s
    Add-Content -Path $log -Value $s -Encoding utf8
}

$env:DPS_CIERRE = '1'; $env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ = 'semidesv'; $env:DPS_BSAT = '1'
$env:DPS_TORCH_THREADS = '1'; $env:DPS_CAP_CONTINUA = '1'
$env:DPS_CAPEX_FORMA = 'afin'; $env:DPS_CLIMATE_SET = 'gcm_seq'
$env:DPS_SOW_POP_SET = '0.005'; $env:DPS_ACUERDO_TARIFA = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'; $env:DPS_ACUERDO_CAP_LPS = '25'
$env:DPS_ACUERDO_K = '0'; $env:DPS_FRAC_FIJO_AMP = '0.31494'
$env:DPS_CAP_INICIAL = '0.010'; $env:DPS_Q_INICIAL_MAX = '0.025'
$env:DPS_Q_PASO_MIN = '0.015'; $env:DPS_Q_PASO_MAX = '0.015'
$env:DPS_Q_MAX_DESAL = '0.070'
$env:DPS_OBJETIVOS = 'J2_unmet_ap,J4_supply_cost,J7_agri_labor'
$env:OMP_NUM_THREADS = '1'; $env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'; $env:NUMEXPR_NUM_THREADS = '1'
$env:DPS_BSAT_REF = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
Remove-Item Env:\DPS_ACUERDO_TOPE_SPI12 -ErrorAction SilentlyContinue
Remove-Item Env:\DPS_CAPEX_LEGADO -ErrorAction SilentlyContinue
Remove-Item Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue

$estado = @('spi_12', 'spi_48', 'built_desalacion_completa')

Log "=== REPLICAS test anidado: $Extra evaluaciones sobre $Base -> $NFE"
$jobs = @()
foreach ($r in @(
        @{ rama = 'nomask'; sep = '0'; suf = '_cero' },
        @{ rama = 'ctrl'; sep = '1'; suf = '' })) {
    foreach ($s in $Pares.Keys) {
        $sBase = $Pares[$s]
        $desde = "$out\red_libre_seed${sBase}_3obj_spi48$($r.suf).dat"
        $f = "$out\red_libre_seed${s}_3obj_${Etiqueta}_$($r.rama).dat"
        if (-not (Test-Path $desde)) { throw "falta $desde" }
        Log "-> $(Split-Path $f -Leaf)   separado=$($r.sep)   desde $(Split-Path $desde -Leaf)"
        $jobs += Start-Job -ScriptBlock {
            param($py, $dps, $est, $s, $f, $desde, $sep, $nfe)
            Set-Location $dps
            $env:DPS_ESTADO_SEPARADO = $sep
            & $py weap_dps\dps_restringido.py `
                --estado @est `
                --levers act_acuerdo act_desalacion_completa `
                --hidden 4 --population 100 `
                --evaluations $nfe --seed $s --lam 1.0 --periodo 26 `
                --modo historica --desde $desde `
                --checkpoint_every 100 `
                --output $f 2>&1 | Out-String
        } -ArgumentList $py, $dps, $estado, $s, $f, $desde, $r.sep, $NFE
    }
}
Log "$($jobs.Count) corridas en paralelo, un nucleo cada una"
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { Receive-Job $j | Out-File "$log.job$($j.Id)" -Encoding utf8 }
$n = (Get-ChildItem $out -Filter "red_libre_*_${Etiqueta}_*.dat").Count
Log "COMPLETO: $n .dat con etiqueta $Etiqueta"
