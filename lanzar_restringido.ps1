param([ValidateSet('historica', 'movil')] [string]$modo = 'historica',
      [switch]$EsperarLibre)

# DPS restringido: red de politica que ve SOLO el SPI12 y las banderas de obra
# construida, controlando el Acuerdo y la desaladora completa.
#
# Cinco semillas, igual que el frente h512. NO son dos: la convergencia del frente
# completo se reporto con el coeficiente de variacion del hipervolumen entre CINCO
# semillas independientes, y bajar el estandar justo en el experimento que sostiene
# el resultado negativo lo deja indefendible. Ademas corren una por nucleo, de modo
# que cinco no cuestan mas tiempo de reloj que dos.
#
# -modo movil reajusta la gamma del SPI12 en 2030/2040/2050 con los 30 anios
# previos. Con -EsperarLibre el script espera a que no quede ninguna corrida de
# dps_restringido viva antes de lanzar, para encadenar las dos ramas sin que se
# peleen los nucleos.
#
# Se lanza por el Programador de tareas y no desde la sesion de Claude: el teardown
# de la aplicacion mata el arbol de procesos y ya se perdieron dos entrenamientos asi.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\restringido"
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

if ($EsperarLibre) {
    while (@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
             Where-Object { $_.CommandLine -match 'dps_restringido' }).Count -gt 0) {
        Start-Sleep -Seconds 120
    }
    "libre $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
        Out-File "$out\espera_$modo.txt" -Encoding utf8
}

$env:DPS_DATA_DIR = ''          # h512 completo por defecto
$env:DPS_CIERRE   = '1'
$suf = if ($modo -eq 'movil') { '_movil' } else { '' }

# Los .log anteriores se conservan: la redireccion los truncaria.
Get-ChildItem "$out\acu_completa${suf}_seed*.log", "$out\acu_completa${suf}_seed*.out" `
    -ErrorAction SilentlyContinue | Where-Object Length -gt 0 | ForEach-Object {
        Move-Item $_.FullName "$($_.FullName).$($_.LastWriteTime.ToString('yyyyMMdd_HHmm'))" -Force
    }

$procs = @()
foreach ($sd in 42, 43, 44, 45, 46) {
    $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
        -ArgumentList @(
            'weap_dps\dps_restringido.py',
            '--levers', 'act_acuerdo', 'act_desalacion_completa',
            '--modo', $modo,
            '--evaluations', '1000', '--population', '50',
            '--seed', "$sd", '--lam', '1.0', '--checkpoint_every', '100',
            '--output', "$out\acu_completa${suf}_seed$sd.dat") `
        -RedirectStandardOutput "$out\acu_completa${suf}_seed$sd.out" `
        -RedirectStandardError  "$out\acu_completa${suf}_seed$sd.log"
    Start-Sleep -Seconds 5
}
"lanzadas 5 semillas ($modo) $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_$modo.txt" -Encoding utf8
$procs | Wait-Process
"terminadas $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\estado_$modo.txt" -Append -Encoding utf8
