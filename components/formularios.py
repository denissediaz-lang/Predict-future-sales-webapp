"""Formularios de predicción: una combinación y matriz de varias.

Cada combinación tienda-producto guarda sus valores en st.session_state con
un prefijo propio ("uno_" o "par3_", por ejemplo). Al elegir la tienda o el
producto, las variables de historia se calculan desde el histórico (mes 33
hacia atrás) y quedan como valores iniciales editables.
"""

import streamlit as st

from core.config import (
    CODIGO_NA,
    MES_PRONOSTICO,
    SECCIONES,
    VARIABLES_HISTORIA,
    nombre_mes,
)
from services.data import (
    cargar_categorias,
    cargar_productos,
    cargar_tiendas,
    historial_par,
    producto_tipico_por_categoria,
    productos_de_categoria,
    rangos_observados,
    valores_tipicos,
)
from services.validacion import bloqueos_por_historia

# Variables enteras (conteos de unidades); el precio es decimal
ENTERAS = [v for v in VARIABLES_HISTORIA if v != "precio_hist_item"]


# --- Estado de una combinación --------------------------------------------


def cargar_historial(prefijo: str) -> None:
    """Escribe en el estado los valores del historial del par elegido.

    Las variables bloqueadas por la historia quedan en 0 (o "No
    disponible" en el caso del precio).

    Args:
        prefijo: Prefijo de las llaves de la combinación.
    """
    estado = st.session_state
    historial = historial_par(int(estado[f"{prefijo}shop"]),
                              int(estado[f"{prefijo}item"]))
    rangos = rangos_observados()
    for variable in VARIABLES_HISTORIA:
        valor = historial.valores[variable]
        disponible = valor is not None
        if not disponible:
            valor = rangos[variable][0]  # Valor de relleno del control
        if variable in ENTERAS:
            valor = int(round(valor))
        estado[f"{prefijo}{variable}"] = valor
        estado[f"{prefijo}{variable}_na"] = not disponible


def inicializar(prefijo: str) -> None:
    """Crea una combinación típica si aún no existe en el estado.

    La tienda y el producto empiezan con los más frecuentes del histórico;
    las variables numéricas, con el historial de ese par.

    Args:
        prefijo: Prefijo de las llaves de la combinación.
    """
    estado = st.session_state
    if f"{prefijo}shop" in estado:
        return
    tipicos = valores_tipicos()
    productos = cargar_productos()
    estado[f"{prefijo}shop"] = tipicos["shop_id"]
    estado[f"{prefijo}item"] = tipicos["item_id"]
    estado[f"{prefijo}cat"] = int(
        productos.loc[tipicos["item_id"], "item_category_id"])
    estado[f"{prefijo}mes"] = MES_PRONOSTICO
    cargar_historial(prefijo)


def borrar(prefijo: str) -> None:
    """Elimina del estado todas las llaves de una combinación.

    Args:
        prefijo: Prefijo de las llaves de la combinación.
    """
    for llave in [k for k in st.session_state if k.startswith(prefijo)]:
        del st.session_state[llave]


def _al_cambiar_categoria(prefijo: str) -> None:
    """Elige el producto típico de la nueva categoría y carga su historia.

    Args:
        prefijo: Prefijo de las llaves de la combinación.
    """
    estado = st.session_state
    categoria = int(estado[f"{prefijo}cat"])
    tipico = producto_tipico_por_categoria().get(categoria)
    estado[f"{prefijo}item"] = (tipico if tipico is not None
                                else productos_de_categoria(categoria)[0])
    cargar_historial(prefijo)


def leer_fila(prefijo: str) -> tuple[dict, int]:
    """Arma la fila para el API a partir del estado.

    Las variables marcadas "No disponible" se envían con el código "NA",
    que services/api.py convierte en null.

    Args:
        prefijo: Prefijo de las llaves de la combinación.

    Returns:
        Fila con las columnas del API y la categoría elegida.
    """
    estado = st.session_state
    fila = {
        "shop_id": int(estado[f"{prefijo}shop"]),
        "item_id": int(estado[f"{prefijo}item"]),
        "date_block_num": int(estado[f"{prefijo}mes"]),
    }
    for variable in VARIABLES_HISTORIA:
        if estado[f"{prefijo}{variable}_na"]:
            fila[variable] = CODIGO_NA
        else:
            fila[variable] = estado[f"{prefijo}{variable}"]
    return fila, int(estado[f"{prefijo}cat"])


def bloqueos(prefijo: str) -> dict[str, str]:
    """Variables bloqueadas por la historia del par elegido.

    Args:
        prefijo: Prefijo de las llaves de la combinación.

    Returns:
        Diccionario variable -> motivo.
    """
    estado = st.session_state
    historial = historial_par(int(estado[f"{prefijo}shop"]),
                              int(estado[f"{prefijo}item"]))
    return bloqueos_por_historia(historial)


# --- Controles comunes -----------------------------------------------------


def _categorias_con_productos() -> list[int]:
    """Categorías que tienen al menos un producto en el catálogo."""
    productos = cargar_productos()
    return sorted(int(c) for c in productos["item_category_id"].unique())


