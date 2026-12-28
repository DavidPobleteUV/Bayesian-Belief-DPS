# -*- coding: utf-8 -*-
"""
cost_calculator.py — Calcula los 5 objetivos del Pareto (J1..J5) a partir
de las salidas DESNORMALIZADAS del MLP.

Objetivos:
  J1 = min_gw_storage      (maximizar)
  J2 = unmet_ap_total      (minimizar)  [m³ acumulados]
  J3 = agricultural_value  (maximizar)  [CLP acumulados]
  J4 = supply_cost_total   (minimizar)  [CLP acumulados]
  J5 = weeks_in_failure    (minimizar)  [conteo]

Cada función toma los outputs del rollout y devuelve un escalar.
La signature de cada Jx es:  fn(gw_denorm, surf_denorm, target_names, actions_history, mask) -> float
"""

from __future__ import annotations

import logging
import re
from typing import Sequence

import numpy as np
import pandas as pd

from weap_dps.calendario_weap import segundos_por_semana
from weap_dps.config_weap import (
    ACUERDO_CAP_NOMINAL_LPS,
    ACUERDO_K_SHORT_TON_POR_MM3,
    ACUERDO_TARIFA_AGRICULTOR,
    DESAL_K_ACTIVO,
    DESAL_K_TABLA,
    SHRINK_ACTIVO,
    SHRINK_PENDIENTE,
    SHRINK_INTERCEPTO,
    J7_VALIDACION_JORNADAS_ANUALES,
    JORNADAS_POR_SHORT_TON,
    PRECIO_PALTO_CLP_PER_KG,
    TARIFA_ACUERDO_CLP_PER_M3,
    UNIT_COST_BY_SOURCE,
    TOWN_SOURCE_COST_CSV,
    REFERENCE_DIR,
    PUMPING_RHO_KG_PER_M3, PUMPING_G_M_PER_S2,
    PUMPING_EFFICIENCY, PUMPING_EXTRA_LIFT_M,
    ENERGY_PRICE_CLP_PER_KWH, J_PER_KWH,
    DISCOUNT_RATE, BASE_YEAR, ANALYSIS_HORIZON_Y, USD_CLP_RATE,
    ACTION_INFRA_PARAMS,
    ACTION_NAMES_QUANTITY, CAPEX_FIJO_AMPLIACION, DPS_CAP_CONTINUA,
    LEVER_DESAL_CONTINUA, capex_desal,
    J5_FAILURE_THRESHOLD_FRAC, J51_THRESHOLD_FRAC, WEEKS_PER_YEAR, WARMUP_WEEKS,
)
from weap_dps.action_translator import ACTION_NAMES_BINARY

logger = logging.getLogger(__name__)

# act_* -> q_*: las dos listas estan en el MISMO orden por contrato de
# config_weap, que es lo que permite emparejar una obra con su caudal.
QDE = dict(zip(ACTION_NAMES_BINARY, ACTION_NAMES_QUANTITY))

# ─── Unidades / conversiones (WEAP) ─────────────────────────────────
SECONDS_PER_WEEK   = 604800     # 7 × 86400 — para convertir m³/s × semana → m³
KG_PER_SHORT_TON   = 907.18474  # 1 short ton (US) = 907.18 kg (NO metric ton)
M3_TO_MM3          = 1e-6       # m³ → Mm³ (millones)


# ─── Lookup de costos por Withdrawal Node / DemAGRO ─────────────────
def _load_cost_lookup() -> dict:
    """
    Carga el CSV town_source_cost_mapping.csv y devuelve dos lookups:
      - by_node:  {str(withdrawal_node): (source_type, town)}
      - by_demagro: {DemAGRO_SHAC_QXX_fict: (source_type, town)}

    El CSV vive en data_weap/reference/ y solo MAPEA nodo -> tipo de fuente. No
    trae precios: llevaba una columna `unit_cost_clp_m3` con valores obsoletos que
    ninguna ruta usaba (el precio sale siempre de UNIT_COST_BY_SOURCE) y que
    inducia a error a quien abriera el archivo. Se elimino.
    """
    if not TOWN_SOURCE_COST_CSV.exists():
        logger.warning("CSV de costos no encontrado: %s", TOWN_SOURCE_COST_CSV)
        return {}
    import pandas as pd
    df = pd.read_csv(TOWN_SOURCE_COST_CSV)
    lookup = {}
    for _, row in df.iterrows():
        key = str(row["withdrawal_node"]).strip()
        lookup[key] = (
            str(row["source_type"]).strip(),
            str(row["town"]).strip(),
        )
    return lookup


_COST_LOOKUP_CACHE: dict | None = None


def _get_cost_lookup() -> dict:
    global _COST_LOOKUP_CACHE
    if _COST_LOOKUP_CACHE is None:
        _COST_LOOKUP_CACHE = _load_cost_lookup()
    return _COST_LOOKUP_CACHE


# ─── Helper: extraer fuente y zona del link name ────────────────────
import re

# Tolera tokens estructurales con espacio O underscore (naming viejo vs nuevo
# tras el rename espacios→underscores). El source capturado conserva sus _.
_RE_LINK_SOURCE = re.compile(r"Transmission[ _]Link[ _]from[ _](.+?)[ _]to[ _]")


def _parse_link_source(col_name: str) -> str | None:
    """De 'AP_TransmissionLinks__Transmission_Link_from_APR_Q01_Fict_X_to_Y'
       (o con espacios) devuelve 'APR_Q01_Fict_X'."""
    m = _RE_LINK_SOURCE.search(col_name)
    return m.group(1).strip() if m else None


def _depth_series_for_pozo_group(
    gw_denorm: np.ndarray,
    target_names_gw: list[str],
    source_level2: str,
) -> np.ndarray | None:
    """
    Promedia las series temporales WF_DepthToWater_m de todos los pozos
    bajo `source_level2` (e.g. 'APR_Q01_Fict_JuntaTilama').

    Si no hay match exacto, hace fallback al SHAC (zona Q01..Q09):
    promedia todos los WF_DepthToWater_m del mismo SHAC.

    Returns
    -------
    depth_series (T,) o None si no hay depth en absoluto.
    """
    # 1. Match exacto por source_level2 (ej. APR_Q01_Fict_JuntaTilama)
    cols = [
        i for i, n in enumerate(target_names_gw)
        if "WF_DepthToWater_m" in n and source_level2 in n
    ]
    if cols:
        return np.nanmean(gw_denorm[:, cols], axis=1)

    # 2. Fallback: extraer SHAC (Q01..Q09) y promediar todos los pozos del SHAC
    m = re.search(r"Q(\d{1,2})", source_level2)
    if m is None:
        return None
    shac_tag = f"Q{int(m.group(1)):02d}"
    cols = [
        i for i, n in enumerate(target_names_gw)
        if "WF_DepthToWater_m" in n and shac_tag in n
    ]
    if cols:
        logger.info("    Fallback depth %s (sin pozos directos) → promedio SHAC %s (%d pozos)",
                    source_level2, shac_tag, len(cols))
        return np.nanmean(gw_denorm[:, cols], axis=1)
    return None


