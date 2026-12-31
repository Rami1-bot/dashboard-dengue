# Dashboard de dengue (Streamlit) · estado y decisiones

_Actualizado: 2026-12-31 · versión 2.4 (v2.3 + pirámide rosa y azul, personajes animados y todos los títulos de sección dinámicos)_

## Repositorio
- GitHub: https://github.com/Rami1-bot/dashboard-dengue (rama `main`). La v2.3 se subió el 31/12/2026 (commit `6fb4fcc`); reemplazó al tablero anterior con marca EsSalud/OIIS, que sigue en el historial de versiones.
- Carpeta local conectada a GitHub: `D:\Cursos(2026)\dashboard-dengue-repo`. Para subir una versión nueva: descomprimir el zip, copiar con `robocopy <origen> . /E /XD .git __pycache__ .venv venv`, y `git add -A`, `git commit`, `git push`.
- Pendiente en GitHub: activar «Read and write permissions» en Settings → Actions para la actualización semanal.

## Qué es
**«Dengue en el Perú»**: tablero en Streamlit con los datos abiertos del CDC-MINSA, pensado como **proyecto de portafolio**. Reemplaza al `dashboard-dengue-main` original (un `app.py` de 2,614 líneas con marca EsSalud/OIIS). El código es nuevo; no reutiliza el anterior.

Entrega vigente: `dashboard-dengue-portafolio.zip` (carpeta `dashboard-dengue/`). Se ejecuta con `pip install -r requirements.txt` y `streamlit run app.py`.

## Forma de trabajo pedida
- **Trato impersonal** en las respuestas (sin tuteo ni género).
- Entregas completas en zip.

## Decisiones
- **Fuente:** «Vigilancia Epidemiológica de dengue», CDC-MINSA, Plataforma Nacional de Datos Abiertos (https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiológica-de-dengue). Licencia ODC-BY. **No son datos de EsSalud.** Enlace directo al CSV en `dengue/config.py` (`URL_CSV`).
- **Sin marca institucional:** ni EsSalud/OIIS ni logo del MINSA. Al pie va el autor (`AUTOR` y `ENLACE_AUTOR` en `dengue/config.py`, **aún vacíos**) y la fuente.
- **Capas:** bronze (CSV intacto + huella SHA-256 + historial), silver (un registro por caso), gold (agregados que lee el tablero).
- **No se eliminan duplicados:** cada fila es un caso.
- **Se retiraron «reinfección» y «duración»:** el archivo no identifica personas.
- **Sin servicios externos:** mapas con polígonos de Plotly (sin mapa base), sin Font Awesome ni Google Fonts. Se quitaron folium y geopandas del tablero.
- **Diseño (v2.1, pedido expreso):** la primera versión sobria (blanco y gris, sin tarjetas) **no gustó**. Se pidió un estilo «chévere» con azules y títulos dinámicos. Ahora: barra lateral azul marino, franja de cabecera azul con el **titular dinámico** de cada página (cifras resaltadas) y etiquetas de contexto, indicadores en tarjetas, secciones en tarjetas blancas con etiqueta + título de conclusión, entrada suave animada. Todo en `assets/estilo.css` y `.streamlit/config.toml`; piezas en `dengue/ui.py` (`encabezado`, `indicadores`, `seccion`, `tarjeta`, `aviso`).
- **Iconos y figuras (v2.2, pedido expreso de «figuritas» y más gráficos):** juego propio de 29 iconos SVG, ilustración de zancudo en la cabecera y la barra lateral, y mini-curvas en las tarjetas de indicadores (`dengue/iconos.py`). Se incrustan como `<img>` en base64 porque `st.html` descarta las etiquetas `<svg>` sueltas. **No usar iconos Material en `st.Page`**: piden la fuente a fonts.gstatic.com y rompen el «sin servicios externos».
- **Gráficos añadidos en v2.2:** semáforo semanal del canal endémico, ranking de territorios, barras segmentadas de formas clínicas y de confirmados/probables, casos acumulados, variación interanual, pirámide por grupos quinquenales de edad y sexo (tabla gold nueva `piramide_anual`), composición por forma clínica en cada etapa de vida, y diagrama del proceso de datos.
- **Cambios de la v2.3 (todos por pedido expreso):**
  - **Navegación** en un contenedor azul a todo el ancho, con la página activa como pastilla blanca.
  - **Barra lateral a dos tonos** (azul marino y celeste). El recuadro del título va **de borde a borde** de la barra, con un **logotipo nuevo** (zancudo dentro de una insignia blanca); el icono anterior no gustó.
  - **Todo dinámico:** filtro global de semanas epidemiológicas y selectores propios en cada sección (años del canal, comparar con otro año, medida del mapa, criterio y cantidad del ranking, nivel y buscador de la tabla, periodo/medida/comparación/escala en Histórico, modo y velocidad de la película, casos o porcentaje en Perfil). Los **titulares cambian según lo seleccionado**.
  - **Cinta dinámica** («banner») al pie de la cabecera de cada página: frases cortas calculadas con los filtros vigentes; se detiene al poner el cursor.
  - **Muñequitos** (`dengue/iconos.py`): escena de la cabecera, «de cada 100 casos» con 100 figuras por gravedad, y personajes por etapa de vida y sexo en Perfil.
  - **Disposición de extremo a extremo:** contenido a todo el ancho con bordes alineados y tarjetas de igual altura.
  - **Página «Actualizar datos»** separada, con botón de acceso en la barra lateral.
