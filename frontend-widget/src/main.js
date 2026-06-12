import { createApp } from "vue";
import ChatWidget from "./components/ChatWidget.vue";

/**
 * Embeddable RAG Chatbot Widget
 * ------------------------------
 * Cara embed di website manapun:
 *
 *   <script
 *     src="https://your-domain.com/widget.js"
 *     data-api-base="https://api.your-domain.com"
 *     data-tenant-id="toko-maju-jaya"
 *     data-title="Toko Elektronik Maju Jaya"
 *     data-subtitle="Biasanya membalas dalam beberapa detik"
 *     data-greeting="Halo! Ada yang bisa saya bantu?"
 *     data-primary-color="#2563eb"
 *     data-powered-by="Maju Jaya AI Assistant"
 *     defer
 *   ></script>
 *
 * Semua atribut data-* bersifat opsional kecuali data-api-base
 * dan data-tenant-id (jika tidak ada, akan menggunakan default).
 */

function getCurrentScript() {
  // document.currentScript hanya valid saat script sedang di-evaluasi (non-module, non-async-injected)
  if (document.currentScript) return document.currentScript;

  // Fallback: cari script tag terakhir yang mengandung "widget.js"
  const scripts = document.getElementsByTagName("script");
  for (let i = scripts.length - 1; i >= 0; i--) {
    if (scripts[i].src && scripts[i].src.includes("widget.js")) {
      return scripts[i];
    }
  }
  return null;
}

function readConfigFromScriptTag() {
  const script = getCurrentScript();
  const dataset = script ? script.dataset : {};

  const config = {};

  if (dataset.apiBase) config.apiBaseUrl = dataset.apiBase;
  if (dataset.tenantId) config.tenantId = dataset.tenantId;
  if (dataset.title) config.title = dataset.title;
  if (dataset.subtitle) config.subtitle = dataset.subtitle;
  if (dataset.greeting) config.greeting = dataset.greeting;
  if (dataset.placeholder) config.placeholder = dataset.placeholder;
  if (dataset.primaryColor) config.primaryColor = dataset.primaryColor;
  if (dataset.poweredBy) config.poweredByName = dataset.poweredBy;

  return config;
}

function mountWidget(userConfig = {}) {
  const config = { ...readConfigFromScriptTag(), ...userConfig };

  const container = document.createElement("div");
  container.id = "rag-chatbot-widget-root";
  document.body.appendChild(container);

  const app = createApp(ChatWidget, config);
  app.mount(container);

  return app;
}

// Auto-mount saat script di-load (default behaviour untuk embed via <script> tag)
if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => mountWidget());
  } else {
    mountWidget();
  }
}

// Expose juga secara global, untuk kontrol manual jika diperlukan, misal:
//   window.RagChatbotWidget.init({ apiBaseUrl: "...", tenantId: "..." })
if (typeof window !== "undefined") {
  window.RagChatbotWidget = { init: mountWidget };
}

export default { mountWidget };
