"""Entrada de la web app: configuración de página, menú y vista activa.

Ejecutar con: streamlit run app.py (puerto 8501).
"""

import streamlit as st

from components.menu import mostrar_menu
from views import dashboard, prediccion

st.set_page_config(
    page_title="Predict Future Sales",
    page_icon=":material/storefront:",
    layout="wide",
    initial_sidebar_state="expanded",
)

VISTAS = {
    "dashboard": dashboard.mostrar,
    "prediccion": prediccion.mostrar,
}

seccion = mostrar_menu()
VISTAS[seccion]()
