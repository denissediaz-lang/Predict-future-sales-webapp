"""Tarjetas de KPIs del Dashboard."""

import streamlit as st

from services.data import Indicadores, cargar_productos, cargar_tiendas


def _variacion(valor: float, total: float, activos: bool) -> str | None:
    """Variación porcentual del valor filtrado contra el total.

    Args:
        valor: KPI con filtros.
        total: Mismo KPI sin filtros.
        activos: Si hay filtros activos.

    Returns:
        Texto como "-35.2 % vs. total", o None sin filtros.
    """
    if not activos or total == 0:
        return None
    return f"{(valor / total - 1) * 100:+.1f} % vs. total"


def _recortar(texto: str, largo: int = 34) -> str:
    """Acorta un nombre largo para que quepa en la tarjeta.

    Args:
        texto: Nombre completo.
        largo: Número máximo de caracteres.

    Returns:
        Texto recortado con "…" si hace falta.
    """
    return texto if len(texto) <= largo else texto[:largo - 1] + "…"


def mostrar_kpis(
    filtrado: Indicadores, total: Indicadores, activos: bool
) -> None:
    """Dibuja los KPIs; con filtros, cada uno muestra su variación.

    Args:
        filtrado: KPIs con los filtros aplicados.
        total: KPIs de todos los datos.
        activos: Si hay filtros activos.
    """
    tiendas = cargar_tiendas()
    productos = cargar_productos()
    columnas = st.columns(5)
    with columnas[0]:
        st.metric(
            "Unidades vendidas", f"{filtrado.unidades:,.0f}",
            delta=_variacion(filtrado.unidades, total.unidades, activos),
            delta_color="off", border=True,
        )
    with columnas[1]:
        st.metric(
            "Ingresos (rublos)", f"{filtrado.ingresos / 1e6:,.1f} M",
            delta=_variacion(filtrado.ingresos, total.ingresos, activos),
            delta_color="off", border=True,
        )
    with columnas[2]:
        st.metric(
            "Ventas mensuales promedio",
            f"{filtrado.promedio_mensual:,.0f} u.",
            delta=_variacion(filtrado.promedio_mensual,
                             total.promedio_mensual, activos),
            delta_color="off", border=True,
            help="Unidades vendidas divididas entre los meses del rango.",
        )
    with columnas[3]:
        nombre = (tiendas.loc[filtrado.tienda_top, "etiqueta"]
                  if filtrado.tienda_top is not None else "—")
        st.metric(
            "Tienda con más ventas", _recortar(nombre),
            delta=_variacion(filtrado.unidades_tienda_top,
                             total.unidades_tienda_top, activos),
            delta_color="off", border=True,
            help=f"{nombre}: {filtrado.unidades_tienda_top:,.0f} unidades. "
            "La variación compara sus unidades con las de la tienda líder "
            "del total.",
        )
    with columnas[4]:
        nombre = (productos.loc[filtrado.producto_top, "etiqueta"]
                  if filtrado.producto_top is not None else "—")
        st.metric(
            "Producto con más ventas", _recortar(nombre),
            delta=_variacion(filtrado.unidades_producto_top,
                             total.unidades_producto_top, activos),
            delta_color="off", border=True,
            help=f"{nombre}: {filtrado.unidades_producto_top:,.0f} "
            "unidades. La variación compara sus unidades con las del "
            "producto líder del total.",
        )
