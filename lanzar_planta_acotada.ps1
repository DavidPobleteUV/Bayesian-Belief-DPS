# ============================================================================
# EXPERIMENTO «PLANTA ACOTADA» — la variante que vuelve relevante al Acuerdo
#
# POR QUE EXISTE. En el experimento del Acuerdo decretado la red podia construir
# hasta 300 L/s, y lo uso: la politica del vertice del codo levanto 41-47 L/s y
# NO activo el Acuerdo ni una vez en 66 decisiones, y la de ~5400 jornadas
# llego a 295 L/s. Con el tope del Acuerdo en 25 L/s —24,6 reales, limitados
# por el acuifero de Q09—, una planta de ese tamanio lo domina por completo:
# entrega lo mismo sin quitarle agua al agricultor. El trade-off entre deficit
# y empleo queda entonces escondido detras de una obra sobredimensionada.
#
# Esta variante acota el crecimiento para que los dos instrumentos tengan que
# repartirse el trabajo:
#
#   capacidad inicial    10 L/s   la planta chica, ya operando en 2027
#   primer escalon       25 L/s   techo del PRIMER compromiso
#   paso de ampliacion   15 L/s   10 -> 25 -> 40 -> 55 -> 70
#   techo absoluto       70 L/s   cambiable con -QMax
#
# ESCALONES EXACTOS DE 15. `DPS_Q_PASO_MIN` y `DPS_Q_PASO_MAX` van los dos en
# 0.015, de modo que un incremento no puede ser ni menor ni mayor: la capacidad
# solo recorre 10 -> 25 -> 40 -> 55 -> 70 y cada escalon paga su propia campania
# y su propia espera de 5 anios. El paso MAXIMO es un parametro nuevo, agregado
# para este experimento; antes la red podia llevar la planta del minimo al techo
# en un solo compromiso, pagando una sola vez el fijo y esperando una sola vez,
# con lo que el calendario de obra dejaba de significar nada.
#
# Llegar a 70 L/s cuesta entonces 4 campanias: 6350 MCLP del tramo variable mas
# 4 x 2000 MCLP de fijos. Los fijos SUPERAN al variable, asi que la espera entre
# campanias pesa mas en J4 que el tamanio final.
#
# NO SE LANZA DESDE LA SESION DE CLAUDE. Ver el pie del archivo.
# ============================================================================
param(
    [int]$Workers = 5,
    # Techo absoluto en m3/s. 0.070 = 10 + 15*4. Con 0.055 la planta nunca
    # llega a duplicar el Acuerdo; con 0.100 vuelve a poder reemplazarlo en
    # buena parte del frente.
    [double]$QMax = 0.070,
    # Solo la rejilla, sin las cuatro corridas de red.
    [switch]$SoloRejilla,
    # Presupuesto de NSGA-II por red. 8500 son ~14 h con las cuatro corriendo
    # a la vez (605 eval/h cada una, medido el 03-12 con los hilos fijados).
    [int]$NFE = 8500,
    [int]$Poblacion = 100,
    # Centros de la RBF. n_params = N*M + M + M*K + K; con 2 estados y 2
    # palancas, M=4 da 22 pesos y M=8 daba 42. El costo por evaluacion NO
    # depende de M —el cuello son las 2392 pasadas del emulador, no la
    # politica—, de modo que subir M agranda el espacio de busqueda sin
    # comprar nada: con presupuesto fijo, menos pesos es mas convergencia.
    [int]$Hidden = 4,
    # Que objetivos ve NSGA-II. Con cinco pierde presion de seleccion: casi
    # nada domina a nada y las soluciones quedan todas en rango 1 sin haber
    # convergido. Estos tres son los que de verdad estan en conflicto:
    # deficit, costo y empleo. OJO: NO abarata la evaluacion —los ocho se
    # calculan igual— pero devuelve capacidad de ordenar. Y cambia QUE se
    # optimiza: entra J7 y sale J3, que median casi lo mismo mientras el
    # precio del palto sea constante.
    [string]$Objetivos = 'J2_unmet_ap,J4_supply_cost,J7_agri_labor',
    # Sufijo de los .dat, para no pisar corridas con otro conjunto.
    [string]$Etiqueta = '3obj'
)

$ErrorActionPreference = 'Stop'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\results\experimento_planta_acotada"
$dat = "$dps\runs_weap\planta_acotada"

Set-Location $dps
New-Item -ItemType Directory -Force -Path "$out\logs", "$out\figuras", $dat | Out-Null

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_acotada.txt" -Append | Out-Host
}

