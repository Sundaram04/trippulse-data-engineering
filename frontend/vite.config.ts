import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  base: './',
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/zrender/')) return 'chart-renderer';
        },
      },
    },
  },
  test: {
    include: ['tests/unit/**/*.test.ts'],
    coverage: {
      include: ['src/data/analytics.ts'],
      reporter: ['text', 'json-summary', 'html'],
    },
  },
});
