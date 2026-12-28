# -*- coding: utf-8 -*-
"""caso_cero.py — la cuenca SIN adaptacion, mundo por mundo.

Es el Caso 0: ninguna accion encendida en ninguna decision. Sirve para dos
cosas que el frente de Pareto no puede dar por si solo:

  1. **Cuanta variabilidad pone el clima.** Si los objetivos casi no se mueven
     entre los doce mundos, el ensamble no tiene senal y cualquier conclusion
     sobre adaptacion seria una conclusion sobre el ensamble, no sobre la
     cuenca. El CV entre mundos es el numero que lo dice.

  2. **Cuanto varia la severidad entre mundos.** Si todos los mundos fallan
     igual, la respuesta optima es la misma en todos y no hay nada que decidir;
     la decision "esperar o construir" necesita que la severidad varie.

     OJO CON LA LECTURA. En NINGUN mundo "no hacer nada" es una opcion sana:
     sin obras hay deficit y semanas en falla en los doce, incluido el mas
     humedo. No existe aca un criterio de cumplimiento, y en particular
     `J5_FAILURE_THRESHOLD_FRAC` NO lo es: ese 10% es el umbral con que se MARCA
     una semana como en falla (deficit semanal sobre demanda semanal), mientras
     que J52 es el deficit ANUAL de la cuenca sobre la demanda anual en el peor
     anio del horizonte. Son dos cantidades distintas y compararlas no dice si
     el sistema cumple. Lo que se reporta abajo es el GRADIENTE de severidad.

No optimiza nada: son `n_mundos` rollouts, segundos.

Uso:
    $env:DPS_CLIMATE_SET='gcm_seq'; $env:DPS_SOW_POP_SET='0.005'
    python weap_dps/caso_cero.py
    python weap_dps/caso_cero.py --out results/caso_cero.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.action_translator import (ACTION_NAMES_BINARY,
                                        ACTION_NAMES_QUANTITY)
from weap_dps.config_weap import (OBJECTIVE_NAMES,
                                  SPIN_UP_YEARS, WARMUP_WEEKS, WEEKS_PER_YEAR,
                                  ZARR_TEMPLATE_PATH)
from weap_dps.dps_restringido import PipeRestringido
from weap_dps.scenario_builder import build_scenarios

# Escala y unidad para imprimir. CLP -> MUSD con el tipo de cambio del proyecto.
ESC = {"J1_gw_storage": (1e6, "Mm3"), "J2_unmet_ap": (1e6, "Mm3"),
       "J3_agri_value": (980e6, "MUSD"), "J4_supply_cost": (980e6, "MUSD"),
       "J51_mean_town_fail": (1.0, "sem"), "J52_worst_year_frac": (1.0, "frac"),
       "J6_coastal_salinity": (1.0, "-"), "J7_agri_labor": (1.0, "jorn/ano")}
# Convencion WEAP -> "mas es mejor" para J1, J3, J7. `objetivos_robustos`
# devuelve la matriz ya NEGADA para esos tres, asi que se les devuelve el signo.
NEG = {"J1_gw_storage", "J3_agri_value", "J7_agri_labor"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--periodo", type=int, default=26)
    ap.add_argument("--out", type=Path, default=None, help="CSV con la tabla")
    a = ap.parse_args()

    # El estado da igual —la politica no lo mira— pero PipeRestringido lo exige
    # y `verificar_estado` aborta si el nombre no existe, asi que se usa el del
    # caso 1 para que el pipeline sea identico al de la optimizacion.
    pipe = PipeRestringido(template_path=ZARR_TEMPLATE_PATH, lam=0.0,
                           estado=["spi_12", "built_desalacion_completa"],
                           levers=["act_acuerdo", "act_desalacion_completa"],
                           modo="historica", periodo=a.periodo)
    pipe.scenarios, et = build_scenarios(pipe.surrogate, pipe.feature_names,
                                         pipe.X_template, n_climate=5)
    pipe.preparar_indice()

    def no_hacer_nada(state, k):
        return {n: 0.0 for n in ACTION_NAMES_BINARY} | \
               {n: 0.0 for n in ACTION_NAMES_QUANTITY}

    t0 = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
    n_dec = (pipe.X_template.shape[0] - t0) // a.periodo
    print(f"Caso 0 (sin adaptacion) | {len(et)} mundos | "
          f"{n_dec} decisiones de {a.periodo} semanas\n")

    # `objetivos_robustos` con lam=0 agrega por media, pero lo que interesa es
    # la matriz POR ESCENARIO, que queda en `_ultimo_M`.
    pipe.objetivos_robustos(no_hacer_nada, periodo_decision=a.periodo,
                            n_decisiones=n_dec)
    M = np.asarray(pipe._ultimo_M, float)           # (n_mundos, 8), minimizar
    V = M.copy()
    for j, n in enumerate(OBJECTIVE_NAMES):
        if n in NEG:
            V[:, j] = -V[:, j]                      # de vuelta a "mas es mejor"

    cab = "mundo".ljust(28) + "".join(
        f"{n.split('_')[0]:>10}" for n in OBJECTIVE_NAMES)
    print(cab)
    print("-" * len(cab))
    for i, e in enumerate(et):
        fila = e.ljust(28)
        for j, n in enumerate(OBJECTIVE_NAMES):
            fila += f"{V[i, j] / ESC[n][0]:10.3g}"
        print(fila)
    print("-" * len(cab))
    for et_, f in (("media", np.mean), ("min", np.min), ("max", np.max)):
        print(et_.ljust(28) + "".join(
            f"{f(V[:, j]) / ESC[n][0]:10.3g}"
            for j, n in enumerate(OBJECTIVE_NAMES)))
    print("CV entre mundos".ljust(28) + "".join(
        f"{abs(V[:, j].std() / V[:, j].mean()):9.1%} "
        if abs(V[:, j].mean()) > 1e-12 else f"{'-':>10}"
        for j in range(len(OBJECTIVE_NAMES))))
    print("\nunidades: " + ", ".join(
        f"{n.split('_')[0]}={ESC[n][1]}" for n in OBJECTIVE_NAMES))

    j52 = OBJECTIVE_NAMES.index("J52_worst_year_frac")
    j51 = OBJECTIVE_NAMES.index("J51_mean_town_fail")
    j2 = OBJECTIVE_NAMES.index("J2_unmet_ap")
    n_sem = n_dec * a.periodo
    n_anios = n_sem / WEEKS_PER_YEAR
    print(f"\n=== severidad SIN adaptacion ===")
    print(f"Los {len(et)} mundos tienen deficit y semanas en falla. Ninguno "
          f"esta sano sin obras:")
    print(f"  J2  deficit acumulado : {V[:, j2].min()/1e6:.2f} a "
          f"{V[:, j2].max()/1e6:.2f} Mm3 en {n_anios:.0f} anios")
    print(f"  J51 semanas en falla  : {V[:, j51].min():.0f} a "
          f"{V[:, j51].max():.0f} por pueblo "
          f"({V[:, j51].min()/n_anios:.1f} a {V[:, j51].max()/n_anios:.1f} "
          f"semanas/anio, sobre {n_sem} semanas de horizonte)")
    print(f"  J52 peor anio         : {V[:, j52].min():.3f} a "
          f"{V[:, j52].max():.3f} de deficit anual sobre demanda anual")
    r = V[:, j52].max() / V[:, j52].min() if V[:, j52].min() > 0 else float("inf")
    print(f"\nEl peor anio varia por un factor {r:.1f} entre el mundo mas "
          f"benigno y el mas severo (CV {V[:, j52].std()/V[:, j52].mean():.0%}).")
    print("Eso es lo que da contenido a la decision: no que algunos mundos "
          "esten bien —ninguno lo esta— sino que la severidad varia lo "
          "bastante como para que la respuesta optima difiera entre ellos.")
    if V[:, j52].std() / V[:, j52].mean() < 0.05:
        print("AVISO: CV bajo 5%. El clima casi no mueve el peor anio, asi que "
              "cualquier conclusion sobre adaptacion seria una conclusion "
              "sobre el ensamble y no sobre la cuenca.")

    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write("mundo," + ",".join(OBJECTIVE_NAMES) + "\n")
            for i, e in enumerate(et):
                fh.write(e + "," + ",".join(f"{v:.6g}" for v in V[i]) + "\n")
        print(f"\nescrito: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
