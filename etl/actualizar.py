"""
Descarga el CSV de la fuente y vuelve a generar las tablas.

    python etl/actualizar.py                # usa el enlace de dengue/config.py
    python etl/actualizar.py --url https://www.datosabiertos.gob.pe/sites/default/files/archivo.csv

Termina con código 0 si publicó datos y 1 si la descarga o la validación fallaron.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dengue import actualizacion  # noqa: E402
from dengue.config import URL_CSV  # noqa: E402
from etl import pipeline  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default=URL_CSV)
    args = p.parse_args()
    try:
        print(f"Descargando {args.url}")
        csv = actualizacion.descargar(args.url)
        resultado = actualizacion.procesar(csv)
    except pipeline.ErrorCalidad as e:
        sys.exit(f"ERROR de calidad: {e}. No se modificó ningún archivo.")
    except Exception as e:  # red caída, enlace cambiado, etc.
        sys.exit(f"No se pudo actualizar: {e}")
    pipeline.imprimir(resultado["informe"])
    c = resultado["comparacion"]
    if c["mismo_archivo"]:
        print("El archivo es el mismo que ya estaba publicado.")
    else:
        print(f"Filas: {c['filas_antes']:,} -> {c['filas_ahora']:,}")


if __name__ == "__main__":
    main()
