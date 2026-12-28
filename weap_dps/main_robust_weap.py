# -*- coding: utf-8 -*-
"""
main_robust_weap.py — Robust DPS sobre un ensamble climate × demand.

AISLADO del baseline: subclasea PipeWEAP y reescribe simulation() con la métrica
robusta mean + λ·std por objetivo sobre los escenarios. NO toca main_par_weap.py
ni pipe_simulation_weap.py.

  DPS_CKPT=<ckpt> python weap_dps/main_robust_weap.py \
      --evaluations 4000 --population 100 --seed 42 \
      --n_climate 5 --lam 1.0 --output runs_weap/robust/pareto_v3_seed42.dat
"""
from __future__ import annotations
import argparse, logging, os, pickle, sys, time
from pathlib import Path
import numpy as np

# ── Hilos de torch: 1 por proceso ────────────────────────────────────────────
# El rollout evalúa el MLP paso a paso con lote de tamaño 1, y para matrices tan
# pequeñas coordinar hilos cuesta más de lo que rinde. Medido sobre este modelo:
#
#   1 hilo  -> 381 us/paso  (usa ~1 nucleo)
#   2 hilos -> 373 us/paso
#   6 hilos -> 454 us/paso  (usa ~5.9 nucleos)
#
# Con 6 hilos cada semilla acaparaba casi 6 de los 12 nucleos, de modo que
# lanzar 6 semillas en paralelo las hacia pelear por CPU (sobresuscripcion ~3x).
# Con 1 hilo cada semilla es ademas 16% mas rapida y las 6 caben holgadas.
# Debe fijarse ANTES de importar torch para que tome efecto.
# ROLLOUT POR LOTES. Corre los escenarios juntos, un batch por paso de tiempo,
# en vez de uno tras otro. Verificado equivalente al camino original: acciones y
# X_used identicos bit a bit, y las predicciones difieren ~2e-5 por el orden de
# las sumas de BLAS, que es ruido de float32 sobre 1800 pasos recursivos.
#
# Por omision APAGADO. Lo enciende DPS_ROLLOUT_BATCH=1. Se deja asi para que
# ninguna corrida en curso cambie de camino a mitad por el solo hecho de
# actualizar el archivo, y para que cada experimento declare cual uso.
DPS_ROLLOUT_BATCH = os.environ.get("DPS_ROLLOUT_BATCH", "0").strip() in (
    "1", "true", "True", "si", "yes")

_TH = os.environ.get("DPS_TORCH_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", _TH)
os.environ.setdefault("MKL_NUM_THREADS", _TH)
import torch
torch.set_num_threads(int(_TH))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from platypus import NSGAII, InjectedPopulation, Solution
from weap_dps.config_weap import (
    DPS_ROBUSTEZ, OPTIMIZER_CONFIG, RESULTS_DIR, ZARR_TEMPLATE_PATH,
    SPIN_UP_YEARS, DECISION_YEARS, WARMUP_WEEKS, WEEKS_PER_YEAR, j4_calibration_factor,
    OBJ_OPT_IDX, OBJECTIVES_OPTIMIZED, OBJECTIVES_DIAGNOSTIC, OBJECTIVE_NAMES,
)
from weap_dps.pipe_simulation_weap import PipeWEAP
from weap_dps.pipe_problem_weap import PipeProblemWEAP
from weap_dps.action_translator import ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY
from weap_dps.cost_calculator import compute_objectives
from weap_dps.scenario_builder import build_scenarios

logging.basicConfig(level=logging.INFO, format="%(asctime)s [ROBUST] %(levelname)s %(message)s",
                    datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)


def dispersion(M: np.ndarray) -> np.ndarray:
    """Termino de riesgo por objetivo, segun DPS_ROBUSTEZ.

    `M` llega en convencion de minimizacion (J1 y J3 ya negados), de modo que el
    lado malo es SIEMPRE la cola superior y basta una formula para los siete.
    """
    if DPS_ROBUSTEZ == "desv":
        return M.std(0)
    exceso = np.maximum(M - M.mean(0), 0.0)          # solo el lado malo
    return np.sqrt((exceso ** 2).mean(0))


