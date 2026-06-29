import Constants from 'expo-constants';
import { LoginResponse, RegisterData } from '@/types/api';

// Leer la URL del backend desde app.json (expo.extra) o usar valor por defecto.
const API_BASE_URL =
  (Constants.expoConfig?.extra as { API_BASE_URL?: string })?.API_BASE_URL ||
  (Constants.manifest?.extra as { API_BASE_URL?: string })?.API_BASE_URL ||
  'http://192.168.0.110:8000';

export const API_URL = API_BASE_URL;

console.log('API_BASE_URL', API_BASE_URL);

/**
 * Función auxiliar para manejar respuestas de la API de forma segura
 */
async function handleResponse(response: Response) {
    const contentType = response.headers.get("content-type");
    
    if (!response.ok) {
        // Si la respuesta es JSON, extraemos el detalle del error
        if (contentType && contentType.includes("application/json")) {
            const errorData = await response.json();
            throw new Error(errorData.detail || `Error: ${response.status}`);
        } else {
            // Si es texto plano (Error 500), evitamos el error de JSON parse
            const errorText = await response.text();
            if (errorText.includes("UniqueViolation")) {
                throw new Error('El usuario ya existe en la base de datos.');
            }
            throw new Error(`Error del servidor (${response.status}): ${errorText.substring(0, 50)}`);
        }
    }

    // Si todo está bien, retornamos el JSON
    return response.json();
}

// --- HELPER GENÉRICO PARA PETICIONES ---

interface RequestOptions {
    method?: string;
    body?: unknown;
    errorContext?: string;
}

/**
 * Realiza una petición a la API con manejo de errores centralizado.
 * Evita repetir try/catch + fetch + headers en cada función.
 */
async function apiRequest<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const { method = 'GET', body, errorContext = 'API' } = options;

    const config: RequestInit = { method };

    if (body !== undefined) {
        config.headers = { 'Content-Type': 'application/json' };
        config.body = JSON.stringify(body);
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
        return await handleResponse(response);
    } catch (error: any) {
        console.error(`Error en ${errorContext}:`, error.message || error);
        if (error.message === 'Network request failed') {
            throw new Error('No se pudo conectar con el servidor. Revisa tu IP y Firewall.');
        }
        throw error;
    }
}

// --- FUNCIONES DE AUTENTICACIÓN ---

export const login = async (email: string, password: string): Promise<LoginResponse> => {
    return apiRequest<LoginResponse>('/auth/login', {
        method: 'POST',
        body: { email, password },
        errorContext: 'login',
    });
};

export const register = async (data: RegisterData): Promise<LoginResponse> => {
    return apiRequest<LoginResponse>('/auth/registro', {
        method: 'POST',
        body: data,
        errorContext: 'registro',
    });
};

// --- FUNCIONES DE QUICES (MongoDB) ---

export async function guardarQuiz(quizData: any): Promise<any> {
    return apiRequest<any>('/quices/', {
        method: 'POST',
        body: quizData,
        errorContext: 'guardarQuiz',
    });
}

export async function listarQuices(autorId: number): Promise<{ quices: any[] }> {
    return apiRequest<{ quices: any[] }>(`/quices/?autor_id=${autorId}`, {
        errorContext: 'listarQuices',
    });
}

export async function obtenerQuiz(quizId: string): Promise<any> {
    return apiRequest<any>(`/quices/${quizId}`, {
        errorContext: 'obtenerQuiz',
    });
}

export async function eliminarQuiz(quizId: string): Promise<any> {
    return apiRequest<any>(`/quices/${quizId}`, {
        method: 'DELETE',
        errorContext: 'eliminarQuiz',
    });
}