# ─── ENTORNO ───────────────────────────────────────────────────────────────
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
$env:DPS_FRAC_FIJO_AMP    = '0.31494'       # 2000 MCLP de fijo de campania
# ── LO QUE DEFINE ESTA VARIANTE ────────────────────────────────────────────
$env:DPS_CAP_INICIAL      = '0.010'         # la planta chica, operando en 2027
$env:DPS_Q_INICIAL_MAX    = '0.025'         # techo del primer escalon
$env:DPS_Q_PASO_MIN       = '0.015'         # ampliaciones de 15 L/s...
$env:DPS_Q_PASO_MAX       = '0.015'         # ...y NUNCA mas de 15 de una vez
$env:DPS_Q_MAX_DESAL      = ('{0:0.000}' -f $QMax)
# UN hilo por proceso, de verdad. DPS_TORCH_THREADS solo toca a torch; BLAS
# abre su propio pool y con varios procesos a la vez se pisan entre si: medido
# el 03-12, cuatro redes dan 365 eval/h cada una sin fijar y 605 fijando.
# Tambien beneficia a los 5 trabajadores de la rejilla, que son 5 procesos.
$env:DPS_OBJETIVOS        = $Objetivos
$env:OMP_NUM_THREADS      = '1'
$env:MKL_NUM_THREADS      = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS  = '1'
$env:DPS_BSAT_REF  = "$dps\data_weap\reference\bsat_ratio_w208.json"
$env:DPS_SGI_W_REF = "$dps\data_weap\reference\sgi_quantiles_w208.json"
Remove-Item Env:\DPS_CAPEX_LEGADO, Env:\DPS_SOW_AREA, Env:\DPS_ACUERDO_TOPE_SPI12 `
    -ErrorAction SilentlyContinue
foreach ($f in @($py, $env:DPS_BSAT_REF, $env:DPS_SGI_W_REF)) {
    if (-not (Test-Path $f)) { Log "ABORTA: falta $f"; exit 1 }
}

$gSPI12 = '-3.048,-2.26,-1.808,-1.527,-1.04,-0.69,-0.307,0.162,0.618,1.079,1.457'
$gSPI48 = '-4.753,-4.409,-3.103,-2.237,-1.536,-1.04,-0.634,-0.143,0.274,0.76,1.394'

# c1:paso:espera:cap_inicial. El paso queda FIJO en 0.015 —es la definicion de
# la variante—, asi que el unico parametro de crecimiento que se barre es la
# espera entre campanias: 363 celdas por rama en vez de 1089, del orden de
# 1,6 h las dos ramas juntas.
$crec = @('0.01:0.015:5:0.01', '0.01:0.015:8:0.01', '0.01:0.015:10:0.01')
Log "PLANTA ACOTADA  workers: $Workers  celdas/rama: $(11 * 11 * $crec.Count)"
Log "  objetivos NSGA: $Objetivos"
Log "  redes: NFE $NFE  poblacion $Poblacion  M $Hidden  (~$([math]::Round($NFE / 605.0, 1)) h las 4 juntas)"
Log "  inicial 10 L/s | primer escalon 25 | paso 15 | techo $($QMax * 1000) L/s"

$ramas = @(
    @{ nombre = 'acuerdo_fija';  modo = 'historica'; obsAcu = 'historica' },
    @{ nombre = 'acuerdo_movil'; modo = 'movil';     obsAcu = 'movil'     }
)
foreach ($r in $ramas) {
    $f = "$out\planta_acotada_$($r.nombre).npz"
    if (Test-Path $f) { Log "-> $(Split-Path $f -Leaf): ya existe, se salta"; continue }
    Log "-> $(Split-Path $f -Leaf)   (Acuerdo $($r.obsAcu), obra fija)"
    $t0 = Get-Date
    # Sin `2>&1` en el pipeline: en PowerShell 5.1 eso envuelve cada linea de
    # stderr en un NativeCommandError y, con ErrorActionPreference = 'Stop',
    # la primera mata el script sin pasar por el Log. Fue lo que dejo la rejilla
    # de la planta chica a medias dos veces el 01 y el 02-12.
    $err  = "$out\logs\stderr_$($r.nombre).txt"
    $sal  = "$out\logs\stdout_$($r.nombre).txt"
    $code = $null
    # EL STDOUT VA A ARCHIVO, no a Out-Host. El 03-12 la rejilla acotada
    # computo sus 363 celdas y el script murio entre el ultimo trabajador y la
    # fusion, dejando el log cortado, el stderr vacio y exit 1, sin UNA linea
    # que dijera que paso: el stdout del padre —donde habria estado el
    # mensaje— no se guardaba en ninguna parte.
    #
    # Y el bloque corre con ErrorActionPreference = 'Continue': con 'Stop',
    # cualquier ErrorRecord espurio del comando nativo mata el script entero
    # y se lleva por delante horas de rejilla ya calculada. Que falle la rama,
    # no la corrida.
    $previo = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $py weap_dps\decreto_sequia.py --modo $r.modo --duraciones 26 `
            --workers $Workers `
            --rejilla "act_acuerdo=$gSPI12" "act_desalacion_completa=$gSPI48" `
            --obs "act_acuerdo=spi_12:$($r.obsAcu)" `
                  'act_desalacion_completa=spi_48:historica' `
            --crecimiento @crec `
            --out $f 2>$err |
            Select-String -NotMatch '^\d\d:\d\d:\d\d \[' |
            Out-File -FilePath $sal -Append -Encoding utf8
        $code = $LASTEXITCODE
    } catch {
        Log ("   EXCEPCION {0}: {1}" -f $_.Exception.GetType().Name,
                                        $_.Exception.Message)
        Log ("   en: " + $_.InvocationInfo.PositionMessage.Trim())
    } finally {
        $ErrorActionPreference = $previo
    }
    Log "   python exit: $code   stdout: $(Split-Path $sal -Leaf)"
    if ((Test-Path $err) -and (Get-Item $err).Length -gt 0) {
        Log "   stderr no vacio: $err"
        Get-Content $err -Tail 6 | ForEach-Object { Log "     | $_" }
    }
    $min = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    if (Test-Path $f) {
        Log "   OK en $min min"
    } else {
        Log "   FALLO tras $min min"
        # Los .partN.npz quedan en disco a proposito: si los trabajadores
        # terminaron y lo unico que fallo fue juntarlos, se recuperan sin
        # recomputar con `--solo-fusion` y los MISMOS argumentos.
        $np = @(Get-ChildItem "$out\$([IO.Path]::GetFileNameWithoutExtension($f)).part*.npz" `
                    -ErrorAction SilentlyContinue).Count
        if ($np -eq $Workers) {
            Log "   los $np parts estan completos -> recuperables con --solo-fusion"
        } else {
            Log "   hay $np parts de $Workers"
        }
    }
}

