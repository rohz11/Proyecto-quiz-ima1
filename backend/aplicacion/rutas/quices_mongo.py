"""
Endpoints CRUD para quices en MongoDB.
Requieren autenticacion (rol profesor o master).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from datetime import datetime, timezone
import logging

from aplicacion.conexion_bd import coleccion_quices
from aplicacion.esquemas_quiz import QuizCrear
from aplicacion.modelos import Usuario
from aplicacion.seguridad import obtener_usuario_actual, requiere_rol

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/quices", tags=["Quices MongoDB"])

ROL_PROFESOR = 2
ROL_MASTER = 3


def quiz_helper(quiz) -> dict:
    return {
        "_id": str(quiz["_id"]),
        "metadatos": quiz.get("metadatos", {}),
        "preguntas": quiz.get("preguntas", []),
    }


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
async def crear_quiz(
    quiz: QuizCrear,
    usuario: Usuario = Depends(requiere_rol(ROL_PROFESOR, ROL_MASTER)),
):
    if coleccion_quices is None:
        raise HTTPException(status_code=500, detail="Error de conexion con MongoDB")

    try:
        quiz_dict = quiz.model_dump()
        quiz_dict["metadatos"]["autor_id"] = usuario.usu_id
        quiz_dict["metadatos"]["fecha_creacion"] = datetime.now(timezone.utc)

        result = await coleccion_quices.insert_one(quiz_dict)
        logger.info("Quiz creado con ID: %s por usuario %s", result.inserted_id, usuario.usu_id)
        return {
            "status": "success",
            "mensaje": "Quiz creado exitosamente",
            "quiz_id": str(result.inserted_id),
        }
    except Exception as e:
        logger.error("Error al crear quiz: %s", e)
        raise HTTPException(status_code=500, detail="Error al guardar quiz")


@router.get("/")
async def listar_quices(
    autor_id: int = None,
    usuario: Usuario = Depends(obtener_usuario_actual),
):
    if coleccion_quices is None:
        raise HTTPException(status_code=500, detail="Error de conexion con MongoDB")

    try:
        query = {}
        # Un profesor solo ve sus propios quices; un master puede ver todos
        if usuario.usu_fk_rol == ROL_MASTER and autor_id:
            query["metadatos.autor_id"] = autor_id
        elif usuario.usu_fk_rol != ROL_MASTER:
            query["metadatos.autor_id"] = usuario.usu_id

        quices = await coleccion_quices.find(query).to_list(length=100)

        resultado = []
        for quiz in quices:
            metadatos = quiz.get("metadatos", {})
            resultado.append({
                "_id": str(quiz["_id"]),
                "titulo": metadatos.get("titulo", "Sin titulo"),
                "tema": metadatos.get("tema"),
                "imagen_portada": metadatos.get("imagen_portada"),
                "fecha_creacion": metadatos.get("fecha_creacion"),
                "cantidad_preguntas": len(quiz.get("preguntas", [])),
            })

        return {"quices": resultado}
    except Exception as e:
        logger.error("Error listando quices: %s", e)
        raise HTTPException(status_code=500, detail="Error al listar quices")


@router.get("/{quiz_id}")
async def obtener_quiz(
    quiz_id: str,
    usuario: Usuario = Depends(obtener_usuario_actual),
):
    try:
        obj_id = ObjectId(quiz_id)
    except Exception:
        raise HTTPException(status_code=400, detail="ID invalido")

    quiz = await coleccion_quices.find_one({"_id": obj_id})
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")

    return quiz_helper(quiz)


@router.put("/{quiz_id}")
async def actualizar_quiz(
    quiz_id: str,
    quiz: QuizCrear,
    usuario: Usuario = Depends(requiere_rol(ROL_PROFESOR, ROL_MASTER)),
):
    try:
        obj_id = ObjectId(quiz_id)
    except Exception:
        raise HTTPException(status_code=400, detail="ID invalido")

    quiz_dict = quiz.model_dump()
    quiz_dict["metadatos"]["fecha_actualizacion"] = datetime.now(timezone.utc)

    result = await coleccion_quices.update_one(
        {"_id": obj_id},
        {"$set": quiz_dict},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")

    return {"status": "success", "mensaje": "Quiz actualizado"}


@router.delete("/{quiz_id}")
async def eliminar_quiz(
    quiz_id: str,
    usuario: Usuario = Depends(requiere_rol(ROL_PROFESOR, ROL_MASTER)),
):
    try:
        obj_id = ObjectId(quiz_id)
    except Exception:
        raise HTTPException(status_code=400, detail="ID invalido")

    result = await coleccion_quices.delete_one({"_id": obj_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")

    return {"status": "success", "mensaje": "Quiz eliminado"}
