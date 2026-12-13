"""Genera los datos agregados y ligeros que usa la web app (carpeta data/).

sales_train.csv pesa más de 100 MB y no se sube al repositorio. Este script
aplica la misma limpieza del EDA (Proyecto #1) con el módulo
``future_sales.dataset`` del repositorio de investigación y guarda:

- data/ventas_mensuales.parquet: unidades e ingresos por mes, tienda y
  producto (la misma historia que trae el pipeline del API).
- data/tiendas.csv: ID, nombre en español, nombre original y ciudad.
- data/categorias.csv: ID, nombre en español, nombre original y familia.
- data/productos.csv: ID, nombre en español, nombre original y categoría.

Uso (desde la raíz de la web app):
    python scripts/generar_datos.py --investigacion ../Proyecto_Future_Sales
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"


def leer_argumentos() -> argparse.Namespace:
    """Lee la ruta del repositorio de investigación.

    Returns:
        Argumentos de la línea de comandos.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--investigacion",
        type=Path,
        default=RAIZ.parent / "Proyecto_Future_Sales",
        help="Raíz del repositorio de los Proyectos #1 y #2 (con data/raw "
        "y references/).",
    )
    return parser.parse_args()


def main() -> None:
    """Genera los cuatro archivos de data/."""
    args = leer_argumentos()
    investigacion = args.investigacion.resolve()
    sys.path.insert(0, str(investigacion))  # Para importar future_sales
    from future_sales.dataset import (  # noqa: PLC0415
        cargar_raw,
        catalogos_es,
        limpiar_ventas,
        ventas_mensuales,
    )

    # Limpieza del EDA y agregación mensual tienda-producto
    sales, items, categorias, _, _ = cargar_raw(investigacion)
    limpias, _ = limpiar_ventas(sales)
    mensual = ventas_mensuales(limpias, items)
    ventas = mensual.rename(
        columns={"item_cnt_month": "unidades", "ingreso": "ingresos"}
    )[["date_block_num", "shop_id", "item_id", "item_category_id",
       "unidades", "ingresos"]]
    ventas = ventas.astype({
        "date_block_num": "int8",
        "shop_id": "int8",
        "item_id": "int16",
        "item_category_id": "int8",
        "unidades": "float32",
        "ingresos": "float64",  # Precisión completa para el precio
    })

    # Catálogos con nombres en español
    ref = investigacion / "references"
    cat_es, tie_es = catalogos_es(investigacion, items, categorias)
    tr_cat = pd.read_csv(ref / "traduccion_categorias.csv")
    tr_tie = pd.read_csv(ref / "traduccion_tiendas.csv")
    tr_item = pd.read_csv(ref / "traduccion_items.csv")

    tiendas = tie_es.merge(tr_tie[["shop_id", "shop_name_ru"]], on="shop_id")
    tiendas = tiendas.rename(columns={"shop_name": "nombre",
                                      "shop_name_ru": "nombre_original"})
    # Solo tiendas con ventas tras unificar duplicadas (0, 1 y 11)
    tiendas = tiendas[tiendas["shop_id"].isin(ventas["shop_id"].unique())]

    categorias_df = cat_es.merge(
        tr_cat[["item_category_id", "item_category_name_ru"]],
        on="item_category_id",
    ).rename(columns={"item_category_name": "nombre",
                      "item_category_name_ru": "nombre_original"})

    productos = items[["item_id", "item_category_id"]].merge(
        tr_item[["item_id", "item_name_es", "item_name_ru"]], on="item_id"
    ).rename(columns={"item_name_es": "nombre",
                      "item_name_ru": "nombre_original"})
    productos["nombre"] = productos["nombre"].str.strip()

    DATA.mkdir(exist_ok=True)
    ventas.to_parquet(DATA / "ventas_mensuales.parquet", index=False,
                      compression="zstd")
    tiendas[["shop_id", "nombre", "nombre_original", "ciudad"]].to_csv(
        DATA / "tiendas.csv", index=False)
    categorias_df[["item_category_id", "nombre", "nombre_original",
                   "familia"]].to_csv(DATA / "categorias.csv", index=False)
    productos[["item_id", "nombre", "nombre_original",
               "item_category_id"]].to_csv(DATA / "productos.csv",
                                           index=False)
    for archivo in sorted(DATA.iterdir()):
        print(f"{archivo.name}: {archivo.stat().st_size / 1e6:.1f} MB")
    print(f"Registros de ventas: {len(ventas):,}")


if __name__ == "__main__":
    main()
