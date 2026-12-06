"""Paso 4 - API REST de MercaBox con Flask.

Lee desde MongoDB Atlas (base mercabox_analitica, generada por etl.py):
  GET /kpis            los cuatro KPIs con su meta y si se cumple
  GET /top-productos   los 5 productos con mayor monto vendido

Uso (PowerShell, con $env:MONGO_URI definido):
    py api.py
Luego abrir en el navegador:
    http://127.0.0.1:5000/kpis
    http://127.0.0.1:5000/top-productos
"""
from flask import Flask, jsonify

from conexion import get_client

db = get_client()["mercabox_analitica"]
app = Flask(__name__)
app.json.ensure_ascii = False      # muestra tildes y ñ tal cual
app.json.sort_keys = False         # respeta el orden de los campos


@app.get("/")
def inicio():
    return jsonify({"api": "MercaBox", "endpoints": ["/kpis", "/top-productos"]})


@app.get("/kpis")
def kpis():
    r = next(db.pedidos_limpios.aggregate([
        {"$group": {
            "_id": None,
            "ventas": {"$sum": {"$cond": [{"$eq": ["$completado", 1]}, "$total", 0]}},
            "ticket": {"$avg": {"$cond": [{"$eq": ["$completado", 1]}, "$total", None]}},
            "conversion": {"$avg": "$completado"},
            "nuevos": {"$avg": "$cliente_nuevo"},
            "pedidos": {"$sum": 1},
        }}
    ]))

    def kpi(codigo, nombre, valor, meta, unidad):
        valor = round(valor) if unidad == "CLP" else round(valor, 1)
        return {"kpi": codigo, "nombre": nombre, "valor": valor, "unidad": unidad,
                "meta": meta, "cumple": valor >= meta}

    return jsonify({
        "pedidos_analizados": r["pedidos"],
        "kpis": [
            kpi("K1", "Ventas totales", r["ventas"], 110_000_000, "CLP"),
            kpi("K2", "Ticket promedio", r["ticket"], 100_000, "CLP"),
            kpi("K3", "Tasa de conversión", r["conversion"] * 100, 80, "%"),
            kpi("K4", "Pedidos de clientes nuevos", r["nuevos"] * 100, 25, "%"),
        ],
    })


@app.get("/top-productos")
def top_productos():
    top = list(db.detalle_ventas.aggregate([
        {"$group": {"_id": "$producto", "categoria": {"$first": "$categoria"},
                    "unidades": {"$sum": "$cantidad"}, "monto": {"$sum": "$monto"}}},
        {"$sort": {"monto": -1}},
        {"$limit": 5},
    ]))
    return jsonify([
        {"posicion": i, "producto": p["_id"], "categoria": p["categoria"],
         "unidades": p["unidades"], "monto": round(p["monto"])}
        for i, p in enumerate(top, 1)
    ])


if __name__ == "__main__":
    app.run(debug=False, port=5000)
