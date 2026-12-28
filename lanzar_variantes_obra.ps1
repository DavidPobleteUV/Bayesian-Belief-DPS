# LAS VARIANTES DE OBRA Y SENSIBILIDADES, encadenadas en UNA tarea.
#
# ─── QUE CORRE ─────────────────────────────────────────────────────────────
# Nueve corridas de 121 celdas (la rejilla es el producto cartesiano de las dos
# grillas de 11 umbrales), de las cuales UNA ya esta hecha:
#
#   lanzar_decreto_casos.ps1   obra_bsat_fija    obs: bsat     ref: fija
#                              obra_bsat_movil   obs: bsat     ref: movil
#                              obra_spi48_fija   obs: spi_48   ref: fija   <- YA ESTA
#                              obra_spi48_movil  obs: spi_48   ref: movil
#   lanzar_sgi_combinado.ps1   obra_sgi          obs: sgi
#                              obra_spi48_o_sgi  obs: min(spi_48, sgi)
#   lanzar_capex_caro.ps1      sens_capex2500_spi48        CAPEX 2500/1875
#                              sens_capex2500_spi48_o_sgi  CAPEX 2500/1875
#   lanzar_sensibilidades.ps1  sens_area100                DPS_SOW_AREA=1.0
#
# `obra_spi48_fija.npz` se copio de `obra_spi48_fija_decretado.npz` y la guarda
# de `lanzar_decreto_casos.ps1` lo salta, asi que son 8 corridas efectivas.
#
# ─── POR QUE ENCADENADAS Y NO EN PARALELO ──────────────────────────────────
# Cada lanzador ya reparte sus celdas entre $Workers procesos, de modo que el
# paralelismo esta DENTRO de la corrida y no entre lanzadores. Correr dos a la vez
# solo los haria competir por los mismos nucleos y, peor, los cuatro escriben
# variables de entorno distintas en el MISMO proceso de PowerShell: el CAPEX de
# 2500 de `capex_caro` o el area 1.0 de `sensibilidades` contaminarian a los otros.
# De ahi un `Start-Process -Wait` por lanzador, cada uno en su propio proceso con
# su propio entorno.
#
# ─── NO SE LANZA DESDE LA SESION DE CLAUDE ─────────────────────────────────
# El teardown de la aplicacion mata el arbol de procesos y ya se perdieron dos
# entrenamientos asi. Va por tarea del Programador (-RegistrarTarea). Al
# desconectar el RDP se usa `tscon`.
#
# ─── COSTO, MEDIDO ─────────────────────────────────────────────────────────
# De los 8 casos de anoche: 84 min por superficie de 410 celdas con 2 workers,
# o sea 12.3 s por celda. Una corrida de 121 celdas cuesta ~25 min a 2 workers y
# ~10 min a 5. Las 8 restantes: ~3.3 h a 2 workers, ~1.3 h a 5.
#
# Uso:  .\lanzar_variantes_obra.ps1 -RegistrarTarea   # crea la tarea
#       .\lanzar_variantes_obra.ps1 -SoloListar       # dice que correria y sale
#       .\lanzar_variantes_obra.ps1                   # corre aqui (se pierde al cerrar)
param(
    [int]$Workers = 5,
    [switch]$SoloListar,
    [switch]$RegistrarTarea,
    [switch]$Rehacer
)
$ErrorActionPreference = 'Continue'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$out = "$dps\results\experimento_decreto"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null
Set-Location $dps

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\logs\serie_variantes_obra.txt" -Append | Out-Host
}

# El orden importa poco para el resultado, pero este pone primero lo que falta
# del eje principal del experimento (las referencias fija/movil) y deja las
# sensibilidades al final, que son las que se pueden sacrificar si hay que cortar.
$pasos = @(
    @{ n = 'decreto_casos';  s = 'lanzar_decreto_casos.ps1'
       o = @('obra_bsat_fija', 'obra_bsat_movil', 'obra_spi48_fija', 'obra_spi48_movil')
       extra = @('-SinVerificar'); acepta_rehacer = $true }
    @{ n = 'sgi_combinado';  s = 'lanzar_sgi_combinado.ps1'
       o = @('obra_sgi', 'obra_spi48_o_sgi'); extra = @() }
    @{ n = 'capex_caro';     s = 'lanzar_capex_caro.ps1'
       o = @('sens_capex2500_spi48', 'sens_capex2500_spi48_o_sgi'); extra = @() }
    @{ n = 'sensibilidades'; s = 'lanzar_sensibilidades.ps1'
       o = @('sens_area100'); extra = @() }
)

