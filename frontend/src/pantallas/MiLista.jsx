import { LISTA_EJEMPLO } from '../ejemplo.js'
import FotoLista from './FotoLista.jsx'

const MAXIMO = 4000

// Pantalla 1: el usuario escribe su lista como habla, un producto por línea.
export default function MiLista({ texto, setTexto, onCotizar, cotizando }) {
  const productos = texto.split('\n').filter((l) => l.trim()).length
  const vacia = productos === 0
  // Mismo límite que el servidor (backend/canasta/api.py): 4.000 caracteres, unos 150 a 250 productos
  const largo = texto.length
  const demasiado = largo > MAXIMO

  return (
    <section aria-labelledby="titulo-lista">
      <h2 id="titulo-lista">Mi lista</h2>
      <p className="ayuda">
        Escribe un producto por línea. Si quieres más de uno, pon la cantidad al inicio: <code>6 leche entera 1 L</code>.
        Para exigir una marca, empieza la línea con <code>!</code>: <code>!queso chanco colun</code>.
      </p>

      <FotoLista texto={texto} setTexto={setTexto} />

      <label htmlFor="lista" className="sr-solo">Lista de compras</label>
      <textarea
        id="lista"
        className="area-lista"
        rows={12}
        placeholder={'aceite maravilla 1 L\n6 leche entera 1 L\npapa malla 2 kg\nketchup'}
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        aria-describedby="contador-lista"
        aria-invalid={demasiado}
      />

      {vacia ? (
        <div className="estado estado-vacio">
          <img src="/lista-vacia.webp" alt="" width="160" height="160" className="ilustracion" />
          <p><strong>Tu lista está vacía.</strong> Escríbela, sácale una foto a tu lista de papel o prueba con una de ejemplo.</p>
          <button className="boton secundario" onClick={() => setTexto(LISTA_EJEMPLO)}>Cargar lista de ejemplo (40 productos)</button>
        </div>
      ) : (
        <p id="contador-lista" className={demasiado ? 'contador error' : 'contador'} aria-live="polite">
          {productos} {productos === 1 ? 'producto' : 'productos'}
          {largo > MAXIMO * 0.75 && ` · ${largo.toLocaleString('es-CL')} de ${MAXIMO.toLocaleString('es-CL')} caracteres`}
          {demasiado && '. La lista es demasiado larga: divídela en dos cotizaciones.'}
        </p>
      )}

      <div className="acciones">
        <button className="boton principal" onClick={onCotizar} disabled={vacia || demasiado || cotizando}>
          {cotizando ? 'Cotizando…' : 'Cotizar'}
        </button>
        {!vacia && <button className="boton texto" onClick={() => setTexto('')}>Borrar lista</button>}
      </div>
    </section>
  )
}
