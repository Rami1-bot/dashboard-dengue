"""
Módulo de mapas para el Dashboard de Vigilancia Epidemiológica
"""
import folium
from folium import plugins
import geopandas as gpd
import pandas as pd
import numpy as np
from branca.colormap import LinearColormap

def create_department_map(geodata, df_casos, nombre_col='DEPARTAMEN', 
                          value_col='casos', title='Casos de Dengue por Departamento'):
    """
    Crea un mapa de coropletas por departamento
    
    Args:
        geodata: GeoDataFrame con datos geográficos
        df_casos: DataFrame con datos de casos
        nombre_col: Nombre de la columna de departamento en geodata
        value_col: Nombre de la columna de valores
        title: Título del mapa
    
    Returns:
        Mapa de Folium
    """
    if geodata is None:
        return None
    
    # Merge de datos geográficos con casos
    mapa = geodata.merge(
        df_casos,
        left_on=nombre_col,
        right_on='departamento',
        how='left'
    )
    mapa[value_col] = mapa[value_col].fillna(0)
    
    # Calcular límites para colores
    vmin = mapa[value_col].min()
    vmax = mapa[value_col].max()
    
    # Crear mapa base centrado en Perú
    m = folium.Map(
        location=[-9.19, -75.015],
        zoom_start=5,
        tiles='CartoDB positron',
        control_scale=True
    )
    
    # Crear colormap
    colormap = LinearColormap(
        colors=['#ffffcc', '#ffeda0', '#fed976', '#feb24c', '#fd8d3c', '#fc4e2a', '#e31a1c', '#bd0026', '#800026'],
        vmin=vmin,
        vmax=vmax,
        caption=title
    )
    
    # Agregar capa de coropletas
    folium.Choropleth(
        geo_data=mapa,
        name='Departamentos',
        data=mapa,
        columns=[nombre_col, value_col],
        key_on=f'feature.properties.{nombre_col}',
        fill_color='YlOrRd',
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name=title,
        highlight=True,
        smooth_factor=0.5
    ).add_to(m)
    
    # Agregar tooltips con información
    style_function = lambda x: {
        'fillColor': '#ffffff',
        'color': '#0077C8',
        'fillOpacity': 0.1,
        'weight': 1
    }
    
    highlight_function = lambda x: {
        'fillColor': '#000000',
        'color': '#000000',
        'fillOpacity': 0.50,
        'weight': 0.1
    }
    
    tooltip = folium.features.GeoJsonTooltip(
        fields=[nombre_col, value_col],
        aliases=['Departamento:', 'Casos:'],
        style=("background-color: white; color: #333333; font-family: 'Source Sans Pro'; font-size: 12px; padding: 10px;")
    )
    
    folium.GeoJson(
        mapa,
        style_function=style_function,
        highlight_function=highlight_function,
        tooltip=tooltip,
        name='Información'
    ).add_to(m)
    
    # Agregar control de capas
    folium.LayerControl().add_to(m)
    
    # Agregar minimapa
    plugins.MiniMap(toggle_display=True).add_to(m)
    
    # Agregar control de pantalla completa
    plugins.Fullscreen().add_to(m)
    
    return m

def create_province_map(geodata, df_casos, nombre_col='PROVINCIA',
                        value_col='casos', title='Casos de Dengue por Provincia'):
    """
    Crea un mapa de coropletas por provincia
    
    Args:
        geodata: GeoDataFrame con datos geográficos
        df_casos: DataFrame con datos de casos
        nombre_col: Nombre de la columna de provincia en geodata
        value_col: Nombre de la columna de valores
        title: Título del mapa
    
    Returns:
        Mapa de Folium
    """
    if geodata is None:
        return None
    
    # Merge de datos geográficos con casos
    mapa = geodata.merge(
        df_casos,
        left_on=nombre_col,
        right_on='provincia',
        how='left'
    )
    mapa[value_col] = mapa[value_col].fillna(0)
    
    # Crear mapa base
    m = folium.Map(
        location=[-9.19, -75.015],
        zoom_start=6,
        tiles='CartoDB positron',
        control_scale=True
    )
    
    # Agregar capa de coropletas
    folium.Choropleth(
        geo_data=mapa,
        name='Provincias',
        data=mapa,
        columns=[nombre_col, value_col],
        key_on=f'feature.properties.{nombre_col}',
        fill_color='RdYlGn',
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name=title,
        highlight=True
    ).add_to(m)
    
    # Agregar tooltips
    tooltip = folium.features.GeoJsonTooltip(
        fields=[nombre_col, value_col],
        aliases=['Provincia:', 'Casos:'],
        style=("background-color: white; color: #333333; font-family: 'Source Sans Pro'; font-size: 12px;")
    )
    
    folium.GeoJson(
        mapa,
        style_function=lambda x: {'fillColor': 'transparent', 'color': '#0077C8', 'weight': 1},
        tooltip=tooltip,
        name='Información'
    ).add_to(m)
    
    folium.LayerControl().add_to(m)
    
    return m

