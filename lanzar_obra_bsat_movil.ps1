# CASO 3 con el bsat RE-ESTANDARIZADO de verdad.
#
# POR QUE ESTA CORRIDA EXISTE. Hasta ahora `decreto_sequia.py` devolvia
# `state["bsat_prom"]` sin consultar `modo`, de modo que en el caso 3 el gatillo
# de la obra era IDENTICO bajo referencia fija y movil —los disparos coincidian
# celda por celda, 23/149/257/334/437/585/691/767/792— y toda la diferencia
# entraba por el Acuerdo. Eso hacia al indicador de stock inmune a la deriva de
# referencia POR CONSTRUCCION DEL CODIGO, no por la naturaleza del observable, y
# por lo tanto no servia como evidencia de nada.
#
# QUE SE AGREGO. `ReglaDecreto` divide ahora el cociente por su propia media de
# los ultimos VENTANA_ANIOS, reajustada en CORTES (2030/2040/2050), que es el
# analogo exacto de lo que la gamma movil le hace al SPI. El denominador es
# CAUSAL —registro observado hasta BASE_YEAR mas la trayectoria ya recorrida en
# ese rollout— y se pondera POR ANIOS, no por numero de muestras: el registro es
# semanal y la trayectoria solo se observa cada 26 semanas, asi que un promedio
# plano le daria al tramo historico 26 veces mas peso por anio aportado y la
# referencia apenas se moveria.
#
# LO QUE YA SE MIDIO EN UNA CELDA (umbral de obra 0.9365, el cuantil 15%):
#   denominadores     2030 0.9953   2040 0.9821   2050 0.9685
#   disparos de obra  282 -> 276 (-2.1%)
#   J52               0.0988 -> 0.1013 (+2.5%)
# El efecto es chico ahi porque la obra es IRREVERSIBLE: se construye en el
# primer cruce, y con umbral laxo ese cruce ocurre 2028-2046, cuando la
# referencia todavia no ha derivado. Donde deberia verse es en los umbrales
# ESTRICTOS, cuyo primer cruce cae en 2048: ahi el denominador ya vale 0.969, y
# sobre un indicador cuyo rango dinamico total es 18% eso no es menor.
#
# Comparar contra:
#   obra_bsat_fija.npz             referencia fija en los dos levers
#   control_bsat_solo_acuerdo_movil.npz   Acuerdo movil, obra fija (la corrida vieja,
#                                   que aisla el aporte del Acuerdo solo)
#
# Uso:  .\lanzar_obra_bsat_movil.ps1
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

# Ventana de 208 semanas, para igualar la de spi_48. La MISMA referencia que usa
# el emulador para normalizar `bsat_prom`, y de la que esta corrida reconstruye
# el registro historico semanal.
$env:DPS_BSAT_REF = "$dps\data_weap\reference\bsat_ratio_w208.json"
if (-not (Test-Path $env:DPS_BSAT_REF)) {
    Write-Host "ABORTA: falta $($env:DPS_BSAT_REF)"
    Write-Host "  python weap_dps\build_bsat_reference.py --ventana 208 --out <ese archivo>"
    exit 1
}

# Las MISMAS grillas emparejadas por intensidad del resto de los casos 2 y 3.
$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gBSAT  = '0.8636,0.8974,0.9224,0.9365,0.9592,0.972,0.9878,0.997,1.0049,1.0124,1.0182'

$f = "$out\obra_bsat_movil.npz"
"$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  caso 3 con bsat MOVIL real -> $(Split-Path $f -Leaf)" |
    Tee-Object -FilePath "$out\logs\serie_decreto_casos.txt" -Append | Out-Host

& $py weap_dps\decreto_sequia.py --modo movil --duraciones 26 `
    --workers $Workers `
    --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gBSAT" `
    --obs 'act_acuerdo=spi_12:movil' 'act_desalacion_completa=bsat:movil' `
    --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host

if (Test-Path $f) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  OK $(Split-Path $f -Leaf)" |
        Tee-Object -FilePath "$out\logs\serie_decreto_casos.txt" -Append | Out-Host
} else {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  FALLO: no se escribio $f" |
        Tee-Object -FilePath "$out\logs\serie_decreto_casos.txt" -Append | Out-Host
}
