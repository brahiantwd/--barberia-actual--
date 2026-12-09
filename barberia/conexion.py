
import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

# Cargar las variables del archivo .env
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Obtener la URI de MongoDB Atlas
URI = os.getenv("MONGODB_URI")

if not URI:
    raise RuntimeError(
        "No se encontró MONGODB_URI en el archivo .env"
    )

# Crear conexión con MongoDB
cliente_mongo = MongoClient(
    URI,
    serverSelectionTimeoutMS=5000
)

# Seleccionar la base de datos
db = cliente_mongo["barberiaNextCode"]

# Colecciones del sistema
barberos = db["barberos"]
clientes = db["clientes"]
servicios = db["servicios"]
horarios = db["horarios"]
citas = db["citas"]
productos = db["productos"]
notificaciones = db["notificaciones"]
usuarios = db["usuarios"]


def verificar_conexion():
    """Comprueba que MongoDB Atlas esté disponible."""
    cliente_mongo.admin.command("ping")
    return True
