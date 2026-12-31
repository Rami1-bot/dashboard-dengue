"""Actualización de datos: recibir un CSV nuevo, validarlo y publicar las tablas.

No depende de Streamlit: lo usan la página «Datos y método» y etl/actualizar.py.
"""
from __future__ import annotations

import json
import shutil
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from etl import pipeline

from .config import DATOS, HOSTS_PERMITIDOS, RAIZ

BRONZE = DATOS / "bronze"
ENTRANTE = BRONZE / "_entrante"


def _leer(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def estado() -> dict:
    """Qué archivo está publicado y si hay un CSV en data/bronze/ todavía sin procesar."""
    manifiesto = _leer(BRONZE / "manifiesto.json")
    csvs = sorted(BRONZE.glob("*.csv"))
    pendiente = None
    for c in csvs:
        if not manifiesto or c.name != manifiesto["archivo"] or c.stat().st_size != manifiesto["bytes"]:
            pendiente = c
    return {"manifiesto": manifiesto, "pendiente": pendiente, "historial": _leer(BRONZE / "historial.json") or []}


def guardar_subida(nombre: str, contenido) -> Path:
    """Guarda un archivo subido desde el navegador en la carpeta de entrada."""
    ENTRANTE.mkdir(parents=True, exist_ok=True)
    destino = ENTRANTE / Path(nombre).name
    with open(destino, "wb") as f:
        shutil.copyfileobj(contenido, f, length=1 << 20)
    return destino


def descargar(url: str, avance=None) -> Path:
    """Descarga el CSV desde la fuente oficial. Solo acepta https y el dominio de datos abiertos."""
    partes = urlparse(url)
    if partes.scheme != "https" or partes.hostname not in HOSTS_PERMITIDOS:
        raise ValueError("Solo se descarga por https desde datosabiertos.gob.pe.")
    nombre = Path(partes.path).name
    if not nombre.lower().endswith(".csv"):
        raise ValueError("El enlace debe apuntar a un archivo .csv.")
    ENTRANTE.mkdir(parents=True, exist_ok=True)
    destino = ENTRANTE / nombre
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (dashboard-dengue)"})
    with urllib.request.urlopen(pedido, timeout=60) as r, open(destino, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        leido = 0
        while bloque := r.read(1 << 20):
            f.write(bloque)
            leido += len(bloque)
            if avance:
                avance(leido, total)
    return destino


def comparar(antes: dict | None, despues: dict) -> dict:
    """Qué cambió entre la versión publicada y la nueva."""
    previo = (antes or {}).get("casos_por_ano", {})
    nuevo = despues["casos_por_ano"]
    cambios = [{"ano": int(a), "antes": int(previo.get(a, 0)), "ahora": int(nuevo.get(a, 0)),
                "diferencia": int(nuevo.get(a, 0)) - int(previo.get(a, 0))}
               for a in sorted(set(previo) | set(nuevo), key=int)
               if int(previo.get(a, 0)) != int(nuevo.get(a, 0))]
    return {
        "filas_antes": (antes or {}).get("filas_bronze", 0),
        "filas_ahora": despues["filas_bronze"],
        "corte_antes": (antes["ultima_semana"], antes["ultimo_ano"]) if antes else None,
        "corte_ahora": (despues["ultima_semana"], despues["ultimo_ano"]),
        "cambios_por_ano": cambios,
        "mismo_archivo": bool(antes) and antes["bronze"]["sha256"] == despues["bronze"]["sha256"],
        "coincide_con_cdc": despues["coincide_con_cdc"],
    }


def procesar(csv: Path, avisar=print) -> dict:
    """Valida y publica `csv`. Si falla una regla de calidad, lanza ErrorCalidad y no cambia nada."""
    csv = Path(csv)
    antes = _leer(DATOS / "gold" / "validacion.json")
    vigente = _leer(BRONZE / "manifiesto.json")
    if antes and vigente and pipeline.sha256(csv) == vigente["sha256"]:
        # Es el archivo ya publicado: no hay nada que rehacer.
        if csv.parent.resolve() == ENTRANTE.resolve():
            csv.unlink(missing_ok=True)
        return {"informe": antes, "comparacion": comparar(antes, antes)}
    try:
        informe = pipeline.ejecutar(csv, RAIZ, avisar=avisar)
    except pipeline.ErrorCalidad:
        if csv.parent.resolve() == ENTRANTE.resolve():      # el archivo rechazado no se conserva
            csv.unlink(missing_ok=True)
        raise

    # El CSV validado pasa a ser el bronze vigente; los anteriores se retiran.
    BRONZE.mkdir(parents=True, exist_ok=True)
    final = BRONZE / csv.name
    if csv.resolve() != final.resolve():
        shutil.move(str(csv), str(final))
    for otro in BRONZE.glob("*.csv"):
        if otro.resolve() != final.resolve():
            otro.unlink()
    if ENTRANTE.exists() and not any(ENTRANTE.iterdir()):
        ENTRANTE.rmdir()
    return {"informe": informe, "comparacion": comparar(antes, informe)}
