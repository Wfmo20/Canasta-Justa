import { NOMBRES_TIENDAS, clp, tamano } from '../api.js'

const UNIDADES = { L: 'litro', kg: 'kilo', un: 'unidad' }

// Pantalla 3: qué producto se eligió en cada tienda, por qué, y el link a la fuente.
export default function Detalle({ linea, lineas, onElegir, onVolver }) {
  if (!lineas.length) {
    return (
      <section className="estado estado-vacio">
        <h2>Sin detalle todavía</h2>
        <p>Cuando cotices tu lista, aquí verás qué producto encontramos en cada tienda y de dónde sale cada precio.</p>
      </section>
    )
  }

  return (
    <section aria-labelledby="titulo-detalle">
      <h2 id="titulo-detalle">Detalle por producto</h2>
      <label htmlFor="elegir-producto">Producto</label>
      <select id="elegir-producto" className="selector" value={linea ? lineas.indexOf(linea) : ''}
        onChange={(e) => onElegir(Number(e.target.value))}>
        {!linea && <option value="">Elige un producto…</option>}
        {lineas.map((l, i) => <option key={i} value={i}>{l.producto}</option>)}
      </select>

      {!linea ? (
        <p className="estado estado-vacio">Elige un producto de la lista para ver el detalle.</p>
      ) : (
        <div className="tarjetas">
          {Object.entries(linea.tiendas).map(([tienda, p]) => (
            <article key={tienda} className="tarjeta">
              <h3>{NOMBRES_TIENDAS[tienda]}</h3>
              {!p ? (
                <p className="no-encontrado">
                  No lo encontramos. Preferimos decirlo antes que mostrarte un precio inventado.
                </p>
              ) : (
                <>
                  <p className="producto-elegido">{p.nombre}</p>
                  {p.cantidad && <p className="nota">Envase de {tamano(p.cantidad, p.unidad)}</p>}
                  <p className="precio">
                    {clp(p.precio)}
                    {p.precio_normal && <s className="precio-normal">{clp(p.precio_normal)}</s>}
                  </p>
                  {p.precio_por_unidad && (
                    <p className="nota">{clp(p.precio_por_unidad)} por {UNIDADES[p.unidad] ?? p.unidad}</p>
                  )}
                  <p className={`confianza confianza-${p.confianza}`}>Confianza {p.confianza}: {p.motivo}</p>
                  {p.url && (
                    <a href={p.url} target="_blank" rel="noopener noreferrer" className="enlace-fuente">
                      Ver en {NOMBRES_TIENDAS[tienda]} (fuente del precio)
                    </a>
                  )}
                  {p.alternativas.length > 0 && (
                    <details>
                      <summary>Otras opciones ({p.alternativas.length})</summary>
                      <ul>
                        {p.alternativas.map((a, i) => (
                          <li key={i}>{a.url ? <a href={a.url} target="_blank" rel="noopener noreferrer">{a.nombre}</a> : a.nombre} · {clp(a.precio)}</li>
                        ))}
                      </ul>
                    </details>
                  )}
                </>
              )}
            </article>
          ))}
        </div>
      )}
      <div className="acciones">
        <button className="boton texto" onClick={onVolver}>Volver al resultado</button>
      </div>
    </section>
  )
}
