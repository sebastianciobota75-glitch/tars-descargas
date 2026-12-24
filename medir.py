"""Cuánta memoria ocupan los modelos de la voz, tal cual y preparados."""
import ctypes, json, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path


def memoria():
    class C(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("f", wintypes.DWORD)] + [(k, ctypes.c_size_t) for k in ("pico", "ws", "a", "b", "c", "d", "pag", "picopag", "priv")]
    c = C(); c.cb = ctypes.sizeof(c)
    k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return f"propia {c.priv >> 20} MB, en uso {c.ws >> 20} MB"


d = Path(sys.argv[1])
from tars.voz import modelos, preparados  # noqa: E402

if len(sys.argv) == 2:
    t = time.time()
    if modelos.faltan(d):
        modelos.descargar(d, lambda *a: None)
    print("modelos descargados", round(time.time() - t), "s")
    preparados.HAY, preparados.PLAZO = True, 600
    for modo in ("tal cual", "preparados"):
        if modo == "preparados":
            t = time.time()
            preparados.dame(d, preparados.ESCUCHAR, print)
            en = d.parent / "voz" / "lista"
            print("prepararlos", round(time.time() - t, 1), "s;", sum(p.stat().st_size for p in en.iterdir()) >> 20 if en.is_dir() else 0, "MB en el disco")
        for _ in range(2):
            print(subprocess.run([sys.executable, *(["-X", "utf8"]), __file__, str(d), modo], capture_output=True, text=True, encoding="utf-8").stdout.strip(), flush=True)
else:
    import numpy as np

    modo = sys.argv[2]
    en = d.parent / "voz" / "lista"
    l = {m: {k: en / f"{k}.onnx" for k in ks} for m, ks in preparados.PIEZAS.items()} if modo == "preparados" else {m: {} for m in preparados.PIEZAS}
    t = time.time()
    asr = modelos.reconocedor(d, listos=l[preparados.ESCUCHAR]) if l[preparados.ESCUCHAR] else modelos.reconocedor(d)
    tts = modelos.hablante(d, listos=l[preparados.HABLAR]) if l[preparados.HABLAR] else modelos.hablante(d)
    carga = time.time() - t
    lee = modelos.lectores(asr)[0]
    x = (np.random.default_rng(0).normal(0, 0.05, 48000)).astype(np.float32)
    lee(x); ts = []
    for _ in range(5):
        t = time.time(); lee(x); ts.append(time.time() - t)
    print(modo, "| carga", round(carga, 1), "s |", memoria(), "| leer 3 s de sonido", round(sorted(ts)[2] * 1000), "ms")
