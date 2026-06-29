from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario, Rol
from aplicacion.esquemas import DatosRegistro, RespuestaLogin
from aplicacion.seguridad import hashear_password, crear_token
from aplicacion.helpers import construir_usuario_respuesta

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/registro", response_model=RespuestaLogin)
def registro(datos: DatosRegistro, bd: Session = Depends(get_db)):
    # Verifica si email ya existe
    resultado = bd.execute(
        select(Usuario).where(Usuario.usu_email == datos.email)
    )
    usuario_existente = resultado.scalar_one_or_none()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    # Determinar rol según el tipo de registro
    tipo_rol = "profesor" if datos.tipo == "profesor" else "alumno"
    resultado_rol = bd.execute(select(Rol).where(Rol.rol_nombre == tipo_rol))
    rol = resultado_rol.scalar_one_or_none()
    
    if not rol:
        raise HTTPException(status_code=400, detail=f"El rol '{tipo_rol}' no existe")
    else:
        rol_id = rol.rol_id
    
    # Crea usuario con PASSWORD HASHEADA
    nuevo_usuario = Usuario(
        usu_nombre=datos.nombre,
        usu_apellido=datos.apellido,
        usu_email=datos.email,
        usu_password_hash=hashear_password(datos.password),
        usu_fk_rol=rol_id,
        usu_imagen=datos.imagen,
        usu_activo=True
    )
    
    bd.add(nuevo_usuario)
    bd.commit()
    bd.refresh(nuevo_usuario)
    
    token = crear_token(datos={"sub": str(nuevo_usuario.usu_id)})
    usuario_resp = construir_usuario_respuesta(nuevo_usuario, bd)
    
    return RespuestaLogin(
        token_acceso=token,
        usuario=usuario_resp
    )
