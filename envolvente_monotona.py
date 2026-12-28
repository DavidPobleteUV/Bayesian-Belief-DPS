# -*- coding: utf-8 -*-
"""Envolvente monotona: quitar el borde de ABAJO sin tocar el de arriba.

LA IDEA, que es del usuario y es mejor que la reparacion de pesos: en vez de
anular pesos para forzar la monotonia —lo que tambien sube el umbral superior
y saca a la politica de su optimo— se deja la regla intacta y se le aplica su
ENVOLVENTE MONOTONA:

    pi_mono(s) = max  pi(s')   sobre los estados s' MAS HUMEDOS que s

Si la politica compra en SPI-12 = -1,5, entonces compra en -2,5 y en -4. El
tramo [-2,3; -0,8] pasa a ser [-inf; -0,8]. El borde superior, que es donde el
optimizador ajusto el compromiso entre costo y empleo, no se mueve ni un
milimetro. Lo mismo para la planta en el eje del SPI-48.

Se implementa en `dps_restringido.py` tras calcular pi, bajo la opcion
DPS_ENVOLVENTE_MONOTONA, de modo que el rollout, el cierre y los objetivos son
exactamente los mismos. Aqui solo se reevalua el frente con la opcion puesta.

PREDICCION ESCRITA ANTES DE MEDIR: a diferencia de la reparacion de pesos
—que dejo 39 de 100 en el frente conjunto— esta deberia quedar encima o muy
cerca, porque SOLO AGREGA compra en la cola seca: 4,9 % de las decisiones,
donde ninguna politica compraba y todo se cubria con camiones a 8000 CLP/m3
contra los 1500 del Acuerdo. Deberia bajar el costo y el deficit, y bajar algo
las jornadas agricolas, que es el precio conocido del Acuerdo.
"""
import os
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(r"C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS")
ARCH = "red_libre_seed42_3obj_sinmask2_nomask"
N, M, K = 3, 4, 2
USD = 950.0

os.environ.update({
    "DPS_CIERRE": "1", "DPS_SOW_SOLO_CLIMA": "1", "DPS_ROBUSTEZ": "semidesv",
    "DPS_BSAT": "1", "DPS_TORCH_THREADS": "1", "DPS_CAP_CONTINUA": "1",
    "DPS_CAPEX_FORMA": "afin", "DPS_ESTADO_SEPARADO": "0",
    "DPS_CLIMATE_SET": "gcm_seq", "DPS_SOW_POP_SET": "0.005",
    "DPS_ACUERDO_TARIFA": "1000", "DPS_ACUERDO_TRANSACCION": "200",
    "DPS_ACUERDO_CAP_LPS": "25", "DPS_ACUERDO_K": "0",
    "DPS_FRAC_FIJO_AMP": "0.31494",
    "DPS_CAP_INICIAL": "0.010", "DPS_Q_INICIAL_MAX": "0.025",
    "DPS_Q_PASO_MIN": "0.015", "DPS_Q_PASO_MAX": "0.015",
    "DPS_Q_MAX_DESAL": "0.070",
    "DPS_OBJETIVOS": "J2_unmet_ap,J4_supply_cost,J7_agri_labor",
    "DPS_ENVOLVENTE_MONOTONA": "1",
    "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
    "DPS_BSAT_REF": str(RAIZ / "data_weap/reference/bsat_ratio_w208.json"),
    "DPS_SGI_W_REF": str(RAIZ / "data_weap/reference/sgi_quantiles_w208.json"),
})
for v in ("DPS_CAPEX_LEGADO", "DPS_SOW_AREA", "DPS_ACUERDO_TOPE_SPI12"):
    os.environ.pop(v, None)

sys.path.insert(0, str(RAIZ))
import json                                             # noqa: E402
import pickle                                           # noqa: E402
from weap_dps.config_weap import (                      # noqa: E402
    SPIN_UP_YEARS, WARMUP_WEEKS, WEEKS_PER_YEAR, ZARR_TEMPLATE_PATH)
from weap_dps.dps_restringido import PipeRestringido    # noqa: E402
from weap_dps.main_robust_weap import build_scenarios   # noqa: E402

I_W1 = lambda i, j: i * M + j                           # noqa: E731
I_W2 = lambda j, k: N * M + M + j * K + k               # noqa: E731


def reparar(P):
    """Proyeccion de norma minima a la clase monotona decreciente en spi_12."""
    Q = P.copy()
    tocados = 0
    for j in range(M):
        a, b = I_W1(0, j), I_W2(j, 0)
        if Q[a] * Q[b] > 0:
            Q[b if abs(Q[b]) <= abs(Q[a]) else a] = 0.0
            tocados += 1
    return Q, tocados


# ── verificacion de la condicion, sin simular nada ────────────────────────
def pi_acuerdo(P, S):
    W1 = P[:N * M].reshape(N, M)
    b1 = P[N * M:N * M + M]
    W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
    b2 = P[N * M + M + M * K:]
    return 1.0 / (1.0 + np.exp(-(np.tanh(S @ W1 + b1) @ W2 + b2)))[:, 0]


d = pickle.load(open(RAIZ / "runs_weap/planta_acotada" / f"{ARCH}.dat", "rb"))
V = np.array([v for v, _ in d["result"]], float)
O = np.array([o for _, o in d["result"]], float)

spi = np.linspace(-3.5, 3.0, 131)
ESC = np.array([0.010, 0.025, 0.040, 0.055, 0.070]) / 0.070
R = V.copy()          # los pesos NO se tocan

# ── reevaluacion ──────────────────────────────────────────────────────────
pipe = PipeRestringido(template_path=ZARR_TEMPLATE_PATH, lam=1.0,
                       estado=["spi_12", "spi_48", "built_desalacion_completa"],
                       levers=["act_acuerdo", "act_desalacion_completa"],
                       M=M, modo=d["modo"], periodo=26)
sow, _ = build_scenarios(pipe.surrogate, pipe.feature_names,
                         pipe.X_template, n_climate=5)
pipe.scenarios = sow
pipe.preparar_indice()
t0 = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
n_dec = (pipe.X_template.shape[0] - t0) // 26

# GUARDADO PARCIAL cada 5 politicas: la corrida anterior murio en la 50 y se
# perdio todo. Si el .npy ya existe y esta completo hasta cierto indice, se
# retoma desde ahi.
PARC = RAIZ / "results/experimento_planta_acotada/obj_envolvente.npy"
J = np.full((len(R), 3), np.nan)
if PARC.exists():
    viejo = np.load(PARC)
    if viejo.shape == J.shape:
        J = viejo
        print(f"retomando: {int(np.isfinite(J[:,0]).sum())} ya evaluadas")
for i, Q in enumerate(R):
    if np.isfinite(J[i, 0]):
        continue
    j = pipe.objetivos_robustos(pipe._build_policy_from_params(Q),
                                periodo_decision=26, n_decisiones=n_dec)
    J[i] = [j[1], j[3], j[7]]
    if (i + 1) % 5 == 0:
        np.save(PARC, J)
        print(f"   {i+1}/{len(R)} reevaluadas", flush=True)

np.save(PARC, J)
json.dump({"original": O.tolist(), "envolvente": J.tolist()},
          open(RAIZ / "results/experimento_planta_acotada/envolvente.json", "w"))
print("\nguardado envolvente.json")
