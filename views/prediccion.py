"""Vista Predicción: una o varias combinaciones tienda-producto.

Usa el API (no carga el modelo). Antes de enviar, revisa la coherencia de
cada combinación.
"""

import streamlit as st

from components.formularios import (
    borrar,
    formulario_uno,
    leer_fila,
    matriz_pares,
)
from components.resultados import modal_uno, modal_varios
from core.config import MAX_PARES, MIN_PARES
from services.api import ErrorAPI, predecir_uno, predecir_varios
from services.data import cargar_productos, cargar_tiendas, historial_par
from services.validacion import validar_fila

PREFIJO_UNO = "uno_"


def _describir(fila: dict) -> str:
    """Texto con la tienda y el producto de una fila.

    Args:
        fila: Fila con shop_id e item_id.

    Returns:
        Texto "tienda | producto".
    """
    tiendas = cargar_tiendas()
    productos = cargar_productos()
    return (f"{tiendas.loc[fila['shop_id'], 'etiqueta']} | "
            f"{productos.loc[fila['item_id'], 'etiqueta']}")


def _errores_de(fila: dict, categoria: int) -> list[str]:
    """Valida la coherencia de una fila con la historia de su par.

    Args:
        fila: Fila para el API.
        categoria: Categoría elegida en el formulario.

    Returns:
        Lista de errores de coherencia.
    """
    historial = historial_par(fila["shop_id"], fila["item_id"])
    return validar_fila(fila, historial, categoria)


def _mostrar_error_api(error: ErrorAPI) -> None:
    """Muestra el mensaje del error del API según su tipo.

    Args:
        error: Error lanzado por services/api.py.
    """
    iconos = {
        "conexion": ":material/cloud_off:",
        "timeout": ":material/timer_off:",
        "validacion": ":material/rule:",
        "servidor": ":material/error:",
    }
    st.error(error.mensaje, icon=iconos.get(error.tipo))


def _seccion_uno() -> None:
    """Formulario y botón de una combinación."""
    formulario_uno(PREFIJO_UNO)
    if st.button("Predecir", type="primary", icon=":material/insights:"):
        fila, categoria = leer_fila(PREFIJO_UNO)
        errores = _errores_de(fila, categoria)
        if errores:
            st.error("Revise la combinación:\n\n- " + "\n- ".join(errores))
            return
        try:
            with st.spinner("Consultando el API…"):
                resultado = predecir_uno(fila)
        except ErrorAPI as error:
            _mostrar_error_api(error)
            return
        modal_uno(resultado, _describir(fila))


def _agregar_par() -> None:
    """Agrega un par típico al final (máximo 8)."""
    pares = st.session_state["pares"]
    if len(pares) < MAX_PARES:
        pares.append(max(pares, default=0) + 1)


def _quitar_par() -> None:
    """Quita el último par (mínimo 1) y borra su estado."""
    pares = st.session_state["pares"]
    if len(pares) > MIN_PARES:
        borrar(f"par{pares.pop()}_")


def _seccion_varios() -> None:
    """Matriz de pares, botones + y - y botón de predicción."""
    st.session_state.setdefault("pares", [1])
    pares = st.session_state["pares"]
    prefijos = [f"par{p}_" for p in pares]

    col_mas, col_menos, col_info = st.columns([1, 1, 6],
                                              vertical_alignment="center")
    col_mas.button("+", key="agregar_par", on_click=_agregar_par,
                   disabled=len(pares) >= MAX_PARES, width="stretch",
                   help="Agrega un par típico al final.")
    col_menos.button("-", key="quitar_par", on_click=_quitar_par,
                     disabled=len(pares) <= MIN_PARES, width="stretch",
                     help="Quita el último par.")
    col_info.caption(f"{len(pares)} de {MAX_PARES} pares.")

    matriz_pares(prefijos)

    n = len(pares)
    etiqueta = f"Predecir {n} {'par' if n == 1 else 'pares'}"
    if st.button(etiqueta, type="primary", icon=":material/insights:"):
        filas, mensajes = [], []
        for i, prefijo in enumerate(prefijos):
            fila, categoria = leer_fila(prefijo)
            filas.append(fila)
            mensajes += [f"Par {i + 1}: {e}"
                         for e in _errores_de(fila, categoria)]
        if mensajes:
            st.error("Revise los pares:\n\n- " + "\n- ".join(mensajes))
            return
        try:
            with st.spinner("Consultando el API…"):
                resultados = predecir_varios(filas)
        except ErrorAPI as error:
            _mostrar_error_api(error)
            return
        modal_varios(resultados, [_describir(f) for f in filas])


def mostrar() -> None:
    """Arma la pantalla de Predicción."""
    st.title("Predicción de ventas mensuales")
    st.caption(
        "Estima las unidades que venderá un producto en una tienda en "
        "noviembre 2015 con el API del modelo (XGBoost). Las variables de "
        "historia se calculan solas desde el histórico al elegir la tienda "
        "y el producto; puede ajustarlas o marcarlas como «No disponible»."
    )
    una, varias = st.tabs(["Una combinación", "Varias combinaciones"])
    with una:
        _seccion_uno()
    with varias:
        _seccion_varios()
