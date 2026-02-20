import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      }
    },
    middleware: [
      (req, res, next) => {
        if (req.url === '/' || !req.url.includes('.')) {
          req.url = '/index.html';
        }
        next();
      }
    ]
  },
  build: {
    rollupOptions: {
      input: './index.html'
    }
  }
})