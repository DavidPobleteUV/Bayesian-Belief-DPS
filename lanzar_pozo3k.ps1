# Continuacion de la variante Acuerdo + pozo 5 km: de 1.000 a 3.000 evaluaciones.
#
# Es la unica de las tres que NO convergio (CV del hipervolumen 5.1% contra 0.1% y
# 1.3% de las otras). Cinco busquedas independientes que no coinciden indican que a
# CADA UNA le falto presupuesto, no que falten semillas: agregar semillas daria una
# mejor estimacion del desacuerdo sin hacer converger a ninguna.
#
# Cada semilla continua SU propia corrida inyectando su frente anterior como
# poblacion inicial, de modo que las cinco siguen siendo independientes y el CV
# conserva su sentido. Sin esto, subir el presupuesto reiniciaria desde cero y
# tiraria las 1.000 evaluaciones ya hechas.
#
# La salida va a archivos NUEVOS: los de 1.000 se conservan para poder mostrar que
# el frente se movio (o que no) al triplicar el presupuesto.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\restringido"
Set-Location $dps

$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_DATA_DIR       = ''

$procs = @()
foreach ($sd in 42, 43, 44, 45, 46) {
    $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
        -ArgumentList @(
            'weap_dps\dps_restringido.py',
            '--levers', 'act_acuerdo', 'act_nuevo_pozo_a_5km',
            '--modo', 'historica', '--lam', '1.4',
            '--evaluations', '3000', '--population', '50',
            '--seed', "$sd", '--checkpoint_every', '100',
            '--desde', "$out\acu_pozo_seed$sd.dat", '--hechas', '1000',
            '--output', "$out\acu_pozo3k_seed$sd.dat") `
        -RedirectStandardOutput "$out\acu_pozo3k_seed$sd.out" `
        -RedirectStandardError  "$out\acu_pozo3k_seed$sd.log"
    Start-Sleep -Seconds 5
}
"lanzado pozo 3k $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_pozo3k.txt" -Encoding utf8
$procs | Wait-Process
"terminado $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_pozo3k.txt" -Append -Encoding utf8
