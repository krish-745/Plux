import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [
    {
      // DialKit's stylesheet pulls a font from Google. Funda makes no outside calls.
      name: 'funda-no-remote-css',
      enforce: 'pre',
      transform: (code, id) => (id.includes('dialkit') && id.includes('.css') ? code.replace(/@import url\([^)]*\);?/g, '') : undefined)
    },
    vue(),
    tailwindcss()
  ],
  // Le port est ici et pas seulement dans `.claude/launch.json` : c'est celui que
  // le README annonce, il doit donc valoir pour un `pnpm dev` nu.
  server: { port: 5190 },
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) }
  }
})
