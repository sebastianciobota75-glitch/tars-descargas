"""Cuánta memoria ocupan los modelos de la voz, tal cual y preparados."""
import ctypes, json, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path


def memoria():
    class C(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("f", wintypes.DWORD)] + [(k, ctypes.c_size_t) for k in ("pico", "ws", "a", "b", "c", "d", "pag", "picopag", "priv")]
    c = C(); c.cb = ctypes.sizeof(c)
    if sys.platform != "win32":
        return "-"
    k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return f"propia {c.priv >> 20} MB, en uso {c.ws >> 20} MB, pico {c.picopag >> 20} MB"


d = Path(sys.argv[1])
from tars.voz import modelos, preparados  # noqa: E402

import numpy as np  # noqa: E402

FRASES = ["Oye Tars, abre Gmail.", "Oye Tars, escribe un correo a Laura diciendo que la reunión del lunes se pasa al martes.", "¿Qué tiempo hace mañana?"]
en = d.parent / "voz" / "lista"


def otro(modo):
    r = subprocess.run([sys.executable, "-X", "utf8", __file__, str(d), modo], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip() or r.stderr[-1500:], flush=True)


if len(sys.argv) == 2:
    modelos.descargar(d, lambda *a: None)
    otro("como antes")
    otro("sin preparar")
    otro("pico")
    preparados.PLAZO = 600
    t = time.time()
    print("dame:", bool(preparados.dame(d, preparados.ESCUCHAR, print)), round(time.time() - t, 1), "s")
    for _ in range(2):
        otro("preparados")
        otro("sin preparar")
elif sys.argv[2] == "pico":
    import tempfile

    preparados.principal(str(d), tempfile.mkdtemp())
    print("hacerlos:", memoria())
else:
    modo = sys.argv[2]
    l = {m: {k: en / f"{k}.onnx" for k in ks} for m, ks in preparados.PIEZAS.items()} if modo == "preparados" else {m: {} for m in preparados.PIEZAS}
    t = time.time()
    asr = modelos._reconocedor(d, 4) if modo == "como antes" else modelos.reconocedor(d, listos=l[preparados.ESCUCHAR])
    tts = modelos.hablante(d, listos=l[preparados.HABLAR])
    carga = time.time() - t
    lee = modelos.lectores(asr)[0]
    f = d.parent / "frases.npz"
    if not f.exists():
        import sherpa_onnx
        from scipy.signal import resample_poly

        g = sherpa_onnx.GenerationConfig()
        g.sid, g.extra = 6, {"lang": "es", "seed": "1"}
        g.num_steps, g.speed = 5, 1.0
        xs = []
        for x in FRASES:
            r = tts.generate(x, g)
            xs.append(resample_poly(np.array(r.samples), 16000, r.sample_rate).astype(np.float32))
        np.savez(f, *xs)
    xs = list(np.load(f).values())
    lee(xs[0])
    r = []
    for x in xs:
        ts = []
        for _ in range(3):
            t = time.time(); dice = lee(x); ts.append(time.time() - t)
        r.append(f"{len(x) / 16000:.1f} s en {sorted(ts)[1] * 1000:.0f} ms: {dice}")
    print(modo, "| carga", round(carga, 1), "s |", memoria(), "|", " / ".join(r))
