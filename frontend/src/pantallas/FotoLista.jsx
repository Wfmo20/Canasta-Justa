import { useRef, useState } from 'react'
import { fotoComoDataUrl, leerFotoLista } from '../api.js'

// Modalidad extra: sacar una foto a la lista escrita a mano. La persona revisa lo leído antes de usarlo.
export default function FotoLista({ texto, setTexto }) {
  const entrada = useRef(null)
  const [estado, setEstado] = useState('inicio') // inicio | leyendo | revisar | error
  const [leido, setLeido] = useState(null)
  const [error, setError] = useState(null)

  async function elegir(e) {
    const archivo = e.target.files?.[0]
    e.target.value = ''
    if (!archivo) return
    setEstado('leyendo')
    try {
      const r = await leerFotoLista(await fotoComoDataUrl(archivo))
      setLeido(r)
      setEstado(r.items.length ? 'revisar' : 'error')
      if (!r.items.length) setError('No encontramos productos en la foto. Prueba con más luz o más cerca.')
    } catch (err) {
      setError(err.message || 'No pudimos leer la foto.')
      setEstado('error')
    }
  }

  function usar(reemplazar) {
    setTexto(reemplazar || !texto.trim() ? leido.texto : `${texto.trim()}\n${leido.texto}`)
    setEstado('inicio')
    setLeido(null)
  }

  return (
    <div className="foto-lista">
      <input ref={entrada} type="file" accept="image/*" capture="environment" hidden onChange={elegir} />
      {estado !== 'revisar' && (
        <button className="boton secundario" onClick={() => entrada.current.click()} disabled={estado === 'leyendo'}>
          {estado === 'leyendo' ? 'Leyendo la foto…' : 'Sacar foto a mi lista escrita'}
        </button>
      )}
      {estado === 'leyendo' && <p className="nota-sistema" role="status">Esto toma unos 3 segundos.</p>}
      {estado === 'error' && <p className="tarjeta error" role="alert">{error}</p>}
      {estado === 'revisar' && (
        <div className="tarjeta confirmar" aria-live="polite">
          <p><strong>Esto leímos en tu foto.</strong> Revísalo antes de usarlo:</p>
          <ul>{leido.texto.split('\n').map((l) => <li key={l}><code>{l}</code></li>)}</ul>
          {leido.no_entendido.length > 0 && (
            <p className="meta">No lo agregamos: {leido.no_entendido.join(', ')}</p>
          )}
          <div className="acciones">
            <button className="boton principal" onClick={() => usar(false)}>
              {texto.trim() ? 'Agregar a mi lista' : 'Usar esta lista'}
            </button>
            {texto.trim() && <button className="boton secundario" onClick={() => usar(true)}>Reemplazar mi lista</button>}
            <button className="boton texto" onClick={() => setEstado('inicio')}>Descartar</button>
          </div>
        </div>
      )}
    </div>
  )
}
