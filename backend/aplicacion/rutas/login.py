from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario
from aplicacion.esquemas import DatosLogin, RespuestaLogin
from aplicacion.seguridad import verificar_password, crear_token
from aplicacion.helpers import construir_usuario_respuesta

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=RespuestaLogin)
def login(datos: DatosLogin, bd: Session = Depends(get_db)):
    print(f"Intento de login: email={datos.email}")
    
    resultado = bd.execute(
        select(Usuario).where(
            Usuario.usu_email == datos.email,
            Usuario.usu_activo == True
        )
    )
    usuario = resultado.scalar_one_or_none()
    
    print(f"Usuario encontrado: {usuario is not None}")
    
    if not usuario:
        print("Usuario no encontrado o inactivo")
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")
    
    print(f"Usuario activo: {usuario.usu_activo}")
    
    if not verificar_password(datos.password, usuario.usu_password_hash):
        print("Contraseña incorrecta")
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")
    
    print("Contraseña correcta")
    
    token = crear_token(datos={"sub": str(usuario.usu_id)})
    usuario_resp = construir_usuario_respuesta(usuario, bd)
    
    print(f"Rol del usuario: {usuario_resp.rol_nombre}")
    
    return RespuestaLogin(
        token_acceso=token,
        usuario=usuario_resp
    )