def _pumping_cost_per_week(
    flow_m3_per_week: np.ndarray,
    depth_to_water_m: np.ndarray,
) -> np.ndarray:
    """
    Costo eléctrico semana a semana para bombear flow_m3_per_week desde
    profundidad depth_to_water_m + EXTRA_LIFT_M.

    Returns
    -------
    cost_per_week (T,)  CLP
    """
    head = depth_to_water_m + PUMPING_EXTRA_LIFT_M               # m
    energy_J = (flow_m3_per_week * PUMPING_RHO_KG_PER_M3
                * PUMPING_G_M_PER_S2 * head / PUMPING_EFFICIENCY)
    energy_kWh = energy_J / J_PER_KWH
    return energy_kWh * ENERGY_PRICE_CLP_PER_KWH


def _safe_indices(names: Sequence[str], patterns: list[str]) -> list[int]:
    return [i for i, n in enumerate(names) if any(p in n for p in patterns)]


# ─── J1: GW storage (maximizar) ──────────────────────────────────────────
def j1_gw_storage(gw_denorm: np.ndarray,
                  target_names: list[str],
                  mask: np.ndarray | None = None,
                  decision_start_week: int = WARMUP_WEEKS) -> float:
    """
    Suma de SHAC_storage_Acuifero_Q01..Q09_MF_m3, agregada como el mínimo
    a lo largo del horizonte de decisión (desde decision_start_week).
    Cuanto mayor el mínimo histórico, mejor.
    """
    cols = _safe_indices(target_names,
                          ["SHAC_storage_Acuifero_Q01_MF_m3",
                           "SHAC_storage_Acuifero_Q02_MF_m3",
                           "SHAC_storage_Acuifero_Q03_MF_m3",
                           "SHAC_storage_Acuifero_Q04_MF_m3",
                           "SHAC_storage_Acuifero_Q05_MF_m3",
                           "SHAC_storage_Acuifero_Q06_MF_m3",
                           "SHAC_storage_Acuifero_Q07_MF_m3",
                           "SHAC_storage_Acuifero_Q08_MF_m3",
                           "SHAC_storage_Acuifero_Q09_MF_m3"])
    if not cols:
        return float("nan")
    series = gw_denorm[decision_start_week:, cols].sum(axis=1)
    return float(np.nanmin(series))


# ─── J2: Unmet demand AP (minimizar) ─────────────────────────────────────
def j2_unmet_ap(surf_denorm: np.ndarray,
                target_names: list[str],
                decision_start_week: int = WARMUP_WEEKS) -> float:
    """
    Suma cumulativa de Demanda No Atendida AP (towns) en m³ a lo largo
    del horizonte.

    Las columnas AP_UnmetDemand están en m³/s (caudal instantáneo);
    multiplicamos por SECONDS_PER_WEEK para convertir a m³/semana antes
    de sumar.

    Clipeamos a 0 antes de sumar: el MLP puede predecir valores ligeramente
    negativos por la inversa del log transform (exp(z) - alpha puede caer
    hasta -0.1 por columna), pero unmet demand físico es siempre ≥ 0.
    """
    cols = _safe_indices(target_names,
                          ["AP_UnmetDemand", "Demanda No Atendida (l_s) - Agua Potable",
                           "Demanda No Atendida AP"])
    if not cols:
        return float("nan")
    # m³/s × 604800 s/semana = m³/semana
    series_m3 = surf_denorm[decision_start_week:, cols] * SECONDS_PER_WEEK
    # Clip negativos a 0 (sin significado físico)
    series_m3 = np.maximum(series_m3, 0.0)
    return float(np.nansum(series_m3))


# ─── Producción agrícola física, base común de J3 y J7 ───────────────────
def _factor_desal_anual(actions_history: np.ndarray | None,
                        action_names_order: list[str] | None,
                        n_years: int) -> np.ndarray | None:
    """Factor que devuelve la produccion que el gradiente espurio de la
    desaladora le habia quitado. None si la correccion esta apagada.

    Ver DESAL_K_ACTIVO en config_weap para QUE se corrige y por que. Aca solo
    se interpola la tabla medida sobre la capacidad instalada de cada ano.

    `actions_history[year, i]` esta en m3/s; la tabla en L/s. Fuera del rango
    medido `np.interp` satura en los extremos, que es lo correcto: no hay
    medicion mas alla de 70 L/s y extrapolar un gradiente espurio seria
    inventar.
    """
    if not DESAL_K_ACTIVO:
        return None
    if actions_history is None or action_names_order is None:
        return None
    if "q_desalacion_completa" not in action_names_order:
        return None
    j = action_names_order.index("q_desalacion_completa")
    cap = np.asarray(actions_history[:, j], float) * 1000.0
    if len(cap) < n_years:
        cap = np.concatenate([cap, np.full(n_years - len(cap), cap[-1] if len(cap) else 0.0)])
    xs = [t[0] for t in DESAL_K_TABLA]
    ys = [t[1] for t in DESAL_K_TABLA]
    return np.interp(np.nan_to_num(cap[:n_years]), xs, ys)


