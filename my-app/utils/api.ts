import Constants from 'expo-constants';
import * as SecureStore from 'expo-secure-store';
import { LoginResponse, RegisterData } from '@/types/api';

// Leer la URL del backend desde app.json (expo.extra) o usar valor por defecto.
const API_BASE_URL =
  (Constants.expoConfig?.extra as { API_BASE_URL?: string })?.API_BASE_URL ||
  (Constants.manifest?.extra as { API_BASE_URL?: string })?.API_BASE_URL ||
  'http://192.168.0.110:8000';

export const API_URL = API_BASE_URL;

async function obtenerToken(): Promise<string | null> {
    try {
        return await SecureStore.getItemAsync('auth_token');
    } catch {
        return null;
    }
}

async function headersConAuth(extra: Record<string, string> = {}): Promise<Record<string, string>> {
    const headers: Record<string, string> = { ...extra };
    const token = await obtenerToken();
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
}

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

// --- FUNCIONES DE AUTENTICACION ---

export const login = async (email: string, password: string): Promise<LoginResponse> => {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password }),
        });
        const data = await handleResponse(response);
        // Guardar token en SecureStore
        if (data.token_acceso) {
            await SecureStore.setItemAsync('auth_token', data.token_acceso);
        }
        return data;
    } catch (error: any) {
        if (error.message === 'Network request failed') {
            throw new Error('No se pudo conectar con el servidor. Revisa tu IP y Firewall.');
        }
        throw error;
    }
};

export const register = async (data: RegisterData): Promise<LoginResponse> => {
    try {
        const response = await fetch(`${API_BASE_URL}/auth/registro`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        const result = await handleResponse(response);
        // Guardar token en SecureStore
        if (result.token_acceso) {
            await SecureStore.setItemAsync('auth_token', result.token_acceso);
        }
        return result;
    } catch (error: any) {
        throw error;
    }
};

export const logout = async (): Promise<void> => {
    await SecureStore.deleteItemAsync('auth_token');
    await SecureStore.deleteItemAsync('user');
};

// --- FUNCIONES DE QUICES (MongoDB) ---

export async function guardarQuiz(quizData: any) {
    try {
        const headers = await headersConAuth({ 'Content-Type': 'application/json' });
        const response = await fetch(`${API_BASE_URL}/quices/`, {
            method: 'POST',
            headers,
            body: JSON.stringify(quizData),
        });
        return await handleResponse(response);
    } catch (error: any) {
        throw error;
    }
}

export async function listarQuices(autorId: number) {
    try {
        const headers = await headersConAuth();
        const response = await fetch(`${API_BASE_URL}/quices/?autor_id=${autorId}`, { headers });
        return await handleResponse(response);
    } catch (error: any) {
        throw error;
    }
}

export async function obtenerQuiz(quizId: string) {
    try {
        const headers = await headersConAuth();
        const response = await fetch(`${API_BASE_URL}/quices/${quizId}`, { headers });
        return await handleResponse(response);
    } catch (error: any) {
        throw error;
    }
}

export async function eliminarQuiz(quizId: string) {
    try {
        const headers = await headersConAuth();
        const response = await fetch(`${API_BASE_URL}/quices/${quizId}`, {
            method: 'DELETE',
            headers,
        });
        return await handleResponse(response);
    } catch (error: any) {
        throw error;
    }
}