"""
Módulo centralizado de seguridad.
Contiene funciones de hashing, verificación de contraseñas y generación de tokens JWT.
Antes estaban duplicadas en login.py y registro.py.
"""
import os
from datetime import datetime, timedelta
from jose import jwt
import bcrypt

# --- CONFIGURACIÓN DE SEGURIDAD ---
CLAVE_SECRETA = os.getenv("CLAVE_SECRETA", "clave_extremadamente_secreta_123")
ALGORITMO = "HS256"


def verificar_password(password_plana: str, password_hasheada: str) -> bool:
    """Verifica una contraseña plana contra su hash bcrypt."""
    password_bytes = password_plana.encode('utf-8')[:72]
    hash_bytes = password_hasheada.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hash_bytes)


def hashear_password(password: str) -> str:
    """Genera un hash bcrypt de la contraseña (máximo 72 bytes)."""
    password_bytes = password.encode('utf-8')[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode('utf-8')


def crear_token(datos: dict) -> str:
    """Genera un token JWT que expira en 1 día."""
    expira = datetime.utcnow() + timedelta(days=1)
    to_encode = datos.copy()
    to_encode.update({"exp": expira})
    return jwt.encode(to_encode, CLAVE_SECRETA, algorithm=ALGORITMO)