if ($SoloRejilla) { Log "COMPLETO (solo rejilla)"; exit 0 }

# ─── LAS CUATRO REDES ──────────────────────────────────────────────────────
# Mismas dos variantes que en la planta chica: sin tope y con el Acuerdo
# enmascarado a SPI12 < -1.04. El tope viaja en el entorno del HIJO.
$trabajos = @()
foreach ($v in @(@{n = 'libre'; t = '' }, @{n = 'admisible'; t = '-1.04' })) {
    foreach ($s in @(42, 7)) {
        $f = "$dat\red_$($v.n)_seed${s}_$Etiqueta.dat"
        if (Test-Path $f) { Log "-> $(Split-Path $f -Leaf): ya existe, se salta"; continue }
        Log "-> $(Split-Path $f -Leaf)   (tope: $(if ($v.t) { $v.t } else { 'ninguno' }))"
        $trabajos += Start-Job -ArgumentList $py, $dps, $f, $s, $NFE, $v.t, $Poblacion, $Hidden -ScriptBlock {
            param($py, $dps, $f, $s, $nfe, $tope, $pob, $hid)
            Set-Location $dps
            foreach ($v in 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                           'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS') {
                Set-Item -Path "Env:\$v" -Value '1'
            }
            if ($tope) { $env:DPS_ACUERDO_TOPE_SPI12 = $tope }
            else { Remove-Item Env:\DPS_ACUERDO_TOPE_SPI12 -ErrorAction SilentlyContinue }
            & $py weap_dps\dps_restringido.py `
                --levers act_acuerdo act_desalacion_completa `
                --hidden $hid --population $pob `
                --evaluations $nfe --seed $s --lam 1.0 --periodo 26 `
                --checkpoint_every 200 `
                --out $f 2>&1 | Out-String
        }
    }
}
if ($trabajos) {
    Log "$($trabajos.Count) corridas de red en paralelo, un nucleo cada una"
    $t0 = Get-Date
    $trabajos | Wait-Job | Out-Null
    # La salida de cada job se COBRA y se guarda. Antes se hacia Remove-Job sin
    # Receive-Job: si una red fallaba, su mensaje moria con el job y lo unico
    # que quedaba era un .dat ausente sin explicacion.
    foreach ($j in $trabajos) {
        $txt = Receive-Job $j -ErrorAction SilentlyContinue
        if ($txt) {
            $txt | Out-File (Join-Path "$out\logs" "red_$($j.Id).txt") -Encoding utf8
        }
        if ($j.State -ne 'Completed') {
            Log "   red job $($j.Id): $($j.State)  -> logs\red_$($j.Id).txt"
        }
        Remove-Job $j -Force
    }
    $hechos = @(Get-ChildItem (Join-Path $dat "red_*.dat") -ErrorAction SilentlyContinue).Count
    Log "redes: $hechos .dat en $dat"
    Log "redes COMPLETAS en $([math]::Round(((Get-Date) - $t0).TotalHours, 1)) h"
}
Log "COMPLETO"

# ─── COMO SE ENCOLA ────────────────────────────────────────────────────────
# Desde una consola normal, NO desde la sesion de Claude:
#
#   schtasks /Create /TN PlantaAcotada /SC ONCE /ST 22:00 /F /IT /TR `
#     "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\lanzar_planta_acotada.ps1"
#
# Con otro techo:  -File ... -QMax 0.055
