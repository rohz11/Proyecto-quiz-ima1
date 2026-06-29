from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario
from aplicacion.esquemas import UsuarioRespuesta
from aplicacion.helpers import construir_usuario_respuesta

router = APIRouter(prefix="/usuarios", tags=["Gestión de Usuarios"])


@router.get("/", response_model=list[UsuarioRespuesta])
def listar_usuarios(bd: Session = Depends(get_db)):
    """Lista todos los usuarios con su información y rol"""
    resultado = bd.execute(select(Usuario))
    usuarios = resultado.scalars().all()
    
    usuarios_respuesta = []
    for usuario in usuarios:
        resp = construir_usuario_respuesta(usuario, bd)
        print(f"Usuario: {usuario.usu_email}, Rol ID: {usuario.usu_fk_rol}, Rol nombre: {resp.rol_nombre}, Activo: {usuario.usu_activo}")
        usuarios_respuesta.append(resp)
    
    return usuarios_respuesta


@router.get("/{usuario_id}", response_model=UsuarioRespuesta)
def obtener_usuario(usuario_id: int, bd: Session = Depends(get_db)):
    """Obtiene un usuario específico por ID"""
    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    return construir_usuario_respuesta(usuario, bd)


@router.put("/{usuario_id}", response_model=UsuarioRespuesta)
def actualizar_usuario(usuario_id: int, datos: dict, bd: Session = Depends(get_db)):
    """Actualiza datos de un usuario"""
    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Actualizar campos permitidos
    if 'usu_nombre' in datos:
        usuario.usu_nombre = datos['usu_nombre']
    if 'usu_apellido' in datos:
        usuario.usu_apellido = datos['usu_apellido']
    if 'usu_email' in datos:
        usuario.usu_email = datos['usu_email']
    if 'usu_fk_rol' in datos:
        usuario.usu_fk_rol = datos['usu_fk_rol']
    if 'usu_activo' in datos:
        usuario.usu_activo = datos['usu_activo']
    if 'usu_imagen' in datos:
        usuario.usu_imagen = datos['usu_imagen']
    
    bd.commit()
    bd.refresh(usuario)
    
    return construir_usuario_respuesta(usuario, bd)


@router.delete("/{usuario_id}")
def eliminar_usuario(usuario_id: int, bd: Session = Depends(get_db)):
    """Elimina un usuario"""
    resultado = bd.execute(select(Usuario).where(Usuario.usu_id == usuario_id))
    usuario = resultado.scalar_one_or_none()
    
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    bd.delete(usuario)
    bd.commit()
    
    return {"mensaje": "Usuario eliminado exitosamente"}
