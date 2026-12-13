"""Menú lateral con una tarjeta por sección."""

import streamlit as st

from core.config import API_URL, MENU
from services.api import api_activo


def _seleccionar(clave: str) -> None:
    """Guarda la sección elegida.

    Args:
        clave: Clave de la sección del menú.
    """
    st.session_state["seccion"] = clave


def mostrar_menu() -> str:
    """Dibuja las tarjetas del menú y devuelve la sección activa.

    Cada tarjeta tiene ícono, nombre y una frase descriptiva. La tarjeta
    activa se resalta con el color principal del tema.

    Returns:
        Clave de la sección activa.
    """
    st.session_state.setdefault("seccion", MENU[0]["clave"])
    with st.sidebar:
        st.markdown("### Predict Future Sales")
        st.caption("Ventas de tiendas 1C (Rusia), enero 2013 – octubre 2015")
        for opcion in MENU:
            activa = st.session_state["seccion"] == opcion["clave"]
            with st.container(border=True):
                st.button(
                    opcion["nombre"],
                    icon=opcion["icono"],
                    key=f"menu_{opcion['clave']}",
                    type="primary" if activa else "secondary",
                    width="stretch",
                    on_click=_seleccionar,
                    args=(opcion["clave"],),
                )
                st.caption(opcion["descripcion"])
        st.divider()
        if api_activo():
            st.caption(f":material/check_circle: API conectado ({API_URL})")
        else:
            st.caption(
                f":material/error: API sin conexión ({API_URL}). El "
                "Dashboard funciona; la Predicción necesita el API."
            )
    return st.session_state["seccion"]
