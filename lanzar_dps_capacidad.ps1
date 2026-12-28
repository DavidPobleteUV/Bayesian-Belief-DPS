# DPS con la CAPACIDAD de la desaladora como variable de decision.
#
# Diferencias con lanzar_dps_estructural.ps1 (la tanda del 21/11):
#
#   1. DPS_CAP_CONTINUA=1. El lever de desalacion ya no enciende una planta del
#      catalogo: dimensiona un caudal en [0, 0.30] m3/s. El estado
#      built_desalacion_completa deja de ser 0/1 y trae la capacidad YA
#      instalada escalada a [0,1], que es lo que la red necesita para decidir
#      un incremento en vez de un nivel absoluto.
#
#   2. CAPEX recalibrado contra Ghaffour, Missimer y Amy (2013), Desalination
#      309:197-207: 2.000 USD/(m3/dia) en 0.1 m3/s y 1.500 en 0.3, o sea 17.28
#      y 38.88 MUSD. Es 3.2 a 3.4 veces el catalogo anterior, que daba 591 y
#      472 USD/(m3/dia), entre 3 y 4 veces bajo la referencia.
#
#      POR QUE IMPORTA: con el CAPEX viejo sobredimensionar era GRATIS —se
#      cobraba un monto fijo cualquiera fuese el caudal— y las 24 politicas del
#      frente anterior construian el maximo en la primera decision de los doce
#      mundos. Medido con el CAPEX nuevo, la curva de costo tiene minimo
#      interior en 0.10 m3/s y todo lo que pasa de 0.15 queda estrictamente
#      dominado. Ahi recien hay algo que un observable pueda decidir.
#
#   3. Las corridas del 21/11 NO son comparables con estas: cambio el precio.
#      DPS_CAPEX_LEGADO=1 reproduce aquellas.
#
#   4. CORRECCIONES del 24/11, tras medir las trayectorias de la tanda del 23/11.
#
#      a) La columna q_desalacion_completa ahora lleva la capacidad INSTALADA
#         (cummax), no el caudal instantaneo. Antes la propuesta de la red quedaba
#         bajo lo instalado en 61 de las 66 decisiones, 138 L/s por debajo en
#         promedio: el cobro usaba el cummax y cierre_determinista._pool el
#         instantaneo, o sea J4 y J2 miraban capacidades distintas. El despacho lo
#         decide el cierre por orden de merito; la palanca solo dimensiona.
#
#      b) DPS_FRAC_FIJO_AMP = 0.30. Cada campania posterior a la primera paga 30%
#         de F = 1.94 MUSD: movilizacion, ingenieria, permisos, empalme y puesta
#         en marcha, que no escalan con el caudal. Antes la diferencia entre dos
#         escalones era solo v*dq y escalonar salia gratis.
#
#      c) DPS_Q_PASO_MIN = 0.020 m3/s. Version estructural de (b): sin paso minimo
#         el ruido de la sigmoide hacia trepar la capacidad por azar a lo largo de
#         las 66 decisiones. El primer escalon no esta sujeto al paso minimo.
#
#      Las corridas del 23/11 NO son comparables con estas por (a).
#
#   5. DESFASE DE CONSTRUCCION, del 24/11. Lo que la red decide en k se COMPROMETE
#      en k, se PAGA en k, y recien entrega agua en k+6 (lead 3 anios a 26 semanas
#      por decision). Antes la planta entregaba el mismo semestre de la decision y
#      el CAPEX se pagaba tres anios ANTES, o sea el modelo suponia que alguien
#      habia decidido en un anio anterior al de la decision.
#
#      POR QUE IMPORTA: devuelve la decision de CUANDO. Sin desfase esperar no
#      cuesta nada, porque el agua aparece al instante; con desfase, decidir tarde
#      son tres anios mas de camiones a 8.16 USD/m3. El resultado de construir en
#      2027 puede sobrevivir —y entonces es mas fuerte— o abrirse en un rango de
#      fechas segun el escenario.
#
#      El estado built_desalacion_completa trae la capacidad COMPROMETIDA, no la
#      disponible: con la disponible la red no sabe que ya tiene una planta en obra
#      y la volveria a pedir seis decisiones seguidas.
#
#      La tanda larga del 24/11 que se mato al 45% esta en
#      _larga_sin_desfase_parcial_450 y NO es comparable con estas.
#
#   6. TOPE AL PRIMER COMPROMISO: 100 L/s (DPS_Q_INICIAL_MAX). La planta no nace
#      grande; de ahi crece hasta 300 pagando el fijo de campania mas el variable
#      del tramo nuevo. Es la estructura escalonada del diseno original —la chica
#      primero, despues la decision de cuando ampliar— impuesta como restriccion:
#      sin tope la politica compromete 300 L/s en 2027 y la pregunta de la
#      ampliacion no se llega a plantear.
#
#   7. El CAPEX por incrementos se cobra en resolucion de DECISION, no anual.
#      `_historia_anual` se queda con el maximo de cada anio, de modo que dos
#      ampliaciones en semestres distintos del mismo anio se fusionaban en una y
#      la segunda no pagaba su fijo. Medido en un caso de tres escalones: la
#      version anual cobraba 2 de 3 y subestimaba el CAPEX en 0.82 MUSD.
#
#   8. ESPERA MINIMA entre campanias: 5 anios (DPS_ESPERA_MIN_AMP), contados desde
#      el COMPROMISO anterior. Sin ella la red compromete los primeros 100 L/s y
#      amplia en la decision siguiente —medido: a los 6 meses—, que no es una
#      secuencia de inversion sino una obra partida en dos. Con lead 3 y espera 5,
#      un compromiso en 2027 opera desde 2030 y el siguiente se puede comprometer
#      en 2032, con dos anios de operacion a la vista.
#
#   OBRAS EVALUADAS: solo act_acuerdo y act_desalacion_completa. El pozo nuevo
#   (act_nuevo_pozo_a_5km) y la desaladora chica del catalogo quedan en cero en
#   todas las decisiones: `actos` nace con todas las acciones en 0 y solo los
#   levers se escriben. El pozo costero del DOH aparece en el orden de merito del
#   cierre pero su disponibilidad sale de q_nuevo_pozo, que es 0, asi que no
#   entrega nada.
#
# ESTA ES LA TANDA CORTA. 200 evaluaciones con poblacion 20 son diez
# generaciones de NSGA-II; con poblacion 50 serian tres, y como la poblacion
# inicial ya trae capacidades variadas por azar, no se distinguiria la busqueda
# del ruido. Lo que hay que ver aqui es si el frente CONVERGE a la banda
# 0.10-0.15 que predice la enumeracion, no si arranca variado.
#
# Uso:   .\lanzar_dps_capacidad.ps1                      # corta: 200 evals
#        .\lanzar_dps_capacidad.ps1 -Evaluations 1000 -Population 50   # larga
param(
    [int]$Evaluations = 200,
    [int]$Seeds = 3,
    [int]$Population = 20,
    [switch]$Serie,
    # -Asignada: un indice por accion (el corto gobierna el Acuerdo, el largo la
    # obra), que es el diseno del punto 3 de la minuta. Sin el switch la red es
    # MIXTA y cada observable informa las dos decisiones. Sale a otro directorio
    # para no pisar la corrida mixta, y deja fuera el control: con un solo
    # observable climatico no hay dos indices que repartir.
    [switch]$Asignada
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = if ($Asignada) { "$dps\runs_weap\asignada" } else { "$dps\runs_weap\capacidad" }
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

# El ensamble tiene que ser IDENTICO al de las tandas anteriores: es el
# denominador de todos los objetivos.
$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'
$env:DPS_TORCH_THREADS  = '1'
# Lo nuevo.
$env:DPS_CAP_CONTINUA   = '1'
$env:DPS_CAPEX_FORMA    = 'afin'     # fijo + proporcional; 'potencia' para sensibilidad
Remove-Item Env:\DPS_CAPEX_LEGADO -ErrorAction SilentlyContinue
$env:DPS_ESTADO_SEPARADO = if ($Asignada) { '1' } else { '0' }

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_capacidad.txt" -Append | Out-Host
}

