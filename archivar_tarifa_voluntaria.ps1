# Aparta los resultados calculados con la tarifa VOLUNTARIA (1200 + 300 = 1500),
# que quedaron superados al pasar el Acuerdo a DECRETADO (1000 + 200 = 1200).
#
# NO BORRA. Mueve a results\experimento_decreto\_superado_tarifa_voluntaria\.
# El borrado va DESPUES de que las corridas nuevas existan y verifiquen, porque
# si algo falla a mitad de camino lo viejo es lo unico que queda. El comando de
# borrado lo imprime al final.
#
# QUE SE APARTA Y QUE NO. La tarifa entra en J4 (la cobra al operador) y en J3
# (la acredita al predio), de modo que queda superado todo resultado en el que el
# Acuerdo EFECTIVAMENTE se activa. Dos archivos NO dependen de la tarifa, porque
# en ellos el Acuerdo nunca entrega agua, y se quedan:
#
#   caso_cero_sin_acciones.csv   ninguna accion activa, no hay volumen cedido
#   verif_nunca_dispara.npz      umbral -5, el gatillo no se activa jamas
#
# Tambien se quedan leame.txt y logs\, que son el registro del experimento.
#
# Uso:  .\archivar_tarifa_voluntaria.ps1            # muestra que haria
#       .\archivar_tarifa_voluntaria.ps1 -Ejecutar  # lo mueve
param([switch]$Ejecutar, [string]$OutDir = '')
$ErrorActionPreference = 'Stop'

$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$out = if ($OutDir) { $OutDir } else { "$dps\results\experimento_decreto" }
$arc = "$out\_superado_tarifa_voluntaria"

if (-not (Test-Path $out)) { Write-Host "no existe $out"; exit 1 }

# Los que se QUEDAN, por nombre exacto.
#   los dos primeros   el Acuerdo nunca entrega agua, la tarifa no los toca
#   el tercero         YA esta calculado con la tarifa decretada: es el unico
#                      resultado vigente de la rejilla de obra, y de el salen la
#                      verificacion de que J2 y J7 no se mueven y la curva de J3
#                      monotona
$conservar = @('caso_cero_sin_acciones.csv', 'verif_nunca_dispara.npz',
               'obra_spi48_fija_decretado.npz',
               'leame.txt')

$mover = Get-ChildItem -Path $out -File |
    Where-Object { $conservar -notcontains $_.Name } |
    Where-Object { $_.Extension -in @('.npz', '.png', '.csv') }

if (-not $mover) { Write-Host "nada que apartar"; exit 0 }

Write-Host ""
Write-Host "SE APARTAN $($mover.Count) archivos ->  _superado_tarifa_voluntaria\"
$mover | ForEach-Object {
    Write-Host ("   {0,-42} {1,8:N0} KB" -f $_.Name, ($_.Length / 1KB))
}
Write-Host ""
Write-Host "SE QUEDAN (no dependen de la tarifa):"
Get-ChildItem -Path $out -File |
    Where-Object { $conservar -contains $_.Name } |
    ForEach-Object { Write-Host ("   {0}" -f $_.Name) }

if (-not $Ejecutar) {
    Write-Host ""
    Write-Host "Nada se movio. Para hacerlo:  .\archivar_tarifa_voluntaria.ps1 -Ejecutar"
    exit 0
}

New-Item -ItemType Directory -Force $arc | Out-Null
foreach ($f in $mover) {
    Move-Item -LiteralPath $f.FullName -Destination (Join-Path $arc $f.Name) -Force
}
Write-Host ""
Write-Host "$($mover.Count) archivos apartados en:"
Write-Host "  $arc"
Write-Host ""
Write-Host "Cuando las corridas nuevas esten verificadas, para borrarlos:"
Write-Host "  Remove-Item -Recurse -Force '$arc'"
