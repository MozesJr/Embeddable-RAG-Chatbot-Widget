import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import cssInjectedByJsPlugin from "vite-plugin-css-injected-by-js";

// Build sebagai single standalone file (widget.js) yang bisa di-embed
// via <script src="widget.js" data-tenant-id="..." data-api-base="..."></script>
//
// - Output: dist/widget.js (IIFE, self-executing)
// - CSS di-inject otomatis ke dalam JS (cssCodeSplit: false) agar cukup 1 file.
export default defineConfig({
  plugins: [vue(), cssInjectedByJsPlugin()],
  define: {
    // Vue 3 feature flags (menghindari warning saat production build)
    __VUE_OPTIONS_API__: true,
    __VUE_PROD_DEVTOOLS__: false,
    __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false,
  },
  build: {
    cssCodeSplit: false,
    lib: {
      entry: "src/main.js",
      name: "RagChatbotWidget",
      formats: ["iife"],
      fileName: () => "widget.js",
    },
    rollupOptions: {
      output: {
        // Pastikan nama file output deterministik (tanpa hash)
        entryFileNames: "widget.js",
        assetFileNames: "[name][extname]",
      },
    },
  },
});
