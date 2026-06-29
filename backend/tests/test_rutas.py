"""Unit tests for backend route handlers.

Uses FastAPI TestClient with dependency overrides to mock database access.
Tests servidor.py endpoints (login, registro, usuarios, quices_mongo).
"""
import sys
import types
import pytest
import asyncio
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock, patch
from bson import ObjectId

# We need to mock DB connections BEFORE importing the app, because
# conexion_bd.py runs side-effects (engine creation, mongo client) at import time.
# We create a fake module and insert it into sys.modules so that when
# servidor.py does ``from aplicacion.conexion_bd import ...`` it gets the mock.

_fake_conexion = types.ModuleType("aplicacion.conexion_bd")
_fake_conexion.engine = MagicMock()
_fake_conexion.SessionLocal = MagicMock()
_fake_conexion.mongo_client = AsyncMock()
_fake_conexion.db_mongo = MagicMock()
_fake_conexion.coleccion_quices = AsyncMock()
_fake_conexion.Base = MagicMock()


def _get_db_fake():
    yield MagicMock()


_fake_conexion.get_db = _get_db_fake

sys.modules.setdefault("aplicacion.conexion_bd", _fake_conexion)
# Also alias the short form used by some route files
sys.modules.setdefault("conexion_bd", _fake_conexion)

# Now safe to import
from aplicacion.servidor import app
from aplicacion.conexion_bd import get_db
from fastapi.testclient import TestClient

import aplicacion.conexion_bd as conexion_bd_module


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def _make_mock_usuario(
    usu_id=1,
    usu_nombre="Juan",
    usu_apellido="Perez",
    usu_email="juan@test.com",
    usu_password_hash="$2b$12$hashed",
    usu_fk_rol=2,
    usu_puntos_app=0,
    usu_activo=True,
    usu_imagen=None,
):
    """Build a mock SQLAlchemy Usuario row."""
    u = MagicMock()
    u.usu_id = usu_id
    u.usu_nombre = usu_nombre
    u.usu_apellido = usu_apellido
    u.usu_email = usu_email
    u.usu_password_hash = usu_password_hash
    u.usu_fk_rol = usu_fk_rol
    u.usu_puntos_app = usu_puntos_app
    u.usu_activo = usu_activo
    u.usu_imagen = usu_imagen
    return u


def _make_mock_rol(rol_id=2, rol_nombre="alumno"):
    r = MagicMock()
    r.rol_id = rol_id
    r.rol_nombre = rol_nombre
    return r


def _override_db(mock_session):
    """Create a FastAPI dependency override for get_db."""
    def _get_db_override():
        yield mock_session
    return _get_db_override


# ---------------------------------------------------------------
# /auth/login tests
# ---------------------------------------------------------------
class TestLoginRoute:
    def test_login_success(self):
        import bcrypt

        plain_pw = "secreto123"
        hashed = bcrypt.hashpw(plain_pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        mock_user = _make_mock_usuario(usu_password_hash=hashed)
        mock_rol = _make_mock_rol()

        db = MagicMock()
        # First execute call -> user query
        user_result = MagicMock()
        user_result.scalar_one_or_none.return_value = mock_user
        # Second execute call -> rol query
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = mock_rol
        db.execute.side_effect = [user_result, rol_result]

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/login",
            json={"email": "juan@test.com", "password": plain_pw},
        )
        assert response.status_code == 200
        data = response.json()
        assert "token_acceso" in data
        assert data["usuario"]["usu_email"] == "juan@test.com"
        assert data["usuario"]["rol_nombre"] == "alumno"

        app.dependency_overrides.clear()

    def test_login_user_not_found(self):
        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/login",
            json={"email": "no@existe.com", "password": "pw"},
        )
        assert response.status_code == 400
        assert "Credenciales incorrectas" in response.json()["detail"]

        app.dependency_overrides.clear()

    def test_login_wrong_password(self):
        import bcrypt

        hashed = bcrypt.hashpw(b"correcta", bcrypt.gensalt()).decode("utf-8")
        mock_user = _make_mock_usuario(usu_password_hash=hashed)

        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = mock_user
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/login",
            json={"email": "juan@test.com", "password": "incorrecta"},
        )
        assert response.status_code == 400

        app.dependency_overrides.clear()

    def test_login_invalid_email_format(self):
        app.dependency_overrides.clear()
        client = TestClient(app)

        response = client.post(
            "/auth/login",
            json={"email": "not-email", "password": "pw"},
        )
        assert response.status_code == 422


