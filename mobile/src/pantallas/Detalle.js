import { Linking, Text, View } from 'react-native'
import { clp, NOMBRES_TIENDAS, tamano } from '../api'
import { Boton, e, Estado, Tarjeta } from '../componentes'
import { color } from '../tema'

export default function Detalle({ linea, onVolver }) {
  if (!linea) return <Estado titulo="Elige un producto" texto="En Resultado, toca un producto para ver su precio en cada tienda." accion={<Boton titulo="Ir a Resultado" onPress={onVolver} />} />
  return (
    <View>
      <Text style={e.h2}>{linea.producto}</Text>
      {Object.entries(linea.tiendas).map(([t, d]) => (
        <Tarjeta key={t}>
          <Text style={e.titulo}>{NOMBRES_TIENDAS[t]}</Text>
          {d ? (
            <>
              <Text style={e.texto}>{d.nombre}</Text>
              <Text style={[e.texto, { fontWeight: '700' }]}>{clp(d.precio)} · {tamano(d.cantidad, d.unidad)}{d.precio_por_unidad ? ` · ${clp(d.precio_por_unidad)} por ${d.unidad}` : ''}</Text>
              <Text style={[e.suave, d.confianza !== 'alta' && { color: color.alerta }]}>Confianza {d.confianza}: {d.motivo}</Text>
              <Boton titulo="Ver en la tienda" tipo="texto" onPress={() => Linking.openURL(d.url)} />
            </>
          ) : <Text style={e.suave}>No encontrado en el catálogo.</Text>}
        </Tarjeta>
      ))}
      <Boton titulo="Volver a Resultado" tipo="secundario" onPress={onVolver} />
    </View>
  )
}
