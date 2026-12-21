import { ImageManipulator, SaveFormat } from 'expo-image-manipulator'
import * as ImagePicker from 'expo-image-picker'
import { useState } from 'react'
import { Image, Text, TextInput, View } from 'react-native'
import { leerFoto } from '../api'
import { Boton, e, Tarjeta } from '../componentes'
import { LISTA_EJEMPLO } from '../ejemplo'
import { color, espacio, radio } from '../tema'

const MAXIMO = 4000

// Achica la foto a 1280 px de ancho como máximo y la devuelve en base64 (JPEG)
async function prepararFoto(asset) {
  const ctx = ImageManipulator.manipulate(asset.uri)
  if (asset.width > 1280) ctx.resize({ width: 1280 })
  const imagen = await ctx.renderAsync()
  const r = await imagen.saveAsync({ base64: true, format: SaveFormat.JPEG, compress: 0.8 })
  return r.base64
}

export default function MiLista({ texto, setTexto, onCotizar, cotizando }) {
  const [foto, setFoto] = useState({ estado: 'inicio' }) // inicio | leyendo | revisar | error
  const productos = texto.split('\n').filter((l) => l.trim()).length
  // Mismo límite que el servidor (backend/canasta/api.py): 4.000 caracteres, unos 150 a 250 productos
  const largo = texto.length
  const demasiado = largo > MAXIMO

  async function sacarFoto(desdeGaleria) {
    const permiso = desdeGaleria ? await ImagePicker.requestMediaLibraryPermissionsAsync()
      : await ImagePicker.requestCameraPermissionsAsync()
    if (!permiso.granted) {
      setFoto({ estado: 'error', error: 'Sin permiso no podemos leer la foto. Puedes darlo en Ajustes del teléfono.' })
      return
    }
    const opciones = { mediaTypes: ['images'], quality: 0.9 }
    const r = desdeGaleria ? await ImagePicker.launchImageLibraryAsync(opciones) : await ImagePicker.launchCameraAsync(opciones)
    if (r.canceled) return
    setFoto({ estado: 'leyendo' })
    let base64
    try {
      base64 = await prepararFoto(r.assets[0])
    } catch (err) {
      console.warn('No se pudo preparar la foto', err)
      setFoto({ estado: 'error', error: 'No pudimos procesar la foto en el teléfono. Prueba con otra foto o escribe la lista.' })
      return
    }
    try {
      const leido = await leerFoto(base64)
      if (!leido.items.length) throw new Error('No encontramos productos en la foto. Prueba con más luz o más cerca.')
      setFoto({ estado: 'revisar', leido })
    } catch (err) {
      setFoto({ estado: 'error', error: err.message })
    }
  }

  function usar(reemplazar) {
    const nuevo = foto.leido.texto
    setTexto(reemplazar || !texto.trim() ? nuevo : `${texto.trim()}\n${nuevo}`)
    setFoto({ estado: 'inicio' })
  }

  return (
    <View>
      <Text style={e.h2}>Mi lista</Text>
      <Text style={e.suave}>Un producto por línea. Cantidad al inicio: «6 leche entera 1 L». Para exigir una marca,
        empieza con «!»: «!queso chanco colun».</Text>

      {foto.estado === 'revisar' ? (
        <Tarjeta estilo={{ borderLeftWidth: 4, borderLeftColor: color.marca, marginTop: espacio[3] }}>
          <Text style={e.titulo}>Esto leímos en tu foto</Text>
          {foto.leido.texto.split('\n').map((l) => <Text key={l} style={e.texto}>• {l}</Text>)}
          {foto.leido.no_entendido.length > 0 && <Text style={e.suave}>No lo agregamos: {foto.leido.no_entendido.join(', ')}</Text>}
          <Boton titulo={texto.trim() ? 'Agregar a mi lista' : 'Usar esta lista'} onPress={() => usar(false)} />
          {texto.trim() ? <Boton titulo="Reemplazar mi lista" tipo="secundario" onPress={() => usar(true)} /> : null}
          <Boton titulo="Descartar" tipo="texto" onPress={() => setFoto({ estado: 'inicio' })} />
        </Tarjeta>
      ) : (
        <View style={{ flexDirection: 'row', gap: espacio[2], marginTop: espacio[3] }}>
          <View style={{ flex: 1 }}><Boton titulo="Sacar foto a mi lista" tipo="secundario" cargando={foto.estado === 'leyendo'} onPress={() => sacarFoto(false)} /></View>
          <View style={{ flex: 1 }}><Boton titulo="Elegir de la galería" tipo="secundario" deshabilitado={foto.estado === 'leyendo'} onPress={() => sacarFoto(true)} /></View>
        </View>
      )}
      {foto.estado === 'error' && <Text style={e.error} accessibilityRole="alert">{foto.error}</Text>}

      <TextInput accessibilityLabel="Lista de compras" multiline value={texto} onChangeText={setTexto}
        placeholder={'aceite maravilla 1 L\n6 leche entera 1 L\npapa malla 2 kg\nketchup'} placeholderTextColor={color.textoSuave}
        scrollEnabled
        style={{ minHeight: 200, maxHeight: 300, backgroundColor: color.superficie, borderColor: color.borde, borderWidth: 1, borderRadius: radio,
          padding: espacio[3], fontSize: 16, textAlignVertical: 'top', marginVertical: espacio[3], color: color.texto }} />

      {productos === 0 ? (
        <Tarjeta estilo={{ alignItems: 'center' }}>
          <Image source={require('../../assets/lista-vacia.png')} style={{ width: 140, height: 140 }} accessibilityIgnoresInvertColors />
          <Text style={[e.texto, { textAlign: 'center', marginVertical: espacio[2] }]}>Tu lista está vacía. Escríbela, sácale una foto o prueba con una de ejemplo.</Text>
          <Boton titulo="Cargar lista de ejemplo (40 productos)" tipo="secundario" onPress={() => setTexto(LISTA_EJEMPLO)} />
        </Tarjeta>
      ) : (
        <Text style={demasiado ? e.error : e.suave} accessibilityLiveRegion="polite">
          {productos} {productos === 1 ? 'producto' : 'productos'}
          {largo > MAXIMO * 0.75 ? ` · ${largo.toLocaleString('es-CL')} de ${MAXIMO.toLocaleString('es-CL')} caracteres` : ''}
          {demasiado ? '. La lista es demasiado larga: divídela en dos cotizaciones.' : ''}
        </Text>
      )}

      <Boton titulo={cotizando ? 'Cotizando…' : 'Cotizar'} cargando={cotizando} deshabilitado={productos === 0 || demasiado} onPress={onCotizar} />
      {productos > 0 && <Boton titulo="Borrar lista" tipo="texto" onPress={() => setTexto('')} />}
    </View>
  )
}
