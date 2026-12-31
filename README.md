![Dengue en el Perú: tablero de vigilancia epidemiológica](docs/portada.png)

# Dengue en el Perú

Tablero de vigilancia del dengue hecho con los datos abiertos del CDC-MINSA: **1,065,274 casos notificados** entre 2000 y la semana 53 de 2025. Los totales por año coinciden con los que publica el CDC, todo se filtra por año, territorio, semanas y diagnóstico, y los datos se actualizan desde la propia aplicación.

![Python 3.13](https://img.shields.io/badge/Python-3.13-1d6fe0) ![Streamlit 1.69](https://img.shields.io/badge/Streamlit-1.69-1d6fe0) ![Plotly 7.3](https://img.shields.io/badge/Plotly-7.3-1d6fe0) ![26 pruebas](https://img.shields.io/badge/pruebas-26-1f9d6b) ![Datos abiertos](https://img.shields.io/badge/datos-CDC--MINSA-0e3d7e)

| | |
|---|---|
| **Qué responde** | Cuántos casos hay, si están por encima de lo esperado, dónde se concentran y a quiénes afectan. |
| **Con qué datos** | Vigilancia epidemiológica de dengue del CDC-MINSA, de acceso abierto. Un registro por caso, sin nombre ni documento. |
| **Cómo se usa** | `pip install -r requirements.txt` y `streamlit run app.py`. Funciona sin descargar nada. |

## Contenido

- [Vista general](#vista-general)
- [Páginas](#páginas)
- [Todo cambia con los selectores](#todo-cambia-con-los-selectores)
- [Datos](#datos)
- [Cómo ejecutarlo](#cómo-ejecutarlo)
- [Cómo actualizar los datos](#cómo-actualizar-los-datos)
- [Método](#método)
- [Colores](#colores)
- [Estructura](#estructura)
- [Pruebas](#pruebas)
- [Límites](#límites)

## Vista general

![Casos notificados por año](docs/casos-por-ano.png)

El mapa se colorea semana a semana, como una película, y se arma con los datos cargados: al actualizarlos, la animación cambia sola.

<p align="center"><img src="docs/mapa-animado.gif" alt="Mapa animado del dengue en 2024, semana a semana" width="520"></p>

## Páginas

| Página | Pregunta que responde | Qué trae |
|---|---|---|
| **Situación** | ¿Cuántos casos hay, están por encima de lo esperado y dónde? | Indicadores con mini-curva, canal endémico con semáforo semanal, mapa, ranking, formas clínicas con 100 figuras y detalle por territorio. |
| **Mapa animado** | ¿Cómo avanzó el año semana a semana? | Película del año, por semana o acumulada, y extensión territorial. |
| **Histórico** | ¿Cómo se compara este año con los anteriores? | Serie completa, año por año, temporadas, acumulado, variación interanual y mapa de calor. |
| **Perfil de los casos** | ¿Quiénes enferman y con qué gravedad? | Personajes animados por etapa de vida y sexo, pirámide de edad y gravedad por etapa. |
| **Actualizar datos** | ¿Qué tan recientes son los datos y cómo se cargan otros? | Estado, subida de archivo, descarga de la fuente e historial de versiones. |
| **Datos y método** | ¿De dónde salen las cifras y cómo se validan? | Proceso de datos, comparación con el CDC, método, límites y descargas. |

### Situación

![Página de situación](docs/situacion.png)

### Mapa animado

![Página del mapa animado](docs/mapa-animado.png)

### Histórico

![Página histórica](docs/historico.png)

### Perfil de los casos

![Página de perfil de los casos](docs/perfil.png)

### Actualizar datos

![Página para actualizar los datos](docs/actualizar.png)

### Datos y método

![Página de datos y método](docs/datos.png)

## Todo cambia con los selectores

Los filtros de la barra lateral valen para todas las páginas. Cada sección tiene además sus propios selectores. Ningún título es fijo: los titulares de página y de cada sección, las cifras, la cinta de datos de la cabecera y los gráficos se recalculan con cada cambio y dicen qué muestran los datos elegidos.

| Dónde | Selector | Qué cambia |
|---|---|---|
| Barra lateral | Año, departamento, provincia | El ámbito de todo el tablero. |
| Barra lateral | Semanas epidemiológicas | El periodo dentro del año, de la semana 1 a la 53. |
| Barra lateral | Diagnóstico | Confirmados y probables, o solo confirmados. |
| Situación · Canal | Años de referencia (5, 7 o 10), comparar con otro año, sin años epidémicos | Las zonas del canal y la curva de comparación. |
| Situación · Mapa | Casos, signos de alarma o graves (y tasa, si se agrega la población) | Qué medida se pinta. |
| Situación · Ranking | Ordenar por casos, alarma, graves o aumento; cuántos mostrar | El orden y la cantidad de barras. |
| Situación · Detalle | Nivel (departamento, provincia, distrito) y buscador | La tabla. |
| Mapa animado | Casos de la semana o acumulado; velocidad | La película. |
| Histórico | Periodo, medida, años a comparar, escala logarítmica | Todos los gráficos de la página. |
| Perfil | Casos o porcentaje; indicador de gravedad | La pirámide y la serie de gravedad. |

Un ejemplo de titular que se escribe solo: con el año 2003 y la provincia de Sullana, la cabecera dice «En 2003 se notificaron 1,393 casos en la provincia de Sullana (Piura), 2,928.3 % más que en 2002».

## Datos

- **Fuente:** [Vigilancia Epidemiológica de dengue](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiológica-de-dengue), CDC-MINSA, Plataforma Nacional de Datos Abiertos. Licencia Open Data Commons Attribution.
- **Límites:** INEI, simplificados para el mapa.
- Cada fila del archivo es un caso notificado, confirmado o probable.

El proceso tiene tres capas y las tres suman lo mismo:

```mermaid
flowchart LR
    A["CSV del CDC-MINSA<br>1,065,274 filas"] --> B["Bronze<br>archivo original + huella SHA-256"]
    B --> C["Silver<br>un registro por caso,<br>tipos y nombres corregidos"]
    C --> D["Gold<br>tablas agregadas en Parquet"]
    D --> E{"¿Pasa los controles<br>de calidad?"}
    E -- Sí --> F["Tablero"]
    E -- No --> G["No se publica:<br>quedan los datos anteriores"]
```

| Capa | Contenido |
|---|---|
| `data/bronze/` | El CSV original, sin tocar, con su huella SHA-256 y el historial de versiones. |
| `data/silver/` | Un registro por caso, con tipos y nombres corregidos. No se eliminan duplicados. |
| `data/gold/` | Tablas agregadas que lee el tablero. |

Validación de la versión incluida:

| Periodo | CDC-MINSA | Este tablero | Diferencia |
|---|---:|---:|---:|
| 2020 | 47,932 | 47,932 | 0 |
| 2021 | 44,791 | 44,791 | 0 |
| 2022 | 63,217 | 63,217 | 0 |
| 2023 | 256,641 | 256,641 | 0 |
| 2024 | 271,531 | 271,531 | 0 |
| 2025 hasta la SE 33 | 30,587 | 30,587 | 0 |

## Cómo ejecutarlo

```
pip install -r requirements.txt
streamlit run app.py
```

El repositorio ya incluye las tablas `gold`, así que funciona sin descargar nada. No usa servicios externos: mapas, fuentes, iconos, figuras y gráficos se sirven desde la propia aplicación.

## Cómo actualizar los datos

La fuente publica un archivo acumulado y lo revisa cada cierto tiempo. La página **Actualizar datos** (también hay un botón en la barra lateral) ofrece dos caminos; fuera del tablero hay dos más.

```mermaid
flowchart TD
    A["Subir el CSV<br>desde el tablero"] --> V
    B["Descargar de la fuente<br>desde el tablero"] --> V
    C["Copiar el CSV a data/bronze/"] --> V
    D["GitHub Actions,<br>cada semana"] --> V
    V{"Validar:<br>columnas, semanas,<br>totales por capa"}
    V -- Correcto --> P["Publicar tablas gold<br>y registrar la versión"]
    V -- Falla --> R["Rechazar el archivo:<br>los datos anteriores quedan intactos"]
    P --> T["El tablero se recarga<br>con los datos nuevos"]
```

1. **Subir el archivo.** En «Actualizar datos», arrastrar el CSV descargado de la fuente y pulsar «Validar y publicar».
2. **Descargar de la fuente.** En la misma página, «Descargar y publicar».
3. **Copiar el archivo.** Dejar el CSV en `data/bronze/`. El tablero detecta que hay un archivo sin procesar y ofrece procesarlo. También sirve `python etl/pipeline.py`.
4. **Automática.** `python etl/actualizar.py` descarga, valida y publica. El flujo `.github/workflows/actualizar-datos.yml` lo ejecuta cada semana en GitHub y guarda los cambios.

A tener en cuenta:

- El enlace directo al CSV está en `dengue/config.py` (`URL_CSV`). Cambia cuando la fuente publica un archivo con otro nombre.
- El portal puede rechazar conexiones desde fuera del Perú. Si la descarga falla, quedan los caminos 1 y 3.
- Procesar el archivo completo usa unos 650 MB de memoria.
- En un hosting sin disco persistente, lo que se actualiza desde el tablero dura hasta que la aplicación se reinicia. Para que quede fijo, se actualiza en local (o con el flujo de GitHub) y se suben las tablas `gold`.
- El CSV original pesa unos 118 MB y supera el límite de GitHub, por eso no se versiona.

Si los totales dejan de coincidir con los del CDC, el proceso avisa pero publica: los datos son provisionales y una versión más reciente puede traer revisiones. Las cifras de referencia están al inicio de `etl/pipeline.py`.

## Método

- **Semana epidemiológica:** empieza en domingo; la semana 1 es la que contiene el 4 de enero.
- **Variación:** compara con las mismas semanas del año previo.
- **Canal endémico:** cuartiles semanales de los 7 años más recientes no epidémicos entre los 10 previos. Se considera epidémico el año que supera 2 veces la mediana anual de esa ventana. Es un criterio de este tablero, no el canal oficial, y se ajusta en `dengue/config.py`.

| Zona del canal | Significado |
|---|---|
| Éxito | Por debajo del cuartil 1 |
| Seguridad | Entre el cuartil 1 y la mediana |
| Alarma | Entre la mediana y el cuartil 3 |
| Epidemia | Por encima del cuartil 3 |

- **Mapas:** clases fijas, para que un color signifique lo mismo en cualquier año, semana y filtro.

## Colores

![Colores del tablero](docs/paleta.png)

- La interfaz usa azules. Cada tema tiene un color propio que se repite en su tarjeta, su mini-curva y sus gráficos.
- En la pirámide y en los personajes, las mujeres van en rosa y los hombres en azul.
- Los mapas usan un semáforo: verde, pocos casos; amarillo y naranja, más; rojo, muchos. Los cuatro tonos se comprobaron par a par para que se distingan también con daltonismo rojo-verde. La leyenda repite el rango de cada color y el valor exacto aparece al pasar el cursor.

## Estructura

```mermaid
flowchart LR
    subgraph ETL["etl/"]
        P["pipeline.py"]
        U["actualizar.py"]
    end
    subgraph APP["dengue/"]
        DA["datos.py<br>lectura con caché"]
        IN["indicadores.py<br>cálculos puros"]
        GR["graficos.py · mapa.py<br>figuras"]
        UI["ui.py · iconos.py<br>piezas visuales"]
        VI["vistas/<br>una página por archivo"]
    end
    U --> P --> G[("data/gold")]
    G --> DA --> IN --> VI
    GR --> VI
    UI --> VI
    VI --> A["app.py<br>filtros y navegación"]
```

```
app.py                  entrada: filtros y navegación
assets/estilo.css       estilos de la interfaz
dengue/
  config.py             título, autor, enlaces, colores y parámetros del método
  datos.py              lectura de las tablas con caché
  indicadores.py        cálculos (funciones puras, con pruebas)
  texto.py              titulares y formatos de cifras
  graficos.py  mapa.py  figuras de Plotly
  iconos.py             logotipo, iconos, muñequitos y mini-curvas en SVG
  ui.py                 cabecera, cinta de datos, tarjetas, semáforo y demás piezas
  actualizacion.py      recibir, validar y publicar un CSV nuevo
  vistas/               una página por archivo
etl/
  pipeline.py           bronze -> silver -> gold
  actualizar.py         descarga + pipeline
  geo.py                convierte los límites del INEI a GeoJSON livianos
tests/                  pruebas de indicadores, calendario y proceso de datos
docs/                   imágenes de este documento
```

## Personalizar

En `dengue/config.py` se completan `AUTOR` y `ENLACE_AUTOR`, que aparecen al pie de la barra lateral. Los colores y los parámetros del método están en el mismo archivo.

## Pruebas

```
pip install -r requirements-dev.txt
pytest
```

Son 26 pruebas: calendario epidemiológico, indicadores y proceso de datos. El flujo `.github/workflows/pruebas.yml` las ejecuta en cada cambio.

## Límites

- No hay tasas de incidencia mientras no se agregue la población (ver `data/referencia/LEEME.md`).
- El archivo no identifica personas: no se pueden calcular reinfecciones ni duración de la enfermedad.
- La edad y el sexo están agregados por departamento.
- El canal endémico es una referencia simple; no reemplaza al canal oficial del CDC-MINSA.
- El lugar corresponde al sitio probable de infección que registra la fuente.
