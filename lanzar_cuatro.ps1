# DPS restringido con TODAS las acciones: Acuerdo, desaladora costera, desaladora
# completa y pozo de 5 km. La red ve el SPI12 y las tres banderas de obra
# construida —4 entradas, 4 salidas, 76 pesos— contra los 42 de las variantes de
# a pares.
#
# Arranca con 2.000 evaluaciones y no con 1.000: con 42 parametros la variante del
# pozo no convergio con ese presupuesto (CV 5.1%), y aqui el espacio casi se dobla.
# Si el CV no baja del 5%, se CONTINUA con --desde en vez de reiniciar.
#
# Espera a que el disco quede libre: el pozo a 3.000 esta usando los cinco nucleos
# y quince procesos en doce nucleos se pelearian.
#
# NO se puede enumerar la regla equivalente para comparar: cuatro umbrales con 32
# valores son 163.840 celdas. El contrapunto de regla, si se quiere, es una grilla
# gruesa con el Acuerdo fijo en el umbral del decreto (ver el comentario al final).
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\restringido"
Set-Location $dps

while (@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
         Where-Object { $_.CommandLine -match 'dps_restringido' }).Count -gt 0) {
    Start-Sleep -Seconds 120
}

$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'
$env:DPS_SOW_SOLO_CLIMA = '1'
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_DATA_DIR       = ''

$lev = @('act_acuerdo', 'act_desalacion_costera',
         'act_desalacion_completa', 'act_nuevo_pozo_a_5km')
$procs = @()
foreach ($sd in 42, 43, 44, 45, 46) {
    $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
        -ArgumentList (@('weap_dps\dps_restringido.py', '--levers') + $lev + @(
            '--modo', 'historica', '--lam', '1.4',
            '--evaluations', '2000', '--population', '50',
            '--seed', "$sd", '--checkpoint_every', '100',
            '--output', "$out\cuatro_seed$sd.dat")) `
        -RedirectStandardOutput "$out\cuatro_seed$sd.out" `
        -RedirectStandardError  "$out\cuatro_seed$sd.log"
    Start-Sleep -Seconds 5
}
"lanzado cuatro levers $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_cuatro.txt" -Encoding utf8
$procs | Wait-Process
"terminado $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_cuatro.txt" -Append -Encoding utf8
