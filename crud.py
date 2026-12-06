"""Paso 2 - Operaciones CRUD sobre mercabox (PyMongo).

Simula operaciones reales de la tienda:
  C  Create  registrar un cliente nuevo
  R  Read    consultar el cliente recién creado
  U  Update  actualizar el precio de un producto
  D  Delete  eliminar el cliente creado (la base queda con 200 clientes)

Uso (PowerShell, con $env:MONGO_URI definido):
    py crud.py
Se puede ejecutar varias veces: si el cliente de prueba ya existe, lo reemplaza.
"""
from datetime import datetime

from conexion import get_client, titulo

db = get_client()["mercabox"]

CLIENTE = {
    "_id": "cli_9001",
    "nombre": "Camila Prueba CRUD",
    "email": "camila.prueba@correo-ejemplo.com",
    "region": "Metropolitana",
    "fecha_registro": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),   # mismo formato texto del anexo
}
PRODUCTO_ID = "prod_1"
NUEVO_PRECIO = 44990

titulo("Estado inicial")
print(f"clientes: {db.clientes.count_documents({})} documentos")

# ----------------------------------------------------------------- CREATE
titulo("C - Crear un cliente nuevo (insert_one)")
db.clientes.delete_one({"_id": CLIENTE["_id"]})       # por si quedó de una ejecución anterior
r = db.clientes.insert_one(CLIENTE)
print(f"insertado: {r.inserted_id}  ->  clientes: {db.clientes.count_documents({})}")

# ----------------------------------------------------------------- READ
titulo("R - Leer el cliente creado (find_one)")
print(db.clientes.find_one({"_id": CLIENTE["_id"]}))

# ----------------------------------------------------------------- UPDATE
titulo(f"U - Actualizar el precio de {PRODUCTO_ID} (update_one con $set)")
antes = db.productos.find_one({"_id": PRODUCTO_ID}, {"_id": 0, "nombre": 1, "precio": 1})
r = db.productos.update_one({"_id": PRODUCTO_ID}, {"$set": {"precio": NUEVO_PRECIO}})
despues = db.productos.find_one({"_id": PRODUCTO_ID}, {"_id": 0, "nombre": 1, "precio": 1})
print(f"antes:   {antes}")
print(f"después: {despues}")
print(f"matched={r.matched_count}  modified={r.modified_count}")

# ----------------------------------------------------------------- DELETE
titulo("D - Eliminar el cliente creado (delete_one)")
r = db.clientes.delete_one({"_id": CLIENTE["_id"]})
print(f"eliminados: {r.deleted_count}")
print(f"¿sigue existiendo?: {db.clientes.find_one({'_id': CLIENTE['_id']}) is not None}")
print(f"clientes: {db.clientes.count_documents({})} documentos")
