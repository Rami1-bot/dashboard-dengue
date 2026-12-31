"""Frases y formatos. Los títulos dicen la conclusión, no el tema."""
from __future__ import annotations

MINUSCULAS = {"de", "del", "la", "las", "los", "y", "el"}
# La fuente escribe los nombres sin tilde; se reponen las de departamentos y sus provincias homónimas.
TILDES = {"ANCASH": "Áncash", "APURIMAC": "Apurímac", "HUANUCO": "Huánuco", "JUNIN": "Junín",
          "SAN MARTIN": "San Martín"}


def n(x: float) -> str:
    return f"{x:,.0f}"


def pct(x: float, decimales: int = 1) -> str:
    return f"{x:.{decimales}f} %"


def nombre_propio(texto: str) -> str:
    """PIURA -> Piura; MADRE DE DIOS -> Madre de Dios."""
    if texto in TILDES:
        return TILDES[texto]
    palabras = texto.lower().split()
    return " ".join(p if (i and p in MINUSCULAS) else p.capitalize() for i, p in enumerate(palabras))


def inicial_mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def lista(elementos: list, final: str = "y") -> str:
    """[2015, 2016, 2017] -> '2015, 2016 y 2017'."""
    e = [str(x) for x in elementos]
    return e[0] if len(e) == 1 else f"{', '.join(e[:-1])} {final} {e[-1]}"


def cambio(variacion: float | None) -> str:
    """'12.3 % más' / '45.0 % menos' / '' si no hay comparación."""
    if variacion is None:
        return ""
    if abs(variacion) < 0.05:
        return "igual"
    return f"{abs(variacion):,.1f} % {'más' if variacion > 0 else 'menos'}"


def titular(r: dict, ano: int, hasta: int, ano_completo: bool, ambito: str, zona_ultima: str | None,
            resaltar: bool = False, desde: int = 1) -> str:
    """Una o dos frases con lo principal de la situación.

    Con `resaltar`, las cifras clave van entre asteriscos para que la cabecera las destaque.
    """
    m = "*" if resaltar else ""
    if desde > 1:
        ano_completo = False
        inicio = (f"En la semana {hasta} de {ano}" if desde == hasta
                  else f"Entre las semanas {desde} y {hasta} de {ano}")
    else:
        inicio = f"En {ano}" if ano_completo else f"Hasta la semana {hasta} de {ano}"
    if not r["casos"]:
        return f"No hay casos notificados en {ambito} en {'ese periodo de ' if desde > 1 else ''}{ano}."
    frase = f"{inicio} se notificaron {m}{n(r['casos'])} casos{m} en {ambito}"
    if r["casos"] == 1:
        frase = frase.replace("se notificaron", "se notificó").replace(" casos", " caso")
    c = cambio(r["variacion"])
    periodo = f"{'el mismo periodo de ' if not ano_completo else ''}{ano - 1}"
    if c == "igual":
        frase += f", igual que en {periodo}"
    elif c:
        frase += f", {m}{c}{m} que en {periodo}"
    frase += "."
    if zona_ultima:
        frase += f" La semana {hasta} cerró en zona de {zona_ultima.lower()}."
    return frase
