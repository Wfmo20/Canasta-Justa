// Cliente de la API de Canasta Justa: la misma que usa la web en Cloud Run.
import AsyncStorage from '@react-native-async-storage/async-storage'
import * as Crypto from 'expo-crypto'
import Constants from 'expo-constants'

export const API = Constants.expoConfig?.extra?.apiUrl ?? 'https://canasta-justa-111149739894.us-east1.run.app'

export const NOMBRES_TIENDAS = { jumbo: 'Jumbo', santaisabel: 'Santa Isabel', tottus: 'Tottus', acuenta: 'aCuenta' }

export const clp = (n) => (n == null ? '—' : '$' + Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.'))

export function tamano(cantidad, unidad) {
  if (!cantidad || !unidad) return ''
  const n = (x) => String(Math.round(x * 100) / 100).replace('.', ',')
  if (unidad === 'kg') return cantidad < 1 ? `${n(cantidad * 1000)} g` : `${n(cantidad)} kg`
  if (unidad === 'L') return cantidad < 1 ? `${n(cantidad * 1000)} ml` : `${n(cantidad)} L`
  return `${n(cantidad)} ${unidad}`
}

async function post(ruta, cuerpo, ms = 90000) {
  const control = new AbortController()
  const reloj = setTimeout(() => control.abort(), ms)
  try {
    const r = await fetch(API + ruta, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo), signal: control.signal,
    })
    let datos = null
    try { datos = await r.json() } catch { /* sin cuerpo */ }
    if (!r.ok) {
      if (typeof datos?.detail === 'string') throw new Error(datos.detail)
      throw new Error(r.status === 422 ? 'La lista no se pudo leer: revisa que tenga productos y no pase de 4.000 caracteres.' : `El servidor respondió ${r.status}`)
    }
    return datos
  } catch (e) {
    if (e.name === 'AbortError') throw new Error('El servidor tardó demasiado. Revisa tu conexión e inténtalo de nuevo.')
    if (e instanceof TypeError) throw new Error('No hay conexión con el servidor. Revisa tu internet.')
    throw e
  } finally {
    clearTimeout(reloj)
  }
}

// Lo que escribe la persona queda solo en su teléfono (AsyncStorage)
export async function leerGuardado(clave, inicial) {
  try {
    const v = await AsyncStorage.getItem(clave)
    return v ? { ...inicial, ...JSON.parse(v) } : inicial
  } catch {
    return inicial
  }
}
export const guardar = (clave, valor) => AsyncStorage.setItem(clave, JSON.stringify(valor)).catch(() => {})
export const borrarTodo = () => AsyncStorage.clear()

export async function idSesion() {
  let id = await AsyncStorage.getItem('cj-sesion')
  if (!id) {
    id = Crypto.randomUUID()
    await AsyncStorage.setItem('cj-sesion', id)
  }
  return id
}

export const cotizar = (lista, tiendas, jumboPrime) => post('/api/cotizar', { lista, tiendas, jumbo_prime: jumboPrime })
export const hablar = async (mensaje) => post('/api/agente', { sesion: await idSesion(), mensaje })
export const confirmar = async (si) => post('/api/agente/confirmar', { sesion: await idSesion(), confirmar: si })
export const olvidar = async () => post('/api/agente/olvidar', { sesion: await idSesion(), confirmar: true })
export const leerFoto = (base64) => post('/api/foto-lista', { imagen: `data:image/jpeg;base64,${base64}` })
