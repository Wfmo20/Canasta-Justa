import { Switch, Text, View } from 'react-native'
import { API, NOMBRES_TIENDAS } from '../api'
import { Boton, e, Tarjeta } from '../componentes'
import { color } from '../tema'

export default function Ajustes({ ajustes, setAjustes, onBorrar }) {
  const cambiarTienda = (t, activa) => {
    const tiendas = activa ? [...ajustes.tiendas, t] : ajustes.tiendas.filter((x) => x !== t)
    if (tiendas.length) setAjustes({ ...ajustes, tiendas })
  }
  return (
    <View>
      <Text style={e.h2}>Ajustes</Text>
      <Tarjeta>
        <Text style={e.titulo}>Tiendas a comparar</Text>
        {Object.entries(NOMBRES_TIENDAS).map(([t, nombre]) => (
          <View key={t} style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 48 }}>
            <Text style={e.texto}>{nombre}</Text>
            <Switch accessibilityLabel={`Comparar ${nombre}`} value={ajustes.tiendas.includes(t)} onValueChange={(v) => cambiarTienda(t, v)}
              trackColor={{ true: color.marca }} />
          </View>
        ))}
        <Text style={e.suave}>Lider no está: su sitio no permite la lectura automática.</Text>
      </Tarjeta>
      <Tarjeta>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 48 }}>
          <Text style={e.texto}>Tengo Jumbo Prime (despacho gratis)</Text>
          <Switch accessibilityLabel="Tengo Jumbo Prime" value={ajustes.jumboPrime} onValueChange={(v) => setAjustes({ ...ajustes, jumboPrime: v })}
            trackColor={{ true: color.marca }} />
        </View>
      </Tarjeta>
      <Tarjeta>
        <Text style={e.titulo}>Privacidad</Text>
        <Text style={e.suave}>Tu lista y tus ajustes quedan solo en este teléfono. La app nunca compra ni pide datos de pago.</Text>
        <Boton titulo="Borrar mis datos de este teléfono" tipo="secundario" onPress={onBorrar} />
      </Tarjeta>
      <Text style={e.suave}>Servidor: {API}</Text>
    </View>
  )
}
