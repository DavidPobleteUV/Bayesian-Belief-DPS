# -*- coding: utf-8 -*-
"""
dps_restringido.py — DPS con el estado y los levers recortados a mano.

Responde la pregunta que la enumeracion de `decreto_sequia.py` NO puede responder.
Alli se optimiza un PARAMETRO —el umbral— dentro de una forma de regla fijada de
antemano: un corte unico, igual en todo el horizonte y en todos los escenarios. Un
DPS optimiza una FUNCION de decision, y por eso el frente completo busca 214 pesos
en vez de un numero.

La diferencia acota lo que se puede concluir. Una red puede expresar cosas que la
regla no: un umbral que se endurece con los anios, una respuesta que depende de
cuanta infraestructura ya existe, histeresis entre encender y apagar. Si alguna de
esas formas le saca valor al indice, el barrido no lo veria.

    regla pierde  -> "la regla del decreto es demasiado rigida"
    red pierde    -> "el indice no tiene informacion accionable en esta cuenca"

La segunda es la afirmacion general, y es la que necesita este experimento.

La prueba es ASIMETRICA y conviene explotarlo: para REFUTAR que el indice es inutil
basta UNA semilla que supere a la regla (prueba de existencia); para SOSTENERLO
hacen falta varias, porque una sola que no encuentre nada puede ser mala suerte del
optimizador. Por eso se empieza con una o dos semillas de la variante donde el valor
de opcion tendria que aparecer si existe.

El estado lleva las banderas `built_*` de los levers en juego: sin ellas la red no
sabe que obras existen y, siendo la construccion irreversible, estaria redecidiendo
a ciegas. La regla SI tiene esa memoria, de modo que omitirlas haria la comparacion
injusta contra la red y el resultado no diria nada sobre el indice.

    python weap_dps/dps_restringido.py --levers act_acuerdo act_desalacion_completa \
        --evaluations 1000 --seed 42 --out runs_weap/restringido/acu_completa_s42.dat
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

_TH = os.environ.get("DPS_TORCH_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", _TH)
os.environ.setdefault("MKL_NUM_THREADS", _TH)
import torch
torch.set_num_threads(int(_TH))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from platypus import (EpsNSGAII, InjectedPopulation, NSGAII, Problem,
                      Real, Solution)

from weap_dps.action_translator import ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY
from weap_dps.config_weap import (ACTION_NAMES_INFRA, BASE_YEAR, CANONICAL_Q,
                                  CAPEX_ESP_CHICA, CAPEX_ESP_GRANDE,
                                  CAPEX_FIJO_DESAL, CAPEX_FORMA_DESAL,
                                  CAPEX_REF_DESAL, CAPEX_VAR_DESAL,
                                  DECISION_YEARS,
                                  DPS_CAP_CONTINUA, ESCALA_EXP_DESAL,
                                  DPS_ROBUSTEZ, LEVER_DESAL_CONTINUA,
                                  LEVER_DESAL_REDUNDANTE, Q_REF_DESAL,
                                  OBJ_OPT_IDX, OBJECTIVE_NAMES,
                                  OBJECTIVES_DIAGNOSTIC, OBJECTIVES_OPTIMIZED,
                                  CAPEX_FIJO_AMPLIACION, DPS_ESTADO_SEPARADO,
                                  ENVOLVENTE_EJE, ENVOLVENTE_PUNTOS,
                                  EPSILONS_DPS, LIM_PESO, LIM_SESGO,
                                  ENVOLVENTE_TOPE, ESPERA_MIN_AMP_ANIOS,
                                  DPS_ENVOLVENTE_MONOTONA,
                                  FRAC_FIJO_AMPLIACION, LEAD_DESAL,
                                  ACUERDO_TOPE_SPI12, CAP_INICIAL_DESAL,
                                  Q_INICIAL_MAX_DESAL, Q_MAX_DESAL, Q_MIN_DESAL,
                                  Q_PASO_MIN_DESAL, Q_PASO_MAX_DESAL,
                                  USD_CLP_RATE,
                                  WARMUP_WEEKS, WEEKS_PER_YEAR, SPIN_UP_YEARS,
                                  ZARR_TEMPLATE_PATH)
from weap_dps.main_robust_weap import RobustPipeWEAP
from weap_dps.scenario_builder import build_scenarios

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [RESTR] %(levelname)s %(message)s",
                    datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

D_DECRETO = 26


class PipeRestringido(RobustPipeWEAP):
    """RobustPipeWEAP con estado y acciones recortados.

    Reescribe solo `_build_policy_from_params`; toda la evaluacion —rollout, cierre
    determinista, objetivos, agregacion robusta— sigue siendo la heredada, que es
    la misma que usa el frente completo. Asi la comparacion mide la clase de
    politica y no dos tuberias distintas.
    """

    def __init__(self, *a, estado: list[str], levers: list[str], M: int = 8,
                 modo: str = "historica", periodo: int = D_DECRETO, **k):
        super().__init__(*a, **k)
        self.estado, self.levers = list(estado), list(levers)
        self.modo, self.periodo = modo, int(periodo)
        self._series = self._refs = None
        self.policy_M, self.policy_K = int(M), len(self.levers)
        self._qde = dict(zip(ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY))
        faltan = [l for l in self.levers if l not in ACTION_NAMES_BINARY]
        if faltan:
            raise SystemExit(f"levers desconocidos: {faltan}")
        logger.info("Estado restringido (%d): %s", len(self.estado),
                    ", ".join(self.estado))
        logger.info("Levers (%d): %s  | %d parametros",
                    len(self.levers), ", ".join(self.levers), self.n_params())
        self._mask1 = self._mask2 = None
        if DPS_ESTADO_SEPARADO:
            self._armar_mascaras()

    def _armar_mascaras(self) -> None:
        """Mascaras de la version SEPARADA: un observable por accion.

        Reparto, segun la tabla de la minuta del 19/11:
          · el indice CORTO (spi_12) -> la accion reversible (act_acuerdo)
          · todo lo demas —indice largo, estado del acuifero y la capacidad ya
            comprometida— -> la accion irreversible (la desaladora)

        Las unidades ocultas se parten en dos mitades, una por accion, y cada
        mitad solo conecta con su propia salida.
        """
        N, M, K = len(self.estado), self.policy_M, self.policy_K
        if LEVER_DESAL_CONTINUA not in self.levers:
            raise SystemExit(
                f"DPS_ESTADO_SEPARADO=1 exige {LEVER_DESAL_CONTINUA} entre los "
                f"levers: sin la accion estructural no hay nada que separar.")
        if "act_acuerdo" not in self.levers:
            raise SystemExit(
                "DPS_ESTADO_SEPARADO=1 exige act_acuerdo entre los levers: la "
                "separacion es justamente entre la accion reversible y la obra.")
        i_ac = self.levers.index("act_acuerdo")
        i_de = self.levers.index(LEVER_DESAL_CONTINUA)
        CORTOS = {"spi_12", "spi_6"}
        largos = [f for f in self.estado
                  if f not in CORTOS and not f.startswith("built_")]
        if not largos:
            raise SystemExit(
                f"DPS_ESTADO_SEPARADO=1 con estado {self.estado}: la obra se "
                f"quedaria sin ningun observable exogeno —solo la capacidad ya "
                f"comprometida— y la politica degeneraria en un calendario fijo. "
                f"La version separada solo tiene sentido con un observable de "
                f"largo plazo (spi_24 o bsat_prom) en el estado.")
        # Mitades de ocultas: [0, M/2) para el acuerdo, [M/2, M) para la obra.
        corte = M // 2
        g_oculta = np.array([i_ac] * corte + [i_de] * (M - corte))
        g_entrada = np.array([i_ac if f in CORTOS else i_de
                              for f in self.estado])
        self._mask1 = (g_entrada[:, None] == g_oculta[None, :]).astype(float)
        self._mask2 = np.zeros((M, K))
        for m in range(M):
            self._mask2[m, g_oculta[m]] = 1.0
        vivos = int(self._mask1.sum() + M + self._mask2.sum() + K)
        logger.info("ESTADO SEPARADO: %s <- %s | %s <- %s | %d de %d parametros "
                    "activos (el resto queda inerte por la mascara)",
                    "act_acuerdo",
                    ", ".join(f for f in self.estado if f in CORTOS) or "NADA",
                    LEVER_DESAL_CONTINUA,
                    ", ".join(f for f in self.estado if f not in CORTOS),
                    vivos, self.n_params())

    def n_params(self) -> int:
        N, M, K = len(self.estado), self.policy_M, self.policy_K
        return N * M + M + M * K + K

    def preparar_indice(self) -> None:
        """Series de precipitacion y gammas por escenario, para el SPI propio.

        El `spi_12` que arma `_extract_state` sale SIEMPRE de la gamma fija del
        registro 1989-2020. La referencia movil es por escenario —la ventana de 30
        anios incluye el futuro simulado de ESE mundo— asi que no cabe ahi y se
        calcula aqui.

        Se calcula tambien en modo `historica`, aunque el estado ya lo traiga: si
        una rama usara el SPI del estado y la otra el propio, cualquier diferencia
        de implementacion se confundiria con el efecto de re-estandarizar, que es
        justo lo que el experimento quiere medir. `verificar_indice` comprueba que
        ambos coincidan.

        VARIAS VENTANAS. Antes aqui solo se armaba `spi_12`, y cualquier otro
        indice nombrado en `--estado` caia en `state.get(f, 0.0)`: el estado del
        emulador trae `spi_12` y `spi_24`, NO `spi_48`, de modo que pedir
        `spi_48` daba una entrada muerta en cero sin que nada avisara. Ahora se
        prepara UNA gamma y UNA serie acumulada por cada indice del estado, con
        la misma maquinaria, para que las ventanas sean comparables en escala y
        la rama movil reajuste todas igual.
        """
        from weap_dps.decreto_sequia import (VENTANAS, precip_escenario,
                                             precip_historica,
                                             referencias_moviles)
        # `spi_12` siempre, aunque el estado no lo pida: `verificar_indice` lo
        # contrasta contra el del emulador y es la unica ventana que el estado
        # del emulador trae con la misma definicion.
        self._indices = ["spi_12"] + [f for f in self.estado
                                      if f in VENTANAS and f != "spi_12"]
        self._w = {n: VENTANAS[n] for n in self._indices}
        self._t0 = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
        self._anio_x0 = BASE_YEAR - self._t0 // WEEKS_PER_YEAR
        cols = list(getattr(self.surrogate, "_st_precip", []))
        self._series = [precip_escenario(self.surrogate, cols, X)
                        for X in self.scenarios]
        gam = json.loads(
            (Path(__file__).resolve().parents[1] / "data_weap" / "reference"
             / "spi_gamma.json").read_text(encoding="utf-8"))["ventanas"]
        faltan = [n for n in self._indices if n not in gam]
        if faltan:
            raise SystemExit(f"spi_gamma.json no tiene la gamma de {faltan}; "
                             f"hay {sorted(gam)}. Reconstruye la referencia con "
                             f"build_spi_reference.py antes de usar ese estado.")
        self._fija = {n: gam[n] for n in self._indices}
        if self.modo == "movil":
            anio_h0, pp_h = precip_historica()
            self._refs = {n: [referencias_moviles(pp_h, anio_h0, s,
                                                  self._anio_x0, self._w[n],
                                                  ref_fija=self._fija[n])
                              for s in self._series] for n in self._indices}
            logger.info("Referencia MOVIL: gamma reajustada en %s con %d anios",
                        "2030/2040/2050", 30)
        else:
            self._refs = {n: [[] for _ in self._series]
                          for n in self._indices}
            logger.info("Referencia FIJA: gamma del registro 1989-2020")
        logger.info("Indices propios del pipe: %s",
                    ", ".join(f"{n} ({self._w[n]} sem)"
                              for n in self._indices))

    def _spi(self, i_scen: int, k: int, nombre: str = "spi_12") -> float:
        from weap_dps.decreto_sequia import spi_de
        w = self._w[nombre]
        t = self._t0 + k * self.periodo
        acc = float(self._series[i_scen][max(0, t - w):t].sum())
        par = self._fija[nombre]
        anio = self._anio_x0 + t // 52
        for a_, p_ in self._refs[nombre][i_scen]:
            if anio >= a_:
                par = p_
        return spi_de(acc, par)

    def verificar_estado(self) -> None:
        """Aborta si un nombre de `--estado` no existe en el estado real.

        `policy_fn` lee con `state.get(f, 0.0)`, de modo que un nombre mal
        escrito NO falla: entrega 0.0 en todas las decisiones de todos los
        escenarios y la corrida termina sin decir nada, con una entrada muerta
        que nadie ve.

        Con `bsat_prom` el dano es peor que una entrada muerta. Su neutro es
        1.0 —el acuifero en su promedio historico— y 0.0 significa
        COMPLETAMENTE DESAGUADO: la red construiria la obra en la primera
        decision de todos los mundos, creyendo una sequia que no existe, y el
        resultado pareceria un hallazgo.
        """
        visto: dict = {}

        def espia(state, k):
            if not visto:
                visto.update(state)
            return {n_: 0.0 for n_ in ACTION_NAMES_BINARY} | \
                   {n_: 0.0 for n_ in ACTION_NAMES_QUANTITY}

        self.surrogate.rollout_with_policy(
            X_template=self.scenarios[0], policy_fn=espia, n_years=1,
            action_col_idx=self.action_col_idx, spin_up_years=SPIN_UP_YEARS,
            periodo_decision=self.periodo)
        # Los indices que el PIPE calcula por su cuenta (`preparar_indice`) no
        # tienen por que estar en el estado del emulador: `spi_48` no lo esta, y
        # sin esta excepcion la corrida abortaria pidiendo una variable que el
        # emulador nunca va a entregar y que la politica igual recibe bien.
        propios = set(getattr(self, "_w", {})) if self._series is not None \
            else set()
        faltan = [f for f in self.estado
                  if not f.startswith("built_") and f not in visto
                  and f not in propios]
        if faltan:
            raise SystemExit(
                "Estas entradas de --estado NO existen en el estado real: "
                + ", ".join(faltan)
                + "\nDisponibles: " + ", ".join(sorted(visto))
                + "\nSe aborta: se leerian como 0.0 en todas las decisiones.")
        muertas = [f for f in self.estado
                   if not f.startswith("built_") and f not in propios
                   and f != "spi_12"
                   and abs(float(visto.get(f, 0.0))) < 1e-12]
        if muertas:
            logger.warning("Entradas en 0.0 exacto en la primera decision: %s. "
                           "Puede ser legitimo, pero revisa que no sea un "
                           "observable que quedo sin referencia.",
                           ", ".join(muertas))
        logger.info("Estado verificado: las %d entradas existen.",
                    len(self.estado))

    def verificar_indice(self, n: int = 8) -> float:
        """Maxima discrepancia entre el SPI propio y el del estado, en modo fijo.

        Si no es ~0, la corrida con referencia fija que ya esta hecha NO es
        comparable con la movil y hay que rehacerla.
        """
        if self.modo != "historica":
            return float("nan")
        peor, vistos = 0.0, 0
        def espia(state, k):
            nonlocal peor, vistos
            if vistos < n and "spi_12" in state:
                peor = max(peor, abs(state["spi_12"] - self._spi(0, k)))
                vistos += 1
            return {n_: 0.0 for n_ in ACTION_NAMES_BINARY} | \
                   {n_: 0.0 for n_ in ACTION_NAMES_QUANTITY}
        self.surrogate.rollout_with_policy(
            X_template=self.scenarios[0], policy_fn=espia, n_years=n,
            action_col_idx=self.action_col_idx, spin_up_years=SPIN_UP_YEARS,
            periodo_decision=self.periodo)
        return peor

    def _build_policy_from_params(self, P: np.ndarray, n_state_features=None):
        N, M, K = len(self.estado), self.policy_M, self.policy_K
        P = np.asarray(P, float)
        assert P.size == self.n_params(), f"P tiene {P.size}, esperaba {self.n_params()}"
        W1 = P[:N * M].reshape(N, M)
        b1 = P[N * M:N * M + M]
        W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
        b2 = P[N * M + M + M * K:]
        if DPS_ESTADO_SEPARADO:
            # UN OBSERVABLE POR ACCION, como la tabla de la minuta del 19/11.
            #
            # No basta enmascarar W1: las unidades ocultas mezclan las entradas y
            # W2 las reparte a las dos salidas, de modo que la informacion se
            # filtra igual. La separacion real exige DOS subredes disjuntas: la
            # mitad de las ocultas recibe solo los observables del Acuerdo y
            # alimenta solo su salida, y la otra mitad lo propio de la planta.
            #
            # Los parametros enmascarados siguen en el vector —el layout no
            # cambia— pero quedan inertes, asi que la dimension EFECTIVA de la
            # busqueda baja a poco mas de la mitad. Es una ineficiencia conocida
            # y preferible a reindexar el vector, que romperia los checkpoints y
            # la comparabilidad con las corridas de estado compartido.
            W1 = W1 * self._mask1
            W2 = W2 * self._mask2
        built: dict[str, float] = {}
        # Capacidad INSTALADA acumulada por obra, en m3/s. Separada de `built`
        # porque son cosas distintas: `built` alimenta el estado de la red y
        # `cap` es la capacidad fisica que no se puede deshacer. Solo se usa con
        # DPS_CAP_CONTINUA.
        cap: dict[str, float] = {}
        # COMPROMISOS: [(k_decision, caudal)] de la desaladora. La obra tarda
        # LEAD_DESAL anios, de modo que lo que se COMPROMETE en la decision k
        # recien entrega agua en k + N_LEAD_DEC. El CAPEX se paga en k, que es
        # cuando se compromete la plata.
        comp: list[tuple[int, float]] = []
        # El lead viene en ANIOS y las decisiones en `periodo` semanas: con
        # periodo 26 y lead 3, son 6 decisiones. Se redondea al entero mas
        # cercano, no se trunca, para no regalar medio periodo de obra.
        N_LEAD_DEC = int(round(LEAD_DESAL * WEEKS_PER_YEAR / self.periodo))
        N_ESPERA_DEC = int(round(ESPERA_MIN_AMP_ANIOS * WEEKS_PER_YEAR
                                 / self.periodo))
        i_scen = [-1]

        def policy_fn(state: dict, k: int) -> dict:
            nonlocal built, cap, comp
            if k == 0:                       # rollout nuevo: nada construido
                built = {}
                cap = {}
                comp = []
                i_scen[0] += 1
                # ── PLANTA YA INSTALADA ─────────────────────────────────────
                # Mismas fechas que `decreto_sequia.ReglaDecreto`, y por la
                # misma razon: un compromiso fechado en -N_LEAD_DEC hace que la
                # planta opere en la decision 0 y que el primer incremento
                # quede libre en -N_LEAD_DEC + N_ESPERA_DEC, o sea 2029, que con
                # el desfase entra en servicio en 2032.
                #
                # Que las dos familias compartan esas dos fechas es lo que
                # vuelve legitima la comparacion: si la red arrancara con la
                # planta en otra fecha, la diferencia de objetivos mezclaria la
                # forma de la politica con el calendario.
                if CAP_INICIAL_DESAL > 0.0:
                    comp = [(-N_LEAD_DEC, CAP_INICIAL_DESAL)]
                    cap[LEVER_DESAL_CONTINUA] = CAP_INICIAL_DESAL
            # El SPI se toma del propio calculo y no del estado, de modo que las
            # ramas fija y movil difieran SOLO en la gamma (ver preparar_indice).
            # CUALQUIER ventana del estado sale del calculo propio, no solo la
            # de 12 meses: `spi_48` no existe en el estado del emulador y antes
            # se leia como 0.0 en todas las decisiones.
            # EL SPI12 SE CALCULA UNA VEZ y se usa en dos sitios: como entrada
            # del estado —si esta en `self.estado`— y como mascara de
            # admisibilidad del Acuerdo (ACUERDO_TOPE_SPI12, mas abajo). La
            # mascara lo necesita SIEMPRE, incluso cuando `spi_12` no es una
            # entrada: el tope del decreto restringe la ACCION, no lo que la red
            # observa. `spi_de` llama a la CDF de una gamma, asi que calcularlo
            # dos veces por decision se nota: son 66 x 12 por evaluacion.
            spi = (self._spi(i_scen[0], k) if self._series is not None
                   else state.get("spi_12", 0.0))
            prop = getattr(self, "_w", {}) if self._series is not None else {}

            def _leer(f):
                if f.startswith("built_"):
                    return built.get("act_" + f[6:], 0.0)
                if f == "spi_12":
                    return spi
                if f in prop:
                    return self._spi(i_scen[0], k, f)
                return state.get(f, 0.0)

            s = np.array([_leer(f) for f in self.estado], float)
            s = np.nan_to_num(s, nan=0.0, posinf=0.0, neginf=0.0)
            pi = 1.0 / (1.0 + np.exp(-(np.tanh(s @ W1 + b1) @ W2 + b2)))

            if DPS_ENVOLVENTE_MONOTONA:
                # Lo que la regla hace con MENOS sequia es un piso para lo que
                # hace con mas. Ver la nota de DPS_ENVOLVENTE_MONOTONA.
                for i_l, lever_ in enumerate(self.levers):
                    eje = ENVOLVENTE_EJE.get(lever_)
                    if eje is None or eje not in self.estado:
                        continue
                    j_eje = self.estado.index(eje)
                    if s[j_eje] >= ENVOLVENTE_TOPE:
                        continue
                    g = np.repeat(s[None, :], ENVOLVENTE_PUNTOS, axis=0)
                    g[:, j_eje] = np.linspace(s[j_eje], ENVOLVENTE_TOPE,
                                              ENVOLVENTE_PUNTOS)
                    pw = 1.0 / (1.0 + np.exp(-(np.tanh(g @ W1 + b1) @ W2 + b2)))
                    pi[i_l] = max(pi[i_l], pw[:, i_l].max())

            actos = {n: 0.0 for n in ACTION_NAMES_BINARY}
            actos.update({n: 0.0 for n in ACTION_NAMES_QUANTITY})
            for i, lever in enumerate(self.levers):
                qn = self._qde[lever]
                if DPS_CAP_CONTINUA and lever == LEVER_DESAL_CONTINUA:
                    # La sigmoide deja de ser un interruptor y pasa a dimensionar:
                    # pi en (0,1) se lee como fraccion de Q_MAX_DESAL.
                    #
                    # Lo que se ESCRIBE es la capacidad INSTALADA, no un caudal
                    # operado. La primera version escribia el instantaneo, con la
                    # idea de que construir es irreversible pero operar es
                    # flexible. Medido sobre 72 trayectorias, eso falla: la
                    # propuesta queda bajo lo instalado en 61 de las 66 decisiones,
                    # 138 L/s por debajo en promedio, porque una sola salida no
                    # puede dimensionar y despachar a la vez y gana el despacho.
                    #
                    # Y el despacho es redundante: `cierre_determinista` ya reparte
                    # por orden de merito contra el deficit semanal, de modo que la
                    # utilizacion de la planta la decide el cierre. Escribir el
                    # instantaneo agregaba un segundo despachador que estrangulaba
                    # una planta ya pagada —el cobro usa el cummax— y dejaba J2 y
                    # J4 referidos a capacidades distintas.
                    #
                    # El paso minimo impide que el ruido de la sigmoide haga trepar
                    # la capacidad por azar: con 66 decisiones, el cummax de una
                    # serie ruidosa tiende al maximo de la serie, no al tamanio que
                    # la red elija. Nadie moviliza una obra por 3 L/s.
                    #
                    # DESFASE DE CONSTRUCCION. La salida de la red es lo que se
                    # COMPROMETE en esta decision; el agua llega N_LEAD_DEC
                    # decisiones despues. Antes la planta entregaba el mismo
                    # semestre en que se decidia y el CAPEX se pagaba tres anios
                    # ANTES, o sea el modelo suponia que alguien habia decidido en
                    # un anio anterior al de la decision. Con el desfase, esperar
                    # cuesta: son tres anios mas de camiones a 8.16 USD/m3.
                    #
                    # `cap` es la capacidad COMPROMETIDA —el techo del ratchet, y
                    # lo que ve el estado, para que la red no vuelva a pedir una
                    # planta que ya esta en obra— y `disp` la DISPONIBLE, que es
                    # la que se escribe en la columna y la que el cierre usa como
                    # capacidad fisica. El cobro conserva su max(0, t - lead): como
                    # la columna ahora muestra la disponibilidad, el pago aterriza
                    # justo en el anio del compromiso.
                    q_op = Q_MAX_DESAL * float(pi[i])
                    if q_op < Q_MIN_DESAL:
                        q_op = 0.0
                    c = cap.get(lever, 0.0)
                    if c <= 0.0:
                        # La planta no nace grande: el PRIMER compromiso se topa.
                        # Se recorta en vez de rechazarse, porque rechazar dejaria
                        # una zona muerta de la sigmoide en la que la red pide una
                        # planta y no obtiene ninguna.
                        q_op = min(q_op, Q_INICIAL_MAX_DESAL)
                    elif Q_PASO_MAX_DESAL is not None:
                        # ── PASO MAXIMO POR CAMPANIA ────────────────────────
                        # Una ampliacion no puede agregar mas de este tanto de
                        # una vez. Con 10 L/s instalados, paso 15 y techo 70,
                        # la capacidad solo puede recorrer 10 -> 25 -> 40 ->
                        # 55 -> 70, y cada escalon paga su propia espera de 5
                        # anios y su propio fijo de campania. Sin esto la red
                        # salta de 25 a 70 en un solo compromiso y el calendario
                        # de obra deja de significar nada.
                        #
                        # Se RECORTA, no se rechaza, por la misma razon que el
                        # tope inicial: rechazar dejaria una zona muerta de la
                        # sigmoide en la que la red pide una ampliacion grande
                        # y no obtiene ninguna, cuando lo que corresponde es
                        # darle la mayor permitida.
                        #
                        # Convive con el paso MINIMO: el recorte puede dejar el
                        # incremento por debajo de Q_PASO_MIN_DESAL solo si el
                        # maximo es menor que el minimo, que es una
                        # configuracion contradictoria y se rechaza al arrancar.
                        q_op = min(q_op, c + Q_PASO_MAX_DESAL)
                    # Espera minima entre campanias: si no han pasado
                    # N_ESPERA_DEC decisiones desde el compromiso anterior, la
                    # peticion se IGNORA y la capacidad queda como esta. No crea
                    # zona muerta: si el estado que la motiva persiste, la red
                    # vuelve a pedirla cuando el plazo se cumpla.
                    libre = (not comp) or (k - comp[-1][0] >= N_ESPERA_DEC)
                    if (q_op > c and libre
                            and (c <= 0.0 or q_op - c >= Q_PASO_MIN_DESAL)):
                        c = q_op
                        comp.append((k, c))
                    cap[lever] = c
                    disp = max((q for kd, q in comp if kd + N_LEAD_DEC <= k),
                               default=0.0)
                    actos[lever] = 1.0 if disp > 0.0 else 0.0
                    actos[qn] = disp
                else:
                    on = float(pi[i] > 0.5)
                    # ── ADMISIBILIDAD DEL ACUERDO ───────────────────────────
                    # El tope NO desplaza el umbral de la red: la enmascara. La
                    # politica sigue pudiendo NO activar estando seco —toda la
                    # region de SPI < tope queda a su criterio— pero no puede
                    # activar estando mas humedo que el decreto. Asi la region
                    # de activacion queda contenida en la del decreto.
                    #
                    # Se aplica a la ACCION y no a los pesos porque un umbral
                    # implicito de una red no es un parametro: es el punto donde
                    # una superficie de dos entradas cruza 0.5, y restringirlo
                    # pediria una restriccion sobre la funcion. Enmascarar la
                    # accion es equivalente mientras la salida sea monotona en el
                    # SPI, y es lo unico implementable como restriccion dura.
                    if (lever == "act_acuerdo"
                            and ACUERDO_TOPE_SPI12 is not None
                            and not (spi < ACUERDO_TOPE_SPI12)):
                        on = 0.0
                    actos[lever] = on
                    actos[qn] = CANONICAL_Q[qn] if on else 0.0
            # Construccion irreversible, OPERACION reversible: `built` es cummax y
            # solo alimenta el estado y el cobro del CAPEX en la primera activacion.
            # No se fuerza `act`, de modo que la red puede apagar una obra y ahorrar
            # el OPEX — una libertad que la regla de umbral NO tiene, y que hay que
            # dejarle para que la comparacion sea un techo y no un empate amanado.
            for lever in ACTION_NAMES_INFRA:
                if DPS_CAP_CONTINUA and lever == LEVER_DESAL_CONTINUA:
                    # Con capacidad continua la bandera de estado deja de ser
                    # "existe la obra" y pasa a ser "cuanta capacidad hay ya",
                    # escalada a [0,1]. Es la informacion que la red necesita
                    # para decidir un INCREMENTO y no una construccion: sin ella
                    # no puede distinguir una planta de 50 L/s de una de 300.
                    built[lever] = cap.get(lever, 0.0) / Q_MAX_DESAL
                else:
                    built[lever] = max(built.get(lever, 0.0),
                                       actos.get(lever, 0.0))
            if actos.get("act_desalacion_completa", 0.0) == 1.0:
                actos["act_desalacion_costera"] = 0.0       # R1 del catalogo
                actos["q_desalacion_costera"] = 0.0
            return actos

        # FABRICA PARA EL ROLLOUT POR LOTES. `policy_fn` lleva estado dentro de
        # un rollout —la capacidad `c` ya instalada y la decision del ultimo
        # compromiso— y lo reinicia al ver year_idx == 0. Corriendo los mundos
        # juntos hace falta UNA INSTANCIA POR MUNDO, o los doce se repartirian
        # la misma planta. `_clonar_politica` llama a esto para fabricarlas.
        # Se recrea desde los MISMOS parametros, de modo que las B copias son
        # la misma politica con estados separados.
        policy_fn._fabrica = lambda: self._build_policy_from_params(
            P, n_state_features)
        return policy_fn


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--levers", nargs="+", default=["act_acuerdo",
                                                   "act_desalacion_completa"])
    p.add_argument("--estado", nargs="+", default=None,
                   help="por omision: spi_12 mas una bandera built_ por obra")
    p.add_argument("--hidden", type=int, default=8)
    p.add_argument("--evaluations", type=int, default=1000)
    p.add_argument("--population", type=int, default=50)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--lam", type=float, default=1.0)
    p.add_argument("--periodo", type=int, default=D_DECRETO,
                   help="cadencia de decision en semanas (26 = la del decreto)")
    p.add_argument("--modo", choices=("historica", "movil"), default="historica",
                   help="referencia del SPI12: gamma fija 1989-2020, o reajustada "
                        "en 2030/2040/2050 con los 30 anios previos")
    p.add_argument("--checkpoint_every", type=int, default=100)
    p.add_argument("--no_resume", action="store_true")
    p.add_argument("--desde", type=Path, default=None,
                   help="continuar desde el frente de un .dat anterior, "
                        "inyectandolo como poblacion inicial")
    p.add_argument("--hechas", type=int, default=0,
                   help="evaluaciones ya hechas por la corrida de --desde, para "
                        "los .dat anteriores a que se guardara 'nfe_total'")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()

    if a.estado is None:
        a.estado = ["spi_12"] + [f"built_{l[4:]}" for l in a.levers
                                 if l in ACTION_NAMES_INFRA]

    if DPS_CAP_CONTINUA:
        # Con capacidad continua la planta chica deja de existir como obra
        # aparte: el cierre suma los dos cupos, de modo que tenerlas ambas
        # seria la misma variable de decision escrita dos veces y el frente
        # quedaria con un grado de libertad fantasma.
        if LEVER_DESAL_REDUNDANTE in a.levers:
            raise SystemExit(
                f"DPS_CAP_CONTINUA=1 y {LEVER_DESAL_REDUNDANTE} entre los "
                f"levers: parametrizacion redundante. Con tamanio libre basta "
                f"{LEVER_DESAL_CONTINUA}, que cubre de 0 a "
                f"{Q_MAX_DESAL:.2f} m3/s.")
        if LEVER_DESAL_CONTINUA not in a.levers:
            raise SystemExit(
                f"DPS_CAP_CONTINUA=1 pero {LEVER_DESAL_CONTINUA} no esta "
                f"entre los levers: la variable de capacidad no se usaria y "
                f"la corrida seria identica a la del catalogo.")
        estructural = f"built_{LEVER_DESAL_CONTINUA[4:]}"
        if estructural not in a.estado:
            raise SystemExit(
                f"DPS_CAP_CONTINUA=1 exige {estructural} en el estado: es la "
                f"capacidad YA instalada, y sin ella la red no puede decidir "
                f"un incremento, solo un nivel absoluto que reescribiria en "
                f"cada decision.")
        # El mensaje tiene que describir la forma ACTIVA. Imprimir siempre los
        # parametros de la ley de potencia —referencia y exponente— cuando la
        # forma en uso es la afin deja un registro que contradice al calculo.
        if CAPEX_FORMA_DESAL == "potencia":
            forma = (f"CAPEX = {CAPEX_REF_DESAL / 1e9:.1f}e9 * "
                     f"(Q/{Q_REF_DESAL:.2f})^{ESCALA_EXP_DESAL:.3f}")
        else:
            forma = (f"CAPEX = {CAPEX_FIJO_DESAL / 1e9:.2f}e9 fijos + "
                     f"{CAPEX_VAR_DESAL / 1e9:.1f}e9 por m3/s")
        logger.info("CAPACIDAD CONTINUA: %s dimensiona de 0 a %.2f m3/s "
                    "(min %.3f) | forma %s, %s | %.0f y %.0f USD/(m3/dia) en "
                    "%.2f y %.2f m3/s | el estado %s trae la capacidad "
                    "instalada escalada a [0,1]",
                    LEVER_DESAL_CONTINUA, Q_MAX_DESAL, Q_MIN_DESAL,
                    CAPEX_FORMA_DESAL, forma, CAPEX_ESP_CHICA,
                    CAPEX_ESP_GRANDE, Q_REF_DESAL,
                    CANONICAL_Q["q_desalacion_completa"], estructural)
        logger.info("TOPE INICIAL: el primer compromiso se recorta a %.0f L/s; "
                    "de ahi puede crecer hasta %.0f L/s",
                    Q_INICIAL_MAX_DESAL * 1000, Q_MAX_DESAL * 1000)
        logger.info("ESPERA ENTRE CAMPANIAS: %.1f anios = %d decisiones desde el "
                    "compromiso anterior; las peticiones mas tempranas se ignoran",
                    ESPERA_MIN_AMP_ANIOS,
                    int(round(ESPERA_MIN_AMP_ANIOS * WEEKS_PER_YEAR / a.periodo)))
        logger.info("AMPLIACION: paso minimo %.0f L/s | cada campania posterior "
                    "a la primera paga %.0f%% de los %.2fe9 fijos = %.2fe9 CLP "
                    "(%.2f MUSD) | se escribe la capacidad DISPONIBLE, el "
                    "despacho lo decide el cierre por orden de merito",
                    Q_PASO_MIN_DESAL * 1000, 100 * FRAC_FIJO_AMPLIACION,
                    CAPEX_FIJO_DESAL / 1e9, CAPEX_FIJO_AMPLIACION / 1e9,
                    CAPEX_FIJO_AMPLIACION / USD_CLP_RATE / 1e6)
        # Una corrida de 60 h tiene que dejar constancia de su configuracion en
        # su propio log: si la variable no viajo al proceso hijo, se descubre en
        # el primer minuto y no al leer el frente tres dias despues.
        logger.info("FORMA DE LA REGLA: envolvente monotona %s | caja de pesos "
                    "+-%.1f, de sesgos %s",
                    "SI" if DPS_ENVOLVENTE_MONOTONA else "no", LIM_PESO,
                    f"+-{LIM_SESGO:.1f}" if LIM_SESGO is not None
                    else "la misma")
        # Se registra porque cambia la TRAYECTORIA posible de la obra y no solo
        # su costo: con un paso maximo la planta no puede terminarse de una vez,
        # y una corrida con y otra sin el no son comparables aunque todo lo
        # demas coincida.
        logger.info("PASO MAXIMO: %s", "sin limite, una sola campania puede "
                    "llevar la planta del minimo al techo"
                    if Q_PASO_MAX_DESAL is None else
                    f"cada campania agrega a lo sumo "
                    f"{Q_PASO_MAX_DESAL * 1000:.0f} L/s"
                    + (f"; con el paso minimo en "
                       f"{Q_PASO_MIN_DESAL * 1000:.0f} L/s los escalones son "
                       f"EXACTOS" if abs(Q_PASO_MAX_DESAL
                                         - Q_PASO_MIN_DESAL) < 1e-12 else ""))
        # Las dos del experimento de la planta chica. Se registran porque un
        # valor mal puesto no produce ningun error: la corrida termina bien y
        # devuelve otro experimento.
        if CAP_INICIAL_DESAL > 0.0:
            n_lead = int(round(LEAD_DESAL * WEEKS_PER_YEAR / a.periodo))
            n_esp = int(round(ESPERA_MIN_AMP_ANIOS * WEEKS_PER_YEAR / a.periodo))
            logger.info("PLANTA INICIAL: %.0f L/s operando desde %d sin haber "
                        "sido decidida, con su CAPEX cobrado en t=0 | primer "
                        "incremento libre en %d, en servicio en %d",
                        CAP_INICIAL_DESAL * 1000, BASE_YEAR,
                        BASE_YEAR + (n_esp - n_lead) * a.periodo // WEEKS_PER_YEAR,
                        BASE_YEAR + n_esp * a.periodo // WEEKS_PER_YEAR)
        logger.info("TOPE DEL ACUERDO: %s",
                    "sin tope, la red decide en todo el rango de SPI12"
                    if ACUERDO_TOPE_SPI12 is None else
                    f"solo puede activarse con SPI12 < {ACUERDO_TOPE_SPI12:+.3f}; "
                    "por encima la accion se enmascara a 0")
        logger.info("DESFASE DE CONSTRUCCION: lead %d anios = %d decisiones de "
                    "%d semanas | lo comprometido en k entrega agua en "
                    "k+%d y se PAGA en k | el estado trae la capacidad "
                    "COMPROMETIDA, para que la red no pida de nuevo una planta "
                    "ya en obra",
                    LEAD_DESAL,
                    int(round(LEAD_DESAL * WEEKS_PER_YEAR / a.periodo)),
                    a.periodo,
                    int(round(LEAD_DESAL * WEEKS_PER_YEAR / a.periodo)))
    np.random.seed(a.seed)

    pipe = PipeRestringido(template_path=ZARR_TEMPLATE_PATH, lam=a.lam,
                           estado=a.estado, levers=a.levers, M=a.hidden,
                           modo=a.modo, periodo=a.periodo)
    sow, et = build_scenarios(pipe.surrogate, pipe.feature_names,
                              pipe.X_template, n_climate=5)
    pipe.scenarios = sow
    pipe.preparar_indice()
    pipe.verificar_estado()
    d = pipe.verificar_indice()
    if a.modo == "historica":
        logger.info("SPI propio contra el del estado: discrepancia maxima %.2e", d)
        if d > 1e-6:
            logger.warning("NO coinciden: esta corrida no es comparable con la "
                           "que uso el SPI del estado")
    t0_sem = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
    n_dec = (pipe.X_template.shape[0] - t0_sem) // a.periodo
    logger.info("%d escenarios | cadencia %d semanas | %d decisiones por rollout",
                len(sow), a.periodo, n_dec)

    logger.info("Robustez: media + %.2f * %s  | %d escenarios: %s",
                a.lam, DPS_ROBUSTEZ, len(sow), ", ".join(et))
    por_escenario: dict = {}

    class Prob(Problem):
        def __init__(self):
            super().__init__(pipe.n_params(), len(OBJ_OPT_IDX))
            # CAJA DISTINTA PARA LOS SESGOS.
            #
            # Con la caja unica de +-3 para los 26 parametros, medido sobre las
            # 100 politicas del frente de planta acotada: los pesos de entrada
            # colapsan a 0,15 de mediana y los SESGOS suben a 2,32, con el 44 %
            # por encima de 2,4. Como las entradas estan estandarizadas (SPI de
            # desviacion 1, capacidad en [0,14; 1]), un sesgo de 2,65 satura la
            # tanh el solo: 163 de 400 unidades quedaron saturadas en mas de la
            # mitad del espacio de estados, y una unidad saturada es una
            # constante que ya no transmite su entrada.
            #
            # Acotar SOLO los sesgos deja la misma capacidad expresiva en los
            # pesos y le quita al optimizador el atajo de apagar una unidad.
            lim = [LIM_PESO] * pipe.n_params()
            if LIM_SESGO is not None:
                Ne, Me, Ke = len(pipe.estado), pipe.policy_M, pipe.policy_K
                for i in range(Ne * Me, Ne * Me + Me):          # b1
                    lim[i] = LIM_SESGO
                for i in range(Ne * Me + Me + Me * Ke, pipe.n_params()):  # b2
                    lim[i] = LIM_SESGO
            self.types[:] = [Real(-v, v) for v in lim]
            self.directions[:] = [Problem.MINIMIZE] * len(OBJ_OPT_IDX)

        def evaluate(self, sol):
            P = np.array(sol.variables, float)
            J = pipe.objetivos_robustos(pipe._build_policy_from_params(P),
                                        periodo_decision=a.periodo,
                                        n_decisiones=n_dec)
            k = pipe._key(P)
            pipe._diag[k] = J.copy()
            # Los 7 objetivos en CADA escenario, no solo el agregado: con esto
            # cualquier otra metrica de robustez se recalcula despues sin correr
            # nada. Son 12x7 numeros por politica, peso despreciable.
            por_escenario[k] = pipe._ultimo_M.copy()
            sol.objectives[:] = [J[i] for i in OBJ_OPT_IDX]

    def _algoritmo(prob, pob, gen):
        """eps-NSGA-II si hay epsilons definidos; si no, el NSGA-II de siempre."""
        kw = {"population_size": pob}
        if gen is not None:
            kw["generator"] = gen
        if EPSILONS_DPS:
            if len(EPSILONS_DPS) != len(OBJ_OPT_IDX):
                raise SystemExit(
                    f"DPS_EPSILONS trae {len(EPSILONS_DPS)} valores y hay "
                    f"{len(OBJ_OPT_IDX)} objetivos: {OBJ_OPT_IDX}")
            logger.info("eps-NSGA-II  epsilons = %s",
                        ", ".join(f"{e:.4g}" for e in EPSILONS_DPS))
            return EpsNSGAII(prob, epsilons=list(EPSILONS_DPS), **kw)
        logger.info("NSGA-II simple (dominancia estricta)")
        return NSGAII(prob, **kw)

    problem = Prob()
    ck = a.output.with_suffix(".ckpt")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    hecho = 0
    est = None
    if ck.exists() and not a.no_resume:
        est = pickle.load(open(ck, "rb"))
    elif a.desde is not None:
        # Continuar una corrida ya cerrada. Al terminar, el codigo borra el .ckpt
        # y deja el .dat, de modo que subir el presupuesto reiniciaria desde cero
        # y tiraria lo ya hecho. Se arma el mismo diccionario que el checkpoint
        # con el frente del .dat: la busqueda sigue en vez de empezar de nuevo.
        #
        # Cada semilla continua SU propia corrida, asi que las cinco siguen siendo
        # independientes entre si y el CV del hipervolumen conserva su sentido.
        d0 = pickle.load(open(a.desde, "rb"))
        est = {"nfe": int(d0.get("nfe_total") or 0),
               "population": d0["result"],
               "diag": [(list(np.round(np.asarray(v, float), 12)), list(o))
                        for (v, _), o in zip(d0["result"], d0["all_objectives"])
                        if o is not None]}
        if est["nfe"] == 0 and not a.hechas:
            raise SystemExit(
                f"{a.desde.name} no trae 'nfe_total' (lo escriben las corridas "
                f"posteriores a este cambio). Pasa --hechas con las evaluaciones "
                f"que ya tenia esa corrida.")
        logger.info("CONTINUANDO desde %s: %d politicas inyectadas, "
                    "%d evaluaciones previas", a.desde.name,
                    len(d0["result"]), est["nfe"])
    if a.hechas and est is not None:
        est["nfe"] = a.hechas
    if est is not None:
        sols = []
        for v, o in est["population"]:
            s = Solution(problem)
            s.variables[:], s.objectives[:] = list(v), list(o)
            s.evaluated = True
            sols.append(s)
        pipe._diag.update({tuple(k): np.asarray(v) for k, v in est["diag"]})
        hecho = int(est["nfe"])
        algo = _algoritmo(problem, a.population, InjectedPopulation(sols))
        logger.info("Arrancando con %d evaluaciones ya hechas", hecho)
    else:
        algo = _algoritmo(problem, a.population, None)

    t0 = time.time()
    base, offset = hecho, (a.population if hecho else 0)
    objetivo = (a.evaluations - base) + offset
    while algo.nfe < objetivo:
        algo.run(min(a.checkpoint_every, objetivo - algo.nfe))
        hecho = base + algo.nfe - offset
        tmp = ck.with_suffix(".ckpt.tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"nfe": hecho, "seed": a.seed,
                         "population": [(list(x.variables), list(x.objectives))
                                        for x in algo.population],
                         "diag": [(list(k), v.tolist())
                                  for k, v in pipe._diag.items()]}, f)
        tmp.replace(ck)
        logger.info("checkpoint: %d/%d (%.1f min)", hecho, a.evaluations,
                    (time.time() - t0) / 60)

    if ck.exists():
        ck.unlink()
    with open(a.output, "wb") as f:
        pickle.dump({"result": [(list(s.variables), list(s.objectives))
                                for s in algo.result],
                     "all_objectives": [pipe.all_objectives_for(s.variables)
                                        for s in algo.result],
                     "objective_names": OBJECTIVE_NAMES,
                     "objectives_optimized": OBJECTIVES_OPTIMIZED,
                     "objectives_diagnostic": OBJECTIVES_DIAGNOSTIC,
                     "por_escenario": [por_escenario.get(pipe._key(s.variables))
                                       for s in algo.result],
                     "etiquetas_sow": et, "robustez": DPS_ROBUSTEZ, "lam": a.lam,
                     # Total acumulado, para que `--desde` pueda continuar sin
                     # que haya que recordar cuantas evaluaciones llevaba.
                     "nfe_total": a.evaluations,
                     "estado": a.estado, "levers": a.levers, "modo": a.modo,
                     "periodo": a.periodo, "seed": a.seed,
                     "elapsed": time.time() - t0}, f)
    logger.info("Listo en %.1f min | frente=%d -> %s",
                (time.time() - t0) / 60, len(algo.result), a.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
