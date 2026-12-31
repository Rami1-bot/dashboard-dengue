"""Iconos e ilustraciones en SVG, dibujados para este tablero.

Van incrustados en la página como imágenes SVG en base64: no se descarga ninguna
fuente ni librería de iconos. (Streamlit descarta las etiquetas <svg> sueltas en
st.html, por eso se envían dentro de un <img>.)
"""
from __future__ import annotations

import base64

# Trazos sobre una cuadrícula de 24 x 24, línea redondeada.
TRAZOS = {
    "casos": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.6 2.7-6 6-6s6 2.4 6 6"/>'
             '<circle cx="17.5" cy="9" r="2.4"/><path d="M16.5 14.2c2.7.2 4.5 2.2 4.5 5"/>',
    "alarma": '<path d="M12 3.5 21.5 20h-19Z"/><path d="M12 10v4.5"/><circle cx="12" cy="17.3" r=".6" fill="currentColor"/>',
    "grave": '<path d="M2.5 12h4l2-5 3.5 10 2.5-7 1.5 2h5.5"/>',
    "confirmado": '<circle cx="12" cy="12" r="8.5"/><path d="m8 12.3 2.8 2.8L16.2 9.5"/>',
    "pico": '<path d="M3 19 9.5 8l4 6 2.5-3.5L21 19Z"/><path d="M9.5 8V4.5h3.2"/>',
    "distrito": '<path d="M12 21s-6.5-5.9-6.5-10.8A6.5 6.5 0 0 1 12 3.7a6.5 6.5 0 0 1 6.5 6.5C18.5 15.1 12 21 12 21Z"/>'
                '<circle cx="12" cy="10.2" r="2.3"/>',
    "canal": '<path d="M3 20V4"/><path d="M3 20h18"/><path d="M4 16c3-1 4-7 7-7s3.5 5 6 5 2.5-2 4-2.5"/>',
    "mapa": '<path d="m3.5 6.5 5.5-2 6 2 5.5-2v13l-5.5 2-6-2-5.5 2Z"/><path d="M9 4.5v13"/><path d="M15 6.5v13"/>',
    "tabla": '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><path d="M3.5 9.5h17"/><path d="M3.5 14.5h17"/><path d="M9.5 9.5v10"/>',
    "ranking": '<path d="M4 6h10"/><path d="M4 12h16"/><path d="M4 18h7"/>',
    "formas": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12l6 6"/>',
    "calendario": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17"/><path d="M8 3v4"/><path d="M16 3v4"/>',
    "tendencia": '<path d="M3 17 9 11l4 4 8-8"/><path d="M15.5 7H21v5.5"/>',
    "acumulado": '<path d="M3 20h18"/><path d="M4 18c5 0 6-3 8.5-7S17 5 20 4.5"/>',
    "variacion": '<path d="M12 3v18"/><path d="M7 8h5"/><path d="M12 12h6"/><path d="M5 16h7"/>',
    "calor": '<rect x="3.5" y="3.5" width="7" height="7" rx="1"/><rect x="13.5" y="3.5" width="7" height="7" rx="1"/>'
             '<rect x="3.5" y="13.5" width="7" height="7" rx="1"/><rect x="13.5" y="13.5" width="7" height="7" rx="1"/>',
    "pelicula": '<circle cx="12" cy="12" r="8.5"/><path d="m10 8.5 5.5 3.5L10 15.5Z"/>',
    "extension": '<circle cx="12" cy="12" r="2.5"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="9.3"/>',
    "lectura": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><circle cx="12" cy="7.8" r=".6" fill="currentColor"/>',
    "edad": '<path d="M12 3v18"/><path d="M12 6H6"/><path d="M12 6h4"/><path d="M12 10H4"/><path d="M12 10h7"/>'
            '<path d="M12 14H5"/><path d="M12 14h8"/><path d="M12 18H8"/><path d="M12 18h4"/>',
    "datos": '<ellipse cx="12" cy="6" rx="7.5" ry="2.8"/><path d="M4.5 6v6c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8V6"/>'
             '<path d="M4.5 12v6c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-6"/>',
    "validacion": '<path d="M12 3 4.5 6v5.5c0 4.5 3 8 7.5 9.5 4.5-1.5 7.5-5 7.5-9.5V6Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "actualizar": '<path d="M20 11a8 8 0 0 0-14.5-4"/><path d="M5 3v4.5h4.5"/><path d="M4 13a8 8 0 0 0 14.5 4"/><path d="M19 21v-4.5h-4.5"/>',
    "metodo": '<path d="M5 4.5h10.5a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3Z"/><path d="M9 9h6"/><path d="M9 13h6"/>',
    "limites": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5"/><circle cx="12" cy="16.3" r=".6" fill="currentColor"/>',
    "descarga": '<path d="M12 4v11"/><path d="m7.5 11 4.5 4.5 4.5-4.5"/><path d="M4.5 19.5h15"/>',
    "capas": '<path d="m12 3.5 9 4.5-9 4.5-9-4.5Z"/><path d="m3 12.5 9 4.5 9-4.5"/><path d="m3 16.5 9 4.5 9-4.5"/>',
    "situacion": '<path d="M3 12h4l2-6 4 12 2-6h6"/>',
    "filtro": '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8Z"/>',
}