# ---------------------------------------------------------------
# /auth/registro tests
# ---------------------------------------------------------------
class TestRegistroRoute:
    def test_registro_success(self):
        mock_rol = _make_mock_rol(rol_id=2, rol_nombre="alumno")

        db = MagicMock()
        # First execute: check existing user -> None
        existing_result = MagicMock()
        existing_result.scalar_one_or_none.return_value = None
        # Second execute: get rol
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = mock_rol
        # Third execute: get rol name for response
        rol_result2 = MagicMock()
        rol_result2.scalar_one_or_none.return_value = mock_rol

        db.execute.side_effect = [existing_result, rol_result, rol_result2]

        # Mock the new user after commit/refresh
        def mock_refresh(obj):
            obj.usu_id = 99
            obj.usu_puntos_app = 0

        db.refresh.side_effect = mock_refresh

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/registro",
            json={
                "nombre": "Carlos",
                "apellido": "Lopez",
                "email": "carlos@uni.edu",
                "password": "seguro123",
                "tipo": "estudiante",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "token_acceso" in data
        assert data["usuario"]["usu_nombre"] == "Carlos"

        app.dependency_overrides.clear()

    def test_registro_email_already_exists(self):
        mock_existing = _make_mock_usuario()

        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = mock_existing
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/registro",
            json={
                "nombre": "A",
                "apellido": "B",
                "email": "juan@test.com",
                "password": "pw",
                "tipo": "estudiante",
            },
        )
        assert response.status_code == 400
        assert "ya está registrado" in response.json()["detail"]

        app.dependency_overrides.clear()

    def test_registro_invalid_rol(self):
        db = MagicMock()
        # existing user -> None
        existing_result = MagicMock()
        existing_result.scalar_one_or_none.return_value = None
        # rol -> None
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = None
        db.execute.side_effect = [existing_result, rol_result]

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.post(
            "/auth/registro",
            json={
                "nombre": "X",
                "apellido": "Y",
                "email": "x@y.com",
                "password": "pw",
                "tipo": "inexistente",
            },
        )
        assert response.status_code == 400
        assert "no existe" in response.json()["detail"]

        app.dependency_overrides.clear()


