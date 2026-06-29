"""Unit tests for backend utility/helper functions.

Covers:
- login.py: verificar_password, crear_token
- registro.py: hashear_password, crear_token
- rutas_quices.py: generar_codigo_acceso
- quices_mongo.py: quiz_helper
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch
from jose import jwt
from bson import ObjectId
import bcrypt


# ---------------------------------------------------------------
# Password hashing & verification (login.py / registro.py)
# ---------------------------------------------------------------
class TestVerificarPassword:
    """Tests for aplicacion.rutas.login.verificar_password"""

    def test_correct_password(self):
        from aplicacion.rutas.login import verificar_password

        password = "mi_clave_secreta"
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        assert verificar_password(password, hashed) is True

    def test_wrong_password(self):
        from aplicacion.rutas.login import verificar_password

        hashed = bcrypt.hashpw(b"correcta", bcrypt.gensalt()).decode("utf-8")
        assert verificar_password("incorrecta", hashed) is False

    def test_unicode_password(self):
        from aplicacion.rutas.login import verificar_password

        password = "contraseña_con_ñ"
        hashed = bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")
        assert verificar_password(password, hashed) is True

    def test_empty_password_mismatch(self):
        from aplicacion.rutas.login import verificar_password

        hashed = bcrypt.hashpw(b"algo", bcrypt.gensalt()).decode("utf-8")
        assert verificar_password("", hashed) is False


class TestHashearPassword:
    """Tests for aplicacion.rutas.registro.hashear_password"""

    def test_returns_string(self):
        from aplicacion.rutas.registro import hashear_password

        result = hashear_password("password123")
        assert isinstance(result, str)

    def test_hashed_differs_from_plain(self):
        from aplicacion.rutas.registro import hashear_password

        result = hashear_password("password123")
        assert result != "password123"

    def test_hash_is_verifiable(self):
        from aplicacion.rutas.registro import hashear_password

        plain = "test_password"
        hashed = hashear_password(plain)
        assert bcrypt.checkpw(plain.encode("utf-8")[:72], hashed.encode("utf-8"))

    def test_long_password_truncated_at_72_bytes(self):
        from aplicacion.rutas.registro import hashear_password

        long_pw = "a" * 200
        hashed = hashear_password(long_pw)
        # bcrypt truncates at 72 bytes; verify using the first 72 chars
        assert bcrypt.checkpw(long_pw.encode("utf-8")[:72], hashed.encode("utf-8"))


# ---------------------------------------------------------------
# JWT token creation (login.py / registro.py)
# ---------------------------------------------------------------
class TestCrearToken:
    """Tests for crear_token in login.py (also duplicated in registro.py)."""

    def test_token_contains_subject(self):
        from aplicacion.rutas.login import crear_token, CLAVE_SECRETA, ALGORITMO

        token = crear_token({"sub": "42"})
        payload = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
        assert payload["sub"] == "42"

    def test_token_has_expiration(self):
        from aplicacion.rutas.login import crear_token, CLAVE_SECRETA, ALGORITMO

        token = crear_token({"sub": "1"})
        payload = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
        assert "exp" in payload

    def test_token_does_not_mutate_input(self):
        from aplicacion.rutas.login import crear_token

        datos = {"sub": "5"}
        crear_token(datos)
        assert "exp" not in datos

    def test_registro_crear_token_works(self):
        from aplicacion.rutas.registro import crear_token, CLAVE_SECRETA, ALGORITMO

        token = crear_token({"sub": "99"})
        payload = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
        assert payload["sub"] == "99"


# ---------------------------------------------------------------
# Access code generation (rutas_quices.py)
# ---------------------------------------------------------------
class TestGenerarCodigoAcceso:
    """Tests for aplicacion.rutas.rutas_quices.generar_codigo_acceso"""

    def test_default_length(self):
        from aplicacion.rutas.rutas_quices import generar_codigo_acceso

        code = generar_codigo_acceso()
        assert len(code) == 6

    def test_custom_length(self):
        from aplicacion.rutas.rutas_quices import generar_codigo_acceso

        code = generar_codigo_acceso(longitud=10)
        assert len(code) == 10

    def test_alphanumeric_uppercase(self):
        from aplicacion.rutas.rutas_quices import generar_codigo_acceso
        import string

        allowed = set(string.ascii_uppercase + string.digits)
        for _ in range(50):
            code = generar_codigo_acceso()
            assert all(c in allowed for c in code)

    def test_uniqueness_probabilistic(self):
        from aplicacion.rutas.rutas_quices import generar_codigo_acceso

        codes = {generar_codigo_acceso() for _ in range(100)}
        # With 36^6 possibilities, 100 codes should be unique
        assert len(codes) == 100


# ---------------------------------------------------------------
# quiz_helper (quices_mongo.py)
# ---------------------------------------------------------------
class TestQuizHelper:
    """Tests for aplicacion.rutas.quices_mongo.quiz_helper"""

    def test_converts_objectid_to_string(self):
        from aplicacion.rutas.quices_mongo import quiz_helper

        oid = ObjectId()
        doc = {
            "_id": oid,
            "metadatos": {"titulo": "Test"},
            "preguntas": [{"enunciado": "P1"}],
        }
        result = quiz_helper(doc)
        assert result["_id"] == str(oid)

    def test_missing_optional_fields(self):
        from aplicacion.rutas.quices_mongo import quiz_helper

        doc = {"_id": ObjectId()}
        result = quiz_helper(doc)
        assert result["metadatos"] == {}
        assert result["preguntas"] == []

    def test_preserves_metadatos_content(self):
        from aplicacion.rutas.quices_mongo import quiz_helper

        meta = {"titulo": "Mi Quiz", "tema": "Algebra", "autor_id": 5}
        doc = {"_id": ObjectId(), "metadatos": meta, "preguntas": []}
        result = quiz_helper(doc)
        assert result["metadatos"]["titulo"] == "Mi Quiz"
        assert result["metadatos"]["autor_id"] == 5
