"""Carga de datos (con caché), filtros, agregaciones e historial del par.

Esta capa no dibuja nada: solo devuelve DataFrames, diccionarios y números.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

from core.config import (
    ARCHIVO_CATEGORIAS,
    ARCHIVO_PRODUCTOS,
    ARCHIVO_TIENDAS,
    ARCHIVO_VENTAS,
    LAGS_PAR,
    MES_PRONOSTICO,
    RECORTE_PAR,
    nombre_mes,
)

# --- Carga -----------------------------------------------------------------


@st.cache_data(show_spinner="Cargando ventas…")
def cargar_ventas() -> pd.DataFrame:
    """Lee las ventas mensuales por tienda y producto.

    Returns:
        DataFrame con date_block_num, shop_id, item_id, item_category_id,
        unidades, ingresos, anio y mes_del_anio.
    """
    ventas = pd.read_parquet(ARCHIVO_VENTAS)
    # Tipos con margen para operar (el archivo usa int8/int16 para pesar
    # menos)
    ventas = ventas.astype({"date_block_num": "int16", "shop_id": "int16",
                            "item_id": "int32",
                            "item_category_id": "int16"})
    ventas["anio"] = (2013 + ventas["date_block_num"] // 12).astype("int16")
    ventas["mes_del_anio"] = (ventas["date_block_num"] % 12 + 1).astype(
        "int8")
    return ventas


@st.cache_data
def cargar_tiendas() -> pd.DataFrame:
    """Lee el catálogo de tiendas con la etiqueta "ID · nombre".

    Returns:
        DataFrame indexado por shop_id.
    """
    tiendas = pd.read_csv(ARCHIVO_TIENDAS)
    tiendas["etiqueta"] = (tiendas["shop_id"].astype(str) + " · "
                           + tiendas["nombre"])
    return tiendas.set_index("shop_id")


@st.cache_data
def cargar_categorias() -> pd.DataFrame:
    """Lee el catálogo de categorías con la etiqueta "ID · nombre".

    Returns:
        DataFrame indexado por item_category_id.
    """
    categorias = pd.read_csv(ARCHIVO_CATEGORIAS)
    categorias["etiqueta"] = (categorias["item_category_id"].astype(str)
                              + " · " + categorias["nombre"])
    return categorias.set_index("item_category_id")


@st.cache_data(show_spinner="Cargando productos…")
def cargar_productos() -> pd.DataFrame:
    """Lee el catálogo de productos con la etiqueta "ID · nombre".

    Returns:
        DataFrame indexado por item_id.
    """
    productos = pd.read_csv(ARCHIVO_PRODUCTOS)
    productos["etiqueta"] = (productos["item_id"].astype(str) + " · "
                             + productos["nombre"])
    return productos.set_index("item_id")


# --- Filtros y agregaciones del Dashboard ---------------------------------


def filtrar(
    ventas: pd.DataFrame,
    tiendas: list[int],
    categorias: list[int],
    meses: tuple[int, int],
) -> pd.DataFrame:
    """Aplica los filtros del Dashboard.

    Args:
        ventas: Ventas mensuales.
        tiendas: IDs de tienda (lista vacía = todas).
        categorias: IDs de categoría (lista vacía = todas).
        meses: Primer y último date_block_num del rango.

    Returns:
        Ventas filtradas.
    """
    mascara = ventas["date_block_num"].between(*meses)
    if tiendas:
        mascara &= ventas["shop_id"].isin(tiendas)
    if categorias:
        mascara &= ventas["item_category_id"].isin(categorias)
    return ventas[mascara]


@dataclass(frozen=True)
class Indicadores:
    """KPIs del Dashboard.

    Attributes:
        unidades: Unidades vendidas.
        ingresos: Ingresos en rublos.
        promedio_mensual: Unidades promedio por mes del rango.
        tienda_top: ID de la tienda con más unidades (None si no hay).
        unidades_tienda_top: Unidades de esa tienda.
        producto_top: ID del producto con más unidades (None si no hay).
        unidades_producto_top: Unidades de ese producto.
    """

    unidades: float
    ingresos: float
    promedio_mensual: float
    tienda_top: int | None
    unidades_tienda_top: float
    producto_top: int | None
    unidades_producto_top: float


def calcular_indicadores(ventas: pd.DataFrame, n_meses: int) -> Indicadores:
    """Calcula los KPIs de un conjunto de ventas.

    Args:
        ventas: Ventas (filtradas o totales).
        n_meses: Número de meses del rango, para el promedio mensual.

    Returns:
        Indicadores calculados.
    """
    if ventas.empty:
        return Indicadores(0.0, 0.0, 0.0, None, 0.0, None, 0.0)
    por_tienda = ventas.groupby("shop_id")["unidades"].sum()
    por_producto = ventas.groupby("item_id")["unidades"].sum()
    unidades = float(ventas["unidades"].sum())
    return Indicadores(
        unidades=unidades,
        ingresos=float(ventas["ingresos"].sum()),
        promedio_mensual=unidades / max(n_meses, 1),
        tienda_top=int(por_tienda.idxmax()),
        unidades_tienda_top=float(por_tienda.max()),
        producto_top=int(por_producto.idxmax()),
        unidades_producto_top=float(por_producto.max()),
    )


def ventas_por_mes(ventas: pd.DataFrame) -> pd.DataFrame:
    """Suma unidades e ingresos por mes.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con date_block_num, mes, unidades e ingresos.
    """
    serie = (ventas.groupby("date_block_num")[["unidades", "ingresos"]]
             .sum().reset_index())
    serie["mes"] = serie["date_block_num"].map(nombre_mes)
    return serie


def ventas_por_tienda(ventas: pd.DataFrame) -> pd.DataFrame:
    """Suma unidades por tienda, de mayor a menor.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con shop_id, tienda y unidades.
    """
    tiendas = cargar_tiendas()
    tabla = (ventas.groupby("shop_id")["unidades"].sum()
             .sort_values(ascending=False).reset_index())
    tabla["tienda"] = tabla["shop_id"].map(tiendas["etiqueta"])
    return tabla


def ventas_por_categoria(ventas: pd.DataFrame) -> pd.DataFrame:
    """Suma unidades por categoría, de mayor a menor.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con item_category_id, categoria y unidades.
    """
    categorias = cargar_categorias()
    tabla = (ventas.groupby("item_category_id")["unidades"].sum()
             .sort_values(ascending=False).reset_index())
    tabla["categoria"] = tabla["item_category_id"].map(
        categorias["etiqueta"])
    return tabla


def productos_mas_vendidos(ventas: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Devuelve los n productos con más unidades.

    Args:
        ventas: Ventas filtradas.
        n: Número de productos.

    Returns:
        DataFrame con item_id, producto y unidades.
    """
    productos = cargar_productos()
    tabla = (ventas.groupby("item_id")["unidades"].sum().nlargest(n)
             .reset_index())
    tabla["producto"] = tabla["item_id"].map(productos["etiqueta"])
    return tabla


