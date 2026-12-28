# -*- coding: utf-8 -*-
"""
main_archivo_robust_weap.py — NSGA-II con archivo epsilon EXTERNO y PASIVO.

Este no es un tercer algoritmo que se propone: es el CONTROL del experimento.

En iter02, eps-NSGA-II superó a NSGA-II en 3.4 % de hipervolumen a igual
presupuesto (4000 evaluaciones, 5 semillas, sin solape entre los dos grupos).
Pero la explicación de esa ventaja quedó sin decidir, porque las dos versiones
difieren en DOS cosas a la vez:

  (a) QUE SE REPORTA. NSGA-II entrega su población final; eps-NSGA-II entrega un
      archivo que acumula lo mejor hallado en toda la corrida. Una solución buena
      encontrada en la generación 12 y perdida en la 13 aparece en el segundo y
      no en el primero.
  (b) COMO SE BUSCA. Los reinicios adaptativos reconstruyen la población desde el
      archivo cuando detectan estancamiento.

La corrida de iter02 permite descartar (b): no se disparó NINGUN reinicio en las
cinco semillas —0 ocurrencias en los 5 logs completos, por el error de la
extensión de continuación—, de modo que la búsqueda fue la de NSGA-II. La
hipótesis es entonces que TODA la ventaja es (a). Este script la pone a prueba.

DISEÑO. NSGA-II exactamente como en main_robust_weap.py —misma población, misma
selección por rango y distancia de apiñamiento, mismos operadores, misma semilla—
más un EpsilonBoxArchive externo. En platypus el archivo de NSGAII es
estrictamente receptor: los padres salen de `self.population` y la truncación
sigue las reglas de NSGA-II; `iterate()` solo hace `archive.extend(population)`
al final. La búsqueda es por lo tanto IDENTICA a la de NSGA-II sin archivo, y
cualquier diferencia de hipervolumen es, por construcción, efecto de archivar.

Precisión sobre qué entra al archivo: `extend` recibe la población YA TRUNCADA,
no la descendencia completa. Una solución evaluada y descartada en la misma
generación en que nació no llega al archivo; sí llega cualquiera que haya
sobrevivido al menos una truncación y se pierda después. Es exactamente la misma
via por la que archiva EpsNSGAII —que en platypus es NSGAII con este archivo más
la extensión de continuación—, de modo que este control no es una aproximación:
si los reinicios no aportan nada, la predicción es que hv_arch REPRODUZCA la
curva de eps-NSGA-II dentro del ruido entre semillas.

QUE SE MIDE. En cada checkpoint se registra el hipervolumen de las DOS cosas
sobre la misma caja fija:

    hv_pob   sobre la población (lo que reporta NSGA-II)
    hv_arch  sobre el archivo   (lo que reporta eps-NSGA-II)

La diferencia entre esas dos curvas, dentro de una misma corrida y sin ninguna
otra variable cambiada, ES el efecto de archivar. Comparar hv_arch contra la
curva de eps-NSGA-II a igual nfe aísla lo que queda para el algoritmo.

Los tres desenlaces y lo que significan:

  · hv_arch alcanza a eps-NSGA-II  -> la ventaja era de archivar. La conclusión
    del paper pasa a ser "con 5 objetivos hay que mantener un archivo", que es
    más general y más barata que cambiar de algoritmo.
  · hv_arch queda a medio camino    -> parte es archivar y parte el algoritmo.
  · hv_arch ~ hv_pob               -> archivar no aporta y la ventaja de
    eps-NSGA-II viene de otro lado; habría que buscarla en la resolución eps.

Basta con 2000 evaluaciones: el control vive DENTRO de la corrida (hv_pob contra
hv_arch), y eps-NSGA-II tiene registrado su HV a 2000 en hv_history, así que la
comparación entre algoritmos también es a igual presupuesto. No hace falta
repetir las 4000 ni las 65 h que costaron.

La evaluación de objetivos se importa, no se copia: RobustPipeWEAP viene de la
versión NSGA-II, igual que en main_eps_robust_weap.py. Si se copiara, cualquier
divergencia futura haría que el experimento midiera dos cosas distintas creyendo
medir el archivo.

Uso:
    python weap_dps/main_archivo_robust_weap.py \
        --evaluations 2000 --population 100 --seed 42 \
        --n_climate 5 --lam 1.0 \
        --output runs_weap/arch_iter02/pareto_seed42.dat
"""
from __future__ import annotations

import argparse
import logging
import pickle
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# RobustPipeWEAP fija los hilos de torch al importarse (antes de importar torch),
# de modo que este import debe ir antes que cualquier otro que arrastre torch.
from weap_dps.main_robust_weap import RobustPipeWEAP  # noqa: E402

