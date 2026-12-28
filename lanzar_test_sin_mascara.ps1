# TEST ANIDADO: ¿sirve que cada palanca vea el estado de la otra?
#
# LA PREGUNTA. Con DPS_ESTADO_SEPARADO=1 el Acuerdo ve solo el SPI12 y la
# planta solo el SPI48 y su propia capacidad. Ninguna ve a la otra. La duda es
# si esa ceguera cuesta algo, y cuanto.
#
# EL DISENO. La politica separada es el CASO PARTICULAR de la compartida en que
# los 10 pesos cruzados valen cero. `anidar_sin_mascara.py` escribio copias de
# los .dat con esos pesos puestos en cero, y verifico que evaluadas sin mascara
# dan objetivos IDENTICOS (diferencia relativa 0,000e+00). Entonces las dos
# ramas de este test arrancan exactamente del mismo frente y del mismo numero
# de evaluaciones; lo unico que las distingue es la LIBERTAD de mover esos 10
# pesos.
#
#   rama LIBRE DE MASCARA : DPS_ESTADO_SEPARADO=0, --desde el .dat _cero
#   rama CONTROL          : DPS_ESTADO_SEPARADO=1, --desde el .dat original
#
# EL CONTROL NO ES OPCIONAL. Sin el, cualquier mejora se confundiria con el
# efecto de haber corrido 260 evaluaciones mas, que es lo que las dos ramas
# reciben por igual.
#
# SOLO LA VARIANTE `libre`. Es donde la separacion costo 21 % de hipervolumen;
# en `admisible` costo 3,7 %, de modo que el efecto a detectar seria cinco
# veces menor con el mismo ruido. Cuatro procesos, un nucleo cada uno.
#
# PRESUPUESTO. 130 eval/h medidos con 4 procesos en paralelo. 260 evaluaciones
# por corrida = 2 h, y son 2,6 generaciones sobre una poblacion de 100: alcanza
# para ver si el frente SE MUEVE, no para medir cuanto se movera al final.
param(
    [int]$Extra = 260,
    [string]$Etiqueta = 'sinmask',
    # Evaluaciones que YA traen los .dat de partida. 8500 los `3obj_spi48`
    # originales; 8760 los `sinmask` de la primera tanda.
    [int]$Base = 8500,
    # Vacio: partir de los `3obj_spi48` (primera tanda). Con valor: continuar la
    # tanda anterior, p.ej. 'sinmask' toma red_libre_seedS_3obj_sinmask_RAMA.dat
    # y conserva la rama, de modo que `nomask` sigue sin mascara y `ctrl` con
    # ella. Las dos ramas reciben SIEMPRE el mismo presupuesto.
    [string]$DesdeTag = ''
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

Log "=== TEST ANIDADO sin mascara: $Extra evaluaciones extra sobre $Base -> $NFE"
$jobs = @()
foreach ($r in @(
        @{ rama = 'nomask'; sep = '0'; suf = '_cero' },
        @{ rama = 'ctrl'; sep = '1'; suf = '' })) {
    foreach ($s in @(42, 7)) {
        $desde = if ($DesdeTag) {
            "$out\red_libre_seed${s}_3obj_${DesdeTag}_$($r.rama).dat"
        } else {
            "$out\red_libre_seed${s}_3obj_spi48$($r.suf).dat"
        }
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
                --output $f 2>&1 | Out-String
        } -ArgumentList $py, $dps, $estado, $s, $f, $desde, $r.sep, $NFE
    }
}
Log "$($jobs.Count) corridas en paralelo, un nucleo cada una"
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { Receive-Job $j | Out-File "$log.job$($j.Id)" -Encoding utf8 }
$n = (Get-ChildItem $out -Filter "red_libre_*_${Etiqueta}_*.dat").Count
Log "COMPLETO: $n .dat con etiqueta $Etiqueta"
