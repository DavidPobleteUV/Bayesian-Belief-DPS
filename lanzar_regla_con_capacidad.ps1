# LA REGLA CON EL MISMO ESPACIO DE ACCION QUE EL DPS.
#
# ─── QUE CONFUNDE LA COMPARACION ACTUAL ────────────────────────────────────
# El frente del DPS domina 93.9% de las celdas de regla en el espacio de 5
# objetivos y 60.3% en el de 4, y para llegar a deficit CERO le basta J4 = 28.29
# MUSD contra 58.55 de la mejor regla: un factor de 2.07.
#
# Pero ese factor NO mide condicionalidad. En `decreto_sequia.py` el lever de
# obra era binario —`on = float(lever in self._built)`— y escribia la planta del
# catalogo, `CANONICAL_Q['q_desalacion_completa'] = 0.3` m3/s. El DPS, con
# DPS_CAP_CONTINUA=1, elige un caudal en [0, 0.30]. Y `config_weap.py:462` tiene
# medido que el deficit llega a cero exacto en 0.15 y de ahi a 0.40 no cambia
# nada: la regla construia el DOBLE de lo necesario y pagaba su CAPEX.
#
# Medido en la celda del decreto (-1.04 / -1.04 / D=26), con el eje nuevo:
#     cap 0.15   J2 0.099 Mm3   J4 47.86 MUSD
#     cap 0.30   J2 0.099 Mm3   J4 61.90 MUSD
# Mismo J2 al tercer decimal, 14.04 MUSD de diferencia. O sea que buena parte de
# la ventaja del DPS era dimensionamiento, no informacion del indice.
#
# ─── QUE HACE ESTA CORRIDA ─────────────────────────────────────────────────
# Barre la capacidad como TERCER eje de la rejilla, de modo que la regla elige
# tamanio igual que el DPS. Lo que quede de diferencia despues de esto SI es
# atribuible a condicionar la decision al estado, que es la pregunta del paper.
#
# Cinco capacidades y no cuatro: 0.15 es el codo medido y conviene tenerlo con
# un valor a cada lado (0.10 y 0.20) para ver si el codo se mueve al cambiar el
# umbral, mas 0.25 y 0.30 para conservar el catalogo como referencia.
#
# TRES CONFIGURACIONES, elegidas por lo que cada una responde:
#   obra_spi48_fija     el referente de todo el experimento
#   obra_spi48_o_sgi    la MEJOR regla encontrada (la O logica)
#   obra_bsat_fija      la que tenia los mejores extremos de J2, J4 y J7
# Si el DPS sigue ganando contra estas tres, no lo va a cambiar ninguna de las
# otras tres; si no gana, las otras tres se corren despues.
#
# NO se libera la capacidad del Acuerdo: ya esta medido que sin tope el caudal
# maximo que alcanza cualquier enlace es 24.6 L/s contra la convencion de 25, o
# sea que no hay holgura que liberar.
#
# ─── COSTO, MEDIDO SOBRE LAS SEIS CORRIDAS ─────────────────────────────────
# 121 umbrales x 5 capacidades = 605 celdas por configuracion (440 en el `.3f`,
# cuya grilla de SGI tiene 8 valores), 3465 en total.
#
# ~30 s de CPU por celda. MEDIDO el 30-11-2026 con 5 workers: 56.6, 60.1, 71.7,
# 86.0, 60.2 y 47.1 min, o sea ~60 min por configuracion y 193 min las seis. Las
# de referencia MOVIL tardan mas (86.0 y 60.2) porque re-ajustan las gammas en
# cada corte.
#
# El encabezado decia antes 12.3 s/celda y ~25 min por configuracion, mas de dos
# veces optimista. Ese numero salia de `84 min x 2 workers / 410 celdas`, que YA
# esta en segundos-worker, y se dividia por los workers una segunda vez.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE: el teardown mata el arbol de procesos.
#
# Uso:  .\lanzar_regla_con_capacidad.ps1 -RegistrarTarea
#       .\lanzar_regla_con_capacidad.ps1 -SoloListar
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [string]$Capacidades = '0.10 0.15 0.20 0.25 0.30'
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_decreto"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

# Entorno IDENTICO al del DPS: cualquier diferencia aqui invalida el contraste,
# que es justamente lo que esta corrida viene a arreglar.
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

# Las referencias de 208 semanas: obra_bsat_fija las NECESITA y las de spi_48 no
# las usan, pero dejarlas puestas no las altera. Es el mismo criterio con que se
# corrieron las versiones sin capacidad, para que el contraste sea celda a celda.
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'
$gBSAT  = '0.8636,0.8974,0.9224,0.9365,0.9592,0.972,0.9878,0.997,1.0049,1.0124,1.0182'
# 8 valores y no 11: los cuantiles 1 a 15% del SGI son TODOS el piso de -4.753 y
# colapsan en uno. El piso se deja en la grilla para que quede DOCUMENTADO que
# ahi el gatillo no dispara nunca, en vez de omitirlo y aparentar cobertura.
$gSGI   = '-4.753,-2.973,-1.288,-0.551,-0.285,-0.041,0.225,0.632'

