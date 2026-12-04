import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

const backend = 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    allowedHosts: true, // 内网穿透分享: 放行 serveo 等外域 Host
    proxy: {
      '/sessions': backend,
      '/suggestions': backend,
      '/export': backend,
      '/import': backend,
      '/meta': backend,
      '/tables': backend,
    },
  },
});
