# FAMILIA 2, casos 2.1 y 2.2: Acuerdo + desaladora de tamanio FIJO del catalogo
# (0.3 m3/s), con DOS gatillos de observables distintos. Mas la verificacion de
# que la familia 0 es la familia 1 con el umbral nunca activo.
#
# ─── LA NUMERACION ─────────────────────────────────────────────────────────
# El primer digito es QUE PUEDE HACER la politica; el segundo, QUE OBSERVA la
# obra. El segundo significa lo mismo en todas las familias, que es lo que
# permite comparar en columna.
#
#   familias        0 nada | 1 Acuerdo solo | 2 + desaladora de tamanio fijo
#                   3 + desaladora dimensionable | 4 + desaladora que crece
#                   5 DPS, sin restriccion de forma
#   segundo digito  .1 spi_48 (lluvia) | .2 bsat (pozos) | .3 sgi (pozos en
#                   escala de SPI) | .4 min(spi_48, sgi) (lluvia O pozos)
#   sufijo          f referencia fija | m referencia movil
#
# Este lanzador produce:
#
#   2.1f / 2.1m   act_acuerdo <- spi_12   act_desalacion_completa <- spi_48
#   2.2f / 2.2m   act_acuerdo <- spi_12   act_desalacion_completa <- bsat
#
# El observable del Acuerdo es SIEMPRE spi_12; el sufijo f/m no cambia que mira
# sino contra que se estandariza, y eso se aplica a las dos acciones. Son 4
# corridas.
#
# LA ESTRUCTURA. Cada lever tiene su propio observable y su propia grilla de
# umbrales; la superficie es el producto cartesiano de las dos grillas.
#
# POR QUE spi_48 Y NO spi_24. La desaladora es irreversible, con 3 anios de
# desfase y 33 de horizonte: debe responder a un REGIMEN seco, no a un episodio.
# La objecion obvia —208 semanas dejan ~7.5 acumulaciones independientes en la
# ventana movil de 30 anios, muy pocas para reestimar una gamma— se midio y NO
# se sostiene: el umbral reajustado se mueve 19.3% en promedio entre reajustes
# con spi_48, contra 21.9% con spi_24 y 25.4% con spi_12. El suavizado de la
# ventana larga domina sobre la perdida de muestra efectiva.
#
# LAS GRILLAS, Y POR QUE NO SON LA MISMA.
#
#   spi_12 / spi_48   -2.5 a 0.0. Incluyen -1.04 EXACTO, que es la
#                     operacionalizacion del decreto chileno, para que esa celda
#                     quede identificada y no interpolada.
#
#                     OJO: la gamma de spi_48 tiene forma 15.97 contra 3.60 la de
#                     spi_12, o sea que la acumulacion de 4 anios varia
#                     relativamente la mitad (CV 0.25 vs 0.53). El indice largo
#                     cruza -1.04 MUCHO menos seguido, asi que el umbral util
#                     para la desaladora probablemente no sea el del decreto.
#                     Por eso se barre todo el rango.
#
#   bsat              0.55 a 1.05. NO es un SPI: es el cociente de espesor
#                     saturado contra su media historica, asi que 1.0 es el
#                     acuifero en su promedio y 0.0 seria desaguado. En el Caso 0
#                     el rango observado fue 0.63 a 1.01, de modo que una grilla
#                     en escala de SPI (negativa) no dispararia NUNCA.
#
# LA VENTANA DE bsat VA EN 208 SEMANAS, NO EN 104. Por omision `bsat_prom` es una
# media movil de 2 anios, la mitad de las 4 de spi_48: comparar los casos 2 y 3
# asi mezclaria el efecto del OBSERVABLE (lluvia contra acuifero) con el de la
# VENTANA. No basta con cambiar W, porque el `denom` de cada pozo es el promedio
# historico de esa misma media movil y con el denom viejo el cociente queda
# descentrado; por eso se usa una referencia entera reconstruida con
# `build_bsat_reference.py --ventana 208`, via DPS_BSAT_REF.
#
# Consecuencia que conviene anticipar: con 208 semanas el pozo bsat_2 queda casi
# plano (rango historico 0.999-1.002 contra 0.873-1.155 con 104), porque el 85%
# de su serie es relleno. Como `bsat_prom` promedia los tres pozos, ese aporta
# casi una constante y la senal la ponen bsat_1 y bsat_3.
#
# LA VERIFICACION DEL CASO 0. Con el umbral en -5 el gatillo no se activa jamas,
# asi que la regla degenera en "no hacer nada" y debe reproducir el Caso 0
# EXACTAMENTE. Son dos caminos de codigo distintos —`caso_cero.py` evalua una
# politica nula via `objetivos_robustos`, y esto evalua `ReglaDecreto`— de modo
# que si coinciden mundo por mundo, ambos estan bien conectados. Una celda, ~90 s.
#
# ─── NO RECALCULA LO QUE YA ESTA ───────────────────────────────────────────
# Por omision se SALTA toda corrida cuyo .npz ya exista, porque una celda cuesta
# ~12 s y una corrida de 121 celdas ~25 min a 2 workers: rehacer por inercia lo
# que ya esta calculado es media hora regalada por archivo.
#
# El caso concreto que motivo la guarda: `obra_spi48_fija.npz` YA existe, copiado
# de `obra_spi48_fija_decretado.npz` (30-11-2026, 00:06). Se verifico que es
# equivalente y no solo parecido: mismo --obs
# (act_acuerdo=spi_12:historica, act_desalacion_completa=spi_48:historica),
# mismo --modo historica, mismas --duraciones 26, mismas dos grillas y los mismos
# diez env. Las dos diferencias del entorno no tocan el resultado: CAP_LPS y K
# quedan implicitos contra explicitos con los mismos valores por omision (25 y 0),
# y las referencias de 208 semanas son inertes cuando el observable es spi_48.
#
# Con -Rehacer se recalcula todo, que es lo que corresponde si cambia la tarifa,
# el CAPEX o la grilla: ahi los .npz viejos ya no son comparables y hay que
# apartarlos con .\archivar_tarifa_voluntaria.ps1 -Ejecutar.
#
# Uso:  .\lanzar_decreto_casos.ps1                 # los que falten + verificacion
#       .\lanzar_decreto_casos.ps1 -Rehacer        # los 4, recalculando
#       .\lanzar_decreto_casos.ps1 -SoloVerificar  # solo la verificacion
param(
    [int]$Workers = 5,
    [switch]$SoloVerificar,
    [switch]$SinVerificar,
    [switch]$Rehacer,
    [string]$OutDir = ''
)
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
# DPS_SOW_AREA tiene que quedar BORRADA, no heredada: su valor por omision es
# 0.85 (`config_weap.py:817`) y es el que usan las demas familias. Si quedara
# puesta en el entorno, estas configuraciones correrian en otro mundo sin avisar
# y dejarian de ser comparables con el resto del experimento.
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_decreto_casos.txt" -Append | Out-Host
}

