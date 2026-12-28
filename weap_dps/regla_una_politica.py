# -*- coding: utf-8 -*-
"""
regla_una_politica.py — la regla explicita de UNA politica del frente.

El nivel 3 midio que un arbol de profundidad 4 reproduce una politica individual
con 0.994 de exactitud balanceada, pero esa es una metrica de compresibilidad:
no produce el artefacto. Este script lo produce. Toma una politica, ajusta el
arbol sobre sus propias decisiones y lo IMPRIME con los umbrales reales sobre las
variables observadas, de modo que la afirmacion "para una politica individual si
existe una regla legible" deje de ser una posibilidad y pase a ser un objeto.

Que se predice, igual que en analisis_regla.py: dentro de la ventana en que la
accion seguia disponible, en que anio se dispara. La etiqueta es 1 solo en el
anio de la primera activacion de cada contexto.

El arbol se ajusta sobre los datos de la propia politica y se reporta sobre
ellos: la pregunta es cuanto de ESA politica se deja resumir, no si predice
politicas nuevas. Hay que declararlo asi al citarlo.

Uso:
    python weap_dps/regla_una_politica.py --politica 9 --accion costera
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.tree import DecisionTreeClassifier, export_text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--politica", type=int, default=9)
    ap.add_argument("--accion", default="costera")
    ap.add_argument("--profundidad", type=int, default=4)
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, A = z["S"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    ctx = [str(x) for x in z["ctx"]]
    anios = np.asarray(z["anios"])
    j = a.politica
    k = next(i for i, n in enumerate(acc) if a.accion in n)

    # Ventana de decision y primera activacion por contexto.
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    T = ((A == 1) & (prev == 0))[j, :, :, k]            # (ctx, anios)
    hay = T.any(axis=1)
    primero = np.where(hay, T.argmax(axis=1), A.shape[2])
    t = np.arange(A.shape[2])[None, :]
    disponible = t <= primero[:, None]
    disparo = np.zeros_like(T)
    for c in np.where(hay)[0]:
        disparo[c, primero[c]] = True

    X = S[j][disponible]
    y = disparo[disponible].astype(int)
    ok = np.isfinite(X).all(axis=1)
    X, y = X[ok], y[ok]
    print(f"politica {j}  |  {acc[k]}")
    print(f"  contextos en que la construye: {int(hay.sum())} de {len(ctx)}")
    print(f"  ventana de decision: {len(y)} anios-decision, {int(y.sum())} disparos "
          f"({100*y.mean():.1f} %)")
    if y.sum() < 2:
        print("  disparos insuficientes para ajustar una regla")
        return 1

    arb = DecisionTreeClassifier(max_depth=a.profundidad, class_weight="balanced",
                                 min_samples_leaf=3, random_state=0)
    arb.fit(X, y)
    pred = arb.predict(X)
    n_pos, n_in = int(y.sum()), int(pred.sum())
    cob = float((y.astype(bool) & pred.astype(bool)).sum() / n_pos)
    den = float((y.astype(bool) & pred.astype(bool)).sum() / n_in) if n_in else float("nan")
    print(f"\n  exactitud balanceada sobre la propia politica: "
          f"{balanced_accuracy_score(y, pred):.3f}")
    print(f"  coverage {cob:.3f}  |  density {den:.3f}")
    print(f"  variables que el arbol llega a usar: "
          f"{', '.join(est[i] for i in np.unique(arb.tree_.feature[arb.tree_.feature >= 0]))}")

    print("\n  REGLA (profundidad %d):" % a.profundidad)
    for ln in export_text(arb, feature_names=est, decimals=3).splitlines():
        print("    " + ln.replace("class: 1", "-> CONSTRUIR")
                         .replace("class: 0", "-> no construir"))

    # Verificacion en el objeto que importa: el anio de disparo por contexto.
    print("\n  anio de disparo: politica real contra la regla")
    igual = 0
    filas = []
    for c in range(len(ctx)):
        m = disponible[c] & np.isfinite(S[j][c]).all(axis=1)
        if not m.any():
            continue
        p = arb.predict(S[j][c][m])
        idx = np.where(m)[0]
        a_regla = anios[idx[p.argmax()]] if p.any() else None
        a_real = anios[primero[c]] if hay[c] else None
        igual += int(a_regla == a_real)
        filas.append((ctx[c], a_real, a_regla))
    for et, r, g in filas[:6]:
        print(f"    {et:<28} real {r if r else '-':>6}   regla {g if g else '-':>6}")
    print(f"    ... ({len(filas)} contextos)")
    print(f"    coincide el anio exacto en {igual} de {len(filas)} contextos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
