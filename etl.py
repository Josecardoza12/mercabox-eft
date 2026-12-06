"""Paso 3 - ETL de MercaBox: mercabox (origen) -> mercabox_analitica (destino).

Extrae con PyMongo, transforma con Pandas (T1 a T6) y carga dos colecciones:
  pedidos_limpios  un documento por pedido, sin duplicados
  detalle_ventas   un documento por ítem de los pedidos «Completado»

Cada ejecución borra y vuelve a escribir las dos colecciones, así que se
puede correr las veces que sea necesario sin duplicar datos.

Uso (PowerShell, con $env:MONGO_URI definido):
    py etl.py
"""
import pandas as pd

from conexion import get_client, titulo

client = get_client()
origen = client["mercabox"]
destino = client["mercabox_analitica"]

# =============================================================================
# EXTRACCIÓN
# =============================================================================
titulo("1. Extracción desde mercabox")
pedidos = pd.DataFrame(list(origen.pedidos.find()))
clientes = pd.DataFrame(list(origen.clientes.find()))
productos = pd.DataFrame(list(origen.productos.find()))
print(f"pedidos: {len(pedidos)}  clientes: {len(clientes)}  productos: {len(productos)}")

pedidos = pedidos.rename(columns={"_id": "pedido_id"})
clientes = clientes.rename(columns={"_id": "cliente_id", "nombre": "cliente_nombre"})
productos = productos.rename(columns={"_id": "producto_id", "nombre": "producto"})

# =============================================================================
# TRANSFORMACIÓN
# =============================================================================
titulo("2. Transformaciones T1 a T6")

# T1. Eliminar pedidos duplicados: mismo cliente_id y misma fecha -> se conserva uno
antes = len(pedidos)
pedidos = pedidos.drop_duplicates(subset=["cliente_id", "fecha"], keep="first")
print(f"T1 duplicados eliminados: {antes - len(pedidos)}  ({antes} -> {len(pedidos)} pedidos)")

# T2. Normalizar la región: sin espacios sobrantes y mayúscula inicial (strip + title)
variantes = clientes["region"].nunique()
clientes["region"] = clientes["region"].str.strip().str.title()
print(f"T2 regiones: {variantes} variantes -> {clientes['region'].nunique()} regiones")
print(f"   {sorted(clientes['region'].unique())}")

# T4. Fecha de texto a fecha real + mes AAAA-MM
pedidos["fecha"] = pd.to_datetime(pedidos["fecha"])
pedidos["mes"] = pedidos["fecha"].dt.strftime("%Y-%m")
print(f"T4 fecha -> {pedidos['fecha'].dtype}; meses: {sorted(pedidos['mes'].unique())}")

# Campaña vacía -> «Sin campaña»
pedidos["campana"] = pedidos["campana"].fillna("Sin campaña")

# T5. Desanidar items (un registro por ítem) y cruzar con productos y clientes
items = pedidos[["pedido_id", "items"]].explode("items", ignore_index=True)
items = pd.concat([items[["pedido_id"]], pd.json_normalize(items["items"])], axis=1)

# T3. precio_unitario a número (algunos ítems lo traen como texto)
texto = items["precio_unitario"].apply(lambda v: isinstance(v, str)).sum()
items["precio_unitario"] = pd.to_numeric(items["precio_unitario"], errors="coerce")
print(f"T3 precios en texto convertidos: {texto} de {len(items)} ítems "
      f"(nulos tras convertir: {items['precio_unitario'].isna().sum()})")

items["monto"] = items["cantidad"] * items["precio_unitario"]
items = items.merge(productos[["producto_id", "producto", "categoria"]], on="producto_id", how="left")
print(f"T5 ítems desanidados: {len(items)} (unidos con productos y clientes)")

# T6. Métricas por pedido: total, completado, cliente_nuevo
totales = items.groupby("pedido_id", as_index=False)["monto"].sum().rename(columns={"monto": "total"})
pedidos = pedidos.drop(columns=["items"]).merge(totales, on="pedido_id", how="left")
pedidos = pedidos.merge(clientes[["cliente_id", "cliente_nombre", "region", "fecha_registro"]],
                        on="cliente_id", how="left")
pedidos["completado"] = (pedidos["estado"] == "Completado").astype(int)
pedidos["cliente_nuevo"] = (pd.to_datetime(pedidos["fecha_registro"]).dt.year == 2025).astype(int)
print(f"T6 total, completado y cliente_nuevo calculados para {len(pedidos)} pedidos")

# Colección 1: pedidos_limpios
pedidos_limpios = pedidos[["pedido_id", "cliente_id", "cliente_nombre", "region", "fecha", "mes",
                           "estado", "campana", "total", "completado", "cliente_nuevo"]]

# Colección 2: detalle_ventas (solo ítems de pedidos «Completado»)
detalle = items.merge(pedidos[["pedido_id", "mes", "region", "campana", "estado"]], on="pedido_id")
detalle_ventas = detalle[detalle["estado"] == "Completado"][
    ["pedido_id", "mes", "region", "campana", "producto", "categoria",
     "cantidad", "precio_unitario", "monto"]]

# =============================================================================
# CARGA
# =============================================================================
titulo("3. Carga en mercabox_analitica (reemplaza las colecciones)")


def cargar(nombre, df):
    destino[nombre].drop()
    registros = df.to_dict("records")
    for r in registros:                       # tipos de numpy -> tipos de Python para MongoDB
        for k, v in r.items():
            if hasattr(v, "item"):
                r[k] = v.item()
            elif isinstance(v, pd.Timestamp):
                r[k] = v.to_pydatetime()
    destino[nombre].insert_many(registros)
    print(f"{nombre}: {destino[nombre].count_documents({})} documentos")


cargar("pedidos_limpios", pedidos_limpios)
cargar("detalle_ventas", detalle_ventas)

# =============================================================================
# RESUMEN DE KPIs (sirve para la prueba de actualización)
# =============================================================================
titulo("4. KPIs calculados")
comp = pedidos_limpios[pedidos_limpios["completado"] == 1]
kpis = [
    ("K1 Ventas totales", comp["total"].sum(), 110_000_000, "$"),
    ("K2 Ticket promedio", comp["total"].mean(), 100_000, "$"),
    ("K3 Tasa de conversión", pedidos_limpios["completado"].mean() * 100, 80, "%"),
    ("K4 Pedidos de clientes nuevos", pedidos_limpios["cliente_nuevo"].mean() * 100, 25, "%"),
]
for nombre, valor, meta, u in kpis:
    if u == "$":
        txt, mtxt = "$" + f"{round(valor):,}".replace(",", "."), "$" + f"{meta:,}".replace(",", ".")
    else:
        txt, mtxt = f"{valor:.1f}%".replace(".", ","), f"{meta}%"
    print(f"{nombre:<32}{txt:>16}   meta >= {mtxt:<14}{'CUMPLE' if valor >= meta else 'NO CUMPLE'}")
