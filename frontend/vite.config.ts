import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { nodePolyfills } from '@blocksquaredev/vite-plugin-node-polyfills'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(), 
    nodePolyfills({ 
      include: ['buffer', 'stream', 'process'], 
      protocolImports: true 
    })
  ],
  server: {
    allowedHosts: ['tunes.madebystein.dev', 'music.madebystein.dev']
  },
  envDir: '../'
})