def _img(svg: str, clase: str, estilo: str = "") -> str:
    datos = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{clase}" alt="" src="data:image/svg+xml;base64,{datos}"{estilo}>'


def icono(nombre: str, tam: int = 18, color: str = "#1d6fe0", clase: str = "ico") -> str:
    """Icono del juego TRAZOS, del tamaño y color indicados."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
           f'{TRAZOS.get(nombre, "").replace("currentColor", color)}</svg>')
    return _img(svg, clase, f' width="{tam}" height="{tam}"')


def mosquito(color: str = "#8ec5ff", clase: str = "mosquito") -> str:
    """Ilustración de un zancudo, para la cabecera y la barra lateral."""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 170" fill="none">
  <g stroke="{color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="3">
    <ellipse cx="78" cy="52" rx="46" ry="15" transform="rotate(-24 78 52)" fill="{color}" fill-opacity=".16"/>
    <ellipse cx="96" cy="40" rx="44" ry="13" transform="rotate(-8 96 40)" fill="{color}" fill-opacity=".10"/>
    <path d="M120 82c-22 10-52 26-84 44" stroke-width="13"/>
    <path d="M52 117l-6 3M68 108l-6 3M84 100l-6 3M100 92l-6 3" stroke="#0a1f44" stroke-width="2" stroke-opacity=".45"/>
    <circle cx="132" cy="76" r="15" fill="{color}" stroke="none"/>
    <circle cx="154" cy="66" r="8.5" fill="{color}" stroke="none"/>
    <path d="M161 68l36 26" stroke-width="2.5"/>
    <path d="M158 60c8-10 16-14 26-15M156 58c4-10 10-17 19-21" stroke-width="2"/>
    <path d="M128 88l-10 30 14 34M136 90l8 30-6 36M142 86l26 22 20 30" stroke-width="2.5"/>
    <path d="M124 86l-30 20-26 40M122 70l-34-6M126 66l-22-22" stroke-width="2.5" stroke-opacity=".8"/>
  </g>
</svg>'''
    return _img(svg, clase)


def chispa(valores: list[float], color: str = "#1d6fe0", ancho: int = 132, alto: int = 30,
           clase: str = "chispa") -> str:
    """Mini-curva (sparkline) con área, para las tarjetas de indicadores."""
    v = [float(x) for x in valores if x == x]
    if len(v) < 2 or max(v) <= 0:
        return ""
    tope, paso = max(v), ancho / (len(v) - 1)
    puntos = [(i * paso, alto - 2 - (x / tope) * (alto - 5)) for i, x in enumerate(v)]
    linea = " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" preserveAspectRatio="none">'
           f'<polygon points="0,{alto} {linea} {ancho},{alto}" fill="{color}" fill-opacity=".16"/>'
           f'<polyline points="{linea}" fill="none" stroke="{color}" stroke-width="1.8" '
           f'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>')
    return _img(svg, clase)


# ------------------------------------------------------------------ logotipo, muñequitos y escenas
def _zancudo(cx: float, cy: float, escala: float, cuerpo: str, alas: str, rayas: str) -> str:
    """Zancudo visto desde arriba, simétrico, con el abdomen rayado del Aedes. Centro en (cx, cy)."""
    return f'''<g transform="translate({cx} {cy}) scale({escala}) translate(-32 -30)">
  <ellipse cx="21" cy="29" rx="13" ry="5.6" transform="rotate(-34 21 29)" fill="{alas}"/>
  <ellipse cx="43" cy="29" rx="13" ry="5.6" transform="rotate(34 43 29)" fill="{alas}"/>
  <g fill="none" stroke="{cuerpo}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 26 19 18l-6 2M34 26l11-8 6 2M30 31 17 39l-3 9M34 31l13 8 3 9M30 29H16M34 29h14"/>
    <path d="M32 15V6" stroke-width="2.2"/><path d="M30.6 16.2Q27 11 24.5 9.5M33.4 16.2Q37 11 39.5 9.5" stroke-width="1.5"/>
  </g>
  <rect x="28.4" y="30" width="7.2" height="23" rx="3.6" fill="{cuerpo}"/>
  <path d="M28.8 36.5h6.4M28.8 41.5h6.4M28.8 46.5h6.4" stroke="{rayas}" stroke-width="1.7"/>
  <circle cx="32" cy="27" r="5.6" fill="{cuerpo}"/><circle cx="32" cy="18.6" r="3.7" fill="{cuerpo}"/>
</g>'''


def logo(tam: int = 52, clase: str = "logo") -> str:
    """Logotipo del tablero: zancudo dentro de una insignia blanca."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           f'<rect x="2" y="2" width="60" height="60" rx="16" fill="#ffffff"/>'
           f'{_zancudo(32, 31, 0.92, "#0a1f44", "#8ec5ff", "#ffffff")}</svg>')
    return _img(svg, clase, f' width="{tam}" height="{tam}"')