def matriz_tienda_mes(ventas: pd.DataFrame) -> pd.DataFrame:
    """Unidades por tienda (filas) y mes (columnas) para el heatmap.

    Las tiendas se ordenan de mayor a menor venta total.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con etiquetas de tienda como índice y meses como columnas.
    """
    tiendas = cargar_tiendas()
    matriz = ventas.pivot_table(index="shop_id", columns="date_block_num",
                                values="unidades", aggfunc="sum")
    matriz = matriz.loc[matriz.sum(axis=1).sort_values(
        ascending=False).index]
    matriz.index = matriz.index.map(tiendas["etiqueta"])
    matriz.columns = [nombre_mes(int(m)) for m in matriz.columns]
    return matriz


def estacionalidad(ventas: pd.DataFrame) -> pd.DataFrame:
    """Promedio de unidades e ingresos por mes del año.

    Primero se suman las ventas de cada mes calendario (por ejemplo, enero
    2013) y luego se promedian los meses del mismo nombre.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con mes_del_anio, mes, unidades, ingresos y n_anios.
    """
    mensual = (ventas.groupby(["anio", "mes_del_anio"])
               [["unidades", "ingresos"]].sum().reset_index())
    tabla = (mensual.groupby("mes_del_anio")
             .agg(unidades=("unidades", "mean"),
                  ingresos=("ingresos", "mean"),
                  n_anios=("anio", "nunique"))
             .reset_index())
    tabla["mes"] = tabla["mes_del_anio"].map(lambda m: nombre_mes(m - 1)[:3])
    return tabla


def tabla_detalle(ventas: pd.DataFrame) -> pd.DataFrame:
    """Prepara los datos filtrados con nombres en español.

    Args:
        ventas: Ventas filtradas.

    Returns:
        DataFrame con mes, tienda, categoría, producto, unidades e ingresos.
    """
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    productos = cargar_productos()
    tabla = ventas[["date_block_num", "shop_id", "item_category_id",
                    "item_id", "unidades", "ingresos"]].copy()
    tabla.insert(1, "mes", tabla["date_block_num"].map(nombre_mes))
    tabla.insert(3, "tienda", tabla["shop_id"].map(tiendas["nombre"]))
    tabla.insert(5, "categoria",
                 tabla["item_category_id"].map(categorias["nombre"]))
    tabla.insert(7, "producto", tabla["item_id"].map(productos["nombre"]))
    return tabla.sort_values(["date_block_num", "shop_id", "item_id"])


# --- Historial para el formulario de predicción ---------------------------


@dataclass(frozen=True)
class HistorialPar:
    """Variables de historia de un par para el mes a predecir.

    Se calculan igual que LagFeatures del pipeline, con las ventas hasta el
    mes anterior.

    Attributes:
        valores: lag_par_1..3, lag_item_1, lag_tienda_1, lag_categoria_1 y
            precio_hist_item (None si no existe).
        primera_venta_par: Mes de la primera venta del par (None si nunca).
        primera_venta_item: Mes de la primera venta del producto.
    """

    valores: dict[str, float | None]
    primera_venta_par: int | None
    primera_venta_item: int | None


