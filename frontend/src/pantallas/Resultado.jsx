import { NOMBRES_TIENDAS, clp, exportarCsv, fechaCorta, tamano } from '../api.js'

// Pantalla 2: mejor tienda, totales por tienda y precio de cada producto (llega en streaming).
export default function Resultado({ cotizacion, tiendas, onReintentar, onIrALista, onVerDetalle }) {
  const { estado, total, lineas, resumen, recomendacion, catalogo, error } = cotizacion
  const columnas = tiendas.filter((t) => !lineas.length || t in lineas[0].tiendas)

  if (estado === 'vacio') {
    return (
      <section className="estado estado-vacio">
        <h2>Aún no cotizas</h2>
        <p>Escribe tu lista y presiona <strong>Cotizar</strong> para ver dónde sale más barata.</p>
        <button className="boton principal" onClick={onIrALista}>Ir a mi lista</button>
      </section>
    )
  }

  if (estado === 'error') {
    return (
      <section className="estado estado-error" role="alert">
        <h2>No pudimos cotizar</h2>
        <p>{error}</p>
        <div className="acciones">
          <button className="boton principal" onClick={onReintentar}>Intentar de nuevo</button>
          <button className="boton texto" onClick={onIrALista}>Revisar mi lista</button>
        </div>
      </section>
    )
  }

  const avance = total ? Math.round((lineas.length / total) * 100) : 0

  return (
    <section aria-labelledby="titulo-resultado">
      <h2 id="titulo-resultado">Resultado</h2>

      {estado === 'cargando' && (
        <div className="estado estado-cargando" aria-live="polite">
          <p>Comparando {lineas.length} de {total || '…'} productos en {columnas.length} tiendas…</p>
          <div className="barra" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={avance}>
            <div className="barra-relleno" style={{ width: `${avance}%` }} />
          </div>
        </div>
      )}

      {recomendacion && (
        <div className="tarjeta recomendacion">
          <p className="etiqueta">Te conviene</p>
          <p className="tienda-ganadora">{recomendacion.nombre}</p>
          <p>
            Ahorras <strong>{clp(recomendacion.ahorro_vs_mas_cara)}</strong> frente a la tienda más cara
            y {clp(recomendacion.ahorro_vs_siguiente)} frente a la segunda.
          </p>
          <p className="nota">Comparación sobre {recomendacion.base}, llevando cada producto al mismo tamaño.</p>
        </div>
      )}
      {estado === 'listo' && !recomendacion && (
        <div className="tarjeta aviso">
          No encontramos ningún producto en todas las tiendas a la vez, así que no podemos recomendar una sola.
          Revisa el detalle de cada producto.
        </div>
      )}

      {resumen.length > 0 && (
        <div className="tabla-envoltura">
          <table className="tabla">
            <caption>Total por tienda</caption>
            <thead>
              <tr><th scope="col">Tienda</th><th scope="col">Productos</th><th scope="col">Despacho</th><th scope="col">Total</th></tr>
            </thead>
            <tbody>
              {resumen.map((t, i) => (
                <tr key={t.tienda} className={i === 0 ? 'fila-ganadora' : undefined}>
                  <th scope="row">{t.nombre}</th>
                  <td>{t.encontrados} de {t.encontrados + t.no_encontrados}</td>
                  <td>{clp(t.despacho.costo)}{t.despacho.estimado && <span className="marca-estimado" title={t.despacho.nota}> *</span>}</td>
                  <td><strong>{clp(t.total_comparable_con_despacho)}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="nota">* Despacho estimado, por confirmar en el carro de cada tienda.</p>
        </div>
      )}

      {lineas.length > 0 && (
        <div className="tabla-envoltura">
          <table className="tabla tabla-productos">
            <caption>Precio por producto (toca uno para ver el detalle)</caption>
            <thead>
              <tr>
                <th scope="col">Producto</th>
                {columnas.map((t) => <th scope="col" key={t}>{NOMBRES_TIENDAS[t]}</th>)}
              </tr>
            </thead>
            <tbody>
              {lineas.map((l, i) => {
                const precios = columnas.map((t) => l.tiendas[t]?.costo_comparable).filter((p) => p != null)
                const minimo = precios.length ? Math.min(...precios) : null
                return (
                  <tr key={i} className="fila-clic" onClick={() => onVerDetalle(i)}>
                    <th scope="row">
                      <button className="enlace" onClick={(e) => { e.stopPropagation(); onVerDetalle(i) }}>
                        {l.cantidad > 1 && `${l.cantidad} × `}{l.producto}
                      </button>
                    </th>
                    {columnas.map((t) => {
                      const p = l.tiendas[t]
                      if (!p) return <td key={t} className="no-encontrado">no encontrado</td>
                      const barato = p.costo_comparable === minimo && precios.length > 1
                      return (
                        <td key={t} className={barato ? 'mas-barato' : undefined}>
                          {clp(p.precio)}
                          {p.confianza !== 'alta' && <span className="marca-duda" title={`Confianza ${p.confianza}: ${p.motivo}`}> ?</span>}
                          {p.cantidad && <span className="tamano">{tamano(p.cantidad, p.unidad)}</span>}
                        </td>
                      )
                    })}
                  </tr>
                )
              })}
            </tbody>
          </table>
          <p className="nota">
            En verde, el más barato por kilo, litro o unidad (no siempre el envase más barato).
            «?» = revisa que sea el producto que buscas.
          </p>
        </div>
      )}

      {estado === 'listo' && (
        <div className="acciones">
          <button className="boton secundario" onClick={() => exportarCsv(lineas, columnas)}>Descargar CSV</button>
          {catalogo && <span className="nota">Precios leídos el {fechaCorta(catalogo.leido_en)}.</span>}
        </div>
      )}
    </section>
  )
}
