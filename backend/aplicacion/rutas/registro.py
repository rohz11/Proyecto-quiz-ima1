import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario, Rol
from aplicacion.esquemas import DatosRegistro, RespuestaLogin, UsuarioRespuesta
from aplicacion.seguridad import hashear_password, crear_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticacion"])


@router.post("/registro", response_model=RespuestaLogin)
def registro(datos: DatosRegistro, bd: Session = Depends(get_db)):
    resultado = bd.execute(
        select(Usuario).where(Usuario.usu_email == datos.email)
    )
    usuario_existente = resultado.scalar_one_or_none()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="El email ya esta registrado")

    tipo_rol = "profesor" if datos.tipo == "profesor" else "alumno"
    resultado_rol = bd.execute(select(Rol).where(Rol.rol_nombre == tipo_rol))
    rol = resultado_rol.scalar_one_or_none()

    if not rol:
        raise HTTPException(status_code=400, detail=f"El rol '{tipo_rol}' no existe")

    nuevo_usuario = Usuario(
        usu_nombre=datos.nombre,
        usu_apellido=datos.apellido,
        usu_email=datos.email,
        usu_password_hash=hashear_password(datos.password),
        usu_fk_rol=rol.rol_id,
        usu_imagen=datos.imagen,
        usu_activo=True,
    )

    bd.add(nuevo_usuario)
    bd.commit()
    bd.refresh(nuevo_usuario)

    token = crear_token(datos={"sub": str(nuevo_usuario.usu_id)})

    resultado_rol = bd.execute(
        select(Rol).where(Rol.rol_id == nuevo_usuario.usu_fk_rol)
    )
    rol = resultado_rol.scalar_one_or_none()
    nombre_rol = rol.rol_nombre if rol else "desconocido"

    return RespuestaLogin(
        token_acceso=token,
        usuario=UsuarioRespuesta(
            usu_id=nuevo_usuario.usu_id,
            usu_nombre=nuevo_usuario.usu_nombre,
            usu_apellido=nuevo_usuario.usu_apellido,
            usu_email=nuevo_usuario.usu_email,
            usu_puntos_app=nuevo_usuario.usu_puntos_app,
            usu_fk_rol=nuevo_usuario.usu_fk_rol,
            usu_activo=nuevo_usuario.usu_activo,
            rol_nombre=nombre_rol,
            usu_imagen=nuevo_usuario.usu_imagen,
        ),
    )
