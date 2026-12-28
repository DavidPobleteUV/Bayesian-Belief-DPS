# ============================================================================
# PLANTA ACOTADA — VARIANTE DE ESTADO SEPARADO (spi_12 / spi_48)
#
# QUE CORRIGE. Las cuatro redes publicadas corrieron con
# `estado = [spi_12, built_desalacion_completa]` y DPS_ESTADO_SEPARADO=0, o sea
# con UNA sola subred donde las dos palancas —Acuerdo y desaladora— leian el
# MISMO indice de 12 meses. La especificacion era otra:
#
#     el Acuerdo varia solo con SPI12      (accion reversible, escala corta)
#     la ampliacion de planta solo con SPI48 (obra irreversible, escala larga)
#
# Esto lo implementa. `DPS_ESTADO_SEPARADO=1` parte la red en DOS subredes
# disjuntas —no basta enmascarar la primera capa, porque las ocultas mezclan y
# W2 reparte a las dos salidas— y el estado pasa a tener tres entradas.
#
# POR QUE HACIA FALTA TOCAR CODIGO. `spi_48` NO existe en el estado que entrega
# el emulador (solo `spi_12` y `spi_24`), y `policy_fn` lee con
# `state.get(f, 0.0)`: pedirlo antes de este arreglo daba una entrada muerta en
# cero, en todas las decisiones de todos los mundos, sin un solo aviso. Ahora
# `preparar_indice` arma una gamma y una serie acumulada por CADA ventana del
# estado, con la misma maquinaria que el spi_12, y `verificar_estado` deja de
# abortar por una variable que el pipe calcula por su cuenta.
#
# HIDDEN 4, COMO LA PUBLICADA. Al separar, la mitad de los pesos queda inerte:
#
#   publicada (estado compartido)   22 pesos buscados,  22 activos
#   separada, M=4                   26 pesos buscados,  16 activos
#   separada, M=6                   38 pesos buscados,  23 activos
#
# Se eligio M=6 el 07-12 para igualar los pesos ACTIVOS (23 contra 22) y se
# descarto el mismo dia: NSGA-II no ve la mascara. Muta y cruza el vector
# COMPLETO, de modo que con M=6 la busqueda es en 38 dimensiones —15 de ellas
# inertes, que no cambian el objetivo pero diluyen el cruzamiento— contra las
# 22 de la corrida publicada. El riesgo deja de ser una subred delgada y pasa a
# ser falta de convergencia, que produce el MISMO confundido por la otra puerta.
#
# Con M=4 la subred de la planta se queda con 2 unidades ocultas, y es
# suficiente: la regla que tiene que expresar es «amplia si el spi_48 esta bajo,
# con el corte desplazado segun la capacidad ya comprometida», o sea un umbral
# que se mueve con una segunda entrada. Eso lo hace UNA unidad; con dos sobra.
#
# Asi el experimento cambia UNA sola cosa respecto del publicado: que observa
# cada palanca. Si el frente sale claramente peor, ahi vale la corrida de
# control con -Hidden 6 para descartar estrechez de la subred.
#
# NO PISA NADA. Los .dat llevan la etiqueta `3obj_spi48`; los `3obj` publicados
# siguen donde estan y las figuras actuales no cambian.
#
# LA REJILLA NO SE RE-CORRE: el comparador de regla de umbral ya usaba
# `act_desalacion_completa=spi_48`, que era precisamente la asimetria. Solo
# cambian las redes.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE. Ver el pie del archivo.
# ============================================================================
param(
    [double]$QMax = 0.070,
    [int]$NFE = 8500,
    [int]$Poblacion = 100,
    [int]$Hidden = 4,
    [string]$Objetivos = 'J2_unmet_ap,J4_supply_cost,J7_agri_labor',
    [string]$Etiqueta = '3obj_spi48',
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
        Tee-Object -FilePath "$out\logs\serie_acotada_spi48.txt" -Append | Out-Host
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
$env:DPS_Q_PASO_MIN       = '0.015'
$env:DPS_Q_PASO_MAX       = '0.015'
$env:DPS_Q_MAX_DESAL      = ('{0:0.000}' -f $QMax)
$env:DPS_OBJETIVOS        = $Objetivos
$env:OMP_NUM_THREADS      = '1'
$env:MKL_NUM_THREADS      = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS  = '1'
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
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
        $trabajos += Start-Job -ArgumentList $py, $dps, $f, $s, $NFE, $v.t, $Poblacion, $Hidden, (, $estado) -ScriptBlock {
            param($py, $dps, $f, $s, $nfe, $tope, $pob, $hid, $est)
            Set-Location $dps
            foreach ($v in 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                           'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS') {
                Set-Item -Path "Env:\$v" -Value '1'
            }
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
            $txt | Out-File (Join-Path "$out\logs" "red_spi48_$($j.Id).txt") -Encoding utf8
        }
        if ($j.State -ne 'Completed') {
            Log "   red job $($j.Id): $($j.State)  -> logs\red_spi48_$($j.Id).txt"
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
