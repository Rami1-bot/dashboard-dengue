"""
Proceso de datos de dengue: bronze -> silver -> gold.

Fuente: «Vigilancia Epidemiológica de dengue», CDC-MINSA, Plataforma Nacional
de Datos Abiertos (https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiológica-de-dengue).

  bronze  CSV original tal como se descargó. Nunca se modifica; solo se registra
          su huella (SHA-256) en data/bronze/manifiesto.json.
  silver  Un registro por caso notificado, con tipos y nombres corregidos.
          NO se eliminan duplicados: dos filas iguales son dos personas.
  gold    Tablas agregadas que lee el dashboard.

Uso:
    python etl/pipeline.py                 # toma el único CSV de data/bronze/
    python etl/pipeline.py --csv ruta.csv  # o un CSV específico
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from dengue.semanas import fecha_de_semana, semanas_del_ano  # noqa: E402

FUENTE = "https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiológica-de-dengue"
LICENCIA = "Open Data Commons Attribution License"

COLUMNAS = ["departamento", "provincia", "distrito", "localidad", "enfermedad", "ano", "semana",
            "diagnostic", "tipo_dx", "diresa", "ubigeo", "localcod", "edad", "tipo_edad", "sexo"]

CLASIFICACION = {  # CIE-10 -> forma clínica
    "A97.0": "SIN SIGNOS DE ALARMA",
    "A97.1": "CON SIGNOS DE ALARMA",
    "A97.2": "GRAVE",
}
TIPO_DX = {"C": "CONFIRMADO", "P": "PROBABLE", "S": "SOSPECHOSO"}

# Etapas de vida que usa el MINSA: (edad mínima en años, nombre)
CURSO_VIDA = [(0, "Niño (0 a 11)"), (12, "Adolescente (12 a 17)"), (18, "Joven (18 a 29)"),
              (30, "Adulto (30 a 59)"), (60, "Adulto mayor (60 o más)")]

# Totales publicados por el CDC-MINSA, para comprobar que no se pierden casos.
# 2020-2024: presentación «Situación epidemiológica de dengue, SE 24-2025».
# 2025 hasta la SE 33: Sala situacional de dengue, SE 33-2026.
# Los datos son provisionales: una versión más reciente del archivo puede traer cifras revisadas.
OFICIAL_ANUAL = {2020: 47_932, 2021: 44_791, 2022: 63_217, 2023: 256_641, 2024: 271_531}
OFICIAL_PARCIAL = {(2025, 33): 30_587}


class ErrorCalidad(Exception):
    """El archivo no cumple una regla de calidad; no se publica nada."""


def exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise ErrorCalidad(mensaje)


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


# -------------------------------------------------------------------- silver
def construir_silver(csv: Path, filas_por_bloque: int = 200_000) -> pd.DataFrame:
    """Lee el CSV por bloques (para no cargar todo el texto en memoria) y lo limpia."""
    bloques = []
    try:
        for b in pd.read_csv(csv, dtype=str, keep_default_na=False, encoding="utf-8", chunksize=filas_por_bloque):
            bloques.append(_limpiar(b.reset_index(drop=True)))
    except UnicodeDecodeError as e:
        raise ErrorCalidad("el archivo no está en UTF-8; ¿es el CSV original de la fuente?") from e
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        raise ErrorCalidad(f"el archivo no se puede leer como CSV: {e}") from e
    exigir(bool(bloques), "el archivo no tiene filas")
    s = pd.concat(bloques, ignore_index=True)
    for col in ("departamento", "provincia", "distrito"):
        s[col] = s[col].astype("category")
    return s


def _limpiar(b: pd.DataFrame) -> pd.DataFrame:
    exigir(list(b.columns) == COLUMNAS,
           "las columnas no son las de la fuente. Se esperaba: " + ", ".join(COLUMNAS))

    s = pd.DataFrame(index=b.index)
    exigir(b["ano"].str.fullmatch(r"\d{4}").all() and b["semana"].str.fullmatch(r"\d{1,2}").all(),
           "hay años o semanas que no son números")
    s["ano"] = b["ano"].astype("int16")
    s["semana"] = b["semana"].astype("int8")
    exigir(s["semana"].between(1, 53).all(), "hay semanas fuera de 1 a 53")

    # Fecha de inicio (domingo) de cada semana epidemiológica: permite series continuas.
    pares = s[["ano", "semana"]].drop_duplicates()
    pares["fecha_semana"] = [fecha_de_semana(int(a), int(w)) for a, w in zip(pares["ano"], pares["semana"])]
    s = s.merge(pares, on=["ano", "semana"], how="left")
    s["fecha_semana"] = pd.to_datetime(s["fecha_semana"])

    # Geografía: el ubigeo (INEI) es la llave confiable; los nombres traen la Ñ dañada (U+FFFD).
    exigir(b["ubigeo"].str.fullmatch(r"\d{6}").all(), "hay ubigeos que no tienen 6 dígitos")
    s["ubigeo"] = b["ubigeo"]
    s["cod_dep"] = b["ubigeo"].str[:2]
    s["cod_prov"] = b["ubigeo"].str[:4]
    for col in ("departamento", "provincia", "distrito"):
        s[col] = b[col].str.strip().str.replace("\ufffd", "Ñ", regex=False)
        exigir(s[col].str.fullmatch(r"[A-ZÑÁÉÍÓÚÜ0-9 .'\-]+").all(), f"quedan caracteres extraños en {col}")
    s["localidad"] = (b["localidad"].str.strip().str.replace("\ufffd", "Ñ", regex=False)
                      .replace({"": pd.NA, "NULL": pd.NA}))

    # Forma clínica y tipo de diagnóstico.
    exigir(b["diagnostic"].isin(CLASIFICACION).all(), "hay códigos CIE-10 no previstos")
    exigir(b["tipo_dx"].isin(TIPO_DX).all(), "hay tipos de diagnóstico no previstos")
    s["cie10"] = b["diagnostic"]
    s["clasificacion"] = pd.Categorical(b["diagnostic"].map(CLASIFICACION),
                                        categories=list(CLASIFICACION.values()), ordered=True)
    s["caso_grave"] = (b["diagnostic"] == "A97.2").astype("int8")
    s["tipo_dx"] = pd.Categorical(b["tipo_dx"].map(TIPO_DX), categories=list(TIPO_DX.values()))
    s["diresa"] = b["diresa"].replace({"": pd.NA})

    # Edad: viene en años (A), meses (M) o días (D). Se lleva a años; lo imposible queda vacío.
    edad = pd.to_numeric(b["edad"], errors="coerce")
    divisor = b["tipo_edad"].map({"A": 1.0, "M": 12.0, "D": 365.25})
    anios = (edad / divisor).where((edad >= 0) & (edad / divisor <= 120))
    s["edad_anios"] = anios.round(2).astype("float32")
    cortes = [c for c, _ in CURSO_VIDA] + [200]
    s["curso_vida"] = pd.cut(anios, bins=cortes, right=False, labels=[n for _, n in CURSO_VIDA])
    exigir(b["sexo"].isin(["F", "M"]).all(), "hay valores de sexo no previstos")
    s["sexo"] = pd.Categorical(b["sexo"], categories=["F", "M"])
    exigir(len(s) == len(b), "la limpieza cambió la cantidad de filas")
    return s


# ---------------------------------------------------------------------- gold
def construir_gold(s: pd.DataFrame) -> dict[str, pd.DataFrame]:
    dim = (s[["ubigeo", "cod_dep", "cod_prov", "departamento", "provincia", "distrito"]]
           .astype(str).drop_duplicates().sort_values("ubigeo").reset_index(drop=True))
    exigir(dim["ubigeo"].is_unique, "un ubigeo aparece con más de un nombre")

    marcas = pd.DataFrame({
        "ano": s["ano"], "semana": s["semana"], "fecha_semana": s["fecha_semana"],
        "ubigeo": s["ubigeo"], "tipo_dx": s["tipo_dx"].astype(str),
        "casos": 1,
        "sin_alarma": (s["cie10"] == "A97.0").astype(int),
        "con_alarma": (s["cie10"] == "A97.1").astype(int),
        "graves": s["caso_grave"].astype(int),
    })
    claves = ["ano", "semana", "fecha_semana", "ubigeo", "tipo_dx"]
    semanal = marcas.groupby(claves, as_index=False).sum().sort_values(claves).reset_index(drop=True)
    medidas = ["casos", "sin_alarma", "con_alarma", "graves"]
    semanal[medidas] = semanal[medidas].astype("int32")

    demo = pd.DataFrame({
        "ano": s["ano"], "cod_dep": s["cod_dep"], "departamento": s["departamento"].astype(str),
        "tipo_dx": s["tipo_dx"].astype(str), "sexo": s["sexo"].astype(str),
        "curso_vida": s["curso_vida"].cat.add_categories("Sin dato").fillna("Sin dato").astype(str),
        "casos": 1, "con_alarma": (s["cie10"] == "A97.1").astype(int), "graves": s["caso_grave"].astype(int),
    })
    demografia = (demo.groupby(["ano", "cod_dep", "departamento", "tipo_dx", "sexo", "curso_vida"], as_index=False)
                  [["casos", "con_alarma", "graves"]].sum())
    # Pirámide: grupos quinquenales de edad (0-4 ... 75-79, 80 o más) por sexo.
    cortes = list(range(0, 85, 5)) + [200]
    etiquetas = [f"{a} a {a + 4}" for a in range(0, 80, 5)] + ["80 o más"]
    grupo = pd.cut(s["edad_anios"], bins=cortes, right=False, labels=etiquetas)
    pir = pd.DataFrame({
        "ano": s["ano"], "cod_dep": s["cod_dep"], "tipo_dx": s["tipo_dx"].astype(str),
        "sexo": s["sexo"].astype(str), "grupo_edad": grupo.cat.add_categories("Sin dato").fillna("Sin dato").astype(str),
        "casos": 1,
    })
    piramide = pir.groupby(["ano", "cod_dep", "tipo_dx", "sexo", "grupo_edad"], as_index=False)["casos"].sum()
    return {"dim_ubigeo": dim, "semanal_distrito": semanal, "demografia_anual": demografia,
            "piramide_anual": piramide}


# ---------------------------------------------------------------- validación
def validar(s: pd.DataFrame, gold: dict[str, pd.DataFrame]) -> dict:
    filas = len(s)
    exigir(int(gold["semanal_distrito"]["casos"].sum()) == filas, "gold semanal no suma lo mismo que bronze")
    exigir(int(gold["demografia_anual"]["casos"].sum()) == filas, "gold demografía no suma lo mismo que bronze")
    exigir(int(gold["piramide_anual"]["casos"].sum()) == filas, "gold pirámide no suma lo mismo que bronze")

    por_ano = s.groupby("ano").size()
    comparacion = [{"periodo": str(a), "oficial_cdc": o, "este_proceso": int(por_ano.get(a, 0))}
                   for a, o in OFICIAL_ANUAL.items()]
    for (ano, sem), oficial in OFICIAL_PARCIAL.items():
        n = int(((s["ano"] == ano) & (s["semana"] <= sem)).sum())
        comparacion.append({"periodo": f"{ano} hasta la SE {sem}", "oficial_cdc": oficial, "este_proceso": n})
    for fila in comparacion:
        fila["diferencia"] = fila["este_proceso"] - fila["oficial_cdc"]

    ultimo = int(s["ano"].max())
    ultima_semana = int(s.loc[s["ano"] == ultimo, "semana"].max())
    return {
        "filas_bronze": filas,
        "filas_silver": filas,
        "casos_en_gold": int(gold["semanal_distrito"]["casos"].sum()),
        "primer_ano": int(s["ano"].min()),
        "ultimo_ano": ultimo,
        "ultima_semana": ultima_semana,
        "ultima_fecha_semana": fecha_de_semana(ultimo, ultima_semana).isoformat(),
        "comparacion_con_cdc": comparacion,
        "coincide_con_cdc": all(f["diferencia"] == 0 for f in comparacion),
        "edades_sin_dato_o_imposibles": int(s["edad_anios"].isna().sum()),
        "localidad_sin_dato": int(s["localidad"].isna().sum()),
        "semanas_fuera_de_calendario": {str(int(a)): int(m) for a, m in s.groupby("ano")["semana"].max().items()
                                        if m > semanas_del_ano(int(a))},
        "casos_por_ano": {str(int(a)): int(n) for a, n in por_ano.items()},
    }


# ------------------------------------------------------------------ ejecutar
def ejecutar(csv: Path, raiz: Path = RAIZ, avisar=print) -> dict:
    """Procesa `csv` y escribe silver, gold y el manifiesto dentro de `raiz`/data.

    Si alguna regla de calidad falla lanza ErrorCalidad antes de escribir nada.
    Devuelve el informe de validación.
    """
    csv = Path(csv)
    bronze, silver, gold_dir = raiz / "data" / "bronze", raiz / "data" / "silver", raiz / "data" / "gold"

    avisar(f"[bronze] {csv.name}")
    manifiesto = {
        "archivo": csv.name,
        "sha256": sha256(csv),
        "bytes": csv.stat().st_size,
        "fuente": FUENTE,
        "licencia": LICENCIA,
        "procesado_el": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
    }

    avisar("[silver] limpiando (sin eliminar duplicados)")
    s = construir_silver(csv)
    with open(csv, "rb") as f:
        lineas = sum(bloque.count(b"\n") for bloque in iter(lambda: f.read(1 << 20), b""))
    manifiesto["filas"] = len(s)
    manifiesto["lineas_de_datos"] = lineas - 1      # conteo independiente; difiere solo si hay saltos de línea en un campo

    avisar("[gold]   agregando")
    gold = construir_gold(s)
    informe = validar(s, gold)
    informe["bronze"] = manifiesto

    # Recién aquí, con todo comprobado, se escribe.
    for carpeta in (bronze, silver, gold_dir):
        carpeta.mkdir(parents=True, exist_ok=True)
    s.to_parquet(silver / "casos.parquet", index=False)
    for nombre, tabla in gold.items():
        tabla.to_parquet(gold_dir / f"{nombre}.parquet", index=False)
    (gold_dir / "validacion.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    (bronze / "manifiesto.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding="utf-8")

    historial = bronze / "historial.json"
    previo = json.loads(historial.read_text(encoding="utf-8")) if historial.exists() else []
    if not previo or previo[-1].get("sha256") != manifiesto["sha256"]:
        previo.append({**manifiesto, "ultimo_ano": informe["ultimo_ano"], "ultima_semana": informe["ultima_semana"]})
        historial.write_text(json.dumps(previo, ensure_ascii=False, indent=2), encoding="utf-8")
    return informe


def imprimir(informe: dict) -> None:
    print(f"\nFilas: bronze {informe['filas_bronze']:,} = silver {informe['filas_silver']:,} "
          f"= gold {informe['casos_en_gold']:,}")
    print(f"Periodo: {informe['primer_ano']} a la SE {informe['ultima_semana']} de {informe['ultimo_ano']}")
    print(f"{'Periodo':<22}{'CDC':>10}{'Proceso':>10}{'Dif.':>7}")
    for f in informe["comparacion_con_cdc"]:
        print(f"{f['periodo']:<22}{f['oficial_cdc']:>10,}{f['este_proceso']:>10,}{f['diferencia']:>7}")
    if not informe["coincide_con_cdc"]:
        print("AVISO: los totales no coinciden con las cifras de referencia del CDC. Los datos son "
              "provisionales y una versión más reciente puede traer revisiones; conviene revisarlo.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", type=Path, help="CSV original (por defecto, el único que haya en data/bronze/)")
    args = p.parse_args()

    csv = args.csv
    if csv is None:
        candidatos = sorted((RAIZ / "data" / "bronze").glob("*.csv"))
        if len(candidatos) != 1:
            sys.exit(f"Debe haber un solo CSV en data/bronze/ o indicarse con --csv (hay {len(candidatos)}).")
        csv = candidatos[0]
    try:
        imprimir(ejecutar(csv))
    except ErrorCalidad as e:
        sys.exit(f"ERROR de calidad: {e}. No se modificó ningún archivo.")


if __name__ == "__main__":
    main()