def _controles_llave(prefijo: str, compacto: bool) -> None:
    """Listas desplegables con búsqueda: tienda, categoría y producto.

    Se muestra el nombre y se envía el ID. El producto se elige dentro de
    la categoría, para que no haya combinaciones imposibles.

    Args:
        prefijo: Prefijo de las llaves de la combinación.
        compacto: Si es True oculta las etiquetas (matriz).
    """
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    productos = cargar_productos()
    visibilidad = "collapsed" if compacto else "visible"
    st.selectbox(
        "Tienda", options=tiendas.index.tolist(),
        format_func=lambda i: tiendas.loc[i, "etiqueta"],
        key=f"{prefijo}shop", on_change=cargar_historial, args=(prefijo,),
        label_visibility=visibilidad,
    )
    st.selectbox(
        "Categoría", options=_categorias_con_productos(),
        format_func=lambda i: categorias.loc[i, "etiqueta"],
        key=f"{prefijo}cat", on_change=_al_cambiar_categoria,
        args=(prefijo,), label_visibility=visibilidad,
    )
    st.selectbox(
        "Producto",
        options=productos_de_categoria(int(st.session_state[f"{prefijo}cat"])),
        format_func=lambda i: productos.loc[i, "etiqueta"],
        key=f"{prefijo}item", on_change=cargar_historial, args=(prefijo,),
        label_visibility=visibilidad,
    )


def _resumen_historia(prefijo: str) -> str:
    """Texto con la primera venta del par y del producto.

    Args:
        prefijo: Prefijo de las llaves de la combinación.

    Returns:
        Texto breve para mostrar bajo los controles.
    """
    estado = st.session_state
    historial = historial_par(int(estado[f"{prefijo}shop"]),
                              int(estado[f"{prefijo}item"]))
    if historial.primera_venta_item is None:
        return "Producto sin ventas en el histórico (producto nuevo)."
    texto = ("Primera venta del producto: "
             f"{nombre_mes(historial.primera_venta_item)}. ")
    if historial.primera_venta_par is None:
        return texto + "Nunca se vendió en esta tienda."
    return texto + ("Primera venta en esta tienda: "
                    f"{nombre_mes(historial.primera_venta_par)}.")


# --- Formulario de una combinación -----------------------------------------


def _control_slider(prefijo: str, variable: str, motivo: str | None) -> None:
    """Slider con el rango observado y la opción "No disponible".

    Args:
        prefijo: Prefijo de las llaves de la combinación.
        variable: Variable de historia.
        motivo: Motivo del bloqueo por la historia (None si no hay).
    """
    info = VARIABLES_HISTORIA[variable]
    minimo, maximo = rangos_observados()[variable]
    no_disponible = st.session_state[f"{prefijo}{variable}_na"]
    col_control, col_na = st.columns([5, 1], vertical_alignment="center")
    with col_control:
        if variable in ENTERAS:
            st.slider(info["etiqueta"], min_value=int(minimo),
                      max_value=int(maximo), step=1,
                      key=f"{prefijo}{variable}", help=info["ayuda"],
                      disabled=bool(motivo) or no_disponible)
        else:
            st.slider(info["etiqueta"], min_value=float(minimo),
                      max_value=float(maximo), step=0.01, format="%.2f",
                      key=f"{prefijo}{variable}", help=info["ayuda"],
                      disabled=bool(motivo) or no_disponible)
    with col_na:
        st.checkbox("No disponible", key=f"{prefijo}{variable}_na",
                    disabled=bool(motivo),
                    help="Se envía como null y el pipeline lo imputa.")
    if motivo:
        st.caption(f":material/lock: {motivo}")


def formulario_uno(prefijo: str = "uno_") -> None:
    """Formulario de una combinación, en secciones plegables.

    Args:
        prefijo: Prefijo de las llaves de la combinación.
    """
    inicializar(prefijo)
    bloqueadas = bloqueos(prefijo)

    with st.expander(SECCIONES["tienda_producto"], expanded=True,
                     icon=":material/storefront:"):
        _controles_llave(prefijo, compacto=False)
        st.caption(_resumen_historia(prefijo))

    with st.expander(SECCIONES["mes"], expanded=True,
                     icon=":material/calendar_month:"):
        st.number_input(
            "Mes a predecir (date_block_num)", min_value=MES_PRONOSTICO,
            max_value=MES_PRONOSTICO, step=1, key=f"{prefijo}mes",
            help="0 = enero 2013. El modelo solo pronostica el mes 34: la "
            "historia llega a octubre 2015 (mes 33).",
        )
        st.caption(f"{MES_PRONOSTICO} = "
                   f"{nombre_mes(MES_PRONOSTICO, largo=True)}")

    with st.expander(SECCIONES["historial"], expanded=True,
                     icon=":material/history:"):
        st.caption("Valores calculados desde el histórico del par elegido. "
                   "Puede ajustarlos para simular otros escenarios.")
        for variable in ENTERAS:
            _control_slider(prefijo, variable, bloqueadas.get(variable))

    with st.expander(SECCIONES["precio"], expanded=True,
                     icon=":material/payments:"):
        _control_slider(prefijo, "precio_hist_item",
                        bloqueadas.get("precio_hist_item"))

    st.button("Restablecer valores del historial",
              icon=":material/restart_alt:", on_click=cargar_historial,
              args=(prefijo,), key=f"{prefijo}restablecer")


