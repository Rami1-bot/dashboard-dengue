"""
Módulo de gráficos para el Dashboard de Vigilancia Epidemiológica
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def create_bar_chart(data, x_col, y_col, title, color_col=None, orientation='v', color_scale='Blues'):
    """
    Crea un gráfico de barras personalizado
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        title: Título del gráfico
        color_col: Columna para color (opcional)
        orientation: 'v' para vertical, 'h' para horizontal
        color_scale: Escala de colores de Plotly
    """
    if orientation == 'h':
        fig = px.bar(
            data,
            x=y_col,
            y=x_col,
            orientation='h',
            color=color_col if color_col else y_col,
            color_continuous_scale=color_scale,
            title=title,
            labels={x_col: x_col.replace('_', ' ').title(), 
                   y_col: y_col.replace('_', ' ').title()}
        )
    else:
        fig = px.bar(
            data,
            x=x_col,
            y=y_col,
            color=color_col if color_col else y_col,
            color_continuous_scale=color_scale,
            title=title,
            labels={x_col: x_col.replace('_', ' ').title(), 
                   y_col: y_col.replace('_', ' ').title()}
        )
    
    fig.update_layout(
        showlegend=False,
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig

def create_line_chart(data, x_col, y_col, title, markers=True, line_color='#0077C8'):
    """
    Crea un gráfico de líneas personalizado
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        title: Título del gráfico
        markers: Mostrar marcadores
        line_color: Color de la línea
    """
    fig = px.line(
        data,
        x=x_col,
        y=y_col,
        title=title,
        markers=markers,
        labels={x_col: x_col.replace('_', ' ').title(), 
               y_col: y_col.replace('_', ' ').title()}
    )
    
    fig.update_traces(
        line=dict(color=line_color, width=3),
        marker=dict(size=8, color=line_color)
    )
    
    fig.update_layout(
        showlegend=False,
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig

def create_area_chart(data, x_col, y_col, title, fill_color='#5B9BD5'):
    """
    Crea un gráfico de área personalizado
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        title: Título del gráfico
        fill_color: Color de relleno
    """
    fig = px.area(
        data,
        x=x_col,
        y=y_col,
        title=title,
        labels={x_col: x_col.replace('_', ' ').title(), 
               y_col: y_col.replace('_', ' ').title()}
    )
    
    fig.update_traces(
        fill='tozeroy',
        line=dict(color=fill_color, width=2),
        fillcolor=fill_color.replace(')', ', 0.3)')
    )
    
    fig.update_layout(
        showlegend=False,
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig

def create_heatmap(data, x_col, y_col, values_col, title):
    """
    Crea un mapa de calor personalizado
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        values_col: Columna de valores
        title: Título del gráfico
    """
    pivot_data = data.pivot_table(
        index=y_col,
        columns=x_col,
        values=values_col,
        aggfunc='count',
        fill_value=0
    )
    
    fig = go.Figure(data=go.Heatmap(
        z=pivot_data.values,
        x=pivot_data.columns,
        y=pivot_data.index,
        colorscale='RdYlGn_r',
        colorbar=dict(title='Casos'),
        hovertemplate='Semana: %{x}<br>Año: %{y}<br>Casos: %{z}<extra></extra>'
    ))
    
    fig.update_layout(
        title=title,
        xaxis_title=x_col.replace('_', ' ').title(),
        yaxis_title=y_col.replace('_', ' ').title(),
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig

def create_stacked_bar(data, x_col, y_col, categories, title):
    """
    Crea un gráfico de barras apiladas
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        categories: Lista de categorías para apilar
        title: Título del gráfico
    """
    fig = go.Figure()
    
    colors = ['#5B9BD5', '#dc3545', '#28a745', '#ffc107', '#6c757d']
    
    for i, category in enumerate(categories):
        category_data = data[data[y_col] == category]
        fig.add_trace(go.Bar(
            name=category,
            x=category_data[x_col],
            y=category_data['count'],
            marker_color=colors[i % len(colors)]
        ))
    
    fig.update_layout(
        title=title,
        barmode='stack',
        xaxis_title=x_col.replace('_', ' ').title(),
        yaxis_title='Número de Casos',
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    return fig

def create_pie_chart(data, names_col, values_col, title):
    """
    Crea un gráfico de pastel
    
    Args:
        data: DataFrame con los datos
        names_col: Columna para nombres
        values_col: Columna para valores
        title: Título del gráfico
    """
    fig = px.pie(
        data,
        names=names_col,
        values=values_col,
        title=title,
        hole=0.3,
        color_discrete_sequence=px.colors.sequential.Blues
    )
    
    fig.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig

def create_scatter_plot(data, x_col, y_col, title, size_col=None, color_col=None):
    """
    Crea un gráfico de dispersión
    
    Args:
        data: DataFrame con los datos
        x_col: Columna para eje X
        y_col: Columna para eje Y
        title: Título del gráfico
        size_col: Columna para tamaño de puntos (opcional)
        color_col: Columna para color de puntos (opcional)
    """
    fig = px.scatter(
        data,
        x=x_col,
        y=y_col,
        size=size_col if size_col else None,
        color=color_col if color_col else None,
        title=title,
        labels={x_col: x_col.replace('_', ' ').title(), 
               y_col: y_col.replace('_', ' ').title()}
    )
    
    fig.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
        title_font=dict(size=16, color='#0077C8'),
        font=dict(family='Source Sans Pro', size=12, color='#4A4A4A')
    )
    
    return fig