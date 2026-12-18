# Predict Future Sales – Web app

Web app en Streamlit para el equipo de negocio:

- **Dashboard:** analítica de las ventas históricas de las tiendas. Funciona sin el API.
- **Predicción:** estima las ventas mensuales (`item_cnt_month`) de una o varias combinaciones tienda-producto. Usa el [API de predicción](https://github.com/denissediaz-lang/Predict-future-sales-api), que debe estar corriendo.

La web app **no carga el modelo**: solo lo usa a través del API. Los datos y el modelo vienen del repositorio de investigación [Predict-future-sales](https://github.com/denissediaz-lang/Predict-future-sales) (Proyectos #1 y #2).

Proyecto #3 del curso Product Development, Maestría en Business Intelligence y Analytics, Universidad Galileo. Equipo: Denisse Gabriela Díaz Constanza - 25000924 Cyndi Marjorie Nohemy Raxjal Pirir - 14003771 Bernard Alexander Zúñiga Dávila - 25005389

## Cómo ejecutarla

Requiere Python 3.11. Con conda:

```bash
git clone https://github.com/denissediaz-lang/Predict-future-sales-webapp.git predict_future_sales_webapp
conda create -n future_sales_webapp python=3.11 -y
conda activate future_sales_webapp
cd predict_future_sales_webapp
pip install -r requirements.txt
streamlit run app.py                 # http://localhost:8501
```

Para la Predicción, el API ([Predict-future-sales-api](https://github.com/denissediaz-lang/Predict-future-sales-api)) debe estar corriendo, en otra terminal:

```bash
git clone https://github.com/denissediaz-lang/Predict-future-sales-api.git predict_future_sales_api
conda activate future_sales_api
cd predict_future_sales_api
uvicorn app.main:app --reload        # http://127.0.0.1:8000
```

La URL del API se configura con la variable de entorno `SALES_API_URL` o en `core/config.py`. El valor por defecto es `http://127.0.0.1:8000`.

```bash
SALES_API_URL=http://127.0.0.1:8000 streamlit run app.py      # bash
$env:SALES_API_URL="http://127.0.0.1:8000"; streamlit run app.py   # PowerShell
```

El menú lateral indica si el API está conectado.

Pruebas y revisión de estilo (PEP 8, 79 caracteres):

```bash
pip install -r requirements-dev.txt
pytest          # las pruebas de predicción se omiten si el API no está corriendo
ruff check .
```

## Estructura

```
app.py                     # Entrada: configuración de página, menú y vista activa
.streamlit/config.toml     # Tema claro y oscuro
core/config.py             # Rutas, URL del API, menú, nombres en español y paleta
services/data.py           # Carga de datos (con caché), filtros, agregaciones e historial del par
services/api.py            # Cliente HTTP del API y manejo de errores
services/validacion.py     # Validaciones de coherencia entre columnas
components/                # Menú, filtros, KPIs, gráficas, formularios, modales y tema
views/dashboard.py         # Vista Dashboard
views/prediccion.py        # Vista Predicción
data/                      # Datos agregados para el dashboard y la predicción
scripts/generar_datos.py   # Genera los archivos de data/
tests/                     # Pruebas con streamlit.testing
```

Regla de capas:

- `views/` arma la pantalla.
- `components/` dibuja piezas reutilizables.
- `services/` obtiene datos (de archivo o del API) sin dibujar nada.
- `core/` guarda la configuración.

## Datos

`sales_train.csv` pesa más de 100 MB y no se sube. `data/` contiene archivos agregados y ligeros (9.5 MB en total):

| Archivo | Contenido |
|---|---|
| `ventas_mensuales.parquet` | Unidades e ingresos por mes, tienda y producto (1.6 millones de registros, 6.9 MB) |
| `tiendas.csv` | ID, nombre en español, nombre original en ruso y ciudad (57 tiendas) |
| `categorias.csv` | ID, nombre en español, nombre original y familia (84 categorías) |
| `productos.csv` | ID, nombre en español, nombre original y categoría (22,170 productos) |

Las ventas tienen la misma limpieza del EDA (Proyecto #1):

- se eliminan los duplicados;
- el precio negativo se imputa con la mediana;
- se quitan los outliers (precio > 100,000 o unidades > 1,000);
- las tiendas duplicadas 0, 1 y 11 se unifican con 57, 58 y 10.

Es exactamente la misma historia que trae el pipeline del API. Los nombres se tradujeron del ruso en el Proyecto #1 y se muestran junto con su ID, por ejemplo `31 · Moscú CC "Semyonovsky"`.

Para regenerar los archivos se necesita el repositorio de investigación con los CSV de Kaggle en `data/raw/`:

```bash
python scripts/generar_datos.py --investigacion ../Proyecto_Future_Sales
```

## Dashboard

- **Filtros** en una fila: tienda (selección múltiple), categoría de producto (selección múltiple) y rango de meses.
- **KPIs:** unidades vendidas, ingresos, ventas mensuales promedio, tienda con más ventas y producto con más ventas. Con filtros activos, cada KPI muestra su variación porcentual contra el total.
- **Gráficas**, una por fila:
  1. evolución mensual de las ventas;
  2. ventas por tienda;
  3. ventas por categoría y productos más vendidos;
  4. heatmap de ventas por tienda y mes;
  5. estacionalidad (promedio por mes del año, unidades e ingresos en dos paneles, sin doble eje Y).
- **Tabla desplegable** con los datos filtrados y columnas en español.

## Predicción

### Variables del formulario

Son las 10 columnas de entrada del API (ver su README), en secciones plegables:

| Sección | Variable | Control |
|---|---|---|
| Tienda y producto | Tienda, categoría y producto | Lista desplegable con búsqueda: se muestra el nombre y se envía el ID |
| Mes a predecir | `date_block_num` | Campo numérico con flechas, fijo en 34 (noviembre 2015) |
| Historial de ventas | `lag_par_1`, `lag_par_2`, `lag_par_3`, `lag_item_1`, `lag_tienda_1`, `lag_categoria_1` | Slider con el rango observado en los datos y la opción "No disponible" |
| Precio | `precio_hist_item` | Slider con el rango observado y la opción "No disponible" |

La categoría no es una columna del API: sirve para filtrar la lista de productos.

### Decisión: lags calculados automáticamente

Al elegir la tienda y el producto, la app calcula las variables de historia desde el histórico (octubre 2015 hacia atrás) y las deja como valores iniciales. Usa la misma regla que el pipeline: las ventas del par se recortan a [0, 20] y el precio es el promedio ponderado de los meses con venta. Se comprobó que los valores coinciden con los del pipeline en una muestra de 400 pares de `test.csv`.

El usuario puede ajustarlos para simular escenarios o marcarlos como "No disponible". En ese caso se envían como `null` y el pipeline los imputa con la mediana del entrenamiento.

**Combinación típica (valores iniciales y botón +):** la tienda y el producto con más registros mensuales (tienda 31 y producto 5822), con el historial de ese par. Al cambiar de categoría se elige el producto más frecuente de esa categoría.

**Solo el mes 34:** la historia llega a octubre 2015, por lo que noviembre 2015 es el único pronóstico real.

### Una combinación

El botón **Predecir** llama a `/predict_one_row` y muestra un modal con:

- las ventas estimadas del mes, en unidades;
- la fecha y hora, en formato `dd/mm/aaaa - HH:mm:ss`;
- el UUID de la solicitud.

### Varias combinaciones

Una matriz donde cada fila es una variable y cada columna un par ("Par 1", "Par 2", ...), con las mismas secciones. Las variables continuas usan campo numérico en lugar de slider.

- Los botones **+** y **-** agregan un par típico al final o quitan el último (de 1 a 8 pares).
- **Predecir n pares** llama a `/predict_multiple_rows` y muestra un modal con una tabla: par, predicción, fecha, UUID y error de cada fila.

### Validaciones de coherencia

El API no valida la coherencia entre columnas, así que la app evita las combinaciones imposibles. Cada regla se cumple en el 100 % de los datos históricos:

- El producto se elige dentro de la categoría, así que no hay pares producto-categoría imposibles.
- Las tiendas duplicadas 0, 1 y 11 no se ofrecen; solo aparecen las 57 tiendas con ventas.
- El mes está fijo en 34.
- Si el par no tenía ventas hasta cierto mes, sus ventas de ese mes solo pueden ser 0. El control queda bloqueado, con candado.
- Si el producto nunca se vendió, sus ventas del mes anterior son 0 y no tiene precio histórico (queda "No disponible").
- Si el par vendió el mes anterior, la tienda también: sus ventas deben ser mayores que 0.
- Si el producto vendió el mes anterior, su categoría también: sus ventas deben ser mayores que 0.

### Manejo de errores

| Caso | Mensaje |
|---|---|
| El API no está corriendo | "No se pudo conectar con el API en …" |
| Tardó más de 30 segundos | "El API tardó más de 30 segundos en responder…" |
| El API rechazó los datos (422) | "El API rechazó los datos (422): columna: causa" |
| Otro error del API | "El API respondió con el error …" |

## Identidad visual

Paleta sobria en azul, con tema claro y oscuro en `.streamlit/config.toml`. El usuario cambia de tema en el menú ⋮ > *Settings*. Las gráficas leen el tema activo (`st.context.theme`) y usan los colores de ese tema, definidos en `core/config.py`:

- **Serie principal:** azul (`#257de0` en claro y `#338ced` en oscuro).
- **Segunda medida:** naranja, en el panel de ingresos.
- **Heatmap:** escala secuencial azul, que en el tema oscuro va de oscuro a claro.

## Nota técnica

Si `st.dataframe` falla con `Symbol not found ... protobuf`, reinstale pyarrow:

```bash
pip install --force-reinstall --no-deps pyarrow==26.0.1
```