@st.cache_data
def historial_par(
    shop_id: int, item_id: int, mes: int = MES_PRONOSTICO
) -> HistorialPar:
    """Calcula las variables de historia de un par para un mes.

    Args:
        shop_id: ID de la tienda.
        item_id: ID del producto.
        mes: Mes a predecir (date_block_num).

    Returns:
        Historial del par.
    """
    ventas = cargar_ventas()
    productos = cargar_productos()
    previas = ventas[ventas["date_block_num"] < mes]
    del_item = previas[previas["item_id"] == item_id]
    del_par = del_item[del_item["shop_id"] == shop_id]

    valores: dict[str, float | None] = {}
    par_mensual = del_par.groupby("date_block_num")["unidades"].sum()
    for columna, k in LAGS_PAR.items():
        valor = float(par_mensual.get(mes - k, 0.0))
        valores[columna] = float(np.clip(valor, *RECORTE_PAR))

    mes_anterior = previas[previas["date_block_num"] == mes - 1]
    valores["lag_item_1"] = float(
        del_item.loc[del_item["date_block_num"] == mes - 1,
                     "unidades"].sum())
    valores["lag_tienda_1"] = float(
        mes_anterior.loc[mes_anterior["shop_id"] == shop_id,
                         "unidades"].sum())
    categoria = int(productos.loc[item_id, "item_category_id"])
    valores["lag_categoria_1"] = float(
        mes_anterior.loc[mes_anterior["item_category_id"] == categoria,
                         "unidades"].sum())

    # Precio: ingresos / unidades de los meses con venta positiva
    positivas = del_item[del_item["unidades"] > 0]
    valores["precio_hist_item"] = (
        float(positivas["ingresos"].sum() / positivas["unidades"].sum())
        if not positivas.empty else None
    )
    return HistorialPar(
        valores=valores,
        primera_venta_par=(int(del_par["date_block_num"].min())
                           if not del_par.empty else None),
        primera_venta_item=(int(del_item["date_block_num"].min())
                            if not del_item.empty else None),
    )


@st.cache_data
def rangos_observados() -> dict[str, tuple[float, float]]:
    """Rango observado de cada variable de historia en los datos.

    Se usan como límites de los sliders.

    Returns:
        Diccionario variable -> (mínimo, máximo).
    """
    ventas = cargar_ventas()
    item_mes = ventas.groupby(["date_block_num", "item_id"])["unidades"].sum()
    tienda_mes = ventas.groupby(["date_block_num", "shop_id"])[
        "unidades"].sum()
    categoria_mes = ventas.groupby(["date_block_num", "item_category_id"])[
        "unidades"].sum()
    positivas = ventas[ventas["unidades"] > 0]
    acumulado = (positivas.groupby(["item_id", "date_block_num"])
                 [["ingresos", "unidades"]].sum()
                 .groupby(level="item_id").cumsum())
    precio = acumulado["ingresos"] / acumulado["unidades"]
    rango_par = (float(RECORTE_PAR[0]), float(RECORTE_PAR[1]))
    return {
        "lag_par_1": rango_par,
        "lag_par_2": rango_par,
        "lag_par_3": rango_par,
        "lag_item_1": (float(item_mes.min()), float(item_mes.max())),
        "lag_tienda_1": (float(tienda_mes.min()), float(tienda_mes.max())),
        "lag_categoria_1": (float(categoria_mes.min()),
                            float(categoria_mes.max())),
        "precio_hist_item": (float(np.floor(precio.min())),
                             float(np.ceil(precio.max()))),
    }


@st.cache_data
def valores_tipicos() -> dict[str, int]:
    """Combinación típica: tienda y producto más frecuentes.

    La frecuencia es el número de registros mensuales (meses con venta).

    Returns:
        Diccionario con shop_id e item_id.
    """
    ventas = cargar_ventas()
    return {
        "shop_id": int(ventas["shop_id"].value_counts().idxmax()),
        "item_id": int(ventas["item_id"].value_counts().idxmax()),
    }


@st.cache_data
def producto_tipico_por_categoria() -> dict[int, int]:
    """Producto más frecuente (más registros) de cada categoría.

    Returns:
        Diccionario item_category_id -> item_id.
    """
    ventas = cargar_ventas()
    conteo = (ventas.groupby(["item_category_id", "item_id"]).size()
              .reset_index(name="n")
              .sort_values(["item_category_id", "n"],
                           ascending=[True, False]))
    primero = conteo.drop_duplicates("item_category_id")
    return dict(zip(primero["item_category_id"].astype(int),
                    primero["item_id"].astype(int)))


@st.cache_data
def productos_de_categoria(item_category_id: int) -> list[int]:
    """Productos del catálogo que pertenecen a una categoría.

    Args:
        item_category_id: ID de la categoría.

    Returns:
        Lista de item_id ordenada.
    """
    productos = cargar_productos()
    return sorted(productos.index[
        productos["item_category_id"] == item_category_id].tolist())
