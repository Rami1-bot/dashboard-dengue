"""Lectura de las tablas gold. Todo queda en caché hasta que se actualicen los datos."""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from .config import DATOS

GOLD = DATOS / "gold"


def hay_datos() -> bool:
    return all((GOLD / n).exists() for n in
               ("semanal_distrito.parquet", "dim_ubigeo.parquet", "demografia_anual.parquet", "validacion.json"))


@st.cache_data(show_spinner=False)
def semanal() -> pd.DataFrame:
    """Casos por año, semana, distrito y tipo de diagnóstico, con los nombres del territorio."""
    s = pd.read_parquet(GOLD / "semanal_distrito.parquet")
    return s.merge(pd.read_parquet(GOLD / "dim_ubigeo.parquet"), on="ubigeo", how="left")


@st.cache_data(show_spinner=False)
def demografia() -> pd.DataFrame:
    return pd.read_parquet(GOLD / "demografia_anual.parquet")


@st.cache_data(show_spinner=False)
def piramide() -> pd.DataFrame | None:
    """Casos por grupo quinquenal de edad y sexo; None si las tablas son de una versión anterior."""
    ruta = GOLD / "piramide_anual.parquet"
    return pd.read_parquet(ruta) if ruta.exists() else None


@st.cache_data(show_spinner=False)
def validacion() -> dict:
    return json.loads((GOLD / "validacion.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def geo(nivel: str) -> dict:
    """Límites simplificados: 'departamentos' o 'provincias'."""
    return json.loads((DATOS / "geo" / f"{nivel}.geojson").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def poblacion() -> pd.DataFrame | None:
    """Población por año y departamento, si se agregó el archivo opcional (ver README)."""
    ruta = DATOS / "referencia" / "poblacion_departamento.csv"
    if not ruta.exists():
        return None
    p = pd.read_csv(ruta, dtype={"cod_dep": str})
    if not {"ano", "cod_dep", "poblacion"} <= set(p.columns):
        return None
    p["cod_dep"] = p["cod_dep"].str.zfill(2)
    return p[["ano", "cod_dep", "poblacion"]]


def limpiar_cache() -> None:
    st.cache_data.clear()
