import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario, Rol
from aplicacion.esquemas import DatosLogin, RespuestaLogin, UsuarioRespuesta
from aplicacion.seguridad import verificar_password, crear_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticacion"])


@router.post("/login", response_model=RespuestaLogin)
def login(datos: DatosLogin, bd: Session = Depends(get_db)):
    resultado = bd.execute(
        select(Usuario).where(
            Usuario.usu_email == datos.email,
            Usuario.usu_activo == True,
        )
    )
    usuario = resultado.scalar_one_or_none()

    if not usuario:
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")

    if not verificar_password(datos.password, usuario.usu_password_hash):
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")

    token = crear_token(datos={"sub": str(usuario.usu_id)})

    resultado_rol = bd.execute(select(Rol).where(Rol.rol_id == usuario.usu_fk_rol))
    rol = resultado_rol.scalar_one_or_none()
    nombre_rol = rol.rol_nombre if rol else "desconocido"

    return RespuestaLogin(
        token_acceso=token,
        usuario=UsuarioRespuesta(
            usu_id=usuario.usu_id,
            usu_nombre=usuario.usu_nombre,
            usu_apellido=usuario.usu_apellido,
            usu_email=usuario.usu_email,
            usu_puntos_app=usuario.usu_puntos_app,
            usu_fk_rol=usuario.usu_fk_rol,
            usu_activo=usuario.usu_activo,
            rol_nombre=nombre_rol,
            usu_imagen=usuario.usu_imagen,
        ),
    )
