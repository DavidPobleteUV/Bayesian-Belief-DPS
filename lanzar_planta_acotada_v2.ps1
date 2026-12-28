# ============================================================================
# lanzar_planta_acotada_v2.ps1 - la corrida con los cuatro arreglos del 18-12.
#
# CAMBIA CUATRO COSAS respecto de `lanzar_planta_acotada_spi48.ps1`, y hay que
# tenerlo presente al comparar: el frente que salga NO aisla ninguna de ellas.
#
#  1. ENVOLVENTE MONOTONA (DPS_ENVOLVENTE_MONOTONA=1). La regla compra desde su
#     umbral hacia TODA la sequia. Sin esto, 88 de 100 politicas del frente
#     anterior compraban MENOS en sequia extrema que en sequia moderada.
#
#  2. PASO MINIMO 5 L/s (antes 15). Con 15, medido sobre las 100 politicas, 93
#     no podian pedir mas de 40 L/s en NINGUN estado concebible y ninguna podia
#     llegar a 70: el escalon exigia saltos que la sigmoide no contiene. El
#     paso MAXIMO sigue en 15, de modo que la ampliacion es libre entre 5 y 15.
#
#  3. SESGOS ACOTADOS A +-1 (DPS_LIM_SESGO). Los pesos siguen en +-3. Con la
#     caja unica los sesgos llegaban a 2,32 de mediana contra 0,15 de los
#     pesos, y saturaban las unidades ocultas.
#
#  4. eps-NSGA-II (DPS_EPSILONS). Tolerancias de 10 mil m3, 0,5 MUSD y 50
#     jornadas, las mismas del filtro que colapso el frente anterior de 100 a
#     23-32 politicas. Evita gastar presupuesto en poblar puntos que no son
#     decisiones distintas.
#
# LA MASCARA SE MANTIENE (DPS_ESTADO_SEPARADO=1): acuerdo <- spi_12, planta <-
# spi_48. El test anidado favorece la rama sin mascara en las 4 replicas, pero
# sin mascara dos de las politicas leidas dimensionaban la planta con el indice
# CORTO, que es justo lo que la especificacion quiere evitar.
#
# NO PISA NADA: etiqueta `3obj_v2`.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE: se programa con schtasks, porque al
# cerrar la app muere el arbol de procesos.
# ============================================================================
param(
    [double]$QMax = 0.070,
    [int]$NFE = 8500,
    [int]$Poblacion = 100,
    [int]$Hidden = 4,
    [string]$Objetivos = 'J2_unmet_ap,J4_supply_cost,J7_agri_labor',
    [string]$Etiqueta = '3obj_v2',
    # Que variantes lanzar. Existe porque el 07-12 las dos `admisible` murieron
    # a los minutos por un NameError en la mascara del tope mientras las dos
    # `libre` seguian bien: habia que relanzar SOLO las caidas, y correr el
    # script entero habria arrancado dos `libre` duplicadas (el salto por
    # existencia mira el .dat, que no se escribe hasta el final).
    [string]$Variantes = 'libre,admisible'
)

$ErrorActionPreference = 'Stop'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_planta_acotada"
$dat = "$dps\runs_weap\planta_acotada"

Set-Location $dps
New-Item -ItemType Directory -Force -Path "$out\logs", $dat | Out-Null

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_acotada_v2.txt" -Append | Out-Host
}

