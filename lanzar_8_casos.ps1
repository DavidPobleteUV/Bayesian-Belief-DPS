# LOS 8 CASOS DEL DECRETO, factorial 2^3, con el Acuerdo DECRETADO.
#
# ─── LOS OCHO SALEN DE DOS CORRIDAS, NO DE OCHO ────────────────────────────
# Cada caso es una LECTURA de una superficie (umbral x D), una por referencia
# del SPI. Por eso las comparaciones entre casos son exactas por construccion y
# no entre corridas distintas, que es lo que haria una corrida por caso.
#
#     caso 1  historica  -1.04  26      caso 5  historica  -1.04  libre
#     caso 2  movil      -1.04  26      caso 6  movil      -1.04  libre
#     caso 3  historica  libre  26      caso 7  historica  libre  libre
#     caso 4  movil      libre  26      caso 8  movil      libre  libre
#
#   «-1.04 / 26»  una CELDA de la superficie
#   «libre»       el mejor valor de ese eje: una fila, una columna o el optimo
#                 de la superficie entera
#
# Las grillas incluyen -1.04 y 26 EXACTOS, de modo que los casos del decreto son
# celdas identificadas y no interpoladas.
#
# ─── DOS CAMBIOS RESPECTO DE LAS SUPERFICIES ANTERIORES ────────────────────
#
# 1. EL EJE D SE BARRE DE VERDAD. Las superficies anteriores tenian 52 umbrales
#    x UN SOLO D de 26 semanas, asi que los casos 5 a 8 —los que dejan la
#    vigencia libre— no existian: no habia con que compararlos. D es a la vez la
#    vigencia y el periodo de revision, y entra como `periodo_decision`, de modo
#    que el numero de decisiones es `semanas // D` y el costo escala como 1/D.
#
#      13  revision trimestral, el doble de seguido que el decreto
#      26  EL DECRETO
#      52  revision anual
#      78
#     104  revision bienal
#
# 2. EL RANGO DE UMBRALES SE EXTIENDE HASTA 1.5. La grilla anterior cortaba en
#    0.0 y el optimo de todos los objetivos de servicio quedaba en el BORDE
#    SUPERIOR, o sea que la superficie seguia mejorando donde se corto y el
#    «mejor umbral posible» de los casos 3, 4, 7 y 8 era un artefacto del corte.
#    Con -2.5 a 1.5 el optimo queda interior. Son 81 umbrales en vez de 52.
#
# ─── Y LA TARIFA DECRETADA ─────────────────────────────────────────────────
# 1000 al agricultor + 200 de transaccion = 1200 que factura J4, en vez de
# 1200 + 300 = 1500. El instrumento que se modela YA NO ES EL VOLUNTARIO: el
# traspaso lo decreta la autoridad, asi que la tarifa deja de tener que superar
# el costo de oportunidad del palto (~1040 segun el propio modelo) y pasa a ser
# una compensacion fijada. Hay que declararlo en el texto: no es el mismo numero
# con otro valor, es otro instrumento.
#
# Medido en la rejilla de obra: con 1500 la curva de J3 tenia rango 0.43% y 4
# cambios de signo, dentro de la fidelidad del emulador; con 1200 tiene rango
# 2.75% y es monotona. Recien con la tarifa decretada J3 es interpretable.
#
# El tope por enlace se deja en 25 L/s y la correccion de produccion APAGADA, que
# es lo que corresponde: se midio que liberar el tope no entrega ni un m3 —sin
# tope el caudal maximo que alcanza cualquier enlace es 24.6 L/s contra una
# convencion de 25— porque lo que decide el resultado es el cupo del acuifero de
# Q09, no la convencion.
#
# ─── COSTO ─────────────────────────────────────────────────────────────────
# 81 umbrales x 5 duraciones = 405 celdas por referencia. El costo de una celda
# escala como 26/D, asi que las cinco duraciones suman 4.08 veces lo que costaria
# solo D=26: ~1.6 h por referencia, ~3.2 h las dos, con 5 workers.
# Con -SinD13 se cae a 2.08 veces, o sea ~1.6 h en total, a costa de perder la
# revision mas frecuente que el decreto.
#
# Uso:  .\lanzar_8_casos.ps1                  # las dos superficies, ~3.2 h
#       .\lanzar_8_casos.ps1 -SinD13          # ~1.6 h
#       .\lanzar_8_casos.ps1 -Modo historica  # solo una referencia
param(
    [int]$Workers = 5,
    [switch]$SinD13,
    [ValidateSet('ambas', 'historica', 'movil')][string]$Modo = 'ambas',
    [string]$OutDir = ''
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = if ($OutDir) { $OutDir } else { "$dps\results\experimento_decreto" }
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

$env:DPS_CIERRE          = '1'
$env:DPS_SOW_SOLO_CLIMA  = '1'
$env:DPS_ROBUSTEZ        = 'semidesv'
$env:DPS_BSAT            = '1'
$env:DPS_TORCH_THREADS   = '1'
$env:DPS_CAP_CONTINUA    = '1'
$env:DPS_CAPEX_FORMA     = 'afin'
$env:DPS_ESTADO_SEPARADO = '0'
$env:DPS_CLIMATE_SET     = 'gcm_seq'
$env:DPS_SOW_POP_SET     = '0.005'

# LA TARIFA DECRETADA.
$env:DPS_ACUERDO_TARIFA      = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'

# Explicitos para que el log no dependa de lo que quedo en la sesion: tope
# nominal, correccion apagada, sin CAPEX legado ni sensibilidad de area.
$env:DPS_ACUERDO_CAP_LPS = '25'
$env:DPS_ACUERDO_K       = '0'
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA, Env:\DPS_BSAT_REF `
    -ErrorAction SilentlyContinue

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_8_casos.txt" -Append | Out-Host
}

# 81 umbrales, -2.5 a 1.5 cada 0.05, con -1.04 EXACTO. Se construye en vez de
# escribirse a mano para que el paso sea verificable y -1.04 caiga exacto y no
# en -1.0500000000000003 por acumulacion de punto flotante.
$umbrales = @(0..80 | ForEach-Object { [math]::Round(-2.5 + $_ * 0.05, 2) })
if ($umbrales -notcontains -1.04) { $umbrales += -1.04 }
$umbrales = $umbrales | Sort-Object -Unique

$duraciones = if ($SinD13) { @(26, 52, 78, 104) } else { @(13, 26, 52, 78, 104) }
if ($duraciones -notcontains 26) { Log "ABORTA: D=26 es el decreto y debe estar"; exit 1 }

$refs = switch ($Modo) {
    'historica' { @(@{ n = 'historica'; m = 'historica' }) }
    'movil'     { @(@{ n = 'movil';     m = 'movil' }) }
    default     { @(@{ n = 'historica'; m = 'historica' },
                    @{ n = 'movil';     m = 'movil' }) }
}

$factor = ($duraciones | ForEach-Object { 26.0 / $_ } | Measure-Object -Sum).Sum
Log "================================================================"
Log "LOS 8 CASOS, factorial 2^3, Acuerdo DECRETADO (1000 + 200 = 1200)"
Log "umbrales   : $($umbrales.Count) de $($umbrales[0]) a $($umbrales[-1]), con -1.04 exacto"
Log "duraciones : $($duraciones -join ', ') semanas (D=26 es el decreto)"
Log "celdas     : $($umbrales.Count * $duraciones.Count) por referencia"
Log "costo      : $([math]::Round($factor,2))x lo que costaria solo D=26"
Log "referencias: $(($refs | ForEach-Object { $_.n }) -join ', ')"
Log "================================================================"

$ok = 0
foreach ($r in $refs) {
    $f = "$out\superficie_spi12_$($r.n).npz"
    if (Test-Path $f) {
        Log "OJO: $(Split-Path $f -Leaf) ya existe y se va a SOBREESCRIBIR."
        Log "     Si es el de la tarifa voluntaria, corre primero:"
        Log "     .\archivar_tarifa_voluntaria.ps1 -Ejecutar"
    }
    Log "lanzando referencia $($r.n)  ->  $(Split-Path $f -Leaf)"
    & $py weap_dps\decreto_sequia.py --modo $r.m `
        --umbrales @($umbrales) --duraciones @($duraciones) `
        --workers $Workers --out $f 2>&1 |
        Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    if (Test-Path $f) { Log "   OK $(Split-Path $f -Leaf)"; $ok++ }
    else { Log "   FALLO: no se escribio $f" }
}

Remove-Item Env:\DPS_ACUERDO_TARIFA, Env:\DPS_ACUERDO_TRANSACCION `
    -ErrorAction SilentlyContinue
Log "COMPLETO: $ok de $($refs.Count) superficies"
if ($ok -eq $refs.Count -and $Modo -eq 'ambas') {
    Log "Ahora los 8 casos se leen de las dos superficies con:"
    Log "  python weap_dps\figura_experimento_decreto.py"
}
