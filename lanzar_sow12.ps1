# Serie completa sobre el ensamble NUEVO: 12 climas, poblacion 2% y area -15%
# fijas, robustez por semi-desviacion superior con lambda 1.4.
#
# El ensamble es el denominador de todos los objetivos, asi que NADA de lo corrido
# sobre los 27 escenarios clima x poblacion x area es comparable con esto. Por eso
# la serie empieza por los barridos de la regla: son baratos y restablecen la linea
# de comparacion contra la cual se lee el DPS.
#
# Las tres variantes del DPS van EN SERIE y no en paralelo: cinco semillas cada una
# son quince procesos, y en doce nucleos se pelearian.
$ErrorActionPreference = 'Continue'
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$py  = "$dps\venv_DPS\Scripts\python.exe"
$out = "$dps\runs_weap\restringido"
New-Item -ItemType Directory -Force $out | Out-Null
Set-Location $dps

$env:DPS_CIERRE         = '1'
$env:DPS_CLIMATE_SET    = 'gcm_seq'      # 8 GCM + 4 sequias sinteticas severas
$env:DPS_SOW_SOLO_CLIMA = '1'            # un escenario por clima
$env:DPS_ROBUSTEZ       = 'semidesv'
$env:DPS_DATA_DIR       = ''

function Log($m) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" |
        Tee-Object -FilePath "$out\serie_sow12.txt" -Append | Out-Host
}

# ── 1. Linea de comparacion: la regla del decreto sobre el ensamble nuevo ──
foreach ($m in @('historica', 'movil')) {
    Log "barrido de umbral ($m)"
    & $py weap_dps\decreto_sequia.py --modo $m --indice spi_12 --duraciones 26 `
        --workers 5 --lam 1.4 --out "results\decreto_sow12_$m.npz"
}

# ── 2. DPS restringido: tres pares de levers, cinco semillas cada uno ──
$variantes = @(
    @{ n = 'acu_completa'; lev = @('act_acuerdo', 'act_desalacion_completa') },
    @{ n = 'acu_costera';  lev = @('act_acuerdo', 'act_desalacion_costera')  },
    @{ n = 'acu_pozo';     lev = @('act_acuerdo', 'act_nuevo_pozo_a_5km')    }
)
foreach ($v in $variantes) {
    Log "DPS restringido: $($v.n)"
    $procs = @()
    foreach ($sd in 42, 43, 44, 45, 46) {
        $procs += Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
            -ArgumentList (@('weap_dps\dps_restringido.py', '--levers') + $v.lev + @(
                '--modo', 'historica', '--lam', '1.4',
                '--evaluations', '1000', '--population', '50',
                '--seed', "$sd", '--checkpoint_every', '100',
                '--output', "$out\$($v.n)_seed$sd.dat")) `
            -RedirectStandardOutput "$out\$($v.n)_seed$sd.out" `
            -RedirectStandardError  "$out\$($v.n)_seed$sd.log"
        Start-Sleep -Seconds 5
    }
    $procs | Wait-Process
    Log "terminada $($v.n)"
}
Log "SERIE COMPLETA"
