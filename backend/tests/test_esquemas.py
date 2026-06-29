"""Unit tests for Pydantic schemas (esquemas.py & esquemas_quiz.py)."""
import pytest
from datetime import datetime
from pydantic import ValidationError

from aplicacion.esquemas import (
    DatosLogin,
    DatosRegistro,
    UsuarioRespuesta,
    RespuestaLogin,
    MateriaBase,
    MateriaCrear,
    MateriaRespuesta,
    InscripcionSolicitud,
    SesionBase,
    SesionCrear,
    SesionRespuesta,
    ResultadoEnvio,
    ResultadoRespuesta,
)
from aplicacion.esquemas_quiz import (
    Respuesta,
    Pregunta,
    MetadatosQuiz,
    QuizCrear,
    QuizRespuesta,
)


# ---------------------------------------------------------------
# esquemas.py – security schemas
# ---------------------------------------------------------------
class TestDatosLogin:
    def test_valid_login(self):
        d = DatosLogin(email="test@example.com", password="secret123")
        assert d.email == "test@example.com"
        assert d.password == "secret123"

    def test_invalid_email_rejected(self):
        with pytest.raises(ValidationError):
            DatosLogin(email="not-an-email", password="secret")

    def test_empty_password_accepted(self):
        d = DatosLogin(email="a@b.com", password="")
        assert d.password == ""


class TestDatosRegistro:
    def test_valid_registration(self):
        d = DatosRegistro(
            nombre="Juan",
            apellido="Perez",
            email="juan@uni.edu",
            password="pw123",
            tipo="estudiante",
        )
        assert d.nombre == "Juan"
        assert d.tipo == "estudiante"
        assert d.imagen is None

    def test_with_image(self):
        d = DatosRegistro(
            nombre="Ana",
            apellido="Garcia",
            email="ana@uni.edu",
            password="pw",
            tipo="profesor",
            imagen="data:image/png;base64,abc",
        )
        assert d.imagen == "data:image/png;base64,abc"

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            DatosRegistro(
                nombre="X",
                apellido="Y",
                email="x@y.com",
                password="pw",
                # missing 'tipo'
            )


class TestUsuarioRespuesta:
    def test_build_from_dict(self):
        u = UsuarioRespuesta(
            usu_id=1,
            usu_nombre="Luis",
            usu_apellido="Ramos",
            usu_email="luis@mail.com",
            usu_puntos_app=100,
            usu_fk_rol=2,
            usu_activo=True,
            rol_nombre="alumno",
        )
        assert u.usu_id == 1
        assert u.usu_imagen is None

    def test_optional_image(self):
        u = UsuarioRespuesta(
            usu_id=2,
            usu_nombre="A",
            usu_apellido="B",
            usu_email="a@b.com",
            usu_puntos_app=0,
            usu_fk_rol=1,
            usu_activo=False,
            rol_nombre="profesor",
            usu_imagen="http://img.png",
        )
        assert u.usu_imagen == "http://img.png"
        assert u.usu_activo is False


class TestRespuestaLogin:
    def test_defaults(self):
        usuario = UsuarioRespuesta(
            usu_id=1,
            usu_nombre="A",
            usu_apellido="B",
            usu_email="a@b.com",
            usu_puntos_app=0,
            usu_fk_rol=1,
            usu_activo=True,
            rol_nombre="alumno",
        )
        r = RespuestaLogin(token_acceso="tok123", usuario=usuario)
        assert r.tipo_token == "bearer"
        assert r.token_acceso == "tok123"


# ---------------------------------------------------------------
# esquemas.py – academic schemas
# ---------------------------------------------------------------
class TestMateriaSchemas:
    def test_materia_base(self):
        m = MateriaBase(mat_nombre="Matematicas", mat_codigo="MAT101")
        assert m.mat_nombre == "Matematicas"

    def test_materia_crear_inherits_base(self):
        m = MateriaCrear(mat_nombre="Fisica", mat_codigo="FIS101")
        assert isinstance(m, MateriaBase)

    def test_materia_respuesta(self):
        m = MateriaRespuesta(
            mat_nombre="Quimica",
            mat_codigo="QUI201",
            mat_id=5,
            mat_fk_profesor=3,
            mat_activo=True,
        )
        assert m.mat_id == 5

    def test_inscripcion_solicitud(self):
        i = InscripcionSolicitud(mat_codigo="MAT101")
        assert i.mat_codigo == "MAT101"


# ---------------------------------------------------------------
# esquemas.py – session schemas
# ---------------------------------------------------------------
class TestSesionSchemas:
    def test_sesion_base(self):
        now = datetime.utcnow()
        s = SesionBase(
            ses_nombre_grupo="Grupo A",
            ses_id_mongo_quiz="abc123",
            ses_puntuacion_tipo="Igual",
            ses_fecha_inicio=now,
            ses_fecha_fin=now,
        )
        assert s.ses_puntuacion_tipo == "Igual"

    def test_sesion_crear(self):
        now = datetime.utcnow()
        s = SesionCrear(
            ses_nombre_grupo="Grupo B",
            ses_id_mongo_quiz="xyz",
            ses_puntuacion_tipo="Dificultad",
            ses_fecha_inicio=now,
            ses_fecha_fin=now,
            ses_fk_materia=7,
        )
        assert s.ses_fk_materia == 7

    def test_sesion_respuesta(self):
        now = datetime.utcnow()
        s = SesionRespuesta(
            ses_nombre_grupo="G1",
            ses_id_mongo_quiz="m1",
            ses_puntuacion_tipo="Igual",
            ses_fecha_inicio=now,
            ses_fecha_fin=now,
            ses_id=10,
            ses_codigo_acceso="ABC123",
            ses_manual_activado=True,
            ses_estatus="Espera",
            ses_activo=True,
        )
        assert s.ses_codigo_acceso == "ABC123"


