"""Prueba en un Windows de verdad que TARS se pone al día solo, con la copia instalada y sin salir del equipo. Hace falta una construida con
TARS_ORIGEN=http://127.0.0.1:47811 y una clave de prueba.

  python pruebas/actualiza_real.py <carpeta de TARS> <clave de prueba> <versión> [--rota]

Hace esa versión a partir de la instalada, la firma, la sirve y espera a ver qué pasa. «--rota»: se abre, pero su núcleo no arranca.
TARS tarda en mirarlo tres minutos desde que se abre, y espera a llevar diez sin que nadie le hable.
"""

import functools
import hashlib
import http.server
import json
import sys
import tarfile
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from tars.actualiza import NUCLEO, SUYO, VENTANA  # noqa: E402
from tars.firma import firma  # noqa: E402

programa, clave, version, rota = Path(sys.argv[1]), bytes.fromhex(Path(sys.argv[2]).read_text().strip()), int(sys.argv[3]), "--rota" in sys.argv
d = programa / "actualiza"


def ahora() -> int:
    return json.loads((programa / NUCLEO / SUYO).read_text("utf-8"))["version"]


with tempfile.TemporaryDirectory() as web:
    web = Path(web)
    suyo = web / "suyo"
    suyo.write_text(json.dumps(json.loads((programa / NUCLEO / SUYO).read_text("utf-8")) | {"version": version}))
    roto = web / "roto"
    roto.write_text("esto no arranca")
    with tarfile.open(web / "t.tar.xz", "w:xz", preset=0) as t:
        t.add(programa / NUCLEO, NUCLEO, filter=lambda x: None if x.name in {f"{NUCLEO}/{SUYO}", *([f"{NUCLEO}/arranque.py"] if rota else [])} else x)
        t.add(suyo, f"{NUCLEO}/{SUYO}")
        if rota:
            t.add(roto, f"{NUCLEO}/arranque.py")
        t.add(programa / VENTANA, VENTANA)
    b = (web / "t.tar.xz").read_bytes()
    datos = json.dumps({"version": version, "archivo": "t.tar.xz", "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    (web / "tars.json").write_text(json.dumps({"datos": datos, "firma": firma(clave, datos.encode()).hex()}))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 47811), functools.partial(http.server.SimpleHTTPRequestHandler, directory=web))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    era, empieza = ahora(), time.time()
    print(f"Instalada, la {era}. Sirvo la {version}{', rota' if rota else ''} ({len(b) >> 20} MB). {time.strftime('%H:%M:%S')}", flush=True)
    while time.time() - empieza < 45 * 60:
        time.sleep(5)
        try:
            u = json.loads((d / "ultima.json").read_text())
        except (OSError, ValueError):
            continue
        if u["version"] == version and u["cuando"] > empieza:
            break
    else:
        sys.exit("En 45 minutos no la ha cambiado.")
    time.sleep(20)
    queda = [str(x.relative_to(programa)) for x in (programa / ".anterior", d / "nueva", d / "guarda", d / "cambiando.json", *d.glob("fallida-*")) if x.exists()]
    print(f"{time.strftime('%H:%M:%S')} {u['que']}. Ahora está la {ahora()}. Restos: {queda or 'ninguno'}.")
    bien = (u["que"], ahora()) == (("ha vuelto la anterior", era) if rota else ("al día", version)) and not queda
    print("BIEN" if bien else "MAL")
    sys.exit(not bien)