def _produccion_anual_short_ton(surf_denorm: np.ndarray,
                                target_names: list[str],
                                decision_start_week: int,
                                actions_history: np.ndarray | None = None,
                                action_names_order: list[str] | None = None,
                                ) -> np.ndarray | None:
    """Producción de palto por año, en toneladas cortas. None si no hay columnas.

    Se extrae una sola vez porque J3 (valor) y J7 (trabajo) salen de la MISMA
    serie física; si cada uno la recalculara, un cambio en el filtro de columnas
    podría dejarlos midiendo producciones distintas sin que nada falle.
    """
    cols = [i for i, n in enumerate(target_names)
            if "AGR_AnnualCropProduction" in n and ("Palto" in n or "palto" in n)]
    if not cols:
        return None
    # Producción está replicada weekly → tomamos el mean por año (= valor anual).
    # Clip negativos del MLP (sin significado físico).
    series = np.maximum(surf_denorm[decision_start_week:, cols], 0.0)
    n_years = series.shape[0] // WEEKS_PER_YEAR
    anual = np.array([
        np.nansum(np.nanmean(series[y * WEEKS_PER_YEAR:(y + 1) * WEEKS_PER_YEAR],
                             axis=0))
        for y in range(n_years)
    ])

    # Corrección por tope de enlace liberado. Va AQUÍ y no en J3 y J7 por
    # separado justamente por lo que dice el docstring: los dos salen de esta
    # serie, y corregirla en un solo lugar es lo que impide que terminen
    # midiendo producciones distintas. El emulador no puede responder al tope
    # porque este se aplica después de su predicción, así que la pérdida se
    # resta aquí con una pendiente medida. Ver ACUERDO_K_SHORT_TON_POR_MM3 en
    # config_weap para la medición, el motivo y el límite de validez.
    if ACUERDO_K_SHORT_TON_POR_MM3 > 0:
        exceso_mm3 = exceso_acuerdo_anual(
            surf_denorm, target_names, decision_start_week) * M3_TO_MM3
        anual = np.maximum(anual - ACUERDO_K_SHORT_TON_POR_MM3 * exceso_mm3, 0.0)

    # Corrección del gradiente espurio de la desaladora. Va en el MISMO lugar y
    # por el mismo motivo que la del Acuerdo: J3 y J7 salen de esta serie, y
    # corregirla una sola vez es lo que impide que terminen midiendo
    # producciones distintas.
    fac = _factor_desal_anual(actions_history, action_names_order, n_years)
    if fac is not None:
        anual = anual * fac

    # Corrección del ENCOGIMIENTO: lleva la escala del emulador a la de WEAP
    # invirtiendo la recta medida sobre los 123 runs retenidos. Va despues del
    # factor de desaladora y en este mismo punto, por el motivo de arriba.
    # Ver SHRINK_ACTIVO en config_weap para la medicion y sus limites.
    if SHRINK_ACTIVO:
        anual = np.maximum((anual - SHRINK_INTERCEPTO) / SHRINK_PENDIENTE, 0.0)
    return anual


def volumen_acuerdo_anual(surf_denorm: np.ndarray,
                          target_names: list[str],
                          decision_start_week: int = WARMUP_WEEKS) -> np.ndarray:
    """Volumen cedido por el Acuerdo, m³ por año.

    Son los enlaces cuya fuente es un nodo agrícola ficticio por SHAC
    (`DemAGRO_SHAC_*_fict`) — los mismos que J4 factura como "Acuerdo". Se aísla
    en una función porque ahora lo usan DOS objetivos: J4 lo cobra al operador y
    J3 lo acredita como ingreso del predio. Si cada uno lo derivara por su lado,
    el pago cobrado y el pago acreditado podrían dejar de ser el mismo volumen.
    """
    n_years = (surf_denorm.shape[0] - decision_start_week) // WEEKS_PER_YEAR
    total = np.zeros(n_years)
    for j, name in enumerate(target_names):
        if "Transmission Link from" not in name and "Transmission_Link_from" not in name:
            continue
        src = _parse_link_source(name)
        if src is None or not src.startswith("DemAGRO_SHAC"):
            continue
        flujo = np.maximum(surf_denorm[decision_start_week:, j], 0.0)
        total += _weekly_to_yearly(flujo, n_years)
    return total


def exceso_acuerdo_anual(surf_denorm: np.ndarray,
                         target_names: list[str],
                         decision_start_week: int = WARMUP_WEEKS,
                         cap_lps: float = ACUERDO_CAP_NOMINAL_LPS) -> np.ndarray:
    """Volumen cedido POR ENCIMA del tope nominal por enlace, m³ por año.

    Es el agua que solo circula porque se levantó la convención de los 25 L/s:
    por cada enlace y cada semana, la parte del caudal que supera el tope. Se
    calcula enlace por enlace y NO sobre el agregado del SHAC, porque el tope de
    WEAP (`Maximum Flow Volume`) se aplica a cada enlace por separado — medido
    sobre el agregado daba cero, y por localidad Pichidangui supera los 25 L/s
    en el 18,1 % de las semanas y Quilimarí en el 5,1 %.

    Las columnas de enlace están en **m³ por semana**, no en m³/s: lo fija el
    cierre, que escribe `cap_enlace = L/s / 1000 × segundos` en ellas, y
    `volumen_acuerdo_anual` las suma sin factor de segundos. Confundirlo con
    m³/s da un error de 604800x.
    """
    n_years = (surf_denorm.shape[0] - decision_start_week) // WEEKS_PER_YEAR
    total = np.zeros(n_years)
    if cap_lps <= 0:
        return total
    sec = segundos_por_semana(surf_denorm.shape[0])[decision_start_week:]
    tope = cap_lps / 1000.0 * sec
    for j, name in enumerate(target_names):
        if "Transmission Link from" not in name and "Transmission_Link_from" not in name:
            continue
        src = _parse_link_source(name)
        if src is None or not src.startswith("DemAGRO_SHAC"):
            continue
        flujo = np.maximum(surf_denorm[decision_start_week:, j], 0.0)
        total += _weekly_to_yearly(np.maximum(flujo - tope, 0.0), n_years)
    return total


