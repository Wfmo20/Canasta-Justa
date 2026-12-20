import { NOMBRES_TIENDAS, fechaCorta } from '../api.js'

const COMUNAS_RM = [
  'Alhué', 'Buin', 'Calera de Tango', 'Cerrillos', 'Cerro Navia', 'Colina', 'Conchalí', 'Curacaví', 'El Bosque',
  'El Monte', 'Estación Central', 'Huechuraba', 'Independencia', 'Isla de Maipo', 'La Cisterna', 'La Florida',
  'La Granja', 'La Pintana', 'La Reina', 'Lampa', 'Las Condes', 'Lo Barnechea', 'Lo Espejo', 'Lo Prado', 'Macul',
  'Maipú', 'María Pinto', 'Melipilla', 'Ñuñoa', 'Padre Hurtado', 'Paine', 'Pedro Aguirre Cerda', 'Peñaflor',
  'Peñalolén', 'Pirque', 'Providencia', 'Pudahuel', 'Puente Alto', 'Quilicura', 'Quinta Normal', 'Recoleta',
  'Renca', 'San Bernardo', 'San Joaquín', 'San José de Maipo', 'San Miguel', 'San Pedro', 'San Ramón', 'Santiago',
  'Talagante', 'Tiltil', 'Vitacura',
]

// Pantalla 4: ubicación, tiendas y opciones. Todo queda guardado solo en este dispositivo.
export default function Ajustes({ ajustes, setAjustes, catalogo, onBorrar }) {
  const cambiar = (campo, valor) => setAjustes({ ...ajustes, [campo]: valor })
  const alternarTienda = (t) => {
    const nuevas = ajustes.tiendas.includes(t) ? ajustes.tiendas.filter((x) => x !== t) : [...ajustes.tiendas, t]
    if (nuevas.length) cambiar('tiendas', nuevas)
  }

  return (
    <section aria-labelledby="titulo-ajustes">
      <h2 id="titulo-ajustes">Ajustes</h2>
      <p className="ayuda">Se guardan solo en este dispositivo. No los enviamos a ningún servidor.</p>

      <fieldset>
        <legend>Dónde estás</legend>
        <label htmlFor="comuna">Comuna</label>
        <select id="comuna" className="selector" value={ajustes.comuna} onChange={(e) => cambiar('comuna', e.target.value)}>
          {COMUNAS_RM.map((c) => <option key={c}>{c}</option>)}
        </select>
        <label htmlFor="direccion">Dirección (opcional)</label>
        <input id="direccion" className="campo" type="text" autoComplete="street-address" value={ajustes.direccion}
          placeholder="Calle y número" onChange={(e) => cambiar('direccion', e.target.value)} />
        <p className="nota">Se usará para sugerir el local de retiro más cercano (próximamente).</p>
      </fieldset>

      <fieldset>
        <legend>Tiendas a comparar</legend>
        {Object.entries(NOMBRES_TIENDAS).map(([id, nombre]) => (
          <label key={id} className="opcion">
            <input type="checkbox" checked={ajustes.tiendas.includes(id)} onChange={() => alternarTienda(id)} />
            {nombre}
          </label>
        ))}
        <p className="nota">Debe quedar al menos una.</p>
      </fieldset>

      <fieldset>
        <legend>Despacho</legend>
        <label className="opcion">
          <input type="checkbox" checked={ajustes.jumboPrime} onChange={(e) => cambiar('jumboPrime', e.target.checked)} />
          Tengo Jumbo Prime (despacho gratis en Jumbo)
        </label>
      </fieldset>

      <fieldset>
        <legend>Sobre los precios</legend>
        <p>
          {catalogo
            ? `Precios leídos el ${fechaCorta(catalogo.leido_en)} desde las páginas públicas de cada tienda.`
            : 'Los precios se leen de las páginas públicas de cada tienda; la fecha aparece al cotizar.'}
        </p>
        <p className="nota">
          Lider no está incluido: su sitio no permite la lectura automática y la app lo respeta.
          Unimarc, Alvi y Mercado Libre rechazaron la lectura en la prueba.
        </p>
      </fieldset>

      <div className="acciones">
        <button className="boton texto peligro" onClick={onBorrar}>Borrar mis datos de este dispositivo</button>
      </div>
    </section>
  )
}
