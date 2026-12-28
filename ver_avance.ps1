# Como va la serie DPS estructural. Solo LEE: no toca nada de la corrida.
#
# El progreso de NSGAII sale por stderr, de modo que vive en los .log y no en
# los .out. El tamano que muestra `Get-ChildItem` sale 0 mientras el archivo
# esta abierto —Windows no actualiza la entrada de directorio—, asi que hay que
# leer el contenido y no fiarse del largo.
param(
    [int]$Total = 1000,
    [string]$Dir = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\estructural'
)

$logs = Get-ChildItem "$Dir\*.log" -ErrorAction SilentlyContinue
if (-not $logs) { "Sin .log en $Dir"; exit }

$filas = foreach ($f in $logs) {
    $txt = Get-Content $f.FullName -ErrorAction SilentlyContinue
    $m = $txt | Select-String -Pattern 'NFE Complete: (\d+), Elapsed Time: (\S+)' |
         Select-Object -Last 1
    $fin = $txt | Select-String -Pattern 'Listo en ([\d.]+) min' | Select-Object -Last 1
    $err = $txt | Select-String -Pattern 'Traceback|SystemExit|CUDA|MemoryError' |
           Select-Object -Last 1
    $nfe = if ($m) { [int]$m.Matches[0].Groups[1].Value } else { 0 }
    # NSGA-II evalua la POBLACION INICIAL completa antes de imprimir su primera
    # linea de progreso, de modo que NFE queda en 0 durante los primeros ~50
    # evaluaciones. En esos minutos el unico indicador de vida es que el .log
    # siga creciendo: por eso se mide hace cuanto se escribio.
    $quieto = [math]::Round(((Get-Date) - $f.LastWriteTime).TotalMinutes, 1)
    $hrs = if ($m -and $nfe -gt 0) {
        $t = [TimeSpan]::Parse($m.Matches[0].Groups[2].Value.Split('.')[0])
        [math]::Round($t.TotalHours * ($Total - $nfe) / $nfe, 1)
    } else { $null }
    [PSCustomObject]@{
        Corrida  = $f.BaseName
        NFE      = $nfe
        Pct      = "{0,3:N0}%" -f (100 * $nfe / $Total)
        Faltan_h = if ($fin) { 'LISTA' } elseif ($hrs -ne $null) { $hrs } else { '-' }
        Quieto_min = $quieto
        Estado   = if ($fin) { 'terminada' }
                   elseif ($err) { 'ERROR: ' + $err.Line.Trim().Substring(0, [math]::Min(40, $err.Line.Trim().Length)) }
                   elseif ($quieto -gt 10) { 'SIN SENAL' }
                   elseif ($nfe -eq 0) { 'evaluando poblacion inicial' }
                   else { 'corriendo' }
    }
}

$filas | Sort-Object Corrida | Format-Table -AutoSize

# Solo los trabajadores REALES. El venv lanza cada uno a traves de un proceso
# puente de ~5 MB que no consume CPU: contarlos da el doble y hace creer que hay
# competencia por los nucleos donde no la hay.
$vivos = @(Get-Process python -ErrorAction SilentlyContinue |
           Where-Object { $_.WorkingSet64 -gt 100MB }).Count
$hechas = ($filas | Measure-Object NFE -Sum).Sum
$meta = $Total * $filas.Count
"trabajadores vivos: $vivos de $($filas.Count)  |  evaluaciones: $hechas / $meta " +
"($([math]::Round(100 * $hechas / $meta, 1))%)"
$pend = $filas | Where-Object { $_.Faltan_h -is [double] }
if ($pend) {
    "falta la mas lenta: ~$(($pend | Measure-Object Faltan_h -Maximum).Maximum) h"
}
