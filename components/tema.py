"""Paleta de colores según el tema activo (claro u oscuro)."""

import streamlit as st

from core.config import PALETA


def tema_activo() -> str:
    """Devuelve el tema que está viendo el usuario.

    Returns:
        "light" o "dark" (por defecto "light").
    """
    tipo = getattr(st.context.theme, "type", None)
    return tipo if tipo in PALETA else "light"


def colores() -> dict:
    """Colores de las gráficas para el tema activo.

    Returns:
        Diccionario con serie, serie_2, texto, rejilla y escala secuencial.
    """
    return PALETA[tema_activo()]
