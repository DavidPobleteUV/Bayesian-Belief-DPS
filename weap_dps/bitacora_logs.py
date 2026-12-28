# -*- coding: utf-8 -*-
"""
Extrae de los logs crudos de los lanzadores la cabecera de configuracion y el
bloque de cierre, y los deja en una bitacora unica. Los logs pesan ~515 MB y
quedan fuera del repo, pero esas dos partes son la trazabilidad de cada
experimento: con que entorno arranco y como termino.

Tres problemas de los archivos de origen, que el script resuelve:

1. PowerShell envuelve el stderr del proceso hijo en ErrorRecords, agregando un
   prefijo "python.exe : ", un bloque "En linea: N Caracter: N" y las lineas
   "+ CategoryInfo" / "+ FullyQualifiedErrorId". Nada de eso es del programa.
2. PowerShell corta las lineas largas a ~120 caracteres. Una linea que no
   empieza con una marca de tiempo es continuacion de la anterior, asi que hay
   que volver a unirlas antes de filtrar.
3. La codificacion es mixta DENTRO de un mismo archivo: la cabecera sale en
   UTF-8 y el cierre en la pagina de codigos de la consola. Se decodifica linea
   por linea, probando UTF-8 y cayendo a cp850.
"""

from __future__ import annotations

import re
import sys
from collections import deque
from pathlib import Path

RAIZ = Path(__file__).resolve()
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
SALIDA = REPO / "results" / "BITACORA_CORRIDAS.md"

TS = re.compile(r"^(\d\d:\d\d:\d\d) ")
RUIDO = re.compile(
    r"^(En l.nea: \d+ Car.cter: \d+"
    r"|\+ *CategoryInfo"
    r"|\+ *FullyQualifiedErrorId"
    r"|\+ +[~\s]*$"
    r"|\+ +&"
    r"|\s*$)"
)

# Lineas de cierre que vale la pena conservar. El cierre trae ademas el desglose
# de costos de la ULTIMA politica evaluada, que no es un resultado del
# experimento (el resultado es el frente), asi que se filtra a lo informativo.
CIERRE_UTIL = re.compile(
    r"(Listo en|checkpoint: \d+/|finished; Total NFE|running; NFE Complete"
    r"|Total NFE|frente=|Traceback|Error|ERROR|WARNING)"
)

# Donde termina la configuracion y empieza la salida por evaluacion. En los
# logs del DPS el corte es exacto: el optimizador anuncia que arranca. Los logs
# que no son del DPS (envolvente, reparar) no tienen marca, y ahi corta el tope
# de lineas.
FIN_CONFIG = re.compile(r"(NSGAII starting|NSGAII running|EpsNSGAII)")

COLA = 400           # lineas crudas finales a leer
HEAD_SEGUNDOS = 90   # ventana de arranque que se considera configuracion
MAX_CONFIG = 60      # tope duro de lineas de configuracion


def decodificar(b: bytes) -> str:
    b = b.replace(b"\r", b"").replace(b"\xef\xbb\xbf", b"")
    # Hay archivos que CAMBIAN de codificacion a mitad: el lanzador original
    # escribio UTF-8 y uno posterior siguio con Out-File -Append, que en Windows
    # PowerShell agrega UTF-16LE. Se detecta por los bytes nulos de la propia
    # linea, porque el BOM del principio ya no dice nada del resto.
    if b.count(b"\x00") > len(b) // 4:
        b = b.replace(b"\xff\xfe", b"")
        # Al cortar por \n, que en UTF-16LE es 0A 00, cada linea siguiente
        # arranca con el byte nulo huerfano de la anterior y queda desalineada
        # en un byte. Sin realinear, el texto se decodifica como ideogramas.
        if b.startswith(b"\x00"):
            b = b[1:]
        if len(b) % 2:
            b = b[:-1]
        return b.decode("utf-16-le", "replace")
    for cp in ("utf-8", "cp850", "latin-1"):
        try:
            return b.decode(cp)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", "replace")


def limpiar(linea: str) -> str:
    linea = re.sub(r"^python\.exe : ", "", linea)
    return linea.rstrip()


def desenvolver(lineas: list[str]) -> list[str]:
    """Reune las continuaciones que PowerShell corto a ~120 caracteres."""
    out: list[str] = []
    for l in lineas:
        l = limpiar(l)
        if not l or RUIDO.match(l):
            continue
        if TS.match(l) or not out:
            out.append(l)
        else:
            out[-1] = out[-1] + " " + l.strip()
    return out


def segundos(hhmmss: str) -> int:
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


# No se mira el BOM. Un mismo archivo puede empezar en UTF-16LE (Out-File) y
# seguir en UTF-8 porque otro lanzador lo anexo distinto, y entonces el BOM
# miente sobre el resto: decodificar el archivo entero segun su BOM convierte la
# cola en ideogramas. La decision se toma linea por linea, en `decodificar`.


