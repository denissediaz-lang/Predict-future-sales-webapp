"""Modales con el resultado de las predicciones."""

import pandas as pd
import streamlit as st

from core.config import MES_PRONOSTICO, nombre_mes
from services.api import formatear_fecha


@st.dialog("Resultado de la predicción")
def modal_uno(resultado: dict, descripcion: str) -> None:
    """Modal de /predict_one_row: predicción, fecha y hora y UUID.

    Args:
        resultado: Respuesta del API (uuid, item_cnt_month, timestamp).
        descripcion: Tienda y producto de la combinación.
    """
    st.caption(descripcion)
    st.metric(
        f"Ventas estimadas para {nombre_mes(MES_PRONOSTICO, largo=True)}",
        f"{resultado['item_cnt_month']:,.2f} unidades",
    )
    st.markdown(f"**Fecha y hora:** "
                f"{formatear_fecha(resultado['timestamp'])}")
    st.markdown("**UUID de la solicitud:**")
    st.code(resultado["uuid"], language=None)


@st.dialog("Resultado de las predicciones", width="large")
def modal_varios(resultados: list[dict], descripciones: list[str]) -> None:
    """Modal de /predict_multiple_rows: una fila de la tabla por par.

    Args:
        resultados: Respuesta del API, en el orden de los pares.
        descripciones: Tienda y producto de cada par.
    """
    tabla = pd.DataFrame({
        "Par": [f"Par {i + 1}" for i in range(len(resultados))],
        "Tienda y producto": descripciones,
        "Predicción (unidades)": [r["item_cnt_month"] for r in resultados],
        "Fecha": [formatear_fecha(r["timestamp"]) for r in resultados],
        "UUID": [r["uuid"] for r in resultados],
        "Error": [r["error"] or "" for r in resultados],
    })
    st.caption(f"Ventas estimadas para "
               f"{nombre_mes(MES_PRONOSTICO, largo=True)}.")
    st.dataframe(
        tabla, hide_index=True, width="stretch",
        column_config={
            "Predicción (unidades)": st.column_config.NumberColumn(
                format="%.2f"),
        },
    )
