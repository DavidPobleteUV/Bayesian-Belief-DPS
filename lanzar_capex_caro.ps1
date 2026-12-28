# CAPEX CARO: el techo de Ghaffour et al. (2013) para planta pequena.
#
# ─── LA PREGUNTA ────────────────────────────────────────────────────────────
# En los cinco casos corridos el optimo de servicio es una meseta donde la obra
# se construye en 2027 pase lo que pase, y la mejor regla condicional solo
# ahorra 2.6-3.2% contra eso, mientras que saber en que mundo se esta ahorraria
# 24.7-32.8%. Esos 24.7 puntos no los alcanza NINGUNA regla de umbral: ni
# cambiando el observable (SPI48, bsat, SGI) ni combinando dos con una O.
#
# Si la limitacion es la forma de la regla, encarecer la obra es lo UNICO que
# puede devolverle valor a no construirla: mientras construir ya cueste poco mas
# que no construir, no hay nada que optimizar. Esta corrida prueba si la meseta
# resiste el extremo caro del rango de la literatura.
#
# ─── LOS VALORES ────────────────────────────────────────────────────────────
# Vigente     2000 / 1500 USD por (m3/dia), para 0.1 y 0.3 m3/s.
# Esta corrida 2500 / 1875  (+25%), conservando el cociente 0.75 de economia de
#              escala para no mezclar nivel con pendiente.
#
# El 2500 es textual de Ghaffour, Missimer y Amy (2013) §6.2: «A smaller plant
# can reach US$2,500/m3/day capacity». Nuestras plantas son 8.640 y 25.920
# m3/dia, contra los 100.000+ del "large scale" del paper, asi que el techo de
# planta chica es el extremo defendible, no una exageracion. El propio paper da
# errores de estimacion de +-10 a 50%.
#
# NO se corre el extremo barato (1299, el dato chileno del CNR 2021): abaratar
# la planta la construye ANTES y solo refuerza la meseta, asi que no puede
# cambiar la conclusion.
#
# ─── DOS REGLAS, NO UNA ─────────────────────────────────────────────────────
# obra_spi48_fija   el referente de todo lo demas.
# obra_spi48_o_sgi  la MEJOR regla encontrada (mejora el servicio 10-29% a
#                   umbral fijo contra el SPI48 solo, con mejora de Pareto en
#                   el umbral -1.536). Si el CAPEX caro le da valor a la
#                   condicionalidad, es aqui donde tiene que aparecer primero.
#
# ─── COMO LEERLO ────────────────────────────────────────────────────────────
# J4 no es comparable en NIVEL con las corridas de CAPEX vigente: el CAPEX es
# justamente lo que se cambio. Lo que se compara es la FORMA: donde queda el
# optimo, si la meseta sigue siendo casi gratis, y sobre todo cuanto se mueve la
# brecha entre "mejor regla unica" y "vision perfecta" del analisis de
# condicionalidad, que es un cociente y si es comparable.
#
# Uso:  .\lanzar_capex_caro.ps1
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
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue

# LO UNICO QUE CAMBIA.
$env:DPS_CAPEX_ESP_CHICA  = '2500'
$env:DPS_CAPEX_ESP_GRANDE = '1875'

# El caso 6 necesita las dos referencias de 208 semanas; el caso 2 no las usa,
# pero dejarlas puestas no lo altera porque su observable es spi_48.
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_capex_caro.txt" -Append | Out-Host
}

$casos = @(
    @{ n = 'sens_capex2500_spi48';       o = 'act_desalacion_completa=spi_48:historica' },
    @{ n = 'sens_capex2500_spi48_o_sgi'; o = 'act_desalacion_completa=spi_48+sgi:historica' }
)

Log "CAPEX 2500/1875 USD/(m3/dia), +25% sobre lo vigente"
foreach ($c in $casos) {
    $f = "$out\$($c.n).npz"
    Log "$($c.n) -> $(Split-Path $f -Leaf)   obs: $($c.o)"
    & $py weap_dps\decreto_sequia.py --modo historica --duraciones 26 `
        --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gSPI48" `
        --obs 'act_acuerdo=spi_12:historica' $c.o `
        --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    if (Test-Path $f) { Log "   OK $($c.n).npz" } else { Log "   FALLO $($c.n)" }
}
Remove-Item Env:\DPS_CAPEX_ESP_CHICA, Env:\DPS_CAPEX_ESP_GRANDE `
    -ErrorAction SilentlyContinue
Log "CAPEX CARO COMPLETO"
