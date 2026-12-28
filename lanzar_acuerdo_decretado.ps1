# ACUERDO DECRETADO: tarifa de 1000 + 200 en vez de 1200 + 300.
#
# ─── QUE CAMBIA Y POR QUE ───────────────────────────────────────────────────
# Los 1200 CLP/m3 al agricultor suponen ADHESION VOLUNTARIA, y por eso tienen
# que superar el costo de oportunidad del palto, que el propio modelo estima en
# ~1040. A 1000 el predio pierde y no adheriria.
#
# El supuesto institucional cambia: el traspaso lo DECRETA la autoridad, igual
# que el decreto de escasez hace con otras medidas. Entonces la tarifa deja de
# competir con el cultivo y pasa a ser una compensacion fijada, que puede quedar
# por debajo del costo de oportunidad. Hay que declarar en el texto CUAL de los
# dos instrumentos se modela: no es el mismo numero con otro valor, es otro
# instrumento.
#
#   voluntario  1200 al predio + 300 de transaccion = 1500 que factura J4
#   decretado   1000 al predio + 200 de transaccion = 1200 que factura J4
#
# ─── QUE SE ESPERA ──────────────────────────────────────────────────────────
# J4 BAJA: el Acuerdo se abarata 20% por m3, y es la segunda fuente del sistema
#   con 20 Mm3 en el horizonte.
# J3 BAJA: el credito del pago cae 17%, de modo que la perdida de produccion
#   deja de estar casi compensada. Esto deberia ARREGLAR un problema medido: con
#   1200, J3 se mueve 0.55% en todo el eje de umbrales, menos que la fidelidad
#   del emulador (+-0.5%), y su curva no es interpretable. Con 1000 el termino
#   de produccion deberia dominar y la curva volverse legible.
# J7 NO SE MUEVE: no depende de precios, solo de la produccion fisica.
# J2 NO SE MUEVE: el reparto fisico no cambia, solo lo que cuesta.
#
# Esa ultima prediccion es la verificacion del experimento: si J2 o J7 se mueven,
# hay algo mal, porque cambiar una tarifa no puede mover volumenes bajo el cierre
# determinista, donde el orden de despacho esta escrito a mano y no se deriva de
# los precios.
#
# ─── QUE NO SE CORRE AQUI ───────────────────────────────────────────────────
# El tope por enlace queda en 25 L/s. Liberarlo esta implementado
# (DPS_ACUERDO_CAP_LPS) pero NO se puede evaluar todavia: la produccion agricola
# que alimenta J3 y J7 la predice el emulador y no la reescribe el cierre, de
# modo que el agua extra entraria sin perdida de produccion ni de empleo. Ver
# leame.txt.
#
# Uso:  .\lanzar_acuerdo_decretado.ps1
param([int]$Workers = 5, [string]$OutDir = '')
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = if ($OutDir) { $OutDir } else { "$dps\results\experimento_decreto" }
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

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
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA, Env:\DPS_ACUERDO_CAP_LPS `
    -ErrorAction SilentlyContinue

# LO UNICO QUE CAMBIA.
$env:DPS_ACUERDO_TARIFA       = '1000'
$env:DPS_ACUERDO_TRANSACCION  = '200'

$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_acuerdo_decretado.txt" -Append |
        Out-Host
}

Log "ACUERDO DECRETADO: 1000 + 200 = 1200 CLP/m3 (vigente 1200 + 300 = 1500)"
$f = "$out\obra_spi48_fija_decretado.npz"
Log "-> $(Split-Path $f -Leaf)"
& $py weap_dps\decreto_sequia.py --modo historica --duraciones 26 `
    --workers $Workers `
    --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gSPI48" `
    --obs 'act_acuerdo=spi_12:historica' 'act_desalacion_completa=spi_48:historica' `
    --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
if (Test-Path $f) { Log "   OK" } else { Log "   FALLO" }
Remove-Item Env:\DPS_ACUERDO_TARIFA, Env:\DPS_ACUERDO_TRANSACCION `
    -ErrorAction SilentlyContinue
Log "COMPLETO"
