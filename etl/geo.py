"""
Convierte los límites del INEI (GeoPackage) en GeoJSON livianos para el dashboard.

Se ejecuta una sola vez, o cuando cambien los límites. Necesita geopandas, que el
dashboard no usa:

    pip install geopandas
    python etl/geo.py --departamentos DEPARTAMENTO.gpkg --provincias PROVINCIA.gpkg

Salida: data/geo/departamentos.geojson y data/geo/provincias.geojson. Cada
polígono lleva como `id` su código INEI (2 dígitos el departamento, 4 la provincia).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
from shapely import set_precision

SALIDA = Path(__file__).resolve().parent.parent / "data" / "geo"


def convertir(gdf: gpd.GeoDataFrame, codigo, nombre: str, tolerancia: float, destino: Path) -> None:
    gdf = gdf.to_crs(epsg=4326)
    geometria = gdf.geometry.simplify(tolerancia, preserve_topology=True)
    geometria = geometria.apply(lambda g: set_precision(g, 0.001)).buffer(0)
    features = []
    for cod, nom, geom in zip(codigo, gdf[nombre], geometria):
        features.append({"type": "Feature", "id": cod, "properties": {"codigo": cod, "nombre": nom},
                         "geometry": json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"]})
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                  ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{destino.name}: {len(features)} polígonos, {destino.stat().st_size / 1024:.0f} KB")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--departamentos", type=Path, required=True)
    p.add_argument("--provincias", type=Path, required=True)
    args = p.parse_args()

    dep = gpd.read_file(args.departamentos)
    convertir(dep, dep["ccdd"], "nombdep", 0.01, SALIDA / "departamentos.geojson")
    prov = gpd.read_file(args.provincias)
    convertir(prov, prov["ccdd"] + prov["ccpp"], "nombprov", 0.005, SALIDA / "provincias.geojson")


if __name__ == "__main__":
    main()
