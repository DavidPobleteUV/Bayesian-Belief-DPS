# DPS con el CRECIMIENTO POBLACIONAL como eje de incertidumbre, mas la
# contabilidad corregida del Acuerdo y el objetivo J7 de Trabajo Agricola.
#
# Es la tanda del 25/11. Hereda TODO lo de lanzar_dps_capacidad.ps1 (capacidad
# continua, CAPEX afin, desfase de construccion de 3 anios, tope de 100 L/s al
# primer compromiso, espera minima de 5 anios entre campanias, CAPEX por
# incrementos en resolucion de decision) y cambia tres cosas. Los frentes de
# `runs_weap\capacidad` NO son comparables con estos: cambia el ensamble Y cambia
# J3.
#
#   1. CRECIMIENTO POBLACIONAL COMO EJE. Hasta ahora `DPS_SOW_SOLO_CLIMA=1`
#      dejaba la poblacion fija en 2% anual en los doce mundos. En 33 anios eso
#      es 1.02^33 = 1.92 —la demanda de agua potable casi se duplica— con la
#      MISMA trayectoria en el mundo mas seco y en el mas humedo, de modo que
#      ningun clima evitaba tener que construir y la decision "esperar o
#      construir" no existia: el optimizador comprometia capacidad en 2027 en 71
#      de 72 trayectorias y la prueba de adaptacion dio resultado negativo en las
#      tres semillas.
#
#      Medido sobre el caso base de no hacer nada: el umbral de falla (10% de
#      deficit sobre demanda) cae DENTRO del rango del ensamble solo al 0.5% de
#      crecimiento (J52 de 0.08 a 0.17); al 1% todos los mundos fallan (0.21 a
#      0.25) y al 2% fallan de 0.41 a 0.52. El CV entre mundos cae de 34% a 6%:
#      la demanda determinista ahogaba la senal climatica.
#
#      El ensamble pasa a ser el PRODUCTO climas x tasas. Con 4 climas y 3 tasas
#      quedan 12 mundos, los mismos que antes, asi que el costo por evaluacion no
#      cambia y los tiempos del lanzador anterior siguen valiendo.
#
#   2. EL PAGO DEL ACUERDO SE ACREDITA EN J3. El acuerdo transfiere agua de riego
#      a agua potable: el predio pierde produccion y recibe 1200 CLP/m3. J4
#      facturaba el total (1500 = 1200 + 300 de transaccion) pero el pago no se
#      acreditaba en ningun objetivo, asi que el optimizador veia el Acuerdo
#      penalizado DOS VECES y lo trataba como dominado (r(J3, uso del Acuerdo) =
#      -0.975 sobre el frente anterior). Como el instrumento es VOLUNTARIO, la
#      metrica que decide la adhesion del predio tiene que ser la misma que entra
#      en la optimizacion.
#
#      La tarifa bajo de 1500 a 1200 CLP/m3. El costo de oportunidad que calcula
#      el modelo es ~1040, asi que 1200 es el valor mas bajo que deja al
#      agricultor mediano sin perder (razon pago/perdida 1.15, 78% de casos con
#      balance positivo). Con 1000 el predio PIERDE en la mediana.
#
#   3. J7 TRABAJO AGRICOLA, como DIAGNOSTICO. Produccion fisica x 2.268 jornadas
#      por tonelada corta (2.5 por tonelada metrica, Poblete et al. 2025). Sin el
#      precio en la cadena, de modo que J3 se mueve con el precio del palto y J7
#      no. El dinero del Acuerdo compensa al propietario pero no emplea a nadie:
#      J3 sube y J7 baja. Verificado: J7 cae 26% al ceder agua (5380 -> 3996
#      jornadas/anio en el mundo mas seco).
#
#      NO entra en la optimizacion (como J1 y J6). Consecuencia que hay que tener
#      presente al leer el frente: nada en la busqueda se opone a usar el
#      Acuerdo, asi que es esperable que casi toda politica lo use y que J7 quede
#      poco disperso. Si resulta que no discrimina nada, el paso siguiente es
#      optimizarlo (6 objetivos), con el costo conocido de perder poder
#      discriminante en el rango de Pareto.
#
# Uso:   .\lanzar_dps_demanda.ps1                                  # corta, 200 evals
#        .\lanzar_dps_demanda.ps1 -Evaluations 1000 -Population 50  # larga, ~11 h
#        .\lanzar_dps_demanda.ps1 -ClimateSet gcm4h                 # con el clima humedo
param(
    [int]$Evaluations = 200,
    [int]$Seeds = 3,
    [int]$Population = 20,
    [switch]$Serie,
    [switch]$Asignada,
    # Conjunto climatico. gcm4 = 4 GCM que cubren rango de medias y de
    # persistencia. Ver config_weap para la composicion de cada uno.
    [string]$ClimateSet = 'gcm4',
    # Tasas de crecimiento poblacional, en fraccion anual. Vacio = una sola tasa
    # (el comportamiento anterior, 2%).
    [string]$PopSet = '0.005,0.010,0.015',
    [string]$OutDir = ''
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$sub = if ($Asignada) { 'demanda_asignada' } else { 'demanda' }
$out = if ($OutDir) { $OutDir } else { "$dps\runs_weap\$sub" }
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

$env:DPS_CIERRE         = '1'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'
$env:DPS_TORCH_THREADS  = '1'
$env:DPS_CAP_CONTINUA   = '1'
$env:DPS_CAPEX_FORMA    = 'afin'
Remove-Item Env:\DPS_CAPEX_LEGADO -ErrorAction SilentlyContinue
# Lo nuevo de esta tanda.
$env:DPS_CLIMATE_SET    = $ClimateSet
if ($PopSet) { $env:DPS_SOW_POP_SET = $PopSet }
else { Remove-Item Env:\DPS_SOW_POP_SET -ErrorAction SilentlyContinue }
$env:DPS_ESTADO_SEPARADO = if ($Asignada) { '1' } else { '0' }

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_demanda.txt" -Append | Out-Host
}

