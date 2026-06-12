<template>
  <div class="rcw-root">
    <!-- Chat Window -->
    <transition name="rcw-fade">
      <div v-if="isOpen" class="rcw-window">
        <!-- Header -->
        <div class="rcw-header" :style="{ background: primaryColor }">
          <div class="rcw-header-info">
            <div class="rcw-avatar">💬</div>
            <div>
              <div class="rcw-title">{{ title }}</div>
              <div class="rcw-subtitle">{{ subtitle }}</div>
            </div>
          </div>
          <button class="rcw-close-btn" @click="toggleOpen" aria-label="Tutup chat">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M18 6L6 18M6 6l12 12" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </div>

        <!-- Messages -->
        <div ref="messagesContainer" class="rcw-messages">
          <div
            v-for="(msg, idx) in messages"
            :key="idx"
            class="rcw-message-row"
            :class="msg.role === 'user' ? 'rcw-row-user' : 'rcw-row-assistant'"
          >
            <div class="rcw-bubble" :class="msg.role === 'user' ? 'rcw-bubble-user' : 'rcw-bubble-assistant'"
                 :style="msg.role === 'user' ? { background: primaryColor } : {}">
              <div class="rcw-bubble-text" v-text="msg.content"></div>

              <!-- Source Citations -->
              <div v-if="msg.sources && msg.sources.length" class="rcw-sources">
                <div class="rcw-sources-label">Sumber:</div>
                <div
                  v-for="(src, sIdx) in msg.sources"
                  :key="sIdx"
                  class="rcw-source-chip"
                  :title="src.snippet"
                >
                  📄 {{ src.doc_title || src.source }}
                </div>
              </div>
            </div>
          </div>

          <!-- Typing indicator -->
          <div v-if="isLoading" class="rcw-message-row rcw-row-assistant">
            <div class="rcw-bubble rcw-bubble-assistant rcw-typing">
              <span class="rcw-dot"></span>
              <span class="rcw-dot"></span>
              <span class="rcw-dot"></span>
            </div>
          </div>

          <!-- Error -->
          <div v-if="errorMessage" class="rcw-error-banner">
            {{ errorMessage }}
          </div>
        </div>

        <!-- Input -->
        <form class="rcw-input-area" @submit.prevent="sendMessage">
          <input
            v-model="inputText"
            type="text"
            class="rcw-input"
            :placeholder="placeholder"
            :disabled="isLoading"
            autocomplete="off"
          />
          <button
            type="submit"
            class="rcw-send-btn"
            :style="{ background: primaryColor }"
            :disabled="isLoading || !inputText.trim()"
            aria-label="Kirim pesan"
          >
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </form>

        <div class="rcw-powered-by">
          Powered by <strong>{{ poweredByName }}</strong>
        </div>
      </div>
    </transition>

    <!-- Floating Bubble Button -->
    <button
      class="rcw-bubble-btn"
      :style="{ background: primaryColor }"
      @click="toggleOpen"
      :aria-label="isOpen ? 'Tutup chat' : 'Buka chat'"
    >
      <svg v-if="!isOpen" viewBox="0 0 24 24" width="28" height="28" fill="currentColor">
        <path d="M12 2C6.48 2 2 6.48 2 12c0 1.85.5 3.58 1.38 5.07L2.05 21.5a.5.5 0 00.62.62l4.43-1.33A9.96 9.96 0 0012 22c5.52 0 10-4.48 10-10S17.52 2 12 2z" />
      </svg>
      <svg v-else viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M18 6L6 18M6 6l12 12" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <span v-if="!isOpen && unreadDot" class="rcw-unread-dot"></span>
    </button>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from "vue";

const props = defineProps({
  apiBaseUrl: {
    type: String,
    default: "http://localhost:8000",
  },
  tenantId: {
    type: String,
    default: "default",
  },
  title: {
    type: String,
    default: "Toko Elektronik Maju Jaya",
  },
  subtitle: {
    type: String,
    default: "Biasanya membalas dalam beberapa detik",
  },
  greeting: {
    type: String,
    default:
      "Halo! 👋 Selamat datang di Toko Elektronik Maju Jaya. Ada yang bisa saya bantu? Anda bisa bertanya tentang produk, harga, garansi, pengiriman, dan lainnya.",
  },
  placeholder: {
    type: String,
    default: "Tulis pesan Anda...",
  },
  primaryColor: {
    type: String,
    default: "#2563eb",
  },
  poweredByName: {
    type: String,
    default: "RAG Chatbot Widget",
  },
});

const STORAGE_KEY = `rcw_session_${props.tenantId}`;

const isOpen = ref(false);
const isLoading = ref(false);
const inputText = ref("");
const errorMessage = ref("");
const unreadDot = ref(false);
const messagesContainer = ref(null);
const sessionId = ref(null);

const messages = ref([
  {
    role: "assistant",
    content: props.greeting,
    sources: [],
  },
]);

onMounted(() => {
  // Restore session_id dari localStorage agar history tetap nyambung
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved) sessionId.value = saved;
  } catch (e) {
    // localStorage tidak tersedia (private mode dsb), abaikan
  }
});

function toggleOpen() {
  isOpen.value = !isOpen.value;
  if (isOpen.value) {
    unreadDot.value = false;
    scrollToBottom();
  }
}

