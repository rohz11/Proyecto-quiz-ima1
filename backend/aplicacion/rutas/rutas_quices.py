import random
import string
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from bson import ObjectId

from aplicacion.conexion_bd import get_db, coleccion_quices
from aplicacion import modelos
from aplicacion.modelos import Usuario
from aplicacion.seguridad import requiere_rol

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/sesiones",
    tags=["Sesiones de Quiz"]
)

ROL_PROFESOR = 2
ROL_MASTER = 3

# Función para generar el código de acceso único
def generar_codigo_acceso(longitud=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=longitud))

@router.post("/crear")
async def crear_sesion(
    id_quiz_mongo: str,
    id_materia: int,
    usuario: Usuario = Depends(requiere_rol(ROL_PROFESOR, ROL_MASTER)),
    db: Session = Depends(get_db),
):
    # 1. Validar si el ID de Mongo tiene formato correcto
    try:
        obj_id = ObjectId(id_quiz_mongo)
    except Exception:
        raise HTTPException(status_code=400, detail="El ID de Mongo no es válido")

    # 2. Verificar existencia en MongoDB (Ajustado a tu estructura de sub-objeto)
    # Buscamos por ID y que en la configuración el campo activo sea True
    quiz_existente = await coleccion_quices.find_one({
        "_id": obj_id, 
        "configuracion.activo": True 
    })

    if not quiz_existente:
        raise HTTPException(
            status_code=404, 
            detail="El Quiz no existe en la biblioteca de Mongo o no está marcado como activo"
        )

    # 3. Generar código aleatorio único
    codigo = generar_codigo_acceso()

    # 4. Guardar en PostgreSQL (Esquema evaluacion)
    nueva_sesion = modelos.SesionQuiz(
        ses_codigo_acceso=codigo,
        ses_id_quiz_mongo=id_quiz_mongo,
        ses_fk_materia=id_materia,
        ses_tipo="Sincrono",
        ses_activo=True
    )

    try:
        db.add(nueva_sesion)
        db.commit()
        db.refresh(nueva_sesion)
    except Exception as e:
        db.rollback()
        logger.error("Error al guardar sesion en Postgres: %s", e)
        raise HTTPException(
            status_code=500,
            detail="Error al crear la sesion de quiz"
        )

    return {
        "status": "success",
        "mensaje": "Sesión de Quiz creada exitosamente",
        "codigo_para_estudiantes": codigo,
        "quiz_titulo": quiz_existente.get("configuracion", {}).get("nombre_quiz")
    }