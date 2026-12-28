# -*- coding: utf-8 -*-
"""
waterfall_alloc.py — the `.3` deterministic well-anchored allocation cascade,
applied IN-LOOP to the DPS surface predictions before J4 cost.

Mirrors WEAP_HydroMLP_RecursiveGW/eval_v33_waterfall.py: keep the model's native
WELL flow, then fill each town's residual demand by price priority

    well(native) -> aduccion -> pozo-costero -> desal -> camiones -> (unmet)

Desal, pozo-costero y acuerdo se condicionan a sus banderas de acción (activa en
algún punto del horizonte). Cada fuente respeta su tope físico: aducción 2 L/s,
pozo costero 120 L/s, acuerdo 25 L/s por localidad; desalación y camiones cubren
el resto sin tope efectivo.

El orden ya no está fijo: lo deriva `merit_order()` de las tarifas unitarias, las
mismas con que `cost_calculator` factura (ver esa función).

La cascada sobrescribe, por localidad, las columnas de enlace de transmisión de
`surf_denorm`. `cost_calculator` corre después sin cambios sobre el arreglo
modificado, de modo que J4 refleja la asignación de la cascada.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd
import zarr

from weap_dps.config_weap import (TOWN_SOURCE_COST_CSV, TRAIN_ZARR_PATH,
                                  UNIT_COST_BY_SOURCE)

logger = logging.getLogger(__name__)

SEC = 604800.0      # s per week
LPS = 604.8         # 1 L/s expressed in m3/week-ish factor used offline (m3/s*SEC)

# Los timesteps de WEAP no son todos de 7 dias: la semana 39 tiene 8 siempre y la
# 48 los tiene en los anios bisiestos. El vector sale del indice del propio modelo,
# no de una regla reimplementada. Ver `calendario_weap`.
from weap_dps.calendario_weap import segundos_por_semana  # noqa: E402
# physical caps (L/s) -> m3/week via *LPS; desal/camiones effectively uncapped
# Topes físicos (L/s) -> m3/semana vía *LPS. Desal y camiones van sin tope
# efectivo.
#
# El acuerdo tiene 25 L/s POR SHAC, no por localidad: el cupo lo fija el acuífero
# que cede el agua, y las localidades que extraen del mismo SHAC lo COMPARTEN.
# Ver `SHARED_CAP_SOURCES` y `apply`. Aplicarlo por enlace —como se hacía antes—
# multiplicaba la capacidad real: Q09 abastece cuatro localidades, de modo que su
# tope efectivo pasaba de 25 a 100 L/s, y ahí está el 94 % de la población. El
# efecto medido sobre el frente era un volumen cedido de 33 Mm³ contra los 7.9
# que entrega WMMaS2.
CAP_LPS = {"Aduccion": 2.0, "PozoCostero": 120.0, "Desal": 1e9,
           "Acuerdo": 25.0, "Camiones": 1e9}
DEMAND_EFFICIENCY = 0.70   # gross need = demand / 0.70 (matches offline)

# Fuentes que participan de la cascada. El acuerdo ENTRA, con su tope real.
#
# Su tope es de 25 L/s POR SHAC y lo COMPARTEN las localidades que extraen del
# mismo acuífero agrícola (ver SHARED_CAP_SOURCES y `apply`). Aplicarlo por enlace
# —como se hacía antes— multiplicaba la capacidad: Q09 abastece cuatro
# localidades, de modo que su tope efectivo era 100 y no 25 L/s, y ahí está el
# 94 % de la población.
#
# Volumen cedido en el frente, contra las 30 corridas de WMMaS2 donde el acuerdo
# opera (24.46 Mm³, tasa 0.904 Mm³ por año encendido):
#
#     tope por enlace          33.0 Mm³   +35 %
#     tope por SHAC            23.2 Mm³    -5 %   <- vigente
#     fuera de la cascada      27.5 Mm³   +12 %   (predicción nativa del emulador)
#
# La opción vigente es la más fiel de las tres. Se evaluó sacarlo de la cascada
# para conservar la predicción nativa —que el criterio 3 puntúa con razón 0.965,
# la mejor de todas las fuentes— y resulta peor que el tope por SHAC, además de
# dejar al acuerdo fuera del orden de mérito y por tanto fuera del análisis de
# umbrales de precio (§4.7).
CASCADE_SOURCES = ("Aduccion", "PozoCostero", "Desal", "Acuerdo", "Camiones")

# El `Anho de operacion de pozo` del pozo costero del DOH NO es un parametro del
# sistema: lo escribe `action_file_setter` en cada corrida desde el archivo de
# politica, de modo que el 2042 que se lee en el arbol es el de la corrida que
# quedo cargada y no vale para las demas. El gate por anio queda disponible como
# parametro del asignador, pero hay que alimentarlo POR CORRIDA; vacio por omision.
ANIO_OPERACION: dict = {}
ANIO_INICIO_SERIE = 2014          # el indice semanal arranca el 2 de abril de 2014

# Fuentes cuyo tope es COMPARTIDO por un grupo de localidades en vez de aplicarse
# a cada enlace por separado. El cupo del grupo se reparte a prorrata del agua que
# le falta a cada localidad tras las fuentes más baratas, sin prioridad entre
# ellas: ninguna localidad tiene preferencia sobre otra del mismo SHAC.
SHARED_CAP_SOURCES = ("Acuerdo",)

# Igual que el acuerdo, el pozo costero es UNA obra: los 120 L/s son los de la
# accion `nuevo_pozo_a_5km` (q = 0.12 m3/s), no 120 por localidad. Solo dos
# localidades lo tienen —El Esfuerzo y Quilimari, nodos 25 y 26— de modo que
# aplicarlo por enlace duplicaba la capacidad, y se nota: el frente entregaba
# 37.7 Mm3 contra los 19.7 de WMS2Ma, casi exactamente el doble.
#
# El grupo NO es un SHAC: es la obra. Todas las localidades con enlace al pozo
# comparten el mismo cupo, de ahi el nombre unico en `grupo_compartido`.
SHARED_CAP_SOURCES_OBRA = ("PozoCostero", "Camiones")

# Los camiones tienen un tope de flota COMPARTIDO por todas las localidades: 50
# L/s en total, no 1e9 por enlace como los trataba `CAP_LPS`. En volumen anual es
# holgado —30 240 m3/semana contra los ~2 000 que entrega el frente— de modo que
# no cambia el total, pero muerde en las semanas punta de verano, y ahi esta lo
# que faltaba: cuando la flota satura, el residuo NO se entrega y queda como
# deficit. Con el tope en 1e9 los camiones absorbian todo el faltante y la
# cascada cerraba siempre al 100 %, que es el origen del 3.3x de volumen de
# camiones contra WMS2Ma.
#
# Este tope no esta en el `Maximum Flow Volume` del transmission link —ahi los
# enlaces de camiones vienen en 0, sin restriccion— sino en el nodo de
# suministro, de modo que `orden_weap` no lo puede leer y hay que darselo aparte.
CAP_CAMIONES_LPS = 50.0

# Las dos desaladoras NO tienen alcance distinto. El `Maximum Flow Volume` de los
# ocho enlaces de desalacion es el mismo,
#
#     If(Max(desalacion_costera, desalacion_completa) > 0, 1, 0.000000001)
#
# de modo que cualquiera de las dos plantas habilita a cualquier pueblo, con 1 m3/s
# de tubo. No hay ninguna reserva de la costera para las localidades de Q09.


def merit_order(unit_costs: dict | None = None,
                sources: tuple[str, ...] = CASCADE_SOURCES) -> list[str]:
    """Orden de despacho por costo unitario CRECIENTE.

    El orden se DERIVA de los precios en vez de fijarse, porque son parámetros
    del análisis: al barrer tarifas para mapear vulnerabilidad, un orden fijo
    seguiría despachando según el mérito antiguo y simularía un despacho que
    ningún operador elegiría —por ejemplo, seguir aduciendo cuando la desalación
    pasó a ser más barata—. Además garantiza que el despacho y `cost_calculator`
    usen los MISMOS precios: si divergen, el DPS optimiza contra un sistema
    incoherente consigo mismo.

    Con las tarifas por omisión el resultado es
    ``["Aduccion", "PozoCostero", "Desal", "Camiones"]``, que es el orden que
    antes estaba escrito a mano; el cambio no altera los resultados vigentes.
    """
    costs = dict(UNIT_COST_BY_SOURCE if unit_costs is None else unit_costs)
    faltan = [s for s in sources if s not in costs]
    if faltan:
        raise ValueError(f"Sin costo unitario para {faltan}: no se puede ordenar "
                         f"el despacho. Disponibles: {sorted(costs)}")
    return sorted(sources, key=lambda s: float(costs[s]))


# Orden por omisión, para compatibilidad con quien importe el símbolo.
PRIORITY = merit_order()


def _build_registry(Z, cost):
    """Trimmed port of train_v5_allocation.build_registry: town -> link names.

    Returns {town: {dem, fict, desal_name, cam_name, adu_name, pozo_name, well_name}}
    using FULL target-name strings (resolved to DPS column indices by the caller).
    """
    targ = list(Z.attrs["target_names"]); feat = list(Z.attrs["feature_names"])
    links = [n for n in targ if "AP_TransmissionLinks" in n and "_to_" in n]
    dem_nodes = sorted({n.split("__", 1)[1].rsplit("_to_", 1)[1] for n in links})
    cost = cost.copy()
    cost["withdrawal_node"] = cost["withdrawal_node"].astype(str).str.strip()
    towns = {}
    for dem in dem_nodes:
        m = re.search(r"_Dem_(\w+)", dem)
        if not m:
            continue
        town = m.group(1)
        dcol_name = "AP_WaterDemand__" + dem
        # `dem_enlace` es el destino TAL COMO APARECE en los enlaces; `dem` pasa a ser
        # el nombre completo del nodo. Hay que mantener los dos separados: el nodo de
        # El Manzano aparece TRUNCADO en parte de los enlaces —`APR_Q06_Dem_ElManzanoL`
        # contra `ElManzanoLoClaudio` en la columna de demanda y en el deficit— y los
        # enlaces estan REPARTIDOS entre las dos escrituras: el truncado lleva el pozo
        # propio (0.781 Mm3) y el completo el acuerdo, la desalacion y los camiones
        # (0.153 Mm3). Resolver `dem` al nombre completo antes de recolectar los
        # enlaces hacia que el enlace de pozo propio ya no coincidiera, la localidad
        # quedaba sin `well` y el filtro de mas abajo la descartaba por completo.
        dem_enlace = dem
        if dcol_name not in feat:
            cand = [n for n in feat if n.startswith(dcol_name)]
            if len(cand) != 1:
                continue
            dcol_name = cand[0]
            dem = dcol_name[len("AP_WaterDemand__"):]
            town = re.search(r"_Dem_(\w+)", dem).group(1)
        # Los enlaces del pueblo son los de AMBAS escrituras del destino.
        my = [n for n in links
              if n.endswith("_to_" + dem) or n.endswith("_to_" + dem_enlace)]
        names = {}
        for n in my:
            src = n.split("__", 1)[1].rsplit("_to_", 1)[0].replace("Transmission_Link_from_", "")
            if ("APR_" in src or "APU_" in src) and "_Fict_" in src:
                names["well"] = n
            elif src.startswith("Withdrawal_Node_"):
                node = src.replace("Withdrawal_Node_", "")
                row = cost[cost["withdrawal_node"] == node]
                if len(row):
                    names[str(row.iloc[0]["source_type"]).strip()] = n
            elif src.startswith("DemAGRO_SHAC"):
                names["Acuerdo"] = n
        if "well" not in names:
            continue
        towns[town] = dict(dem=dem, dcol_name=dcol_name, names=names)
    return towns


class WaterfallAllocator:
    """Builds the town->link mapping once; applies the cascade per scenario."""

    def __init__(self, surrogate, feature_names, target_names_surf,
                 unit_costs: dict | None = None,
                 orden_weap_csv: Path | None = None,
                 compartir_obra: bool = False,
                 tope_camiones: bool = False,
                 objetivo: str = "bruto",
                 k_por_localidad: Path | None = None,
                 anio_operacion: dict | None = None,
                 perdidas_csv: Path | None = None,
                 compartir_acuerdo: bool = True,
                 topes_de_cuenca: bool = False):
        self.surr = surrogate
        # El registro town->links se lee del MISMO zarr de entrenamiento que usa
        # el resto del DPS. Antes apuntaba a data/weap_weekly.zarr (layout
        # antiguo de 773 runs), que podía tener otro conjunto de enlaces que el
        # dataset con el que se entrenó el modelo en uso.
        Z = zarr.open_group(str(TRAIN_ZARR_PATH), mode="r")
        # Orden de despacho derivado de las tarifas vigentes (ver merit_order).
        self.priority = merit_order(unit_costs)
        self.unit_costs = dict(UNIT_COST_BY_SOURCE if unit_costs is None else unit_costs)
        cost = pd.read_csv(TOWN_SOURCE_COST_CSV)
        reg = _build_registry(Z, cost)

        surf_idx = {n: i for i, n in enumerate(target_names_surf)}
        feat_idx = {n: i for i, n in enumerate(feature_names)}

        # Resolve each town to DPS column indices; keep only what maps cleanly.
        # `dcol = None` NO descarta la localidad. La demanda de tres pueblos
        # —JuntaTilama, LosCondores, LosMaquis— no esta entre las variables de entrada
        # del modelo, aunque si esta en el zarr: es cobertura del manifiesto, no un
        # hueco de datos. Y la demanda es un DATO conocido, no una prediccion, de modo
        # que el cierre determinista puede recibirla por fuera (`demanda` en
        # `resolver`). Las variantes de cascada, que si la leen de X, se saltan esas
        # localidades en `_objetivo`.
        self.towns = {}
        self.sin_demanda_en_x = []
        for town, T in reg.items():
            dcol = feat_idx.get(T["dcol_name"])
            well_col = surf_idx.get(T["names"].get("well"))
            if well_col is None:
                continue
            if dcol is None:
                self.sin_demanda_en_x.append(town)
            cols = {}
            for st in ["Aduccion", "PozoCostero", "Desal", "Camiones", "Acuerdo"]:
                nm = T["names"].get(st)
                if nm is not None and nm in surf_idx:
                    cols[st] = surf_idx[nm]
            # El deficit de la localidad, que hace falta para el objetivo de
            # balance: lo que la cascada debe repartir es k*D - U, no la
            # necesidad bruta. Ver `objetivo` y `_objetivo_semanal`.
            ucol = surf_idx.get("AP_UnmetDemand__" + T["dem"])
            self.towns[town] = dict(dcol=dcol, well_col=well_col, cols=cols,
                                    ucol=ucol, dem=T["dem"],
                                    dcol_name=T["dcol_name"])
        if self.sin_demanda_en_x:
            logger.info("Sin columna de demanda en X (necesitan `demanda` externa en "
                        "el cierre): %s", sorted(self.sin_demanda_en_x))

        # X-denorm params for the demand column (inverse of normalize_x_value).
        self.x_mean = np.asarray(surrogate.x_mean) if surrogate.x_mean is not None else None
        self.x_std = np.asarray(surrogate.x_std) if surrogate.x_std is not None else None
        self.x_methods = surrogate.transform_methods_x_filt
        self.alpha = surrogate.transform_alpha

        # Grupo de tope compartido por localidad. El acuerdo se limita POR SHAC,
        # de modo que las localidades que extraen del mismo acuífero agrícola
        # comparten los 25 L/s. El grupo se lee del propio nombre del enlace
        # (DemAGRO_SHAC_QXX_fict), no de una tabla aparte, para que no pueda
        # quedar desincronizado del registro.
        self.grupo_compartido = {}
        for town, T in reg.items():
            if town not in self.towns:
                continue
            nm = T["names"].get("Acuerdo")
            g = re.search(r"(DemAGRO_SHAC_Q\d+)", nm or "")
            self.grupo_compartido[town] = g.group(1) if g else town
        _g = {}
        for t, k in self.grupo_compartido.items():
            _g.setdefault(k, []).append(t)
        logger.info("Tope compartido del acuerdo: %d SHAC -> %s",
                    len(_g), {k.replace("DemAGRO_SHAC_", ""): sorted(v)
                              for k, v in sorted(_g.items())})

        # Fuentes con cupo compartido. El acuerdo lo comparte por SHAC; el pozo
        # costero, si se activa, por OBRA: es una sola captacion de 120 L/s.
        # El acuerdo: 25 L/s COMPARTIDOS por SHAC o 25 L/s POR ENLACE. El codigo
        # asumia lo primero, pero el `Maximum Flow Volume` del modelo pone 0.025 m3/s
        # en CADA uno de los ocho enlaces, verificado evaluando la expresion por
        # corrida sobre las 20 locales: cero semanas por encima del tope. En Q09, con
        # cuatro pueblos, eso son 100 L/s disponibles y no 25.
        self.compartidas = tuple(SHARED_CAP_SOURCES) if compartir_acuerdo else ()
        obras = tuple(s for s in SHARED_CAP_SOURCES_OBRA
                      if s != "Camiones" or tope_camiones)
        if compartir_obra and obras:
            self.compartidas += obras
            logger.info("Tope compartido por obra: %s -> %s", ", ".join(obras),
                        sorted(t for t, R in self.towns.items()
                               if set(obras) & set(R["cols"])))
        # Tope de flota de los camiones. Sin esto absorben todo el residuo y la
        # cascada nunca deja demanda insatisfecha.
        self.tope_camiones = tope_camiones
        if tope_camiones:
            logger.info("Tope de flota de camiones: %.0f L/s compartidos",
                        CAP_CAMIONES_LPS)

        # TOPES DE CUENCA. En WEAP la desalacion, el pozo costero y los camiones son
        # `Other Sources`: capacidad de generacion compartida por TODA la cuenca, no
        # por localidad. Medido sobre las corridas locales, el maximo semanal es
        # exactamente 50 L/s en camiones —saturado— y 100 L/s cuando solo opera la
        # desaladora costera, subiendo a ~200-234 cuando entra la completa. Eso son
        # los 0.1 y 0.3 m3/s de generacion, que estan en X como `q_desalacion_*`, de
        # modo que el tope se toma de ahi y es exacto por corrida en vez de una
        # constante. `CAP_LPS` daba 1e9 a la desalacion y 120 L/s POR LOCALIDAD al
        # pozo costero, o sea capacidad casi libre y duplicada.
        self.topes_de_cuenca = topes_de_cuenca
        if topes_de_cuenca:
            self.compartidas = tuple(dict.fromkeys(
                self.compartidas + ("Desal", "PozoCostero", "Camiones")))
            logger.info("Topes de cuenca desde X: Desal = q_costera + q_completa, "
                        "PozoCostero = q_nuevo_pozo, Camiones = %.0f L/s",
                        CAP_CAMIONES_LPS)

        # Objetivo de reparto.
        #   "bruto"   necesidad bruta, demanda / DEMAND_EFFICIENCY. Cierra al 100 %
        #             y, como los camiones van ultimos y sin tope, absorben todo el
        #             residuo: el frente entregaba 3.3 veces el volumen de camiones
        #             de WMS2Ma y solo 0.27 del de desalacion.
        #   "balance" k*D - U, la identidad que impone `balance_correction`, con el
        #             DEFICIT PREDICHO como terminal en vez de los camiones. Lo que
        #             las fuentes no alcanzan a cubrir queda sin cubrir, que es lo
        #             que hace el modelo de referencia. Cierra el balance por
        #             construccion, de modo que el escalado uniforme posterior
        #             queda en factor 1 y deja de inflar los pozos propios.
        #   "perdidas" el requerimiento del modelo, sin ninguna constante ajustada:
        #             `D / (1 - LossRate_nodo) - U` para lo ENTREGADO, y cada enlace
        #             se escribe con su caudal de entrada, `entregado / (1 - LossFrom
        #             System_enlace)`. Medido contra los CSV de WEAP, `(SD + U) / D`
        #             es exactamente `1 / (1 - LossRate)` en las ocho localidades:
        #             1.4286 con 30 % y 2.0 en Pichidangui con 50 %. El k empirico de
        #             1.7083 era la mezcla de ese factor con el sobrecosto de los
        #             enlaces con perdida, que depende de por donde venga el agua y
        #             por tanto de la politica.
        if objetivo not in ("bruto", "balance", "perdidas"):
            raise ValueError(f"objetivo debe ser 'bruto', 'balance' o 'perdidas', "
                             f"no {objetivo!r}")
        self.objetivo = objetivo
        # ── Perdidas del modelo ──────────────────────────────────────────────
        # `p_nodo[town]` es el Loss Rate del nodo de demanda y `p_enlace[(town, st)]`
        # el Loss from System del enlace de esa fuente. El enlace del pozo propio
        # entra como st = "well": su caudal predicho NO es lo que llega al pueblo,
        # y en Pichidangui la diferencia es la mitad.
        self.p_nodo, self.p_enlace = {}, {}
        if perdidas_csv is not None:
            pe = pd.read_csv(perdidas_csv).fillna("")
            dem_de_town = {t: reg[t]["dem"] for t in self.towns if t in reg}
            # El origen viene con guiones bajos en el nombre del target del zarr
            # (`APR_Q06_Fict_Guanguali`) y con espacios en el volcado del modelo
            # (`Withdrawal Node 48`), de modo que hay que indexar las DOS formas: con
            # solo una, los enlaces de pozo propio —que son los que tienen la perdida
            # del 30 y el 50 %— quedaban sin mapear en silencio.
            inv_src = {}
            for town, T in reg.items():
                for st, nm in T["names"].items():
                    o = nm.split("__", 1)[1].rsplit("_to_", 1)[0].replace(
                        "Transmission_Link_from_", "")
                    inv_src[(town, o)] = st
                    inv_src[(town, o.replace("_", " "))] = st
            for _, r in pe.iterrows():
                try:
                    v = float(r["perdida_pct"]) / 100.0
                except ValueError:
                    continue
                dem = str(r["pueblo"]).strip()
                town = next((t for t, d in dem_de_town.items() if d == dem), None)
                if town is None:
                    continue
                if str(r["ambito"]).strip() == "nodo":
                    self.p_nodo[town] = v
                else:
                    o = str(r["origen"]).strip()
                    st = inv_src.get((town, o), inv_src.get((town, o.replace(" ", "_"))))
                    if st is not None and v > 0:
                        self.p_enlace[(town, st)] = v
            logger.info("Perdidas: nodo %s | enlaces con perdida %s",
                        {t: f"{100 * v:.0f}%" for t, v in sorted(self.p_nodo.items())},
                        {f"{t}/{s}": f"{100 * v:.0f}%"
                         for (t, s), v in sorted(self.p_enlace.items())})

        if objetivo in ("balance", "perdidas"):
            # Solo se exige el deficit a las localidades que la CASCADA reparte, que
            # son las que tienen su demanda en X. Las otras no las toca —`_objetivo`
            # devuelve ceros— de modo que su `AP_UnmetDemand` nunca se lee. Tres de
            # ellas no tienen esa columna entre los targets del modelo, y exigirsela
            # impedia registrarlas incluso para el cierre determinista, que calcula el
            # deficit en vez de leerlo.
            sin_u = sorted(t for t, R in self.towns.items()
                           if R["ucol"] is None and R["dcol"] is not None)
            if sin_u:
                raise ValueError(
                    f"Sin columna de deficit para {sin_u}: el objetivo de balance "
                    f"necesita AP_UnmetDemand por localidad.")
            sin_u_ext = sorted(t for t, R in self.towns.items()
                               if R["ucol"] is None)
            if sin_u_ext:
                logger.info("Sin columna de deficit (el cierre lo calcula, pero no "
                            "tiene donde escribirlo): %s", sin_u_ext)

        # k POR LOCALIDAD. El 1.7083 de `balance_correction` es el valor del
        # SISTEMA y por localidad va de 1.51 a 2.10, medido sobre 30 corridas con
        # CV de 0.6 a 1.5 % en las grandes. Aplicar la constante sobreestima la
        # necesidad de El Esfuerzo y Quilimari en un 12 % —las dos que alimenta el
        # pozo costero, y ese excedente es el que la cascada le entregaba, 2.3
        # veces lo que entrega el modelo— y la subestima en Pichidangui, Guanguali
        # y Los Condores en un 15-19 %.
        self.k_town = {}
        if k_por_localidad is not None:
            kt = pd.read_csv(k_por_localidad)
            por_nodo = {str(r["nodo_demanda"]).strip(): float(r["k"])
                        for _, r in kt.iterrows()}
            for town, R in self.towns.items():
                # El registro indexa por localidad; el CSV por nodo de demanda.
                cand = [v for n, v in por_nodo.items() if n.endswith("_" + town)]
                if len(cand) == 1:
                    self.k_town[town] = cand[0]
            falt = sorted(set(self.towns) - set(self.k_town))
            logger.info("k por localidad: %s%s",
                        {t: round(v, 4) for t, v in sorted(self.k_town.items())},
                        f"  (sin dato, usan el del sistema: {falt})" if falt else "")

        # Gating de acciones: columnas q_* en X. Las dos desaladoras se mantienen
        # SEPARADAS porque no tienen el mismo alcance (ver `_gates`): la costera
        # abastece solo a las localidades de Q09, la completa al sistema entero.
        self.q_desal_costera_col = feat_idx.get("q_desalacion_costera")
        self.q_desal_completa_col = feat_idx.get("q_desalacion_completa")
        self.q_desal_cols = [c for c in (self.q_desal_costera_col,
                                         self.q_desal_completa_col) if c is not None]
        self.q_pozo_col = feat_idx.get("q_nuevo_pozo_a_5km")
        self.q_acuerdo_col = feat_idx.get("q_acuerdo")
        self.anio_operacion = dict(anio_operacion or {})
        if self.anio_operacion:
            logger.info("Anio de entrada en operacion: %s", self.anio_operacion)

        # ── Orden y topes leidos del modelo WEAP, si se piden ────────────────
        # Sin esto el despacho usa `merit_order` y `CAP_LPS`, que son una
        # reconstruccion: el orden se deriva de las tarifas y los topes estan
        # escritos a mano. Con esto usa `Supply Preference` y `Maximum Flow
        # Volume` del modelo de referencia. Ver `orden_weap` para la comparacion
        # entre ambos y para que cambia de verdad.
        self.orden_weap = None
        if orden_weap_csv is not None:
            from weap_dps import orden_weap as ow
            self.orden_weap = ow.cargar(Path(orden_weap_csv))
            sin_dato = sorted(set(self.towns) - set(self.orden_weap))
            if sin_dato:
                raise ValueError(
                    f"El volcado de preferencias no cubre {sin_dato}. Un pueblo "
                    f"sin orden no se puede despachar como WEAP: regenera el CSV "
                    f"con list_supply_preferences.py sobre el area vigente.")
            # Las etiquetas del volcado DEBEN ser los mismos tipos de fuente que
            # el registro, que son los de town_source_cost_mapping.csv. Si no lo
            # son, ningun tramo encuentra a que columna escribir y el reparto
            # queda intacto SIN FALLAR: en la primera version del volcado las
            # etiquetas venian en minusculas y el resultado era identico a no
            # aplicar cascada, indistinguible de un acierto.
            for town, R in self.towns.items():
                etq = {s for _, lst in self.orden_weap[town]["tramos"] for s in lst}
                if not (etq & set(R["cols"])):
                    raise ValueError(
                        f"{town}: ninguna etiqueta del volcado coincide con sus "
                        f"fuentes. Volcado {sorted(etq)}, esperadas "
                        f"{sorted(R['cols'])}. El CSV es de una version anterior "
                        f"de list_supply_preferences.py: regeneralo.")

    def _paso(self, town: str, st: str) -> float:
        """Fraccion de lo que entra al enlace que LLEGA al pueblo, `1 - Loss`.

        Vale 1 salvo en los enlaces con `Loss from System` > 0, y solo se aplica con
        el objetivo por perdidas; en los demas el reparto se escribe como antes para
        que las variantes sigan siendo comparables.
        """
        if self.objetivo != "perdidas":
            return 1.0
        return 1.0 - self.p_enlace.get((town, st), 0.0)

    def _cap_lps(self, st: str) -> float:
        """Tope de la fuente en L/s. Los camiones usan el de flota si se activo."""
        if st == "Camiones" and self.tope_camiones:
            return CAP_CAMIONES_LPS
        return CAP_LPS[st]

    def _grupo(self, st: str, town: str) -> str:
        """Clave del cupo compartido de `st` para `town`.

        El acuerdo se comparte por SHAC —lo cede el acuifero agricola— y el pozo
        costero por obra, de modo que las claves son de naturaleza distinta y no
        pueden salir del mismo diccionario.
        """
        if st in SHARED_CAP_SOURCES_OBRA or (self.topes_de_cuenca
                                            and st in ("Desal", "PozoCostero",
                                                       "Camiones")):
            return f"OBRA_{st}"
        return self.grupo_compartido.get(town, town)

    def _objetivo(self, out: np.ndarray, X_used: np.ndarray,
                  town: str, R: dict) -> np.ndarray:
        """Volumen que la cascada debe cubrir en la localidad, m3/semana.

        Devuelve ceros cuando la demanda de la localidad no esta en X: las variantes de
        cascada solo saben leerla de ahi, de modo que no reparten nada en esos pueblos y
        sus enlaces quedan como los predice el emulador, igual que antes de registrarlos.
        """
        sec = segundos_por_semana(out.shape[0])
        if R.get("dcol") is None:
            return np.zeros(out.shape[0])
        d = np.maximum(self._denorm_x(X_used[:, R["dcol"]], R["dcol"]), 0.0) * sec
        if self.objetivo == "perdidas":
            # Requerimiento ENTREGADO del modelo, sin constantes ajustadas.
            u = np.maximum(np.nan_to_num(out[:, R["ucol"]]), 0.0) * sec
            eff = 1.0 - self.p_nodo.get(town, 1.0 - DEMAND_EFFICIENCY)
            return np.maximum(d / eff - u, 0.0)
        if self.objetivo == "bruto":
            return d / DEMAND_EFFICIENCY
        # k*D - U, con el deficit tal como lo predice el emulador. No se toca:
        # es la base de J2, J51 y J52.
        from weap_dps.balance_correction import K_BALANCE
        u = np.maximum(np.nan_to_num(out[:, R["ucol"]]), 0.0) * sec
        k = self.k_town.get(town, K_BALANCE)
        return np.maximum(k * d - u, 0.0)

    def _gates(self, X_used: np.ndarray, town: str) -> dict:
        """Disponibilidad de cada fuente SEMANA A SEMANA para una localidad.

        El gate se evalua por paso de tiempo, no una vez sobre todo el horizonte.
        La version anterior usaba `np.nanmax(X_used[:, c]) > 0`, es decir, bastaba
        que la accion se encendiera alguna vez para que la cascada despachara la
        obra desde la primera semana: una desaladora activada en 2045 entregaba
        agua desde 2027 mientras el CAPEX se cobraba en la fecha correcta. Medido
        sobre el frente, eso ocurria en el 37.8 % de las semanas para la
        desalacion, el 42.0 % para el pozo costero y el 67.5 % para el acuerdo, y
        subestimaba J4 en un 5.4 % mediano (hasta 51.6 %) ademas de distorsionar
        por completo el reparto entre fuentes.
        """
        Tn = X_used.shape[0]

        def on(col):
            # `X_used` viene NORMALIZADO. Comparar el z-score contra 0 no pregunta si
            # la accion esta encendida sino si esta por encima de su media, que para
            # una columna casi siempre encendida invierte el resultado. Hay que
            # deshacer la normalizacion, que es justo para lo que existe `_denorm_x`.
            return (self._denorm_x(X_used[:, col], col) > 1e-9 if col is not None
                    else np.zeros(Tn, bool))
        # CUALQUIERA de las dos plantas habilita el enlace de CUALQUIER pueblo: el
        # tope del enlace es `Max(costera, completa) > 0` en los ocho. Reservar la
        # costera para las localidades de Q09 —y decidirlo con `"Q09" in town`, que
        # con claves cortas como `Pichidangui` daba False en las cuatro— dejaba a
        # Pichidangui sin desalacion en toda politica que construyera solo la
        # costera: WEAP le entregaba entre 11.9 y 27.3 Mm3 y el cierre cero, con el
        # faltante integro saliendo por camiones.
        desal = on(self.q_desal_completa_col) | on(self.q_desal_costera_col)
        g = {"Desal": desal,
             "PozoCostero": on(self.q_pozo_col),
             "Acuerdo": on(self.q_acuerdo_col)}
        # Anio de entrada en operacion: la bandera de accion no basta.
        if self.anio_operacion:
            sem = np.arange(Tn)
            for st, anio in self.anio_operacion.items():
                if st in g:
                    g[st] = g[st] & (sem >= (anio - ANIO_INICIO_SERIE) * 52)
        return g

    # ── inverse X transform for the demand column ──
    def _denorm_x(self, x_norm: np.ndarray, col: int) -> np.ndarray:
        if self.x_mean is None:
            return x_norm
        unstd = x_norm * (self.x_std[col] if self.x_std[col] > 1e-12 else 1.0) + self.x_mean[col]
        method = "none"
        if self.x_methods is not None and col < len(self.x_methods):
            method = str(self.x_methods[col])
        if method == "log":
            return np.maximum(np.exp(np.clip(unstd, -30, 30)) - self.alpha, 0.0)
        if method == "arcsinh":
            return np.sinh(unstd) * self.alpha
        return unstd

    def apply(self, surf_denorm: np.ndarray, X_used: np.ndarray) -> np.ndarray:
        """Return surf_denorm with the cascade allocation written into the links.

        Recorre las fuentes por ORDEN DE MÉRITO (bucle externo) y las localidades
        por dentro, en vez de al revés. El orden importa: las fuentes de tope
        COMPARTIDO —hoy solo el acuerdo, ver SHARED_CAP_SOURCES— necesitan ver el
        faltante de todas las localidades del grupo a la vez para poder repartir
        el cupo a prorrata. Con el bucle invertido, cada localidad consumía el
        tope completo como si fuera suyo.
        """
        out = surf_denorm.copy()
        Tn = out.shape[0]

        # Faltante por localidad tras el pozo propio, que es el ancla de la cascada.
        rem, gates = {}, {}
        for town, R in self.towns.items():
            need = self._objetivo(out, X_used, town, R)                     # m3/week
            well = np.maximum(out[:, R["well_col"]], 0.0)
            # Con el objetivo por perdidas, `need` es lo ENTREGADO y el caudal del
            # enlace del pozo no es lo que llega: en Pichidangui se pierde la mitad.
            if self.objetivo == "perdidas":
                well = well * (1.0 - self.p_enlace.get((town, "well"), 0.0))
            rem[town] = np.maximum(need - well, 0.0)
            gates[town] = self._gates(X_used, town)

        if self.orden_weap is not None:
            return self._apply_weap(out, rem, gates, Tn, X_used)

        # Tope en m3/semana, no en m3/7-dias: la semana 48 tiene 8 dias.
        sec = segundos_por_semana(Tn)
        for st in self.priority:
            cap = self._cap_lps(st) * sec / 1000.0
            elegibles = [t for t, R in self.towns.items() if st in R["cols"]]
            if not elegibles:
                continue

            if st in self.compartidas:
                # Un cupo por grupo, repartido en proporción al faltante.
                grupos = {}
                for t in elegibles:
                    grupos.setdefault(self._grupo(st, t), []).append(t)
                for _, miembros in grupos.items():
                    activos = {t: np.where(gates[t].get(st, np.ones(Tn, bool)),
                                           rem[t], 0.0) for t in miembros}
                    total = np.sum([activos[t] for t in miembros], axis=0)
                    entrega = np.minimum(total, cap)
                    # Sin faltante no hay reparto; el where evita 0/0.
                    escala = np.divide(entrega, total, out=np.zeros(Tn),
                                       where=total > 1e-12)
                    for t in miembros:
                        f = activos[t] * escala
                        out[:, self.towns[t]["cols"][st]] = f
                        rem[t] = rem[t] - f
            else:
                for t in elegibles:
                    g = gates[t].get(st)
                    if g is None:
                        g = np.ones(Tn, bool)
                    f = np.where(g, np.minimum(rem[t], cap), 0.0)
                    out[:, self.towns[t]["cols"][st]] = f
                    rem[t] = rem[t] - f
        return out

    # ── despacho tal como esta configurado en WEAP ───────────────────────────
    def _cap_weap(self, town: str, st: str, n_semanas: int) -> np.ndarray:
        """Tope del enlace en m3/semana, del modelo y no de `CAP_LPS`.

        Devuelve un vector porque la semana 48 tiene 8 dias: un tope expresado en
        caudal se traduce a un volumen distinto en ese timestep.
        """
        from weap_dps.orden_weap import SIN_TOPE
        sec = segundos_por_semana(n_semanas)
        # El tope de flota de los camiones no esta en el enlace sino en el nodo de
        # suministro, de modo que el volcado lo entrega sin restriccion y hay que
        # imponerlo aqui. Vease CAP_CAMIONES_LPS.
        if st == "Camiones" and self.tope_camiones:
            return CAP_CAMIONES_LPS * sec / 1000.0
        c = self.orden_weap[town]["topes"].get(st, SIN_TOPE)
        return float(c) * sec

    def _cap_cuenca(self, st: str, X_used: np.ndarray, Tn: int) -> np.ndarray | None:
        """Capacidad de generacion de cuenca, en m3/semana, o None si no aplica.

        Las tres fuentes que en WEAP son `Other Sources` tienen una capacidad
        compartida por toda la cuenca. Cuando estan activas el agua entra al sistema;
        que se use o no lo decide la preferencia de suministro, de modo que es un
        TOPE y no una entrega fija. La capacidad de la desalacion y del pozo costero
        esta en X —`q_desalacion_costera`, `q_desalacion_completa`,
        `q_nuevo_pozo_a_5km`, en m3/s— y por tanto es exacta por corrida.
        """
        if not self.topes_de_cuenca:
            return None
        sec = segundos_por_semana(Tn)
        if st == "Camiones":
            return np.full(Tn, CAP_CAMIONES_LPS) * sec / 1000.0
        cols = {"Desal": [self.q_desal_costera_col, self.q_desal_completa_col],
                "PozoCostero": [self.q_pozo_col]}.get(st)
        if not cols:
            return None
        q = np.zeros(Tn)
        for c in cols:
            if c is not None:
                q = q + np.maximum(np.nan_to_num(X_used[:, c]), 0.0)
        return q * sec

    def _apply_weap(self, out, rem, gates, Tn, X_used=None):
        """Reparte recorriendo los TRAMOS DE PREFERENCIA de WEAP.

        Tres diferencias con la cascada por orden de merito, y las tres importan:

        - El orden es el de `Supply Preference`, por localidad. Hoy coincide con
          el de merito en los ocho pueblos, pero deja de ser una coincidencia que
          haya que verificar a mano cada vez que se toca el modelo o las tarifas.

        - El tope de cada enlace sale de `Maximum Flow Volume`. `CAP_LPS` daba
          2 L/s a la aduccion y 120 al pozo costero, cuando en WEAP ninguno de los
          dos tiene tope; el unico acotado de verdad es la aduccion de Guanguali,
          que esta cerrada y a la que la cascada le entregaba la fuente mas barata.

        - Las fuentes EMPATADAS en preferencia se sirven a prorrata del faltante,
          no en secuencia, porque es lo que hace WEAP. El pozo propio no participa:
          sigue siendo el ancla, con su caudal nativo, que es la variable que el
          emulador predice bien.

        El recorrido es por valor de preferencia ASCENDENTE y global, no por
        localidad, porque una fuente de tope compartido —el acuerdo, 25 L/s por
        SHAC— puede aparecer en preferencia 1 para una localidad y en 5 para las
        demas del mismo acuifero. Recorriendo global, la de preferencia mas alta
        toma primero del cupo comun, que es el comportamiento de WEAP; recorriendo
        por localidad, el orden del diccionario decidiria quien se queda con el
        agua.
        """
        # Cupo remanente de cada grupo de tope compartido, semana a semana.
        cap_grupo = {}
        for town in self.towns:
            for st in self.compartidas:
                g = self._grupo(st, town)
                if st in self.towns[town]["cols"] and (g, st) not in cap_grupo:
                    cc = (self._cap_cuenca(st, X_used, Tn)
                          if X_used is not None else None)
                    cap_grupo[(g, st)] = (cc.copy() if cc is not None
                                          else self._cap_weap(town, st, Tn).copy())

        prefs = sorted({p for t in self.towns
                        for p, _ in self.orden_weap[t]["tramos"]})
        for p in prefs:
            # Que fuentes de cascada toca cada localidad en este tramo. El pozo
            # propio queda fuera por ser el ancla.
            tramo = {}
            for town, R in self.towns.items():
                sts = [s for pr, lst in self.orden_weap[town]["tramos"] if pr == p
                       for s in lst if s in R["cols"]]
                if sts:
                    tramo[town] = sts

            for st in self.compartidas:
                miembros = [t for t, sts in tramo.items() if st in sts]
                if not miembros:
                    continue
                grupos = {}
                for t in miembros:
                    grupos.setdefault(self._grupo(st, t), []).append(t)
                for g, ms in grupos.items():
                    activos = {t: np.where(gates[t].get(st, np.ones(Tn, bool)),
                                           rem[t], 0.0) for t in ms}
                    total = np.sum([activos[t] for t in ms], axis=0)
                    disp = cap_grupo[(g, st)]
                    entrega = np.minimum(total, disp)
                    escala = np.divide(entrega, total, out=np.zeros(Tn),
                                       where=total > 1e-12)
                    for t in ms:
                        f = activos[t] * escala          # ENTREGADO
                        # El enlace transporta mas de lo que entrega si tiene
                        # perdida; el cupo compartido se consume con el caudal de
                        # entrada, no con lo entregado.
                        out[:, self.towns[t]["cols"][st]] = f / self._paso(t, st)
                        rem[t] = rem[t] - f
                    cap_grupo[(g, st)] = np.maximum(disp - entrega, 0.0)

            # Fuentes de tope propio. Si una localidad tiene mas de una empatada,
            # el faltante se reparte en proporcion a la capacidad de cada una;
            # con el pozo propio excluido hoy no ocurre en ningun pueblo, pero la
            # rama existe para que un cambio de preferencias no pase inadvertido.
            for town, sts in tramo.items():
                propias = [s for s in sts if s not in self.compartidas]
                if not propias:
                    continue
                # El tope es del ENLACE, asi que lo entregable es el tope por su
                # factor de transporte.
                caps = {s: self._cap_weap(town, s, Tn) * self._paso(town, s)
                        for s in propias}
                gs = {s: gates[town].get(s, np.ones(Tn, bool)) for s in propias}
                disp = {s: np.where(gs[s], caps[s], 0.0) for s in propias}
                tot = np.sum([disp[s] for s in propias], axis=0)
                for s in propias:
                    if len(propias) == 1:
                        f = np.minimum(rem[town], disp[s])
                    else:
                        cuota = np.divide(disp[s], tot, out=np.zeros(Tn),
                                          where=tot > 1e-12)
                        f = np.minimum(rem[town] * cuota, disp[s])
                    out[:, self.towns[town]["cols"][s]] = f / self._paso(town, s)
                    rem[town] = rem[town] - f
        return out
