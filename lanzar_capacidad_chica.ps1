# FAMILIA 3, CAPACIDADES CHICAS: donde la planta y el Acuerdo son comparables.
#
# ─── POR QUE ESTA CORRIDA ──────────────────────────────────────────────────
# La grilla de capacidades de `lanzar_regla_con_capacidad.ps1` fue 0.10 a 0.30
# m3/s, y el 0.10 resulto ser un BORDE ACTIVO: en las seis configuraciones el
# costo crece monotonamente con el tamanio y la planta mas chica gana siempre.
#
#     3.1f   0.10 -> 29.36   0.15 -> 32.97   0.20 -> 36.60
#            0.25 -> 40.24   0.30 -> 43.87   MUSD
#
# Las 69 celdas factibles a 0.10 son LAS MISMAS 69 que a 0.30: achicar la planta
# no quita ninguna opcion. O sea que el optimo esta pegado al limite que elegimos
# nosotros, no a una restriccion del problema, y el "CAPEX minimo defendible" del
# paper es hoy un borde de grilla y no un resultado.
#
# ─── CUANTO SOBRA LA PLANTA, EN NUMEROS ────────────────────────────────────
# Deficit sin acciones: 2.1808 Mm3 robustos en 33 anios, unos 0.066 Mm3/anio.
# Una planta de 0.10 m3/s continua produce 3.15 Mm3/anio: ~48 veces el deficit
# promedio anual. Aun concentrando ~20% del deficit del horizonte en un solo
# anio (0.44 Mm3) bastarian 0.014 m3/s de caudal continuo equivalente. La planta
# no corre siempre —solo cuando se dispara— asi que el requerimiento real es algo
# mayor que eso, y cae DENTRO de 0.01 a 0.05.
#
# ─── LA RAZON DE FONDO, QUE NO ES EL CAPEX ─────────────────────────────────
# El Acuerdo entrega COMO MAXIMO 25 L/s = 0.025 m3/s, y la restriccion activa no
# es la convencion del decreto sino el cupo del acuifero de Q09: liberar el tope
# no entrega ni un m3 mas, el maximo real medido es 24.6 L/s.
#
# Con la planta en 0.10 la planta es CUATRO VECES el Acuerdo, de modo que no hay
# competencia: la planta cubre todo y el Acuerdo es un complemento marginal que
# conviene dejar encendido porque es barato. Se verifica en los datos: el umbral
# del Acuerdo de la celda ganadora es +1.457 —el techo de su grilla, saturado—
# en las CINCO capacidades y en las cuatro configuraciones de referencia fija.
# No se mueve porque no le queda margen que mover.
#
# Entre 0.01 y 0.05 la planta pasa a ser del mismo orden que el Acuerdo, y a 0.02
# es mas chica. Recien ahi las dos acciones del decreto compiten por el mismo
# deficit y la pregunta "cuanto de la solucion es Acuerdo y cuanto es planta"
# tiene respuesta no trivial. Esta es la UNICA region del espacio de diseno donde
# las dos acciones son comparables entre si.
#
# ─── POR QUE SE REPITE EL 0.10 ─────────────────────────────────────────────
# Es un CONTROL DE REGRESION: si el 0.10 de esta corrida no reproduce los 29.36
# MUSD de `cap_obra_spi48_fija.npz`, el problema esta en otra parte y se sabe de
# inmediato, en vez de atribuirle a la capacidad un efecto que no es suyo.
#
# ─── DOS CONFIGURACIONES Y NO SEIS ─────────────────────────────────────────
#   3.1f  spi_48   la mejor de la familia 3 (29.36 MUSD)
#   3.2f  bsat     el observable fisico, el que extrapola donde el SGI se satura
# Las otras cuatro no se corren porque en la familia 3 el observable no informo
# nada: en la celda del decreto las cuatro de referencia fija dan EXACTAMENTE
# 34.89 MUSD. Si el barrido chico cambiara eso, se corren despues.
#
# ─── COSTO, MEDIDO ─────────────────────────────────────────────────────────
# ~30 s de CPU por celda, medido en las seis corridas de la familia 3 (56.6,
# 60.1, 71.7, 86.0, 60.2 y 47.1 min para 605 o 440 celdas con 5 workers). NO son
# los 12.3 s que decia el encabezado viejo: ese numero salia de dividir
# segundos-worker por los workers una segunda vez.
# 121 umbrales x 6 capacidades = 726 celdas por configuracion, ~73 min cada una.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE: el teardown mata el arbol de procesos.
#
# Uso:  .\lanzar_capacidad_chica.ps1 -SoloListar
#       .\lanzar_capacidad_chica.ps1 -RegistrarTarea
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [switch]$Rehacer,
    [string]$Capacidades = '0.01 0.02 0.03 0.04 0.05 0.10'
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_decreto"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