# VERIFICACION DEL ENSAMBLE antes de gastar horas. Un conjunto climatico mal
# escrito o un PopSet en porcentaje en vez de fraccion aborta aca, no a las tres
# horas con nueve procesos ya lanzados y los .dat a medio escribir.
$chk = & $py -c @"
import os, sys
sys.path.insert(0, r'$dps')
from weap_dps.config_weap import (DPS_CLIMATE_RUNS, SOW_POP_RATES,
                                  SOW_SOLO_CLIMA_POP, OBJECTIVE_NAMES,
                                  ACUERDO_TARIFA_AGRICULTOR, JORNADAS_POR_SHORT_TON)
tasas = SOW_POP_RATES or [SOW_SOLO_CLIMA_POP]
print(f'climas={len(DPS_CLIMATE_RUNS)} {DPS_CLIMATE_RUNS}')
print('tasas=' + ','.join(f'{t:.1%}' for t in tasas))
print(f'mundos={len(DPS_CLIMATE_RUNS)*len(tasas)}')
print(f'objetivos={len(OBJECTIVE_NAMES)} ultimo={OBJECTIVE_NAMES[-1]}')
print(f'tarifa={ACUERDO_TARIFA_AGRICULTOR:.0f} jornadas_ton={JORNADAS_POR_SHORT_TON:.4f}')
"@ 2>&1
if ($LASTEXITCODE -ne 0) { Log "ABORTA: la configuracion no carga`n$chk"; exit 1 }
$chk | ForEach-Object { Log "  cfg $_" }
$mundos = [int](($chk | Select-String '^mundos=').Line -replace 'mundos=', '')
if ($mundos -lt 4) { Log "ABORTA: solo $mundos mundos en el ensamble"; exit 1 }

$levers = @('act_acuerdo', 'act_desalacion_completa')
$variantes = @(
    @{ n = 'control_spi12'; est = @('spi_12', 'built_desalacion_completa') },
    @{ n = 'tipo2_spi24';   est = @('spi_12', 'spi_24', 'built_desalacion_completa') },
    @{ n = 'tipo3_pozos';   est = @('spi_12', 'bsat_prom', 'built_desalacion_completa') }
)
if ($Asignada) {
    $variantes = $variantes | Where-Object { $_.n -ne 'control_spi12' }
}

$horas = [math]::Round($Evaluations * 40.0 / 3600, 1)
Log "$(if ($Asignada) {'ASIGNADA'} else {'MIXTA'}) | $($variantes.Count) variantes x $Seeds semillas x $Evaluations evaluaciones"
Log "ensamble: $ClimateSet x poblacion [$PopSet] = $mundos mundos"
Log "poblacion $Population  ->  $([math]::Round($Evaluations / $Population,1)) generaciones | estimado ~$horas h"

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
    Log "PARALELO: $($Seeds * $variantes.Count) procesos a la vez"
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
Log "TANDA DE DEMANDA COMPLETA"
