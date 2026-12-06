"""Paso 2 - Consultas Q1 a Q4 sobre la base mercabox (PyMongo).

Uso (PowerShell, con $env:MONGO_URI definido):
    py consultas.py

Las consultas se hacen sobre los datos ORIGINALES de mercabox (sin limpiar):
por eso Q3 convierte el precio_unitario de texto a número dentro de la
consulta y Q4 normaliza la región antes de agrupar. La limpieza completa
la hace etl.py.
"""
from conexion import get_client, titulo

db = get_client()["mercabox"]
CLIENTE_Q1 = "cli_70"

# Expresión reutilizable: precio_unitario como número (algunos vienen como texto)
precio_num = {"$convert": {"input": "$items.precio_unitario", "to": "double", "onError": 0, "onNull": 0}}

# ---------------------------------------------------------------------------
# Q1. Filtro y proyección: pedidos «Completado» de un cliente, solo fecha y estado
# ---------------------------------------------------------------------------
titulo(f"Q1 - Pedidos «Completado» del cliente {CLIENTE_Q1} (solo fecha y estado)")
filtro = {"cliente_id": CLIENTE_Q1, "estado": "Completado"}
proyeccion = {"_id": 0, "fecha": 1, "estado": 1}
resultado = list(db.pedidos.find(filtro, proyeccion).sort("fecha", 1))
print(f"Filtro: {filtro}")
print(f"Proyección: {proyeccion}")
print(f"Pedidos encontrados: {len(resultado)} (se muestran los 10 primeros)")
for doc in resultado[:10]:
    print(f"  {doc}")

# ---------------------------------------------------------------------------
# Q2. $unwind de items: 5 productos con más unidades vendidas
# ---------------------------------------------------------------------------
titulo("Q2 - Top 5 productos con más unidades vendidas ($unwind + $group + $lookup)")
q2 = [
    {"$match": {"estado": "Completado"}},
    {"$unwind": "$items"},
    {"$group": {"_id": "$items.producto_id", "unidades": {"$sum": "$items.cantidad"}}},
    {"$sort": {"unidades": -1, "_id": 1}},
    {"$limit": 5},
    {"$lookup": {"from": "productos", "localField": "_id", "foreignField": "_id", "as": "p"}},
    {"$project": {"_id": 0, "producto_id": "$_id", "producto": {"$first": "$p.nombre"},
                  "categoria": {"$first": "$p.categoria"}, "unidades": 1}},
]
print(f"{'#':<3}{'producto_id':<12}{'producto':<28}{'categoria':<16}{'unidades':>9}")
for i, d in enumerate(db.pedidos.aggregate(q2), 1):
    print(f"{i:<3}{d['producto_id']:<12}{d['producto']:<28}{d['categoria']:<16}{d['unidades']:>9}")

# ---------------------------------------------------------------------------
# Q3. $group: total vendido por mes (pedidos «Completado»)
# ---------------------------------------------------------------------------
titulo("Q3 - Total vendido por mes, pedidos «Completado» ($unwind + $group)")
q3 = [
    {"$match": {"estado": "Completado"}},
    {"$unwind": "$items"},
    {"$group": {
        "_id": {"$substrCP": ["$fecha", 0, 7]},                     # 'AAAA-MM' desde la fecha en texto
        "total": {"$sum": {"$multiply": ["$items.cantidad", precio_num]}},
        "pedidos": {"$addToSet": "$_id"},
    }},
    {"$project": {"_id": 0, "mes": "$_id", "total": 1, "pedidos": {"$size": "$pedidos"}}},
    {"$sort": {"mes": 1}},
]
print(f"{'mes':<10}{'pedidos':>9}{'total vendido':>18}")
suma = 0
for d in db.pedidos.aggregate(q3):
    suma += d["total"]
    print(f"{d['mes']:<10}{d['pedidos']:>9}{'$' + format(round(d['total']), ',').replace(',', '.'):>18}")
print(f"{'TOTAL':<19}{'$' + format(round(suma), ',').replace(',', '.'):>18}")
print("Nota: incluye los 25 pedidos duplicados del origen; etl.py los elimina (T1).")

# ---------------------------------------------------------------------------
# Q4. $lookup entre pedidos y clientes: cantidad de pedidos por región
# ---------------------------------------------------------------------------
titulo("Q4 - Pedidos por región ($lookup pedidos -> clientes + $group)")
# Región normalizada dentro de la consulta: trim + minúsculas + mayúscula inicial por palabra
region_norm = {"$reduce": {
    "input": {"$split": [{"$replaceAll": {"input": {"$toLower": {"$trim": {"input": "$c.region"}}},
                                          "find": "Í", "replacement": "í"}}, " "]},
    "initialValue": "",
    "in": {"$concat": ["$$value", {"$cond": [{"$eq": ["$$value", ""]}, "", " "]},
                       {"$toUpper": {"$substrCP": ["$$this", 0, 1]}},
                       {"$substrCP": ["$$this", 1, 100]}]},
}}
q4 = [
    {"$lookup": {"from": "clientes", "localField": "cliente_id", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$group": {"_id": region_norm, "pedidos": {"$sum": 1}}},
    {"$sort": {"pedidos": -1}},
]
print(f"{'region':<16}{'pedidos':>9}")
for d in db.pedidos.aggregate(q4):
    print(f"{d['_id']:<16}{d['pedidos']:>9}")
