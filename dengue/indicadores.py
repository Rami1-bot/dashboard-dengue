"""Cálculo de indicadores. Funciones puras sobre pandas: no dependen de Streamlit y tienen pruebas."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .semanas import semanas_del_ano

MEDIDAS = ["casos", "sin_alarma", "con_alarma", "graves"]


@dataclass(frozen=True)
class Filtros:
    ano: int
    cod_dep: str | None = None
    cod_prov: str | None = None
    solo_confirmados: bool = False
    semana_ini: int = 1
    semana_fin: int = 53

    @property
    def nivel(self) -> str:
        """Nivel geográfico que corresponde desglosar con este filtro."""
        if self.cod_prov:
            return "distrito"
        return "provincia" if self.cod_dep else "departamento"


CLAVE_NIVEL = {"departamento": ("cod_dep", "departamento"), "provincia": ("cod_prov", "provincia"),
               "distrito": ("ubigeo", "distrito")}


def aplicar_ambito(df: pd.DataFrame, f: Filtros) -> pd.DataFrame:
    """Filtra por territorio y tipo de diagnóstico. Conserva todos los años."""
    m = pd.Series(True, index=df.index)
    if f.cod_dep:
        m &= df["cod_dep"] == f.cod_dep
    if f.cod_prov:
        m &= df["cod_prov"] == f.cod_prov
    if f.solo_confirmados:
        m &= df["tipo_dx"] == "CONFIRMADO"
    return df[m]


def ultima_semana(df_pais: pd.DataFrame, ano: int) -> int:
    """Última semana con datos en el país para ese año (0 si no hay)."""
    s = df_pais.loc[df_pais["ano"] == ano, "semana"]
    return int(s.max()) if len(s) else 0


def serie_semanal(df: pd.DataFrame, ano: int, hasta: int, medida: str = "casos", desde: int = 1) -> pd.Series:
    """Casos por semana, de `desde` a `hasta`, con cero donde no hubo."""
    s = df.loc[df["ano"] == ano].groupby("semana")[medida].sum()
    return s.reindex(range(desde, hasta + 1), fill_value=0).astype(int)


def periodo(f: Filtros, ultima: int) -> tuple[int, int]:
    """Semanas (desde, hasta) que resultan de cruzar el filtro con la última semana con datos."""
    hasta = min(ultima, f.semana_fin)
    return min(f.semana_ini, max(hasta, 1)), hasta


def variacion(actual: float, previo: float) -> float | None:
    """Cambio porcentual; None si no hay base de comparación."""
    return None if not previo else (actual - previo) / previo * 100


def resumen(df: pd.DataFrame, ano: int, hasta: int, desde: int = 1) -> dict:
    """Totales del año (semanas `desde` a `hasta`) y comparación con las mismas semanas del año previo."""
    act = df[(df["ano"] == ano) & df["semana"].between(desde, hasta)]
    hasta_previo = min(hasta, semanas_del_ano(ano - 1))
    prev = df[(df["ano"] == ano - 1) & df["semana"].between(desde, hasta_previo)]
    r = {m: int(act[m].sum()) for m in MEDIDAS}
    serie = serie_semanal(df, ano, hasta, desde=desde) if hasta else pd.Series(dtype=int)
    r.update({
        "previo": int(prev["casos"].sum()),
        "variacion": variacion(r["casos"], int(prev["casos"].sum())),
        "confirmados": int(act.loc[act["tipo_dx"] == "CONFIRMADO", "casos"].sum()),
        "distritos": int(act.loc[act["casos"] > 0, "ubigeo"].nunique()),
        "semana_pico": int(serie.idxmax()) if r["casos"] else None,
        "casos_pico": int(serie.max()) if r["casos"] else 0,
    })
    return r


def zona(casos: float, p25: float, p50: float, p75: float) -> str:
    if casos > p75:
        return "Epidemia"
    if casos > p50:
        return "Alarma"
    if casos > p25:
        return "Seguridad"
    return "Éxito"


def anos_epidemicos(totales: dict[int, int], factor: float | None) -> list[int]:
    """Años cuyo total supera `factor` veces la mediana de los años recibidos."""
    if not factor or not totales:
        return []
    mediana = float(np.median(list(totales.values())))
    return sorted(a for a, t in totales.items() if mediana > 0 and t > factor * mediana)


def canal_endemico(df: pd.DataFrame, ano: int, hasta: int, n_anos: int = 7, minimo: int = 5,
                   anos_con_datos: list[int] | None = None, factor_epidemico: float | None = 2.0,
                   ventana: int = 10) -> pd.DataFrame | None:
    """Canal endémico por cuartiles de los `n_anos` años previos no epidémicos.

    Para cada semana se toman los casos de esa semana en los años de referencia y
    se calculan los cuartiles: hasta el cuartil 1 es zona de éxito; hasta la
    mediana, seguridad; hasta el cuartil 3, alarma; por encima, epidemia.

    De los `ventana` años previos se descartan los epidémicos (total mayor que
    `factor_epidemico` veces la mediana de esa ventana) y se usan los `n_anos`
    más recientes que quedan. Devuelve None si quedan menos de `minimo`.
    """
    disponibles = set(anos_con_datos if anos_con_datos is not None else df["ano"].unique())
    candidatos = [a for a in range(ano - ventana, ano) if a in disponibles]
    por_ano = df.groupby("ano")["casos"].sum()
    excluidos = anos_epidemicos({a: int(por_ano.get(a, 0)) for a in candidatos}, factor_epidemico)
    historia = [a for a in candidatos if a not in excluidos][-n_anos:]
    if len(historia) < minimo or hasta < 1:
        return None
    excluidos = [a for a in excluidos if a > historia[0]]
    total = semanas_del_ano(ano)
    matriz = np.full((len(historia), total), np.nan)
    for i, a in enumerate(historia):
        n = min(semanas_del_ano(a), total)
        matriz[i, :n] = serie_semanal(df, a, n).to_numpy()
        if n < total:  # el año elegido tiene semana 53 y este no: se repite su semana 52
            matriz[i, n:] = matriz[i, n - 1]
    p25, p50, p75 = np.nanpercentile(matriz, [25, 50, 75], axis=0)
    casos = serie_semanal(df, ano, hasta).reindex(range(1, total + 1)).to_numpy(dtype=float)
    c = pd.DataFrame({"semana": range(1, total + 1), "p25": p25, "p50": p50, "p75": p75, "casos": casos})
    c["zona"] = [zona(k, a, b, d) if not np.isnan(k) else None
                 for k, a, b, d in zip(c["casos"], c["p25"], c["p50"], c["p75"])]
    c.attrs["historia"] = historia
    c.attrs["excluidos"] = excluidos
    return c


def tabla_geografica(df: pd.DataFrame, ano: int, hasta: int, nivel: str, desde: int = 1) -> pd.DataFrame:
    """Una fila por territorio del nivel indicado, con totales, variación y tendencia semanal."""
    cod, nombre = CLAVE_NIVEL[nivel]
    act = df[(df["ano"] == ano) & df["semana"].between(desde, hasta)]
    hasta_previo = min(hasta, semanas_del_ano(ano - 1))
    prev = df[(df["ano"] == ano - 1) & df["semana"].between(desde, hasta_previo)]
    t = act.groupby([cod, nombre], as_index=False)[MEDIDAS].sum()
    t = t.merge(prev.groupby(cod)["casos"].sum().rename("previo"), on=cod, how="left")
    t["previo"] = t["previo"].fillna(0).astype(int)
    total = t["casos"].sum()
    t["pct_total"] = t["casos"] / total * 100 if total else 0.0
    t["variacion"] = [variacion(a, p) for a, p in zip(t["casos"], t["previo"])]
    t["variacion"] = t["variacion"].astype(float)
    t["pct_alarma_grave"] = (t["con_alarma"] + t["graves"]) / t["casos"].where(t["casos"] > 0) * 100
    sem = (act.groupby([cod, "semana"])["casos"].sum().unstack(fill_value=0)
           .reindex(columns=range(desde, hasta + 1), fill_value=0))
    t["tendencia"] = t[cod].map(lambda c: sem.loc[c].tolist() if c in sem.index else [0] * (hasta - desde + 1))
    return (t.rename(columns={cod: "codigo", nombre: "nombre"})
            .sort_values("casos", ascending=False).reset_index(drop=True))


def con_medida(df: pd.DataFrame, medida: str) -> pd.DataFrame:
    """Copia de `df` en la que «casos» pasa a ser la medida elegida (casos, con_alarma o graves)."""
    return df if medida == "casos" else df.assign(casos=df[medida])


def casos_por_ano(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("ano", as_index=False)[MEDIDAS].sum()


def matriz_ano_semana(df: pd.DataFrame) -> pd.DataFrame:
    """Años en filas, semanas 1 a 53 en columnas. Vacío donde la semana no existe en ese año."""
    m = df.groupby(["ano", "semana"])["casos"].sum().unstack()
    m = m.reindex(columns=range(1, 54))
    for a in m.index:
        n = max(semanas_del_ano(int(a)), int(df.loc[df["ano"] == a, "semana"].max()))
        m.loc[a, [w for w in m.columns if w <= n]] = m.loc[a, [w for w in m.columns if w <= n]].fillna(0)
    return m


def clasificar(valor: float, cortes: list[float]) -> int:
    """Índice de clase: 0 = sin casos; 1..n según los cortes (límites inferiores)."""
    if not valor or valor < cortes[0]:
        return 0
    return int(np.searchsorted(cortes, valor, side="right"))
