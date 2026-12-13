"""Gráficas del Dashboard (Plotly), con la paleta del tema activo.

Cada función recibe datos ya agregados por services/data.py y dibuja una
gráfica a todo el ancho. Marcas delgadas, rejilla tenue y tooltip en cada
marca; una sola medida por eje (sin doble eje Y).
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from components.tema import colores

ALTO_FILA = 18  # Píxeles por barra o fila del heatmap


def _estilo(fig: go.Figure, alto: int, titulo_y: str = "",
            titulo_x: str = "") -> go.Figure:
    """Aplica el estilo común: rejilla tenue, márgenes y tooltip.

    Args:
        fig: Figura de Plotly.
        alto: Alto en píxeles.
        titulo_y: Título del eje Y.
        titulo_x: Título del eje X.

    Returns:
        La misma figura con el estilo aplicado.
    """
    c = colores()
    fig.update_layout(
        height=alto,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
        showlegend=False,
        hoverlabel={"font_size": 13},
        bargap=0.25,
        separators=".,",
    )
    fig.update_xaxes(title_text=titulo_x, gridcolor=c["rejilla"],
                     zeroline=False, color=c["texto_2"])
    fig.update_yaxes(title_text=titulo_y, gridcolor=c["rejilla"],
                     zeroline=False, color=c["texto_2"])
    return fig


def _mostrar(fig: go.Figure) -> None:
    """Dibuja la figura a todo el ancho con el tema de Streamlit.

    Args:
        fig: Figura de Plotly.
    """
    st.plotly_chart(fig, theme="streamlit", width="stretch",
                    config={"displaylogo": False})


def _recortar(texto: str, largo: int = 45) -> str:
    """Acorta etiquetas largas del eje (el nombre completo va en el tooltip).

    Args:
        texto: Etiqueta completa.
        largo: Número máximo de caracteres.

    Returns:
        Etiqueta recortada.
    """
    return texto if len(texto) <= largo else texto[:largo - 1] + "…"


def grafica_evolucion(serie: pd.DataFrame) -> None:
    """Serie de tiempo de las unidades vendidas por mes.

    Args:
        serie: Salida de ventas_por_mes.
    """
    c = colores()
    fig = go.Figure(go.Scatter(
        x=serie["mes"], y=serie["unidades"], mode="lines+markers",
        line={"color": c["serie"], "width": 2},
        marker={"size": 8, "color": c["serie"]},
        hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
    ))
    fig.update_layout(hovermode="x")
    _mostrar(_estilo(fig, 380, "Unidades vendidas"))


def grafica_tiendas(tabla: pd.DataFrame) -> None:
    """Barras horizontales de unidades por tienda, de mayor a menor.

    Args:
        tabla: Salida de ventas_por_tienda.
    """
    c = colores()
    tabla = tabla.iloc[::-1]  # La mayor arriba
    fig = go.Figure(go.Bar(
        x=tabla["unidades"], y=tabla["tienda"].map(_recortar),
        orientation="h", marker={"color": c["serie"], "cornerradius": 4},
        customdata=tabla["tienda"],
        hovertemplate="%{customdata}<br>%{x:,.0f} unidades<extra></extra>",
    ))
    alto = max(300, ALTO_FILA * len(tabla) + 60)
    _mostrar(_estilo(fig, alto, titulo_x="Unidades vendidas"))


def grafica_categorias(tabla: pd.DataFrame, n: int = 15) -> None:
    """Barras de unidades por categoría (las n mayores y "Otras").

    Args:
        tabla: Salida de ventas_por_categoria.
        n: Número de categorías que se muestran por separado.
    """
    c = colores()
    principales = tabla.head(n)[["categoria", "unidades"]]
    resto = tabla.iloc[n:]["unidades"].sum()
    if len(tabla) > n:
        otras = pd.DataFrame({
            "categoria": [f"Otras ({len(tabla) - n} categorías)"],
            "unidades": [resto],
        })
        principales = pd.concat([principales, otras], ignore_index=True)
    principales = principales.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=principales["unidades"],
        y=principales["categoria"].map(_recortar),
        orientation="h", marker={"color": c["serie"], "cornerradius": 4},
        customdata=principales["categoria"],
        hovertemplate="%{customdata}<br>%{x:,.0f} unidades<extra></extra>",
    ))
    alto = max(300, ALTO_FILA * 1.4 * len(principales) + 60)
    _mostrar(_estilo(fig, int(alto), titulo_x="Unidades vendidas"))


def grafica_productos(tabla: pd.DataFrame) -> None:
    """Barras de los productos más vendidos.

    Args:
        tabla: Salida de productos_mas_vendidos.
    """
    c = colores()
    tabla = tabla.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=tabla["unidades"], y=tabla["producto"].map(_recortar),
        orientation="h", marker={"color": c["serie"], "cornerradius": 4},
        customdata=tabla["producto"],
        hovertemplate="%{customdata}<br>%{x:,.0f} unidades<extra></extra>",
    ))
    alto = max(300, int(ALTO_FILA * 1.6 * len(tabla)) + 60)
    _mostrar(_estilo(fig, alto, titulo_x="Unidades vendidas"))


def grafica_heatmap(matriz: pd.DataFrame) -> None:
    """Heatmap de unidades por tienda y mes (escala secuencial azul).

    Args:
        matriz: Salida de matriz_tienda_mes.
    """
    c = colores()
    pasos = c["secuencial"]
    escala = [[i / (len(pasos) - 1), color] for i, color in
              enumerate(pasos)]
    fig = go.Figure(go.Heatmap(
        z=matriz.to_numpy(), x=matriz.columns,
        y=[_recortar(t, 38) for t in matriz.index],
        customdata=[[t] * matriz.shape[1] for t in matriz.index],
        colorscale=escala, xgap=1, ygap=1,
        colorbar={"title": {"text": "Unidades"}, "thickness": 12},
        hovertemplate="%{customdata}<br>%{x}<br>%{z:,.0f} unidades"
        "<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed")  # La tienda mayor arriba
    alto = max(320, ALTO_FILA * len(matriz) + 80)
    fig = _estilo(fig, alto)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    _mostrar(fig)


def grafica_estacionalidad(tabla: pd.DataFrame) -> None:
    """Promedio por mes del año: unidades e ingresos en dos paneles.

    Args:
        tabla: Salida de estacionalidad.
    """
    c = colores()
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
        subplot_titles=("Unidades promedio por mes",
                        "Ingresos promedio por mes (millones de rublos)"),
    )
    anios = tabla["n_anios"]
    fig.add_trace(go.Bar(
        x=tabla["mes"], y=tabla["unidades"],
        marker={"color": c["serie"], "cornerradius": 4},
        customdata=anios,
        hovertemplate="%{x}<br>%{y:,.0f} unidades<br>promedio de "
        "%{customdata} años<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Bar(
        x=tabla["mes"], y=tabla["ingresos"] / 1e6,
        marker={"color": c["serie_2"], "cornerradius": 4},
        customdata=anios,
        hovertemplate="%{x}<br>%{y:,.1f} M de rublos<br>promedio de "
        "%{customdata} años<extra></extra>",
    ), row=2, col=1)
    fig = _estilo(fig, 560)
    fig.update_annotations(font_size=13, font_color=c["texto"])
    _mostrar(fig)
