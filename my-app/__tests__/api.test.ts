/**
 * Unit tests for my-app/utils/api.ts — handleResponse (internal), and
 * exported API functions (login, register, guardarQuiz, etc.) via fetch mocking.
 */

// Mock expo-constants before importing the module under test
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    expoConfig: { extra: { API_BASE_URL: 'http://test-api:8000' } },
  },
}));

// Suppress console.error / console.log from the module under test
beforeAll(() => {
  jest.spyOn(console, 'error').mockImplementation(() => {});
  jest.spyOn(console, 'log').mockImplementation(() => {});
});

import { login, register, guardarQuiz, listarQuices, obtenerQuiz, eliminarQuiz, API_URL } from '@/utils/api';

// ---------------------------------------------------------------
// Global fetch mock
// ---------------------------------------------------------------
const _originalFetch = global.fetch;

afterEach(() => {
  global.fetch = _originalFetch;
});

function mockFetch(status: number, body: unknown, contentType = 'application/json') {
  global.fetch = jest.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) => (name === 'content-type' ? contentType : null),
    },
    json: () => Promise.resolve(body),
    text: () => Promise.resolve(typeof body === 'string' ? body : JSON.stringify(body)),
  });
}

// ---------------------------------------------------------------
// API_URL
// ---------------------------------------------------------------
describe('API_URL', () => {
  it('reads from expo constants', () => {
    expect(API_URL).toBe('http://test-api:8000');
  });
});

// ---------------------------------------------------------------
// login
// ---------------------------------------------------------------
describe('login', () => {
  it('returns parsed response on success', async () => {
    const loginResp = {
      token_acceso: 'tok123',
      usuario: {
        usu_id: 1,
        usu_nombre: 'Juan',
        usu_apellido: 'Perez',
        usu_email: 'juan@test.com',
        usu_puntos_app: 0,
        usu_fk_rol: 2,
        usu_activo: true,
        rol_nombre: 'alumno',
        usu_imagen: null,
      },
    };
    mockFetch(200, loginResp);
    const result = await login('juan@test.com', 'password');
    expect(result.token_acceso).toBe('tok123');
    expect(result.usuario.usu_nombre).toBe('Juan');
  });

  it('throws on 400 with JSON error detail', async () => {
    mockFetch(400, { detail: 'Credenciales incorrectas' });
    await expect(login('bad@x.com', 'wrong')).rejects.toThrow('Credenciales incorrectas');
  });

  it('throws user-friendly message on network failure', async () => {
    global.fetch = jest.fn().mockRejectedValue(new Error('Network request failed'));
    await expect(login('a@b.com', 'pw')).rejects.toThrow('No se pudo conectar');
  });

  it('re-throws non-network errors', async () => {
    global.fetch = jest.fn().mockRejectedValue(new Error('timeout'));
    await expect(login('a@b.com', 'pw')).rejects.toThrow('timeout');
  });
});

// ---------------------------------------------------------------
// register
// ---------------------------------------------------------------
describe('register', () => {
  it('returns parsed response on success', async () => {
    const resp = {
      token_acceso: 'tok',
      usuario: {
        usu_id: 2,
        usu_nombre: 'Ana',
        usu_apellido: 'L',
        usu_email: 'ana@test.com',
        usu_puntos_app: 0,
        usu_fk_rol: 1,
        usu_activo: true,
        rol_nombre: 'profesor',
        usu_imagen: null,
      },
    };
    mockFetch(200, resp);
    const result = await register({
      nombre: 'Ana',
      apellido: 'L',
      email: 'ana@test.com',
      password: 'pw',
      tipo: 'profesor',
    });
    expect(result.usuario.usu_email).toBe('ana@test.com');
  });

  it('throws on duplicate email (500 with UniqueViolation)', async () => {
    mockFetch(500, 'UniqueViolation: duplicate key', 'text/plain');
    await expect(
      register({
        nombre: 'X',
        apellido: 'Y',
        email: 'dup@test.com',
        password: 'pw',
        tipo: 'estudiante',
      })
    ).rejects.toThrow('ya existe');
  });
});

// ---------------------------------------------------------------
// guardarQuiz
// ---------------------------------------------------------------
describe('guardarQuiz', () => {
  it('returns success payload', async () => {
    mockFetch(201, { status: 'success', quiz_id: 'abc' });
    const result = await guardarQuiz({ metadatos: { titulo: 'Q' }, preguntas: [] });
    expect(result.status).toBe('success');
  });

  it('throws on server error', async () => {
    mockFetch(500, { detail: 'DB error' });
    await expect(guardarQuiz({})).rejects.toThrow('DB error');
  });
});

// ---------------------------------------------------------------
// listarQuices
// ---------------------------------------------------------------
describe('listarQuices', () => {
  it('returns list of quizzes', async () => {
    mockFetch(200, { quices: [{ _id: '1', titulo: 'Q1' }] });
    const result = await listarQuices(5);
    expect(result.quices).toHaveLength(1);
    expect((global.fetch as jest.Mock).mock.calls[0][0]).toContain('autor_id=5');
  });
});

// ---------------------------------------------------------------
// obtenerQuiz
// ---------------------------------------------------------------
describe('obtenerQuiz', () => {
  it('returns quiz by id', async () => {
    mockFetch(200, { _id: 'abc', metadatos: {}, preguntas: [] });
    const result = await obtenerQuiz('abc');
    expect(result._id).toBe('abc');
  });

  it('throws on 404', async () => {
    mockFetch(404, { detail: 'Quiz no encontrado' });
    await expect(obtenerQuiz('nope')).rejects.toThrow('Quiz no encontrado');
  });
});

// ---------------------------------------------------------------
// eliminarQuiz
// ---------------------------------------------------------------
describe('eliminarQuiz', () => {
  it('returns success on delete', async () => {
    mockFetch(200, { status: 'success', mensaje: 'Quiz eliminado' });
    const result = await eliminarQuiz('xyz');
    expect(result.status).toBe('success');
  });

  it('throws on 404', async () => {
    mockFetch(404, { detail: 'Quiz no encontrado' });
    await expect(eliminarQuiz('bad')).rejects.toThrow('Quiz no encontrado');
  });
});
