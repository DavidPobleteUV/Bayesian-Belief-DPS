# CASO 1 (el Acuerdo y la desaladora dependen SOLO del SPI12) con las DOS
# referencias de estandarizacion del indice. Es la tanda del 26/11.
#
# LA PREGUNTA. El SPI es una anomalia: dice cuanto llueve respecto de una
# distribucion de referencia. Cual referencia no es un detalle tecnico, es una
# decision de politica publica:
#
#   FIJA      gamma ajustada al registro 1989-2020 y nunca mas tocada. Un clima
#             que se seca de forma permanente da SPI cronicamente negativo: el
#             indice "recuerda" el clima viejo y sigue declarando sequia.
#             (--modo historica)
#
#   MOVIL     gamma reajustada en 2030, 2040 y 2050 con los 30 anios previos de
#             ESE mundo. La sequia permanente se vuelve la nueva normalidad y el
#             indice deja de declararla. (--modo movil)
#
# El caso 1 es el aislamiento limpio porque `spi_12` es el UNICO observable
# climatico del estado (el otro es `built_desalacion_completa`, que es memoria
# de la propia decision). Cualquier diferencia entre las dos ramas es atribuible
# a la re-estandarizacion y a nada mas. Con spi_24 o bsat_prom en el estado la
# politica tiene por donde compensar y la comparacion se ensucia.
#
# QUE CAMBIA RESPECTO DE `lanzar_dps_demanda.ps1`:
#
#   · EL PRESUPUESTO DE MUNDOS SE GASTA EN CLIMA, NO EN DEMANDA. Doce mundos
#     igual que antes, pero ahora son DOCE CLIMAS (`gcm_seq` = las 8 GCM mas las
#     4 sequias sinteticas de 10 anios) con la poblacion FIJA en una tasa. La
#     tanda anterior gastaba ese mismo presupuesto en 4 climas x 3 tasas, y eso
#     no podia generar adaptacion: `spi_12` es el unico observable del estado y
#     NO ve la demanda, asi que el ano de compromiso salia identico en las tres
#     tasas dentro de cada clima. El eje de demanda ensanchaba el ensamble sin
#     darle nada nuevo a la politica que observar.
#
#     Las 8 GCM cubren el rango de MEDIAS (130 a 234 mm/anio) pero su peor
#     decada no baja del 60% de su propia media; las 4 sinteticas bajan al
#     18-48%. Un indice de sequia no puede demostrar su valor en mundos sin
#     sequias graves que detectar, de modo que para comparar DOS referencias de
#     estandarizacion hacen falta las dos cosas: rango de medias y rango de
#     persistencia.
#
#   · LA TASA DE POBLACION VA EN 0.5%. Es la unica del rango util donde el
#     umbral de falla cae DENTRO del ensamble (J52 de 0.08 a 0.17): al 1% todos
#     los mundos fallan y al 2% el CV entre mundos se desploma de 34% a 6%, es
#     decir la demanda determinista ahoga la senal climatica. Como esta tanda
#     existe para VER variabilidad climatica, la tasa que la conserva es la que
#     corresponde.
#
#   · UNA SOLA VARIANTE de estado (control_spi12), con dos modos. Son 6
#     procesos (2 modos x 3 semillas), no 9.
#
# QUE NO CAMBIA: el area de riego sigue en 0.85 del valor historico
# (`DPS_SOW_AREA`, el valor por omision). Es deliberado, no arrastre. Para la
# comparacion contra area = 1.0 esta el parametro -Area.
#
# Uso:   .\lanzar_dps_spi_ref.ps1                                  # 1000 evals, ~12.5 h
#        .\lanzar_dps_spi_ref.ps1 -Evaluations 20 -Population 10 -Seeds 1   # humo
#        .\lanzar_dps_spi_ref.ps1 -Area 1.0 -OutDir ...\spi_ref_area100
param(
    [int]$Evaluations = 1000,
    [int]$Seeds = 3,
    [int]$Population = 50,
    [switch]$Serie,
    # gcm_seq = 12 climas (8 GCM + 4 sequias sinteticas). Ver el encabezado.
    [string]$ClimateSet = 'gcm_seq',
    # UNA tasa: el presupuesto de mundos se gasta en clima. Ver el encabezado.
    [string]$PopSet = '0.005',
    # Multiplicador del area de riego. 0.85 es el valor por omision del modelo.
    [double]$Area = 0.85,
    [string]$OutDir = ''
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = if ($OutDir) { $OutDir } else { "$dps\runs_weap\spi_ref" }
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

$env:DPS_CIERRE         = '1'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_BSAT           = '1'
$env:DPS_TORCH_THREADS  = '1'
$env:DPS_CAP_CONTINUA   = '1'
$env:DPS_CAPEX_FORMA    = 'afin'
$env:DPS_ESTADO_SEPARADO = '0'
Remove-Item Env:\DPS_CAPEX_LEGADO -ErrorAction SilentlyContinue
$env:DPS_CLIMATE_SET    = $ClimateSet
$env:DPS_SOW_POP_SET    = $PopSet
$env:DPS_SOW_AREA       = "$Area"

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_spi_ref.txt" -Append | Out-Host
}

