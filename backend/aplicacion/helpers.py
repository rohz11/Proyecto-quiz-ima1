"""
Helpers compartidos entre las rutas del backend.
Centraliza lógica repetida: resolución de roles, construcción de respuestas,
y validación de ObjectId de MongoDB.
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from bson import ObjectId

from aplicacion.modelos import Usuario, Rol
from aplicacion.esquemas import UsuarioRespuesta


def obtener_nombre_rol(bd: Session, rol_id: int) -> str:
    """Obtiene el nombre del rol dado su ID. Retorna 'desconocido' si no existe."""
    resultado_rol = bd.execute(select(Rol).where(Rol.rol_id == rol_id))
    rol = resultado_rol.scalar_one_or_none()
    return rol.rol_nombre if rol else "desconocido"


def construir_usuario_respuesta(usuario: Usuario, bd: Session) -> UsuarioRespuesta:
    """Construye un UsuarioRespuesta a partir de un modelo Usuario y la BD."""
    nombre_rol = obtener_nombre_rol(bd, usuario.usu_fk_rol)
    return UsuarioRespuesta(
        usu_id=usuario.usu_id,
        usu_nombre=usuario.usu_nombre,
        usu_apellido=usuario.usu_apellido,
        usu_email=usuario.usu_email,
        usu_puntos_app=usuario.usu_puntos_app,
        usu_fk_rol=usuario.usu_fk_rol,
        usu_activo=usuario.usu_activo,
        rol_nombre=nombre_rol,
        usu_imagen=usuario.usu_imagen
    )


def validar_object_id(quiz_id: str) -> ObjectId:
    """Valida y convierte un string a ObjectId de MongoDB."""
    try:
        return ObjectId(quiz_id)
    except Exception:
        raise HTTPException(status_code=400, detail="ID inválido")