$levers = @('act_acuerdo', 'act_desalacion_completa')
$variantes = @(
    @{ n = 'control_spi12'; est = @('spi_12', 'built_desalacion_completa') },
    @{ n = 'tipo2_spi24';   est = @('spi_12', 'spi_24', 'built_desalacion_completa') },
    @{ n = 'tipo3_pozos';   est = @('spi_12', 'bsat_prom', 'built_desalacion_completa') }
)
if ($Asignada) {
    # El control queda fuera: su unico observable climatico es el corto, de modo
    # que asignarlo al Acuerdo dejaria la obra sin senal exogena y la politica
    # degeneraria en un calendario fijo. dps_restringido aborta si se intenta.
    $variantes = $variantes | Where-Object { $_.n -ne 'control_spi12' }
}

# Medido en la tanda del 21/11: 40 s por evaluacion con nueve procesos
# compitiendo por doce nucleos (24.5 s con un proceso solo).
$horas = [math]::Round($Evaluations * 40.0 / 3600, 1)
Log "$(if ($Asignada) {'ASIGNADA (un indice por accion)'} else {'MIXTA (red totalmente conectada)'}) | $($variantes.Count) variantes x $Seeds semillas x $Evaluations evaluaciones"
Log "poblacion $Population  ->  $([math]::Round($Evaluations / $Population,1)) generaciones"
Log "estimado: ~$horas h en paralelo"

function Lanzar($v) {
    $p = @()
    foreach ($sd in 0..($Seeds - 1) | ForEach-Object { 42 + $_ }) {
        $p += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
            -ArgumentList (@('weap_dps\dps_restringido.py', '--levers') + $levers +
                @('--estado') + $v.est + @(
                '--modo', 'movil', '--lam', '1.4', '--periodo', '26',
                '--evaluations', "$Evaluations", '--population', "$Population",
                '--seed', "$sd", '--checkpoint_every', '50',
                '--output', "$out\$($v.n)_seed$sd.dat")) `
            -RedirectStandardOutput "$out\$($v.n)_seed$sd.out" `
            -RedirectStandardError  "$out\$($v.n)_seed$sd.log"
        Start-Sleep -Seconds 5
    }
    return $p
}

if ($Serie) {
    foreach ($v in $variantes) {
        Log "variante $($v.n): estado = $($v.est -join ', ')"
        (Lanzar $v) | Wait-Process
    }
} else {
    $n = $Seeds * $variantes.Count
    Log "PARALELO: $n procesos a la vez"
    $todos = @()
    foreach ($v in $variantes) {
        Log "lanzando $($v.n): estado = $($v.est -join ', ')"
        $todos += Lanzar $v
    }
    $todos | Wait-Process
}
foreach ($v in $variantes) {
    $h = (Get-ChildItem "$out\$($v.n)_seed*.dat" -ErrorAction SilentlyContinue).Count
    Log "$($v.n): $h de $Seeds semillas con frente"
}
Log "TANDA DE CAPACIDAD COMPLETA"
