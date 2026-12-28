# Experimentos TIPO 2 y TIPO 3 de la minuta del 19/11: la decision operativa
# (el Acuerdo, reversible) acoplada a la decision estructural (la desaladora,
# irreversible), cada una con SU PROPIO observable y SU PROPIA referencia.
#
#   tipo 2   Acuerdo = SPI12 con referencia MOVIL  (se reajusta cada 10 anios)
#            Desaladora = SPI24 con referencia FIJA
#            Solo clima: no mira el sistema.
#
#   tipo 3   Acuerdo = SPI12 con referencia MOVIL
#            Desaladora = cociente de espesor saturado de los pozos, FIJO
#            Analogo del Resuelvo 5 de la Resolucion DGA 1331/2022.
#
# POR QUE LA REFERENCIA ES ASIMETRICA. Una medida operativa puede
# re-estandarizarse contra el clima reciente porque se revisa cada semestre. Una
# decision irreversible no: bajo un clima que se seca, re-estandarizar convierte
# la sequia en la nueva normalidad y posterga indefinidamente la construccion.
#
# LA GRILLA DEL GATILLO DE POZOS VA EN 0.50-1.05 Y NO EN TORNO A 0.60. El
# Resuelvo 5 relaja el umbral cuando el embalse baja del 60% de su promedio; en
# el acuifero ese numero es inalcanzable, porque bajo la zona de fluctuacion hay
# decenas de metros que nunca drenan. Medido: el minimo historico del cociente es
# 0.91 y el simulado mas seco llega a 0.53. El DISPOSITIVO adimensional se
# traslada; el NUMERO no. El umbral es parametro libre y esto solo fija donde
# buscarlo: fuera de ese rango seria un parametro muerto (nunca dispara, o
# dispara siempre).
#
# Uso:   .\lanzar_estructural.ps1
#        .\lanzar_estructural.ps1 -Workers 8 -Paso 0.1      # mas grueso, mas rapido
param(
    [int]$Workers = 5,
    [double]$Paso = 0.05
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results"
Set-Location $dps

# El ensamble es el denominador de todos los objetivos: estas cuatro variables
# tienen que ser IDENTICAS a las del tipo 1, o los resultados no son comparables.
$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'      # 8 GCM + 4 sequias sinteticas severas
$env:DPS_SOW_SOLO_CLIMA = '1'            # un escenario por clima
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'            # cociente de espesor saturado en el estado

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_estructural.txt" -Append | Out-Host
}

function Rejilla([double]$lo, [double]$hi, [double]$paso, [double[]]$fijos) {
    $v = @()
    for ($x = $lo; $x -le $hi + 1e-9; $x += $paso) { $v += [math]::Round($x, 4) }
    foreach ($f in $fijos) { if ($v -notcontains $f) { $v += $f } }
    ($v | Sort-Object -Unique) -join ','
}

# -1.04 EXACTO en la grilla del Acuerdo: es el umbral del decreto vigente y tiene
# que ser una celda identificada, no un valor interpolado entre dos vecinas.
$gAcuerdo = Rejilla -2.0  0.0  $Paso  @(-1.04)
$gSpi24   = Rejilla -2.0  0.0  $Paso  @(-1.04)
$gBsat    = Rejilla  0.50 1.05 ($Paso / 4) @()

Log "referencia del cociente de espesor saturado"
& $py weap_dps\build_bsat_reference.py
if ($LASTEXITCODE -ne 0) { Log "FALLO la referencia; se aborta"; exit 1 }

$exp = @(
    @{ n = 'tipo2_spi24'
       obs = @('act_acuerdo=spi_12:movil', 'act_desalacion_completa=spi_24:historica')
       rej = @("act_acuerdo=$gAcuerdo", "act_desalacion_completa=$gSpi24") },
    @{ n = 'tipo3_pozos'
       obs = @('act_acuerdo=spi_12:movil', 'act_desalacion_completa=bsat:historica')
       rej = @("act_acuerdo=$gAcuerdo", "act_desalacion_completa=$gBsat") }
)

foreach ($e in $exp) {
    $celdas = ($e.rej[0].Split('=')[1].Split(',').Count) *
              ($e.rej[1].Split('=')[1].Split(',').Count)
    Log "$($e.n): $celdas celdas, $Workers trabajadores (~$([math]::Round($celdas * 28 / $Workers / 60)) min)"
    & $py weap_dps\decreto_sequia.py --modo historica --lam 1.4 `
        --duraciones 26 --workers $Workers `
        --obs $e.obs --rejilla $e.rej `
        --out "results\$($e.n).npz"
    if ($LASTEXITCODE -ne 0) { Log "FALLO $($e.n)" } else { Log "lista $($e.n)" }
}
Log "SERIE ESTRUCTURAL COMPLETA"
