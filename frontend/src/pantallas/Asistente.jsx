import { useEffect, useRef, useState } from 'react'
import { clp, confirmarGuardado, hablarConAsistente, NOMBRES_TIENDAS } from '../api.js'

const SUGERENCIAS = [
  '¿Dónde me conviene comprar aceite maravilla 1 L y 6 leche entera 1 L?',
  '¿Cuánto cuesta el ketchup en Tottus?',
  '¿Por qué no comparan Lider?',
  'Cotiza lo de siempre',
]

// Muestra "aceite ... https://..." como enlace cuando la fuente es una URL
function Fuente({ fuente }) {
  return fuente.startsWith('http')
    ? <a className="enlace" href={fuente} target="_blank" rel="noreferrer">ver en la tienda</a>
    : <span>{fuente}</span>
}

function Respuesta({ r }) {
  const { respuesta, evaluacion, metricas } = r
  return (
    <div className="burbuja asistente">
      {respuesta.tienda !== 'ninguna' && (
        <p className="destacado">
          {NOMBRES_TIENDAS[respuesta.tienda]}{respuesta.total_estimado != null && ` · ${clp(respuesta.total_estimado)}`}
          {respuesta.ahorro_vs_mas_cara ? ` · ahorras ${clp(respuesta.ahorro_vs_mas_cara)}` : ''}
        </p>
      )}
      <p className="pre">{respuesta.resumen}</p>
      {respuesta.advertencias.length > 0 && (
        <ul className="advertencias">{respuesta.advertencias.map((a, i) => <li key={i}>{a}</li>)}</ul>
      )}
      {respuesta.citas.length > 0 && (
        <details className="citas">
          <summary>Fuentes ({respuesta.citas.length})</summary>
          <ul>{respuesta.citas.map((c, i) => <li key={i}>{c.dato} — <Fuente fuente={c.fuente} />, {c.fecha}</li>)}</ul>
        </details>
      )}
      <p className="meta">
        {r.herramientas.length > 0 && `Usó: ${r.herramientas.map((h) => h.herramienta).join(', ')} · `}
        {evaluacion && `Revisión ${evaluacion.puntaje}/10${r.corregida ? ' (corregida)' : ''} · `}
        {metricas.latencia_s} s
      </p>
    </div>
  )
}

export default function Asistente() {
  const [mensajes, setMensajes] = useState([])
  const [texto, setTexto] = useState('')
  const [estado, setEstado] = useState('listo') // listo | pensando | error
  const [error, setError] = useState(null)
  const fin = useRef(null)

  useEffect(() => {
    fin.current?.scrollIntoView?.({ behavior: 'smooth', block: 'end' })
  }, [mensajes, estado])

  async function enviar(mensaje) {
    const limpio = mensaje.trim()
    if (!limpio || estado === 'pensando') return
    setMensajes((m) => [...m, { de: 'persona', texto: limpio }])
    setTexto('')
    setEstado('pensando')
    setError(null)
    try {
      const r = await hablarConAsistente(limpio)
      setMensajes((m) => [...m, { de: 'asistente', r }])
      setEstado('listo')
    } catch (e) {
      setError(e.message)
      setEstado('error')
    }
  }

  async function decidir(indice, si) {
    const r = await confirmarGuardado(si).catch((e) => ({ error: e.message }))
    setMensajes((m) => m.map((x, i) => (i === indice ? { ...x, decidido: si ? 'guardada' : 'cancelada' } : x)).concat(
      { de: 'sistema', texto: r.error ? r.error : r.guardado ? 'Listo: tu lista habitual quedó guardada.' : 'No se guardó nada.' }))
  }

  return (
    <section aria-labelledby="titulo-asistente">
      <h2 id="titulo-asistente">Asistente</h2>
      <p className="ayuda">Pregúntale dónde te conviene comprar, cuánto cuesta un producto o cómo funciona la app.
        Responde solo con precios del catálogo y te muestra sus fuentes.</p>

      <div className="chat" aria-live="polite">
        {mensajes.length === 0 && (
          <div className="tarjeta">
            <img src="/portada.webp" alt="" width="960" height="640" className="ilustracion ancha" />
            <p><strong>¿Por dónde partimos?</strong></p>
            <div className="sugerencias">
              {SUGERENCIAS.map((s) => <button key={s} className="boton secundario chico" onClick={() => enviar(s)}>{s}</button>)}
            </div>
          </div>
        )}
        {mensajes.map((m, i) => (
          <div key={i}>
            {m.de === 'persona' && <div className="burbuja persona">{m.texto}</div>}
            {m.de === 'sistema' && <p className="nota-sistema">{m.texto}</p>}
            {m.de === 'asistente' && <Respuesta r={m.r} />}
            {m.r?.confirmacion && (
              <div className="tarjeta confirmar" role="group" aria-label="Confirmar lista habitual">
                <p><strong>¿Guardo esta lista como “lo de siempre”?</strong></p>
                <ul>{m.r.confirmacion.lista.map((p) => <li key={p}>{p}</li>)}</ul>
                {m.decidido
                  ? <p className="meta">Lista {m.decidido}.</p>
                  : (
                    <div className="acciones">
                      <button className="boton principal" onClick={() => decidir(i, true)}>Confirmar</button>
                      <button className="boton secundario" onClick={() => decidir(i, false)}>Cancelar</button>
                    </div>
                  )}
              </div>
            )}
          </div>
        ))}
        {estado === 'pensando' && <p className="nota-sistema" role="status">Buscando precios y revisando la respuesta…</p>}
        {estado === 'error' && (
          <div className="tarjeta error" role="alert">
            <p>{error}</p>
            <button className="boton secundario" onClick={() => setEstado('listo')}>Entendido</button>
          </div>
        )}
        <div ref={fin} />
      </div>

      <form className="enviar" onSubmit={(e) => { e.preventDefault(); enviar(texto) }}>
        <label htmlFor="mensaje" className="sr-solo">Tu mensaje</label>
        <input id="mensaje" className="campo" value={texto} maxLength={1000} autoComplete="off"
          placeholder="Escribe tu pregunta" onChange={(e) => setTexto(e.target.value)} />
        <button className="boton principal" disabled={!texto.trim() || estado === 'pensando'}>Enviar</button>
      </form>
    </section>
  )
}
