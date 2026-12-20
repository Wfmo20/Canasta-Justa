import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native'
import { color, espacio, radio } from './tema'

export function Boton({ titulo, onPress, tipo = 'principal', deshabilitado, cargando }) {
  const estilo = tipo === 'principal' ? e.principal : tipo === 'secundario' ? e.secundario : e.textoBoton
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ disabled: !!deshabilitado }} onPress={onPress}
      disabled={deshabilitado || cargando} style={({ pressed }) => [e.boton, estilo, (deshabilitado || pressed) && { opacity: 0.6 }]}>
      {cargando ? <ActivityIndicator color={tipo === 'principal' ? '#fff' : color.marca} />
        : <Text style={[e.etiqueta, tipo === 'principal' ? { color: '#fff' } : { color: color.marcaOscuro }]}>{titulo}</Text>}
    </Pressable>
  )
}

export const Tarjeta = ({ children, estilo }) => <View style={[e.tarjeta, estilo]}>{children}</View>

export function Estado({ titulo, texto, accion }) {
  return (
    <Tarjeta estilo={{ alignItems: 'center' }}>
      <Text style={e.titulo}>{titulo}</Text>
      {texto ? <Text style={[e.suave, { textAlign: 'center' }]}>{texto}</Text> : null}
      {accion}
    </Tarjeta>
  )
}

export const e = StyleSheet.create({
  boton: { minHeight: 48, borderRadius: radio, paddingHorizontal: espacio[6], alignItems: 'center', justifyContent: 'center', marginVertical: espacio[1] },
  principal: { backgroundColor: color.marca },
  secundario: { borderWidth: 2, borderColor: color.marca, backgroundColor: color.superficie },
  textoBoton: { backgroundColor: 'transparent' },
  etiqueta: { fontSize: 16, fontWeight: '600' },
  tarjeta: { backgroundColor: color.superficie, borderRadius: radio, padding: espacio[4], marginBottom: espacio[3], elevation: 1, shadowColor: '#000', shadowOpacity: 0.06, shadowRadius: 3, shadowOffset: { width: 0, height: 1 } },
  titulo: { fontSize: 18, fontWeight: '700', color: color.marcaOscuro, marginBottom: espacio[2] },
  h2: { fontSize: 22, fontWeight: '700', color: color.texto, marginBottom: espacio[2] },
  texto: { fontSize: 16, color: color.texto },
  suave: { fontSize: 14, color: color.textoSuave },
  aviso: { backgroundColor: color.alertaSuave, borderRadius: radio, padding: espacio[3], marginVertical: espacio[2] },
  error: { backgroundColor: color.errorSuave, borderRadius: radio, padding: espacio[3], marginVertical: espacio[2], color: color.error },
})