# --- Matriz de varias combinaciones ----------------------------------------


def _fila_matriz(etiqueta: str, prefijos: list[str], dibujar: callable,
                 ayuda: str | None = None) -> None:
    """Dibuja una fila de la matriz: la variable y un control por par.

    Args:
        etiqueta: Nombre de la variable.
        prefijos: Prefijos de los pares, en orden.
        dibujar: Función que recibe (prefijo, número de par) y dibuja.
        ayuda: Texto de ayuda de la variable.
    """
    columnas = st.columns([1.6] + [1] * len(prefijos),
                          vertical_alignment="top")
    with columnas[0]:
        st.markdown(f"**{etiqueta}**", help=ayuda)
    for i, prefijo in enumerate(prefijos):
        with columnas[i + 1]:
            dibujar(prefijo, i + 1)


def matriz_pares(prefijos: list[str]) -> None:
    """Matriz: cada fila es una variable y cada columna un par.

    Args:
        prefijos: Prefijos de los pares, en orden ("Par 1", "Par 2", ...).
    """
    for prefijo in prefijos:
        inicializar(prefijo)
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    productos = cargar_productos()
    rangos = rangos_observados()
    bloqueadas = {p: bloqueos(p) for p in prefijos}

    encabezado = st.columns([1.6] + [1] * len(prefijos))
    encabezado[0].markdown("**Variable**")
    for i in range(len(prefijos)):
        encabezado[i + 1].markdown(f"**Par {i + 1}**")

    def tienda(p: str, n: int) -> None:
        st.selectbox(f"Tienda (par {n})", options=tiendas.index.tolist(),
                     format_func=lambda i: tiendas.loc[i, "etiqueta"],
                     key=f"{p}shop", on_change=cargar_historial, args=(p,),
                     label_visibility="collapsed")

    def categoria(p: str, n: int) -> None:
        st.selectbox(f"Categoría (par {n})",
                     options=_categorias_con_productos(),
                     format_func=lambda i: categorias.loc[i, "etiqueta"],
                     key=f"{p}cat", on_change=_al_cambiar_categoria,
                     args=(p,), label_visibility="collapsed")

    def producto(p: str, n: int) -> None:
        st.selectbox(f"Producto (par {n})",
                     options=productos_de_categoria(
                         int(st.session_state[f"{p}cat"])),
                     format_func=lambda i: productos.loc[i, "etiqueta"],
                     key=f"{p}item", on_change=cargar_historial, args=(p,),
                     label_visibility="collapsed")

    def mes(p: str, n: int) -> None:
        st.number_input(f"Mes (par {n})", min_value=MES_PRONOSTICO,
                        max_value=MES_PRONOSTICO, step=1, key=f"{p}mes",
                        label_visibility="collapsed")

    def numerica(variable: str) -> callable:
        minimo, maximo = rangos[variable]
        entera = variable in ENTERAS

        def dibujar(p: str, n: int) -> None:
            motivo = bloqueadas[p].get(variable)
            no_disponible = st.session_state[f"{p}{variable}_na"]
            st.number_input(
                f"{variable} (par {n})",
                min_value=int(minimo) if entera else float(minimo),
                max_value=int(maximo) if entera else float(maximo),
                step=1 if entera else 0.01,
                format=None if entera else "%.2f",
                key=f"{p}{variable}", label_visibility="collapsed",
                disabled=bool(motivo) or no_disponible,
                help=motivo,
            )
            st.checkbox("No disp.", key=f"{p}{variable}_na",
                        disabled=bool(motivo),
                        help="No disponible: se envía como null.")
        return dibujar

    with st.expander(SECCIONES["tienda_producto"], expanded=True,
                     icon=":material/storefront:"):
        _fila_matriz("Tienda", prefijos, tienda)
        _fila_matriz("Categoría", prefijos, categoria)
        _fila_matriz("Producto", prefijos, producto)

    with st.expander(SECCIONES["mes"], expanded=True,
                     icon=":material/calendar_month:"):
        _fila_matriz(f"Mes a predecir ({MES_PRONOSTICO} = "
                     f"{nombre_mes(MES_PRONOSTICO)})", prefijos, mes)

    with st.expander(SECCIONES["historial"], expanded=True,
                     icon=":material/history:"):
        st.caption("Valores calculados desde el histórico de cada par; "
                   "los campos con candado solo pueden valer 0.")
        for variable in ENTERAS:
            info = VARIABLES_HISTORIA[variable]
            _fila_matriz(info["etiqueta"], prefijos, numerica(variable),
                         info["ayuda"])

    with st.expander(SECCIONES["precio"], expanded=True,
                     icon=":material/payments:"):
        info = VARIABLES_HISTORIA["precio_hist_item"]
        _fila_matriz(info["etiqueta"], prefijos,
                     numerica("precio_hist_item"), info["ayuda"])
