# Frente de Pareto: 5 semillas en paralelo con el h512 completo (0.5/0.5) y el
# cierre determinista.
#
# Se lanza como tarea programada de Windows y NO como hijo de la sesion de Claude:
# dos veces los entrenamientos murieron al cerrarse la aplicacion, porque el
# teardown mata el arbol de procesos. El Programador de tareas corre bajo su propio
# servicio y sobrevive.
#
# Cada semilla es de UN hilo (lo fija main_robust_weap antes de importar torch), de
# modo que las cinco caben en los 12 nucleos logicos. Medido: ~6 s por rollout con
# las cinco a la vez, o sea unos 7.5 dias para 4000 evaluaciones x 27 escenarios.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\robust"
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

# Modelo por defecto (h512 completo 0.5/0.5) y cierre determinista encendido.
$env:DPS_DATA_DIR = ''
$env:DPS_CIERRE   = '1'

# Los .log anteriores se conservan: la redireccion los truncaria, y son el unico
# registro de los checkpoints ya alcanzados. Se rotan con la fecha del corte.
Get-ChildItem "$out\pareto_h512_cierre_seed*.log", "$out\pareto_h512_cierre_seed*.out" `
    -ErrorAction SilentlyContinue | Where-Object Length -gt 0 | ForEach-Object {
        Move-Item $_.FullName "$($_.FullName).$($_.LastWriteTime.ToString('yyyyMMdd_HHmm'))" -Force
    }

$procs = @()
foreach ($sd in 42, 43, 44, 45, 46) {
    $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
        -ArgumentList @(
            'weap_dps\main_robust_weap.py',
            '--evaluations', '4000', '--population', '100',
            '--seed', "$sd", '--lam', '1.0',
            '--output', "$out\pareto_h512_cierre_seed$sd.dat",
            '--checkpoint_every', '200') `
        -RedirectStandardOutput "$out\pareto_h512_cierre_seed$sd.out" `
        -RedirectStandardError  "$out\pareto_h512_cierre_seed$sd.log"
    Start-Sleep -Seconds 5
}
"lanzadas 5 semillas $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\frente_estado.txt" -Encoding utf8
$procs | Wait-Process
"terminadas $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Out-File "$out\frente_estado.txt" -Append -Encoding utf8
