import { defineConfig } from 'vite';

export default defineConfig({
  server: {
    fs: {
      allow: ['..'],
    },
    // @ts-ignore
    open: process.env.PLAYWRIGHT ? false : (process.env.VITE_OPEN || '/src/autk-plot/table-click.html'),
    cors: {
      origin: '*',
      allowedHeaders: 'Range, Content-Type, Authorization',
      exposedHeaders: 'Content-Range',
    },
  },
});
