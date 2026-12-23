import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// An object, because a plain address makes Vite change the Host header, and Django then refuses every form
const django = { target: process.env.DJANGO_URL ?? 'http://127.0.0.1:8000' };

export default defineConfig(({ command }) => ({
  // Django serves the built files under /static/
  base: command === 'build' ? '/static/' : '/',
  plugins: [react()],
  build: { outDir: '../portfolio/frontend_build', emptyOutDir: true },
  server: { proxy: { '/api': django, '/media': django, '/admin': django, '/static': django } },
}));