# VERIFICACION antes de gastar horas: el ensamble, el area y la tarifa. Un
# PopSet en porcentaje en vez de fraccion, o un area que no viajo por el
# entorno, abortan aca y no a las tres horas.
$chk = & $py -c @"
import os, sys
sys.path.insert(0, r'$dps')
from weap_dps.config_weap import (DPS_CLIMATE_RUNS, SOW_POP_RATES,
                                  SOW_SOLO_CLIMA_AREA, OBJECTIVE_NAMES,
                                  ACUERDO_TARIFA_AGRICULTOR)
print(f'climas={len(DPS_CLIMATE_RUNS)} {DPS_CLIMATE_RUNS}')
print('tasas=' + ','.join(f'{t:.1%}' for t in SOW_POP_RATES))
print(f'mundos={len(DPS_CLIMATE_RUNS)*len(SOW_POP_RATES)}')
print(f'area={SOW_SOLO_CLIMA_AREA:.2f}')
print(f'objetivos={len(OBJECTIVE_NAMES)} tarifa={ACUERDO_TARIFA_AGRICULTOR:.0f}')
"@ 2>&1
if ($LASTEXITCODE -ne 0) { Log "ABORTA: la configuracion no carga`n$chk"; exit 1 }
$chk | ForEach-Object { Log "  cfg $_" }
$mundos = [int](($chk | Select-String '^mundos=').Line -replace 'mundos=', '')
if ($mundos -lt 4) { Log "ABORTA: solo $mundos mundos"; exit 1 }
$areaChk = [double](($chk | Select-String '^area=').Line -replace 'area=', '')
if ([math]::Abs($areaChk - $Area) -gt 1e-6) {
    Log "ABORTA: pedi area=$Area y la config trae $areaChk"; exit 1
}

$levers = @('act_acuerdo', 'act_desalacion_completa')
$estado = @('spi_12', 'built_desalacion_completa')
# `historica` = gamma fija 1989-2020. `movil` = reajustada en 2030/2040/2050.
$modos = @(@{ n = 'fija'; m = 'historica' }, @{ n = 'movil'; m = 'movil' })

$horas = [math]::Round($Evaluations * $mundos * 3.4 / 3600, 1)
Log "CASO 1 | 2 referencias de SPI x $Seeds semillas x $Evaluations evaluaciones"
Log "ensamble: $ClimateSet x poblacion [$PopSet] x area $Area = $mundos mundos"
Log "estado: $($estado -join ', ')  | levers: $($levers -join ', ')"
Log "poblacion $Population -> $([math]::Round($Evaluations/$Population,1)) generaciones | estimado ~$horas h"

function Lanzar($v) {
    $p = @()
    foreach ($sd in 0..($Seeds - 1) | ForEach-Object { 42 + $_ }) {
        $p += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
            -ArgumentList (@('weap_dps\dps_restringido.py', '--levers') + $levers +
                @('--estado') + $estado + @(
                '--modo', $v.m, '--lam', '1.4', '--periodo', '26',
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
    foreach ($v in $modos) {
        Log "referencia $($v.n) (--modo $($v.m))"
        (Lanzar $v) | Wait-Process
    }
} else {
    Log "PARALELO: $($Seeds * $modos.Count) procesos a la vez"
    $todos = @()
    foreach ($v in $modos) {
        Log "lanzando referencia $($v.n) (--modo $($v.m))"
        $todos += Lanzar $v
    }
    $todos | Wait-Process
}
foreach ($v in $modos) {
    $h = (Get-ChildItem "$out\$($v.n)_seed*.dat" -ErrorAction SilentlyContinue).Count
    Log "$($v.n): $h de $Seeds semillas con frente"
}
Log "TANDA DE REFERENCIA DEL SPI COMPLETA"