# ─── J3: Valor agrícola anual (maximizar) ─────────────────────────────────
def j3_agricultural_value(surf_denorm: np.ndarray,
                          target_names: list[str],
                          decision_start_week: int = WARMUP_WEEKS,
                          precio_clp_per_kg: float = PRECIO_PALTO_CLP_PER_KG,
                          tarifa_acuerdo: float = ACUERDO_TARIFA_AGRICULTOR,
                          actions_history: np.ndarray | None = None,
                          action_names_order: list[str] | None = None) -> float:
    """
    Valor agrícola **NPV descontado al 10%** (CLP), año base = BASE_YEAR.

    Mismo patrón que J4: cada año se calcula la producción × precio, se
    descuenta a t=0 y se suma.

      annual_value_t = production_short_ton_t × 907.18 kg × precio
                       + volumen_cedido_t × tarifa_acuerdo
      NPV = Σ_t (annual_value_t / (1 + r)^t)

    EL SEGUNDO TÉRMINO ES EL PAGO DEL ACUERDO, y antes no estaba. El acuerdo de
    reasignación transfiere agua de riego a agua potable: el predio pierde
    producción y RECIBE un pago de `ACUERDO_TARIFA_AGRICULTOR` por m³ cedido.
    J4 factura al operador el total (tarifa + costo de transacción), pero hasta
    ahora el pago no se acreditaba en ningún objetivo, de modo que el optimizador
    veía el Acuerdo penalizado DOS VECES —pagaba en J4 y hundía J3— y lo trataba
    como dominado (r(J3, uso del Acuerdo) = -0.975 sobre el frente de iter02).
    Como el instrumento es VOLUNTARIO, la métrica que decide la adhesión del
    predio tiene que ser la misma que entra en la optimización.

    Lo que NO se acredita es el trabajo: el dinero compensa al propietario, no
    emplea a nadie. Esa pérdida la mide `j7_agricultural_labor`, que es
    proporcional a la producción física y por tanto ciego al pago.

    Unidad raw: CLP NPV. Para display, dividir por USD_CLP_RATE × 1e6.
    """
    # Solo Palto: aunque el manifest actual solo tiene Palto (12 series:
    # 6 zonas × Goteo/Microaspersion), el filtro es explícito para evitar contar
    # otros cultivos si se agregan en el futuro.
    annual_short_ton = _produccion_anual_short_ton(
        surf_denorm, target_names, decision_start_week,
        actions_history=actions_history,
        action_names_order=action_names_order)
    if annual_short_ton is None:
        return float("nan")
    n_years = len(annual_short_ton)
    annual_clp = annual_short_ton * KG_PER_SHORT_TON * precio_clp_per_kg

    # Pago recibido por el agua cedida al Acuerdo (ver docstring).
    if tarifa_acuerdo:
        vol = volumen_acuerdo_anual(surf_denorm, target_names, decision_start_week)
        annual_clp = annual_clp + vol[:n_years] * float(tarifa_acuerdo)

    # Descontar a NPV (t=0 = BASE_YEAR)
    r = DISCOUNT_RATE
    t = np.arange(n_years, dtype=float)
    npv = float(np.nansum(annual_clp / (1.0 + r) ** t))

    # EAC para display/log (no afecta optimización)
    crf = _annuity_factor(r, ANALYSIS_HORIZON_Y)
    eac = npv * crf
    logger.info("J3 — Valor agrícola NPV (r=%.0f%%): %.2f MUSD   (EAC = %.2f MUSD/año)",
                r * 100, npv / USD_CLP_RATE / 1e6, eac / USD_CLP_RATE / 1e6)
    return npv


# ─── J4: Costo de abastecimiento anualizado (NPV + EAC, minimizar) ──────
# ─── J7: Trabajo agrícola (diagnóstico, maximizar) ────────────────────────
def j7_agricultural_labor(surf_denorm: np.ndarray,
                          target_names: list[str],
                          decision_start_week: int = WARMUP_WEEKS,
                          jornadas_por_short_ton: float = JORNADAS_POR_SHORT_TON,
                          actions_history: np.ndarray | None = None,
                          action_names_order: list[str] | None = None,
                          ) -> float:
    """Trabajo agrícola: jornadas-hombre PROMEDIO ANUAL durante el horizonte.

    Definición de Poblete et al. (2025): "Labor required to produce the Annual
    Production. Calculated as the Crop Annual Production times an employment rate
    per crop". El factor del paper es 2.5 jornadas por tonelada MÉTRICA; acá se
    aplica `JORNADAS_POR_SHORT_TON` ≈ 2.268 porque el emulador entrega toneladas
    CORTAS (ver config_weap).

    POR QUÉ NO LLEVA EL PRECIO. El empleo es proporcional a la producción FÍSICA,
    no a su valor. Si el factor fuera por peso producido, sensibilizar
    PRECIO_PALTO_CLP_PER_KG haría aparecer empleo que no existe. Así, J3 se mueve
    con el precio y J7 no.

    POR QUÉ NO SE DESCUENTA. J3 y J4 son VAN al 10%. Descontar jornadas a esa
    tasa haría que un empleo perdido en 2055 valiera un 3% de uno perdido en
    2027, que no es defendible: una jornada no es un flujo de caja reinvertible.
    Se reporta el promedio anual, sin descontar, y la metodología declara la
    diferencia de criterio.

    ES DIAGNÓSTICO, no entra en la optimización (como J1 y J6). Su papel es
    separar el Acuerdo de la desaladora por PERFIL DISTRIBUTIVO y no por monto:
    el Acuerdo es barato en J4 y neutro o positivo en J3 —porque el pago se
    acredita—, y el que paga es J7. La desaladora es cara en J4 y no toca J7.

    OJO con la interpretación: mientras el precio del palto sea constante entre
    mundos y políticas, J7 es proporcional al término de producción de J3, o sea
    una RE-EXPRESIÓN en unidad política y no una medición independiente. Se
    separan de verdad al sensibilizar el precio, o si el factor de empleo llegara
    a diferenciarse entre las 6 zonas o entre goteo y microaspersión.

    Validación: Poblete et al. (2025) reportan 6.075 jornadas en 2009, pico de
    8.600 en 2018 y mediana de 7,19 mil en las proyecciones. Un valor fuera de
    `J7_VALIDACION_JORNADAS_ANUALES` indica error de unidades o de columnas.

    Unidad raw: jornadas-hombre por año (promedio del horizonte). MAXIMIZAR.
    """
    annual_short_ton = _produccion_anual_short_ton(
        surf_denorm, target_names, decision_start_week,
        actions_history=actions_history,
        action_names_order=action_names_order)
    if annual_short_ton is None:
        return float("nan")
    jornadas = annual_short_ton * float(jornadas_por_short_ton)
    media = float(np.nanmean(jornadas))
    lo, hi = J7_VALIDACION_JORNADAS_ANUALES
    if np.isfinite(media) and not (lo <= media <= hi):
        logger.warning(
            "J7 — %.0f jornadas/ano, FUERA del rango de validacion [%.0f, %.0f] "
            "de Poblete et al. (2025). Revisar unidades (ton corta vs metrica) "
            "o el filtro de columnas de produccion.", media, lo, hi)
    else:
        logger.info("J7 — Trabajo agricola: %.0f jornadas/ano (promedio del "
                    "horizonte)", media)
    return media


def _annuity_factor(rate: float, n: int) -> float:
    """CRF (capital recovery factor): NPV × CRF = EAC."""
    return rate / (1.0 - (1.0 + rate) ** -n)


def _discount_yearly(yearly_values: np.ndarray, rate: float) -> float:
    """NPV de una serie anual {CF_0, CF_1, ..., CF_{N-1}}."""
    t = np.arange(len(yearly_values), dtype=float)
    return float(np.nansum(yearly_values / (1.0 + rate) ** t))