# Grillas: 11 valores cada una, o sea 11 x 11 = 121 celdas por corrida y 484 en
# total. A los 86 s/celda medidos en el caso 1, repartidos en 5 workers, son
# ~35 min por corrida y ~2.3 h las cuatro. Subir la resolucion cuesta
# CUADRATICAMENTE: con 21 valores por lever serian 441 celdas por corrida y
# 8.4 h en total.
# GRILLAS EMPAREJADAS POR INTENSIDAD, no por valor del indice. Cada umbral esta
# puesto en un CUANTIL de la distribucion simulada de SU propio indice —1, 5, 10,
# 15, 25, 35, 50, 65, 80, 90 y 97%— de modo que los tres levers barren el mismo
# rango de "con que frecuencia se actua". Mas -1.04 exacto en las de SPI, que es
# el decreto.
#
# POR QUE NO UNA GRILLA EN VALORES DEL INDICE. Medido sobre el ensamble, la
# version anterior (-2.5 a 0.0 para los SPI, 0.55 a 1.05 para bsat) cubria:
#
#     spi_48   de 12.6% a 70.2% de disparos   <- truncada en los DOS extremos
#     bsat     de  0.0% a 100.0%              <- 7 de 11 puntos disparaban 0%
#
# o sea que al caso 3 se le dejaba explorar todo el rango y al caso 2 solo el
# centro, y la comparacion entre ambos habria mezclado el OBSERVABLE con cuanto
# territorio tuvo cada uno. Ademas en el Caso 1 el optimo de todos los objetivos
# de servicio quedo en el borde superior de la grilla, o sea que la superficie
# seguia mejorando donde se corto.
#
# Los cuantiles salen de scratchpad/cobertura_grillas.py sobre el ensamble
# gcm_seq x 0.5% sin acciones. Si cambia el ensamble HAY QUE RECALCULARLOS: son
# propios de esa distribucion.
$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'
$gBSAT  = '0.8636,0.8974,0.9224,0.9365,0.9592,0.972,0.9878,0.997,1.0049,1.0124,1.0182'

