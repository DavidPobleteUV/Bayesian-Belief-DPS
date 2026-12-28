# ============================================================================
# EXPERIMENTO «PLANTA CHICA»
#
# Arranca con una desaladora de 0.01 m3/s ya operando en 2027 —infraestructura
# dada, no decidida, pero con su CAPEX cobrado— y pregunta dos cosas sobre lo
# que se hace ENCIMA de ella:
#
#   palanca operacional   el Acuerdo, gatillado por SPI12, con referencia gamma
#                         FIJA en una rama y MOVIL en la otra
#   palanca estructural   ampliar la planta, gatillada por SPI48 contra la
#                         referencia FIJA en las dos ramas
#
# POR QUE UNA REJILLA Y NO EL NSGA. La politica de este experimento tiene
# CUATRO parametros: los dos umbrales, el paso de ampliacion y la espera entre
# campanias. En cuatro dimensiones una rejilla no es la version pobre de una
# busqueda evolutiva: es mejor. Da la superficie de respuesta completa en vez de
# solo el frente, se paraleliza sin estado compartido, se reanuda por partes y
# el frente de Pareto se extrae despues de la tabla. El NSGA de
# `dps_restringido.py` hace falta para los 42 pesos de la red, no para esto.
#
# FECHAS, que son el corazon del diseno. La planta inicial se inyecta como un
# compromiso fechado tres anios antes de BASE_YEAR, y de ahi salen las dos
# fechas que el diseno pide: opera en 2027 y la primera ampliacion entra en
# servicio en 2032 (compromiso 2029 + LEAD_DESAL 3). Verificado decision por
# decision antes de encolar esto.
#
# LO QUE CAMBIA RESPECTO DE TODO LO BARRIDO ANTES, y por lo que los resultados
# van a carpeta nueva: paso minimo de ampliacion 0.01 en vez de 0.02, y costo
# fijo de campania 2000 MCLP en vez de 1905. Ningun .npz anterior es comparable
# con estos, y ninguna figura debe mezclarlos.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE: al cerrarse la aplicacion se mata el
# arbol de procesos. Va por el Programador de tareas (ver el pie del archivo).
# ============================================================================
param(
    [int]$Workers = 5,
    # Con -Chico solo los dos umbrales, crecimiento fijo en sus minimos: 242
    # celdas, ~30 min. Es la pasada de prueba. Sin la bandera, las 9 tuplas de
    # paso x espera: 2178 celdas, ~4.2 h.
    [switch]$Chico
)

$ErrorActionPreference = 'Stop'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_planta_chica"

Set-Location $dps
New-Item -ItemType Directory -Force -Path "$out\logs", "$out\figuras" | Out-Null

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_planta_chica.txt" -Append |
        Out-Host
}

# ─── ENTORNO ───────────────────────────────────────────────────────────────
# Identico al del Acuerdo decretado salvo las DOS lineas marcadas. Va completo
# y explicito porque `config_weap` lo lee al importarse: una variable que quede
# del entorno anterior no produce ningun error, solo otro experimento.
$env:DPS_CIERRE           = '1'
$env:DPS_SOW_SOLO_CLIMA   = '1'
$env:DPS_ROBUSTEZ         = 'semidesv'
$env:DPS_BSAT             = '1'
$env:DPS_TORCH_THREADS    = '1'
$env:DPS_CAP_CONTINUA     = '1'
$env:DPS_CAPEX_FORMA      = 'afin'
$env:DPS_ESTADO_SEPARADO  = '0'
$env:DPS_CLIMATE_SET      = 'gcm_seq'
$env:DPS_SOW_POP_SET      = '0.005'
$env:DPS_ACUERDO_TARIFA   = '1000'
$env:DPS_ACUERDO_TRANSACCION = '200'
$env:DPS_ACUERDO_CAP_LPS  = '25'
$env:DPS_ACUERDO_K        = '0'
# LO UNICO NUEVO: paso minimo 0.01 m3/s y fijo de campania 2000 MCLP. El
# segundo se expresa como fraccion de CAPEX_FIJO_DESAL = 6350.4 MCLP, que es
# como esta escrita la constante: 2000 / 6350.4 = 0.31494.
$env:DPS_Q_PASO_MIN       = '0.010'
$env:DPS_FRAC_FIJO_AMP    = '0.31494'