$caps = $Capacidades -split '\s+' | Where-Object { $_ }

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_regla_con_capacidad.txt" -Append | Out-Host
}

# ─── LA FAMILIA 3 COMPLETA, simetrica con la familia 2 ─────────────────────
# Seis configuraciones, las mismas seis que la familia 2 (desaladora de tamanio
# fijo 0.3), para que la comparacion entre familias sea pareja configuracion por
# configuracion y no entre conjuntos de distinto tamanio.
#
#   3.1f / 3.1m   spi_48              lluvia
#   3.2f / 3.2m   bsat                pozos, razon fisica
#   3.3f          sgi                 pozos, en escala de SPI
#   3.4f          min(spi_48, sgi)    lluvia O pozos
#
# El sufijo f/m es la referencia de estandarizacion, y cambia `--modo` ademas
# del observable: con `movil` las DOS acciones se re-estandarizan, porque el
# observable del Acuerdo es siempre spi_12 y lo unico que varia es contra que
# se estandariza.
#
# Las de referencia MOVIL llevan `bsat:movil` o `spi_48:movil` en el observable
# Y `--modo movil`. Las dos cosas: el modo gobierna el Acuerdo y el observable
# por lever gobierna la obra.
$casos = @(
    @{ n = 'cap_obra_spi48_fija';  g = $gSPI48; m = 'historica'
       o = 'act_desalacion_completa=spi_48:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.1f' }
    @{ n = 'cap_obra_spi48_movil'; g = $gSPI48; m = 'movil'
       o = 'act_desalacion_completa=spi_48:movil'
       ac = 'act_acuerdo=spi_12:movil'; caso = '3.1m' }
    @{ n = 'cap_obra_bsat_fija';   g = $gBSAT;  m = 'historica'
       o = 'act_desalacion_completa=bsat:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.2f' }
    @{ n = 'cap_obra_bsat_movil';  g = $gBSAT;  m = 'movil'
       o = 'act_desalacion_completa=bsat:movil'
       ac = 'act_acuerdo=spi_12:movil'; caso = '3.2m' }
    @{ n = 'cap_obra_sgi';         g = $gSGI;   m = 'historica'
       o = 'act_desalacion_completa=sgi:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.3f' }
    @{ n = 'cap_obra_spi48_o_sgi'; g = $gSPI48; m = 'historica'
       o = 'act_desalacion_completa=spi_48+sgi:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.4f' }
)

Log "================================================================"
Log "LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS"
Log "capacidades : $($caps -join ', ') m3/s"
# Se cuenta de las grillas reales y no con un multiplicador fijo: la del SGI
# tiene 8 valores y no 11, porque sus cuantiles 1-15% colapsan en el piso.
$tot = 0
foreach ($c in $casos) {
    $nc = ($gSPI12 -split ',').Count * (($c.g) -split ',').Count * $caps.Count
    $tot += $nc
    Log ("  {0,-5} {1,-24} {2,5} celdas{3}" -f $c.caso, $c.n, $nc,
         $(if (Test-Path "$out\$($c.n).npz") { '   (ya existe)' } else { '' }))
}
$falta = ($casos | Where-Object { -not (Test-Path "$out\$($_.n).npz") })
$nf = 0; foreach ($c in $falta) {
    $nf += ($gSPI12 -split ',').Count * (($c.g) -split ',').Count * $caps.Count }
Log "celdas      : $tot en total, $nf por correr"
Log "costo       : ~$([math]::Round($nf * 30.0 / $Workers / 60, 0)) min a $Workers workers (30 s/celda medidos)"
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\lanzar_regla_con_capacidad.ps1`" -Workers $Workers " +
           "-Capacidades `"$Capacidades`""
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(8)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Regla_con_capacidad' -Action $acc `
        -Settings $cfg -Force `
        -Description "Regla del decreto con capacidad de planta libre" | Out-Null
    Log "tarea 'Regla_con_capacidad' registrada. Para arrancarla:"
    Log "   Start-ScheduledTask -TaskName 'Regla_con_capacidad'"
    exit 0
}

$ok = 0
foreach ($c in $casos) {
    $f = "$out\$($c.n).npz"
    if (Test-Path $f) { Log "SALTA $($c.caso) $($c.n): ya existe"; $ok++; continue }
    $t0 = Get-Date
    Log "lanzando caso $($c.caso)  $($c.n)  ->  $(Split-Path $f -Leaf)"
    Log "   modo: $($c.m)   obs: $($c.ac)  $($c.o)"
    Log "   caps: $($caps -join ',')"
    & $py weap_dps\decreto_sequia.py --modo $c.m --duraciones 26 `
        --capacidades @($caps) --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$($c.g)" `
        --obs $c.ac $c.o `
        --out $f 2>&1 | Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    $m = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    if (Test-Path $f) { Log "   OK $($c.n) en $m min"; $ok++ }
    else { Log "   FALLO $($c.n) tras $m min" }
}
Log "COMPLETO: $ok de $($casos.Count)"