- **Cambios de la v2.4 (pedido expreso):**
  - **Mujeres en rosa (`#e8619f`) y hombres en azul (`#1757ac`)** en la pirámide y en los personajes; par validado para daltonismo.
  - **Personajes nuevos y animados** (`_personaje` en `dengue/iconos.py`): cuerpo entero, peinados, tonos de piel variados, parpadeo, balanceo y saludo del grupo destacado; en la cabecera, personal de salud con lupa y zancudo que aletea. El movimiento va dentro de cada SVG y se apaga si el sistema pide menos animación.
  - **Todos los títulos de sección son dinámicos e interpretan el resultado** según los filtros (también los casos sin datos, sin año previo o con cero graves). En las páginas de datos dependen del estado de la carga. No dejar títulos fijos al agregar secciones.
  - El mapa animado no baja a distrito: con una provincia elegida muestra el departamento y lo dice en el titular y en un aviso.
- **Correcciones del 31/12/2026 tras ver el tablero publicado:**
  - **Barra de navegación:** en el navegador real no llegaba al borde derecho de la cabecera. Ahora no usa la navegación superior de Streamlit (`st.navigation(position="hidden")`): se dibuja dentro de la página con `st.page_link` en un contenedor `navbar` (`app.py`), mide siempre lo mismo que el contenido y queda fija al desplazarse. No volver a `position="top"`.
  - **Redacción de titulares:** no dejar un año pegado a una cifra («271,531. 2020 ocupa…», «2025: 271,531»). Se escribe «…, con 271,531. El año 2020 ocupa…» y «semana 14» completo en lugar de «la 14».
- **Despliegue:** GitHub Pages no sirve (solo páginas estáticas). Va en Streamlit Community Cloud: repositorio `Rami1-bot/dashboard-dengue`, rama `main`, archivo `app.py`, Python 3.13 en «Advanced settings».
- **Color:** interfaz en azules y **un color por tema** (`COLOR_TEMA` en `config.py`: casos azul, signos de alarma ámbar, graves rojo, confirmados verde, tiempo violeta, territorio turquesa). Formas clínicas en azul, ámbar y rojo.
- **Mapas en semáforo (pedido expreso):** verde, amarillo, naranja y rojo oscuro (`#58bf8f`, `#f4d03f`, `#e2691f`, `#9e1b22`), gris para «sin casos». Los cuatro tonos pasaron la comprobación par a par para daltonismo rojo-verde; no cambiarlos sin volver a validar. El mismo semáforo vale para cualquier medida del mapa.
- **Mapas con clases fijas** (no percentiles), para que un color signifique lo mismo en cualquier año y filtro.
- **Canal endémico:** cuartiles semanales de los 7 años más recientes no epidémicos entre los 10 previos; epidémico = más de 2 veces la mediana anual de esa ventana. **Es un criterio propio del tablero** (ajustable en `config.py`); conviene que lo revise alguien de epidemiología.
- **Variación:** contra las mismas semanas del año previo.