# ---------------------------------------------------------------
# esquemas.py – result schemas
# ---------------------------------------------------------------
class TestResultadoSchemas:
    def test_resultado_envio(self):
        now = datetime.utcnow()
        r = ResultadoEnvio(
            ses_codigo_acceso="XYZ",
            nota_final=18.5,
            puntos_ganados=10,
            tiempo_total_ms=60000,
            informe_fallas={"tema1": 2, "tema2": 1},
            hora_inicio_local=now,
            finalizado_en_local=now,
        )
        assert r.es_offline is False
        assert r.nota_final == 18.5

    def test_resultado_envio_offline(self):
        now = datetime.utcnow()
        r = ResultadoEnvio(
            ses_codigo_acceso="XYZ",
            nota_final=20.0,
            puntos_ganados=15,
            tiempo_total_ms=30000,
            informe_fallas={},
            hora_inicio_local=now,
            finalizado_en_local=now,
            es_offline=True,
        )
        assert r.es_offline is True

    def test_resultado_respuesta(self):
        now = datetime.utcnow()
        r = ResultadoRespuesta(
            res_id=1,
            res_fk_usuario=2,
            res_fk_sesion=3,
            res_nota_final=19.0,
            res_puntos_ganados_app=5,
            res_tiempo_total_ms=45000,
            res_informe_fallas={"q1": 0},
            res_hora_inicio_real=now,
            res_hora_final_real=now,
            res_fecha_sincronizacion=now,
            res_finalizado_offline=False,
        )
        assert r.res_id == 1

    def test_resultado_respuesta_optional_fields(self):
        now = datetime.utcnow()
        r = ResultadoRespuesta(
            res_id=2,
            res_fk_usuario=1,
            res_fk_sesion=1,
            res_nota_final=15.0,
            res_puntos_ganados_app=3,
            res_tiempo_total_ms=None,
            res_informe_fallas=None,
            res_hora_inicio_real=now,
            res_hora_final_real=None,
            res_fecha_sincronizacion=now,
            res_finalizado_offline=True,
        )
        assert r.res_tiempo_total_ms is None
        assert r.res_hora_final_real is None


# ---------------------------------------------------------------
# esquemas_quiz.py – MongoDB quiz schemas
# ---------------------------------------------------------------
class TestRespuestaSchema:
    def test_default_not_correct(self):
        r = Respuesta(texto="Opcion A")
        assert r.es_correcta is False

    def test_correct_answer(self):
        r = Respuesta(texto="Opcion B", es_correcta=True)
        assert r.es_correcta is True


class TestPreguntaSchema:
    def test_valid_question(self):
        p = Pregunta(
            nro_orden=1,
            tipo="seleccion_multiple",
            enunciado="Cual es 2+2?",
            opciones=[
                Respuesta(texto="3"),
                Respuesta(texto="4", es_correcta=True),
            ],
        )
        assert p.nro_orden == 1
        assert p.puntos_si_es_dificultad == 10.0
        assert p.tiempo_limite_segundos == 20
        assert p.categoria is None
        assert p.multimedia is None

    def test_with_optional_fields(self):
        p = Pregunta(
            nro_orden=2,
            tipo="quiz",
            categoria="Algebra",
            enunciado="Pregunta",
            multimedia={"url": "http://img.png", "tipo": "imagen"},
            puntos_si_es_dificultad=20.0,
            tiempo_limite_segundos=30,
            opciones=[Respuesta(texto="A")],
        )
        assert p.categoria == "Algebra"
        assert p.multimedia["tipo"] == "imagen"


class TestMetadatosQuiz:
    def test_defaults(self):
        m = MetadatosQuiz(titulo="Quiz 1", autor_id=5)
        assert m.tema is None
        assert m.recompensa_puntos_app == 0
        assert m.imagen_portada is None
        assert isinstance(m.fecha_creacion, datetime)

    def test_all_fields(self):
        m = MetadatosQuiz(
            titulo="Quiz Completo",
            tema="Calculo",
            recompensa_puntos_app=50,
            imagen_portada="http://cover.jpg",
            autor_id=3,
        )
        assert m.recompensa_puntos_app == 50


class TestQuizCrear:
    def test_quiz_creation(self):
        q = QuizCrear(
            metadatos=MetadatosQuiz(titulo="Mi Quiz", autor_id=1),
            preguntas=[
                Pregunta(
                    nro_orden=1,
                    tipo="quiz",
                    enunciado="P1",
                    opciones=[Respuesta(texto="A", es_correcta=True)],
                )
            ],
        )
        assert len(q.preguntas) == 1

    def test_empty_questions(self):
        q = QuizCrear(
            metadatos=MetadatosQuiz(titulo="Vacio", autor_id=1),
            preguntas=[],
        )
        assert len(q.preguntas) == 0


class TestQuizRespuesta:
    def test_with_alias(self):
        q = QuizRespuesta(
            _id="abc123",
            metadatos=MetadatosQuiz(titulo="R", autor_id=1),
            preguntas=[],
        )
        assert q.id == "abc123"
