"""Conexión compartida a MongoDB Atlas para todos los scripts de MercaBox.

Lee la cadena de conexión desde la variable de entorno MONGO_URI (igual que
cargar.py). Si no existe, la pide por teclado sin mostrarla.
No se guarda ninguna contraseña en el código ni en el repositorio.

PowerShell:
    $env:MONGO_URI="mongodb+srv://USUARIO:CLAVE@cluster0.xxxxx.mongodb.net/"
"""
import os
from getpass import getpass

from pymongo import MongoClient


def get_client():
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    client = MongoClient(uri, serverSelectionTimeoutMS=15000)
    client.admin.command("ping")
    return client


def titulo(texto):
    print("\n" + "=" * 72)
    print(texto)
    print("=" * 72)
