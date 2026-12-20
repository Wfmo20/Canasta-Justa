import { StatusBar } from 'expo-status-bar'
import { useEffect, useRef, useState } from 'react'
import { BackHandler, Image, KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context'
import { borrarTodo, cotizar, guardar, leerGuardado, olvidar } from './src/api'
import Ajustes from './src/pantallas/Ajustes'
import Asistente from './src/pantallas/Asistente'
import Detalle from './src/pantallas/Detalle'
import MiLista from './src/pantallas/MiLista'
import Resultado from './src/pantallas/Resultado'
import { color, espacio } from './src/tema'

const PESTANAS = [['lista', 'Mi lista'], ['resultado', 'Resultado'], ['detalle', 'Detalle'], ['asistente', 'Asistente'], ['ajustes', 'Ajustes']]
const AJUSTES = { tiendas: ['jumbo', 'santaisabel', 'tottus', 'acuenta'], jumboPrime: false }

export default function App() {
  return <SafeAreaProvider><Pantallas /></SafeAreaProvider>
}

function Pantallas() {
  const bordes = useSafeAreaInsets()
  const [pantalla, setPantalla] = useState('lista')
  const [texto, setTexto] = useState('')
  const [ajustes, setAjustes] = useState(AJUSTES)
  const [cotizacion, setCotizacion] = useState({ estado: 'vacio' })
  const [seleccion, setSeleccion] = useState(null)
  const listo = useRef(false)
  const historial = useRef([])
  const scroll = useRef(null)

  useEffect(() => {
    Promise.all([leerGuardado('cj-lista', { texto: '' }), leerGuardado('cj-ajustes', AJUSTES)]).then(([l, a]) => {
      setTexto(l.texto)
      setAjustes(a)
      listo.current = true
    })
  }, [])
  useEffect(() => { if (listo.current) guardar('cj-lista', { texto }) }, [texto])
  useEffect(() => { if (listo.current) guardar('cj-ajustes', ajustes) }, [ajustes])

  // Botón "atrás" de Android: vuelve a la pantalla anterior; en Mi lista sin historial, sale de la app
  useEffect(() => {
    const sub = BackHandler.addEventListener('hardwareBackPress', () => {
      const anterior = historial.current.pop()
      if (!anterior) return false
      setPantalla(anterior)
      scroll.current?.scrollTo({ y: 0, animated: false })
      return true
    })
    return () => sub.remove()
  }, [])

  function ir(p) {
    if (p === pantalla) return
    historial.current = [...historial.current.filter((x) => x !== p), pantalla].slice(-10)
    setPantalla(p)
    scroll.current?.scrollTo({ y: 0, animated: false })
  }

  async function onCotizar() {
    setSeleccion(null)
    setCotizacion({ estado: 'cargando' })
    ir('resultado')
    try {
      setCotizacion({ estado: 'listo', datos: await cotizar(texto, ajustes.tiendas, ajustes.jumboPrime) })
    } catch (err) {
      setCotizacion({ estado: 'error', error: err.message })
    }
  }

  return (
    <View style={[s.app, { paddingTop: bordes.top }]}>
      <StatusBar style="dark" />
      <View style={s.cabecera}>
        <Image source={require('./assets/icon.png')} style={{ width: 36, height: 36, borderRadius: 8 }} />
        <View style={{ marginLeft: espacio[3] }}>
          <Text style={s.marca}>Canasta Justa</Text>
          <Text style={s.lema}>Tu lista, al mejor precio de Santiago</Text>
        </View>
      </View>
      {/* Android dibuja de borde a borde: sin esto, el teclado tapa lo que se escribe */}
      <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
      <ScrollView ref={scroll} contentContainerStyle={{ padding: espacio[4], paddingBottom: 72 + bordes.bottom }} keyboardShouldPersistTaps="handled" nestedScrollEnabled>
        {pantalla === 'lista' && <MiLista texto={texto} setTexto={setTexto} onCotizar={onCotizar} cotizando={cotizacion.estado === 'cargando'} />}
        {pantalla === 'resultado' && <Resultado cotizacion={cotizacion} onReintentar={onCotizar} onIrALista={() => ir('lista')}
          onVerDetalle={(i) => { setSeleccion(i); ir('detalle') }} />}
        {pantalla === 'detalle' && <Detalle linea={seleccion != null ? cotizacion.datos?.lineas[seleccion] : null} onVolver={() => ir('resultado')} />}
        {pantalla === 'asistente' && <Asistente />}
        {pantalla === 'ajustes' && <Ajustes ajustes={ajustes} setAjustes={setAjustes}
          onBorrar={async () => { await olvidar().catch(() => {}); await borrarTodo(); setTexto(''); setAjustes(AJUSTES) }} />}
      </ScrollView>
      </KeyboardAvoidingView>
      <View style={[s.pestanas, { paddingBottom: bordes.bottom }]} accessibilityRole="tablist">
        {PESTANAS.map(([id, nombre]) => (
          <Pressable key={id} accessibilityRole="tab" accessibilityState={{ selected: pantalla === id }} onPress={() => ir(id)} style={s.pestana}>
            <Text style={[s.textoPestana, pantalla === id && s.activa]}>{nombre}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  )
}

const s = StyleSheet.create({
  app: { flex: 1, backgroundColor: color.fondo },
  cabecera: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: espacio[4], paddingVertical: espacio[2] },
  marca: { fontSize: 20, fontWeight: '700', color: color.marcaOscuro },
  lema: { fontSize: 12, color: color.textoSuave },
  pestanas: { position: 'absolute', bottom: 0, left: 0, right: 0, flexDirection: 'row', backgroundColor: color.superficie, borderTopWidth: 1, borderTopColor: color.borde },
  pestana: { flex: 1, minHeight: 56, alignItems: 'center', justifyContent: 'center' },
  textoPestana: { fontSize: 12, color: color.textoSuave },
  activa: { color: color.marcaOscuro, fontWeight: '700' },
})
