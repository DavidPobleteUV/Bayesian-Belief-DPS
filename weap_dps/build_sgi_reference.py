# -*- coding: utf-8 -*-
"""
build_sgi_reference.py — referencia del SGI sobre el registro histórico 1989-2020.

PROBLEMA QUE ARREGLA. El estado de la política observaba `sgi_1..3` como el
z-score del nivel contra la distribución de ENTRENAMIENTO —las 949 corridas, que
incluyen las sequías impuestas— mientras el SPI se estandarizaba contra el
registro OBSERVADO. Un SGI de −0.60 y un SPI de −1.02 no eran percentiles de la
misma cosa, de modo que:

  · la política comparaba dos entradas en escalas distintas creyéndolas iguales;
  · ningún umbral de SGI era verificable contra datos observados, porque la
    referencia era una climatología sintética que un operador no puede calcular;
  · para un instrumento NACIONAL el defecto es fatal: la comparabilidad entre
    zonas exige que cada zona se estandarice contra su propio registro medido.

QUÉ SE HACE. El SGI pasa a ser una transformación de probabilidad contra el
registro observado, igual que el SPI. El SPI usa una gamma ajustada a las
acumulaciones; para un NIVEL no hay familia paramétrica natural, así que se usa
la **transformación de puntaje normal** —el estándar de la literatura de SGI
(Bloomfield y Marchant, 2013)—: percentil empírico del registro, llevado al
cuantil normal equivalente.

    SGI = −Φ⁻¹( F_registro(profundidad) )

El signo negativo convierte profundidad en nivel: la variable del modelo es
PROFUNDIDAD al agua, donde mayor es peor, y el SGI se define sobre el nivel,
donde mayor es mejor. Como Φ⁻¹(1−p) = −Φ⁻¹(p), negar el puntaje de la
profundidad es exactamente estandarizar el nivel.

EL ESTADÍSTICO TIENE QUE SER EL MISMO A LOS DOS LADOS. El estado promedia la
profundidad de las últimas `LOOKBACK` semanas, de modo que la referencia se
ajusta a la **media móvil de 52 semanas** del registro y no a la profundidad
semanal. Es el mismo cuidado que el SPI, cuya gamma se ajusta a la serie de
acumulaciones y no a la precipitación semanal.

CEROS DE RELLENO. Los extremos del registro traen ceros —52 semanas al inicio y
52 al final— y en Los Cóndores el 85 % de la serie es exactamente cero. Incluirlos
hunde la distribución de referencia y el percentil quedaría calculado sobre
relleno. Se excluyen y se informa cuántos eran.

Salida: data_weap/reference/sgi_quantiles.json — pequeño y estático, va al repo.

Uso:
    python weap_dps/build_sgi_reference.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import zarr
import argparse

from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.build_spi_reference import HIST          # noqa: E402
from weap_dps.config_weap import POZOS_OBSERVACION     # noqa: E402

OUT = (Path(__file__).resolve().parents[1] / "data_weap" / "reference"
       / "sgi_quantiles.json")
LOOKBACK = 52        # debe coincidir con el `lookback` de _extract_state
N_KNOTS = 201        # nodos de la CDF empírica que se guardan


def media_movil(v: np.ndarray, n: int) -> np.ndarray:
    """Media de las n semanas que terminan en cada posición; NaN antes de la n-1."""
    c = np.cumsum(np.insert(np.asarray(v, float), 0, 0.0))
    out = np.full(len(v), np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / float(n)
    return out


COBERTURA_MIN = 0.5      # fracción de semanas válidas que exige cada ventana


def media_ventana(prof: np.ndarray, w: int = LOOKBACK,
                  cobertura: float = COBERTURA_MIN) -> np.ndarray:
    """Media de las semanas VÁLIDAS en cada ventana de `w`, o NaN.

    Propagar el NaN de cualquier semana de relleno deja cero ventanas útiles en
    los pozos con relleno disperso —en Los Cóndores el 85 % del registro es
    exactamente cero—, así que se promedia sobre las válidas y se exige que la
    ventana tenga al menos `cobertura` de ellas. Sin ese piso, una ventana con
    una sola semana medida valdría lo mismo que una completa.
    """
    prof = np.asarray(prof, float)
    val = np.isfinite(prof) & (prof != 0.0)
    v = np.where(val, prof, 0.0)
    cs = np.cumsum(np.insert(v, 0, 0.0))
    cn = np.cumsum(np.insert(val.astype(float), 0, 0.0))
    suma = np.full(len(prof), np.nan)
    cuenta = np.zeros(len(prof))
    suma[w - 1:] = cs[w:] - cs[:-w]
    cuenta[w - 1:] = cn[w:] - cn[:-w]
    ok = cuenta >= cobertura * w
    out = np.full(len(prof), np.nan)
    out[ok] = suma[ok] / cuenta[ok]
    return out


def ajustar_sgi(prof: np.ndarray, w: int = LOOKBACK) -> dict:
    """Referencia del SGI a partir de una serie de PROFUNDIDAD semanal.

    Devuelve los nodos de la CDF empírica de la media de ventana de `w` semanas.
    Es la función que la referencia móvil replica: cualquier diferencia de método
    entre la fija y la móvil se confundiría con el efecto que el experimento
    quiere medir.
    """
    prof = np.asarray(prof, float)
    val = np.isfinite(prof) & (prof != 0.0)
    m = media_ventana(prof, w)
    m = m[np.isfinite(m)]
    if len(m) < 5 * 52:
        raise ValueError(
            f"solo {len(m)} ventanas con cobertura >= {COBERTURA_MIN:.0%} "
            f"({100 * (1 - val.mean()):.1f} % del registro es relleno). "
            "Este pozo NO tiene registro observado suficiente para estandarizar.")
    q = np.linspace(0.0, 1.0, N_KNOTS)
    return {"semanas": int(w), "n": int(len(m)),
            "prob": [float(x) for x in q],
            "prof": [float(x) for x in np.quantile(m, q)],
            "media": float(m.mean()), "sd": float(m.std()),
            "frac_relleno": float(1.0 - val.mean())}


def nivel_historico() -> tuple[int, np.ndarray]:
    """Profundidad semanal observada de los pozos de monitoreo, y su año inicial.

    Devuelve (anio0, P) con P de forma (semanas, n_pozos). Es el análogo de
    `decreto_sequia.precip_historica` para el acuífero.
    """
    Z = zarr.open_group(str(HIST), mode="r")
    tn = list(Z.attrs["target_names"])
    faltan = [p for p in POZOS_OBSERVACION if p not in tn]
    if faltan:
        raise SystemExit(
            "El registro histórico no trae estos pozos de observación:\n  "
            + "\n  ".join(faltan)
            + "\nSin ellos el SGI no se puede estandarizar contra datos "
              "observados. Revisa POZOS_OBSERVACION contra Z.attrs['target_names'].")
    Y = np.asarray(Z["Y"][0])
    cols = [tn.index(p) for p in POZOS_OBSERVACION]
    anio0 = int(str(Z.attrs.get("weekly_index_start", "1989-04-02"))[:4])
    return anio0, np.nan_to_num(Y[:, cols])


def main() -> int:
    # `--ventana` existe para poder comparar el SGI contra OTROS indicadores a
    # igual ventana de acumulación. El SGI de 52 semanas no es comparable con un
    # SPI48 ni con un bsat de 208: la diferencia mezclaría la TRANSFORMACIÓN
    # (puntaje normal contra el registro) con la VENTANA, que son dos cosas
    # distintas. Por omisión sigue en 52, que es el `lookback` de
    # `_extract_state` y lo que leen las políticas ya entrenadas.
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ventana", type=int, default=LOOKBACK,
                    help=f"semanas de la media móvil (por omisión {LOOKBACK})")
    ap.add_argument("--out", type=Path, default=OUT,
                    help="json de salida (por omisión sgi_quantiles.json)")
    a = ap.parse_args()
    w, out = int(a.ventana), Path(a.out)
    if w != LOOKBACK and out == OUT:
        raise SystemExit(
            f"--ventana {w} con la salida por omisión sobrescribiría "
            f"{OUT.name}, que es la referencia de 52 semanas que leen las "
            "políticas entrenadas. Da un --out distinto.")
    if not HIST.exists():
        raise SystemExit(f"No existe el registro histórico: {HIST}")
    anio0, P = nivel_historico()
    n_anios = P.shape[0] / 52.0
    print(f"registro: {P.shape[0]} semanas ({n_anios:.1f} años-agua) desde {anio0}, "
          f"{P.shape[1]} pozos de monitoreo")

    ref = {"fuente": str(HIST), "anio_inicio": anio0,
           "n_semanas": int(P.shape[0]), "lookback": w,
           "transformacion": "puntaje normal sobre la media movil de la profundidad",
           "pozos": {}}
    sin_registro = []
    for k, pozo in enumerate(POZOS_OBSERVACION):
        corto = pozo.split("__")[-1]
        try:
            par = ajustar_sgi(P[:, k], w)
        except ValueError as e:
            sin_registro.append((f"sgi_{k + 1}", corto, str(e)))
            print(f"  sgi_{k + 1}  {corto:22s} SIN REGISTRO USABLE — {e}")
            continue
        ref["pozos"][f"sgi_{k + 1}"] = {"columna": pozo, **par}
        # Verificacion: el SGI del propio registro debe dar media ~0 y sd ~1.
        m = media_ventana(P[:, k], w)
        m = m[np.isfinite(m)]
        s = -stats.norm.ppf(np.clip(
            np.interp(m, par["prof"], par["prob"]), 1e-6, 1 - 1e-6))
        print(f"  sgi_{k + 1}  {corto:22s} "
              f"n={par['n']:5d}  relleno={100*par['frac_relleno']:4.1f} %  "
              f"prof media={par['media']:6.2f} m  sd={par['sd']:5.2f}  "
              f"| SGI del registro: media={s.mean():+.3f} sd={s.std():.3f}")

    if sin_registro:
        ref["sin_registro"] = [{"clave": a, "pozo": b, "motivo": c}
                               for a, b, c in sin_registro]
        print("\nADVERTENCIA: " + ", ".join(a for a, _, _ in sin_registro) +
              " no tienen registro observado suficiente. Un SGI de esos pozos no "
              "es verificable contra datos medidos y NO sirve para un instrumento "
              "que deba compararse entre zonas.")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ref, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nguardado: {out}  (ventana {w} semanas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