def _detect_first_activation_year(action_series: np.ndarray) -> int | None:
    """
    Primer año (índice 0-based desde BASE_YEAR) donde el binario == 1.
    None si nunca se activa.
    """
    actives = np.where(action_series > 0.5)[0]
    return int(actives[0]) if len(actives) else None


def _weekly_to_yearly(weekly_series: np.ndarray, n_years: int) -> np.ndarray:
    """Suma semanal → suma anual. Shape: (n_years,)."""
    yearly = np.array([
        np.nansum(weekly_series[y * WEEKS_PER_YEAR : (y + 1) * WEEKS_PER_YEAR])
        for y in range(n_years)
    ])
    return yearly


def j4_supply_cost(
    surf_denorm: np.ndarray,
    target_names_surf: list[str],
    gw_denorm: np.ndarray,
    target_names_gw: list[str],
    decision_start_week: int = WARMUP_WEEKS,
    actions_history: np.ndarray | None = None,
    action_names_order: list[str] | None = None,
    return_breakdown: bool = False,
    actions_history_dec: np.ndarray | None = None,
    periodo_decision: int | None = None,
) -> float | dict:
    """
    Costo CLP acumulado de abastecer a las towns durante el horizonte de
    decisión. Suma sobre todos los transmission links que terminan en una
    town, clasificados por tipo de fuente.

    Tres tipos de fuente:

    1. **Pozos regulares** (`APR_Q*_Fict_<town>`):
       costo eléctrico de bombeo:
         cost = Σ_t flow_t × ρ × g × (depth_to_water_t + 10) / η / J_per_kWh × price
       donde `depth_to_water_t` es el promedio temporal de `WF_DepthToWater_m`
       sobre los pozos del town (variables MLP en gw_denorm).

    2. **Withdrawal Nodes** (de town_source_cost_mapping.csv):
       Aduccion (500), Camiones (8000), Desal (1500), PozoCostero (1200)
       — costo fijo por m³.

    3. **Acuerdo** (`DemAGRO_SHAC_Q*_fict`): 3500 CLP/m³ (fijo).

    Returns
    -------
    Total CLP acumulado durante el horizonte (decision_start_week..fin).
    """
    if surf_denorm is None or target_names_surf is None:
        return float("nan")

    lookup = _get_cost_lookup()

    # Cuántos años de decisión hay en el horizonte
    horizon_weeks = surf_denorm.shape[0] - decision_start_week
    n_years = horizon_weeks // WEEKS_PER_YEAR

    # ── Acumuladores POR AÑO Y POR FUENTE ──────────────────────────────
    # Cada source_type: array (n_years,) con CLP/año (sin descontar aún)
    yearly_opex_by_type = {
        "PozosRegulares": np.zeros(n_years),
        "Aduccion":       np.zeros(n_years),
        "Camiones":       np.zeros(n_years),
        "Desal":          np.zeros(n_years),
        "PozoCostero":    np.zeros(n_years),
        "Acuerdo":        np.zeros(n_years),
    }
    n_links = {k: 0 for k in yearly_opex_by_type}
    n_links["unknown"] = 0

    for j, name in enumerate(target_names_surf):
        if "Transmission Link from" not in name and "Transmission_Link_from" not in name:
            continue
        source = _parse_link_source(name)
        if source is None:
            continue

        flow_per_week = surf_denorm[decision_start_week:, j]  # m³/semana (per usuario)

        # ── Tipo 1: Pozos regulares (APR/APU)_Q*_Fict_<town> ───────────
        if (source.startswith("APR_") or source.startswith("APU_")) and "_Fict_" in source:
            depth_series = _depth_series_for_pozo_group(
                gw_denorm, target_names_gw, source_level2=source,
            )
            if depth_series is None:
                n_links["unknown"] += 1
                continue
            depth_decision = depth_series[decision_start_week:]
            cost_per_week = _pumping_cost_per_week(flow_per_week, depth_decision)
            yearly_cost = _weekly_to_yearly(cost_per_week, n_years)
            yearly_opex_by_type["PozosRegulares"] += yearly_cost
            n_links["PozosRegulares"] += 1

        # ── Tipo 2: Withdrawal Node N (CSV: Aduccion/Camiones/Desal/PozoCostero) ─
        elif source.startswith("Withdrawal Node") or source.startswith("Withdrawal_Node"):
            node = source.replace("Withdrawal_Node", "").replace("Withdrawal Node", "").strip("_ ").strip()
            if node in lookup:
                src_type, _town = lookup[node]
                # PRECIO desde UNIT_COST_BY_SOURCE (parámetro); el CSV solo da el tipo.
                unit_cost = UNIT_COST_BY_SOURCE[src_type]
                yearly_vol = _weekly_to_yearly(flow_per_week, n_years)  # m³/año
                yearly_cost = yearly_vol * unit_cost
                if src_type in yearly_opex_by_type:
                    yearly_opex_by_type[src_type] += yearly_cost
                    n_links[src_type] += 1
                else:
                    logger.warning("Tipo desconocido en CSV: %s", src_type)
                    n_links["unknown"] += 1
            else:
                n_links["unknown"] += 1

        # ── Tipo 3: Acuerdo (DemAGRO_SHAC_*_fict) ──────────────────────
        elif source.startswith("DemAGRO_SHAC"):
            # PRECIO del Acuerdo desde UNIT_COST_BY_SOURCE (parámetro tuneable).
            unit_cost = UNIT_COST_BY_SOURCE.get("Acuerdo", TARIFA_ACUERDO_CLP_PER_M3)
            yearly_vol = _weekly_to_yearly(flow_per_week, n_years)
            yearly_cost = yearly_vol * unit_cost
            yearly_opex_by_type["Acuerdo"] += yearly_cost
            n_links["Acuerdo"] += 1

        else:
            n_links["unknown"] += 1

    # ── Descontar OPEX a NPV (año base = BASE_YEAR, decisión = t=0) ────
    r = DISCOUNT_RATE
    npv_opex_by_type = {
        k: _discount_yearly(v, r) for k, v in yearly_opex_by_type.items()
    }
    npv_opex_total = float(sum(npv_opex_by_type.values()))

    # ── CAPEX: detectar año de activación de cada acción ───────────────
    npv_capex_by_action = {}
    capex_events = []
    if actions_history is not None and action_names_order is not None:
        for i, name in enumerate(action_names_order):
            if name not in ACTION_INFRA_PARAMS:
                continue
            params = ACTION_INFRA_PARAMS[name]
            capex_clp = params["capex_clp"]
            if capex_clp <= 0:
                continue
            if DPS_CAP_CONTINUA and name == LEVER_DESAL_CONTINUA:
                # CAPEX POR INCREMENTOS. Con tamanio libre ya no sirve cobrar un
                # monto fijo en la primera activacion: lo que se construye es
                # capacidad, y se puede construir en varias etapas. Se cobra
                #
                #   sum_t [ C(inst_t) - C(inst_{t-1}) ] / (1+r)^max(0, t-lead)
                #
                # con inst = cummax de la capacidad instalada. Asi una politica
                # que parte en 100 L/s y amplia a 200 paga el salto al anio en que
                # amplia, y no dos plantas completas.
                #
                # MAS el costo fijo de cada campania, que la formula anterior
                # anulaba: con C(q) = F + v*q, la diferencia entre dos escalones es
                # v*dq y el termino F se paga una sola vez. Eso equivale a suponer
                # que ampliar es comprar membranas, sin movilizacion, ingenieria,
                # permisos ni puesta en marcha. Se cobra entonces
                # FRAC_FIJO_AMPLIACION * F en cada escalon POSTERIOR al primero,
                # que ya paga F completo. Sin esto escalonar sale gratis y diferir
                # siempre domina, porque el descuento premia la espera y nada la
                # castiga.
                qn = QDE.get(name)
                j = action_names_order.index(qn) if qn in action_names_order \
                    else None
                if j is None:
                    logger.warning("CAPEX continuo: falta la columna %s en "
                                   "action_names_order; se cobra el fijo.", qn)
                else:
                    # RESOLUCION DE DECISION, no anual. `_historia_anual` se queda
                    # con el maximo de cada anio, de modo que dos ampliaciones en
                    # semestres distintos del mismo anio calendario se fusionaban
                    # en una y la SEGUNDA no pagaba su fijo de campania. Con la
                    # historia por decision cada escalon se cobra aparte, y el
                    # indice se pasa a anios para descontar.
                    if actions_history_dec is not None and periodo_decision:
                        src = np.asarray(actions_history_dec[:, j], float)
                        a_anio = periodo_decision / WEEKS_PER_YEAR
                    else:
                        src = np.asarray(actions_history[:, j], float)
                        a_anio = 1.0
                    inst = np.maximum.accumulate(np.nan_to_num(src))
                    lead = params["construction_lead_years"]
                    npv_inc, prev_c = 0.0, 0.0
                    for i_t, q_t in enumerate(inst):
                        t = i_t * a_anio
                        c_t = capex_desal(float(q_t))
                        if c_t - prev_c > 1.0:          # un incremento real
                            t_pago = max(0, t - lead)
                            bruto = c_t - prev_c
                            if prev_c > 0.0:            # no es el primer escalon
                                bruto += CAPEX_FIJO_AMPLIACION
                            npv_inc += bruto / (1.0 + r) ** t_pago
                            capex_events.append({
                                "action": name,
                                "activation_year_idx": t,
                                "activation_year_calendar": BASE_YEAR + t,
                                "capex_year_idx": t_pago,
                                "capex_year_calendar": BASE_YEAR + t_pago,
                                "capex_clp_raw": bruto,
                                "capex_clp_npv": bruto / (1.0 + r) ** t_pago,
                                "q_instalado_m3s": float(q_t),
                                "ampliacion": prev_c > 0.0,
                            })
                            prev_c = c_t
                    if npv_inc > 0.0:
                        npv_capex_by_action[name] = npv_inc
                    continue
            # actions_history[year, i] — buscar primera activación
            activation_year = _detect_first_activation_year(actions_history[:, i])
            if activation_year is None:
                continue
            # CAPEX se paga `construction_lead_years` antes de la activación
            lead = params["construction_lead_years"]
            t_capex = max(0, activation_year - lead)
            disc_capex = capex_clp / (1.0 + r) ** t_capex
            npv_capex_by_action[name] = disc_capex
            capex_events.append({
                "action": name,
                "activation_year_idx": activation_year,
                "activation_year_calendar": BASE_YEAR + activation_year,
                "capex_year_idx": t_capex,
                "capex_year_calendar": BASE_YEAR + t_capex,
                "capex_clp_raw": capex_clp,
                "capex_clp_npv": disc_capex,
            })

    npv_capex_total = float(sum(npv_capex_by_action.values()))
    npv_total = npv_opex_total + npv_capex_total

    # ── EAC (Equivalent Annual Cost) ───────────────────────────────────
    crf = _annuity_factor(r, ANALYSIS_HORIZON_Y)
    eac_total = npv_total * crf

    # ── Reporte ────────────────────────────────────────────────────────
    logger.info("J4 — Costo anualizado (descuento r=%.0f%%, base year=%d, N=%d años):",
                r * 100, BASE_YEAR, ANALYSIS_HORIZON_Y)
    # El reporte va en millones de USD. El cálculo y la optimización siguen en
    # CLP: esto es solo presentación (USD_CLP_RATE, config_weap).
    musd = lambda x: x / USD_CLP_RATE / 1e6      # noqa: E731
    logger.info("")
    logger.info("    OPEX desglose por fuente (NPV, millones de USD a %.0f CLP/USD):",
                USD_CLP_RATE)
    logger.info("    %-16s  %-14s  %-9s  %s",
                "Fuente", "NPV MUSD", "% OPEX", "n_links")
    logger.info("    %s", "-" * 60)
    npv_opex_for_pct = npv_opex_total if npv_opex_total > 0 else 1.0
    for k, v in sorted(npv_opex_by_type.items(), key=lambda kv: -kv[1]):
        pct = 100.0 * v / npv_opex_for_pct
        logger.info("    %-16s  %12.2f     %5.1f%%     %d",
                    k, musd(v), pct, n_links[k])
    logger.info("    %s", "-" * 60)
    logger.info("    %-16s  %12.2f MUSD", "NPV OPEX", musd(npv_opex_total))
    logger.info("")
    if capex_events:
        logger.info("    CAPEX events (cada acción activada):")
        for e in capex_events:
            logger.info("      %s  →  activa en %d, CAPEX pagado en %d "
                        "(raw=%.1f MUSD, NPV=%.1f MUSD)",
                        e["action"], e["activation_year_calendar"],
                        e["capex_year_calendar"],
                        musd(e["capex_clp_raw"]), musd(e["capex_clp_npv"]))
        logger.info("    %-16s  %12.2f MUSD", "NPV CAPEX", musd(npv_capex_total))
    else:
        logger.info("    CAPEX events: 0 (ninguna acción nueva activada o todas con CAPEX=0)")
    logger.info("")
    logger.info("    %-16s  %12.2f MUSD", "NPV TOTAL", musd(npv_total))
    logger.info("    %-16s  %12.2f MUSD/año", "EAC", musd(eac_total))

    if n_links["unknown"]:
        logger.info("    unknown links no clasificados = %d", n_links["unknown"])

    if return_breakdown:
        return {
            "npv_total":            npv_total,
            "npv_opex":             npv_opex_total,
            "npv_capex":            npv_capex_total,
            "eac_total":            eac_total,
            "eac_musd_per_year":    eac_total / USD_CLP_RATE / 1e6,
            "npv_opex_by_type":     npv_opex_by_type,
            "npv_capex_by_action":  npv_capex_by_action,
            "capex_events":         capex_events,
            "n_links":              n_links,
        }
    # Default: NSGA-II minimiza el NPV total
    return float(npv_total)


