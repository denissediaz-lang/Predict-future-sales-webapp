"""Filtros del Dashboard en una fila horizontal."""

from dataclasses import dataclass

import streamlit as st

from core.config import PRIMER_MES, ULTIMO_MES, nombre_mes
from services.data import cargar_categorias, cargar_tiendas


@dataclass(frozen=True)
class Filtros:
    """Selección de los filtros.

    Attributes:
        tiendas: IDs de tienda (vacío = todas).
        categorias: IDs de categoría (vacío = todas).
        meses: Primer y último date_block_num.
    """

    tiendas: list[int]
    categorias: list[int]
    meses: tuple[int, int]

    @property
    def activos(self) -> bool:
        """True si algún filtro cambia el total."""
        return bool(self.tiendas or self.categorias
                    or self.meses != (PRIMER_MES, ULTIMO_MES))

    @property
    def n_meses(self) -> int:
        """Número de meses del rango."""
        return self.meses[1] - self.meses[0] + 1


def mostrar_filtros() -> Filtros:
    """Dibuja los filtros: tienda, categoría y rango de meses.

    Returns:
        Selección del usuario.
    """
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    meses = list(range(PRIMER_MES, ULTIMO_MES + 1))
    col_tienda, col_categoria, col_fecha = st.columns([1.2, 1.2, 1.6])
    with col_tienda:
        sel_tiendas = st.multiselect(
            "Tienda",
            options=tiendas.index.tolist(),
            format_func=lambda i: tiendas.loc[i, "etiqueta"],
            placeholder="Todas las tiendas",
        )
    with col_categoria:
        sel_categorias = st.multiselect(
            "Categoría de producto",
            options=categorias.index.tolist(),
            format_func=lambda i: categorias.loc[i, "etiqueta"],
            placeholder="Todas las categorías",
        )
    with col_fecha:
        rango = st.select_slider(
            "Rango de meses",
            options=meses,
            value=(PRIMER_MES, ULTIMO_MES),
            format_func=nombre_mes,
        )
    return Filtros(tiendas=sel_tiendas, categorias=sel_categorias,
                   meses=(int(rango[0]), int(rango[1])))