def procesar(ruta: Path) -> dict | None:
    crudas_head: list[str] = []
    cola: deque[str] = deque(maxlen=COLA)
    with ruta.open("rb") as fh:
        for i, raw in enumerate(fh):
            l = decodificar(raw)
            if i < 400:
                crudas_head.append(l)
            cola.append(l)

    head = desenvolver(crudas_head)
    tail = desenvolver(list(cola))
    if not head:
        return None

    m0 = TS.match(head[0])
    if m0:
        t0 = segundos(m0.group(1))
        config = []
        for l in head:
            m = TS.match(l)
            if m and segundos(m.group(1)) - t0 > HEAD_SEGUNDOS:
                break
            if FIN_CONFIG.search(l):
                config.append(l)
                break
            if len(config) >= MAX_CONFIG:
                break
            config.append(l)
    else:
        config = head[:MAX_CONFIG]

    cierre = [l for l in tail if CIERRE_UTIL.search(l)]
    # Sin duplicar, conservando el orden
    visto = set()
    cierre = [l for l in cierre if not (l in visto or visto.add(l))]

    inicio = TS.match(config[0]).group(1) if TS.match(config[0]) else "?"
    fin = ""
    for l in reversed(tail):
        m = TS.match(l)
        if m:
            fin = m.group(1)
            break

    return {
        "ruta": ruta,
        "mb": ruta.stat().st_size / 1048576,
        "inicio": inicio,
        "fin": fin,
        "config": config,
        "cierre": cierre[-25:],
    }


FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} ")


def leer_lineas(ruta: Path) -> list[str]:
    return [decodificar(l) for l in ruta.read_bytes().splitlines()]


def es_serie(ruta: Path) -> bool:
    """Bitacora que escribio el propio lanzador: una linea por hito, con fecha
    completa. Es el resumen mas valioso y pesa pocos KB, asi que va entero."""
    if ruta.stat().st_size > 100_000:
        return False
    for l in leer_lineas(ruta)[:5]:
        if FECHA.match(l.lstrip("\ufeff").strip()):
            return True
    return False


def main() -> None:
    cand = [
        p for p in (REPO / "results").rglob("*")
        if p.is_file() and (p.suffix in {".txt", ".err", ".log"} or ".job" in p.name)
    ]

    series = sorted((p for p in cand if es_serie(p)), key=lambda p: p.as_posix())
    logs = sorted((p for p in cand if p.stat().st_size > 200_000 and p not in series),
                  key=lambda p: -p.stat().st_size)

    fichas = [f for f in (procesar(p) for p in logs) if f]

    out: list[str] = []
    out.append("# Bitacora de corridas")
    out.append("")
    out.append(
        "Cabecera de configuracion y bloque de cierre de cada log de corrida. "
        "Los logs crudos suman unos 515 MB de salida de consola y quedan fuera "
        "del control de versiones, pero estas dos partes son la trazabilidad de "
        "los experimentos: con que entorno arranco cada corrida y como termino. "
        "Se regenera con `python -I -X utf8 weap_dps/bitacora_logs.py .` desde la raiz del repo."
    )
    out.append("")
    out.append("## Series de lanzamiento")
    out.append("")
    out.append(
        "Las escribe el propio lanzador, una linea por hito. Son el registro mas "
        "fiable de que se lanzo, cuando y con que presupuesto, porque traen la "
        "fecha completa y no solo la hora. Van enteras."
    )
    out.append("")
    for p in series:
        rel = p.relative_to(REPO).as_posix()
        out.append(f"### `{rel}`")
        out.append("")
        out.append("```")
        for l in leer_lineas(p):
            l = l.lstrip("\ufeff").rstrip()
            if l:
                out.append(l)
        out.append("```")
        out.append("")

    out.append("## Logs de corrida")
    out.append("")
    out.append("| log | tamano | inicio | fin |")
    out.append("|---|---:|---|---|")
    for f in fichas:
        rel = f["ruta"].relative_to(REPO).as_posix()
        out.append(f"| `{rel}` | {f['mb']:.0f} MB | {f['inicio']} | {f['fin']} |")
    out.append("")

    for f in fichas:
        rel = f["ruta"].relative_to(REPO).as_posix()
        out.append("---")
        out.append("")
        out.append(f"## `{rel}`")
        out.append("")
        out.append(f"Log crudo de {f['mb']:.1f} MB. Arranque {f['inicio']}, "
                   f"ultima linea {f['fin']}.")
        out.append("")
        out.append("### Configuracion del entorno")
        out.append("")
        out.append("```")
        out.extend(f["config"])
        out.append("```")
        out.append("")
        if f["cierre"]:
            out.append("### Cierre")
            out.append("")
            out.append("```")
            out.extend(f["cierre"])
            out.append("```")
            out.append("")

    SALIDA.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{SALIDA}  ({SALIDA.stat().st_size/1024:.0f} KB, {len(series)} series + {len(fichas)} logs)")


if __name__ == "__main__":
    main()
