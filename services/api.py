"""Cliente HTTP del API de predicción y manejo de errores.

Esta capa no dibuja nada: devuelve datos o lanza ErrorAPI con un mensaje
claro en español para cada caso.
"""

from datetime import datetime
from typing import Any

import numpy as np
import requests

from core.config import API_URL, CODIGO_NA, TIMEOUT_API, TIMEOUT_SALUD


class ErrorAPI(Exception):
    """Error al llamar al API, con un mensaje para el usuario.

    Args:
        tipo: "conexion", "timeout", "validacion" o "servidor".
        mensaje: Texto en español para mostrar.
    """

    def __init__(self, tipo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.tipo = tipo
        self.mensaje = mensaje


def a_json(valor: Any) -> Any:
    """Convierte un valor de pandas/numpy a un tipo serializable.

    El código "NA" (opción "No disponible") y los NaN se envían como null.

    Args:
        valor: Valor del formulario.

    Returns:
        int, float o None de Python.
    """
    if valor is None or valor == CODIGO_NA:
        return None
    if isinstance(valor, (np.integer, int)) and not isinstance(valor, bool):
        return int(valor)
    if isinstance(valor, (np.floating, float)):
        return None if np.isnan(valor) else float(valor)
    return valor


def preparar_fila(fila: dict) -> dict:
    """Convierte todos los valores de una fila a tipos de JSON.

    Args:
        fila: Columna -> valor del formulario.

    Returns:
        Fila lista para enviar.
    """
    return {columna: a_json(valor) for columna, valor in fila.items()}


def formatear_fecha(timestamp: str) -> str:
    """Convierte "YYYY-MM-DD HH:MM:SS" en "dd/mm/aaaa - HH:mm:ss".

    Args:
        timestamp: Fecha y hora que devuelve el API.

    Returns:
        Fecha y hora en formato local.
    """
    fecha = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    return fecha.strftime("%d/%m/%Y - %H:%M:%S")


def _causas_422(respuesta: requests.Response) -> str:
    """Resume el campo detail de una respuesta 422.

    Args:
        respuesta: Respuesta HTTP 422.

    Returns:
        Texto con cada columna y su causa.
    """
    try:
        detalle = respuesta.json().get("detail", [])
    except ValueError:
        return respuesta.text
    if isinstance(detalle, str):
        return detalle
    partes = []
    for error in detalle:
        columna = error.get("columna")
        causa = error.get("causa") or error.get("msg", "")
        partes.append(f"{columna}: {causa}" if columna else causa)
    return "; ".join(partes)


def _enviar(ruta: str, cuerpo: Any) -> Any:
    """Envía un POST al API y traduce los errores.

    Args:
        ruta: Endpoint, por ejemplo "/predict_one_row".
        cuerpo: JSON a enviar.

    Returns:
        JSON de la respuesta.

    Raises:
        ErrorAPI: Si el API no responde, tarda demasiado o rechaza los
            datos.
    """
    url = f"{API_URL}{ruta}"
    try:
        respuesta = requests.post(url, json=cuerpo, timeout=TIMEOUT_API)
    except requests.exceptions.Timeout as exc:
        raise ErrorAPI(
            "timeout",
            f"El API tardó más de {TIMEOUT_API} segundos en responder. "
            "Intente de nuevo en un momento.",
        ) from exc
    except requests.exceptions.ConnectionError as exc:
        raise ErrorAPI(
            "conexion",
            f"No se pudo conectar con el API en {API_URL}. Verifique que "
            "esté corriendo (uvicorn app.main:app) o revise la variable "
            "SALES_API_URL.",
        ) from exc
    if respuesta.status_code == 422:
        raise ErrorAPI(
            "validacion",
            f"El API rechazó los datos (422): {_causas_422(respuesta)}",
        )
    if respuesta.status_code != 200:
        try:
            detalle = respuesta.json().get("detail", respuesta.text)
        except ValueError:
            detalle = respuesta.text
        raise ErrorAPI(
            "servidor",
            f"El API respondió con el error {respuesta.status_code}: "
            f"{detalle}",
        )
    return respuesta.json()


def predecir_uno(fila: dict) -> dict:
    """Llama a /predict_one_row.

    Args:
        fila: Columnas de entrada del modelo.

    Returns:
        Diccionario con uuid, item_cnt_month y timestamp.
    """
    return _enviar("/predict_one_row", preparar_fila(fila))


def predecir_varios(filas: list[dict]) -> list[dict]:
    """Llama a /predict_multiple_rows.

    Args:
        filas: Lista de filas con las columnas de entrada.

    Returns:
        Lista de resultados, uno por fila y en el mismo orden.
    """
    return _enviar("/predict_multiple_rows",
                   [preparar_fila(fila) for fila in filas])


def api_activo() -> bool:
    """Consulta /health para saber si el API y el modelo están listos.

    Returns:
        True si el API responde y el modelo está cargado.
    """
    try:
        respuesta = requests.get(f"{API_URL}/health", timeout=TIMEOUT_SALUD)
        return (respuesta.status_code == 200
                and respuesta.json().get("modelo_cargado", False))
    except (requests.exceptions.RequestException, ValueError):
        return False
