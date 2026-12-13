"""Pruebas de la web app con streamlit.testing (sin navegador).

Las pruebas de predicción necesitan el API corriendo en SALES_API_URL; si
no responde, se omiten.
"""

import pytest
from streamlit.testing.v1 import AppTest

from services.api import api_activo

TIEMPO = 120  # Segundos máximos por ejecución del script


def _app(seccion: str = "dashboard") -> AppTest:
    """Ejecuta la app en la sección indicada.

    Args:
        seccion: "dashboard" o "prediccion".

    Returns:
        App ejecutada.
    """
    app = AppTest.from_file("../app.py", default_timeout=TIEMPO)
    app.session_state["seccion"] = seccion
    app.run()
    assert not app.exception, app.exception
    return app


def _boton(app: AppTest, texto: str) -> object:
    """Busca un botón por su texto.

    Args:
        app: App ejecutada.
        texto: Texto del botón.

    Returns:
        El botón encontrado.
    """
    return next(b for b in app.button if b.label == texto)


def test_dashboard_sin_filtros() -> None:
    app = _app()
    assert len(app.metric) == 5
    assert all(not m.delta for m in app.metric)


def test_dashboard_con_filtros_muestra_variacion() -> None:
    app = _app()
    app.multiselect[0].set_value([31]).run()
    assert not app.exception
    assert all("% vs. total" in m.delta for m in app.metric)


def test_prediccion_formulario_inicial() -> None:
    app = _app("prediccion")
    assert app.session_state["uno_shop"] == 31
    assert app.session_state["uno_mes"] == 34
    assert len(app.slider) == 7  # 6 variables de historia y el precio


def test_coherencia_bloquea_combinacion_imposible() -> None:
    app = _app("prediccion")
    app.session_state["uno_lag_par_1"] = 5
    app.session_state["uno_lag_par_1_na"] = False
    app.session_state["uno_lag_tienda_1"] = 0
    app.session_state["uno_lag_tienda_1_na"] = False
    app.run()
    _boton(app, "Predecir").click().run()
    assert any("la tienda también" in e.value for e in app.error)


def test_agregar_y_quitar_pares() -> None:
    app = _app("prediccion")
    for _ in range(7):
        _boton(app, "+").click().run()
    assert len(app.session_state["pares"]) == 8
    assert _boton(app, "+").disabled  # Máximo 8 pares
    for _ in range(7):
        _boton(app, "-").click().run()
    assert len(app.session_state["pares"]) == 1
    assert _boton(app, "-").disabled  # Mínimo 1 par


requiere_api = pytest.mark.skipif(not api_activo(),
                                  reason="El API no está corriendo")


@requiere_api
def test_predecir_uno_con_api() -> None:
    app = _app("prediccion")
    _boton(app, "Predecir").click().run()
    assert not app.exception
    assert not app.error


@requiere_api
def test_predecir_varios_con_api() -> None:
    app = _app("prediccion")
    _boton(app, "+").click().run()
    _boton(app, "+").click().run()
    _boton(app, "Predecir 3 pares").click().run()
    assert not app.exception
    assert not app.error


def test_api_apagado_muestra_error_de_conexion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import services.api as api

    monkeypatch.setattr(api, "API_URL", "http://127.0.0.1:9")
    app = _app("prediccion")
    _boton(app, "Predecir").click().run()
    assert any("No se pudo conectar" in e.value for e in app.error)
