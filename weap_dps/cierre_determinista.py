# -*- coding: utf-8 -*-
"""
cierre_determinista.py — el balance de agua potable resuelto como lo resuelve WEAP.

Tres diferencias con `waterfall_alloc`, y las tres vienen de mirar el modelo:

1. EL DEFICIT ES RESULTADO, no dato. La cascada tomaba `U` del emulador y lo restaba
   del objetivo, de modo que el requerimiento heredaba el error de la variable peor
   predicha —KGE de -2.012, la ultima de la tabla—. Aqui se reparte el requerimiento
   completo `D / (1 - LossRate)` entre las fuentes disponibles y lo que no se alcanza
   a cubrir ES el deficit. El balance

       D / (1 - LossRate)  =  fuentes  +  deficit

   se cumple por construccion, que es lo que lo hace determinista.

2. POR NIVEL DE PRIORIDAD Y SIMULTANEO. WEAP resuelve cada paso de tiempo por nivel
   de `Supply Preference`: junta las demandas de ese nivel, mira la oferta disponible
   y la reparte a prorrata si no alcanza. La cascada recorria fuente por fuente
   completando el faltante de cada localidad, que con fuentes compartidas no es
   equivalente.

3. DISPONIBILIDAD REAL DE CADA FUENTE, por semana:
     - pozo propio: suma de `Caudal asociado * PF * (1 - sqrt(SF_previo))` de sus pozos
     - pozo costero: el pozo del DOH con SUS parametros —cota 28, profundidad 40,
       Z Trans 3, caudal = la accion— y no un tope fijo de 120 L/s por localidad
     - desalacion: `q_costera + q_completa`, capacidad de cuenca compartida
     - camiones: 50 L/s de cuenca
     - acuerdo: 25 L/s por enlace, que es lo que pone el `Maximum Flow Volume`
   Los factores se recalculan con los parametros de WEAP, porque los guardados en el
   zarr estan con los del Excel y el raster: en el pozo del DOH el factor de salinidad
   guardado es 1.0 —pozo inutilizable— cuando con los reales da 0, agua dulce.

Y las perdidas: el requerimiento es lo ENTREGADO, de modo que el caudal que se escribe
en cada enlace es `entregado / (1 - Loss from System)`.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd

from weap_dps.calendario_weap import segundos_por_semana
from weap_dps.config_weap import ACUERDO_CAP_ENLACE_LPS
from weap_dps.recalcular_factores import pump_factor, salinity_factor

logger = logging.getLogger(__name__)

CAP_CAMIONES_LPS = 50.0          # tope de flota, de cuenca
SIN_TOPE = np.inf
ANIO_INICIO = 2014               # el indice semanal arranca el 2 de abril de 2014


class CierreDeterminista:
    """Resuelve el reparto y el deficit a partir de las capacidades del modelo."""

    def __init__(self, wf, params_csv: Path, perdidas_csv: Path, top_npy: Path,
                 prefs_csv: Path):
        """`wf` es un WaterfallAllocator ya construido: se reusa su registro
        localidad -> columnas, sus compuertas de accion y su desnormalizacion de X,
        para no duplicar ese mapeo."""
        self.wf = wf
        self.ns = list(wf.surr.target_names_surf)
        self.ng = list(wf.surr.target_names_gw)

        par = pd.read_csv(params_csv)
        for c in ("Q_right_lps", "Cota_m", "WellDepth_m", "Z_trans_m", "U_umbral",
                  "MF_ROW", "MF_COL"):
            par[c] = pd.to_numeric(par[c], errors="coerce")
        top = np.load(top_npy)

        def pozo(r):
            w = r["WellName"]
            cd = f"WF_DepthToWater_m__{w}"
            if cd not in self.ng or pd.isna(r["Cota_m"]):
                return None
            try:
                t = float(top[int(r["MF_ROW"]) - 1, int(r["MF_COL"]) - 1])
            except Exception:
                return None
            cz = f"WF_Zvalue__{w}"
            oy = pd.to_numeric(pd.Series([r.get("OpYear")]), errors="coerce").iloc[0]
            return dict(jd=self.ng.index(cd),
                        jz=self.ng.index(cz) if cz in self.ng else None,
                        top=t, cota=float(r["Cota_m"]), prof=float(r["WellDepth_m"]),
                        zt=float(r["Z_trans_m"]), q=float(r["Q_right_lps"])
                        if pd.notna(r["Q_right_lps"]) else None,
                        U=float(r["U_umbral"]) if pd.notna(r["U_umbral"]) else 0.5,
                        op=oy)

        self.pozos = {}
        for _, r in par.iterrows():
            p = pozo(r)
            if p is not None:
                self.pozos.setdefault(str(r["Level2"]).strip(), []).append(p)
        self.doh = (self.pozos.pop("Pozo_Costero_DOH")[0]
                    if "Pozo_Costero_DOH" in self.pozos else None)

        # Pozos AGRICOLAS por SHAC. El acuerdo es una cesion sobre la EXTRACCION
        # agricola, de modo que lo que el SHAC puede ceder sale de la capacidad de
        # sus propios pozos —`Caudal asociado * PumpFactor`— y no hay que estimarlo
        # con la prediccion del enlace, que es la familia peor predicha del emulador.
        self.pozos_agr = {}
        for nodo in [n for n in list(self.pozos) if n.startswith("DemAGRO_SHAC_")]:
            m = re.match(r"(DemAGRO_SHAC_Q\d+)", nodo)
            if m:
                self.pozos_agr.setdefault(m.group(1), []).extend(
                    self.pozos.pop(nodo))
        logger.info("Pozos agricolas por SHAC: %s",
                    {k: len(v) for k, v in sorted(self.pozos_agr.items())})
        logger.info("Cierre determinista: %d nodos con pozos%s",
                    len(self.pozos), ", pozo del DOH resuelto" if self.doh else
                    ", SIN pozo del DOH")

        # Localidad -> nodo ficticio, por el nombre del enlace del pozo propio.
        self.fict = {}
        for town, R in wf.towns.items():
            nm = self.ns[R["well_col"]]
            for f in self.pozos:
                if f"from_{f}_to_" in nm:
                    self.fict[town] = f
                    break

        # ORDEN INTERNO de cada localidad, no un orden global entre localidades.
        #
        # `Supply Preference` esta en el ENLACE y dice a que fuente le pide primero
        # ESE pueblo. `Demand Priority` esta en el nodo de demanda y es la que ordena
        # entre pueblos: los ocho de poblacion la tienen en 1, o sea que compiten
        # SIMULTANEAMENTE. Por eso el numero de preferencia no es comparable entre
        # pueblos —la preferencia 1 de Pichidangui es su primera opcion, la 5 de
        # El Esfuerzo es su tercera— y lo que hay que recorrer es la POSICION
        # ORDINAL en la lista de cada uno, repartiendo a prorrata cuando varios
        # coinciden en la misma fuente compartida.
        self.rango = {}          # (localidad, fuente) -> posicion ordinal, 1..n
        for town in wf.towns:
            cols = set(wf.towns[town]["cols"])
            tramos = [(p, [s for s in sts if s in cols])
                      for p, sts in wf.orden_weap[town]["tramos"]]
            tramos = [(p, sts) for p, sts in tramos if sts]
            for i, (_, sts) in enumerate(sorted(tramos), start=1):
                for st in sts:
                    self.rango[(town, st)] = i
        logger.info("Orden interno por localidad: %s",
                    {t: [s for (tt, s), i in sorted(self.rango.items(),
                                                    key=lambda x: x[1])
                         if tt == t] for t in wf.towns})

    # ── disponibilidad por fuente ────────────────────────────────────────────
    def _disp_pozo(self, gw, town, sec):
        """Caudal que el pozo propio puede ENTREGAR, m3/semana."""
        f = self.fict.get(town)
        if f is None:
            return None
        anio = ANIO_INICIO + np.arange(len(sec)) // 52
        tot = np.zeros(len(sec))
        for p in self.pozos[f]:
            sf = (salinity_factor(np.nan_to_num(gw[:, p["jz"]]), p["cota"],
                                  p["prof"], p["zt"])
                  if p["jz"] is not None else np.zeros(len(sec)))
            pf, _ = pump_factor(np.nan_to_num(gw[:, p["jd"]]), p["top"], p["cota"],
                                p["prof"], p["U"], anio, p.get("op"))
            sfp = np.concatenate([[0.0], sf[:-1]])
            tot += (p["q"] or 0.0) * pf * (1.0 - np.sqrt(sfp)) * sec / 1000.0
        return tot * self.wf._paso(town, "well")

    def _disp_doh(self, gw, X, sec):
        """Capacidad de cuenca del pozo costero, con los parametros del DOH."""
        if self.doh is None or self.wf.q_pozo_col is None:
            return np.zeros(len(sec))
        p = self.doh
        sf = (salinity_factor(np.nan_to_num(gw[:, p["jz"]]), p["cota"], p["prof"],
                              p["zt"]) if p["jz"] is not None else np.zeros(len(sec)))
        anio = ANIO_INICIO + np.arange(len(sec)) // 52
        pf, _ = pump_factor(np.nan_to_num(gw[:, p["jd"]]), p["top"], p["cota"],
                            p["prof"], p["U"], anio, p.get("op"))
        sfp = np.concatenate([[0.0], sf[:-1]])
        # `Caudal asociado` del pozo del DOH ES el valor de la accion, en m3/s. Hay
        # que desnormalizar: X viene en z-scores.
        q = np.maximum(self.wf._denorm_x(X[:, self.wf.q_pozo_col],
                                         self.wf.q_pozo_col), 0.0)
        return q * pf * (1.0 - sfp) * sec

    def _pool(self, X, sec, cols):
        """Capacidad de cuenca en m3/semana, desde las columnas `q_*` de X.

        `X` viene NORMALIZADO —el asignador tiene `_denorm_x` justamente por eso— de
        modo que hay que deshacer la normalizacion antes de leerlo como caudal. Sin
        eso se estaban sumando z-scores: la capacidad de la desaladora salia en 2844
        L/s cuando es 0.1 + 0.3 = 400, y con un cupo siete veces mayor que el real la
        desalacion nunca competia con nada.
        """
        q = np.zeros(len(sec))
        for c in cols:
            if c is not None:
                q = q + np.maximum(self.wf._denorm_x(X[:, c], c), 0.0)
        return q * sec

    # ── resolucion ───────────────────────────────────────────────────────────
    def resolver(self, gw, surf, X_used, demanda=None):
        """Devuelve `surf` con los enlaces Y el deficit reescritos.

        `demanda` es {localidad: serie en m3/s}, para las localidades cuya columna de
        demanda no esta entre las variables de entrada del modelo —JuntaTilama,
        LosCondores, LosMaquis—. La demanda es un DATO conocido, no una prediccion, de
        modo que basta pasarla; sin ella esas localidades se saltan y sus enlaces
        quedan como los predice el emulador.

        NO lleva correccion de balance encima: el cierre cumple
        `D/(1-LossRate) = fuentes + deficit` por construccion, de modo que aplicarle
        ademas el factor de 0.826 infla el suministro dos veces.
        """
        out = surf.copy()
        T = out.shape[0]
        sec = segundos_por_semana(T)

        # Requerimiento ENTREGADO por localidad. Sin restar el deficit: es resultado.
        demanda = demanda or {}
        req, disp_pozo = {}, {}
        for town, R in self.wf.towns.items():
            if R.get("dcol") is not None:
                q = self.wf._denorm_x(X_used[:, R["dcol"]], R["dcol"])
            elif town in demanda:
                q = np.asarray(demanda[town], dtype=float)
            else:
                continue            # sin demanda: la localidad no se reparte
            d = np.maximum(np.nan_to_num(q), 0.0) * sec
            eff = 1.0 - self.wf.p_nodo.get(town, 0.30)
            req[town] = d / eff
            disp_pozo[town] = self._disp_pozo(gw, town, sec)
        activos = list(req)

        # Cupos de cuenca, compartidos por todas las localidades.
        pool = {
            "PozoCostero": self._disp_doh(gw, X_used, sec),
            "Desal": self._pool(X_used, sec, [self.wf.q_desal_costera_col,
                                              self.wf.q_desal_completa_col]),
            "Camiones": np.full(T, CAP_CAMIONES_LPS) * sec / 1000.0,
        }
        gates = {t: self.wf._gates(X_used, t) for t in activos}
        # Cupo del acuerdo por SHAC, que se consume a lo largo de los niveles.
        #
        # El tope nominal de 25 L/s solo esta activo el 42 % de las semanas en Q09 y
        # nunca en los demas SHAC: lo que manda el otro 58 % es cuanta agua puede
        # ceder el nodo agricola, que depende del subsistema de riego. Q09 cede 15.74
        # Mm3 de los 25.95 nominales, y Q01, Q05 y Q06 entre 0.04 y 0.53.
        #
        # Deducir esa disponibilidad exigiria modelar el riego entero. Pero el
        # emulador YA la predice: los enlaces del acuerdo son salidas suyas. Se toma
        # su prediccion como cupo —acotada ademas por el tope nominal— y el cierre se
        # limita a repartirla, que es donde aporta. Sin esto el cierre le entregaba a
        # Pichidangui 23.1 Mm3, mas que toda la cesion de Q09.
        # Capacidad de extraccion de los pozos AGRICOLAS del SHAC, que es sobre lo que
        # se cede. Se calcula igual que la de los pozos potables y no necesita
        # ninguna prediccion de enlace.
        anio = ANIO_INICIO + np.arange(T) // 52
        pool_ac = {}
        for shac, ps in self.pozos_agr.items():
            cap = np.zeros(T)
            for p in ps:
                # Solo pozos con parametros numericos completos. Algunos traen el
                # caudal como expresion de WEAP o sin celda, y arrastrarlos propaga
                # NaN a todo el cupo del SHAC.
                q = p["q"]
                if q is None or not np.isfinite(q) or not np.isfinite(p["top"]):
                    continue
                sf = (salinity_factor(np.nan_to_num(gw[:, p["jz"]]), p["cota"],
                                      p["prof"], p["zt"])
                      if p["jz"] is not None else np.zeros(T))
                pf, _ = pump_factor(np.nan_to_num(gw[:, p["jd"]]), p["top"],
                                    p["cota"], p["prof"], p["U"], anio, p.get("op"))
                sfp = np.clip(np.nan_to_num(np.concatenate([[0.0], sf[:-1]])), 0, 1)
                cap += q * np.nan_to_num(pf) * (1.0 - np.sqrt(sfp)) * sec / 1000.0
            # El cupo del SHAC es la capacidad de sus pozos, SIN el tope de 25 L/s.
            # Los 25 L/s son el `Maximum Flow Volume` de CADA enlace, y se aplican
            # enlace por enlace mas abajo; aplicarlos tambien al cupo del acuifero
            # truncaba los picos, porque Q09 tiene CUATRO enlaces y WEAP admite hasta
            # 100 L/s desde ese nodo. Medido: WEAP entrega desde Q09 hasta 40.73 L/s,
            # con p90 de 24.89, y supera los 25 en el 9.7 % de las semanas. Como Q09
            # aporta 6.23 de los 6.6 Mm3 de todo el acuerdo, ahi se perdia el volumen.
            #
            # La capacidad de los pozos no es la restriccion activa: con solo los 189
            # pozos de geometria sana el cupo de Q09 es de 28.3 Mm3 contra los 6.2 que
            # WEAP cede, un factor de 4.5.
            pool_ac[shac] = cap
        for t in activos:
            g = self.wf.grupo_compartido.get(t, t)
            pool_ac.setdefault(g, np.zeros(T))

        rem = {t: req[t].copy() for t in activos}
        for town in activos:
            R = self.wf.towns[town]
            for c in R["cols"].values():
                out[:, c] = 0.0
            dp = disp_pozo[town]
            if dp is not None:
                ent = np.minimum(rem[town], np.maximum(dp, 0.0))
                out[:, R["well_col"]] = ent / self.wf._paso(town, "well")
                rem[town] = rem[town] - ent

        # PRORRATA SIMULTANEA. Los ocho nodos de demanda comparten `Demand Priority`
        # = 1, de modo que WEAP no sirve a uno antes que a otro: resuelve el paso
        # completo y reparte cada fuente compartida entre TODOS los que la piden, en
        # proporcion a lo que a cada uno le falta.
        #
        # Recorrer por posicion ordinal hacia que Pichidangui —unica con el acuerdo
        # como primera opcion— agotara el cupo de Q09 antes de que los otros tres
        # llegaran a pedirlo: se llevaba 14.6 de los 15.7 Mm3 que el SHAC cede, los
        # demas quedaban en 0.01 y su faltante terminaba en camiones, que pasaban de
        # usarse el 4 % de las semanas a hacerlo el 21 %.
        #
        # El orden entre FUENTES sigue siendo el de merito —lo barato primero— porque
        # en eso si coinciden las preferencias de las ocho localidades.
        for st in ("Aduccion", "PozoCostero", "Acuerdo", "Desal", "Camiones"):
            for _ in (0,):          # un solo paso por fuente, con todos a la vez
                miembros = [t for t in activos
                            if st in self.wf.towns[t]["cols"]]
                if not miembros:
                    continue
                g = gates
                pide = {t: np.where(g[t].get(st, np.ones(T, bool)), rem[t], 0.0)
                        for t in miembros}
                total = np.sum([pide[t] for t in miembros], axis=0)
                if st in pool:
                    oferta = np.maximum(pool[st], 0.0)
                elif st == "Acuerdo":
                    # DOS restricciones, no una. El `Maximum Flow Volume` pone 25 L/s
                    # en CADA enlace, pero eso limita el tubo, no la fuente: el agua
                    # sale del nodo agricola del SHAC, que la reparte entre los
                    # pueblos que cuelgan de el. Con solo el tope por enlace,
                    # Pichidangui —unico con el acuerdo en preferencia 1— se llevaba
                    # 23.1 Mm3, mas que los 14.4 que el acuerdo entrega en TODA la
                    # cuenca, y tapaba el faltante que debia cubrir la desalacion.
                    #
                    # El tope por enlace es una CONVENCION del modelo WEAP, no
                    # una conduccion real, de modo que `DPS_ACUERDO_CAP_LPS` lo
                    # deja libre. Con valor <= 0 no se aplica y la unica
                    # restriccion es el cupo del acuifero, que si es fisico.
                    if ACUERDO_CAP_ENLACE_LPS > 0:
                        cap_enlace = ACUERDO_CAP_ENLACE_LPS / 1000.0 * sec
                        for t in miembros:
                            pide[t] = np.minimum(pide[t], cap_enlace)
                    # Cupo del SHAC: 25 L/s por acuifero cedente, que se AGOTA entre
                    # niveles de preferencia. Reiniciarlo en cada nivel dejaba a
                    # Pichidangui —solo en el nivel 1— tomando el cupo entero, y a
                    # los otros tres encontrandolo intacto en el nivel 5, con lo que
                    # el acuerdo entregaba mas agua de la que el acuifero cede.
                    oferta = np.zeros(T)
                    for g in {self.wf.grupo_compartido.get(t, t) for t in miembros}:
                        ms = [t for t in miembros
                              if self.wf.grupo_compartido.get(t, t) == g]
                        sub = np.sum([pide[t] for t in ms], axis=0)
                        ent_g = np.minimum(sub, np.maximum(pool_ac[g], 0.0))
                        esc_g = np.divide(ent_g, sub, out=np.zeros(T),
                                          where=sub > 1e-12)
                        for t in ms:
                            pide[t] = pide[t] * esc_g
                        pool_ac[g] = np.maximum(pool_ac[g] - ent_g, 0.0)
                        oferta = oferta + ent_g
                    total = np.sum([pide[t] for t in miembros], axis=0)
                else:
                    oferta = total          # aduccion: sin tope efectivo
                entrega = np.minimum(total, oferta)
                esc = np.divide(entrega, total, out=np.zeros(T), where=total > 1e-12)
                for t in miembros:
                    f = pide[t] * esc
                    out[:, self.wf.towns[t]["cols"][st]] = f / self.wf._paso(t, st)
                    rem[t] = rem[t] - f
                if st in pool:
                    pool[st] = np.maximum(pool[st] - entrega, 0.0)

        # Lo que quedo sin cubrir ES el deficit. En m3/s, como la columna original.
        # Solo se escribe en las localidades repartidas: en las demas la columna
        # conserva lo que predijo el emulador.
        for town in activos:
            R = self.wf.towns[town]
            if R["ucol"] is not None:
                out[:, R["ucol"]] = np.maximum(rem[town], 0.0) / sec
        return out