$faltan = 0
Log "================================================================"
Log "VARIANTES DE OBRA Y SENSIBILIDADES   workers: $Workers"
foreach ($p in $pasos) {
    $hechos = @($p.o | Where-Object { Test-Path "$out\$_.npz" })
    $pend   = @($p.o | Where-Object { -not (Test-Path "$out\$_.npz") })
    if ($Rehacer) { $pend = $p.o; $hechos = @() }
    $faltan += $pend.Count
    Log "$($p.n): $($pend.Count) por correr$(if ($hechos) { ", $($hechos.Count) ya hecho(s): $($hechos -join ', ')" })"
}
$min = [math]::Round($faltan * 121 * 12.3 / $Workers / 60, 0)
Log "total: $faltan corridas, ~$min min estimados a $Workers workers"
Log "================================================================"

if ($SoloListar) { Log "solo listado, no se lanza nada"; exit 0 }

# ─── TAREA PROGRAMADA ──────────────────────────────────────────────────────
if ($RegistrarTarea) {
    $arg = "-NoProfile -ExecutionPolicy Bypass -File `"$dps\lanzar_variantes_obra.ps1`" " +
           "-Workers $Workers" + $(if ($Rehacer) { ' -Rehacer' } else { '' })
    $acc = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg `
        -WorkingDirectory $dps
    $cfg = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::FromHours(12)) `
        -StartWhenAvailable
    Register-ScheduledTask -TaskName 'Variantes_obra' -Action $acc -Settings $cfg `
        -Description "Variantes de obra y sensibilidades, Acuerdo decretado 1000+200" `
        -Force | Out-Null
    Log "tarea 'Variantes_obra' registrada. Para arrancarla:"
    Log "   Start-ScheduledTask -TaskName 'Variantes_obra'"
    Log "Para seguirla:  Get-Content '$out\logs\serie_variantes_obra.txt' -Tail 5 -Wait"
    exit 0
}

# ─── CORRER ────────────────────────────────────────────────────────────────
# Un proceso por lanzador: cada uno fija variables de entorno distintas (el CAPEX
# de 2500, el area 1.0) y compartir el proceso las mezclaria entre corridas.
$ok = 0
foreach ($p in $pasos) {
    $t0 = Get-Date
    Log "---- $($p.n) ----"
    # -Rehacer SOLO va a decreto_casos: es el unico con guarda de "ya existe", y
    # los otros tres no declaran ese parametro, asi que pasarselo los haria fallar
    # con "A parameter cannot be found that matches parameter name 'Rehacer'".
    # Los tres sin guarda recalculan siempre, de modo que no lo necesitan.
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$dps\$($p.s)",
           '-Workers', "$Workers") + $p.extra +
         $(if ($Rehacer -and $p.acepta_rehacer) { @('-Rehacer') } else { @() })
    $pr = Start-Process -FilePath 'powershell.exe' -ArgumentList $a `
        -WorkingDirectory $dps -NoNewWindow -Wait -PassThru
    $m = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    $hechos = @($p.o | Where-Object { Test-Path "$out\$_.npz" })
    if ($hechos.Count -eq $p.o.Count) {
        Log "$($p.n) OK en $m min ($($hechos.Count)/$($p.o.Count) npz)"
        $ok++
    } else {
        $falta = @($p.o | Where-Object { -not (Test-Path "$out\$_.npz") })
        Log "$($p.n) INCOMPLETO en $m min (salida $($pr.ExitCode)): falta $($falta -join ', ')"
    }
}
Log "COMPLETO: $ok de $($pasos.Count) pasos"
if ($ok -eq $pasos.Count) {
    Log "Ahora las figuras:  python weap_dps\figura_experimento_decreto.py"
}
