import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario, Rol
from aplicacion.esquemas import UsuarioRespuesta, UsuarioActualizar
from aplicacion.seguridad import obtener_usuario_actual, requiere_rol

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/usuarios", tags=["Gestion de Usuarios"])

ROL_MASTER = 3


def _construir_respuesta(usuario: Usuario, bd: Session) -> UsuarioRespuesta:
    resultado_rol = bd.execute(select(Rol).where(Rol.rol_id == usuario.usu_fk_rol))
    rol = resultado_rol.scalar_one_or_none()
    nombre_rol = rol.rol_nombre if rol else "desconocido"
    return UsuarioRespuesta(
        usu_id=usuario.usu_id,
        usu_nombre=usuario.usu_nombre,
        usu_apellido=usuario.usu_apellido,
        usu_email=usuario.usu_email,
        usu_puntos_app=usuario.usu_puntos_app,
        usu_fk_rol=usuario.usu_fk_rol,
        usu_activo=usuario.usu_activo,
        rol_nombre=nombre_rol,
        usu_imagen=usuario.usu_imagen,
    )


@router.get("/", response_model=list[UsuarioRespuesta])
def listar_usuarios(
    admin: Usuario = Depends(requiere_rol(ROL_MASTER)),
    bd: Session = Depends(get_db),
):
    resultado = bd.execute(select(Usuario))
    usuarios = resultado.scalars().all()
    return [_construir_respuesta(u, bd) for u in usuarios]


@router.get("/{usuario_id}", response_model=UsuarioRespuesta)
def obtener_usuario(
    usuario_id: int,
    usuario_actual: Usuario = Depends(obtener_usuario_actual),
    bd: Session = Depends(get_db),
):
    if usuario_actual.usu_fk_rol != ROL_MASTER and usuario_actual.usu_id != usuario_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para ver este usuario")

    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return _construir_respuesta(usuario, bd)


@router.put("/{usuario_id}", response_model=UsuarioRespuesta)
def actualizar_usuario(
    usuario_id: int,
    datos: UsuarioActualizar,
    usuario_actual: Usuario = Depends(obtener_usuario_actual),
    bd: Session = Depends(get_db),
):
    es_admin = usuario_actual.usu_fk_rol == ROL_MASTER
    if not es_admin and usuario_actual.usu_id != usuario_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para modificar este usuario")

    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if datos.usu_nombre is not None:
        usuario.usu_nombre = datos.usu_nombre
    if datos.usu_apellido is not None:
        usuario.usu_apellido = datos.usu_apellido
    if datos.usu_email is not None:
        usuario.usu_email = datos.usu_email
    if datos.usu_imagen is not None:
        usuario.usu_imagen = datos.usu_imagen

    # Solo un admin puede cambiar rol o estado activo
    if datos.usu_fk_rol is not None:
        if not es_admin:
            raise HTTPException(status_code=403, detail="Solo un administrador puede cambiar roles")
        usuario.usu_fk_rol = datos.usu_fk_rol
    if datos.usu_activo is not None:
        if not es_admin:
            raise HTTPException(status_code=403, detail="Solo un administrador puede cambiar el estado")
        usuario.usu_activo = datos.usu_activo

    bd.commit()
    bd.refresh(usuario)
    return _construir_respuesta(usuario, bd)


@router.delete("/{usuario_id}")
def eliminar_usuario(
    usuario_id: int,
    admin: Usuario = Depends(requiere_rol(ROL_MASTER)),
    bd: Session = Depends(get_db),
):
    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    bd.delete(usuario)
    bd.commit()
    return {"mensaje": "Usuario eliminado exitosamente"}
