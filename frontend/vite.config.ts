import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import { VitePWA } from "vite-plugin-pwa";
import path from "path";
import { componentTagger } from "lovable-tagger";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  server: {
    host: "::",
    port: 8080,
  },
  plugins: [
    react(),
    mode === "development" && componentTagger(),
    // Torna o sistema instalável pelo navegador (PWA).
    VitePWA({
      // Avisa o usuário antes de trocar de versão, para não perder um formulário em edição.
      registerType: "prompt",
      includeAssets: ["favicon.svg", "favicon.ico", "apple-touch-icon-180x180.png"],
      manifest: {
        name: "Bernal Hortifruti - Sistema de Gestão",
        short_name: "Bernal",
        description: "Gestão de fretes, cargas, embalagens e frota da Bernal Hortifruti",
        lang: "pt-BR",
        start_url: "/",
        scope: "/",
        display: "standalone",
        theme_color: "#1d4ed8",
        background_color: "#ffffff",
        icons: [
          { src: "pwa-192x192.png", sizes: "192x192", type: "image/png" },
          { src: "pwa-512x512.png", sizes: "512x512", type: "image/png" },
          { src: "maskable-icon-512x512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // Só os arquivos do próprio app ficam em cache; respostas da API nunca são guardadas
        // (dados financeiros e de sessão precisam vir sempre do servidor).
        globPatterns: ["**/*.{js,css,html,svg,png,ico,woff2}"],
        // env-config.js é gerado na subida do container com a URL da API: não pode ficar congelado no cache.
        globIgnores: ["**/env-config.js"],
        navigateFallback: "/index.html",
        navigateFallbackDenylist: [/^\/api\//, /^\/health$/],
        cleanupOutdatedCaches: true,
      },
      devOptions: {
        // Service worker só no build; no `vite` de desenvolvimento ele atrapalharia o hot reload.
        enabled: false,
      },
    }),
  ].filter(Boolean),
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
}));
