# -*- coding: utf-8 -*-
"""
decreto_sequia.py — DPS simplificado: la regla del decreto de escasez.

Una sola variable de observacion (SPI12), una sola accion (el Acuerdo agro->AP) y
una regla explicita de dos parametros:

    si SPI12 < umbral  ->  el Acuerdo rige por D semanas; al vencer se revisa.

D es a la vez la VIGENCIA y el PERIODO DE REVISION, de modo que la regla se
renueva sola mientras el indice siga bajo el umbral. El decreto chileno fija
D = 26 semanas y el umbral en -1.04 (15% de excedencia en la normal estandar;
el decreto no se define formalmente por SPI, esta es su operacionalizacion).

Factorial 2^3 — referencia del SPI x umbral x vigencia:

    caso 1  historica  -1.04  26      caso 5  historica  -1.04  libre
    caso 2  movil      -1.04  26      caso 6  movil      -1.04  libre
    caso 3  historica  libre  26      caso 7  historica  libre  libre
    caso 4  movil      libre  26      caso 8  movil      libre  libre

Los ocho NO se corren por separado: salen de DOS superficies (umbral x D), una por
referencia del SPI. Cada caso es una lectura de esas superficies —una celda, una
fila, una columna o la superficie entera— y por eso las comparaciones entre casos
son exactas por construccion y no entre corridas distintas. La grilla incluye
-1.04 y 26 EXACTOS para que los casos del decreto sean celdas identificadas.

Las dos referencias del SPI:

  historica  la gamma de `build_spi_reference` (registro 1989-2020), fija para
             todo el horizonte. Es la misma que usa el DPS completo, de modo que
             el experimento y el frente hablan del mismo indice.
  movil      la gamma se reajusta en 2030, 2040 y 2050 con los 30 anios previos,
             empalmando registro observado y futuro simulado del propio escenario.
             Tiene una consecuencia que conviene anticipar y no descubrir: bajo un
             clima que se seca, re-estandarizar convierte la sequia en la nueva
             normalidad y el gatillo se dispara MENOS con el tiempo.

Uso:
    python weap_dps/decreto_sequia.py --modo historica --workers 5
    python weap_dps/decreto_sequia.py --modo movil --duraciones 26 --workers 5
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

UMBRAL_DECRETO = -1.04
D_DECRETO = 26
CORTES = (2030, 2040, 2050)      # anios-agua en que se reajusta la gamma movil
VENTANA_ANIOS = 30               # cuantos anios previos entran en el reajuste
# Ventana de acumulacion del indice. El SPI24 integra dos anios, de modo que
# responde mas lento y filtra la variabilidad interanual: es otro INDICADOR, no
# una relajacion de la regla, y por eso se corre como rama paralela y no como un
# peldano mas de la escalera de experimentos.
VENTANAS = {"spi_12": 52, "spi_24": 104, "spi_48": 208}


def rolling_sum(v: np.ndarray, n: int) -> np.ndarray:
    c = np.cumsum(np.insert(np.asarray(v, float), 0, 0.0))
    out = np.full(len(v), np.nan)
    out[n - 1:] = c[n:] - c[:-n]
    return out


def ajustar_gamma(acc: np.ndarray, w: int) -> dict:
    """Replica EXACTA del ajuste de `build_spi_reference`.

    Cualquier diferencia de metodo entre la referencia fija y la movil se
    confundiria con el efecto que el experimento quiere medir.
    """
    from scipy import stats
    acc = acc[np.isfinite(acc)]
    a, _, escala = stats.gamma.fit(acc[acc > 0], floc=0.0)
    return {"semanas": w, "forma": float(a), "escala": float(escala),
            "prob_cero": float((acc <= 0).mean()), "n": int(len(acc))}


def spi_de(acc: float, par: dict) -> float:
    from scipy import stats
    q0 = par.get("prob_cero", 0.0)
    cdf = q0 + (1 - q0) * stats.gamma.cdf(acc, par["forma"], loc=0.0,
                                          scale=par["escala"])
    return float(stats.norm.ppf(np.clip(cdf, 1e-6, 1 - 1e-6)))


def precip_historica() -> tuple[int, np.ndarray]:
    """Precipitacion media de cuenca del registro observado, y su anio inicial."""
    import zarr
    from weap_dps.build_spi_reference import HIST
    Z = zarr.open_group(str(HIST), mode="r")
    f = list(Z.attrs["feature_names"])
    sub = [i for i, n in enumerate(f) if n.startswith("Precipitation__Subcuenca_")]
    pp = np.nan_to_num(Z["X"][0])[:, sub].mean(axis=1)
    anio0 = int(str(Z.attrs["weekly_index_start"])[:4])
    return anio0, pp


def precip_escenario(surr, cols: list[int], X_scen: np.ndarray) -> np.ndarray:
    """Precipitacion media de cuenca del escenario, en mm/semana desnormalizados."""
    pp = surr.denormalize_x_cols(X_scen, cols)
    return np.maximum(np.nan_to_num(pp), 0.0).mean(axis=1)


def ruta_bsat_ref() -> Path:
    """El MISMO archivo de referencia que resuelve `mlp_surrogate`.

    Si aqui se leyera otro json, el denominador historico de esta re-
    estandarizacion no seria el que normaliza el `bsat_prom` que llega en el
    estado, y el cociente quedaria descentrado por construccion.
    """
    r = os.environ.get("DPS_BSAT_REF", "")
    if r:
        return Path(r)
    return (Path(__file__).resolve().parents[1] / "data_weap" / "reference"
            / "bsat_ratio.json")


_BSAT_HIST: dict[str, tuple[int, np.ndarray]] = {}


def serie_bsat_historica(ruta: str | None = None) -> tuple[int, np.ndarray]:
    """Cociente de espesor saturado OBSERVADO, semanal, promediado entre pozos.

    Es el analogo de `precip_historica` para el indicador de stock: el registro
    contra el cual se reajusta la referencia movil. Se reconstruye con la misma
    definicion del json —media movil de `TOP - prof - BOTM` sobre `ventana`
    semanas, dividida por el `denom` de cada pozo— de modo que coincide, semana
    a semana, con lo que el emulador reporta como `bsat_prom` sobre el registro.
    """
    ruta = str(ruta or ruta_bsat_ref())
    if ruta in _BSAT_HIST:
        return _BSAT_HIST[ruta]
    from weap_dps.build_bsat_reference import registro
    from weap_dps.build_sgi_reference import media_ventana
    ref = json.loads(Path(ruta).read_text(encoding="utf-8"))
    W = int(ref["ventana"])
    cob = float(ref.get("cobertura_min", 0.5))
    pozos = list(ref["pozos"].values())
    anio0, P = registro([p["feature"] for p in pozos])
    razones = []
    for i, p in enumerate(pozos):
        prof = P[:, i].astype(float)
        val = np.isfinite(prof) & (prof != 0.0)
        b = np.where(val, p["top"] - prof - p["botm"], np.nan)
        razones.append(media_ventana(b, W, cob) / p["denom"])
    # Las primeras W semanas no tienen ventana completa en NINGUN pozo, de modo
    # que esas columnas son todas NaN y `nanmean` avisa. Es esperado: el tramo
    # queda NaN y se filtra al promediar. Se silencia para no ensuciar el log.
    with np.errstate(invalid="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            R = np.nanmean(np.vstack(razones), axis=0)
    out = (int(anio0), R)
    _BSAT_HIST[ruta] = out
    return out


def acc_del_umbral(par: dict, umbral: float = UMBRAL_DECRETO,
                   lo: float = 1.0, hi: float = 5000.0) -> float:
    """Los mm acumulados que dan exactamente `umbral` bajo la gamma `par`.

    Es la forma OPERATIVA de leer una referencia: no «que forma y escala tiene»
    sino «cuanto tiene que llover para que el decreto se active». Dos gammas
    muy distintas pueden exigir los mismos mm, y entonces son la misma regla.
    Se invierte por biseccion porque `spi_de` es monotona creciente en acc.
    """
    for _ in range(80):
        md = (lo + hi) / 2
        if spi_de(md, par) < umbral:
            lo = md
        else:
            hi = md
    return (lo + hi) / 2


def referencias_moviles(pp_hist: np.ndarray, anio_h0: int,
                        pp_scen: np.ndarray, anio_x0: int,
                        w: int,
                        ref_fija: dict | None = None,
                        trinquete: bool = True) -> list[tuple[int, dict]]:
    """(anio_desde, gamma) para cada reajuste, empalmando registro y escenario.

    El empalme corta el registro observado donde empieza el escenario: antes de
    `anio_x0` manda lo observado, desde ahi el futuro simulado de ESTE escenario.
    Por eso las referencias moviles son por escenario y no globales.

    EL TRINQUETE. Reajustar la gamma mueve dos cosas a la vez: la media baja
    —el clima se seca— pero la dispersion se encoge mas rapido todavia, de modo
    que el coeficiente de variacion cae. Lo primero RELAJA la exigencia (con una
    normal mas seca, el mismo anio se lee menos anomalo) y lo segundo la
    ENDURECE (una distribucion mas angosta mete el mismo valor mas adentro de la
    cola). En el reajuste de 2030 del run 45 los dos efectos se cancelan y el
    segundo gana por medio milimetro: la referencia movil terminaba exigiendo
    110,1 mm contra los 109,6 de la fija, o sea el decreto se volvia MAS
    exigente por haber actualizado la normal. Eso no es lo que una normal movil
    pretende hacer y no se puede defender ante un regante.

    Con `trinquete`, la referencia efectiva de cada corte es la que exige MENOS
    mm entre la nueva y la vigente, de modo que la exigencia solo puede
    aflojarse. Necesita `ref_fija` para tener un punto de partida; sin ella el
    trinquete arranca en el primer reajuste y solo impide retrocesos entre
    cortes sucesivos.
    """
    corte_h = max(0, (anio_x0 - anio_h0) * 52)
    larga = np.concatenate([pp_hist[:corte_h], pp_scen])      # desde anio_h0
    acc = rolling_sum(larga, w)
    refs = []
    vigente = ref_fija
    for anio in CORTES:
        fin = (anio - anio_h0) * 52
        ini = max(0, fin - VENTANA_ANIOS * 52)
        tramo = acc[ini:fin]
        tramo = tramo[np.isfinite(tramo)]
        if len(tramo) < 10 * 52:            # ventana demasiado corta para ajustar
            continue
        nueva = ajustar_gamma(tramo, w)
        if trinquete and vigente is not None:
            if acc_del_umbral(nueva) > acc_del_umbral(vigente):
                nueva = vigente             # el reajuste endurecia: se descarta
        vigente = nueva
        refs.append((anio, nueva))
    return refs


class ReglaDecreto:
    """La funcion de decision del decreto, con la firma que espera el rollout.

    Mantiene un indice de escenario porque la referencia movil y la serie de
    precipitacion son PROPIAS de cada escenario, mientras `objetivos_robustos`
    entrega una sola funcion para los N rollouts. Se detecta igual que el estado
    `built` de la politica del DPS: un rollout nuevo empieza en k = 0.
    """

    def __init__(self, umbrales: dict, D: int, series: list[np.ndarray],
                 refs_por_escenario: list[list[tuple[int, dict]]],
                 ref_fija: dict, t0: int, anio_x0: int, w: int,
                 obs: dict | None = None,
                 refs_w: dict | None = None,
                 ref_fija_w: dict | None = None,
                 q_over: dict | None = None,
                 crecimiento: dict | None = None):
        from weap_dps.config_weap import (ACTION_NAMES_BINARY, ACTION_NAMES_INFRA,
                                          ACTION_NAMES_QUANTITY, CANONICAL_Q,
                                          BASE_YEAR)
        self.umbrales = {k: float(v) for k, v in umbrales.items()}
        self.D = int(D)
        self.series, self.refs = series, refs_por_escenario
        self.ref_fija, self.t0, self.anio_x0 = ref_fija, t0, anio_x0
        self.w = int(w)
        # ── Observable POR LEVER ────────────────────────────────────────────
        # `obs[lever] = (observable, modo)`, con observable en {spi_12, spi_24,
        # bsat} y modo en {historica, movil}. Sin esto todos los levers
        # compartian un unico indice, una unica ventana y un unico modo, y la
        # regla del tipo 2 —Acuerdo con SPI12 movil + desaladora con SPI24
        # fija— no era expresable: la decision operativa y la estructural
        # necesitan temporalidades distintas, que es justamente la hipotesis.
        # Sin `obs` el comportamiento es identico al anterior.
        self.obs = dict(obs or {})
        self.refs_w = refs_w or {self.w: refs_por_escenario}
        self.ref_fija_w = ref_fija_w or {self.w: ref_fija}
        malos = [p for o, _ in self.obs.values() for p in str(o).split("+")
                 if p not in ("bsat", "sgi")
                 and VENTANAS.get(p) not in self.ref_fija_w]
        if malos:
            raise SystemExit(
                f"Sin referencia para {sorted(set(malos))}. `construir` debe "
                "preparar las gammas de esas ventanas.")
        # ─── LA CAPACIDAD DE LA OBRA, AHORA PARAMETRIZABLE ──────────────────
        # `self.q` es lo que la linea `actos[self._qde[lever]] = self.q[...]`
        # escribe cuando el gatillo esta activo. Con CANONICAL_Q la regla solo
        # puede construir la planta COMPLETA de 0.3 m3/s, y eso sesga cualquier
        # comparacion con el DPS: `config_weap` tiene medido que el deficit de
        # agua potable llega a cero exacto en 0.15 m3/s y de 0.15 a 0.40 no
        # cambia nada, o sea que la regla construye el DOBLE de lo necesario y
        # paga el CAPEX de eso. Sin este override, el DPS le gana por elegir el
        # tamanio y no por condicionar la decision al estado, que es la pregunta
        # del experimento.
        self.bin, self.qnt = ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY
        self.q = dict(CANONICAL_Q)
        if q_over:
            self.q.update({k: float(v) for k, v in q_over.items()})

        # ─── OBRA QUE CRECE POR ETAPAS ──────────────────────────────────────
        # Apagado por omision: sin `crecimiento` la obra se construye una vez y
        # queda fija, que es como se corrieron el Caso 1 y el Caso 2.
        #
        # El desfase y el techo NO son parametros de la politica sino del mundo,
        # asi que se leen de config_weap y no de la grilla: cambiarlos seria
        # cambiar la tecnologia, no la decision.
        self.crece = bool(crecimiento)
        if self.crece:
            from weap_dps.config_weap import (LEAD_DESAL, Q_MAX_DESAL,
                                              WEEKS_PER_YEAR)
            self.c1 = float(crecimiento["c1"])
            self.paso = float(crecimiento["paso"])
            self.techo = float(crecimiento.get("techo", Q_MAX_DESAL))
            # La espera se da en ANIOS porque es como se discute una politica, y
            # se convierte a decisiones con la vigencia D de esta misma celda.
            # Minimo 1: con D=104 una espera de 3 anios es menos de una decision
            # y redondearia a 0, dejando que la planta crezca en cada revision.
            self.espera_dec = max(1, int(round(
                float(crecimiento["espera_anios"]) * WEEKS_PER_YEAR / self.D)))
            # MISMA formula que dps_restringido.py:320, con D en vez de
            # `periodo`: el desfase esta en ANIOS (LEAD_DESAL = 3) y hay que
            # llevarlo a decisiones de ESTA celda. Se redondea y no se trunca,
            # para no regalar medio periodo de obra.
            self.lead_dec = int(round(
                LEAD_DESAL * WEEKS_PER_YEAR / self.D))
            # ── PLANTA YA INSTALADA AL INICIO ───────────────────────────────
            # Capacidad que opera desde la primera decision sin haber sido
            # decidida: infraestructura dada, no una eleccion de la politica.
            # Con 0 —la omision— el comportamiento es el de siempre.
            #
            # Se inyecta como un compromiso FECHADO EN -lead_dec, o sea tres
            # anios antes de BASE_YEAR, y eso no es un truco de indices: es la
            # fecha que hace cuadrar las dos restricciones a la vez.
            #
            #   disponibilidad   -lead_dec + lead_dec = 0  ->  opera en 2027
            #   espera minima    primer compromiso libre en -lead_dec +
            #                    espera_dec = 4 decisiones = 2029, que con el
            #                    desfase de 3 anios entra en servicio en 2032
            #
            # Con cualquier otra fecha se pierde una de las dos: en 0 la primera
            # ampliacion recien operaria en 2035, y antes de -lead_dec la espera
            # se vence antes de 2029.
            self.cap0 = float(crecimiento.get("cap_inicial", 0.0) or 0.0)
        self._comp = {}
        self.infra = set(ACTION_NAMES_INFRA)
        self._qde = dict(zip(ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY))
        self.base_year = BASE_YEAR
        self.i_scen = -1
        self.disparos = {k: 0 for k in self.umbrales}
        # Anio de la PRIMERA activacion de cada lever en cada escenario. Es la
        # medida de adaptacion: si el rango entre escenarios es cero, la regla
        # hace lo mismo pase lo que pase y la senda no es adaptativa por mucho
        # que la decision este escrita como condicional.
        self.anio_primero = {k: [] for k in self.umbrales}
        self._built = {}
        # ── Referencia MOVIL sobre el indicador de stock ────────────────────
        # Hasta ahora `bsat` ignoraba `modo`: el caso 3 era inmune a la re-
        # estandarizacion por construccion del codigo, no por la naturaleza del
        # observable. Con esto el cociente se divide por su propia media de los
        # ultimos VENTANA_ANIOS, reajustada en CORTES, igual que la gamma del SPI.
        self._bsat_movil = any("bsat" in str(o).split("+") and m == "movil"
                               for o, m in self.obs.values())
        self._bh_anio0, self._bh = (0, np.zeros(0))
        if self._bsat_movil:
            self._bh_anio0, self._bh = serie_bsat_historica()
        self._bsat_vals: list[tuple[int, float]] = []
        self._bsat_den: dict[int, float] = {}

    def _par(self, anio: int, w: int | None = None,
             movil: bool = True) -> dict:
        """La gamma vigente a esa fecha, para esa ventana.

        `movil=False` devuelve siempre la fija: es lo que necesita un lever
        estructural, cuyo umbral NO debe re-estandarizarse contra un clima que
        se seca, porque eso posterga indefinidamente una obra irreversible.
        """
        w = self.w if w is None else int(w)
        par = self.ref_fija_w[w]
        if not movil:
            return par
        for a, p in self.refs_w[w][self.i_scen]:
            if anio >= a:
                par = p
        return par

    def _den_bsat(self, corte: int) -> float:
        """Media del cociente en los VENTANA_ANIOS previos a `corte`.

        CAUSAL: solo usa datos anteriores al corte —registro observado hasta
        BASE_YEAR y la trayectoria ya recorrida en ESTE rollout desde ahi—,
        igual que `referencias_moviles` para la gamma del SPI.

        PONDERA POR TIEMPO, NO POR NUMERO DE MUESTRAS. El registro es semanal y
        la trayectoria simulada solo se observa en las revisiones, una cada D
        semanas; promediar las dos juntas le daria al tramo historico un peso
        26 veces mayor por cada anio que aporta y la referencia casi no se
        moveria. Cada tramo entra con el peso de los ANIOS que cubre.
        """
        ini, partes = corte - VENTANA_ANIOS, []
        a = max(0, (ini - self._bh_anio0) * 52)
        b = min(len(self._bh), (min(corte, self.base_year) - self._bh_anio0) * 52)
        if b > a:
            h = self._bh[a:b]
            h = h[np.isfinite(h)]
            if h.size:
                partes.append((float(h.mean()), h.size / 52.0))
        sim = [v for an, v in self._bsat_vals if ini <= an < corte]
        if sim:
            partes.append((float(np.mean(sim)), len(sim) * self.D / 52.0))
        if not partes:
            return 1.0
        return (sum(m * p for m, p in partes) / sum(p for _, p in partes))

    def _bsat_den_vigente(self, anio: int) -> float:
        """El denominador movil en vigor a esa fecha. 1.0 antes del primer corte."""
        vig = 1.0
        for corte in CORTES:
            if anio < corte:
                break
            if corte not in self._bsat_den:
                self._bsat_den[corte] = self._den_bsat(corte)
            vig = self._bsat_den[corte]
        return vig

    def __call__(self, state: dict, k: int) -> dict:
        if k == 0:                       # rollout nuevo: otro escenario
            self.i_scen += 1
            self._built, self._primero = {}, {}
            self._bsat_vals, self._bsat_den = [], {}
            # Las campanias de ampliacion tambien se reinician: sin esto el
            # escenario 2 heredaria la planta ya construida del escenario 1 y
            # los 12 mundos no serian independientes. El error no haria fallar
            # nada, solo abarataria todo menos el primer mundo.
            #
            # La planta inicial se re-siembra aqui por la misma razon: es parte
            # del estado del mundo, igual en los 12 escenarios.
            self._comp = {}
            if self.crece and self.cap0 > 0.0:
                for lev in self.umbrales:
                    if lev in self.infra:
                        self._comp[lev] = [(-self.lead_dec, self.cap0)]
                        self._built[lev] = self.anio_x0
        t = self.t0 + k * self.D
        serie = self.series[self.i_scen]
        anio = self.anio_x0 + t // 52
        if self._bsat_movil:
            # Se registra ANTES de usarse, pero el denominador de cada corte
            # solo mira anios estrictamente anteriores a ese corte, asi que la
            # revision en curso nunca entra en su propia referencia.
            self._bsat_vals.append((anio, float(state.get("bsat_prom", 1.0))))
        # Valor por omision: el indice unico de siempre, movil si hay refs.
        spi = spi_de(float(serie[max(0, t - self.w):t].sum()), self._par(anio))

        def valor(lever: str) -> float:
            """El observable de ESE lever en esta revision.

            GATILLO COMBINADO. Si el observable trae `+` —por ejemplo
            `spi_48+sgi`— se devuelve el MINIMO de las partes, de modo que
            `valor < umbral` equivale a "cruza CUALQUIERA de los dos": una O
            logica. Tiene sentido con un umbral UNICO solo porque las dos partes
            estan estandarizadas en la misma escala; mezclar `spi_48+bsat`, que
            esta en metros sobre metros y centrado en 1.0, haria que el minimo
            lo ponga siempre el SPI y el otro no se consulte nunca.
            """
            if lever not in self.obs:
                return spi
            o, modo = self.obs[lever]
            partes = str(o).split("+")
            if len(partes) > 1:
                return min(self._uno(p, modo, state, serie, t, anio)
                           for p in partes)
            return self._uno(o, modo, state, serie, t, anio)

        actos = {n: 0.0 for n in self.bin}
        actos.update({n: 0.0 for n in self.qnt})
        for lever, u in self.umbrales.items():
            cruza = valor(lever) < u
            if lever in self.infra and self.crece:
                # ── OBRA QUE CRECE POR ETAPAS ───────────────────────────────
                # Espeja la semantica del DPS (dps_restringido.py:395-409) para
                # que la comparacion sea pareja: mismo trinquete, misma espera,
                # mismo desfase. Lo unico distinto es QUIEN decide el tamanio:
                # alla una sigmoide, aqui tres parametros legibles.
                #
                #   c1  tope del PRIMER compromiso
                #   paso  cuanto sube cada ampliacion posterior
                #   espera_dec  decisiones minimas entre compromisos
                #
                # `comp` guarda (decision, capacidad comprometida). `disp` es la
                # mayor capacidad cuyo desfase ya vencio, que es la unica que
                # entrega agua; es lo que se escribe en la columna y lo que el
                # cierre usa como oferta fisica.
                comp = self._comp.setdefault(lever, [])
                c = comp[-1][1] if comp else 0.0
                libre = (not comp) or (k - comp[-1][0] >= self.espera_dec)
                if cruza and libre and c < self.techo - 1e-12:
                    nueva = min(self.c1, self.techo) if c <= 0.0 \
                        else min(c + self.paso, self.techo)
                    if nueva > c + 1e-12:
                        comp.append((k, nueva))
                        if lever not in self._built:
                            self._built[lever] = anio
                disp = max((q for kd, q in comp
                            if kd + self.lead_dec <= k), default=0.0)
                on = 1.0 if disp > 0.0 else 0.0
                actos[lever] = on
                actos[self._qde[lever]] = disp
                if on:
                    self.disparos[lever] += 1
                    if lever not in self._primero:
                        self._primero[lever] = anio
                        self.anio_primero[lever].append(anio)
                continue
            if lever in self.infra:
                # Obra: se construye la PRIMERA vez que el indice cruza y a
                # partir de ahi opera. Es irreversible, de modo que el umbral no
                # decide si opera sino CUANDO se construye — que es justamente
                # la fecha cuya dispersion entre escenarios mide la adaptacion.
                if cruza and lever not in self._built:
                    self._built[lever] = anio
                on = float(lever in self._built)
            else:
                on = float(cruza)        # administrativo: reversible
            if on:
                self.disparos[lever] += 1
                if lever not in self._primero:
                    self._primero[lever] = anio
                    self.anio_primero[lever].append(anio)
            actos[lever] = on
            actos[self._qde[lever]] = self.q[self._qde[lever]] if on else 0.0

        # R1 del catalogo: la completa subsume a la costera.
        if actos.get("act_desalacion_completa", 0.0) == 1.0:
            actos["act_desalacion_costera"] = 0.0
            actos["q_desalacion_costera"] = 0.0
        return actos

    def _uno(self, o: str, modo: str, state: dict, serie, t: int,
             anio: int) -> float:
        """El valor de UN observable simple en esta revision."""
        if o == "sgi":
            # El acuifero en unidades de SPI: puntaje normal contra el registro
            # observado, de ventana propia (DPS_SGI_W_REF). Neutro 0.0, no 1.0:
            # a diferencia de `bsat` esto YA es un indice estandarizado, de modo
            # que su umbral es transferible a otra cuenca y se puede poner en la
            # MISMA grilla que un SPI.
            return float(state.get("sgi_w_prom", 0.0))
        if o == "bsat":
            # Cociente de espesor saturado, analogo del Resuelvo 5. Lo calcula
            # el emulador y llega en el estado; aqui solo se lee. El neutro es
            # 1.0 (acuifero en su promedio historico): un 0.0 por omision
            # significaria "desaguado" y dispararia siempre.
            v = float(state.get("bsat_prom", 1.0))
            if modo == "movil":
                # Re-estandarizacion: el denominador deja de ser la media de
                # 1989-2020 y pasa a ser la de los 30 anios previos. El umbral
                # sigue expresado en las mismas unidades, pero mide desviacion
                # respecto del acuifero RECIENTE, no del original.
                v /= self._bsat_den_vigente(anio)
            return v
        w = VENTANAS[o]
        return spi_de(float(serie[max(0, t - w):t].sum()),
                      self._par(anio, w, modo == "movil"))


def construir(indice: str = "spi_12", lam: float = 1.0,
              indices_extra: tuple = ()):
    """Pipe, escenarios y todo lo que NO depende de (umbral, D).

    Las series de precipitacion y las gammas moviles se calculan una vez por
    escenario y se reusan en toda la grilla: dependen del escenario, no de la
    regla. Recalcularlas por celda multiplicaria por 400 un ajuste gamma.
    """
    from weap_dps.config_weap import (SPIN_UP_YEARS, WARMUP_WEEKS,
                                      WEEKS_PER_YEAR, BASE_YEAR,
                                      ZARR_TEMPLATE_PATH)
    from weap_dps.main_robust_weap import RobustPipeWEAP
    from weap_dps.scenario_builder import build_scenarios

    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=lam)
    surr = pipe.surrogate
    sow, et = build_scenarios(surr, pipe.feature_names, pipe.X_template,
                              n_climate=5)
    pipe.scenarios = sow

    t0 = WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR
    anio_x0 = BASE_YEAR - t0 // WEEKS_PER_YEAR
    cols = list(getattr(surr, "_st_precip", []))
    if not cols:
        raise SystemExit("El surrogate no expone columnas de precipitacion "
                         "(_st_precip): revisa configure_policy_state.")
    anio_h0, pp_hist = precip_historica()
    series = [precip_escenario(surr, cols, X) for X in sow]
    w = VENTANAS[indice]
    gamma = json.loads(
        (Path(__file__).resolve().parents[1] / "data_weap" / "reference"
         / "spi_gamma.json").read_text(encoding="utf-8"))["ventanas"]

    # Las gammas de CADA ventana pedida. Una regla con observables distintos por
    # lever —SPI12 para lo operativo, SPI24 para lo estructural— necesita las dos
    # a la vez. Se calcula solo lo pedido: cada ventana extra son 12 escenarios x
    # 3 reajustes de gamma movil.
    pedidas = tuple(dict.fromkeys((indice,) + tuple(indices_extra or ())))
    refs_w, ref_fija_w = {}, {}
    for ind in pedidas:
        if ind not in VENTANAS:
            raise SystemExit(f"Indice desconocido: {ind}. Hay {tuple(VENTANAS)}.")
        wi = VENTANAS[ind]
        ref_fija_w[wi] = gamma[ind]
        refs_w[wi] = [referencias_moviles(pp_hist, anio_h0, s, anio_x0, wi,
                                          ref_fija=gamma[ind])
                      for s in series]
    refs, ref_fija = refs_w[w], ref_fija_w[w]

    n_dec_max = (pipe.X_template.shape[0] - t0)
    return dict(pipe=pipe, series=series, refs=refs, ref_fija=ref_fija, t0=t0,
                anio_x0=anio_x0, etiquetas=et, semanas_decision=n_dec_max,
                w=w, indice=indice, refs_w=refs_w, ref_fija_w=ref_fija_w)


def evaluar(ctx: dict, umbrales: dict, D: int, modo: str,
            obs: dict | None = None, q_over: dict | None = None,
            crecimiento: dict | None = None):
    """Los 7 objetivos robustos de una celda, mas los diagnosticos de adaptacion.

    Devuelve, por lever: cuantas decisiones estuvo activo y el MIN, MAX y RANGO
    del anio de la primera activacion entre los 27 escenarios. El rango es la
    medida de adaptacion: 0 significa que la regla hace lo mismo en todos los
    mundos, y entonces la senda no es adaptativa aunque este escrita como una
    condicion sobre un indice.
    """
    vacio = [[] for _ in ctx["series"]]
    refs = ctx["refs"] if modo == "movil" else vacio
    # Con observable por lever cada uno decide si re-estandariza, de modo que
    # aqui se entregan TODAS las moviles y el modo se aplica lever por lever.
    refs_w = ctx.get("refs_w") if obs else None
    regla = ReglaDecreto(umbrales, D, ctx["series"], refs, ctx["ref_fija"],
                         ctx["t0"], ctx["anio_x0"], ctx["w"],
                         obs=obs, refs_w=refs_w,
                         ref_fija_w=ctx.get("ref_fija_w") if obs else None,
                         q_over=q_over, crecimiento=crecimiento)
    n_dec = ctx["semanas_decision"] // D
    J = ctx["pipe"].objetivos_robustos(regla, periodo_decision=D,
                                       n_decisiones=n_dec)
    # Los 7 objetivos en CADA escenario, antes de colapsarlos. El punto que se
    # grafica es `media + 1.4 x semidesv` de estas filas: la incertidumbre
    # climatica esta DENTRO del punto y sin esto no se puede mostrar. Ademas deja
    # recalcular cualquier otra metrica de robustez sin repetir el barrido.
    M_esc = ctx["pipe"]._ultimo_M.copy()
    diag = {}
    for lever in umbrales:
        aa = regla.anio_primero[lever]
        diag[lever] = (regla.disparos[lever],
                       min(aa) if aa else np.nan,
                       max(aa) if aa else np.nan,
                       (max(aa) - min(aa)) if aa else np.nan,
                       len(aa))          # en cuantos escenarios llego a activarse
    return J, diag, M_esc


def columnas(levers: list[str], con_cap: bool = False,
             con_crec: bool = False) -> list[str]:
    """Nombres de columna. Con un solo lever se conservan `umbral` y `disparos`
    tal como los escribieron las corridas anteriores, para no romper lecturas.

    `con_cap` agrega `cap_desal_m3s` DESPUES de `D_semanas`, y solo cuando se
    barre la capacidad. Sin --capacidades la tabla sale con el ancho y el orden
    de siempre, de modo que los .npz ya calculados se siguen leyendo igual.
    """
    from weap_dps.config_weap import OBJECTIVE_NAMES
    uno = len(levers) == 1
    cols = [("umbral" if uno else f"u_{l}") for l in levers] + ["D_semanas"]
    if con_cap:
        cols += ["cap_desal_m3s"]
    if con_crec:
        cols += ["crec_c1_m3s", "crec_paso_m3s", "crec_espera_anios",
                 "crec_cap0_m3s"]
    for l in levers:
        suf = "" if uno else f"_{l}"
        cols += [f"disparos{suf}", f"anio1_min{suf}", f"anio1_max{suf}",
                 f"anio1_rango{suf}", f"n_escen{suf}"]
    return cols + list(OBJECTIVE_NAMES)


def trabajador(a) -> int:
    from itertools import product
    obs = getattr(a, "obs", None) or None
    # Solo los SPI necesitan que `construir` les ajuste una gamma; `bsat` y
    # `sgi` los calcula el emulador. Con observables combinados (`a+b`) se pide
    # la gamma de cada parte que sea un SPI.
    extra = tuple(dict.fromkeys(
        p for o, _ in (obs or {}).values()
        for p in str(o).split("+") if p in VENTANAS))
    ctx = construir(indice=a.indice, lam=a.lam, indices_extra=extra)
    rej = list(product(*a.grids))
    # Tercer eje: la capacidad de la planta. `None` significa "la del catalogo",
    # y entonces no se agrega columna ni se toca `self.q`, para que una corrida
    # sin --capacidades salga identica a las anteriores.
    caps = getattr(a, "capacidades", None) or [None]
    con_cap = caps != [None]
    # Cuarto eje: el crecimiento por etapas, como tuplas (c1, paso, espera).
    # `None` = la obra no crece, que es como se corrieron el Caso 1 y el Caso 2.
    crec = getattr(a, "crecimiento", None) or [None]
    con_crec = crec != [None]
    if con_cap and con_crec:
        raise SystemExit(
            "--capacidades y --crecimiento son incompatibles: el primero fija "
            "un tamanio para todo el horizonte y el segundo lo hace crecer. "
            "Pedir los dos dejaria ambiguo que capacidad se escribe.")
    celdas = [(u, d, q, g) for d in a.duraciones for g in crec
              for q in caps for u in rej]
    mias = celdas[a.worker::a.workers]
    print(f"[w{a.worker}] {len(mias)} celdas de {len(celdas)} "
          f"| levers: {', '.join(a.levers)}"
          f"{'' if not con_cap else ' | caps: ' + ', '.join(str(c) for c in caps)}",
          flush=True)
    filas, por_esc = [], []
    t0 = time.perf_counter()
    for i, (u, d, q, g) in enumerate(mias, 1):
        um = dict(zip(a.levers, u))
        qo = None if q is None else {"q_desalacion_completa": q}
        cr = None if g is None else {"c1": g[0], "paso": g[1],
                                     "espera_anios": g[2],
                                     "cap_inicial": g[3] if len(g) > 3 else 0.0}
        J, diag, M_esc = evaluar(ctx, um, d, a.modo, obs=obs, q_over=qo,
                                 crecimiento=cr)
        por_esc.append(M_esc)
        fila = list(u) + [d] + ([q] if con_cap else []) \
            + (list(g) if con_crec else [])
        for l in a.levers:
            fila += list(diag[l])
        filas.append(fila + list(J))
        if i % 5 == 0 or i == len(mias):
            dt = time.perf_counter() - t0
            print(f"[w{a.worker}] {i}/{len(mias)} | {dt/i:.0f} s/celda | "
                  f"faltan {(len(mias)-i)*dt/i/60:.0f} min", flush=True)
    parte = a.out.with_suffix(f".part{a.worker}.npz")
    parte.parent.mkdir(parents=True, exist_ok=True)
    np.savez(parte, filas=np.array(filas, float),
             por_escenario=np.array(por_esc, float))
    print(f"[w{a.worker}] guardado {parte}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modo", choices=("historica", "movil"), required=True)
    ap.add_argument("--indice", choices=tuple(VENTANAS), default="spi_12")
    ap.add_argument("--umbrales", type=float, nargs="+", default=None,
                    help="por omision: -2.5 a 0.0 cada 0.05, con -1.04 exacto")
    ap.add_argument("--duraciones", type=int, nargs="+", default=[D_DECRETO])
    ap.add_argument("--capacidades", type=float, nargs="+", default=None,
                    help="caudales de la planta completa en m3/s, como TERCER "
                         "eje de la rejilla (p.ej. 0.10 0.15 0.20 0.30). Sin "
                         "esto se usa el valor del catalogo, 0.3, que es el "
                         "doble de los 0.15 con que el deficit ya llega a cero: "
                         "sirve para no comparar contra un DPS que si elige el "
                         "tamanio. Agrega la columna cap_desal_m3s.")
    ap.add_argument("--crecimiento", nargs="+", default=None,
                    help="CASO 3: la obra CRECE por etapas. Cada item es "
                         "c1:paso:espera_anios[:cap_inicial], p.ej. "
                         "0.05:0.05:3 o 0.01:0.01:5:0.01. cap_inicial es la "
                         "planta YA INSTALADA en BASE_YEAR, que opera desde la "
                         "primera decision sin haber sido decidida y cuyo CAPEX "
                         "se cobra en t=0; con ella c1 queda inoperante, porque "
                         "solo se aplica cuando no hay planta. c1 es el "
                         "tope del primer compromiso, paso cuanto sube cada "
                         "ampliacion y espera los anios minimos entre "
                         "compromisos. El techo (0.30) y el desfase (3 anios) "
                         "son del mundo, no de la politica, y salen de "
                         "config_weap. Incompatible con --capacidades. Agrega "
                         "las columnas crec_c1_m3s, crec_paso_m3s y "
                         "crec_espera_anios.")
    ap.add_argument("--levers", nargs="+", default=["act_acuerdo"],
                    help="acciones gatilladas por el indice, cada una con su "
                         "propio umbral; la grilla es el producto cartesiano")
    ap.add_argument("--rejilla", nargs="+", default=None,
                    help="grilla PROPIA por lever: 'act_acuerdo=-2,-1.04,0'. "
                         "Define tambien que levers entran, y reemplaza a "
                         "--levers/--umbrales. Sin esto todos los levers "
                         "comparten la misma grilla, que con tres o mas obras "
                         "hace explotar el producto cartesiano.")
    ap.add_argument("--obs", nargs="+", default=None,
                    help="observable POR LEVER: 'act_acuerdo=spi_12:movil "
                         "act_desalacion_completa=spi_24:historica'. El "
                         "observable es spi_12, spi_24 o bsat (cociente de "
                         "espesor saturado); el modo es movil o historica. "
                         "Sin esto todos los levers usan --indice y --modo, "
                         "que es el comportamiento anterior.")
    ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--solo-fusion", action="store_true",
                    help="no lanza trabajadores: junta los .partN.npz que ya "
                         "existen. Los argumentos deben ser LOS MISMOS de la "
                         "corrida que los dejo, porque de ellos salen las "
                         "columnas y el reordenamiento.")
    ap.add_argument("--worker", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()

    crudo_obs = list(a.obs or [])
    if a.obs:
        d_ = {}
        for item in a.obs:
            lev, _, resto = item.partition("=")
            o, _, modo = resto.partition(":")
            # `a+b` es un gatillo COMBINADO: dispara si cruza cualquiera de los
            # dos, con un umbral unico. Solo tiene sentido entre observables en
            # la MISMA escala, y por eso se exige que ninguna parte sea `bsat`:
            # esta en metros sobre metros y centrado en 1.0, de modo que el
            # minimo lo pondria siempre el otro y `bsat` no se consultaria nunca.
            partes = o.split("+")
            desconocidas = [p for p in partes
                            if p not in VENTANAS and p not in ("bsat", "sgi")]
            if desconocidas:
                raise SystemExit(
                    f"Observable desconocido: {', '.join(desconocidas)}. Hay "
                    f"{tuple(VENTANAS)}, 'bsat' y 'sgi'.")
            if len(partes) > 1 and "bsat" in partes:
                raise SystemExit(
                    "Un gatillo combinado no puede incluir 'bsat': no esta en "
                    "la escala de los SPI, asi que un umbral unico lo dejaria "
                    "inoperante. Usa 'sgi', que es el acuifero en unidades de "
                    "SPI.")
            if "sgi" in partes and not os.environ.get("DPS_SGI_W_REF"):
                raise SystemExit(
                    "El observable 'sgi' necesita DPS_SGI_W_REF apuntando a una "
                    "referencia de `build_sgi_reference.py --ventana N`. Sin "
                    "ella `sgi_w_prom` queda en 0.0 y el gatillo no observa "
                    "nada.")
            if modo not in ("movil", "historica", ""):
                raise SystemExit(f"Modo desconocido: {modo}.")
            d_[lev] = (o, modo or "historica")
        a.obs = d_
    if a.rejilla:
        a.levers, a.grids = [], []
        for item in a.rejilla:
            lev, _, vals = item.partition("=")
            a.levers.append(lev)
            a.grids.append([float(v) for v in vals.split(",")])
    else:
        if a.umbrales is None:
            u = np.round(np.arange(-2.5, 0.0001, 0.05), 4)
            a.umbrales = sorted(set(u.tolist()) | {UMBRAL_DECRETO})
        a.grids = [list(a.umbrales) for _ in a.levers]
    if a.out is None:
        suf = "" if a.indice == "spi_12" else f"_{a.indice}"
        a.out = Path("results") / f"decreto_{a.modo}{suf}.npz"

    # c1:paso:espera[:cap_inicial] -> tuplas. Se valida aqui y no en el
    # trabajador para que un error de sintaxis se vea al instante en vez de tras
    # arrancar 5 procesos.
    #
    # El cuarto campo es OPCIONAL y vale 0 si no va, de modo que las tuplas de
    # tres campos de las corridas anteriores siguen significando lo mismo.
    if a.crecimiento:
        cs = []
        for item in a.crecimiento:
            p = str(item).split(":")
            if len(p) not in (3, 4):
                raise SystemExit(
                    f"--crecimiento '{item}': se esperaba "
                    "c1:paso:espera_anios[:cap_inicial]")
            v = [float(x) for x in p]
            cs.append(tuple(v if len(v) == 4 else v + [0.0]))
        a.crecimiento = cs

    from weap_dps.config_weap import DPS_ROBUSTEZ
    if a.worker is not None:
        return trabajador(a)

    t0 = time.time()
    base = [sys.executable, __file__, "--modo", a.modo, "--lam", str(a.lam),
            "--indice", a.indice,
            "--out", str(a.out), "--workers", str(a.workers),
            "--duraciones", *[str(x) for x in a.duraciones],
            "--rejilla", *[f"{l}=" + ",".join(str(v) for v in g)
                           for l, g in zip(a.levers, a.grids)]]
    if crudo_obs:
        base += ["--obs", *crudo_obs]
    # Hay que reenviarlo: los trabajadores son subprocesos de este mismo archivo
    # y sin esto barrerian el catalogo mientras el padre cree que barrio capacidad.
    if a.capacidades:
        base += ["--capacidades", *[str(c) for c in a.capacidades]]
    if a.crecimiento:
        base += ["--crecimiento", *[f"{c[0]}:{c[1]}:{c[2]}:{c[3]}"
                                    for c in a.crecimiento]]
    if a.solo_fusion:
        # Los trabajadores ya corrieron y dejaron sus `.partN.npz`; lo unico
        # que falta es juntarlos. Existe porque el 03-12 la rejilla acotada
        # computo sus 363 celdas completas y el lanzador murio justo ANTES de
        # esta fusion, dejando 43 min de maquina en cinco archivos sueltos.
        # Recomputar para recuperar un `vstack` no tiene defensa.
        faltan = [i for i in range(a.workers)
                  if not a.out.with_suffix(f".part{i}.npz").exists()]
        if faltan:
            print(f"--solo-fusion: faltan los parts {faltan} de "
                  f"{a.out.name}; no se puede fusionar")
            return 1
        print(f"--solo-fusion: se omiten los trabajadores, se juntan "
              f"{a.workers} parts de {a.out.name}")
    else:
        procs = [subprocess.Popen(base + ["--worker", str(i)],
                                  env=os.environ.copy())
                 for i in range(a.workers)]
        if any(p.wait() for p in procs):
            print("algun trabajador fallo")
            return 1

    partes = [np.load(a.out.with_suffix(f".part{i}.npz"))
              for i in range(a.workers)]
    M = np.vstack([z["filas"] for z in partes])
    PE = np.concatenate([z["por_escenario"] for z in partes], axis=0)
    for z in partes:
        z.close()
    for i in range(a.workers):
        a.out.with_suffix(f".part{i}.npz").unlink()
    nl = len(a.levers)
    # Con --capacidades hay una columna mas (cap_desal_m3s, justo despues de
    # D_semanas), asi que el reordenamiento tiene que abarcarla: dejarla fuera
    # mezclaria capacidades dentro de un mismo bloque de umbrales.
    # Las columnas de crecimiento son CUATRO —c1, paso, espera y cap_inicial—,
    # no tres: `columnas()` agrego la cuarta junto con la planta inicial. Con
    # una cap_inicial constante en toda la rejilla el orden sale igual, asi que
    # dejarlo en 3 no produce ningun sintoma hoy; lo produciria el dia que se
    # barra tambien la planta de partida, y seria el peor de los sintomas: la
    # tabla y `por_escenario` quedan bien apareadas entre si, pero el bloque de
    # umbrales de cada celda deja de ser contiguo.
    ult = nl + (1 if a.capacidades else 0) + (4 if a.crecimiento else 0)
    # El MISMO reordenamiento a las dos, o la matriz por escenario quedaria
    # apareada con la celda equivocada —un error que ninguna metrica detecta—.
    orden = np.lexsort(tuple(M[:, j] for j in range(ult, -1, -1)))
    M, PE = M[orden], PE[orden]
    np.savez_compressed(
        a.out, tabla=M, por_escenario=PE, robustez=DPS_ROBUSTEZ,
        modo=a.modo, lam=a.lam, indice=a.indice,
        levers=np.array(a.levers, dtype=object),
        columnas=np.array(columnas(a.levers, bool(a.capacidades),
                                   bool(a.crecimiento)), dtype=object),
        capacidades=np.array(a.capacidades or [], float),
        crecimiento=np.array(a.crecimiento or [], float),
        umbral_decreto=UMBRAL_DECRETO, d_decreto=D_DECRETO)
    print(f"\nguardado {a.out}: {len(M)} celdas | {(time.time()-t0)/60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