def create_district_map(geodata, df_casos, nombre_col='DISTRITO',
                        value_col='casos', title='Casos de Dengue por Distrito'):
    """
    Crea un mapa de coropletas por distrito
    
    Args:
        geodata: GeoDataFrame con datos geográficos
        df_casos: DataFrame con datos de casos
        nombre_col: Nombre de la columna de distrito en geodata
        value_col: Nombre de la columna de valores
        title: Título del mapa
    
    Returns:
        Mapa de Folium
    """
    if geodata is None:
        return None
    
    # Merge de datos geográficos con casos
    mapa = geodata.merge(
        df_casos,
        left_on=nombre_col,
        right_on='distrito',
        how='left'
    )
    mapa[value_col] = mapa[value_col].fillna(0)
    
    # Crear mapa base
    m = folium.Map(
        location=[-9.19, -75.015],
        zoom_start=7,
        tiles='CartoDB positron',
        control_scale=True
    )
    
    # Agregar capa de coropletas
    folium.Choropleth(
        geo_data=mapa,
        name='Distritos',
        data=mapa,
        columns=[nombre_col, value_col],
        key_on=f'feature.properties.{nombre_col}',
        fill_color='YlOrRd',
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name=title,
        highlight=True
    ).add_to(m)
    
    # Agregar tooltips
    tooltip = folium.features.GeoJsonTooltip(
        fields=[nombre_col, value_col],
        aliases=['Distrito:', 'Casos:'],
        style=("background-color: white; color: #333333; font-family: 'Source Sans Pro'; font-size: 12px;")
    )
    
    folium.GeoJson(
        mapa,
        style_function=lambda x: {'fillColor': 'transparent', 'color': '#0077C8', 'weight': 1},
        tooltip=tooltip,
        name='Información'
    ).add_to(m)
    
    folium.LayerControl().add_to(m)
    
    return m

def create_heatmap(data, latitude_col='latitud', longitude_col='longitud',
                   title='Densidad de Casos de Dengue'):
    """
    Crea un mapa de calor de densidad de casos
    
    Args:
        data: DataFrame con datos de ubicación
        latitude_col: Columna de latitud
        longitude_col: Columna de longitud
        title: Título del mapa
    
    Returns:
        Mapa de Folium con heatmap
    """
    if data is None or len(data) == 0:
        return None
    
    # Crear mapa base
    m = folium.Map(
        location=[data[latitude_col].mean(), data[longitude_col].mean()],
        zoom_start=6,
        tiles='CartoDB positron'
    )
    
    # Preparar datos para heatmap
    heat_data = [[row[latitude_col], row[longitude_col]] for idx, row in data.iterrows()]
    
    # Agregar capa de heatmap
    plugins.HeatMap(
        heat_data,
        radius=15,
        blur=10,
        max_zoom=1,
        min_opacity=0.5
    ).add_to(m)
    
    return m

def create_marker_map(data, name_col='departamento', value_col='casos',
                      latitude_col='latitud', longitude_col='longitud'):
    """
    Crea un mapa con marcadores circulares
    
    Args:
        data: DataFrame con datos
        name_col: Columna de nombres
        value_col: Columna de valores
        latitude_col: Columna de latitud
        longitude_col: Columna de longitud
    
    Returns:
        Mapa de Folium con marcadores
    """
    if data is None or len(data) == 0:
        return None
    
    # Crear mapa base centrado en Perú
    m = folium.Map(
        location=[-9.19, -75.015],
        zoom_start=5,
        tiles='CartoDB positron'
    )
    
    # Normalizar tamaños de marcadores
    max_value = data[value_col].max()
    min_value = data[value_col].min()
    
    for idx, row in data.iterrows():
        if pd.notna(row[latitude_col]) and pd.notna(row[longitude_col]):
            # Calcular radio del marcador
            if max_value > min_value:
                radius = 5 + (row[value_col] - min_value) / (max_value - min_value) * 20
            else:
                radius = 10
            
            # Crear popup con información
            popup_html = f"""
            <div style="font-family: 'Source Sans Pro', sans-serif;">
                <h4 style="color: #0077C8;">{row[name_col]}</h4>
                <p><strong>Casos:</strong> {int(row[value_col])}</p>
            </div>
            """
            
            folium.CircleMarker(
                location=[row[latitude_col], row[longitude_col]],
                radius=radius,
                color='#0077C8',
                fill=True,
                fillColor='#5B9BD5',
                fillOpacity=0.7,
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{row[name_col]}: {int(row[value_col])} casos"
            ).add_to(m)
    
    return m

def create_drilldown_map(geodata_dict, df_casos, level='departamento'):
    """
    Crea un mapa con funcionalidad de drill-down
    
    Args:
        geodata_dict: Diccionario con geodata por nivel
        df_casos: DataFrame con datos de casos
        level: Nivel inicial ('departamento', 'provincia', 'distrito')
    
    Returns:
        Mapa de Folium con drill-down
    """
    if level == 'departamento':
        return create_department_map(
            geodata_dict.get('departamento'),
            df_casos.groupby('departamento').size().reset_index(name='casos')
        )
    elif level == 'provincia':
        return create_province_map(
            geodata_dict.get('provincia'),
            df_casos.groupby('provincia').size().reset_index(name='casos')
        )
    elif level == 'distrito':
        return create_district_map(
            geodata_dict.get('distrito'),
            df_casos.groupby('distrito').size().reset_index(name='casos')
        )
    else:
        return None