# ─── J5: Semanas en falla (minimizar) ────────────────────────────────────
def j5_weeks_in_failure(surf_denorm: np.ndarray,
                        target_names: list[str],
                        decision_start_week: int = WARMUP_WEEKS,
                        threshold_frac: float = J5_FAILURE_THRESHOLD_FRAC,
                        abs_threshold_m3_week: float | None = None) -> float:
    """
    Cuenta semanas con falla de AP usando dos criterios alternativos:

      1. Si la demanda AP está disponible como TARGET, usa ratio Unmet/Demand.
      2. Si no (la demanda es INPUT en este modelo), usa umbral absoluto en m³/semana:
         "semana en falla = sum_unmet_AP_m3 > abs_threshold_m3_week".

    Las columnas AP_UnmetDemand están en m³/s. Antes de comparar con el
    threshold (m³/semana) convertimos:  m³/s × 604800 = m³/semana.

    Default abs_threshold_m3_week = 100 m³/semana.
    """
    unmet_cols = _safe_indices(target_names,
                                ["AP_UnmetDemand", "Demanda No Atendida AP",
                                 "Unmet demand"])
    if not unmet_cols:
        return float("nan")

    # m³/s → m³/semana (clip a 0 para evitar negativos del MLP inverso log)
    unmet_m3 = surf_denorm[decision_start_week:, unmet_cols] * SECONDS_PER_WEEK
    unmet_m3 = np.maximum(unmet_m3, 0.0)
    unmet_per_t = unmet_m3.sum(axis=1)

    dem_cols = _safe_indices(target_names,
                              ["AP_WaterDemand", "Demanda de Agua - Agua Potable"])
    if dem_cols:
        # Modo ratio (demand también en m³/s → convertir)
        dem_m3 = surf_denorm[decision_start_week:, dem_cols] * SECONDS_PER_WEEK
        dem_per_t = dem_m3.sum(axis=1)
        safe_dem = np.where(dem_per_t > 1e-9, dem_per_t, np.nan)
        ratio = unmet_per_t / safe_dem
        return float(np.nansum(ratio > threshold_frac))

    # Modo umbral absoluto (m³/semana)
    threshold = abs_threshold_m3_week if abs_threshold_m3_week is not None else 100.0
    return float(np.nansum(unmet_per_t > threshold))


