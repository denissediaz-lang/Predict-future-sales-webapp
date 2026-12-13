"""Vista Dashboard: analítica de las ventas históricas.

Funciona sin el API: solo usa los datos agregados de data/.
"""

import streamlit as st

from components.filtros import mostrar_filtros
from components.graficas import (
    grafica_categorias,
    grafica_estacionalidad,
    grafica_evolucion,
    grafica_heatmap,
    grafica_productos,
    grafica_tiendas,
)
from components.kpis import mostrar_kpis
from core.config import NOMBRES_COLUMNAS, PRIMER_MES, ULTIMO_MES
from services.data import (
    calcular_indicadores,
    cargar_ventas,
    estacionalidad,
    filtrar,
    matriz_tienda_mes,
    productos_mas_vendidos,
    tabla_detalle,
    ventas_por_categoria,
    ventas_por_mes,
    ventas_por_tienda,
)


def mostrar() -> None:
    """Arma la pantalla del Dashboard."""
    st.title("Dashboard de ventas")
    st.caption(
        "Ventas históricas limpias (enero 2013 – octubre 2015), con la "
        "misma limpieza del análisis exploratorio. Las tiendas duplicadas "
        "0, 1 y 11 se unificaron con 57, 58 y 10. Los nombres se tradujeron "
        "del ruso y se muestran junto con su ID."
    )

    ventas = cargar_ventas()
    filtros = mostrar_filtros()
    filtradas = filtrar(ventas, filtros.tiendas, filtros.categorias,
                        filtros.meses)

    total = calcular_indicadores(ventas, ULTIMO_MES - PRIMER_MES + 1)
    indicadores = calcular_indicadores(filtradas, filtros.n_meses)
    mostrar_kpis(indicadores, total, filtros.activos)

    if filtradas.empty:
        st.info("No hay ventas con los filtros elegidos.")
        return

    st.subheader("1. Evolución mensual de las ventas")
    st.caption("Unidades vendidas por mes. En los datos completos, "
               "diciembre concentra los picos y la tendencia es a la baja "
               "(hallazgo del EDA).")
    grafica_evolucion(ventas_por_mes(filtradas))

    st.subheader("2. Ventas por tienda")
    st.caption("Unidades vendidas por tienda, de mayor a menor.")
    grafica_tiendas(ventas_por_tienda(filtradas))

    st.subheader("3. Ventas por categoría")
    st.caption("Las 15 categorías con más unidades; el resto se agrupa.")
    grafica_categorias(ventas_por_categoria(filtradas))

    st.subheader("3b. Productos más vendidos")
    st.caption("Los 10 productos con más unidades en la selección.")
    grafica_productos(productos_mas_vendidos(filtradas))

    st.subheader("4. Ventas por tienda y mes")
    st.caption("Unidades por tienda (filas, de mayor a menor) y mes. Las "
               "celdas vacías son meses sin ventas de la tienda.")
    grafica_heatmap(matriz_tienda_mes(filtradas))

    st.subheader("5. Estacionalidad")
    st.caption("Promedio por mes del año, primero sumando cada mes "
               "calendario. Con el rango completo, noviembre y diciembre "
               "promedian 2 años (2013 y 2014) y el resto 3; el tooltip "
               "indica cuántos años entran en cada barra.")
    grafica_estacionalidad(estacionalidad(filtradas))

    with st.expander(f"Datos filtrados ({len(filtradas):,} registros)"):
        detalle = tabla_detalle(filtradas).rename(columns=NOMBRES_COLUMNAS)
        st.dataframe(
            detalle, hide_index=True, width="stretch",
            column_config={
                NOMBRES_COLUMNAS["unidades"]: st.column_config.NumberColumn(
                    format="%,.0f"),
                NOMBRES_COLUMNAS["ingresos"]: st.column_config.NumberColumn(
                    format="%,.2f"),
            },
        )
