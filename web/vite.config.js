import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

export default defineConfig(({ mode }) => {
  const offline = mode === 'offline'
  return {
    root: 'site',
    base: './',
    publicDir: offline ? false : 'public',
    plugins: offline ? [viteSingleFile()] : [],
    build: {
      outDir: offline ? '../../build/offline' : '../../build/pages',
      emptyOutDir: true,
      assetsInlineLimit: offline ? 10_000_000 : 0,
    },
  }
})
