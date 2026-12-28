# SENSIBILIDADES sobre el CASO 2 con referencia FIJA.
#
# POR QUE EL CASO 2 FIJA Y NO OTRO. Es el caso donde el optimo de servicio es
# "construir en 2027 en todos los mundos": una meseta de 44 celdas con
# J2 = J51 = J52 = 0 exacto, que cuesta solo ~7% mas que no construir. Mientras
# eso se mantenga NINGUNA regla condicional le gana a construir ya, y el
# experimento no tiene nada que optimizar. Estas corridas prueban si esa meseta
# es robusta o si es un artefacto del CAPEX y de la demanda supuestos.
#
# ─── 1. SUPERFICIE AGRICOLA ─────────────────────────────────────────────────
# Todo lo corrido hasta aqui usa DPS_SOW_AREA=0.85, o sea el 85% de la
# superficie historica. Es un supuesto de contraccion del riego, no un dato.
# Con 1.0 la demanda agricola sube ~18% y el Acuerdo tiene mas que ceder, de
# modo que el valor del traspaso deberia subir y la obra volverse menos
# necesaria. Es el unico eje de demanda que queda: ya esta medido que la tasa de
# poblacion NO genera adaptacion, porque ni spi_12 ni el estado de la obra la
# observan y solo mueve `bsat_prom` en capacidad, no en fecha.
#
# ─── CAPEX: NO SE TOCA (decision del 27-11-2026) ────────────────────────────
# Quedan los 2000 USD/(m3/dia) para la planta de 0.1 m3/s y 1500 para la de 0.3,
# de Ghaffour, Missimer y Amy (2013) §6.2.
#
# El dato chileno alternativo —20 L/s por $2.200 millones, CNR 2021, o sea 1299,
# casi la mitad— no se corre porque abaratar la planta la construye ANTES y por
# lo tanto solo refuerza la meseta: no puede cambiar la conclusion.
#
# QUEDA PENDIENTE EL OTRO EXTREMO. El techo del paper para planta chica son 2500
# (+25%, con 1875 para la grande conservando la pendiente de escala). Ese SI
# podria romper la meseta, porque encarecer la obra es lo unico que le devuelve
# valor a no construirla. Si el analisis del valor de la condicionalidad da que
# la condicionalidad no vale nada, esa corrida es el siguiente paso obligado.
#
# Uso:  .\lanzar_sensibilidades.ps1
param(
    [int]$Workers = 5,
    [string]$Solo = '',
    [string]$OutDir = ''
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = if ($OutDir) { $OutDir } else { "$dps\results\experimento_decreto" }
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

# Entorno COMUN: identico al de obra_spi48_fija.npz, que es el punto de
# comparacion. Cualquier diferencia aqui invalidaria el contraste.
$env:DPS_CIERRE         = '1'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'
$env:DPS_TORCH_THREADS  = '1'
$env:DPS_CAP_CONTINUA   = '1'
$env:DPS_CAPEX_FORMA    = 'afin'
$env:DPS_ESTADO_SEPARADO = '0'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_POP_SET    = '0.005'

# ─── ACUERDO DECRETADO (30-11-2026) ───────────────────────────────────────
# 1000 al agricultor + 200 de transaccion = 1200 que factura J4, en vez de
# 1200 + 300 = 1500. El instrumento modelado ya no es el VOLUNTARIO: el
# traspaso lo decreta la autoridad, asi que la tarifa deja de tener que superar
# el costo de oportunidad del palto (~1040 segun el propio modelo). Hay que
# declararlo en el texto: es otro instrumento, no el mismo con otro numero.
# Con 1500 la curva de J3 tenia rango 0.43% y 4 cambios de signo, dentro de la
# fidelidad del emulador; con 1200 tiene rango 2.75% y es monotona.
$env:DPS_ACUERDO_TARIFA      = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
# Tope nominal y correccion de produccion apagada: se midio que liberar el tope
# no entrega ni un m3 (maximo real 24.6 L/s contra una convencion de 25).
$env:DPS_ACUERDO_CAP_LPS = '25'
$env:DPS_ACUERDO_K       = '0'
Remove-Item Env:\DPS_CAPEX_LEGADO -ErrorAction SilentlyContinue
Remove-Item Env:\DPS_BSAT_REF -ErrorAction SilentlyContinue

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_sensibilidades.txt" -Append | Out-Host
}

$corridas = @(
    @{ n = 'sens_area100';   area = '1.0';  chica = '2000'; grande = '1500' }
)

foreach ($c in $corridas) {
    if ($Solo -and ($c.n -notlike "*$Solo*")) { continue }
    $env:DPS_SOW_AREA         = $c.area
    $env:DPS_CAPEX_ESP_CHICA  = $c.chica
    $env:DPS_CAPEX_ESP_GRANDE = $c.grande
    $f = "$out\$($c.n).npz"
    Log "$($c.n): area=$($c.area)  capex=$($c.chica)/$($c.grande) USD/(m3/dia)"

    & $py weap_dps\decreto_sequia.py --modo historica --duraciones 26 `
        --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gSPI48" `
        --obs 'act_acuerdo=spi_12:historica' `
              'act_desalacion_completa=spi_48:historica' `
        --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host

    if (Test-Path $f) { Log "   OK $($c.n).npz" } else { Log "   FALLO $($c.n)" }
}
# Se devuelven los valores por omision para no contaminar una sesion posterior.
Remove-Item Env:\DPS_SOW_AREA, Env:\DPS_CAPEX_ESP_CHICA, Env:\DPS_CAPEX_ESP_GRANDE `
    -ErrorAction SilentlyContinue
Log "SENSIBILIDADES COMPLETAS"
