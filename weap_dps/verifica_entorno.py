# -*- coding: utf-8 -*-
"""Imprime la configuracion EFECTIVA que ve el proceso, para chequear antes de correr.

PARA QUE. Una variable de entorno mal puesta no hace fallar nada: la corrida
arranca, consume horas y devuelve un resultado que no es comparable con los
demas. Con 18 h por semilla eso se paga caro, asi que el lanzador llama a esto
primero y aborta si algo no cuadra.

Se lee del modulo ya importado y no del entorno, que es la diferencia que
importa: `DPS_CLIMATE_SET=gcm_seq` no sirve de nada si `DPS_SOW_SOLO_CLIMA` no
esta en 1, porque `scenario_builder` solo deja que el conjunto climatico mande
el numero de mundos cuando esa otra esta puesta. Aqui sale el numero final.

Va en un archivo y no en `python -c` dentro del lanzador porque PowerShell le
quita las comillas dobles al pasar un bloque multilinea a un ejecutable nativo,
y `sys.path.insert(0, ".")` llegaba como `sys.path.insert(0, .)`.

Uso:  python weap_dps/verifica_entorno.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import weap_dps.config_weap as C  # noqa: E402
from weap_dps.calendario_weap import CACHE as CAL_CACHE  # noqa: E402


def main() -> int:
    # El calendario se chequea aqui y no solo donde se usa, porque sin el la
    # corrida ya no arranca: `segundos_por_semana` levanta FileNotFoundError en
    # la primera evaluacion. Mejor que falle en el chequeo previo, con el
    # comando para regenerarlo, que 20 minutos despues dentro de un worker.
    if CAL_CACHE.exists():
        import numpy as np
        _sec = np.load(CAL_CACHE)
        cal = "%d pasos, %d de 8 dias" % (_sec.size, int((_sec > 604800.0).sum()))
        falta_cal = False
    else:
        cal = "FALTA %s" % CAL_CACHE
        falta_cal = True

    filas = [
        ("CALENDARIO", cal),
        ("MUNDOS", len(C.DPS_CLIMATE_RUNS)),
        ("CLIMASET", getattr(C, "DPS_CLIMATE_SET_NOMBRE", "") or "-"),
        ("TARIFA", "%.0f" % C.ACUERDO_TARIFA_AGRICULTOR),
        ("TRANSAC", "%.0f" % C.ACUERDO_COSTO_TRANSACCION),
        ("J4ACU", "%.0f" % C.TARIFA_ACUERDO_CLP_PER_M3),
        ("CAPACU", "%.1f" % C.ACUERDO_CAP_ENLACE_LPS),
        ("KACU", "%.0f" % C.ACUERDO_K_SHORT_TON_POR_MM3),
        ("CAPCONT", bool(C.DPS_CAP_CONTINUA)),
        ("CAPEX", C.CAPEX_FORMA_DESAL),
        ("ROBUST", C.DPS_ROBUSTEZ),
        ("ESTSEP", bool(C.DPS_ESTADO_SEPARADO)),
    ]
    for k, v in filas:
        print("%s %s" % (k, v))
    if falta_cal:
        print("ERROR sin el calendario de WEAP no se puede correr. Regeneralo con "
              "`python -I -X utf8 weap_dps/calendario_weap.py --zarr <ruta>` "
              "o copialo de otra copia del repo.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