# ---------------------------------------------------------------
# /usuarios tests
# ---------------------------------------------------------------
class TestUsuariosRoutes:
    def test_listar_usuarios(self):
        mock_user = _make_mock_usuario()
        mock_rol = _make_mock_rol()

        db = MagicMock()
        # First execute: select all users
        users_result = MagicMock()
        users_result.scalars.return_value.all.return_value = [mock_user]
        # Second execute: get rol for each user
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = mock_rol
        db.execute.side_effect = [users_result, rol_result]

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.get("/usuarios/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["usu_nombre"] == "Juan"

        app.dependency_overrides.clear()

    def test_obtener_usuario_found(self):
        mock_user = _make_mock_usuario(usu_id=5)
        mock_rol = _make_mock_rol()

        db = MagicMock()
        user_result = MagicMock()
        user_result.scalar_one_or_none.return_value = mock_user
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = mock_rol
        db.execute.side_effect = [user_result, rol_result]

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.get("/usuarios/5")
        assert response.status_code == 200
        assert response.json()["usu_id"] == 5

        app.dependency_overrides.clear()

    def test_obtener_usuario_not_found(self):
        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.get("/usuarios/999")
        assert response.status_code == 404

        app.dependency_overrides.clear()

    def test_actualizar_usuario(self):
        mock_user = _make_mock_usuario()
        mock_rol = _make_mock_rol()

        db = MagicMock()
        user_result = MagicMock()
        user_result.scalar_one_or_none.return_value = mock_user
        rol_result = MagicMock()
        rol_result.scalar_one_or_none.return_value = mock_rol
        db.execute.side_effect = [user_result, rol_result]

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.put(
            "/usuarios/1",
            json={"usu_nombre": "Pedro"},
        )
        assert response.status_code == 200
        assert mock_user.usu_nombre == "Pedro"

        app.dependency_overrides.clear()

    def test_actualizar_usuario_not_found(self):
        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.put("/usuarios/999", json={"usu_nombre": "X"})
        assert response.status_code == 404

        app.dependency_overrides.clear()

    def test_eliminar_usuario(self):
        mock_user = _make_mock_usuario()

        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = mock_user
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.delete("/usuarios/1")
        assert response.status_code == 200
        assert "eliminado" in response.json()["mensaje"]
        db.delete.assert_called_once_with(mock_user)

        app.dependency_overrides.clear()

    def test_eliminar_usuario_not_found(self):
        db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        db.execute.return_value = result

        app.dependency_overrides[get_db] = _override_db(db)
        client = TestClient(app)

        response = client.delete("/usuarios/999")
        assert response.status_code == 404

        app.dependency_overrides.clear()


# ---------------------------------------------------------------
# /quices (MongoDB) tests
# ---------------------------------------------------------------
class TestQuicesMongoRoutes:
    def test_crear_quiz(self):
        mock_result = AsyncMock()
        mock_result.inserted_id = ObjectId()
        conexion_bd_module.coleccion_quices.insert_one = AsyncMock(return_value=mock_result)

        client = TestClient(app)
        response = client.post(
            "/quices/",
            json={
                "metadatos": {"titulo": "Quiz Test", "autor_id": 1},
                "preguntas": [
                    {
                        "nro_orden": 1,
                        "tipo": "quiz",
                        "enunciado": "Pregunta 1",
                        "opciones": [{"texto": "A", "es_correcta": True}],
                    }
                ],
            },
        )
        assert response.status_code == 201
        assert response.json()["status"] == "success"

    def test_listar_quices(self):
        oid = ObjectId()
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {
                "_id": oid,
                "metadatos": {"titulo": "Quiz 1", "tema": "Math", "autor_id": 1},
                "preguntas": [{"enunciado": "P1"}],
            }
        ])
        conexion_bd_module.coleccion_quices.find = MagicMock(return_value=mock_cursor)

        client = TestClient(app)
        response = client.get("/quices/?autor_id=1")
        assert response.status_code == 200
        data = response.json()
        assert len(data["quices"]) == 1
        assert data["quices"][0]["titulo"] == "Quiz 1"

    def test_obtener_quiz_found(self):
        oid = ObjectId()
        doc = {
            "_id": oid,
            "metadatos": {"titulo": "Found"},
            "preguntas": [],
        }
        conexion_bd_module.coleccion_quices.find_one = AsyncMock(return_value=doc)

        client = TestClient(app)
        response = client.get(f"/quices/{str(oid)}")
        assert response.status_code == 200
        assert response.json()["_id"] == str(oid)

    def test_obtener_quiz_not_found(self):
        conexion_bd_module.coleccion_quices.find_one = AsyncMock(return_value=None)

        client = TestClient(app)
        response = client.get(f"/quices/{str(ObjectId())}")
        assert response.status_code == 404

    def test_obtener_quiz_invalid_id(self):
        client = TestClient(app)
        response = client.get("/quices/invalid-id")
        assert response.status_code == 400

    def test_actualizar_quiz_found(self):
        mock_result = AsyncMock()
        mock_result.matched_count = 1
        conexion_bd_module.coleccion_quices.update_one = AsyncMock(return_value=mock_result)

        oid = ObjectId()
        client = TestClient(app)
        response = client.put(
            f"/quices/{str(oid)}",
            json={
                "metadatos": {"titulo": "Updated", "autor_id": 1},
                "preguntas": [],
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "success"

    def test_actualizar_quiz_not_found(self):
        mock_result = AsyncMock()
        mock_result.matched_count = 0
        conexion_bd_module.coleccion_quices.update_one = AsyncMock(return_value=mock_result)

        client = TestClient(app)
        response = client.put(
            f"/quices/{str(ObjectId())}",
            json={
                "metadatos": {"titulo": "X", "autor_id": 1},
                "preguntas": [],
            },
        )
        assert response.status_code == 404

    def test_eliminar_quiz_found(self):
        mock_result = AsyncMock()
        mock_result.deleted_count = 1
        conexion_bd_module.coleccion_quices.delete_one = AsyncMock(return_value=mock_result)

        client = TestClient(app)
        response = client.delete(f"/quices/{str(ObjectId())}")
        assert response.status_code == 200
        assert response.json()["status"] == "success"

    def test_eliminar_quiz_not_found(self):
        mock_result = AsyncMock()
        mock_result.deleted_count = 0
        conexion_bd_module.coleccion_quices.delete_one = AsyncMock(return_value=mock_result)

        client = TestClient(app)
        response = client.delete(f"/quices/{str(ObjectId())}")
        assert response.status_code == 404

    def test_eliminar_quiz_invalid_id(self):
        client = TestClient(app)
        response = client.delete("/quices/bad-id")
        assert response.status_code == 400


# ---------------------------------------------------------------
# Root & health endpoints
# ---------------------------------------------------------------
class TestRootEndpoints:
    def test_root(self):
        client = TestClient(app)
        response = client.get("/")
        assert response.status_code == 200
        assert "mensaje" in response.json()

    def test_health_mongo_connected(self):
        conexion_bd_module.mongo_client = AsyncMock()
        conexion_bd_module.mongo_client.admin.command = AsyncMock(return_value={"ok": 1})

        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_health_mongo_not_initialized(self):
        conexion_bd_module.mongo_client = None

        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"

        # Restore
        conexion_bd_module.mongo_client = AsyncMock()