class RobustPipeWEAP(PipeWEAP):
    """simulation() robusto: agrega los objetivos por mean + λ·std sobre escenarios."""

    def __init__(self, *a, lam: float = 1.0, **k):
        super().__init__(*a, **k)
        self.lam = lam
        # J1 y J6 se calculan pero NSGA no los optimiza. Se cachean por politica
        # para poder reportarlos sobre el frente final sin re-evaluarlo (serian
        # ~100 politicas x 15 escenarios = 45 min extra por semilla).
        self._diag = {}

    @staticmethod
    def _key(P) -> tuple:
        return tuple(np.round(np.asarray(P, dtype=float), 12).tolist())

    def all_objectives_for(self, P) -> np.ndarray | None:
        """Los 7 objetivos de una politica ya evaluada (None si no esta)."""
        return self._diag.get(self._key(P))

    def simulation(self, P: np.ndarray):
        robust = self.objetivos_robustos(self._build_policy_from_params(P))
        # Los 7 quedan guardados; NSGA solo recibe los que discriminan.
        self._diag[self._key(P)] = robust.copy()
        return tuple(robust[OBJ_OPT_IDX].tolist())

    @staticmethod
    def _clonar_politica(policy_fn, B: int) -> list:
        """B instancias frescas de la misma politica, para el rollout por lotes.

        NO sirve reutilizar `policy_fn` B veces: es un solo objeto y su estado
        interno —la capacidad instalada y la decision del ultimo compromiso—
        quedaria compartido entre los mundos, de modo que la planta que levanta
        el mundo 3 aparecería construida para el mundo 7. Recorriendo los
        mundos de a uno el problema no existe porque cada rollout reinicia la
        politica en su propio year_idx 0.

        La clonacion se apoya en `_fabrica`, que `_build_policy_from_params`
        adjunta a cada politica que construye. Una politica sin `_fabrica` no
        se puede clonar y el batch se rechaza en vez de dar numeros mezclados
        que nadie notaria.
        """
        fab = getattr(policy_fn, "_fabrica", None)
        if fab is None:
            raise RuntimeError(
                "DPS_ROLLOUT_BATCH=1 pero esta politica no trae `_fabrica`, "
                "asi que no se puede construir una instancia por mundo. "
                "Adjuntarsela donde se construye, o correr sin el batch.")
        return [fab() for _ in range(B)]

    def objetivos_robustos(self, policy_fn,
                           periodo_decision: int = WEEKS_PER_YEAR,
                           n_decisiones: int = DECISION_YEARS) -> np.ndarray:
        """Los 7 objetivos robustos de UNA funcion de decision, en convencion NSGA.

        Vive separado de `simulation` porque el experimento del decreto de escasez
        evalua una regla explicita —umbral de SPI12 y vigencia— y no una red de
        214 pesos. Si ese experimento copiara el bucle, volveria a pasar lo de las
        dos `simulation`: el cierre determinista se conecto en una y la otra siguio
        con la cascada sin que nada fallara.

        `periodo_decision` y `n_decisiones` traen por omision el anio y los 33 anios
        del DPS, de modo que la ruta del optimizador queda identica.
        """
        kw_roll = dict(n_years=n_decisiones, action_col_idx=self.action_col_idx,
                       spin_up_years=SPIN_UP_YEARS,
                       periodo_decision=periodo_decision)
        if DPS_ROLLOUT_BATCH:
            # ── LOS MUNDOS JUNTOS, EN UN BATCH POR PASO DE TIEMPO ───────────
            # El rollout es recursivo en el TIEMPO, pero los mundos son
            # independientes entre si. Llamando al MLP con (B, F) en vez de B
            # veces con (1, F) el numero de operaciones de PyTorch baja por B
            # con el mismo trabajo aritmetico: medido, 5,5x.
            #
            # UNA POLITICA POR MUNDO. La politica de crecimiento lleva estado
            # dentro del rollout —capacidad instalada, decision del ultimo
            # compromiso— y lo reinicia al ver year_idx == 0. Intercalando los
            # mundos, un solo objeto repartiria una misma planta entre los doce.
            # `_clonar_politica` entrega B instancias de la misma politica.
            resultados = self.surrogate.rollout_with_policy_batch(
                X_templates=list(self.scenarios),
                policy_fns=self._clonar_politica(policy_fn,
                                                 len(self.scenarios)),
                **kw_roll)
        else:
            resultados = [
                self.surrogate.rollout_with_policy(X_template=X,
                                                   policy_fn=policy_fn,
                                                   **kw_roll)
                for X in self.scenarios]

        all_J = []
        for result, X_scen in zip(resultados, self.scenarios):
            gw = self.surrogate.denormalize_y(result["gw"], kind="gw")
            surf = self.surrogate.denormalize_y(result["surface"], kind="surface")
            # Reparto entre fuentes: cierre determinista o cascada, segun DPS_CIERRE.
            # El cierre necesita el estado subterraneo porque de ahi sale la
            # disponibilidad de cada pozo. Ver `PipeSimulationWEAP.repartir`.
            surf = self.repartir(gw, surf, result["X_used"], X_scen)
            objs = compute_objectives(
                gw_denorm=gw, surf_denorm=surf,
                target_names_gw=self.target_names_gw, target_names_surf=self.target_names_surf,
                actions_history=self._historia_anual(result["actions_history"],
                                                     periodo_decision),
                action_names_order=ACTION_NAMES_BINARY + ACTION_NAMES_QUANTITY,
                decision_start_week=WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR,
                ap_demand_m3s=self._ap_demand(X_scen),
                ap_town_order=self.ap_town_order,
                # La historia SIN agregar y la cadencia, para que el CAPEX por
                # incrementos cobre cada ampliacion aparte: la version anual
                # fusiona dos escalones del mismo anio y pierde el fijo de
                # campania del segundo. Solo la usa la rama de capacidad continua.
                actions_history_dec=result["actions_history"],
                periodo_decision=periodo_decision,
            )
            all_J.append(list(objs.values()))
        A = np.array(all_J, float)                          # (n_scen, 8) convención WEAP
        # J4: factor según cuántas acciones enciende ESTA política (el sesgo del
        # surrogate crece con el nº de acciones; ver config_weap.j4_calibration_factor).
        cal = self.factor_j4(result.get("actions_history"))
        # pasar a convención NSGA (J1,J3 a min) ANTES de mean/std, luego robustez
        # J7 (trabajo agricola) se NIEGA como J1 y J3: es "mas es mejor" y toda
        # esta matriz esta en convencion de minimizacion. Negarlo aunque sea
        # diagnostico evita que una metrica de robustez aplicada despues sobre
        # `_ultimo_M` lea el empleo con el signo invertido.
        M = np.column_stack([-A[:, 0], A[:, 1], -A[:, 2], A[:, 3] * cal,
                             A[:, 4], A[:, 5], A[:, 6],     # J51, J52, J6
                             -A[:, 7]])                     # J7 (max -> neg)
        # La matriz por escenario queda disponible para el que llame: guardarla
        # permite recalcular DESPUES cualquier otra metrica de robustez —CVaR,
        # peor caso— sin re-optimizar. Lo que si depende de la metrica es la
        # BUSQUEDA, porque es la que guia a NSGA.
        self._ultimo_M = M
        robust = M.mean(0) + self.lam * dispersion(M)
        return robust

    @staticmethod
    def _historia_anual(hist: np.ndarray, periodo: int) -> np.ndarray:
        """Historia de acciones en resolucion ANUAL, cualquiera sea la cadencia.

        `cost_calculator` indexa `actions_history` por anio para cobrar el CAPEX en
        la primera activacion. Con decisiones semestrales la historia trae 66 filas
        y esos indices dejarian de ser anios: el CAPEX se descontaria al doble de
        velocidad. Hoy no cambia ningun resultado —el Acuerdo tiene capex 0 y es la
        unica accion encendida en el experimento del decreto— pero lo seria apenas
        se vuelvan a habilitar las obras, y seria un error silencioso.

        Cada decision se asigna al anio calendario en que EMPIEZA, y el anio queda
        activo si lo estuvo en alguna de sus decisiones. Vale para cualquier D,
        divida o no a 52.
        """
        if periodo == WEEKS_PER_YEAR or hist is None or not len(hist):
            return hist
        hist = np.asarray(hist)
        anio = (np.arange(len(hist)) * periodo) // WEEKS_PER_YEAR
        out = np.zeros((int(anio.max()) + 1, hist.shape[1]), dtype=hist.dtype)
        for k, a in enumerate(anio):
            out[a] = np.maximum(out[a], hist[k])
        return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--evaluations", type=int, default=4000)
    p.add_argument("--population", type=int, default=100)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--n_climate", type=int, default=5)
    p.add_argument("--lam", type=float, default=1.0, help="aversión al riesgo (mean + λ·std)")
    p.add_argument("--output", type=Path, default=RESULTS_DIR / f"robust_{int(time.time())}.dat")
    p.add_argument("--checkpoint_every", type=int, default=200,
                   help="evaluaciones entre checkpoints; 0 los desactiva")
    p.add_argument("--no_resume", action="store_true",
                   help="ignora el checkpoint existente y arranca de cero")
    args = p.parse_args()

    np.random.seed(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=args.lam)
    scen, labels = build_scenarios(pipe.surrogate, pipe.feature_names, pipe.X_template,
                                   n_climate=args.n_climate)
    pipe.scenarios = scen
    logger.info("Ensamble robusto: %d escenarios (clima×demanda)  λ=%.2f", len(scen), args.lam)
    for lb in labels:
        logger.info("   - %s", lb)

    problem = PipeProblemWEAP(pipe)

    # ── Reanudación ──────────────────────────────────────────────────────────
    # NSGA-II no guarda estado y el .dat se escribe solo al terminar, de modo que
    # un corte a mitad de camino perdia la corrida entera: 71 h por semilla en la
    # configuracion vigente. Se guarda la poblacion cada `checkpoint_every`
    # evaluaciones, junto con el cache de diagnostico de J1/J6, y al reiniciar se
    # inyecta como poblacion inicial.
    #
    # La reanudacion NO reproduce bit a bit una corrida sin interrupciones: no se
    # restaura el estado del generador aleatorio. Es estadisticamente equivalente
    # —misma poblacion, mismo problema— pero la trayectoria diverge, asi que una
    # corrida reanudada no debe compararse con otra semilla como si fueran
    # replicas exactas del mismo procedimiento.
    ck = args.output.with_suffix(".ckpt")
    hecho = 0
    if ck.exists() and not args.no_resume:
        with open(ck, "rb") as f:
            est = pickle.load(f)
        sols = []
        for v, o in est["population"]:
            sol = Solution(problem)
            sol.variables[:] = list(v)
            sol.objectives[:] = list(o)
            sol.evaluated = True
            sols.append(sol)
        pipe._diag.update({tuple(k): np.asarray(val) for k, val in est["diag"]})
        hecho = int(est["nfe"])
        algo = NSGAII(problem, population_size=args.population,
                      generator=InjectedPopulation(sols))
        logger.info("REANUDANDO desde %s: %d evaluaciones hechas, %d en el cache "
                    "de diagnostico", ck.name, hecho, len(pipe._diag))
    else:
        algo = NSGAII(problem, population_size=args.population)

    def guardar_ck(nfe):
        tmp = ck.with_suffix(".ckpt.tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"nfe": nfe,
                         "population": [(list(x.variables), list(x.objectives))
                                        for x in algo.population],
                         "diag": [(list(k), v.tolist()) for k, v in pipe._diag.items()],
                         "seed": args.seed}, f)
        tmp.replace(ck)          # atomico: un corte durante el volcado no corrompe

    t0 = time.time()
    paso = args.checkpoint_every if args.checkpoint_every > 0 else args.evaluations
    # Contabilidad de evaluaciones tras una reanudacion. Dos hechos de platypus
    # que hay que combinar y que por separado dan resultados equivocados:
    #
    #   1. `algo.nfe` cuenta desde cero en CADA instancia. Tomarlo como el total
    #      dejaba `hecho` clavado en el valor restaurado y el bucle no terminaba.
    #   2. Inicializar con InjectedPopulation consume `population_size` nfe SIN
    #      evaluar nada, porque las soluciones vienen marcadas como evaluadas.
    #      Sumarlo al total daba la corrida por completa sin hacer trabajo: en la
    #      prueba, una reanudacion a mitad de camino "termino" en 0.0 min y dejo
    #      un .dat que parecia valido.
    #
    # El objetivo de esta instancia es por tanto (lo que falta) + (el offset que
    # la inyeccion consume en falso).
    base = hecho
    offset = args.population if base > 0 else 0
    objetivo = (args.evaluations - base) + offset
    while algo.nfe < objetivo:
        algo.run(min(paso, objetivo - algo.nfe))
        hecho = base + algo.nfe - offset
        if args.checkpoint_every > 0:
            guardar_ck(hecho)
            logger.info("checkpoint: %d/%d evaluaciones (%.1f min)",
                        hecho, args.evaluations, (time.time() - t0) / 60)
    el = time.time() - t0
    logger.info("Listo en %.1f min  | frente=%d", el / 60, len(algo.result))

    n_hit = sum(pipe.all_objectives_for(s.variables) is not None for s in algo.result)
    logger.info("Diagnostico (J1, J6) recuperado para %d/%d politicas del frente",
                n_hit, len(algo.result))

    if ck.exists():
        ck.unlink()          # el .dat final reemplaza al checkpoint

    with open(args.output, "wb") as f:
        pickle.dump({"result": [(list(s.variables), list(s.objectives)) for s in algo.result],
                     # los 7 objetivos por politica: los 5 optimizados mas J1 y J6
                     "all_objectives": [
                         (lambda v: None if v is None else list(v))(
                             pipe.all_objectives_for(s.variables))
                         for s in algo.result],
                     "objective_names": OBJECTIVE_NAMES,
                     "objectives_optimized": OBJECTIVES_OPTIMIZED,
                     "objectives_diagnostic": OBJECTIVES_DIAGNOSTIC,
                     "scenarios": labels, "lam": args.lam,
                     "config": vars(args), "elapsed": el}, f)
    logger.info("Guardado: %s", args.output)


if __name__ == "__main__":
    main()
