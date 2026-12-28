# Lanzador de la reparacion a monotonia. Existe solo porque schtasks limita
# /TR a 261 caracteres y la linea con redireccion no cabe.
$dps = 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS'
$log = "$dps\results\experimento_planta_acotada\logs\reparar.log"
& "$dps\venv_DPS\Scripts\python.exe" -I "$dps\reparar_monotona.py" *> $log
