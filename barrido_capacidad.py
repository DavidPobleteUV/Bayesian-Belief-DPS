# -*- coding: utf-8 -*-
"""¿Responde la produccion agricola del emulador a la capacidad de planta?

LA PREGUNTA. `AGR_AnnualCropProduction` es una salida del MLP, y la capacidad de
la desaladora es una de sus entradas. Existe un canal FISICO legitimo —mas
desaladora, los pueblos bombean menos de sus pozos, sube el acuifero, hay mas
agua para riego— cuyo signo es POSITIVO. Si la respuesta medida es negativa o
sin estructura, el emulador aprendio algo que la fisica no respalda.

EL DISENO. Se barre la capacidad por los cinco escalones con TODO lo demas
fijo, y se fuerza el Acuerdo APAGADO. Esto ultimo es imprescindible: el codigo
descuenta deterministamente la produccion por el agua cedida al Acuerdo
(ACUERDO_K_SHORT_TON_POR_MM3), de modo que con el Acuerdo encendido una parte
del movimiento de J7 no viene del emulador sino de esa resta.

No se aplica el cierre determinista: solo sobrescribe las columnas de Acuerdo,
Camiones, Desal y PozoCostero, que no intervienen ni en la produccion ni en el
bombeo propio ni en el almacenamiento. Saltarlo aisla al emulador y ademas
hace el barrido mucho mas rapido.

SE MIDEN LOS TRES ESLABONES DE LA CADENA, no solo el ultimo:
   bombeo de pozos propios   -> deberia BAJAR con mas planta
   almacenamiento del acuifero -> deberia SUBIR
   produccion agricola        -> deberia SUBIR
Si el tercero se mueve sin que se muevan los dos primeros, el vinculo no es
fisico.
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
    WEEKS_PER_YEAR, ZARR_TEMPLATE_PATH)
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
t0 = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
n_dec = (pipe.X_template.shape[0] - t0) // 26

wf = None
for nom in ("wf", "_wf", "_cierre", "cierre"):
    o = getattr(pipe, nom, None)
    if wf is None and o is not None:
        wf = o if hasattr(o, "towns") else getattr(o, "wf", None)
COL_POZO = sorted({R["well_col"] for R in wf.towns.values()})
COL_ALM = [i for i, n in enumerate(pipe.target_names_gw)
           if "SHAC_storage" in n]
print(f"pozos propios: {len(COL_POZO)} columnas   "
      f"almacenamiento: {len(COL_ALM)} columnas", flush=True)


def politica_fija(cap_m3s):
    """Acciones constantes: planta en `cap_m3s`, Acuerdo SIEMPRE apagado.

    Se saltan el trinquete, el paso minimo y el plazo de obra a proposito: el
    experimento no es sobre la trayectoria de la obra sino sobre la respuesta
    del emulador a su entrada.
    """
    def f(state, k):
        a = {n: 0.0 for n in ACTION_NAMES_BINARY}
        a.update({n: 0.0 for n in ACTION_NAMES_QUANTITY})
        a["act_desalacion_completa"] = 1.0
        a["q_desalacion_completa"] = cap_m3s
        return a
    return f


F = {}
for cap in CAPS_LPS:
    prod, bomb, alm = [], [], []
    for w in range(12):
        r = pipe.surrogate.rollout_with_policy(
            X_template=sow[w], policy_fn=politica_fija(cap / 1000.0),
            n_years=n_dec, action_col_idx=pipe.action_col_idx,
            spin_up_years=SPIN_UP_YEARS, periodo_decision=26)
        surf = pipe.surrogate.denormalize_y(r["surface"], kind="surface")
        gw = pipe.surrogate.denormalize_y(r["gw"], kind="gw")
        an = _produccion_anual_short_ton(surf, pipe.target_names_surf, t0)
        prod.append(float(np.nanmean(an)))
        bomb.append(float(np.maximum(surf[t0:, COL_POZO], 0.0).sum(1).mean()))
        alm.append(float(np.nanmean(gw[t0:, COL_ALM].sum(1))))
    F[cap] = dict(prod=prod, bomb=bomb, alm=alm)
    print(f"  {cap:4.0f} L/s -> produccion {np.mean(prod):8.1f} ton corta/ano   "
          f"bombeo {np.mean(bomb)/1e3:7.2f} mil m3/sem   "
          f"almacenamiento {np.mean(alm)/1e6:9.2f} Mm3", flush=True)

json.dump({str(k): v for k, v in F.items()},
          open(RAIZ / "results/barrido_capacidad.json", "w"))

print("\n" + "=" * 68)
print("RESPUESTA A LA CAPACIDAD, respecto del escalon de 10 L/s")
print(f"{'L/s':>6s}{'produccion':>14s}{'jornadas':>11s}{'bombeo':>12s}"
      f"{'almacenam.':>13s}")
b = {k: np.mean(F[CAPS_LPS[0]][k]) for k in ("prod", "bomb", "alm")}
for cap in CAPS_LPS:
    m = {k: np.mean(F[cap][k]) for k in ("prod", "bomb", "alm")}
    print(f"{cap:6.0f}{100*(m['prod']/b['prod']-1):+13.2f}%"
          f"{m['prod']*JORNADAS_POR_SHORT_TON:11.0f}"
          f"{100*(m['bomb']/b['bomb']-1):+11.2f}%"
          f"{100*(m['alm']/b['alm']-1):+12.2f}%")

print("\nPOR MUNDO: cambio de produccion de 10 a 70 L/s [%]")
p10 = np.array(F[CAPS_LPS[0]]["prod"]); p70 = np.array(F[CAPS_LPS[-1]]["prod"])
d = 100 * (p70 / p10 - 1)
for i, c in enumerate(CLIMAS):
    print(f"   run {c:3d}: {d[i]:+6.2f} %", end="\n" if (i + 1) % 4 == 0 else "")
print(f"\nmediana {np.median(d):+.2f} %   rango [{d.min():+.2f}, {d.max():+.2f}]   "
      f"mismo signo en {int(max((d>0).sum(), (d<0).sum()))}/12 mundos")
b10 = np.array(F[CAPS_LPS[0]]["bomb"]); b70 = np.array(F[CAPS_LPS[-1]]["bomb"])
print(f"bombeo propio 10->70: {100*np.mean(b70/b10-1):+.2f} %  "
      f"(si el canal fuera fisico tendria que ser NEGATIVO y grande)")
