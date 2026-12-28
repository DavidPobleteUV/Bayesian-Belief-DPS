# -*- coding: utf-8 -*-
"""(b) ¿Cuanto cuesta prohibir la banda? Reparacion de monotonia sobre el frente.

LA CONDICION. La salida del Acuerdo es
    pi = sigmoide( sum_j W2[j,0] * tanh( sum_i s_i W1[i,j] + b1[j] ) + b2[0] )
Tanto tanh como la sigmoide son crecientes, de modo que

    d(pi)/d(spi_12) = sigmoide' * sum_j  W1[0,j] * (1 - h_j^2) * W2[j,0]

y como sigmoide' > 0 y (1 - h^2) > 0 SIEMPRE, basta con que cada producto
W1[0,j] * W2[j,0] sea <= 0 para que la compra sea monotona DECRECIENTE en el
indice de sequia para cualquier entrada. Esa es la condicion que elimina la
banda por abajo: con ella la regla solo puede ser un umbral.

LA REPARACION DE NORMA MINIMA. Si el producto de un par es positivo hay dos
formas de arreglarlo: invertir el signo de uno (mueve 2|w|) o ANULARLO (mueve
|w|). Se anula, y se anula el de menor magnitud de los dos, que es la
proyeccion mas cercana en el espacio de parametros. Empate -> se anula W2,
que solo toca la salida del Acuerdo; W1[0,j] alimenta una oculta que tambien
puede ir a la planta.

LO QUE MIDE. No es una reoptimizacion: es el PRECIO de la restriccion sobre
las politicas que el optimizador ya encontro. Si el frente reparado queda
encima del original, prohibir la banda es gratis y se impone con confianza. Si
se desploma, la banda estaba haciendo un trabajo que todavia no entendemos.

PREDICCION ESCRITA ANTES DE MEDIR: queda practicamente encima, porque el borde
malo afecta al 4,9 % de las decisiones y solo en costo, sin deficit asociado.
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
mal_antes = mal_despues = 0
R = np.zeros_like(V)
tot_tocados = 0
for i, P in enumerate(V):
    R[i], t = reparar(P)
    tot_tocados += t
    for b in ESC:
        S = np.column_stack([spi, spi, np.full_like(spi, b)])
        for Q, cont in ((P, "antes"), (R[i], "despues")):
            on = pi_acuerdo(Q, S) > 0.5
            # banda = hay compra en algun punto y NO la hay mas a la izquierda
            banda = on.any() and not on[0] and on[np.argmax(on):].any()
            if banda and on.any() and not on[0]:
                if cont == "antes":
                    mal_antes += 1
                else:
                    mal_despues += 1
            break   # una capacidad basta para contar la politica
print(f"politicas con banda por abajo:  antes {mal_antes}/100   "
      f"despues {mal_despues}/100")
print(f"pesos anulados: {tot_tocados} de {4*len(V)} pares posibles")
print(f"distancia media de la reparacion: "
      f"{np.linalg.norm(R-V, axis=1).mean():.4f} (caja de +-3)\n")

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
PARC = RAIZ / "results/experimento_planta_acotada/obj_reparado.npy"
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
json.dump({"original": O.tolist(), "reparado": J.tolist()},
          open(RAIZ / "results/experimento_planta_acotada/reparacion.json", "w"))
print("\nguardado reparacion.json")
