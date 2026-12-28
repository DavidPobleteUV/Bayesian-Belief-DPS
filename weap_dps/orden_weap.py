# -*- coding: utf-8 -*-
"""
orden_weap.py — el orden de despacho y las capacidades, leidos del modelo WEAP.

La cascada de `waterfall_alloc` deriva su orden de las tarifas
(`merit_order`) y fija las capacidades a mano en `CAP_LPS`. WEAP no usa tarifas:
usa `Supply Preference` por transmission link —menor numero, mayor prioridad— y
`Maximum Flow Volume` como tope. Este modulo lee lo uno y lo otro del volcado
que produce `WEAP_2_ZARR/src/tools/list_supply_preferences.py`, de modo que el
despacho del emulador sea el del modelo de referencia y no una reconstruccion.

Sobre el frente de iter02 la comparacion dio esto (ver `diag_reparto.py`):

    el orden por preferencia COINCIDE con el orden de merito en los ocho pueblos,
    PozoPropio < (Aduccion | PozoCostero) < Acuerdo < Desal < Camiones,

de modo que leerlo de WEAP no cambia la secuencia. Lo que si cambia son dos
cosas que la cascada tenia mal:

  1. Las capacidades. `CAP_LPS` pone Aduccion en 2 L/s y PozoCostero en 120 L/s;
     en WEAP ninguno de los dos tiene tope y el unico acotado de verdad es la
     aduccion de Guanguali, con 0.0001 m3/s —esta CERRADA, y la cascada le daba
     2 L/s de la fuente mas barata—. El acuerdo si calza: 0.025 m3/s = 25 L/s.

  2. Los empates. Pichidangui tiene el acuerdo en preferencia 1, empatado con su
     pozo propio, y WEAP reparte a prorrata entre fuentes empatadas en vez de en
     secuencia. Con el pozo anclado a la prediccion nativa el efecto sobre la
     secuencia es nulo —el acuerdo recibe el faltante igual—, pero el empate se
     registra de todos modos porque deja de serlo si el ancla cambia.

INTERPRETACION DE `Maximum Flow Volume`. Una expresion vacia o `0` se toma como
SIN TOPE, no como caudal nulo. La evidencia es que los enlaces de camiones estan
todos en `0` y WEAP entrega 1.02 Mm3 por ellos en el horizonte de decision. Un
valor positivo por debajo de 1e-3 m3/s se toma como enlace cerrado: es el
centinela con que las acciones apagadas se desactivan (1e-9).
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

SEC = 604800.0          # s por semana
SIN_TOPE = 1e9          # m3/s, tope nominal de una fuente sin restriccion
CERRADO_M3S = 1e-3      # por debajo de esto el enlace esta cerrado de hecho

# `If(<condicion>, <valor si on>, <valor si off>)`: interesa el valor si on, que
# es el tope cuando la accion esta encendida. El gating temporal ya lo resuelve
# `WaterfallAllocator._gates` desde las columnas q_* del estado, de modo que aqui
# solo hace falta la magnitud.
RX_IF = re.compile(r",\s*([0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?)\s*,\s*"
                   r"[0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?\s*\)\s*$")


def _cap_m3s(expr: object) -> float:
    """`Maximum Flow Volume` -> tope en m3/s, o SIN_TOPE si no hay restriccion."""
    s = str(expr).strip()
    if s == "" or s.lower() in ("nan", "none"):
        return SIN_TOPE
    try:
        v = float(s)
        # Vease la nota de interpretacion en el docstring del modulo.
        return SIN_TOPE if v == 0.0 else v
    except ValueError:
        pass
    m = RX_IF.search(s)
    if m:
        return float(m.group(1))
    logger.warning("Tope no interpretable, se asume sin restriccion: %s", s[:80])
    return SIN_TOPE


def _pueblo(nodo_demanda: str) -> str | None:
    """`APR_Q09_Dem_Quilimari` -> `Quilimari`, la clave que usa el registro."""
    m = re.search(r"_Dem_(\w+)", str(nodo_demanda))
    return m.group(1) if m else None


def cargar(csv_path: Path) -> dict:
    """Lee el volcado de preferencias y devuelve, por pueblo:

        {"tramos": [(pref, [tipo, ...]), ...],   ordenado por preferencia
         "topes":  {tipo: m3/s}}

    Solo entran los nodos de demanda reales (`_Dem_`); los nodos `Fict`
    intermedios son parte del ruteo interno y no son puntos de consumo.
    """
    df = pd.read_csv(csv_path)
    faltan = {"pueblo", "tipo", "pref_num", "cap_max"} - set(df.columns)
    if faltan:
        raise ValueError(f"{csv_path.name} sin columnas {sorted(faltan)}: "
                         f"regeneralo con list_supply_preferences.py")

    out: dict[str, dict] = {}
    for _, r in df.iterrows():
        town = _pueblo(r["pueblo"])
        if town is None or "_Dem_" not in str(r["pueblo"]):
            continue
        if pd.isna(r["pref_num"]):
            # Preferencia no constante (una expresion del tiempo). No es
            # ordenable sin evaluarla, y hoy no ocurre en el modelo.
            logger.warning("%s: preferencia no constante en %s, se omite",
                           town, r["tipo"])
            continue
        tipo, pref = str(r["tipo"]).strip(), float(r["pref_num"])
        d = out.setdefault(town, {"_por_pref": {}, "topes": {}})
        d["_por_pref"].setdefault(pref, []).append(tipo)
        d["topes"][tipo] = _cap_m3s(r["cap_max"])

    for town, d in out.items():
        d["tramos"] = [(p, d["_por_pref"][p]) for p in sorted(d["_por_pref"])]
        del d["_por_pref"]
        empates = [(p, ts) for p, ts in d["tramos"] if len(ts) > 1]
        for p, ts in empates:
            logger.info("%s: empate en preferencia %g entre %s -> prorrata",
                        town, p, ", ".join(ts))
        cerrados = [t for t, c in d["topes"].items() if 0.0 < c < CERRADO_M3S]
        for t in cerrados:
            logger.info("%s: %s cerrado de hecho (tope %.2e m3/s)",
                        town, t, d["topes"][t])
    logger.info("Orden de despacho leido de WEAP: %d pueblos", len(out))
    return out