if (-not $SinVerificar) {
    Log "VERIFICACION: umbral -5 (nunca dispara) debe reproducir el Caso 0"
    & $py weap_dps\decreto_sequia.py --modo historica --duraciones 26 `
        --workers 1 --rejilla "act_acuerdo=-5.0" `
        --out "$out\verif_nunca_dispara.npz" 2>&1 |
        Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    Log "VERIFICACION escrita en verif_nunca_dispara.npz"
}
if ($SoloVerificar) { Log "solo verificacion, listo"; exit 0 }

# El caso 3 va PRIMERO: es el que falta. El 2 ya corrio con la grilla vieja
# (archivada como *_grilla_valores.npz) y se rehace despues con la emparejada.
$casos = @(
    @{ n = 'obra_bsat';  rej = @("act_acuerdo=$gSPI12", "act_desalacion_completa=$gBSAT");
       obsf = 'act_acuerdo=spi_12:historica act_desalacion_completa=bsat:historica';
       obsm = 'act_acuerdo=spi_12:movil act_desalacion_completa=bsat:movil' },
    @{ n = 'obra_spi48'; rej = @("act_acuerdo=$gSPI12", "act_desalacion_completa=$gSPI48");
       obsf = 'act_acuerdo=spi_12:historica act_desalacion_completa=spi_48:historica';
       obsm = 'act_acuerdo=spi_12:movil act_desalacion_completa=spi_48:movil' }
)

foreach ($c in $casos) {
    # El caso 3 corre con la referencia de bsat de 208 semanas, para igualar la
    # ventana de spi_48. El caso 2 no la toca.
    if ($c.n -like 'obra_bsat*') {
        $env:DPS_BSAT_REF = "$dps\data_weap\reference\bsat_ratio_w208.json"
        if (-not (Test-Path $env:DPS_BSAT_REF)) {
            Log "ABORTA: falta $($env:DPS_BSAT_REF). Generalo con:"
            Log "  python weap_dps\build_bsat_reference.py --ventana 208 --out <ese archivo>"
            exit 1
        }
        Log "obra_bsat: ventana de 208 semanas ($(Split-Path $env:DPS_BSAT_REF -Leaf))"
    } else {
        Remove-Item Env:\DPS_BSAT_REF -ErrorAction SilentlyContinue
    }
    foreach ($ref in @(@{ n='fija'; m='historica'; o=$c.obsf },
                       @{ n='movil'; m='movil';    o=$c.obsm })) {
        $f = "$out\$($c.n)_$($ref.n).npz"
        if ((Test-Path $f) -and -not $Rehacer) {
            Log "SALTA $(Split-Path $f -Leaf): ya existe ($(Get-Date (Get-Item $f).LastWriteTime -Format 'dd-MM HH:mm')). -Rehacer lo recalcula."
            continue
        }
        Log "lanzando $($c.n) / referencia $($ref.n)  ->  $(Split-Path $f -Leaf)"
        Log "   obs: $($ref.o)"
        & $py weap_dps\decreto_sequia.py --modo $ref.m --duraciones 26 `
            --workers $Workers --rejilla $c.rej `
            --obs ($ref.o -split ' ') --out $f 2>&1 |
            Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
        if (Test-Path $f) { Log "   OK $(Split-Path $f -Leaf)" }
        else { Log "   FALLO: no se escribio $f" }
    }
}
Log "CASOS 2 Y 3 COMPLETOS"