# ─── ENTORNO ───────────────────────────────────────────────────────────────
# IDENTICO al de `lanzar_planta_acotada.ps1` salvo DPS_ESTADO_SEPARADO.
$env:DPS_CIERRE           = '1'
$env:DPS_SOW_SOLO_CLIMA   = '1'
$env:DPS_ROBUSTEZ         = 'semidesv'
$env:DPS_BSAT             = '1'
$env:DPS_TORCH_THREADS    = '1'
$env:DPS_CAP_CONTINUA     = '1'
$env:DPS_CAPEX_FORMA      = 'afin'
$env:DPS_ESTADO_SEPARADO  = '1'             # <-- LO QUE CAMBIA
$env:DPS_CLIMATE_SET      = 'gcm_seq'
$env:DPS_SOW_POP_SET      = '0.005'
$env:DPS_ACUERDO_TARIFA   = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
$env:DPS_ACUERDO_CAP_LPS  = '25'
$env:DPS_ACUERDO_K        = '0'
$env:DPS_FRAC_FIJO_AMP    = '0.31494'
$env:DPS_CAP_INICIAL      = '0.010'
$env:DPS_Q_INICIAL_MAX    = '0.025'
$env:DPS_Q_PASO_MIN       = '0.005'   # <-- 5 L/s, antes 15
$env:DPS_Q_PASO_MAX       = '0.015'
$env:DPS_Q_MAX_DESAL      = ('{0:0.000}' -f $QMax)
$env:DPS_OBJETIVOS        = $Objetivos
$env:OMP_NUM_THREADS      = '1'
$env:MKL_NUM_THREADS      = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS  = '1'
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
$env:DPS_ENVOLVENTE_MONOTONA = '1'          # <-- arreglo 1
$env:DPS_LIM_SESGO           = '1.0'        # <-- arreglo 3
# J2 [m3], J4 [CLP], J7 [jornadas], en el orden de DPS_OBJETIVOS
$env:DPS_EPSILONS            = '10000,4.75e8,50'   # <-- arreglo 4
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA, Env:\DPS_ACUERDO_TOPE_SPI12 `
    -ErrorAction SilentlyContinue
foreach ($f in @($py, $env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Log "ABORTA: falta $f"; exit 1 }
}
# La gamma de 208 semanas tiene que existir ANTES de las 14 h de corrida, no
# descubrirse a los dos minutos del arranque de cada hijo.
$g = "$dps\data_weap\reference\spi_gamma.json"
if (-not (Test-Path $g)) { Log "ABORTA: falta $g"; exit 1 }
if (-not ((Get-Content $g -Raw | ConvertFrom-Json).ventanas.PSObject.Properties.Name -contains 'spi_48')) {
    Log "ABORTA: spi_gamma.json no trae la ventana spi_48"; exit 1
}

$estado = @('spi_12', 'spi_48', 'built_desalacion_completa')
Log "ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida"
Log "hidden $Hidden, poblacion $Poblacion, $NFE evaluaciones, techo $($env:DPS_Q_MAX_DESAL) m3/s"

# ─── LAS CUATRO REDES, EN PARALELO ─────────────────────────────────────────
$trabajos = @()
$pedidas = $Variantes -split ',' | ForEach-Object { $_.Trim() }
foreach ($v in @(@{n = 'libre'; t = '' }, @{n = 'admisible'; t = '-1.04' })) {
    if ($pedidas -notcontains $v.n) { Log "-> variante $($v.n): no pedida, se salta"; continue }
    foreach ($s in @(42, 7)) {
        $f = "$dat\red_$($v.n)_seed${s}_$Etiqueta.dat"
        if (Test-Path $f) { Log "-> $(Split-Path $f -Leaf): ya existe, se salta"; continue }
        Log "-> $(Split-Path $f -Leaf)   (tope: $(if ($v.t) { $v.t } else { 'ninguno' }))"
        $trabajos += Start-Job -ArgumentList $py, $dps, $f, $s, $NFE, $v.t, $Poblacion, $Hidden, (, $estado), `
            $env:DPS_ENVOLVENTE_MONOTONA, $env:DPS_LIM_SESGO, $env:DPS_EPSILONS, `
            $env:DPS_Q_PASO_MIN -ScriptBlock {
            param($py, $dps, $f, $s, $nfe, $tope, $pob, $hid, $est,
                  $ev, $ls, $ep, $pmin)
            Set-Location $dps
            foreach ($v in 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                           'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS') {
                Set-Item -Path "Env:\$v" -Value '1'
            }
            # Start-Job arranca un proceso LIMPIO: lo del padre no viaja solo.
            $env:DPS_ENVOLVENTE_MONOTONA = $ev
            $env:DPS_LIM_SESGO           = $ls
            $env:DPS_EPSILONS            = $ep
            $env:DPS_Q_PASO_MIN          = $pmin
            if ($tope) { $env:DPS_ACUERDO_TOPE_SPI12 = $tope }
            else { Remove-Item Env:\DPS_ACUERDO_TOPE_SPI12 -ErrorAction SilentlyContinue }
            & $py weap_dps\dps_restringido.py `
                --levers act_acuerdo act_desalacion_completa `
                --estado @est `
                --hidden $hid --population $pob `
                --evaluations $nfe --seed $s --lam 1.0 --periodo 26 `
                --checkpoint_every 200 `
                --output $f 2>&1 | Out-String
        }
    }
}
if ($trabajos) {
    Log "$($trabajos.Count) corridas de red en paralelo, un nucleo cada una"
    $t0 = Get-Date
    $trabajos | Wait-Job | Out-Null
    foreach ($j in $trabajos) {
        $txt = Receive-Job $j -ErrorAction SilentlyContinue
        if ($txt) {
            $txt | Out-File (Join-Path "$out\logs" "red_v2_$($j.Id).txt") -Encoding utf8
        }
        if ($j.State -ne 'Completed') {
            Log "   red job $($j.Id): $($j.State)  -> logs\red_v2_$($j.Id).txt"
        }
        Remove-Job $j -Force
    }
    $hechos = @(Get-ChildItem (Join-Path $dat "red_*_$Etiqueta.dat") -ErrorAction SilentlyContinue).Count
    Log "redes: $hechos .dat con etiqueta $Etiqueta en $dat"
    Log "redes COMPLETAS en $([math]::Round(((Get-Date) - $t0).TotalHours, 1)) h"
}
Log "COMPLETO"

# ─── COMO SE ENCOLA ────────────────────────────────────────────────────────
# Desde una consola normal, NO desde la sesion de Claude: si el proceso cuelga
# del arbol de la app, al cerrarla se mata la corrida a medias.
#
#   schtasks /Create /TN PlantaAcotadaSPI48 /SC ONCE /ST 22:00 /F /IT /TR `
#     "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\lanzar_planta_acotada_spi48.ps1"
#
# Para arrancar ahora mismo:  schtasks /Run /TN PlantaAcotadaSPI48
