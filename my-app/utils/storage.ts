import * as SecureStore from 'expo-secure-store';
import { router } from 'expo-router';
import { Usuario } from '@/types/user';

const USER_KEY = 'user';

/**
 * Carga el usuario actual desde SecureStore.
 * Retorna el usuario parseado o null si no existe.
 */
export async function cargarUsuario(): Promise<Usuario | null> {
  try {
    const userJson = await SecureStore.getItemAsync(USER_KEY);
    if (userJson) {
      return JSON.parse(userJson) as Usuario;
    }
    return null;
  } catch (error) {
    console.error('Error al cargar usuario:', error);
    return null;
  }
}

/**
 * Guarda el usuario en SecureStore.
 */
export async function guardarUsuario(usuario: Usuario): Promise<void> {
  await SecureStore.setItemAsync(USER_KEY, JSON.stringify(usuario));
}

/**
 * Cierra sesión eliminando el usuario de SecureStore y redirige al inicio.
 */
export async function cerrarSesion(): Promise<void> {
  try {
    await SecureStore.deleteItemAsync(USER_KEY);
    router.replace('/(tabs)');
  } catch (error) {
    console.error('Error al cerrar sesión:', error);
  }
}

/**
 * Obtiene el ID del autor (usu_id) del usuario almacenado.
 * Retorna 1 como fallback si no hay usuario.
 */
export async function obtenerAutorId(): Promise<number> {
  const usuario = await cargarUsuario();
  return usuario?.usu_id || 1;
}
