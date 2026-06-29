import os
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Importo todas las rutas - login, registro y quices
from aplicacion.rutas import login, registro, usuarios, rutas_quices, quices_mongo

logger = logging.getLogger(__name__)

app = FastAPI(docs_url=None if os.getenv("ENTORNO") == "produccion" else "/docs",
              redoc_url=None if os.getenv("ENTORNO") == "produccion" else "/redoc")

# CORS: leer origenes permitidos desde variable de entorno
_origenes_raw = os.getenv("CORS_ORIGINS", "")
origenes_permitidos = [o.strip() for o in _origenes_raw.split(",") if o.strip()] if _origenes_raw else []

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes_permitidos,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(login.router)
app.include_router(registro.router)
app.include_router(usuarios.router)
app.include_router(rutas_quices.router)
app.include_router(quices_mongo.router)

@app.get("/")
async def raiz():
    return {"mensaje": "API funcionando"}

@app.get("/health")
async def health_check():
    from aplicacion.conexion_bd import coleccion_quices, mongo_client

    try:
        if mongo_client:
            await mongo_client.admin.command("ping")
            return {"status": "ok", "mongo": "conectado"}
        else:
            return {"status": "error", "mongo": "no inicializado"}
    except Exception as e:
        logger.error("Health check fallo: %s", e)
        return {"status": "error", "mongo": "error de conexion"}