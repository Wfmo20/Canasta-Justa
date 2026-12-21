# Canasta Justa: app móvil (Expo SDK 58)

Las mismas pantallas que la web (Mi lista, Resultado, Detalle, Asistente y Ajustes) sobre la misma API de
Cloud Run (`extra.apiUrl` en `app.json`). La app no guarda claves ni secretos: solo llama a la API pública.

| Función | Cómo |
|---|---|
| Lista desde una foto | `expo-image-picker` (cámara o galería) → se achica a 1280 px con `expo-image-manipulator` → `POST /api/foto-lista` → la persona revisa antes de usarla |
| Cotizar | `POST /api/cotizar` (en el teléfono sin streaming; la web sí lo usa) |
| Asistente | `POST /api/agente`, con botones Confirmar / Cancelar para guardar "lo de siempre" |
| Datos locales | `AsyncStorage`: lista, ajustes y un id de sesión aleatorio (`expo-crypto`) |

## Probar en el teléfono (Expo Go)
```bash
cd mobile
npm install
npx expo start        # escanea el QR con la app Expo Go (Android) o la cámara (iPhone)
```

## Generar el APK (EAS Build, gratis)
```bash
npx eas-cli login --device --non-interactive   # se aprueba con un código en expo.dev
npx eas-cli build -p android --profile preview  # perfil "preview" de eas.json: buildType apk
```
**APK (20-12-2026, con catálogo de 150 productos y aviso de límite):** https://expo.dev/artifacts/eas/57wjQej1vHBibhtQss13mnetaF89w93P-UHJIByy4MQ.apk
(build: https://expo.dev/accounts/wfmo/projects/canasta-justa/builds/a22ed693-edc6-42c7-a5f2-838dbaf55df5).
Para instalarlo, Android pide permitir "instalar apps de origen desconocido" para el navegador.

## Revisión
- `npx expo-doctor`: 20/20.
- El CI compila el bundle de Android en cada pull request (`npx expo export --platform android`).
- Íconos generados desde el logo con `backend/scripts/preparar_iconos_movil.py`.
