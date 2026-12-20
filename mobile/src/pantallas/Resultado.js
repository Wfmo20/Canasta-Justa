import { Pressable, Text, View } from 'react-native'
import { clp, NOMBRES_TIENDAS, tamano } from '../api'
import { Boton, e, Estado, Tarjeta } from '../componentes'
import { color, espacio } from '../tema'

export default function Resultado({ cotizacion, onReintentar, onIrALista, onVerDetalle }) {
  const { estado, datos, error } = cotizacion
  if (estado === 'vacio') {
    return <Estado titulo="Aún no cotizas" texto="Escribe tu lista y aprieta Cotizar." accion={<Boton titulo="Ir a Mi lista" onPress={onIrALista} />} />
  }
  if (estado === 'cargando') return <Estado titulo="Comparando precios…" texto="Buscando tu lista en Jumbo, Santa Isabel, Tottus y aCuenta." />
  if (estado === 'error') {
    return <Estado titulo="No pudimos cotizar" texto={error} accion={<Boton titulo="Reintentar" onPress={onReintentar} />} />
  }
  const rec = datos.recomendacion
  return (
    <View>
      <Text style={e.h2}>Resultado</Text>
      {rec && (
        <Tarjeta estilo={{ borderLeftWidth: 4, borderLeftColor: color.marca }}>
          <Text style={e.suave}>TE CONVIENE</Text>
          <Text style={[e.titulo, { fontSize: 26 }]}>{rec.nombre}</Text>
          <Text style={e.texto}>Ahorras <Text style={{ fontWeight: '700' }}>{clp(rec.ahorro_vs_mas_cara)}</Text> frente a la más cara y {clp(rec.ahorro_vs_siguiente)} frente a la segunda.</Text>
          <Text style={e.suave}>Comparación sobre {rec.base}, llevando cada producto al mismo tamaño.</Text>
        </Tarjeta>
      )}
      <Text style={[e.titulo, { color: color.texto }]}>Total por tienda</Text>
      {datos.resumen.map((t) => (
        <Tarjeta key={t.tienda} estilo={t.tienda === rec?.tienda ? { backgroundColor: color.marcaSuave } : null}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={[e.texto, { fontWeight: '700' }]}>{t.nombre}</Text>
            <Text style={[e.texto, { fontWeight: '700' }]}>{clp(t.total_comparable_con_despacho)}</Text>
          </View>
          <Text style={e.suave}>{t.encontrados} de {t.encontrados + t.no_encontrados} productos · despacho {clp(t.despacho.costo)}{t.despacho.estimado ? ' (estimado)' : ''}</Text>
        </Tarjeta>
      ))}
      <Text style={e.aviso}>El despacho es estimado: confírmalo en el carro de cada tienda.</Text>
      <Text style={[e.titulo, { color: color.texto, marginTop: espacio[3] }]}>Productos</Text>
      {datos.lineas.map((l, i) => {
        const precios = Object.entries(l.tiendas).filter(([, d]) => d)
        const barato = precios.sort((a, b) => a[1].costo_comparable - b[1].costo_comparable)[0]
        return (
          <Pressable key={i} accessibilityRole="button" accessibilityHint="Ver el detalle por tienda" onPress={() => onVerDetalle(i)}>
            <Tarjeta>
              <Text style={[e.texto, { fontWeight: '600' }]}>{l.cantidad > 1 ? `${l.cantidad} × ` : ''}{l.producto}</Text>
              <Text style={e.suave}>{barato ? `Más barato: ${NOMBRES_TIENDAS[barato[0]]} ${clp(barato[1].precio)} (${tamano(barato[1].cantidad, barato[1].unidad)})` : 'No encontrado en ninguna tienda'} · ver detalle ›</Text>
            </Tarjeta>
          </Pressable>
        )
      })}
      <Text style={e.suave}>Precios del catálogo leído el {datos.catalogo.leido_en.slice(0, 10)}. Pueden variar por comuna o sucursal.</Text>
    </View>
  )
}
