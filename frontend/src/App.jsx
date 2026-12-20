import { useEffect, useRef, useState } from 'react'
import { cotizarEnStreaming } from './api.js'
import MiLista from './pantallas/MiLista.jsx'
import Resultado from './pantallas/Resultado.jsx'
import Detalle from './pantallas/Detalle.jsx'
import Ajustes from './pantallas/Ajustes.jsx'
import Asistente from './pantallas/Asistente.jsx'
import { olvidarSesion } from './api.js'

const PANTALLAS = [
  { id: 'lista', nombre: 'Mi lista' },
  { id: 'resultado', nombre: 'Resultado' },
  { id: 'detalle', nombre: 'Detalle' },
  { id: 'asistente', nombre: 'Asistente' },
  { id: 'ajustes', nombre: 'Ajustes' },
]

const AJUSTES_INICIALES = {
  comuna: 'Santiago',
  direccion: '',
  tiendas: ['jumbo', 'santaisabel', 'tottus', 'acuenta'],
  jumboPrime: false,
}

// Lo que el usuario escribe queda solo en su navegador (localStorage), nunca en el servidor
function usarGuardado(clave, inicial) {
  const [valor, setValor] = useState(() => {
    try {
      const guardado = localStorage.getItem(clave)
      return guardado ? { ...inicial, ...JSON.parse(guardado) } : inicial
    } catch {
      return inicial
    }
  })
  useEffect(() => localStorage.setItem(clave, JSON.stringify(valor)), [clave, valor])
  return [valor, setValor]
}

const SIN_COTIZAR = { estado: 'vacio', total: 0, lineas: [], resumen: [], recomendacion: null, catalogo: null, error: null }

export default function App() {
  const [pantalla, setPantalla] = useState('lista')
  const [{ texto }, setLista] = usarGuardado('cj-lista', { texto: '' })
  const [ajustes, setAjustes] = usarGuardado('cj-ajustes', AJUSTES_INICIALES)
  const [cotizacion, setCotizacion] = useState(SIN_COTIZAR)
  const [seleccion, setSeleccion] = useState(null)
  const cancelar = useRef(null)

  async function cotizar() {
    cancelar.current?.abort()
    const control = new AbortController()
    cancelar.current = control
    setSeleccion(null)
    setCotizacion({ ...SIN_COTIZAR, estado: 'cargando' })
    setPantalla('resultado')
    try {
      await cotizarEnStreaming({ lista: texto, tiendas: ajustes.tiendas, jumboPrime: ajustes.jumboPrime }, (e) => {
        setCotizacion((c) => {
          if (e.tipo === 'inicio') return { ...c, total: e.total, catalogo: e.catalogo }
          if (e.tipo === 'linea') return { ...c, lineas: [...c.lineas, e.linea] }
          if (e.tipo === 'resumen') return { ...c, resumen: e.resumen, recomendacion: e.recomendacion }
          if (e.tipo === 'fin') return { ...c, estado: 'listo' }
          return c
        })
      }, control.signal)
    } catch (error) {
      if (error.name === 'AbortError') return
      const mensaje = navigator.onLine === false
        ? 'No tienes conexión a internet. Revisa tu red e inténtalo de nuevo.'
        : error.message || 'No pudimos cotizar tu lista.'
      setCotizacion((c) => ({ ...c, estado: 'error', error: mensaje }))
    }
  }

  function verDetalle(indice) {
    setSeleccion(indice)
    setPantalla('detalle')
  }

  return (
    <div className="app">
      <header className="cabecera">
        <img src="/icono-192.png" alt="" width="36" height="36" className="logo" />
        <div>
          <h1>Canasta Justa</h1>
          <p className="lema">Tu lista, al mejor precio de Santiago</p>
        </div>
      </header>

      <nav className="pestanas" aria-label="Pantallas">
        {PANTALLAS.map((p) => (
          <button
            key={p.id}
            className={pantalla === p.id ? 'pestana activa' : 'pestana'}
            aria-current={pantalla === p.id ? 'page' : undefined}
            onClick={() => setPantalla(p.id)}
          >
            {p.nombre}
          </button>
        ))}
      </nav>

      <main className="contenido">
        {pantalla === 'lista' && (
          <MiLista texto={texto} setTexto={(t) => setLista({ texto: t })} onCotizar={cotizar}
            cotizando={cotizacion.estado === 'cargando'} />
        )}
        {pantalla === 'resultado' && (
          <Resultado cotizacion={cotizacion} tiendas={ajustes.tiendas} onReintentar={cotizar}
            onIrALista={() => setPantalla('lista')} onVerDetalle={verDetalle} />
        )}
        {pantalla === 'detalle' && (
          <Detalle linea={seleccion != null ? cotizacion.lineas[seleccion] : null} lineas={cotizacion.lineas}
            onElegir={setSeleccion} onVolver={() => setPantalla('resultado')} />
        )}
        {pantalla === 'asistente' && <Asistente />}
        {pantalla === 'ajustes' && (
          <Ajustes ajustes={ajustes} setAjustes={setAjustes} catalogo={cotizacion.catalogo}
            onBorrar={() => { olvidarSesion().catch(() => {}); localStorage.clear(); setAjustes(AJUSTES_INICIALES); setLista({ texto: '' }) }} />
        )}
      </main>

      <footer className="pie">
        Precios de referencia leídos de las páginas públicas de cada tienda. Pueden variar por comuna o sucursal.
        La app nunca compra ni pide datos de pago.
      </footer>
    </div>
  )
}
