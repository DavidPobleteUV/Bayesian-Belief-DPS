# -*- coding: utf-8 -*-
"""
analisis_regla.py — nivel 3: scenario discovery sobre los disparos del frente.

VERSION 2. La primera usaba un arbol CART y hablaba de precision y recuperacion.
Esto lo reescribe siguiendo el procedimiento estandar de la literatura de
pathways adaptativos (Bryant y Lempert 2010; Trindade et al. 2017; Gold et al.
2019, 2022), por dos razones: la terminologia es la que usan los revisores de
ese campo, y las herramientas son mejores para este problema.

Que cambia:

  · GRADIENT BOOSTED TREES en lugar de un arbol unico, para el ranking de
    factores. Es lo que ese grupo usa para scenario discovery: captura fronteras
    no lineales y no diferenciables —lo que aparece con expansiones discretas de
    capacidad—, resiste el sobreajuste y ordena los factores por importancia.
  · PRIM para delimitar la region. Devuelve una CAJA en el espacio de las
    variables observadas, del tipo "SPI-24 < -1.2 y deficit > 0.05", que es la
    forma en que esa literatura describe el espacio seguro de operacion. Un
    arbol particiona todo el espacio; PRIM describe solo la region de interes,
    que es lo que aqui se quiere.
  · COVERAGE y DENSITY en lugar de recuperacion y precision. Son las mismas dos
    cantidades con el nombre del campo: coverage es la fraccion de los disparos
    reales que caen dentro de la caja; density es la fraccion de lo que hay
    dentro de la caja que efectivamente es un disparo.

PRIM se implementa aqui —peeling con alpha fijo— en vez de traer el EMA
Workbench: son setenta lineas, evita instalar dependencias mientras el
optimizador esta corriendo sobre este mismo entorno, y deja explicita la
trayectoria de peeling, que es la figura que se reporta.

QUE SE PREDICE. No "la accion esta encendida" —seria trivial, tres de las cuatro
son infraestructura y siguen encendidas hasta 2059—, sino la decision de
DISPARARLA: dentro de la ventana en que la accion todavia estaba disponible, en
que anio se enciende. Cada fila es un anio-decision; la etiqueta es 1 solo en el
anio del disparo, que son entre el 2 y el 9 % de las filas.

La validacion es por POLITICAS separadas, no por filas al azar: repartir filas
de la misma politica entre ajuste y prueba dejaria que el modelo aprenda esa
politica y las metricas quedarian infladas. 2/3 y 1/3 de las politicas.

Se conserva el ajuste POR POLITICA del nivel 3 original, porque respondia una
pregunta que ni PRIM ni los boosted trees responden: cuanto de UNA politica se
deja resumir. La brecha entre ese numero y el global es el resultado.

Uso:
    python weap_dps/analisis_regla.py --accion costera acuerdo
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score
from sklearn.tree import DecisionTreeClassifier

COLORES = {"act_desalacion_costera": "#16a085", "act_acuerdo": "#d68910"}


def ventana(A: np.ndarray, k: int):
    """Filas = anios en que la accion k seguia disponible; y = 1 en el disparo."""
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    T = ((A == 1) & (prev == 0))[:, :, :, k]
    hay = T.any(axis=2)
    primero = np.where(hay, T.argmax(axis=2), A.shape[2])
    t = np.arange(A.shape[2])[None, None, :]
    disponible = t <= primero[:, :, None]
    disparo = np.zeros_like(T)
    p_i, c_i = np.where(hay)
    disparo[p_i, c_i, primero[p_i, c_i]] = True
    return disponible, disparo


def cob_den(y: np.ndarray, dentro: np.ndarray) -> tuple[float, float]:
    """coverage = disparos capturados / disparos totales;
       density  = disparos dentro / puntos dentro."""
    n_pos = y.sum()
    n_in = dentro.sum()
    return (float((y & dentro).sum() / n_pos) if n_pos else float("nan"),
            float((y & dentro).sum() / n_in) if n_in else float("nan"))


def prim(X, y, alpha=0.05, masa_min=0.02, dims=None):
    """Peeling de PRIM. Devuelve la trayectoria [(coverage, density, lo, hi)].

    En cada paso se prueba recortar una fraccion alpha por el extremo inferior o
    superior de cada dimension, y se elige el recorte que deja la mayor densidad.
    Se detiene cuando la caja retiene menos que masa_min de los puntos.
    """
    n, d = X.shape
    dims = range(d) if dims is None else dims
    lo = np.full(d, -np.inf)
    hi = np.full(d, np.inf)
    dentro = np.ones(n, bool)
    tray = [(*cob_den(y, dentro), lo.copy(), hi.copy())]
    while dentro.sum() > masa_min * n:
        mejor = None
        for j in dims:
            v = X[dentro, j]
            if len(np.unique(v)) < 3:
                continue
            for lado in (0, 1):
                corte = np.quantile(v, alpha if lado == 0 else 1 - alpha)
                nueva = dentro & (X[:, j] > corte if lado == 0 else X[:, j] < corte)
                if nueva.sum() < masa_min * n or nueva.sum() == dentro.sum():
                    continue
                dens = y[nueva].mean()
                if mejor is None or dens > mejor[0]:
                    mejor = (dens, j, lado, corte, nueva)
        if mejor is None:
            break
        _, j, lado, corte, dentro = mejor
        if lado == 0:
            lo[j] = corte
        else:
            hi[j] = corte
        tray.append((*cob_den(y, dentro), lo.copy(), hi.copy()))
    return tray


def aplicar(X, lo, hi) -> np.ndarray:
    return np.all((X > lo) & (X < hi), axis=1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--accion", nargs="+", default=["costera", "acuerdo"])
    ap.add_argument("--cobertura_min", type=float, default=0.50,
                    help="coverage minima exigida al elegir la caja de PRIM")
    ap.add_argument("--out", type=Path,
                    default=Path("results/figuras/C3_prim_iter02.png"))
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, A = z["S"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    n_pol = S.shape[0]
    # PRIM y el ranking se hacen sobre las variables CONTINUAS: las banderas
    # built_* son binarias y recortarlas por cuantiles no tiene sentido.
    cont = [v for v, n in enumerate(est) if not n.startswith("built_")]

    perm = np.random.default_rng(20260923).permutation(n_pol)
    corte = int(2 * n_pol / 3)
    ajuste, prueba = perm[:corte], perm[corte:]

    fig, axes = plt.subplots(1, len(a.accion), figsize=(5.4 * len(a.accion), 4.3))
    axes = np.atleast_1d(axes)

    for eje, nombre in zip(axes, a.accion):
        k = next(i for i, n in enumerate(acc) if nombre in n)
        disponible, disparo = ventana(A, k)

        def filas(pols):
            m = np.zeros(S.shape[:3], bool)
            m[pols] = disponible[pols]
            X, y = S[m][:, cont], disparo[m]
            ok = np.isfinite(X).all(axis=1)
            return X[ok], y[ok]

        Xa, ya = filas(ajuste)
        Xp, yp = filas(prueba)
        print("\n" + "=" * 78)
        print(f"{acc[k]}  -  scenario discovery sobre la ventana de decision")
        print("=" * 78)
        print(f"  ajuste {len(Xa)} anios-decision ({ya.mean()*100:.1f} % disparos), "
              f"prueba {len(Xp)} ({yp.mean()*100:.1f} %)")

        # ── Gradient boosted trees: ranking de factores ──────────────────────
        w = np.where(ya, (~ya).sum() / ya.sum(), 1.0)
        gbt = GradientBoostingClassifier(n_estimators=200, max_depth=3,
                                         learning_rate=0.1, random_state=0)
        gbt.fit(Xa, ya, sample_weight=w)
        pred = gbt.predict(Xp)
        cob, den = cob_den(yp, pred.astype(bool))
        print(f"\n  GRADIENT BOOSTED TREES (fuera de muestra)")
        print(f"    coverage {cob:.3f} | density {den:.3f} | "
              f"exactitud balanceada {balanced_accuracy_score(yp, pred):.3f}")
        print(f"    ranking de factores:")
        imp = gbt.feature_importances_
        for i in np.argsort(imp)[::-1]:
            barra = "#" * int(round(40 * imp[i] / imp.max()))
            print(f"      {est[cont[i]]:<18} {imp[i]:.3f}  {barra}")

        # ── PRIM: caja y trayectoria de peeling ──────────────────────────────
        tray = prim(Xa, ya)
        cobs = np.array([t[0] for t in tray])
        dens = np.array([t[1] for t in tray])
        elegibles = np.where(cobs >= a.cobertura_min)[0]
        i_sel = elegibles[np.argmax(dens[elegibles])] if len(elegibles) else 0
        _, _, lo, hi = tray[i_sel]
        d_in = aplicar(Xp, lo, hi)
        cob_f, den_f = cob_den(yp, d_in)
        print(f"\n  PRIM  (caja de mayor density con coverage >= "
              f"{a.cobertura_min:.0%}, paso {i_sel} de {len(tray)-1})")
        print(f"    ajuste : coverage {cobs[i_sel]:.3f} | density {dens[i_sel]:.3f}")
        print(f"    prueba : coverage {cob_f:.3f} | density {den_f:.3f}")
        print(f"    caja ({int(np.isfinite(lo).sum() + np.isfinite(hi).sum())} "
              f"restricciones sobre {len(cont)} variables):")
        for i in range(len(cont)):
            if np.isfinite(lo[i]) or np.isfinite(hi[i]):
                izq = f"{lo[i]:+.3f} < " if np.isfinite(lo[i]) else ""
                der = f" < {hi[i]:+.3f}" if np.isfinite(hi[i]) else ""
                print(f"      {izq}{est[cont[i]]}{der}")

        # ── Por politica: cuanto se deja resumir UNA politica ────────────────
        bal = []
        for j in range(n_pol):
            m = disponible[j]
            X, y = S[j][m][:, cont], disparo[j][m].astype(int)
            ok = np.isfinite(X).all(axis=1)
            X, y = X[ok], y[ok]
            if y.sum() < 5 or len(y) - y.sum() < 5:
                continue
            arb = DecisionTreeClassifier(max_depth=4, class_weight="balanced",
                                         min_samples_leaf=3, random_state=0)
            arb.fit(X, y)
            bal.append(balanced_accuracy_score(y, arb.predict(X)))
        bal = np.array(bal)
        print(f"\n  POR POLITICA ({len(bal)} politicas): exactitud balanceada "
              f"mediana {np.median(bal):.3f} "
              f"[{np.percentile(bal,25):.3f}-{np.percentile(bal,75):.3f}]")

        col = COLORES.get(acc[k], "#2874a6")
        eje.plot(cobs, dens, "-", color=col, lw=1.6)
        eje.plot(cobs, dens, ".", color=col, ms=3.5, alpha=.6)
        eje.plot([cobs[i_sel]], [dens[i_sel]], "o", color="#1a1a1a", ms=7,
                 zorder=3, label="caja elegida (ajuste)")
        eje.plot([cob_f], [den_f], "s", color="#c0392b", ms=6.5, zorder=3,
                 label="la misma caja, fuera de muestra")
        eje.axvline(a.cobertura_min, color="#888888", ls=":", lw=1)
        eje.set_xlabel("coverage", fontsize=9)
        eje.set_ylabel("density", fontsize=9)
        eje.set_title(acc[k], fontsize=9.5, weight="bold")
        eje.legend(fontsize=7.5, frameon=False, loc="upper right")
        eje.tick_params(labelsize=8)
        eje.spines[["top", "right"]].set_visible(False)
        eje.grid(alpha=.25, lw=.6)

    fig.suptitle("PRIM: trayectoria de peeling sobre la ventana de decision "
                 "(frente iter02)", fontsize=11, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=170)
    plt.close(fig)
    print(f"\nfigura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
