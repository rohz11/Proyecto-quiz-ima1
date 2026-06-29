import os
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rutas import rutas_quices, quices_mongo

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

@app.get("/")
def read_root():
    return {"mensaje": "¡El backend está vivo!", "status": "ok"}

@app.get("/health")
async def health_check():
    """Verificar estado de las conexiones"""
    from conexion_bd import coleccion_quices, mongo_client
    
    mongo_status = "ok"

    try:
        if mongo_client:
            await mongo_client.admin.command('ping')
        else:
            mongo_status = "error"
    except Exception as e:
        mongo_status = "error"
        logger.error("Health check fallo: %s", e)
    
    return {
        "status": "ok" if mongo_status == "ok" else "error",
        "mongo": {
            "status": mongo_status,
            "coleccion_quices": "ok" if coleccion_quices is not None else "error"
        }
    }

# Routers
app.include_router(rutas_quices.router)
app.include_router(quices_mongo.router)