from platypus import EpsilonBoxArchive, InjectedPopulation, NSGAII  # noqa: E402

from weap_dps.config_weap import (  # noqa: E402
    EPSILONS, EPS_SCALE, HV_MAXIMUM, HV_MINIMUM, OBJECTIVE_NAMES,
    OBJECTIVES_DIAGNOSTIC, OBJECTIVES_OPTIMIZED, RESULTS_DIR,
    ZARR_TEMPLATE_PATH,
)
from weap_dps.hv_utils import hipervolumen_mc  # noqa: E402
from weap_dps.main_eps_robust_weap import _sols_desde  # noqa: E402
from weap_dps.pipe_problem_weap import PipeProblemWEAP  # noqa: E402
from weap_dps.scenario_builder import build_scenarios  # noqa: E402

logger = logging.getLogger("ARCHIVO")


def hipervolumen(objetivos) -> tuple[float, int]:
    if not objetivos:
        return 0.0, 0
    return hipervolumen_mc(np.asarray(objetivos, float), HV_MINIMUM, HV_MAXIMUM)


def main() -> int:
    # Sin description=__doc__: el docstring lleva acentos y --help reventaria con
    # UnicodeEncodeError en una consola cp1252. Toda la ayuda va en ASCII.
    p = argparse.ArgumentParser()
    p.add_argument("--evaluations", type=int, default=2000)
    p.add_argument("--population", type=int, default=100)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--n_climate", type=int, default=5)
    p.add_argument("--lam", type=float, default=1.0)
    p.add_argument("--output", type=Path,
                   default=RESULTS_DIR / f"arch_robust_{int(time.time())}.dat")
    p.add_argument("--checkpoint_every", type=int, default=200,
                   help="evaluaciones entre checkpoints; 0 los desactiva")
    p.add_argument("--no_resume", action="store_true")
    args = p.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
        datefmt="%H:%M:%S")

    np.random.seed(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=args.lam)
    scen, labels = build_scenarios(pipe.surrogate, pipe.feature_names,
                                   pipe.X_template, n_climate=args.n_climate)
    # SIN esta linea el pipe evalua su escenario por defecto en vez del ensamble:
    # la corrida sale 27 veces mas rapida, los objetivos quedan fuera de la caja
    # de HV y el experimento no mide nada. Paso en el primer intento.
    pipe.scenarios = scen
    logger.info("Ensamble robusto: %d escenarios (clima x demanda)  lam=%.2f",
                len(scen), args.lam)
    logger.info("Resolucion del archivo: EPS_SCALE=%s  epsilons=%s",
                EPS_SCALE, list(EPSILONS))
    problem = PipeProblemWEAP(pipe)

    # ── Reanudacion ─────────────────────────────────────────────────────────
    # Aqui se reinyecta la POBLACION, no el archivo, y es la diferencia con
    # main_eps_robust_weap.py: alla el archivo es estado de busqueda porque los
    # reinicios lo consumen; aqui es pasivo, y el estado que continua la corrida
    # es la poblacion. El archivo se restituye aparte porque no se puede
    # reconstruir desde la poblacion: contiene justamente lo que la poblacion
    # perdio, que es el objeto del experimento.
    ck = args.output.with_suffix(".ckpt")
    hecho, hv_hist = 0, []
    inject, guardado_arch = None, []
    if ck.exists() and not args.no_resume:
        with open(ck, "rb") as f:
            est = pickle.load(f)
        inject = _sols_desde(problem, est["population"])
        guardado_arch = est["archive"]
        pipe._diag.update({tuple(k): np.asarray(v) for k, v in est["diag"]})
        hecho = int(est["nfe"])
        hv_hist = list(est.get("hv_history", []))
        logger.info("REANUDANDO desde %s: %d evaluaciones, poblacion=%d, archivo=%d",
                    ck.name, hecho, len(inject), len(guardado_arch))

    archivo = EpsilonBoxArchive(list(EPSILONS))
    if guardado_arch:
        archivo.extend(_sols_desde(problem, guardado_arch))

    algo = NSGAII(problem, population_size=args.population, archive=archivo,
                  **({"generator": InjectedPopulation(inject)} if inject else {}))

    def guardar_ck(nfe):
        tmp = ck.with_suffix(".ckpt.tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"nfe": nfe,
                         "population": [(list(x.variables), list(x.objectives))
                                        for x in algo.population],
                         "archive": [(list(x.variables), list(x.objectives))
                                     for x in algo.archive],
                         "diag": [(list(k), v.tolist()) for k, v in pipe._diag.items()],
                         "hv_history": hv_hist,
                         "seed": args.seed}, f)
        tmp.replace(ck)          # atomico: un corte durante el volcado no corrompe

    t0 = time.time()
    paso = args.checkpoint_every if args.checkpoint_every > 0 else args.evaluations
    # Misma contabilidad que en las otras dos versiones: `algo.nfe` cuenta desde
    # cero en cada instancia, e inicializar con InjectedPopulation consume nfe SIN
    # evaluar. A diferencia de eps-NSGA-II, aqui el presupuesto SI es exacto: sin
    # reinicios no hay descendencia evaluada en bloque fuera del paso.
    base = hecho
    offset = args.population if inject else 0
    objetivo = (args.evaluations - base) + offset
    while algo.nfe < objetivo:
        algo.run(min(paso, objetivo - algo.nfe))
        hecho = base + algo.nfe - offset
        obj_pob = [list(s.objectives) for s in algo.population]
        obj_arch = [list(s.objectives) for s in algo.archive]
        hv_pob, fuera_pob = hipervolumen(obj_pob)
        hv_arch, fuera_arch = hipervolumen(obj_arch)
        # La fraccion no dominada de la POBLACION, que es el diagnostico de
        # presion de seleccion. Sobre el archivo vale 1.0 por construccion.
        P = np.asarray(obj_pob, float)
        dom = sum(bool((np.all(P <= P[i], axis=1) & np.any(P < P[i], axis=1)).any())
                  for i in range(len(P)))
        nd = 1.0 - dom / len(P) if len(P) else float("nan")
        hv_hist.append({"nfe": hecho, "hv": hv_arch, "hv_pob": hv_pob,
                        "hv_arch": hv_arch, "fuera_de_caja": fuera_arch,
                        "archivo": len(algo.archive), "poblacion": len(algo.population),
                        "nd_poblacion": nd, "minutos": (time.time() - t0) / 60})
        logger.info("%d/%d evaluaciones | HV pob=%.5f  arch=%.5f (%+.2f %%) | "
                    "archivo=%d | nd pobl.=%.2f | %.1f min%s",
                    hecho, args.evaluations, hv_pob, hv_arch,
                    100 * (hv_arch - hv_pob) / hv_pob if hv_pob else float("nan"),
                    len(algo.archive), nd, (time.time() - t0) / 60,
                    "" if fuera_arch == 0 else f" | AVISO: {fuera_arch} fuera de la caja")
        if args.checkpoint_every > 0:
            guardar_ck(hecho)

    el = time.time() - t0
    logger.info("Listo en %.1f min | archivo=%d | poblacion=%d | evaluaciones %d",
                el / 60, len(algo.archive), len(algo.population), hecho)

    n_hit = sum(pipe.all_objectives_for(s.variables) is not None for s in algo.archive)
    logger.info("Diagnostico (J1, J6) recuperado para %d/%d politicas del archivo",
                n_hit, len(algo.archive))

    if ck.exists():
        ck.unlink()

    hv_arch, fuera = hipervolumen([list(s.objectives) for s in algo.archive])
    hv_pob, _ = hipervolumen([list(s.objectives) for s in algo.population])
    with open(args.output, "wb") as f:
        pickle.dump({"result": [(list(s.variables), list(s.objectives))
                                for s in algo.archive],
                     "all_objectives": [
                         (lambda v: None if v is None else list(v))(
                             pipe.all_objectives_for(s.variables))
                         for s in algo.archive],
                     "objective_names": OBJECTIVE_NAMES,
                     "objectives_optimized": OBJECTIVES_OPTIMIZED,
                     "objectives_diagnostic": OBJECTIVES_DIAGNOSTIC,
                     "algorithm": "NSGAII+archivo",
                     "epsilons": list(EPSILONS),
                     "eps_scale": EPS_SCALE,
                     "hv_final": hv_arch, "hv_poblacion": hv_pob,
                     "hv_fuera_de_caja": fuera,
                     "nfe_real": hecho, "nfe_pedidas": args.evaluations,
                     "hv_box": {"minimum": list(HV_MINIMUM), "maximum": list(HV_MAXIMUM)},
                     "hv_history": hv_hist,
                     # La POBLACION final, sin contaminar: es la que reportaria
                     # NSGA-II sin archivo y el termino de comparacion del
                     # experimento. Al reanudar se reinyecta ELLA, de modo que
                     # nunca queda sustituida por el archivo.
                     "population": [(list(s.variables), list(s.objectives))
                                    for s in algo.population],
                     "scenarios": labels, "lam": args.lam,
                     "seed": args.seed}, f)
    logger.info("Guardado: %s", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
