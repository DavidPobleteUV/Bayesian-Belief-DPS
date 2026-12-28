# DPS restringido con el Acuerdo como UNICO lever: la base de la escalera.
#
# Existe para que la comparacion entre opciones sea limpia. "Acuerdo solo" ya
# estaba como enumeracion de regla, pero ponerlo junto a las curvas de red haria
# que cada curva mezclara dos cosas —que levers tiene y de que clase de politica
# viene— y las diferencias dejarian de ser atribuibles a los levers. Con esto las
# cinco opciones son de la MISMA clase y lo unico que cambia es el catalogo.
#
# La red queda minima: una entrada (SPI12) y una salida. El Acuerdo no es
# infraestructura, asi que no lleva bandera `built`: es reversible y sin costo
# hundido. Son 25 pesos.
#
# Espera a que TERMINE la corrida de cuatro levers, y no solo a que el disco este
# libre: las dos esperaban la misma condicion y habrian arrancado juntas cuando el
# pozo terminara, peleandose los nucleos.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\restringido"
Set-Location $dps

$marca = "$out\estado_cuatro.txt"
while (-not ((Test-Path $marca) -and
             ((Get-Content $marca -Raw) -match 'terminado'))) {
    Start-Sleep -Seconds 120
}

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
            '--levers', 'act_acuerdo',
            '--modo', 'historica', '--lam', '1.4',
            '--evaluations', '1000', '--population', '50',
            '--seed', "$sd", '--checkpoint_every', '100',
            '--output', "$out\acuerdo_seed$sd.dat") `
        -RedirectStandardOutput "$out\acuerdo_seed$sd.out" `
        -RedirectStandardError  "$out\acuerdo_seed$sd.log"
    Start-Sleep -Seconds 5
}
"lanzado acuerdo solo $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_acuerdo.txt" -Encoding utf8
$procs | Wait-Process
"terminado $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_acuerdo.txt" -Append -Encoding utf8
