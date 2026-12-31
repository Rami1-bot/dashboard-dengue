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


def _persona(x: float, y: float, alto: float, color: str, cara: bool = False, tipo: str = "neutro",
             detalle: str = "#ffffff") -> str:
    """Muñequito: cabeza redonda y cuerpo redondeado. (x, y) es la esquina superior izquierda de su caja.

    tipo: 'neutro', 'mujer' (vestido), 'hombre', 'mayor' (con bastón) o 'sanitario' (con cruz).
    """
    e = alto / 40
    partes = [f'<g transform="translate({x:.1f} {y:.1f}) scale({e:.3f})">']
    if tipo == "mujer":
        partes.append(f'<path d="M12 14c-4 0-6 2-7 6L1 36c-.5 2 1 4 3 4h16c2 0 3.500-2 3-4l-4-16c-1-4-3-6-7-6Z" fill="{color}"/>')
    else:
        partes.append(f'<path d="M4 22a8 8 0 0 1 16 0v14a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4Z" fill="{color}"/>')
    partes.append(f'<circle cx="12" cy="7" r="6" fill="{color}"/>')
    if tipo == "mayor":
        partes.append(f'<path d="M23 24v15" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
                      f'<path d="M23 24c0-2 3-2 3 0" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"/>')
    if tipo == "sanitario":
        partes.append(f'<path d="M12 24v8M8 28h8" stroke="{detalle}" stroke-width="2.4" stroke-linecap="round"/>')
    if cara:
        partes.append(f'<circle cx="9.800" cy="6.400" r=".900" fill="{detalle}"/><circle cx="14.200" cy="6.400" r=".900" fill="{detalle}"/>'
                      f'<path d="M9.600 9.200q2.400 2 4.800 0" fill="none" stroke="{detalle}" stroke-width=".900" stroke-linecap="round"/>')
    partes.append("</g>")
    return "".join(partes).replace(".500", ".5").replace(".800", ".8").replace(".400", ".4").replace(".200", ".2") \
        .replace(".900", ".9").replace(".600", ".6")


def figura_persona(color: str, alto: int = 64, tipo: str = "neutro", clase: str = "persona") -> str:
    """Un muñequito suelto, con cara."""
    ancho = alto * 28 / 40
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho:.0f} {alto}">'
           f'{_persona(0, 0, alto, color, cara=True, tipo=tipo)}</svg>')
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
    cuerpos = "".join(_persona(2 + (i % columnas) * paso_x, 2 + (i // columnas) * paso_y, alto, c)
                      for i, c in enumerate(colores))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {columnas * paso_x + 2} {filas * paso_y + 2}">'
           f'{cuerpos}</svg>')
    return _img(svg, clase), cuenta


def escena(clase: str = "hero-figura") -> str:
    """Escena de la cabecera: personal de salud con lupa frente a un zancudo."""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 170" fill="none">
  <circle cx="176" cy="72" r="62" fill="#ffffff" fill-opacity=".07"/>
  <circle cx="176" cy="72" r="44" fill="#ffffff" fill-opacity=".08"/>
  {_zancudo(176, 72, 1.55, "#ffffff", "#8ec5ff", "#1d6fe0")}
  <circle cx="118" cy="92" r="22" stroke="#ffffff" stroke-width="5" fill="#bfdcff" fill-opacity=".22"/>
  <path d="M101 108 84 126" stroke="#ffffff" stroke-width="7" stroke-linecap="round"/>
  {_persona(22, 52, 112, "#ffffff", cara=True, tipo="sanitario", detalle="#1d6fe0")}
  <path d="M74 122 86 128" stroke="#ffffff" stroke-width="9" stroke-linecap="round"/>
  <path d="M40 16h6M43 13v6M214 140h6M217 137v6M228 28h4M230 26v4" stroke="#8ec5ff" stroke-width="2" stroke-linecap="round"/>
</svg>'''
    return _img(svg, clase)
