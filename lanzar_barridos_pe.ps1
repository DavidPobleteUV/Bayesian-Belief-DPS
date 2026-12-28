# Repite los dos barridos del Acuerdo guardando ademas los 7 objetivos en CADA
# escenario, no solo el agregado.
#
# El punto que se grafica es `media + 1.4 x semidesv` de las 12 filas por escenario:
# la incertidumbre climatica esta DENTRO del punto y hasta ahora no se podia
# mostrar. Con la matriz guardada se puede dibujar la nube de los 12 mundos
# alrededor del punto, ver como cambia su ancho a lo largo de la curva, y
# recalcular cualquier otra metrica de robustez sin repetir el barrido.
#
# Se lanza por el Programador de tareas: el teardown de la aplicacion mata el arbol
# de procesos, y dos intentos de lanzarlo en segundo plano murieron en eso.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
Set-Location $dps

$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_DATA_DIR       = ''

foreach ($m in 'historica', 'movil') {
    "$(Get-Date -Format 'HH:mm:ss')  barrido $m" |
        Out-File "$dps\runs_weap\restringido\estado_barridos_pe.txt" -Append -Encoding utf8
    & $py weap_dps\decreto_sequia.py --modo $m --indice spi_12 --duraciones 26 `
        --workers 5 --lam 1.4 --out "results\decreto_sow12_$m.npz"
}
"$(Get-Date -Format 'HH:mm:ss')  LISTO" |
    Out-File "$dps\runs_weap\restringido\estado_barridos_pe.txt" -Append -Encoding utf8