$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA -ErrorAction SilentlyContinue
foreach ($f in @($py, $env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Log "ABORTA: falta $f"; exit 1 }
}

# Las mismas 11 abscisas de los barridos anteriores, para que las curvas de
# respuesta sean legibles contra las que ya hay dibujadas.
$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'

# c1:paso:espera:cap_inicial. `c1` queda INOPERANTE —solo se aplica cuando no
# hay planta, y aqui hay 0.01 desde el inicio— asi que los parametros reales
# del crecimiento son paso y espera.
if ($Chico) {
    $crec = @('0.01:0.01:5:0.01')
} else {
    $crec = @()
    foreach ($paso in @('0.01', '0.02', '0.05')) {
        foreach ($esp in @('5', '8', '10')) {
            $crec += "0.01:${paso}:${esp}:0.01"
        }
    }
}
$celdas = 11 * 11 * $crec.Count
Log "PLANTA CHICA  workers: $Workers  tuplas: $($crec.Count)  celdas/rama: $celdas"
Log "  paso minimo 0.010 m3/s   fijo de campania 2000 MCLP"

# ─── LAS DOS RAMAS ─────────────────────────────────────────────────────────
# Solo cambia la referencia del ACUERDO. La obra lee SPI48 contra la gamma fija
# en las dos, porque re-estandarizar el umbral de una obra irreversible contra
# un clima que se seca posterga la obra indefinidamente.
$ramas = @(
    @{ nombre = 'acuerdo_fija';  modo = 'historica'; obsAcu = 'historica' },
    @{ nombre = 'acuerdo_movil'; modo = 'movil';     obsAcu = 'movil'     }
)

foreach ($r in $ramas) {
    $f = "$out\planta_chica_$($r.nombre).npz"
    if (Test-Path $f) { Log "-> $(Split-Path $f -Leaf): ya existe, se salta"; continue }
    Log "-> $(Split-Path $f -Leaf)   (Acuerdo $($r.obsAcu), obra fija)"
    $t0 = Get-Date
    # NO se canaliza `2>&1` a un pipeline. En PowerShell 5.1 redirigir el stderr
    # de un ejecutable NATIVO envuelve cada linea en un ErrorRecord
    # (NativeCommandError), y con $ErrorActionPreference = 'Stop' la primera
    # linea que python escriba a stderr —un FutureWarning basta— TERMINA este
    # script sin pasar por el Log. Fue lo que paso la noche del 01-12: los cinco
    # trabajadores de la rama fija terminaron sus 1089 celdas y el padre murio
    # antes de consolidarlas, sin dejar ni OK ni FALLO en la serie.
    #
    # El stderr va entero a su propio archivo, que es donde hay que mirar cuando
    # una rama falle.
    $err = "$out\logs\stderr_$($r.nombre).txt"
    & $py weap_dps\decreto_sequia.py --modo $r.modo --duraciones 26 `
        --workers $Workers `
        --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gSPI48" `
        --obs "act_acuerdo=spi_12:$($r.obsAcu)" `
              'act_desalacion_completa=spi_48:historica' `
        --crecimiento @crec `
        --out $f 2>$err |
        Select-String -NotMatch '^\d\d:\d\d:\d\d \[' | Out-Host
    if ((Test-Path $err) -and (Get-Item $err).Length -gt 0) {
        Log "   stderr no vacio: $err"
    }
    $min = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    if (Test-Path $f) { Log "   OK en $min min" } else { Log "   FALLO tras $min min" }
}

Log "COMPLETO"

# ─── COMO SE ENCOLA ────────────────────────────────────────────────────────
# Desde una consola normal, NO desde la sesion de Claude:
#
#   schtasks /Create /TN PlantaChica /SC ONCE /ST 23:30 /F /TR `
#     "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\lanzar_planta_chica.ps1"
#
# Si se desconecta el RDP del servidor, salir con `tscon` para no matar la
# sesion interactiva.