def _mini(x: float, y: float, alto: float, color: str) -> str:
    """Figura mínima (cabeza y cuerpo) para el pictograma de cien. (x, y) es su esquina superior izquierda."""
    e = alto / 40
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({e:.3f})">'
            f'<path d="M4 22a8 8 0 0 1 16 0v14a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4Z" fill="{color}"/>'
            f'<circle cx="12" cy="7" r="6" fill="{color}"/></g>')


# Movimiento de los personajes. Va dentro de cada SVG y se apaga si el sistema pide menos animación.
_MOVIMIENTO = """<style>
.sup{animation:bot 2.8s ease-in-out infinite}
.ojo{transform-box:fill-box;transform-origin:center;animation:par 4.2s infinite}
.saludo{transform-box:fill-box;transform-origin:0% 100%;animation:sal 1.3s ease-in-out infinite}
.ala{transform-box:fill-box;transform-origin:center;animation:ale .22s ease-in-out infinite alternate}
.vuelo{animation:vue 3.4s ease-in-out infinite}
.brillo{animation:bri 2.4s ease-in-out infinite}
@keyframes bot{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.8px)}}
@keyframes par{0%,91%,100%{transform:scaleY(1)}95%{transform:scaleY(.12)}}
@keyframes sal{0%,100%{transform:rotate(-7deg)}50%{transform:rotate(13deg)}}
@keyframes ale{from{transform:scaleY(1)}to{transform:scaleY(.62)}}
@keyframes vue{0%,100%{transform:translate(0,0)}50%{transform:translate(-3px,-5px)}}
@keyframes bri{0%,100%{opacity:.35}50%{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

# Proporciones por tipo: radio de la cabeza, alto del torso y de las piernas, y peinado.
_TIPOS = {
    "nino":        {"r": 14.0, "torso": 23, "piernas": 13, "pelo": "corto"},
    "adolescente": {"r": 13.2, "torso": 27, "piernas": 19, "pelo": "cola"},
    "joven":       {"r": 12.6, "torso": 30, "piernas": 23, "pelo": "corto"},
    "adulto":      {"r": 12.4, "torso": 32, "piernas": 25, "pelo": "largo"},
    "mayor":       {"r": 12.4, "torso": 30, "piernas": 22, "pelo": "cana"},
    "mujer":       {"r": 12.4, "torso": 32, "piernas": 25, "pelo": "largo"},
    "hombre":      {"r": 12.4, "torso": 32, "piernas": 25, "pelo": "corto"},
    "sanitario":   {"r": 12.6, "torso": 32, "piernas": 24, "pelo": "mono"},
}
PIELES = ["#f3c9a5", "#dba678", "#c08a5c"]
_TINTA_CARA = "#1f2a44"


def _personaje(tipo: str, ropa: str, piel: str = PIELES[0], pelo: str = "#2b2230", saluda: bool = False,
               retraso: float = 0.0, extra: str = "", detalle: str = "#1d6fe0") -> tuple[str, float]:
    """Personaje de cuerpo entero, de frente, en una caja de 64 de ancho. Devuelve (svg interior, alto)."""
    f = _TIPOS[tipo]
    r, cx = f["r"], 32.0
    cy = r + 5
    y0 = cy + r + 1                    # hombros
    y1 = y0 + f["torso"]               # cadera
    y2 = y1 + f["piernas"]             # tobillos
    alto = y2 + 9
    d = f"animation-delay:{retraso:.2f}s"
    vestido = tipo == "mujer"
    bata = tipo == "sanitario"
    pantalon = "#23406e" if not bata else "#5b7db8"
    if f["pelo"] == "cana":
        pelo = "#c7ced9"

    piernas = "".join(
        f'<rect x="{x}" y="{y1 - 4:.1f}" width="6.4" height="{f["piernas"] + 4:.1f}" rx="3" fill="{piel if vestido else pantalon}"/>'
        f'<rect x="{x - 1.4}" y="{y2 - 1.5:.1f}" width="{9.2}" height="5.4" rx="2.7" fill="#14233f"/>'
        for x in (24.0, 33.6))
    sombra = f'<ellipse cx="32" cy="{alto - 2.6:.1f}" rx="17" ry="2.6" fill="#0f1f3d" opacity=".13"/>'

    # Cabello por detrás de la cabeza
    atras = ""
    if f["pelo"] == "largo":
        atras = f'<rect x="{cx - r - 2.2:.1f}" y="{cy - r - 1.5:.1f}" width="{2 * r + 4.4:.1f}" height="{2 * r + 11:.1f}" rx="{r:.1f}" fill="{pelo}"/>'
    elif f["pelo"] == "cola":
        atras = (f'<ellipse cx="{cx + r + 1.5:.1f}" cy="{cy + 3:.1f}" rx="4.2" ry="8.5" transform="rotate(-18 {cx + r + 1.5:.1f} {cy + 3:.1f})" fill="{pelo}"/>')
    elif f["pelo"] == "mono":
        atras = f'<circle cx="{cx}" cy="{cy - r - 1.5:.1f}" r="5.2" fill="{pelo}"/>'

    # Torso
    if vestido:
        torso = (f'<path d="M{cx - 9} {y0 + 3:.1f}Q{cx - 10} {y0:.1f} {cx - 5} {y0:.1f}H{cx + 5}Q{cx + 10} {y0:.1f} {cx + 9} {y0 + 3:.1f}'
                 f'L{cx + 15.5} {y1 + 7:.1f}Q{cx + 16} {y1 + 10:.1f} {cx + 13} {y1 + 10:.1f}H{cx - 13}Q{cx - 16} {y1 + 10:.1f} {cx - 15.5} {y1 + 7:.1f}Z" fill="{ropa}"/>'
                 f'<path d="M{cx - 9.6} {y0 + 15:.1f}H{cx + 9.6}" stroke="#ffffff" stroke-opacity=".55" stroke-width="2.2" stroke-linecap="round"/>')
    else:
        torso = f'<rect x="{cx - 12}" y="{y0:.1f}" width="24" height="{f["torso"] + 1:.1f}" rx="9" fill="{ropa}"/>'
        if bata:
            torso += (f'<path d="M{cx} {y0 + 2:.1f}V{y1 + 1:.1f}" stroke="#cfdcee" stroke-width="1.4"/>'
                      f'<path d="M{cx - 5} {y0:.1f}L{cx} {y0 + 8:.1f}L{cx + 5} {y0:.1f}" fill="#9fc4f2"/>'
                      f'<path d="M{cx + 6} {y0 + 12:.1f}v6.4M{cx + 2.8} {y0 + 15.2:.1f}h6.4" stroke="{detalle}" stroke-width="2.4" stroke-linecap="round"/>')
        else:
            torso += f'<path d="M{cx - 4.5} {y0:.1f}Q{cx} {y0 + 5.5:.1f} {cx + 4.5} {y0:.1f}Z" fill="{piel}"/>'

    # Brazos: el izquierdo cae; el derecho cae o saluda
    manga = f'stroke="{ropa}" stroke-width="6.6" stroke-linecap="round" fill="none"'
    brazo_izq = (f'<path d="M{cx - 10.5} {y0 + 6:.1f}L{cx - 16} {y0 + 22:.1f}" {manga}/>'
                 f'<circle cx="{cx - 16.4}" cy="{y0 + 24.4:.1f}" r="3.3" fill="{piel}"/>')
    if saluda or extra:
        brazo_der = (f'<g class="{"saludo" if saluda else ""}" style="{d}"><path d="M{cx + 10.5} {y0 + 6:.1f}L{cx + 19} {y0 - 8:.1f}" {manga}/>'
                     f'<circle cx="{cx + 20.2}" cy="{y0 - 10.6:.1f}" r="3.4" fill="{piel}"/></g>')
    else:
        brazo_der = (f'<path d="M{cx + 10.5} {y0 + 6:.1f}L{cx + 16} {y0 + 22:.1f}" {manga}/>'
                     f'<circle cx="{cx + 16.4}" cy="{y0 + 24.4:.1f}" r="3.3" fill="{piel}"/>')
    baston = ""
    if tipo == "mayor":
        baston = (f'<path d="M{cx - 19} {y2 + 4:.1f}V{y0 + 24:.1f}q0-4 3.4-4" stroke="#8a6a48" stroke-width="2.4" '
                  f'stroke-linecap="round" fill="none"/>')

    cuello = f'<rect x="{cx - 3.4}" y="{cy + r - 4:.1f}" width="6.8" height="8" rx="3" fill="{piel}"/>'
    cabeza = (f'<circle cx="{cx - r + 0.4:.1f}" cy="{cy + 1.5:.1f}" r="2.3" fill="{piel}"/><circle cx="{cx + r - 0.4:.1f}" cy="{cy + 1.5:.1f}" r="2.3" fill="{piel}"/>'
              f'<circle cx="{cx}" cy="{cy:.1f}" r="{r}" fill="{piel}"/>')
    # Flequillo por delante
    if f["pelo"] in ("largo", "cola", "mono"):
        frente = (f'<path d="M{cx - r - 0.6:.1f} {cy - 1:.1f}C{cx - r - 1:.1f} {cy - r * 1.42:.1f} {cx + r + 1:.1f} {cy - r * 1.42:.1f} {cx + r + 0.6:.1f} {cy - 1:.1f}'
                  f'C{cx + r * 0.55:.1f} {cy - r * 0.42:.1f} {cx + r * 0.1:.1f} {cy - r * 0.78:.1f} {cx - r * 0.2:.1f} {cy - r * 0.86:.1f}'
                  f'C{cx - r * 0.5:.1f} {cy - r * 0.5:.1f} {cx - r * 0.85:.1f} {cy - r * 0.3:.1f} {cx - r - 0.6:.1f} {cy - 1:.1f}Z" fill="{pelo}"/>')
    else:
        frente = (f'<path d="M{cx - r - 0.4:.1f} {cy - 2.5:.1f}C{cx - r - 1:.1f} {cy - r * 1.4:.1f} {cx + r + 1:.1f} {cy - r * 1.4:.1f} {cx + r + 0.4:.1f} {cy - 2.5:.1f}'
                  f'C{cx + r * 0.7:.1f} {cy - r * 0.62:.1f} {cx - r * 0.7:.1f} {cy - r * 0.62:.1f} {cx - r - 0.4:.1f} {cy - 2.5:.1f}Z" fill="{pelo}"/>')
        if tipo == "nino":
            frente += f'<path d="M{cx - 2} {cy - r - 0.5:.1f}q2-5 5-3.4" stroke="{pelo}" stroke-width="2.6" stroke-linecap="round" fill="none"/>'
    ojos = "".join(f'<ellipse class="ojo" style="{d}" cx="{cx + s * 4.7:.1f}" cy="{cy + 1.6:.1f}" rx="1.55" ry="2" fill="{_TINTA_CARA}"/>'
                   for s in (-1, 1))
    cara = (ojos + f'<circle cx="{cx - 7.6:.1f}" cy="{cy + 5.6:.1f}" r="2.3" fill="#ef7f86" opacity=".42"/>'
            f'<circle cx="{cx + 7.6:.1f}" cy="{cy + 5.6:.1f}" r="2.3" fill="#ef7f86" opacity=".42"/>'
            f'<path d="M{cx - 3.8:.1f} {cy + 5.8:.1f}q3.8 3.8 7.6 0" stroke="{_TINTA_CARA}" stroke-width="1.5" stroke-linecap="round" fill="none"/>')
    if tipo == "mayor":
        cara += (f'<g fill="none" stroke="#4a628a" stroke-width="1.2"><circle cx="{cx - 4.7:.1f}" cy="{cy + 1.6:.1f}" r="3.9"/>'
                 f'<circle cx="{cx + 4.7:.1f}" cy="{cy + 1.6:.1f}" r="3.9"/><path d="M{cx - 0.8:.1f} {cy + 1.6:.1f}h1.6"/></g>')

    cuerpo = (f'{sombra}{baston}{piernas}<g class="sup" style="{d}">{atras}{brazo_izq}{torso}{brazo_der}{cuello}{cabeza}'
              f'{frente}{cara}{extra}</g>')
    return cuerpo, alto


def figura_persona(color: str, alto: int = 64, tipo: str = "adulto", clase: str = "persona", saluda: bool = False,
                   orden: int = 0) -> str:
    """Un personaje suelto y animado. `orden` desfasa el movimiento y alterna el tono de piel."""
    cuerpo, h = _personaje(tipo, color, piel=PIELES[orden % len(PIELES)], pelo=("#2b2230", "#4a2f20")[orden % 2],
                           saluda=saluda, retraso=-0.45 * orden)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -14 68 {h + 14:.1f}">{_MOVIMIENTO}{cuerpo}</svg>'
    return _img(svg, clase, f' height="{alto}"')


def cien_figuras(partes: list[tuple[str, float, str]], columnas: int = 20, clase: str = "cien") -> tuple[str, list[int]]:
    """Cien muñequitos repartidos según el peso de cada parte (nombre, valor, color).

    Devuelve la imagen y cuántas figuras tocó a cada parte (reparto por resto mayor).
    """
    total = sum(v for _, v, _ in partes) or 1
    exactos = [v / total * 100 for _, v, _ in partes]
    cuenta = [int(x) for x in exactos]
    for i in sorted(range(len(partes)), key=lambda i: exactos[i] - cuenta[i], reverse=True)[:100 - sum(cuenta)]:
        cuenta[i] += 1
    colores = [c for (_, _, c), k in zip(partes, cuenta) for _ in range(k)]
    paso_x, paso_y, alto = 16, 26, 22
    filas = -(-len(colores) // columnas)
    cuerpos = "".join(_mini(2 + (i % columnas) * paso_x, 2 + (i // columnas) * paso_y, alto, c)
                      for i, c in enumerate(colores))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {columnas * paso_x + 2} {filas * paso_y + 2}">'
           f'{cuerpos}</svg>')
    return _img(svg, clase), cuenta


def _zancudo_vivo(cx: float, cy: float, escala: float, cuerpo: str, alas: str, rayas: str) -> str:
    """El zancudo de la escena: flota y mueve las alas."""
    return f'''<g class="vuelo"><g transform="translate({cx} {cy}) scale({escala}) translate(-32 -30)">
  <g transform="rotate(-34 21 29)"><ellipse class="ala" cx="21" cy="29" rx="13" ry="5.6" fill="{alas}"/></g>
  <g transform="rotate(34 43 29)"><ellipse class="ala" cx="43" cy="29" rx="13" ry="5.6" fill="{alas}"/></g>
  <g fill="none" stroke="{cuerpo}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 26 19 18l-6 2M34 26l11-8 6 2M30 31 17 39l-3 9M34 31l13 8 3 9M30 29H16M34 29h14"/>
    <path d="M32 15V6" stroke-width="2.2"/><path d="M30.6 16.2Q27 11 24.5 9.5M33.4 16.2Q37 11 39.5 9.5" stroke-width="1.5"/>
  </g>
  <rect x="28.4" y="30" width="7.2" height="23" rx="3.6" fill="{cuerpo}"/>
  <path d="M28.8 36.5h6.4M28.8 41.5h6.4M28.8 46.5h6.4" stroke="{rayas}" stroke-width="1.7"/>
  <circle cx="32" cy="27" r="5.6" fill="{cuerpo}"/><circle cx="32" cy="18.6" r="3.7" fill="{cuerpo}"/>
</g></g>'''


def escena(clase: str = "hero-figura") -> str:
    """Escena de la cabecera: personal de salud que observa un zancudo con una lupa. Todo se mueve un poco."""
    # La lupa va en la mano levantada (coordenadas del personaje) y sube y baja con él.
    lupa = ('<path d="M54 26.5 63 20" stroke="#ffffff" stroke-width="4.6" stroke-linecap="round"/>'
            '<circle cx="77" cy="10" r="17" fill="#bfdcff" fill-opacity=".2" stroke="#ffffff" stroke-width="4"/>'
            '<path d="M67 4q4-6 11-6" stroke="#ffffff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round" fill="none"/>')
    cuerpo, h = _personaje("sanitario", "#ffffff", piel=PIELES[1], pelo="#2b2230", extra=lupa)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 170" fill="none">{_MOVIMIENTO}
  <circle cx="186" cy="66" r="60" fill="#ffffff" fill-opacity=".07"/>
  <circle cx="186" cy="66" r="42" fill="#ffffff" fill-opacity=".08"/>
  {_zancudo_vivo(186, 66, 1.5, "#ffffff", "#8ec5ff", "#1d6fe0")}
  <g transform="translate(26 {168 - h * 1.36:.1f}) scale(1.36)">{cuerpo}</g>
  <g stroke="#8ec5ff" stroke-width="2" stroke-linecap="round">
    <path class="brillo" d="M12 22h6M15 19v6"/><path class="brillo" style="animation-delay:-.8s" d="M226 146h6M229 143v6"/>
    <path class="brillo" style="animation-delay:-1.5s" d="M238 20h4M240 18v4"/></g>
</svg>'''
    return _img(svg, clase)
