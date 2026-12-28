# FAMILIA 4: la desaladora que CRECE por etapas, con regla explicita.
#
# ─── QUE LLENA ─────────────────────────────────────────────────────────────
# El DPS (familia 5) ya tiene capacidad por etapas, pero sus 42 parametros son
# PESOS DE UNA RED: no se puede decir «el primer escalon conviene de 100 L/s y la
# espera de 4 anios», solo que la red encontro algo. Esta familia pone el mismo
# mecanismo bajo una regla con parametros LEGIBLES, que es lo que permite evaluar
# parametros de politica.
#
# ─── LA ESCALERA DEL ESTADO CONSTRUIDO ─────────────────────────────────────
# Es el peldano intermedio, y por eso existe:
#
#   familias 1 y 3   el estado de obra es CONSECUENCIA de la decision
#                    (`on = float(lever in self._built)`, trinquete de
#                    irreversibilidad; el umbral es constante los 33 anios)
#   familia 4        el estado de obra es CONDICION de la ampliacion: la regla
#                    lee su capacidad actual, cuantas decisiones pasaron desde la
#                    ultima campania y si ya llego al techo
#   familia 5 (DPS)  el estado de obra es INSUMO de la decision: entra al vector
#                    de estado como capacidad instalada escalada a [0,1]
#
# ─── LA REGLA ──────────────────────────────────────────────────────────────
# Cada vez que el indice cruza el umbral Y han pasado al menos E anios desde la
# ultima ampliacion, la capacidad sube un escalon P, hasta el techo de 0.30. El
# primer compromiso esta topado en C1. Cada ampliacion posterior paga 30% del
# CAPEX fijo y el agua llega 3 anios despues.
#
# Espeja `dps_restringido.py:395-409` a proposito —mismo trinquete, misma espera,
# mismo desfase— para que la comparacion con el DPS sea pareja y la unica
# diferencia sea QUIEN decide el tamanio: alla una sigmoide, aqui tres numeros.
# El techo y el desfase NO son parametros de la politica sino del mundo, asi que
# salen de config_weap y no de la grilla: cambiarlos seria cambiar la tecnologia.
#
# ─── EL GATILLO: POZOS ─────────────────────────────────────────────────────
# `bsat` y no `spi_48`, por dos razones. El acuifero es el observable que mejor
# resiste la reestandarizacion (+7.8% de J2 contra +16.4% de la lluvia), y es lo
# que fisicamente se agota con el bombeo: para decidir una AMPLIACION interesa el
# stock, no el episodio de lluvia. La ventana va en 208 semanas via DPS_BSAT_REF,
# igual que en las familias 2 y 3, para no mezclar observable con ventana.
#
# ─── LA GRILLA, Y POR QUE ESTA RESOLUCION ──────────────────────────────────
# Cinco ejes multiplican rapido: con 11 valores en cada uno serian 161051 celdas
# y 550 horas. Se eligio resolucion FINA en los umbrales y GRUESA en el
# crecimiento, porque en el Caso 1 el eje del umbral domino por dos ordenes de
# magnitud sobre los demas (-25.91 MUSD contra -0.20 de la vigencia).
#
#   11 umbrales del Acuerdo x 11 de la obra x 3 C1 x 2 P x 2 E = 1452 celdas
#
#   C1  0.05 / 0.10 / 0.15   el 0.10 es Q_INICIAL_MAX_DESAL, el tope que usa el
#                            DPS; los otros dos lo rodean
#   P   0.05 / 0.10          el paso minimo del DPS es 0.020, asi que 0.05 ya son
#                            dos escalones y medio: no se baja mas porque con
#                            0.02 la planta tardaria 15 campanias en llegar al
#                            techo y la espera minima lo hace imposible en 33 anios
#   E   3 / 5 anios          el 5 es ESPERA_MIN_AMP_ANIOS del DPS
#
# ─── COSTO ─────────────────────────────────────────────────────────────────
# 12.3 s por celda medidos, asi que 1452 celdas son ~60 min con 5 workers.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE: el teardown mata el arbol de procesos.
#
# Uso:  .\lanzar_obra_creciente.ps1 -RegistrarTarea
#       .\lanzar_obra_creciente.ps1 -SoloListar
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [switch]$TambienLluvia      # agrega el 4.1f, gatillo spi_48
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_decreto"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

# Entorno IDENTICO al del DPS y al de la familia 3.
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
$env:DPS_ACUERDO_TARIFA      = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
$env:DPS_ACUERDO_CAP_LPS = '25'
$env:DPS_ACUERDO_K       = '0'
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue

$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'
$gBSAT  = '0.8636,0.8974,0.9224,0.9365,0.9592,0.972,0.9878,0.997,1.0049,1.0124,1.0182'

# c1:paso:espera_anios — el producto 3 x 2 x 2 se escribe explicito para que la
# grilla quede en el log y no haya que reconstruirla despues.
$crec = @(
    '0.05:0.05:3', '0.05:0.05:5', '0.05:0.10:3', '0.05:0.10:5',
    '0.10:0.05:3', '0.10:0.05:5', '0.10:0.10:3', '0.10:0.10:5',
    '0.15:0.05:3', '0.15:0.05:5', '0.15:0.10:3', '0.15:0.10:5'
)

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_obra_creciente.txt" -Append | Out-Host
}

$casos = @(
    @{ n = 'crec_obra_bsat_fija'; g = $gBSAT; m = 'historica'; caso = '4.2f'
       ac = 'act_acuerdo=spi_12:historica'
       o  = 'act_desalacion_completa=bsat:historica' }
)
if ($TambienLluvia) {
    $casos += @{ n = 'crec_obra_spi48_fija'; g = $gSPI48; m = 'historica'
                 caso = '4.1f'; ac = 'act_acuerdo=spi_12:historica'
                 o = 'act_desalacion_completa=spi_48:historica' }
}

Log "================================================================"
Log "FAMILIA 4: la desaladora que CRECE por etapas"
Log "crecimiento : $($crec.Count) combinaciones de c1:paso:espera"
Log "              $($crec -join '  ')"
Log "celdas      : $(11 * 11 * $crec.Count) por configuracion"
Log "configs     : $(($casos | ForEach-Object { "$($_.caso) $($_.n)" }) -join ' | ')"
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\lanzar_obra_creciente.ps1`" -Workers $Workers" +
           $(if ($TambienLluvia) { ' -TambienLluvia' } else { '' })
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(8)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Obra_creciente' -Action $acc `
        -Settings $cfg -Force `
        -Description "Familia 4: desaladora creciente por etapas, gatillo bsat" | Out-Null
    Log "tarea 'Obra_creciente' registrada."
    exit 0
}

$ok = 0
foreach ($c in $casos) {
    $f = "$out\$($c.n).npz"
    if (Test-Path $f) { Log "SALTA $($c.caso) $($c.n): ya existe"; $ok++; continue }
    $t0 = Get-Date
    Log "lanzando caso $($c.caso)  $($c.n)"
    Log "   modo: $($c.m)   obs: $($c.ac)  $($c.o)"
    & $py weap_dps\decreto_sequia.py --modo $c.m --duraciones 26 `
        --crecimiento @($crec) --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$($c.g)" `
        --obs $c.ac $c.o `
        --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    $m = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    if (Test-Path $f) { Log "   OK $($c.caso) en $m min"; $ok++ }
    else { Log "   FALLO $($c.caso) tras $m min" }
}
Log "COMPLETO: $ok de $($casos.Count)"
