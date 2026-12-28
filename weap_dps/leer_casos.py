# -*- coding: utf-8 -*-
"""Lee los subcasos de cada familia y los efectos principales de sus ejes.

LA NUMERACION. El primer digito es QUE PUEDE HACER la politica; el segundo, QUE
OBSERVA la obra, y significa lo mismo en todas las familias.

    0  nada                                 1  Acuerdo solo
    2  + desaladora de tamanio fijo (0.3)   3  + desaladora dimensionable
    4  + desaladora que crece por etapas    5  DPS, sin restriccion de forma

    .1 spi_48 (lluvia)   .2 bsat (pozos)   .3 sgi (pozos en escala de SPI)
    .4 min(spi_48, sgi) (lluvia O pozos)   f fija / m movil

CRITERIO DE LECTURA, Y POR QUE DEPENDE DE LA FAMILIA. La familia 1 no cierra el
deficit —el Acuerdo solo llega a 0.195 Mm3 robusto— asi que ahi «el mejor» es el
de menor J2. Las familias 2 a 4 SI lo cierran, de modo que el criterio pasa a ser
el de las figuras: entre las que cumplen el techo de servicio, la mas barata.

    familia 1       gana el de menor J2 robusto
    familias 2-4    FACTIBLE si J2 <= TECHO en los 12 mundos (robustez, no
                    promedio: una celda que falla en un mundo y sobra en once no
                    es factible). GANA la factible de menor J4.

Usar el techo en la familia 1 daria cero celdas y usar el min-J2 en las otras
elegiria siempre la planta mas grande, que es lo mismo que no optimizar. Por eso
el criterio se declara y no se hereda.

ORIENTACION. J3 y J7 se maximizan, asi que en `tabla` estan guardados NEGADOS.
Se des-niegan solo para imprimir.

Uso:  python weap_dps/leer_casos.py              # todas las familias que existan
      python weap_dps/leer_casos.py --familia 3
"""
import argparse
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results" / "experimento_decreto"
sys.path.insert(0, str(RAIZ))

USD, TECHO = 980.0, 0.10
UMBRAL_DECRETO, D_DECRETO = -1.04, 26

# familia -> [(caso, archivo, etiqueta del gatillo)]
FAMILIAS = {
    2: [("2.1f", "obra_spi48_fija", "lluvia (spi_48)"),
        ("2.1m", "obra_spi48_movil", "lluvia (spi_48)"),
        ("2.2f", "obra_bsat_fija", "pozos (bsat)"),
        ("2.2m", "obra_bsat_movil", "pozos (bsat)"),
        ("2.3f", "obra_sgi", "pozos en SPI (sgi)"),
        ("2.4f", "obra_spi48_o_sgi", "lluvia O pozos")],
    3: [("3.1f", "cap_obra_spi48_fija", "lluvia (spi_48)"),
        ("3.1m", "cap_obra_spi48_movil", "lluvia (spi_48)"),
        ("3.2f", "cap_obra_bsat_fija", "pozos (bsat)"),
        ("3.2m", "cap_obra_bsat_movil", "pozos (bsat)"),
        ("3.3f", "cap_obra_sgi", "pozos en SPI (sgi)"),
        ("3.4f", "cap_obra_spi48_o_sgi", "lluvia O pozos"),
        # Mismos casos con la grilla de capacidades CHICAS, 0.01 a 0.10 m3/s.
        # Van en la misma tabla porque son la misma familia y el mismo
        # observable; lo que cambia es el rango del eje de tamanio, y el bloque
        # EJES DE DISENO lo imprime, asi que no se confunden. El 0.10 esta en
        # las DOS grillas a proposito: es control de regresion.
        ("3.1f-", "capmin_obra_spi48_fija", "lluvia, cap 0.01-0.10"),
        ("3.2f-", "capmin_obra_bsat_fija", "pozos, cap 0.01-0.10")],
    4: [("4.1f", "crec_obra_spi48_fija", "lluvia (spi_48)"),
        ("4.2f", "crec_obra_bsat_fija", "pozos (bsat)")],
}
NOMBRE = {2: "desaladora de tamanio FIJO (0.3 m3/s)",
          3: "desaladora DIMENSIONABLE",
          4: "desaladora que CRECE por etapas"}


def cargar(nombre):
    f = RES / f"{nombre}.npz"
    if not f.exists():
        return None
    z = np.load(f, allow_pickle=True)
    cols = [str(c) for c in z["columnas"]]
    return (np.asarray(z["tabla"], float), {c: i for i, c in enumerate(cols)},
            cols)


def val(M, ix, i):
    """Los cuatro objetivos robustos de la celda i, des-negados y legibles."""
    return (M[i, ix["J2_unmet_ap"]] * 1e-6,
            M[i, ix["J4_supply_cost"]] / (USD * 1e6),
            -M[i, ix["J3_agri_value"]] / (USD * 1e6),
            -M[i, ix["J7_agri_labor"]])


