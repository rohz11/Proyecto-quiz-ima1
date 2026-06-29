import os
import logging
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
from jose import jwt, JWTError
import bcrypt

from aplicacion.conexion_bd import get_db
from aplicacion.modelos import Usuario

logger = logging.getLogger(__name__)

# --- CONFIGURACION JWT ---
CLAVE_SECRETA = os.getenv("CLAVE_SECRETA")
if not CLAVE_SECRETA:
    raise RuntimeError(
        "La variable de entorno CLAVE_SECRETA no esta definida. "
        "Configura una clave segura en tu archivo .env antes de iniciar el servidor."
    )

ALGORITMO = "HS256"
TOKEN_EXPIRACION_HORAS = 24

esquema_bearer = HTTPBearer()


# --- HELPERS DE HASHING ---
def hashear_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verificar_password(password_plana: str, password_hasheada: str) -> bool:
    password_bytes = password_plana.encode("utf-8")[:72]
    hash_bytes = password_hasheada.encode("utf-8")
    return bcrypt.checkpw(password_bytes, hash_bytes)


# --- CREACION Y VERIFICACION DE TOKENS ---
def crear_token(datos: dict) -> str:
    expira = datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRACION_HORAS)
    to_encode = datos.copy()
    to_encode.update({"exp": expira})
    return jwt.encode(to_encode, CLAVE_SECRETA, algorithm=ALGORITMO)


def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_bearer),
    bd: Session = Depends(get_db),
) -> Usuario:
    token = credenciales.credentials
    try:
        payload = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
        usuario_id: str | None = payload.get("sub")
        if usuario_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token invalido",
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalido o expirado",
        )

    resultado = bd.execute(
        select(Usuario).where(
            Usuario.usu_id == int(usuario_id),
            Usuario.usu_activo == True,
        )
    )
    usuario = resultado.scalar_one_or_none()
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo",
        )
    return usuario


def requiere_rol(*roles_permitidos: int):
    """Dependencia que verifica que el usuario tenga uno de los roles indicados.

    Uso:
        @router.get("/admin", dependencies=[Depends(requiere_rol(3))])
    """
    def verificar(usuario: Usuario = Depends(obtener_usuario_actual)):
        if usuario.usu_fk_rol not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta accion",
            )
        return usuario
    return verificar
