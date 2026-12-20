import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

// En desarrollo, /api va al backend local (uv run uvicorn canasta.api:app --port 8000).
// En producción la web y la API viven en el mismo servicio de Cloud Run.
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['apple-touch-icon.png', 'favicon.png', 'lista-vacia.webp', 'portada.webp'],
      manifest: {
        name: 'Canasta Justa',
        short_name: 'Canasta Justa',
        description: 'Escribe tu lista del supermercado y descubre dónde sale más barata en Santiago.',
        lang: 'es-CL',
        start_url: '/',
        display: 'standalone',
        background_color: '#f7faf8',
        theme_color: '#15803d',
        icons: [
          { src: 'icono-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icono-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icono-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // La API nunca se guarda en caché: los precios siempre vienen del servidor
        navigateFallbackDenylist: [/^\/api/, /^\/docs/, /^\/openapi\.json/],
      },
    }),
  ],
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