def mejor(M, ix, sub=None):
    """La factible de menor J4. Devuelve (indice, n_factibles) o (None, 0)."""
    sub = np.arange(len(M)) if sub is None else sub
    if not len(sub):
        return None, 0
    ok = sub[M[sub, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12]
    if not len(ok):
        return None, 0
    return int(ok[np.argmin(M[ok, ix["J4_supply_cost"]])]), len(ok)


def ejes_extra(cols):
    """Las columnas de diseno que esta familia barre, aparte de los umbrales."""
    return [c for c in ("cap_desal_m3s", "crec_c1_m3s", "crec_paso_m3s",
                        "crec_espera_anios") if c in cols]


def efecto(M, ix, col, objetivo="J4_supply_cost"):
    """Efecto principal de un eje: como cambia el mejor `objetivo` factible al
    moverlo, dejando el resto libre. Devuelve [(valor, J4, n_factibles)]."""
    out = []
    for v in sorted(set(M[:, ix[col]])):
        sub = np.where(M[:, ix[col]] == v)[0]
        i, n = mejor(M, ix, sub)
        out.append((v, None if i is None else M[i, ix[objetivo]] / (USD * 1e6), n))
    return out


def una_familia(fam: int) -> int:
    casos = [(c, n, g) for c, n, g in FAMILIAS[fam] if cargar(n)]
    if not casos:
        print(f"\nFAMILIA {fam}: no hay ningun .npz todavia")
        return 0
    faltan = [c for c, n, _ in FAMILIAS[fam] if not cargar(n)]
    print("\n" + "=" * 78)
    print(f"FAMILIA {fam}: Acuerdo + {NOMBRE[fam]}")
    print(f"factible: J2 <= {TECHO} Mm3 en los 12 mundos  |  gana: menor J4")
    if faltan:
        print(f"OJO: faltan {', '.join(faltan)}")
    print("=" * 78)
    print(f"{'caso':>5}  {'gatillo':<20} {'celdas':>6} {'fact':>5} "
          f"{'J2':>7} {'J4':>7} {'J3':>7} {'J7':>6}")
    print(f"{'':>5}  {'':<20} {'':>6} {'':>5} "
          f"{'Mm3':>7} {'MUSD':>7} {'MUSD':>7} {'jorn':>6}")
    print("-" * 78)
    res = {}
    for c, n, g in casos:
        M, ix, cols = cargar(n)
        i, nf = mejor(M, ix)
        if i is None:
            print(f"{c:>5}  {g:<20} {len(M):>6} {0:>5}   ninguna factible")
            continue
        v = val(M, ix, i)
        res[c] = (M, ix, cols, i, v)
        print(f"{c:>5}  {g:<20} {len(M):>6} {nf:>5} "
              f"{v[0]:>7.3f} {v[1]:>7.2f} {v[2]:>7.2f} {v[3]:>6.0f}")

    if not res:
        return 0

    # ─── Los ejes de diseno de esta familia ────────────────────────────────
    ej = ejes_extra(next(iter(res.values()))[2])
    if ej:
        print("\n" + "-" * 78)
        print("EJES DE DISENO: mejor J4 factible para cada valor del eje")
        print("-" * 78)
        for c in res:
            M, ix, cols, _, _ = res[c]
            print(f"  {c}")
            for col in ej:
                filas = efecto(M, ix, col)
                txt = "  ".join(
                    f"{v:g}:{'  n/f' if j is None else f'{j:6.2f}'}"
                    for v, j, _ in filas)
                print(f"    {col:20s} {txt}")

    # ─── La celda del decreto, si la familia la contiene ───────────────────
    print("\n" + "-" * 78)
    print(f"LA CELDA DEL DECRETO (umbral del Acuerdo {UMBRAL_DECRETO}, "
          f"D={D_DECRETO}): la mas barata factible con ese umbral fijo")
    print("-" * 78)
    for c in res:
        M, ix, cols, _, _ = res[c]
        k = "u_act_acuerdo" if "u_act_acuerdo" in ix else "umbral"
        sub = np.where(np.abs(M[:, ix[k]] - UMBRAL_DECRETO) < 1e-9)[0]
        i, nf = mejor(M, ix, sub)
        if i is None:
            print(f"  {c}: ninguna de las {len(sub)} celdas con ese umbral "
                  f"es factible")
            continue
        v = val(M, ix, i)
        print(f"  {c}: J2 {v[0]:6.3f}  J4 {v[1]:6.2f}  J3 {v[2]:6.2f}  "
              f"J7 {v[3]:5.0f}   ({nf}/{len(sub)} factibles)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--familia", type=int, choices=sorted(FAMILIAS),
                    default=None)
    a = ap.parse_args()
    for fam in ([a.familia] if a.familia else sorted(FAMILIAS)):
        una_familia(fam)
    print("\nLa familia 1 se lee con su propio criterio (menor J2): no cierra "
          "el deficit.\nVer la tabla 1.1-1.8 del leame.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
