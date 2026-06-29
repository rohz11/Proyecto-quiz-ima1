"""Shared fixtures and module-level patches for backend tests.

conexion_bd.py has module-level side effects (creates DB engine, mongo client).
We must inject a fake module into sys.modules BEFORE any test file imports
aplicacion.rutas.* or aplicacion.conexion_bd.
"""
import sys
import os
import types
from unittest.mock import MagicMock, AsyncMock

# Add aplicacion package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "aplicacion"))

# Build a fake conexion_bd module
_fake = types.ModuleType("aplicacion.conexion_bd")
_fake.engine = MagicMock()
_fake.SessionLocal = MagicMock()
_fake.mongo_client = AsyncMock()
_fake.db_mongo = MagicMock()
_fake.coleccion_quices = AsyncMock()
_fake.Base = MagicMock()


def _get_db_fake():
    yield MagicMock()


_fake.get_db = _get_db_fake

# Insert into sys.modules so later imports see the fake
sys.modules.setdefault("aplicacion.conexion_bd", _fake)
sys.modules.setdefault("conexion_bd", _fake)
