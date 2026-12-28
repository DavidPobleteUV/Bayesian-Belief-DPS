# -*- coding: utf-8 -*-
"""
sendas_tipo.py — agrupa el frente en sendas tipo y saca la regla de cada una.

307 politicas no se llevan a una mesa de decision. Pero el diagrama de carteras
mostro que unas pocas combinaciones de acciones cubren casi todo el frente, y
`regla_una_politica.py` mostro que una politica individual se resume con una
regla legible. Este script junta las dos cosas: agrupa por CARTERA, elige una
politica representativa de cada grupo y extrae su regla explicita.

Como se elige la representativa: la que minimiza la distancia normalizada a la
MEDIANA del grupo en el espacio de objetivos. No es la mejor del grupo —eso
exigiria un criterio de preferencia que no tenemos— sino la mas tipica, que es
lo que una ficha de senda debe describir.

La cartera se define en un contexto de referencia, por omision la megasequia de
verificacion: es el estado del mundo exigente, donde las diferencias entre
estrategias se manifiestan. Con un contexto humedo casi todas colapsan a la
misma cartera y el agrupamiento pierde sentido.

Uso:
    python weap_dps/sendas_tipo.py --contexto verif:megasequia
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.tree import DecisionTreeClassifier

CORTO = {"act_desalacion_costera": "coastal desal.",
         "act_desalacion_completa": "full desal.",
         "act_nuevo_pozo_a_5km": "well 5 km",
         "act_acuerdo": "agreement"}


def ventana(A, j, k):
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    T = ((A == 1) & (prev == 0))[j, :, :, k]
    hay = T.any(axis=1)
    primero = np.where(hay, T.argmax(axis=1), A.shape[2])
    t = np.arange(A.shape[2])[None, :]
    disp = np.zeros_like(T)
    for c in np.where(hay)[0]:
        disp[c, primero[c]] = True
    return (t <= primero[:, None]), disp, hay, primero


def regla(S, A, j, k, est, anios, prof=4):
    """Ajusta el arbol de esa politica y devuelve las condiciones efectivas."""
    disponible, disparo, hay, primero = ventana(A, j, k)
    X, y = S[j][disponible], disparo[disponible].astype(int)
    ok = np.isfinite(X).all(axis=1)
    X, y = X[ok], y[ok]
    if y.sum() < 3:
        return None
    arb = DecisionTreeClassifier(max_depth=prof, class_weight="balanced",
                                 min_samples_leaf=3, random_state=0)
    arb.fit(X, y)
    tr = arb.tree_
    # Condiciones efectivas: se recorre cada camino a una hoja que predice 1 y
    # se descartan los cortes que no cambian el resultado (ambas ramas iguales).
    cond = []

    def baja(n, acum):
        if tr.feature[n] < 0:
            if tr.value[n][0].argmax() == 1:
                cond.append(list(acum))
            return
        v, t0 = est[tr.feature[n]], tr.threshold[n]
        baja(tr.children_left[n], acum + [(v, "<=", t0)])
        baja(tr.children_right[n], acum + [(v, ">", t0)])

    baja(0, [])
    # Se conserva el camino mas corto: es la condicion minima que basta.
    cond.sort(key=len)
    pred = arb.predict(X)
    return {"cond": cond[0] if cond else [],
            "n_caminos": len(cond),
            "bal": balanced_accuracy_score(y, pred),
            "anio": int(np.median(anios[primero[hay]])) if hay.any() else None,
            "pct_ctx": 100 * hay.mean()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--contexto", default="verif:megasequia")
    ap.add_argument("--min_pct", type=float, default=5.0)
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, A, F = z["S"], z["A"], z["F"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    ctx = [str(x) for x in z["ctx"]]
    obj = [str(x) for x in z["objetivos"]]
    anios = np.asarray(z["anios"])
    c = ctx.index(a.contexto)

    cart = (A[:, c].max(axis=1) > 0).astype(int)          # (n_pol, n_acc)
    clave = ["".join(map(str, r)) for r in cart]
    uni, cuenta = np.unique(clave, return_counts=True)
    orden = np.argsort(-cuenta)
    print(f"contexto de agrupamiento: {a.contexto}   |   {len(S)} politicas\n")

    # Normalizacion por rango para medir distancia en el espacio de objetivos.
    lo, hi = F.min(0), F.max(0)
    rng = np.where(hi - lo > 0, hi - lo, 1.0)
    Fn = (F - lo) / rng

    for u in orden:
        pct = 100 * cuenta[u] / len(S)
        if pct < a.min_pct:
            continue
        idx = np.where(np.array(clave) == uni[u])[0]
        acciones = [CORTO[acc[i]] for i, b in enumerate(uni[u]) if b == "1"]
        med = np.median(Fn[idx], axis=0)
        rep = idx[np.argmin(np.linalg.norm(Fn[idx] - med, axis=1))]
        print("=" * 78)
        print(f"SENDA  {' + '.join(acciones)}")
        print(f"  {cuenta[u]} politicas ({pct:.0f} % del frente)  |  "
              f"representativa: politica {rep}")
        print("  objetivos de la representativa (mediana del grupo entre parentesis):")
        for q, n in enumerate(obj):
            print(f"    {n:<22} {F[rep, q]:>12.5g}   ({np.median(F[idx, q]):>12.5g})")
        for k, nom in enumerate(acc):
            if uni[u][k] != "1":
                continue
            r = regla(S, A, rep, k, est, anios)
            if r is None or not r["cond"]:
                print(f"  {CORTO[nom]:<16} sin regla (se activa siempre o casi)")
                continue
            txt = "  y  ".join(f"{v} {s} {t:+.2f}" for v, s, t in r["cond"])
            print(f"  {CORTO[nom]:<16} construir si  {txt}")
            print(f"  {'':<16} anio mediano {r['anio']}  |  en {r['pct_ctx']:.0f} % "
                  f"de los contextos  |  fidelidad {r['bal']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
