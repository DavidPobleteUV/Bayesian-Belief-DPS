# Lanzador de la envolvente monotona (schtasks limita /TR a 261 caracteres).
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$log = "$dps\results\experimento_planta_acotada\logs\envolvente.log"
& "$dps\venv_DPS\Scripts\python.exe" -I "$dps\envolvente_monotona.py" *> $log
