"""Configuración de la web app: rutas, URL del API, menú y nombres."""
"""Importando las librerias"""
import os
from pathlib import Path

# --- Rutas -----------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"
ARCHIVO_VENTAS = DATA / "ventas_mensuales.parquet"
ARCHIVO_TIENDAS = DATA / "tiendas.csv"
ARCHIVO_CATEGORIAS = DATA / "categorias.csv"
ARCHIVO_PRODUCTOS = DATA / "productos.csv"

# --- API de predicción -----------------------------------------------------
API_URL = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_API = 30  # Segundos de espera antes de declarar timeout
TIMEOUT_SALUD = 3  # Segundos para consultar /health desde el menú

# --- Menú lateral ----------------------------------------------------------
MENU = [
    {
        "clave": "dashboard",
        "icono": ":material/monitoring:",
        "nombre": "Dashboard",
        "descripcion": "Analítica de las ventas históricas",
    },
    {
        "clave": "prediccion",
        "icono": ":material/online_prediction:",
        "nombre": "Predicción",
        "descripcion": "Estimación con el API, una o varias "
        "combinaciones tienda-producto",
    },
]

# --- Meses -----------------------------------------------------------------
PRIMER_MES = 0  # Enero 2013
ULTIMO_MES = 33  # Octubre 2015 (último mes con ventas)
MES_PRONOSTICO = 34  # Noviembre 2015: único mes que permite el formulario
MESES_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep",
            "Oct", "Nov", "Dic"]
MESES_ES_LARGO = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                  "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre",
                  "Diciembre"]


def nombre_mes(date_block_num: int, largo: bool = False) -> str:
    """Convierte date_block_num en texto (0 = enero 2013).

    Args:
        date_block_num: Número de mes del dataset.
        largo: Si es True usa el nombre completo del mes.

    Returns:
        Texto como "Nov 2015" o "Noviembre 2015".
    """
    anio = 2013 + date_block_num // 12
    meses = MESES_ES_LARGO if largo else MESES_ES
    return f"{meses[date_block_num % 12]} {anio}"


# --- Nombres en español para negocio ---------------------------------------
NOMBRES_COLUMNAS = {
    "date_block_num": "Mes (n.º)",
    "mes": "Mes",
    "shop_id": "ID tienda",
    "tienda": "Tienda",
    "ciudad": "Ciudad",
    "item_id": "ID producto",
    "producto": "Producto",
    "item_category_id": "ID categoría",
    "categoria": "Categoría",
    "familia": "Familia",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (rublos)",
}

# --- Formulario de predicción ----------------------------------------------
CODIGO_NA = "NA"  # Opción "No disponible"; se envía como null
MIN_PARES = 1
MAX_PARES = 8

# Secciones plegables del formulario y sus variables
SECCIONES = {
    "tienda_producto": "Tienda y producto",
    "mes": "Mes a predecir",
    "historial": "Historial de ventas",
    "precio": "Precio",
}

# Variables de historia que recibe el API (todas aceptan null)
VARIABLES_HISTORIA = {
    "lag_par_1": {
        "etiqueta": "Ventas del par, mes anterior",
        "ayuda": "Unidades de este producto en esta tienda en octubre "
        "2015, recortadas a [0, 20] como en el entrenamiento.",
        "seccion": "historial",
    },
    "lag_par_2": {
        "etiqueta": "Ventas del par, hace 2 meses",
        "ayuda": "Unidades del par en septiembre 2015 (recortadas a "
        "[0, 20]).",
        "seccion": "historial",
    },
    "lag_par_3": {
        "etiqueta": "Ventas del par, hace 3 meses",
        "ayuda": "Unidades del par en agosto 2015 (recortadas a [0, 20]).",
        "seccion": "historial",
    },
    "lag_item_1": {
        "etiqueta": "Ventas del producto (todas las tiendas), mes "
        "anterior",
        "ayuda": "Unidades del producto en todas las tiendas en octubre "
        "2015 (negativo = devoluciones).",
        "seccion": "historial",
    },
    "lag_tienda_1": {
        "etiqueta": "Ventas de la tienda, mes anterior",
        "ayuda": "Unidades totales de la tienda en octubre 2015.",
        "seccion": "historial",
    },
    "lag_categoria_1": {
        "etiqueta": "Ventas de la categoría, mes anterior",
        "ayuda": "Unidades totales de la categoría del producto en "
        "octubre 2015.",
        "seccion": "historial",
    },
    "precio_hist_item": {
        "etiqueta": "Precio histórico del producto (rublos)",
        "ayuda": "Precio promedio del producto, ponderado por unidades, "
        "en los meses anteriores. No disponible si nunca se vendió.",
        "seccion": "precio",
    },
}

# Lags del par: k meses antes del mes a predecir
LAGS_PAR = {"lag_par_1": 1, "lag_par_2": 2, "lag_par_3": 3}
RECORTE_PAR = (0, 20)  # Rango de las ventas del par (igual al objetivo)

# --- Identidad visual ------------------------------------------------------
# Paleta sobria: azul como serie principal, naranja como segunda medida y
# escala secuencial azul para el heatmap. Pasos distintos por tema.
PALETA = {
    "light": {
        "serie": "#257de0",
        "serie_2": "#f47230",
        "texto": "#191919",
        "texto_2": "#666666",
        "rejilla": "#e6e6e6",
        "superficie": "#ffffff",
        "secuencial": ["#eef5fd", "#9dc8f7", "#338ced", "#1b64be",
                       "#0e3d7e"],
    },
    "dark": {
        "serie": "#338ced",
        "serie_2": "#e76624",
        "texto": "#efefef",
        "texto_2": "#9c9c9c",
        "rejilla": "#333333",
        "superficie": "#191919",
        "secuencial": ["#1d2530", "#0f4a96", "#2370cd", "#519ced",
                       "#b6d5f8"],
    },
}
