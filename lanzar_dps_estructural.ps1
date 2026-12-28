# DPS para los experimentos TIPO 2 y TIPO 3 de la minuta del 19/11.
#
# Aqui NO se enumera un umbral: se BUSCAN los parametros de la politica. La red
# lee el estado y decide las dos acciones acopladas —el Acuerdo, reversible, y la
# desaladora, irreversible—, y lo que cambia entre variantes es QUE OBSERVA.
#
#   control  spi_12                      solo clima corto. Es la linea de base
#                                        para ATRIBUIR: sin ella no se puede
#                                        decir si la ganancia viene del
#                                        observable nuevo o de la forma de la red.
#   tipo 2   spi_12 + spi_24             agrega clima de largo plazo.
#   tipo 3   spi_12 + bsat_prom          agrega el estado del acuifero (cociente
#                                        de espesor saturado, analogo Resuelvo 5).
#
# LA ASIMETRIA DE LA REFERENCIA SALE SOLA. Con --modo movil, `spi_12` lo calcula
# el DPS con la gamma reajustada en 2030/2040/2050, mientras `spi_24` viene del
# estado contra la gamma FIJA 1989-2020 y `bsat_prom` es fijo por construccion.
# Operativa movil, estructural fija: la tabla de la minuta, sin tocar codigo.
#
# COSTO MEDIDO: 24.5 s por evaluacion (12 escenarios x 66 decisiones). Mil
# evaluaciones son ~6.8 h por semilla. Las semillas de una variante corren en
# PARALELO y las variantes en SERIE: quince procesos a la vez se pelearian los
# doce nucleos.
#
# Uso:   .\lanzar_dps_estructural.ps1
#        .\lanzar_dps_estructural.ps1 -Evaluations 600 -Seeds 3    # mas corto
param(
    [int]$Evaluations = 1000,
    [int]$Seeds = 5,
    [int]$Population = 50,
    # Las semillas de una variante ya corren en paralelo, de modo que el tiempo
    # de pared lo fijan las VARIANTES en serie: tres por seis horas y media son
    # veinte. Con -Paralelo y 3 semillas son nueve procesos en doce nucleos y las
    # tres variantes caben a la vez: una sola tanda de ~7 h.
    [switch]$Paralelo
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\estructural"
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

# Identicas a las del tipo 1: el ensamble es el denominador de todos los
# objetivos y si cambia, nada de lo corrido antes es comparable.
$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'
$env:DPS_TORCH_THREADS  = '1'     # cada proceso con un hilo: los paraleliza el SO

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_dps.txt" -Append | Out-Host
}

$levers = @('act_acuerdo', 'act_desalacion_completa')
$variantes = @(
    @{ n = 'control_spi12'; est = @('spi_12', 'built_desalacion_completa') },
    @{ n = 'tipo2_spi24';   est = @('spi_12', 'spi_24', 'built_desalacion_completa') },
    @{ n = 'tipo3_pozos';   est = @('spi_12', 'bsat_prom', 'built_desalacion_completa') }
)

$horas = [math]::Round($Evaluations * 24.5 / 3600, 1)
Log "$($variantes.Count) variantes x $Seeds semillas x $Evaluations evaluaciones"
Log "estimado: ~$horas h por variante, ~$([math]::Round($horas * $variantes.Count,1)) h en total"

function Lanzar($v) {
    $p = @()
    foreach ($sd in 0..($Seeds - 1) | ForEach-Object { 42 + $_ }) {
        $p += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
            -ArgumentList (@('weap_dps\dps_restringido.py', '--levers') + $levers +
                @('--estado') + $v.est + @(
                '--modo', 'movil', '--lam', '1.4', '--periodo', '26',
                '--evaluations', "$Evaluations", '--population', "$Population",
                '--seed', "$sd", '--checkpoint_every', '100',
                '--output', "$out\$($v.n)_seed$sd.dat")) `
            -RedirectStandardOutput "$out\$($v.n)_seed$sd.out" `
            -RedirectStandardError  "$out\$($v.n)_seed$sd.log"
        Start-Sleep -Seconds 5
    }
    return $p
}

if ($Paralelo) {
    $n = $Seeds * $variantes.Count
    Log "PARALELO: $n procesos a la vez (una tanda de ~$horas h)"
    if ($n -gt 12) {
        Log "AVISO: $n procesos en 12 nucleos se pelearan y cada uno ira mas " +
            "lento. Baja -Seeds a 3 o 4."
    }
    $todos = @()
    foreach ($v in $variantes) {
        Log "lanzando $($v.n): estado = $($v.est -join ', ')"
        $todos += Lanzar $v
    }
    $todos | Wait-Process
} else {
    foreach ($v in $variantes) {
        Log "variante $($v.n): estado = $($v.est -join ', ')"
        (Lanzar $v) | Wait-Process
        $h = (Get-ChildItem "$out\$($v.n)_seed*.dat" -ErrorAction SilentlyContinue).Count
        Log "terminada $($v.n): $h de $Seeds semillas con frente"
    }
}
foreach ($v in $variantes) {
    $h = (Get-ChildItem "$out\$($v.n)_seed*.dat" -ErrorAction SilentlyContinue).Count
    Log "$($v.n): $h de $Seeds semillas con frente"
}
Log "SERIE DPS ESTRUCTURAL COMPLETA"
