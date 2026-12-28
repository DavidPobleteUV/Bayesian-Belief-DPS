# FAMILIA 2, casos 2.3 y 2.4: Acuerdo + desaladora de tamanio FIJO del catalogo
# (0.3 m3/s), gatillada por el SGI y por la O logica.
#
#   2.3f   act_desalacion_completa <- sgi                 pozos en escala de SPI
#   2.4f   act_desalacion_completa <- min(spi_48, sgi)    lluvia O pozos
#
# La numeracion completa esta en el encabezado de lanzar_decreto_casos.ps1: el
# primer digito es que puede hacer la politica, el segundo que observa la obra.
# Junto con 2.1f/m y 2.2f/m de ese lanzador, la familia 2 queda en 6
# configuraciones, simetrica con la familia 3 (lanzar_regla_con_capacidad.ps1).
#
# ─── POR QUE EL SGI ─────────────────────────────────────────────────────────
# El `bsat` del caso 3 es un cociente fisico: espesor saturado sobre su media
# historica, en metros sobre metros. Un umbral de 0.9365 no significa nada en
# otra cuenca, y el experimento tiene que sostener una politica REPLICABLE. El
# SGI es el mismo acuifero llevado a unidades de SPI —percentil empirico de la
# profundidad media de la ventana, transformado al cuantil normal, Bloomfield y
# Marchant (2013)— de modo que un umbral de -1.04 es el percentil 15 en
# cualquier parte, igual que en el decreto.
#
# ─── LIMITACION MEDIDA, QUE HAY QUE DECLARAR ────────────────────────────────
# El SGI NO EXTRAPOLA. La transformacion es un `interp` contra la CDF empirica
# del registro observado, y `interp` SATURA fuera del rango: cuando la
# profundidad simulada pasa la mayor jamas medida, el indice se queda pegado en
# el piso de -4.753, que es Phi^-1(1e-6).
#
# Sobre este ensamble eso pasa el 19.1% de las revisiones. O sea que en casi una
# de cada cinco, el acuifero simulado esta mas abajo que cualquier cosa del
# registro y el SGI deja de discriminar. Consecuencias:
#
#   - Los cuantiles 1, 5, 10 y 15% del SGI son TODOS -4.753, de modo que la
#     grilla emparejada colapsa de 11 valores a 8. No es un problema de
#     resolucion: es que no hay umbral posible mas estricto que el piso.
#   - `bsat` SI extrapola, porque es una razon fisica y no un cuantil. Donde el
#     SGI se satura, `bsat` sigue bajando.
#
# Asi que la ventaja de transferibilidad del SGI se paga quedando ciego
# justamente en las sequias peores, que son las que deciden la obra. Esto
# contradice la premisa con que se propuso esta corrida y es, en si mismo, el
# resultado.
#
# Fuera de la zona saturada el SGI es una transformacion MONOTONA del `bsat`:
# Spearman +0.9886, Pearson +0.9260. Mismo ordenamiento, otra escala. El caso 5
# no es un indicador nuevo frente al caso 3; lo que aporta es la escala
# transferible, y lo que cuesta es el piso.
#
# ─── POR QUE EL COMBINADO ───────────────────────────────────────────────────
# El caso 2 (lluvia) gana en MOMENTO: un acumulado seco de 4 anios puede ocurrir
# el primer anio, mientras el acuifero tarda en bajar. El caso 3 (acuifero) gana
# en ROBUSTEZ a la reestandarizacion: +7.8% de J2 contra +16.4%. Un gatillo que
# dispare con CUALQUIERA de los dos deberia heredar las dos ventajas.
#
# Se implementa como O logica con UN umbral unico: `valor = min(spi_48, sgi)`.
# Eso solo es legitimo porque ambos estan en la misma escala estandarizada —por
# eso va con SGI y NO con `bsat`, que centrado en 1.0 nunca pondria el minimo y
# quedaria inoperante. La grilla es la del SPI48, compartida.
#
# CUANTO AGREGA LA O, medido sobre el ensamble sin acciones:
#   umbral -1.04   solo SPI48 36.6%   solo SGI 38.5%   combinado 45.8%  (+7.3)
#   umbral -0.63   solo SPI48 50.0%   solo SGI 48.0%   combinado 56.7%  (+6.7)
# El maximo aporte de la O esta en el centro de la grilla. En los extremos los
# dos indices coinciden y la O no agrega nada.
#
# Uso:  .\lanzar_sgi_combinado.ps1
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

# La ventana de 208 semanas en los DOS indicadores de acuifero, para igualar la
# del spi_48. Sin esto la comparacion mezclaria observable con ventana.
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'
# 8 valores, no 11: los cuantiles 1-15% del SGI son todos el piso de -4.753 y
# colapsan en uno. Se deja el piso en la grilla para que quede DOCUMENTADO que
# ahi el gatillo no dispara nunca, en vez de omitirlo y aparentar cobertura.
$gSGI   = '-4.753,-2.973,-1.288,-0.551,-0.285,-0.041,0.225,0.632'

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_sgi_combinado.txt" -Append | Out-Host
}

$casos = @(
    @{ n = 'obra_sgi';         g = $gSGI;   o = 'act_desalacion_completa=sgi:historica' },
    @{ n = 'obra_spi48_o_sgi'; g = $gSPI48; o = 'act_desalacion_completa=spi_48+sgi:historica' }
)

foreach ($c in $casos) {
    $f = "$out\$($c.n).npz"
    Log "$($c.n) -> $(Split-Path $f -Leaf)   obs: $($c.o)"
    & $py weap_dps\decreto_sequia.py --modo historica --duraciones 26 `
        --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$($c.g)" `
        --obs 'act_acuerdo=spi_12:historica' $c.o `
        --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    if (Test-Path $f) { Log "   OK $($c.n).npz" } else { Log "   FALLO $($c.n)" }
}
Log "CASOS 5 Y 6 COMPLETOS"