# ─── J51 / J52: reemplazo de J5 ──────────────────────────────────────────
# J5 contaba semanas en que la SUMA del deficit de los 8 pueblos superaba
# 100 m3/semana = 0.27% de la demanda. Bastaba que un pueblo fallara un poco
# para marcar la semana, y el conteo se saturaba (93-96% del horizonte), asi
# que no distinguia politicas. Se separa en dos metricas complementarias:
#
#   J51 = promedio ENTRE PUEBLOS de las semanas en que ESE pueblo falla
#         -> cronicidad, y no la domina el pueblo peor servido
#   J52 = peor año: max sobre años del deficit anual / demanda anual
#         -> severidad del extremo, que es por lo que decide una sanitaria
#
# Ambas necesitan la demanda, que en este modelo es INPUT, no target: hay que
# pasarla desde X ya desnormalizada (m3/s, igual que unmet).

def _ap_unmet_and_demand(surf_denorm, target_names, ap_demand_m3s, town_order,
                         decision_start_week):
    """(unmet, demanda) alineados por pueblo, en m3/semana. None si falta info."""
    if ap_demand_m3s is None or not town_order:
        return None, None
    idx = []
    for t in town_order:
        nm = "AP_UnmetDemand__" + t
        if nm not in target_names:
            return None, None
        idx.append(target_names.index(nm))
    u = np.maximum(surf_denorm[decision_start_week:, idx], 0.0) * SECONDS_PER_WEEK
    d = np.maximum(np.asarray(ap_demand_m3s)[decision_start_week:], 0.0) * SECONDS_PER_WEEK
    n = min(u.shape[0], d.shape[0])
    return u[:n], d[:n]


def j51_mean_town_failure_weeks(surf_denorm, target_names, ap_demand_m3s=None,
                                town_order=None, decision_start_week=WARMUP_WEEKS,
                                threshold_frac=J51_THRESHOLD_FRAC) -> float:
    """Promedio entre pueblos del numero de semanas en falla de cada pueblo."""
    u, d = _ap_unmet_and_demand(surf_denorm, target_names, ap_demand_m3s,
                                town_order, decision_start_week)
    if u is None:
        return float("nan")
    safe = np.where(d > 1e-9, d, np.nan)
    fail = (u / safe) > threshold_frac          # (T, n_pueblos)
    return float(np.nanmean(np.nansum(fail, axis=0)))


def j52_worst_year_unmet_frac(surf_denorm, target_names, ap_demand_m3s=None,
                              town_order=None, decision_start_week=WARMUP_WEEKS) -> float:
    """Peor año: max sobre años de (deficit anual de la cuenca / demanda anual)."""
    u, d = _ap_unmet_and_demand(surf_denorm, target_names, ap_demand_m3s,
                                town_order, decision_start_week)
    if u is None:
        return float("nan")
    ut, dt = np.nansum(u, axis=1), np.nansum(d, axis=1)
    n_y = len(ut) // WEEKS_PER_YEAR
    if n_y < 1:
        return float("nan")
    fr = []
    for y in range(n_y):
        a, b = y * WEEKS_PER_YEAR, (y + 1) * WEEKS_PER_YEAR
        dd = float(np.nansum(dt[a:b]))
        if dd > 1e-9:
            fr.append(float(np.nansum(ut[a:b])) / dd)
    return float(np.max(fr)) if fr else float("nan")