function scrollToBottom() {
  nextTick(() => {
    const el = messagesContainer.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

watch(messages, scrollToBottom, { deep: true });

async function sendMessage() {
  const text = inputText.value.trim();
  if (!text || isLoading.value) return;

  errorMessage.value = "";
  messages.value.push({ role: "user", content: text, sources: [] });
  inputText.value = "";
  isLoading.value = true;
  scrollToBottom();

  try {
    const res = await fetch(`${props.apiBaseUrl}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        tenant_id: props.tenantId,
        session_id: sessionId.value,
      }),
    });

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || `Server merespons dengan status ${res.status}`);
    }

    const data = await res.json();

    // Simpan session_id untuk percakapan selanjutnya
    if (data.session_id) {
      sessionId.value = data.session_id;
      try {
        window.localStorage.setItem(STORAGE_KEY, data.session_id);
      } catch (e) {
        /* ignore */
      }
    }

    messages.value.push({
      role: "assistant",
      content: data.answer,
      sources: data.sources || [],
    });

    if (!isOpen.value) unreadDot.value = true;
  } catch (err) {
    errorMessage.value =
      "Maaf, terjadi kendala saat menghubungi server. Silakan coba lagi sebentar, atau hubungi CS kami langsung.";
    console.error("[RAG Chatbot Widget] Error:", err);
  } finally {
    isLoading.value = false;
    scrollToBottom();
  }
}
</script>

<style scoped>
.rcw-root {
  --rcw-radius: 16px;
  --rcw-font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 999999;
  font-family: var(--rcw-font);
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

/* Floating bubble button */
.rcw-bubble-btn {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  border: none;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  position: relative;
  margin-top: 12px;
}
.rcw-bubble-btn:hover {
  transform: scale(1.06);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
}
.rcw-bubble-btn:active {
  transform: scale(0.98);
}

.rcw-unread-dot {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 12px;
  height: 12px;
  background: #ef4444;
  border: 2px solid #fff;
  border-radius: 50%;
}

/* Chat window */
.rcw-window {
  width: 360px;
  max-width: calc(100vw - 32px);
  height: 520px;
  max-height: calc(100vh - 120px);
  background: #fff;
  border-radius: var(--rcw-radius);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.18);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.rcw-fade-enter-active,
.rcw-fade-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.rcw-fade-enter-from,
.rcw-fade-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.98);
}

/* Header */
.rcw-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  color: #fff;
  flex-shrink: 0;
}
.rcw-header-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.rcw-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}
.rcw-title {
  font-weight: 600;
  font-size: 14px;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rcw-subtitle {
  font-size: 12px;
  opacity: 0.85;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rcw-close-btn {
  background: transparent;
  border: none;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 4px;
  opacity: 0.85;
  flex-shrink: 0;
}
.rcw-close-btn:hover {
  opacity: 1;
}

/* Messages */
.rcw-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  background: #f7f8fa;
}

.rcw-message-row {
  display: flex;
}
.rcw-row-user {
  justify-content: flex-end;
}
.rcw-row-assistant {
  justify-content: flex-start;
}

.rcw-bubble {
  max-width: 82%;
  padding: 10px 14px;
  border-radius: 14px;
  font-size: 13.5px;
  line-height: 1.5;
}
.rcw-bubble-user {
  color: #fff;
  border-bottom-right-radius: 4px;
}
.rcw-bubble-assistant {
  background: #fff;
  color: #1f2937;
  border: 1px solid #e5e7eb;
  border-bottom-left-radius: 4px;
}
.rcw-bubble-text {
  white-space: pre-wrap;
  word-break: break-word;
}

/* Source citations */
.rcw-sources {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #eef0f2;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.rcw-sources-label {
  font-size: 11px;
  color: #9ca3af;
  font-weight: 600;
  margin-right: 2px;
}
.rcw-source-chip {
  font-size: 11px;
  background: #eef2ff;
  color: #4338ca;
  padding: 3px 8px;
  border-radius: 999px;
  cursor: default;
  white-space: nowrap;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Typing indicator */
.rcw-typing {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 12px 14px;
}
.rcw-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9ca3af;
  animation: rcw-blink 1.2s infinite ease-in-out both;
}
.rcw-dot:nth-child(2) {
  animation-delay: 0.15s;
}
.rcw-dot:nth-child(3) {
  animation-delay: 0.3s;
}
@keyframes rcw-blink {
  0%, 80%, 100% { opacity: 0.25; transform: scale(0.85); }
  40% { opacity: 1; transform: scale(1); }
}

/* Error */
.rcw-error-banner {
  font-size: 12px;
  color: #b91c1c;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 10px;
  padding: 8px 12px;
}

/* Input area */
.rcw-input-area {
  display: flex;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid #e5e7eb;
  background: #fff;
  flex-shrink: 0;
}
.rcw-input {
  flex: 1;
  border: 1px solid #e5e7eb;
  border-radius: 999px;
  padding: 10px 16px;
  font-size: 13.5px;
  outline: none;
  font-family: inherit;
  color: #1f2937;
  background: #f9fafb;
}
.rcw-input:focus {
  border-color: #9ca3af;
}
.rcw-input:disabled {
  opacity: 0.6;
}
.rcw-send-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: none;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
  transition: opacity 0.15s ease;
}
.rcw-send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Powered by */
.rcw-powered-by {
  text-align: center;
  font-size: 10px;
  color: #9ca3af;
  padding: 6px 0 10px;
  background: #fff;
  flex-shrink: 0;
}

/* Mobile responsiveness */
@media (max-width: 480px) {
  .rcw-root {
    bottom: 12px;
    right: 12px;
  }
  .rcw-window {
    width: calc(100vw - 24px);
    height: calc(100vh - 100px);
  }
}
</style>
