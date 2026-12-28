# -*- coding: utf-8 -*-
"""
figura_politica_ejemplo.py — una politica del frente, seguida de punta a punta.

Figura didactica y de respaldo: toma UNA politica, UN estado del mundo y DOS anios
consecutivos —el anterior al disparo y el del disparo— y muestra toda la
aritmetica que va del estado observado a la decision. Sirve para explicar como
funciona la politica y para respaldar con un caso concreto lo que el analisis
agregado afirma en promedio.

El caso por defecto es la politica 9 del frente de iter02 en el contexto de
verificacion `sequia_extrema`, que enciende la desalacion costera en 2042 con un
cruce limpio: la salida sigmoide pasa de 0.098 a 0.862.

Cuatro paneles, que son los cuatro pasos:

  a) el estado observado en los dos anios, las diez variables
  b) las 14 unidades ocultas despues de tanh. La mayoria esta pegada a +-1 en
     ambos anios: son las que NO participan de la decision aunque tengan pesos.
  c) cuanto aporta cada unidad a la entrada de la sigmoide de esa accion, que es
     el producto de su activacion por su peso de salida. La diferencia entre las
     dos columnas es, literalmente, por que cambia la decision.
  d) la sigmoide, con los dos puntos marcados y el umbral de 0.5.

Los pesos se leen del frente y se verifican contra las salidas que guardo
estados_disparo.py antes de dibujar nada.

Uso:
    python weap_dps/figura_politica_ejemplo.py
    python weap_dps/figura_politica_ejemplo.py --politica 22 --anio 2041
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.analyze_pareto import load as load_fronts  # noqa: E402

AZUL, ROJO = "#2874a6", "#c0392b"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--pareto_dir", type=Path, default=Path("results/iter02_frente"))
    ap.add_argument("--politica", type=int, default=9)
    ap.add_argument("--contexto", default="verif:sequia_extrema")
    ap.add_argument("--anio", type=int, default=2042)
    ap.add_argument("--accion", default="act_desalacion_costera")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    ap.add_argument("--paneles", type=int, choices=(2, 4), default=4,
                    help="4 = completa; 2 = solo estado y decision, sin el "
                         "interior de la red")
    a = ap.parse_args()
    if a.out is None:
        a.out = Path("results/figuras/C4_politica_ejemplo.png" if a.lang == "es"
                     else "results/figuras/C4_policy_example.png")
        if a.paneles == 2:
            a.out = a.out.with_name(a.out.stem + "_2p" + a.out.suffix)

    z = np.load(a.npz, allow_pickle=True)
    S, PI, A = z["S"], z["PI"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    ctx = [str(x) for x in z["ctx"]]
    anios = np.asarray(z["anios"])

    J = a.politica
    C = ctx.index(a.contexto)
    T = int(np.where(anios == a.anio)[0][0])
    k = acc.index(a.accion)

    seeds, F, V, *_ = load_fronts(a.pareto_dir)
    P = np.vstack([V[s] for s in seeds])[z["idx_front"]][J]
    N, K = len(est), len(acc)
    M = (len(P) - K) // (N + 1 + K)
    W1 = P[:N * M].reshape(N, M)
    b1 = P[N * M:N * M + M]
    W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
    b2 = P[N * M + M + M * K:]

    s0, s1 = S[J, C, T - 1], S[J, C, T]
    h0, h1 = np.tanh(s0 @ W1 + b1), np.tanh(s1 @ W1 + b1)
    z0, z1 = h0 @ W2 + b2, h1 @ W2 + b2
    p0, p1 = 1 / (1 + np.exp(-z0)), 1 / (1 + np.exp(-z1))
    err = max(abs(p0[k] - PI[J, C, T - 1, k]), abs(p1[k] - PI[J, C, T, k]))
    print(f"verificacion contra lo guardado: error {err:.2e} "
          f"({'OK' if err < 1e-5 else 'REVISAR'})")
    if err >= 1e-5:
        return 1

    e0, e1 = anios[T - 1], anios[T]
    print(f"\npolitica {J} | contexto {a.contexto} | {a.accion}")
    print(f"  {e0}: z={z0[k]:+.3f}  sigmoide={p0[k]:.4f}  -> {'ON' if p0[k]>.5 else 'OFF'}")
    print(f"  {e1}: z={z1[k]:+.3f}  sigmoide={p1[k]:.4f}  -> {'ON' if p1[k]>.5 else 'OFF'}")
    print(f"  accion registrada en el rollout: {A[J,C,T-1,k]} -> {A[J,C,T,k]}")
    sat0, sat1 = int((np.abs(h0) > .95).sum()), int((np.abs(h1) > .95).sum())
    print(f"  unidades saturadas (|h|>0.95): {sat0} y {sat1} de {M}")
    d = (h1 - h0) * W2[:, k]
    o = np.argsort(np.abs(d))[::-1]
    print(f"  cambio total de z: {z1[k]-z0[k]:+.3f}; por unidad: "
          + ", ".join(f"u{i}={d[i]:+.3f}" for i in o[:4]))
    u = int(o[0])
    print(f"\n  unidad decisiva u{u}: tanh {h0[u]:+.3f} -> {h1[u]:+.3f}, "
          f"peso de salida {W2[u,k]:+.3f}")
    print("  aporte de cada entrada a su suma (peso x valor):")
    for i, n in enumerate(est):
        dd = W1[i, u] * (s1[i] - s0[i])
        if abs(dd) > 1e-9:
            print(f"    {n:<26} w={W1[i,u]:+.3f}  {s0[i]:+.3f} -> {s1[i]:+.3f}"
                  f"   delta {dd:+.3f}")

    ES = a.lang == "es"
    TX = {
        "estado": ("a) el estado observado: 10 variables"
                   if ES else "a) the observed state: 10 variables"),
        "ocultas": ("b) las {M} unidades ocultas tras tanh\n{s0} y {s1} pegadas a "
                    "±1: no participan de la decision" if ES else
                    "b) the {M} hidden units after tanh\n{s0} and {s1} pinned at "
                    "±1: they take no part in the decision"),
        "aporte": ("c) aporte de cada unidad a la entrada de la sigmoide\n"
                   "suma + sesgo ({b:+.2f}):  {z0:+.2f}  ->  {z1:+.2f}" if ES else
                   "c) each unit's contribution to the sigmoid input\n"
                   "sum + bias ({b:+.2f}):  {z0:+.2f}  ->  {z1:+.2f}"),
        "decision": ("d) la decision: se construye si la salida supera 0,5"
                     if ES else
                     "b) the decision: it is built if the output exceeds 0.5"),
        "xsig": ("entrada de la sigmoide (z)" if ES else "sigmoid input (z)"),
        "ysig": ("salida" if ES else "output"),
        "titulo": ("Politica {J} del frente iter02, contexto «{c}»: por que "
                   "enciende la desalacion costera en {y}" if ES else
                   "Policy {J} of the iter02 front, «{c}» context: why it "
                   "switches on the coastal desalination plant in {y}"),
        "caja": ("interior de la red omitido:\n{M} unidades ocultas, "
                 "{n} pesos" if ES else
                 "network internals omitted:\n{M} hidden units, {n} weights"),
    }

    if a.paneles == 2:
        fig, (a1, a4) = plt.subplots(1, 2, figsize=(12.4, 4.4))
        a2 = a3 = None
    else:
        fig, ax = plt.subplots(2, 2, figsize=(13.2, 8.2))
        (a1, a2), (a3, a4) = ax
    y = np.arange(N)
    a1.barh(y - .2, s0, .4, color=AZUL, label=str(e0))
    a1.barh(y + .2, s1, .4, color=ROJO, label=str(e1))
    a1.set_yticks(y); a1.set_yticklabels(est, fontsize=7.5)
    a1.invert_yaxis(); a1.axvline(0, color="#1a1a1a", lw=.8)
    a1.set_title(TX["estado"], fontsize=9.5, weight="bold")
    a1.legend(fontsize=8, frameon=False)

    y = np.arange(M)
    if a2 is not None:
        a2.barh(y - .2, h0, .4, color=AZUL)
        a2.barh(y + .2, h1, .4, color=ROJO)
        for lim in (-1, 1):
            a2.axvline(lim, color="#888888", ls=":", lw=1)
        a2.axvline(0, color="#1a1a1a", lw=.8)
        a2.set_yticks(y)
        a2.set_yticklabels([f"u{i}" for i in range(M)], fontsize=7.5)
        a2.invert_yaxis(); a2.set_xlim(-1.25, 1.25)
        a2.set_title(TX["ocultas"].format(M=M, s0=sat0, s1=sat1),
                     fontsize=9.5, weight="bold")

        c0, c1 = h0 * W2[:, k], h1 * W2[:, k]
        a3.barh(y - .2, c0, .4, color=AZUL)
        a3.barh(y + .2, c1, .4, color=ROJO)
        a3.axvline(0, color="#1a1a1a", lw=.8)
        a3.set_yticks(y)
        a3.set_yticklabels([f"u{i}" + ("  <--" if i in o[:2] else "")
                            for i in range(M)], fontsize=7.5)
        a3.invert_yaxis()
        a3.set_title(TX["aporte"].format(b=b2[k], z0=z0[k], z1=z1[k]),
                     fontsize=9.5, weight="bold")

    xx = np.linspace(-6, 6, 400)
    a4.plot(xx, 1 / (1 + np.exp(-xx)), color="#1a1a1a", lw=1.6)
    a4.axhline(.5, color="#888888", ls=":", lw=1)
    for zz, pp, cc, et in ((z0[k], p0[k], AZUL, e0), (z1[k], p1[k], ROJO, e1)):
        a4.plot([zz], [pp], "o", color=cc, ms=9, zorder=3)
        # La sigmoide deja libre el cuadrante de ARRIBA-IZQUIERDA del punto bajo
        # y el de ABAJO-DERECHA del alto: ahi van las etiquetas sin pisar nada.
        a4.annotate(f"{et}\nz={zz:+.2f}\n{pp:.3f}", (zz, pp), fontsize=8,
                    xytext=(-62, 20) if pp < .5 else (18, -34),
                    textcoords="offset points", color=cc, weight="bold")
    a4.set_xlabel(TX["xsig"], fontsize=9)
    a4.set_ylabel(TX["ysig"], fontsize=9)
    a4.set_title(TX["decision"], fontsize=9.5, weight="bold")
    if a.paneles == 2:
        # Con el interior oculto conviene decir QUE se esta ocultando, para que
        # la figura no sugiera que el estado entra directo a la sigmoide.
        a4.text(.03, .93, TX["caja"].format(M=M, n=len(P)), transform=a4.transAxes,
                fontsize=7.5, va="top", color="#555555", style="italic")

    for e in (a1, a2, a3, a4):
        if e is None:
            continue
        e.tick_params(labelsize=8)
        e.spines[["top", "right"]].set_visible(False)
        e.grid(axis="x", alpha=.25, lw=.6)

    fig.suptitle(TX["titulo"].format(J=J, c=a.contexto, y=e1),
                 fontsize=12 if a.paneles == 4 else 11, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94 if a.paneles == 4 else 0.90])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=165)
    plt.close(fig)
    print(f"\nfigura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