# ─── J6: salinidad promedio de los pozos costeros AP (acuífero Q09) ──────
# WF_SalinityFactor está en los targets GW del MLP. Los pozos costeros son los
# del acuífero Q09 expuestos a intrusión salina: Pichidangui (APU_Q09, 4),
# ElEsfuerzo (APR_Q09, 3) y Pozo_Costero_DOH (1) = 8 pozos. Se minimiza.
_RE_COASTAL = r"(APU_Q09|APR_Q09|Pozo_Costero)"
_RE_COASTAL_SAL = re.compile(r"WF_SalinityFactor__" + _RE_COASTAL)
_RE_COASTAL_ZV  = re.compile(r"WF_Zvalue__" + _RE_COASTAL)

Z_TRANS_M = 3.0        # semi-ancho de la zona de transición dulce/salada (SWI2)
_ZBOT_CACHE: dict[str, float] | None = None


def _load_zbot() -> dict[str, float]:
    """{WellName: z_bot} desde data_weap/reference/well_zbot.csv
    (z_bot = TOP - profundidad; generado por weap_dps/build_well_zbot.py)."""
    global _ZBOT_CACHE
    if _ZBOT_CACHE is None:
        p = REFERENCE_DIR / "well_zbot.csv"
        if p.exists():
            df = pd.read_csv(p)
            _ZBOT_CACHE = dict(zip(df["WellName"].astype(str), df["z_bot"].astype(float)))
        else:
            logger.warning("No existe %s — J6 no podrá derivarse de Z_value. "
                           "Corre: python weap_dps/build_well_zbot.py", p)
            _ZBOT_CACHE = {}
    return _ZBOT_CACHE


def salinity_from_zvalue(zeta: np.ndarray, z_bot: float,
                         z_trans: float = Z_TRANS_M) -> np.ndarray:
    """SalinityFactor ∈ [0,1] a partir del Z_value (cota de la interfaz) y del
    fondo del pozo. Réplica exacta de la fórmula WEAP/well_factors:
        0                                  si z_bot > Z + Z_trans  (pozo sobre la interfaz)
        1                                  si z_bot < Z - Z_trans  (pozo bajo la interfaz)
        (Z + Z_trans - z_bot)/(2·Z_trans)  en la transición
    Validado contra los datos: error abs medio ~4e-5."""
    z = np.asarray(zeta, dtype=float)
    sf = np.where(z_bot > z + z_trans, 0.0,
                  np.where(z_bot < z - z_trans, 1.0,
                           (z + z_trans - z_bot) / (2.0 * z_trans)))
    return np.clip(sf, 0.0, 1.0)


def j6_coastal_salinity(gw_denorm: np.ndarray,
                        target_names_gw: list[str],
                        decision_start_week: int = WARMUP_WEEKS) -> float:
    """Salinidad promedio de los pozos costeros AP del acuífero Q09
    (APR_Q09 + APU_Q09 + Pozo_Costero_DOH), sobre el horizonte de decisión.
    Se MINIMIZA (menos salinidad = mejor).

    Dos vías, en orden:
      1) WF_SalinityFactor directo, si el modelo lo predice (layout antiguo).
      2) Derivado de WF_Zvalue + z_bot del pozo. Es la vía vigente: la salinidad
         se sacó del entrenamiento por ser función determinista del Z_value.
    """
    cols = [i for i, n in enumerate(target_names_gw) if _RE_COASTAL_SAL.search(n)]
    if cols:
        return float(np.nanmean(gw_denorm[decision_start_week:, cols]))

    # ── vía Z_value ──
    zbot = _load_zbot()
    vals = []
    for i, n in enumerate(target_names_gw):
        if not _RE_COASTAL_ZV.search(n):
            continue
        well = n.split("__", 1)[1] if "__" in n else n
        zb = zbot.get(well)
        if zb is None:
            continue
        vals.append(salinity_from_zvalue(gw_denorm[decision_start_week:, i], zb))
    if not vals:
        return float("nan")
    return float(np.nanmean(np.stack(vals, axis=1)))


# ─── Wrapper: calcula los 7 (J5 se partió en J51 y J52) ──────────────────
def compute_objectives(gw_denorm: np.ndarray,
                       surf_denorm: np.ndarray,
                       target_names_gw: list[str],
                       target_names_surf: list[str],
                       actions_history: np.ndarray,
                       action_names_order: list[str],
                       decision_start_week: int = WARMUP_WEEKS,
                       ap_demand_m3s: np.ndarray | None = None,
                       ap_town_order: list[str] | None = None,
                       actions_history_dec: np.ndarray | None = None,
                       periodo_decision: int | None = None) -> dict[str, float]:
    return {
        "J1_gw_storage":    j1_gw_storage(gw_denorm, target_names_gw, decision_start_week=decision_start_week),
        "J2_unmet_ap":      j2_unmet_ap(surf_denorm, target_names_surf, decision_start_week=decision_start_week),
        "J3_agri_value":    j3_agricultural_value(surf_denorm, target_names_surf, decision_start_week=decision_start_week,
                                                  actions_history=actions_history,
                                                  action_names_order=action_names_order),
        "J4_supply_cost":   j4_supply_cost(surf_denorm=surf_denorm,
                                            target_names_surf=target_names_surf,
                                            gw_denorm=gw_denorm,
                                            target_names_gw=target_names_gw,
                                            decision_start_week=decision_start_week,
                                            actions_history=actions_history,
                                            action_names_order=action_names_order,
                                            actions_history_dec=actions_history_dec,
                                            periodo_decision=periodo_decision),
        "J51_mean_town_fail": j51_mean_town_failure_weeks(
            surf_denorm, target_names_surf, ap_demand_m3s=ap_demand_m3s,
            town_order=ap_town_order, decision_start_week=decision_start_week),
        "J52_worst_year_frac": j52_worst_year_unmet_frac(
            surf_denorm, target_names_surf, ap_demand_m3s=ap_demand_m3s,
            town_order=ap_town_order, decision_start_week=decision_start_week),
        "J6_coastal_salinity": j6_coastal_salinity(gw_denorm, target_names_gw, decision_start_week=decision_start_week),
        # J7 va AL FINAL a propósito: `compute_objectives` se consume como
        # `list(objs.values())` y hay código que indexa 0..6 por posición
        # (la matriz M de main_robust_weap, los .dat de frentes viejos). Agregar
        # al final mantiene esos índices válidos.
        "J7_agri_labor":    j7_agricultural_labor(surf_denorm, target_names_surf, decision_start_week=decision_start_week,
                                                  actions_history=actions_history,
                                                  action_names_order=action_names_order),
    }
