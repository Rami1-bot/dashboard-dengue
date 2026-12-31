"""Calendario de semanas epidemiológicas (domingo a sábado)."""
from __future__ import annotations

import datetime as dt


def inicio_semana_1(ano: int) -> dt.date:
    """Domingo en que empieza la semana 1: la semana que contiene el 4 de enero."""
    cuatro_enero = dt.date(ano, 1, 4)
    return cuatro_enero - dt.timedelta(days=(cuatro_enero.weekday() + 1) % 7)


def semanas_del_ano(ano: int) -> int:
    """Cantidad de semanas epidemiológicas del año: 52 o 53."""
    return (inicio_semana_1(ano + 1) - inicio_semana_1(ano)).days // 7


def fecha_de_semana(ano: int, semana: int) -> dt.date:
    """Domingo en que empieza la semana indicada."""
    return inicio_semana_1(ano) + dt.timedelta(weeks=semana - 1)


def semana_de_fecha(fecha: dt.date) -> tuple[int, int]:
    """Año y semana epidemiológica a los que pertenece una fecha."""
    ano = fecha.year + 1 if fecha >= inicio_semana_1(fecha.year + 1) else fecha.year
    if fecha < inicio_semana_1(ano):
        ano -= 1
    return ano, (fecha - inicio_semana_1(ano)).days // 7 + 1
