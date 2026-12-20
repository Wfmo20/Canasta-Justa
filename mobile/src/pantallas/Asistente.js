import { useState } from 'react'
import { Image, Linking, Text, TextInput, View } from 'react-native'
import { clp, confirmar, hablar, NOMBRES_TIENDAS } from '../api'
import { Boton, e, Tarjeta } from '../componentes'
import { color, espacio, radio } from '../tema'

const SUGERENCIAS = ['¿Dónde me conviene comprar aceite maravilla 1 L y 6 leche entera 1 L?', '¿Cuánto cuesta el ketchup en Tottus?',
  '¿Por qué no comparan Lider?', 'Cotiza lo de siempre']

function Respuesta({ r }) {
  const { respuesta: x } = r
  return (
    <Tarjeta>
      {x.tienda !== 'ninguna' && (
        <Text style={e.titulo}>{NOMBRES_TIENDAS[x.tienda]}{x.total_estimado != null ? ` · ${clp(x.total_estimado)}` : ''}{x.ahorro_vs_mas_cara ? ` · ahorras ${clp(x.ahorro_vs_mas_cara)}` : ''}</Text>
      )}
      <Text style={e.texto}>{x.resumen}</Text>
      {x.advertencias.map((a, i) => <Text key={i} style={e.aviso}>{a}</Text>)}
      {x.citas.map((c, i) => (
        <Text key={i} style={e.suave} onPress={c.fuente.startsWith('http') ? () => Linking.openURL(c.fuente) : undefined}>
          Fuente: {c.dato} — {c.fuente.startsWith('http') ? 'ver en la tienda ›' : c.fuente}, {c.fecha}
        </Text>
      ))}
      <Text style={[e.suave, { marginTop: espacio[2], fontSize: 12 }]}>
        {r.herramientas.length ? `Usó: ${r.herramientas.map((h) => h.herramienta).join(', ')} · ` : ''}
        {r.evaluacion ? `Revisión ${r.evaluacion.puntaje}/10${r.corregida ? ' (corregida)' : ''} · ` : ''}{r.metricas.latencia_s} s
      </Text>
    </Tarjeta>
  )
}

export default function Asistente() {
  const [mensajes, setMensajes] = useState([])
  const [texto, setTexto] = useState('')
  const [pensando, setPensando] = useState(false)

  async function enviar(m) {
    const limpio = m.trim()
    if (!limpio || pensando) return
    setMensajes((x) => [...x, { de: 'persona', texto: limpio }])
    setTexto('')
    setPensando(true)
    try {
      const r = await hablar(limpio)
      setMensajes((x) => [...x, { de: 'asistente', r }])
    } catch (err) {
      setMensajes((x) => [...x, { de: 'error', texto: err.message }])
    } finally {
      setPensando(false)
    }
  }

  async function decidir(i, si) {
    let nota
    try {
      const r = await confirmar(si)
      nota = r.guardado ? 'Listo: tu lista habitual quedó guardada.' : 'No se guardó nada.'
    } catch (err) {
      nota = err.message
    }
    setMensajes((x) => x.map((m, j) => (j === i ? { ...m, decidido: si ? 'guardada' : 'cancelada' } : m)).concat({ de: 'sistema', texto: nota }))
  }

  return (
    <View>
      <Text style={e.h2}>Asistente</Text>
      <Text style={e.suave}>Pregúntale dónde te conviene comprar, cuánto cuesta un producto o cómo funciona la app.</Text>
      {mensajes.length === 0 && (
        <Tarjeta estilo={{ marginTop: espacio[3] }}>
          <Image source={require('../../assets/portada.png')} style={{ width: '100%', height: 160, borderRadius: radio }} resizeMode="cover" />
          <Text style={[e.titulo, { marginTop: espacio[2] }]}>¿Por dónde partimos?</Text>
          {SUGERENCIAS.map((s) => <Boton key={s} titulo={s} tipo="secundario" onPress={() => enviar(s)} />)}
        </Tarjeta>
      )}
      {mensajes.map((m, i) => (
        <View key={i} style={{ marginTop: espacio[2] }}>
          {m.de === 'persona' && (
            <View style={{ alignSelf: 'flex-end', backgroundColor: color.marca, borderRadius: radio, padding: espacio[3], maxWidth: '85%' }}>
              <Text style={{ color: '#fff', fontSize: 16 }}>{m.texto}</Text>
            </View>
          )}
          {m.de === 'sistema' && <Text style={[e.suave, { textAlign: 'center' }]}>{m.texto}</Text>}
          {m.de === 'error' && <Text style={e.error} accessibilityRole="alert">{m.texto}</Text>}
          {m.de === 'asistente' && <Respuesta r={m.r} />}
          {m.r?.confirmacion && (
            <Tarjeta estilo={{ borderLeftWidth: 4, borderLeftColor: color.marca }}>
              <Text style={e.titulo}>¿Guardo esta lista como «lo de siempre»?</Text>
              {m.r.confirmacion.lista.map((p) => <Text key={p} style={e.texto}>• {p}</Text>)}
              {m.decidido ? <Text style={e.suave}>Lista {m.decidido}.</Text> : (
                <>
                  <Boton titulo="Confirmar" onPress={() => decidir(i, true)} />
                  <Boton titulo="Cancelar" tipo="secundario" onPress={() => decidir(i, false)} />
                </>
              )}
            </Tarjeta>
          )}
        </View>
      ))}
      {pensando && <Text style={[e.suave, { textAlign: 'center', marginTop: espacio[2] }]}>Buscando precios y revisando la respuesta…</Text>}
      <TextInput accessibilityLabel="Tu mensaje" value={texto} onChangeText={setTexto} placeholder="Escribe tu pregunta"
        placeholderTextColor={color.textoSuave} maxLength={1000} onSubmitEditing={() => enviar(texto)} returnKeyType="send"
        style={{ backgroundColor: color.superficie, borderWidth: 1, borderColor: color.borde, borderRadius: radio, padding: espacio[3], fontSize: 16, marginTop: espacio[3], color: color.texto }} />
      <Boton titulo="Enviar" deshabilitado={!texto.trim()} cargando={pensando} onPress={() => enviar(texto)} />
    </View>
  )
}
