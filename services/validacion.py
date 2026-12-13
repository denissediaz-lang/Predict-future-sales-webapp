"""Validaciones de coherencia entre columnas antes de llamar al API.

El API no valida la coherencia entre columnas; la web app evita aquí las
combinaciones imposibles. Cada regla se cumple en el 100 % de los datos
históricos (meses 0 a 33), por lo que nunca bloquea una combinación real.
"""

from core.config import LAGS_PAR, MES_PRONOSTICO, nombre_mes
from services.data import HistorialPar, cargar_productos


def bloqueos_por_historia(historial: HistorialPar) -> dict[str, str]:
    """Variables que deben valer 0 (o no existir) según la historia.

    Si el par no tenía ventas antes de un mes, su lag de ese mes solo puede
    ser 0. Si el producto nunca se vendió, sus ventas del mes anterior son
    0 y no tiene precio histórico.

    Args:
        historial: Historial del par para el mes a predecir.

    Returns:
        Diccionario variable -> motivo del bloqueo.
    """
    bloqueos = {}
    for columna, k in LAGS_PAR.items():
        mes_lag = MES_PRONOSTICO - k
        primera = historial.primera_venta_par
        if primera is None or primera > mes_lag:
            bloqueos[columna] = (
                f"El par no tenía ventas hasta {nombre_mes(mes_lag)}: "
                "este valor solo puede ser 0."
            )
    if historial.primera_venta_item is None:
        bloqueos["lag_item_1"] = (
            "El producto nunca se vendió: este valor solo puede ser 0."
        )
        bloqueos["precio_hist_item"] = (
            "El producto nunca se vendió: no tiene precio histórico."
        )
    return bloqueos


def validar_fila(
    fila: dict, historial: HistorialPar, item_category_id: int
) -> list[str]:
    """Revisa la coherencia de una fila antes de enviarla.

    Args:
        fila: Fila con las columnas del API (valores o None).
        historial: Historial del par elegido.
        item_category_id: Categoría elegida en el formulario.

    Returns:
        Lista de mensajes de error (vacía si la fila es coherente).
    """
    errores = []
    productos = cargar_productos()
    item = fila["item_id"]
    if int(productos.loc[item, "item_category_id"]) != item_category_id:
        errores.append("El producto no pertenece a la categoría elegida.")
    if fila["date_block_num"] != MES_PRONOSTICO:
        errores.append(
            f"Solo se puede predecir {nombre_mes(MES_PRONOSTICO, True)} "
            f"(mes {MES_PRONOSTICO})."
        )

    for columna, motivo in bloqueos_por_historia(historial).items():
        valor = fila[columna]
        if valor is None:
            continue
        if columna == "precio_hist_item" or valor != 0:
            errores.append(motivo)

    par, tienda = fila["lag_par_1"], fila["lag_tienda_1"]
    if par is not None and tienda is not None and par > 0 >= tienda:
        errores.append(
            "Si el par vendió el mes anterior, la tienda también tuvo "
            "ventas: las ventas de la tienda deben ser mayores que 0."
        )
    item_1, categoria = fila["lag_item_1"], fila["lag_categoria_1"]
    if (item_1 is not None and categoria is not None
            and item_1 > 0 >= categoria):
        errores.append(
            "Si el producto vendió el mes anterior, su categoría también: "
            "las ventas de la categoría deben ser mayores que 0."
        )
    return errores
