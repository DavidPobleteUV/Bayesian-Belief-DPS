# -*- coding: utf-8 -*-
"""¿La planta le quita agua al agro, o el vinculo salta el agua?

HIPOTESIS A PROBAR (de DP): con la desaladora los pueblos disponen de mas
agua, la aprovechan, y queda menos para el agro. Si es asi, el eslabon tiene
que verse en el LADO AGRICOLA, que el primer barrido no midio.

LA CADENA FISICA COMPLETA, si la hipotesis es cierta:
    mas planta -> los pueblos toman mas agua del sistema
               -> baja la extraccion de pozos AGRICOLAS
               -> sube el deficit agricola
               -> baja la evapotranspiracion REAL del cultivo
               -> baja la produccion
La evapotranspiracion es el juez: en MABIA la produccion se calcula desde el
agua que la planta efectivamente transpira. Si la produccion cae y la ET real
cae con ella, el vinculo es fisico. Si la produccion cae con la ET QUIETA, la
cabeza de produccion esta desconectada de su propio motor y el vinculo es
numerico.

Se compara contra ETPotential para separar «llovio distinto» de «le falto
agua»: lo que importa es el COCIENTE ETActual/ETPotential, que es el indice de
estres hidrico del cultivo.
"""
import os
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(r"C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS")
CAPS_LPS = [10.0, 25.0, 40.0, 55.0, 70.0]
CLIMAS = [0, 45, 63, 9, 27, 18, 36, 54, 526, 693, 779, 882]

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
for v in ("DPS_CAPEX_LEGADO", "DPS_SOW_AREA", "DPS_ACUERDO_TOPE_SPI12",
          "DPS_ENVOLVENTE_MONOTONA", "DPS_LIM_SESGO", "DPS_EPSILONS"):
    os.environ.pop(v, None)

sys.path.insert(0, str(RAIZ))
import json                                             # noqa: E402
from weap_dps.config_weap import (                      # noqa: E402
    ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY, SPIN_UP_YEARS, WARMUP_WEEKS,
    ZARR_TEMPLATE_PATH)
from weap_dps.cost_calculator import (                  # noqa: E402
    JORNADAS_POR_SHORT_TON, _produccion_anual_short_ton)
from weap_dps.dps_restringido import PipeRestringido    # noqa: E402
from weap_dps.main_robust_weap import build_scenarios   # noqa: E402

pipe = PipeRestringido(template_path=ZARR_TEMPLATE_PATH, lam=1.0,
                       estado=["spi_12", "spi_48", "built_desalacion_completa"],
                       levers=["act_acuerdo", "act_desalacion_completa"],
                       M=4, modo="historica", periodo=26)
sow, _ = build_scenarios(pipe.surrogate, pipe.feature_names,
                         pipe.X_template, n_climate=5)
pipe.scenarios = sow
pipe.preparar_indice()
t0 = WARMUP_WEEKS + SPIN_UP_YEARS * 52
n_dec = (pipe.X_template.shape[0] - t0) // 26

G, S = pipe.target_names_gw, pipe.target_names_surf
C = {
    "extr_agro":  [i for i, n in enumerate(G) if "demagro_extraction" in n],
    "extr_otras": [i for i, n in enumerate(G) if "demotras_extraction" in n],
    "ret_agro":   [i for i, n in enumerate(G) if "demagro_returnflow" in n],
}
D = {
    "unmet_agro": [i for i, n in enumerate(S) if "AGR_UnmetDemand" in n],
    "sd_agro":    [i for i, n in enumerate(S) if "AGR_SD" in n],
    "et_real":    [i for i, n in enumerate(S) if "ETActual" in n],
    "et_pot":     [i for i, n in enumerate(S) if "ETPotential" in n],
}
for k, v in {**C, **D}.items():
    print(f"  {k:12s} {len(v):3d} columnas", flush=True)


def politica_fija(cap_m3s):
    def f(state, k):
        a = {n: 0.0 for n in ACTION_NAMES_BINARY}
        a.update({n: 0.0 for n in ACTION_NAMES_QUANTITY})
        a["act_desalacion_completa"] = 1.0
        a["q_desalacion_completa"] = cap_m3s
        return a
    return f


F = {}
for cap in CAPS_LPS:
    acc = {k: [] for k in list(C) + list(D) + ["prod", "estres"]}
    for w in range(12):
        r = pipe.surrogate.rollout_with_policy(
            X_template=sow[w], policy_fn=politica_fija(cap / 1000.0),
            n_years=n_dec, action_col_idx=pipe.action_col_idx,
            spin_up_years=SPIN_UP_YEARS, periodo_decision=26)
        surf = pipe.surrogate.denormalize_y(r["surface"], kind="surface")
        gw = pipe.surrogate.denormalize_y(r["gw"], kind="gw")
        for k, c in C.items():
            acc[k].append(float(np.nanmean(gw[t0:, c].sum(1))))
        for k, c in D.items():
            acc[k].append(float(np.nanmean(np.maximum(surf[t0:, c], 0).sum(1))))
        an = _produccion_anual_short_ton(surf, S, t0)
        acc["prod"].append(float(np.nanmean(an)))
        er = np.maximum(surf[t0:, D["et_real"]], 0).sum(1)
        ep = np.maximum(surf[t0:, D["et_pot"]], 0).sum(1)
        acc["estres"].append(float(np.nanmean(er / np.maximum(ep, 1e-9))))
    F[cap] = {k: list(map(float, v)) for k, v in acc.items()}
    print(f"  {cap:4.0f} L/s  produccion {np.mean(acc['prod']):8.1f}  "
          f"ET/ETp {np.mean(acc['estres']):.5f}", flush=True)

json.dump({str(k): v for k, v in F.items()},
          open(RAIZ / "results/barrido_capacidad_agro.json", "w"))

b = {k: np.mean(F[CAPS_LPS[0]][k]) for k in F[CAPS_LPS[0]]}
print("\n" + "=" * 76)
print("CADENA FISICA: cambio respecto de 10 L/s, en %")
cols = ["prod", "estres", "et_real", "unmet_agro", "extr_agro", "sd_agro",
        "extr_otras"]
print(f"{'L/s':>5s}" + "".join(f"{c[:10]:>12s}" for c in cols))
for cap in CAPS_LPS:
    fila = f"{cap:5.0f}"
    for c in cols:
        m = np.mean(F[cap][c])
        fila += f"{100*(m/b[c]-1):+11.3f}%" if abs(b[c]) > 1e-12 else f"{'n/a':>12s}"
    print(fila)

print("\nVEREDICTO")
dp = 100 * (np.mean(F[70.0]["prod"]) / b["prod"] - 1)
de = 100 * (np.mean(F[70.0]["estres"]) / b["estres"] - 1)
dx = 100 * (np.mean(F[70.0]["extr_agro"]) / b["extr_agro"] - 1)
du = (100 * (np.mean(F[70.0]["unmet_agro"]) / b["unmet_agro"] - 1)
      if abs(b["unmet_agro"]) > 1e-12 else float("nan"))
print(f"  produccion       {dp:+.3f} %")
print(f"  estres ET/ETp    {de:+.3f} %   <- el motor fisico de la produccion")
print(f"  extraccion agro  {dx:+.3f} %")
print(f"  deficit agro     {du:+.3f} %")
if abs(de) < 0.1 * abs(dp) and abs(dx) < 0.1 * abs(dp):
    print("  => la produccion se mueve SIN que se mueva el agua: vinculo NUMERICO")
else:
    print("  => el agua se mueve con la produccion: vinculo FISICO, la "
          "hipotesis de DP se sostiene")
