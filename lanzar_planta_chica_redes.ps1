# ============================================================================
# EXPERIMENTO «PLANTA CHICA» — LAS DOS REDES DE REFERENCIA
#
# La rejilla de `lanzar_planta_chica.ps1` enumera una familia de politicas de
# CUATRO parametros: los dos umbrales, el paso y la espera. Estas dos corridas
# existen para contestar que deja esa familia sobre la mesa.
#
#   libre     la red de 42 pesos sin restriccion. Es el techo de desempenio de
#             una politica flexible: puede hacer que el tamanio de cada escalon
#             dependa del estado, y que el Acuerdo dependa del SPI y de la
#             planta ya instalada a la vez. Cosas que la regla no puede.
#
#   admisible la misma red, con el Acuerdo enmascarado: solo puede activarse con
#             SPI12 < -1.04. Conserva la libertad de NO activarlo estando seco,
#             pierde la de activarlo estando humedo.
#
# POR QUE LA SEGUNDA. La red libre del experimento anterior redescubrio «el
# Acuerdo siempre encendido»: su salida no cruza 0.5 en ningun punto del rango
# de SPI, de modo que el instrumento deja de ser condicional. Eso gana objetivos
# pero no es lo que el decreto habilita, asi que como referencia es un techo
# INADMISIBLE. La version enmascarada es el techo admisible, y la distancia
# entre las dos mide exactamente lo que cuesta la condicionalidad.
#
# LAS MISMAS DOS FECHAS QUE LA REJILLA. `DPS_CAP_INICIAL = 0.01` inyecta la
# planta como un compromiso fechado tres anios antes de BASE_YEAR, igual que en
# `decreto_sequia.ReglaDecreto`: opera en 2027, primer incremento en servicio en
# 2032. Si las dos familias no compartieran ese calendario, la diferencia de
# objetivos mezclaria la forma de la politica con las fechas.
#
# COSTO. El NSGA de `dps_restringido.py` es SERIAL —no tiene evaluador
# paralelo—, asi que cada evaluacion paga los ~26 s de los 12 mundos completos:
# del orden de 8 a 11 h por corrida con nfe = 1000. Las cuatro corridas se
# lanzan como CUATRO PROCESOS INDEPENDIENTES de un nucleo cada uno, que es el
# paralelismo que esta disponible sin escribir codigo nuevo: el estado de
# diagnostico (`pipe._diag`, `por_escenario`) se acumula como efecto lateral en
# el proceso padre y no sobrevive a un pool de trabajadores.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE. Ver el pie del archivo.
# ============================================================================
param(
    # 1000 es el presupuesto de las corridas anteriores, y lo que las hace
    # comparables. En 42 dimensiones esta sub-muestreado y eso es parte de lo
    # que la comparacion contra la rejilla pone en evidencia.
    [int]$Evaluations = 1000,
    [int[]]$Seeds = @(42, 7),
    # Espera a que la rejilla termine antes de tomar los nucleos. Con -Ya
    # arranca de inmediato.
    [switch]$Ya
)

$ErrorActionPreference = 'Stop'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_planta_chica"
$dat = "$dps\runs_weap\planta_chica"

Set-Location $dps
New-Item -ItemType Directory -Force -Path "$out\logs", $dat | Out-Null

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_redes.txt" -Append | Out-Host
}

# ─── ENTORNO ───────────────────────────────────────────────────────────────
# IDENTICO al de la rejilla, con las dos variables nuevas del experimento. Si
# alguna difiere, las dos familias dejan de ser comparables y nada avisa.
$env:DPS_CIERRE           = '1'
$env:DPS_SOW_SOLO_CLIMA   = '1'
$env:DPS_ROBUSTEZ         = 'semidesv'
$env:DPS_BSAT             = '1'
$env:DPS_TORCH_THREADS    = '1'
$env:DPS_CAP_CONTINUA     = '1'
$env:DPS_CAPEX_FORMA      = 'afin'
$env:DPS_ESTADO_SEPARADO  = '0'
$env:DPS_CLIMATE_SET      = 'gcm_seq'
$env:DPS_SOW_POP_SET      = '0.005'
$env:DPS_ACUERDO_TARIFA   = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
$env:DPS_ACUERDO_CAP_LPS  = '25'
$env:DPS_ACUERDO_K        = '0'
$env:DPS_Q_PASO_MIN       = '0.010'
$env:DPS_FRAC_FIJO_AMP    = '0.31494'
$env:DPS_CAP_INICIAL      = '0.01'          # la planta chica, operando en 2027
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue
foreach ($f in @($py, $env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Log "ABORTA: falta $f"; exit 1 }
}