## Páginas
Situación · Mapa animado (por semana, generado desde los datos) · Histórico · Perfil de los casos · Actualizar datos · Datos y método (validación, método, límites, descargas). Filtros comunes: año, departamento, provincia, semanas epidemiológicas, diagnóstico; botón «Restablecer filtros».

## README
Reescrito en la v2.3: portada, gráfico de casos por año, película del mapa en GIF, captura de cada página, tabla de selectores, tres diagramas Mermaid (capas de datos, actualización y estructura), validación con el CDC, método y lámina de colores. Las imágenes están en `docs/`; si cambia el diseño hay que regenerarlas.

## Actualización de datos
1. Desde el tablero: subir el CSV o «Descargar de la fuente» (página «Actualizar datos»).
2. Copiar el CSV a `data/bronze/`: el tablero lo detecta y ofrece procesarlo; o `python etl/pipeline.py`.
3. `python etl/actualizar.py` y el flujo semanal `.github/workflows/actualizar-datos.yml`.

El archivo se valida antes de publicar; si falla, los datos anteriores quedan intactos.

**Probado:** subida desde la interfaz, detección de archivo pendiente, rechazo de archivo inválido, comparación entre versiones. **No probado:** la descarga directa desde el portal y el flujo de GitHub (el entorno de trabajo no tenía salida a ese sitio).

## Hallazgos sobre los datos
- El parquet anterior (158,498 filas, 2017-2024) tenía el 20.5 % de los casos reales del mismo periodo (772,387): faltaban 613,889. Graves: 778 frente a 2,775. La limpieza anterior agrupaba filas en «episodios». Su bronze se perdió.
- CSV original (`datos_abiertos_vigilancia_dengue_2000_2025_0.csv`): 1,065,274 casos, 2000 a la SE 53 de 2025. Al 30/12/2026 tiene 51 semanas de antigüedad; el tablero lo avisa.
- **Validación:** coincide exactamente con el CDC: 2020 = 47,932; 2021 = 44,791; 2022 = 63,217; 2023 = 256,641; 2024 = 271,531; 2025 hasta la SE 33 = 30,587.
- El CSV trae la Ñ dañada (U+FFFD) en 4 provincias y 12 distritos; silver la restaura. Los mapas se cruzan por código INEI.
- 2009 trae una semana 53 fuera de calendario; 12 edades imposibles.

## Calidad
- 26 pruebas (`pytest`): indicadores, calendario epidemiológico y proceso de datos.
- Recorrido en navegador de 7 combinaciones de filtros × 6 páginas y prueba de todos los selectores (v2.3): sin errores ni peticiones a otros servidores. El zip entregado arranca y muestra las seis páginas.
- Recalcular tras un cambio de filtro: 0.15 a 0.3 s en servidor (el original tardaba unos 6 s).
- Procesar el CSV completo usa unos 650 MB de memoria.

## Pendiente
- Completar `AUTOR` y `ENLACE_AUTOR`.
- Tasas por 100 mil habitantes: falta `data/referencia/poblacion_departamento.csv` (INEI). La opción ya está programada.
- Probar la descarga desde la fuente y el flujo semanal de GitHub en un entorno con acceso al portal.
- Publicar (GitHub y hosting). En hosting sin disco persistente, lo actualizado desde el tablero dura hasta el reinicio.
- Revisión del criterio del canal endémico por epidemiología.
- Edad y sexo solo están por departamento; un mapa distrital requeriría límites de distritos.