# Entorno IDENTICO al de la familia 3 y al del DPS. Cualquier diferencia aqui
# invalida la comparacion celda a celda contra `cap_obra_*`, que es justamente
# lo que el control de regresion del 0.10 viene a comprobar.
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

# Las referencias de 208 semanas: `bsat` las NECESITA y las de spi_48 no las
# usan, pero dejarlas puestas no las altera. Mismo criterio que la familia 3.
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
foreach ($f in @($env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Write-Host "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'
$gBSAT  = '0.8636,0.8974,0.9224,0.9365,0.9592,0.972,0.9878,0.997,1.0049,1.0124,1.0182'

$caps = $Capacidades -split '\s+' | Where-Object { $_ }

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_capacidad_chica.txt" -Append | Out-Host
}

# Nombres con prefijo `capmin_` y NO `cap_`: los `cap_obra_*` son la grilla 0.10
# a 0.30 y hay que conservarlos intactos para poder contrastar el 0.10.
$casos = @(
    @{ n = 'capmin_obra_spi48_fija'; g = $gSPI48; m = 'historica'
       o = 'act_desalacion_completa=spi_48:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.1f-min' }
    @{ n = 'capmin_obra_bsat_fija';  g = $gBSAT;  m = 'historica'
       o = 'act_desalacion_completa=bsat:historica'
       ac = 'act_acuerdo=spi_12:historica'; caso = '3.2f-min' }
)

Log "================================================================"
Log "FAMILIA 3, CAPACIDADES CHICAS   workers: $Workers"
Log "capacidades : $($caps -join ', ') m3/s"
Log "referencia  : el Acuerdo entrega 0.025 m3/s como maximo (cupo de Q09)"
$nf = 0
foreach ($c in $casos) {
    $nc = ($gSPI12 -split ',').Count * (($c.g) -split ',').Count * $caps.Count
    $hay = Test-Path "$out\$($c.n).npz"
    if (-not $hay -or $Rehacer) { $nf += $nc }
    Log ("  {0,-9} {1,-26} {2,5} celdas{3}" -f $c.caso, $c.n, $nc,
         $(if ($hay) { '   (ya existe)' } else { '' }))
}
Log "celdas      : $nf por correr"
Log "costo       : ~$([math]::Round($nf * 30.0 / $Workers / 60, 0)) min a $Workers workers (30 s/celda medidos)"
Log "================================================================"
if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File " +
           "`"$dps\lanzar_capacidad_chica.ps1`" -Workers $Workers " +
           "-Capacidades `"$Capacidades`"" +
           $(if ($Rehacer) { ' -Rehacer' } else { '' })
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(8)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Capacidad_chica' -Action $acc `
        -Settings $cfg -Force `
        -Description "Familia 3 con capacidades de 0.01 a 0.10 m3/s" | Out-Null
    Log "tarea 'Capacidad_chica' registrada. Para arrancarla:"
    Log "   Start-ScheduledTask -TaskName 'Capacidad_chica'"
    exit 0
}

$ok = 0
foreach ($c in $casos) {
    $f = "$out\$($c.n).npz"
    if ((Test-Path $f) -and -not $Rehacer) {
        Log "SALTA $($c.caso) $($c.n): ya existe. -Rehacer lo recalcula."
        $ok++; continue
    }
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