# ─── ESPERAR LA REJILLA ────────────────────────────────────────────────────
# Seis nucleos fisicos: si las dos colas corren a la vez se reparten los mismos
# nucleos y no se gana nada, solo se reordena. Se encadenan.
if (-not $Ya) {
    $esperados = @("$out\planta_chica_acuerdo_fija.npz",
                   "$out\planta_chica_acuerdo_movil.npz")
    $limite = (Get-Date).AddHours(9)
    while ($esperados | Where-Object { -not (Test-Path $_) }) {
        if ((Get-Date) -gt $limite) {
            Log "ABORTA: la rejilla no termino en 9 h; revisa serie_planta_chica.txt"
            exit 1
        }
        Start-Sleep -Seconds 120
    }
    Log "rejilla completa, tomo los nucleos"
}

# ─── LAS CUATRO CORRIDAS ───────────────────────────────────────────────────
# Dos variantes x dos semillas. Dos semillas y no una porque el frente de un
# NSGA depende de la inicializacion, y con 42 variables y 1000 evaluaciones esa
# dependencia no es despreciable: el frente que se reporta es la union.
$variantes = @(
    @{ nombre = 'libre';     tope = $null   },
    @{ nombre = 'admisible'; tope = '-1.04' }
)

$trabajos = @()
foreach ($v in $variantes) {
    foreach ($s in $Seeds) {
        $f = "$dat\red_$($v.nombre)_seed$s.dat"
        if (Test-Path $f) { Log "-> $(Split-Path $f -Leaf): ya existe, se salta"; continue }
        # El tope viaja en el entorno del hijo, no en el del padre: las dos
        # variantes corren a la vez y comparten este proceso.
        $envHijo = if ($null -eq $v.tope) { '' } else { $v.tope }
        $sb = {
            param($py, $dps, $f, $s, $nfe, $tope)
            Set-Location $dps
            if ($tope) { $env:DPS_ACUERDO_TOPE_SPI12 = $tope }
            else { Remove-Item Env:\DPS_ACUERDO_TOPE_SPI12 -ErrorAction SilentlyContinue }
            & $py weap_dps\dps_restringido.py `
                --levers act_acuerdo act_desalacion_completa `
                --evaluations $nfe --seed $s --lam 1.0 --periodo 26 `
                --out $f 2>&1 | Out-String
        }
        Log "-> $(Split-Path $f -Leaf)   (tope: $(if ($envHijo) { $envHijo } else { 'ninguno' }))"
        $trabajos += Start-Job -ScriptBlock $sb `
            -ArgumentList $py, $dps, $f, $s, $Evaluations, $envHijo
    }
}

if (-not $trabajos) { Log "nada que correr"; exit 0 }
Log "$($trabajos.Count) corridas en paralelo, un nucleo cada una"
$t0 = Get-Date
$trabajos | Wait-Job | Out-Null
foreach ($j in $trabajos) {
    Receive-Job $j | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' |
        Select-Object -Last 3 | Out-Host
    Remove-Job $j
}
Log "COMPLETO en $([math]::Round(((Get-Date) - $t0).TotalHours, 1)) h"

# ─── COMO SE ENCOLA ────────────────────────────────────────────────────────
# Desde una consola normal, NO desde la sesion de Claude. Se puede encolar junto
# con la rejilla: este script espera a que los dos .npz existan antes de tomar
# los nucleos.
#
#   schtasks /Create /TN PlantaChicaRedes /SC ONCE /ST 23:59 /F /TR `
#     "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\lanzar_planta_chica_redes.ps1"
