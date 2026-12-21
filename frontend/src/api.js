// Cliente de la API de Canasta Justa.

export const NOMBRES_TIENDAS = {
  jumbo: 'Jumbo',
  santaisabel: 'Santa Isabel',
  tottus: 'Tottus',
  acuenta: 'aCuenta',
}

const pesos = new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 })
export const clp = (n) => (n == null ? '—' : pesos.format(n))

// 0.5 kg -> "500 g"; 1.5 L -> "1,5 L"; 8 un -> "8 un"
export function tamano(cantidad, unidad) {
  if (!cantidad || !unidad) return ''
  const n = (x) => x.toLocaleString('es-CL', { maximumFractionDigits: 2 })
  if (unidad === 'kg') return cantidad < 1 ? `${n(cantidad * 1000)} g` : `${n(cantidad)} kg`
  if (unidad === 'L') return cantidad < 1 ? `${n(cantidad * 1000)} ml` : `${n(cantidad)} L`
  return `${n(cantidad)} ${unidad}`
}

export function fechaCorta(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('es-CL', { day: 'numeric', month: 'long', year: 'numeric' })
}

/**
 * Cotiza en streaming: el servidor manda un objeto JSON por línea (NDJSON).
 * Llama a onEvento({tipo: 'inicio' | 'linea' | 'resumen' | 'fin', ...}) a medida que llegan.
 */
export async function cotizarEnStreaming({ lista, tiendas, jumboPrime }, onEvento, signal) {
  const respuesta = await fetch('/api/cotizar/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lista, tiendas, jumbo_prime: jumboPrime }),
    signal,
  })
  if (!respuesta.ok) {
    let detalle = `El servidor respondió ${respuesta.status}`
    try {
      const cuerpo = await respuesta.json()
      if (typeof cuerpo.detail === 'string') detalle = cuerpo.detail
      else if (respuesta.status === 422) detalle = 'La lista no se pudo leer: revisa que tenga productos y no pase de 4.000 caracteres.'
    } catch { /* respuesta sin JSON */ }
    throw new Error(detalle)
  }
  const lector = respuesta.body.getReader()
  const decodificador = new TextDecoder()
  let pendiente = ''
  for (;;) {
    const { value, done } = await lector.read()
    if (done) break
    pendiente += decodificador.decode(value, { stream: true })
    const partes = pendiente.split('\n')
    pendiente = partes.pop()
    for (const parte of partes) if (parte.trim()) onEvento(JSON.parse(parte))
  }
  if (pendiente.trim()) onEvento(JSON.parse(pendiente))
}

export function exportarCsv(lineas, tiendas) {
  const encabezado = ['producto', 'cantidad', ...tiendas.flatMap((t) => [`${NOMBRES_TIENDAS[t]} producto`, `${NOMBRES_TIENDAS[t]} precio`])]
  const celda = (v) => `"${String(v ?? '').replaceAll('"', '""')}"`
  const filas = lineas.map((l) => [
    l.producto, l.cantidad,
    ...tiendas.flatMap((t) => [l.tiendas[t]?.nombre ?? 'no encontrado', l.tiendas[t]?.precio ?? '']),
  ])
  const csv = [encabezado, ...filas].map((f) => f.map(celda).join(';')).join('\n')
  const url = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: 'canasta-justa.csv' })
  a.click()
  URL.revokeObjectURL(url)
}

// Id de sesión del asistente: aleatorio, solo en este navegador (no identifica a la persona)
export function idSesion() {
  let id = localStorage.getItem('cj-sesion')
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem('cj-sesion', id)
  }
  return id
}

async function postJson(ruta, cuerpo) {
  const r = await fetch(ruta, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })
  let datos = null
  try {
    datos = await r.json()
  } catch {
    /* sin cuerpo */
  }
  if (!r.ok) throw new Error(typeof datos?.detail === 'string' ? datos.detail : `El servidor respondió ${r.status}`)
  return datos
}

export const hablarConAsistente = (mensaje) => postJson('/api/agente', { sesion: idSesion(), mensaje })
export const confirmarGuardado = (confirmar) => postJson('/api/agente/confirmar', { sesion: idSesion(), confirmar })
export const olvidarSesion = () => postJson('/api/agente/olvidar', { sesion: idSesion(), confirmar: true })

// Achica la foto en el teléfono (máximo 1280 px, JPEG) para que suba rápido y cueste menos
export async function fotoComoDataUrl(archivo, maximo = 1280) {
  const imagen = await createImageBitmap(archivo)
  const escala = Math.min(1, maximo / Math.max(imagen.width, imagen.height))
  const lienzo = document.createElement('canvas')
  lienzo.width = Math.round(imagen.width * escala)
  lienzo.height = Math.round(imagen.height * escala)
  lienzo.getContext('2d').drawImage(imagen, 0, 0, lienzo.width, lienzo.height)
  return lienzo.toDataURL('image/jpeg', 0.85)
}

export const leerFotoLista = (imagen) => postJson('/api/foto-lista', { imagen })
