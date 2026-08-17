"""
Módulos del Dashboard de Vigilancia Epidemiológica
"""
from .data_loader import load_data, load_geodata
from .filters import apply_filters, create_year_filter, create_week_filter
from .charts import (
    create_bar_chart, 
    create_line_chart, 
    create_area_chart,
    create_heatmap,
    create_stacked_bar,
    create_pie_chart,
    create_scatter_plot
)
from .maps import (
    create_department_map,
    create_province_map,
    create_district_map,
    create_heatmap as create_geo_heatmap,
    create_marker_map,
    create_drilldown_map
)
from .utils import (
    format_number,
    format_float,
    get_image_base64, 
    get_icon_html,
    calcular_tasa_crecimiento,
    generar_resumen_ejecutivo,
    get_tendencia_info,
    get_color_by_value,
    color_casos,
    preparar_geodata_para_folium
)

__all__ = [
    # Data Loader
    'load_data',
    'load_geodata',
    
    # Filters
    'apply_filters',
    'create_year_filter',
    'create_week_filter',
    
    # Charts
    'create_bar_chart',
    'create_line_chart',
    'create_area_chart',
    'create_heatmap',
    'create_stacked_bar',
    'create_pie_chart',
    'create_scatter_plot',
    
    # Maps
    'create_department_map',
    'create_province_map',
    'create_district_map',
    'create_geo_heatmap',
    'create_marker_map',
    'create_drilldown_map',
    
    # Utils
    'format_number',
    'format_float',
    'get_image_base64',
    'get_icon_html',
    'calcular_tasa_crecimiento',
    'generar_resumen_ejecutivo',
    'get_tendencia_info',
    'get_color_by_value',
    'color_casos',
    'preparar_geodata_para_folium'
]