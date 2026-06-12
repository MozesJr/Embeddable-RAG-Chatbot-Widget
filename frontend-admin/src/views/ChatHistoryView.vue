<template>
  <div class="history-layout">
    <!-- Session List -->
    <div class="card session-list-card">
      <div class="list-header">
        <h2>Sesi Chat</h2>
        <button class="btn btn-secondary" @click="loadSessions" :disabled="isLoadingSessions">
          🔄 Refresh
        </button>
      </div>

      <div v-if="sessionsError" class="alert alert-error">{{ sessionsError }}</div>

      <div v-if="isLoadingSessions && sessions.length === 0" class="empty-state">
        <div class="empty-state-icon">⏳</div>
        <p>Memuat sesi chat...</p>
      </div>

      <div v-else-if="sessions.length === 0" class="empty-state">
        <div class="empty-state-icon">💬</div>
        <p>Belum ada percakapan untuk tenant ini.</p>
      </div>

      <ul v-else class="session-list">
        <li
          v-for="session in sessions"
          :key="session.session_id"
          class="session-item"
          :class="{ 'session-item-active': session.session_id === selectedSessionId }"
          @click="selectSession(session.session_id)"
        >
          <div class="session-item-top">
            <span class="session-id">{{ shortId(session.session_id) }}</span>
            <span class="badge">{{ session.message_count }} pesan</span>
          </div>
          <div class="session-preview">
            <span class="session-role">{{ session.last_role === "user" ? "🧑 " : "🤖 " }}</span>
            {{ session.last_message }}
          </div>
          <div class="session-time">{{ formatDate(session.last_created_at) }}</div>
        </li>
      </ul>
    </div>

    <!-- Conversation Detail -->
    <div class="card detail-card">
      <div v-if="!selectedSessionId" class="empty-state">
        <div class="empty-state-icon">👈</div>
        <p>Pilih sesi chat di sebelah kiri untuk melihat detail percakapan.</p>
      </div>

      <template v-else>
        <div class="list-header">
          <h2>Detail Percakapan</h2>
          <code class="doc-id">{{ selectedSessionId }}</code>
        </div>

        <div v-if="detailError" class="alert alert-error">{{ detailError }}</div>

        <div v-if="isLoadingDetail" class="empty-state">
          <div class="empty-state-icon">⏳</div>
          <p>Memuat percakapan...</p>
        </div>

        <div v-else class="conversation">
          <div
            v-for="item in historyItems"
            :key="item.id"
            class="conv-row"
            :class="item.role === 'user' ? 'conv-row-user' : 'conv-row-assistant'"
          >
            <div class="conv-bubble" :class="item.role === 'user' ? 'conv-bubble-user' : 'conv-bubble-assistant'">
              <div class="conv-meta">
                <span>{{ item.role === "user" ? "🧑 Customer" : "🤖 Assistant" }}</span>
                <span>{{ formatDate(item.created_at) }}</span>
              </div>
              <div class="conv-text">{{ item.message }}</div>

              <div v-if="item.sources && item.sources.length" class="conv-sources">
                <span class="conv-sources-label">Sumber:</span>
                <span v-for="(src, idx) in item.sources" :key="idx" class="badge">
                  {{ src.doc_title || src.source }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAppStore } from "../stores/app";
import { fetchChatSessions, fetchChatHistory } from "../services/api";

const appStore = useAppStore();
const route = useRoute();
const router = useRouter();

const sessions = ref([]);
const isLoadingSessions = ref(false);
const sessionsError = ref("");

const selectedSessionId = ref(route.params.sessionId || null);
const historyItems = ref([]);
const isLoadingDetail = ref(false);
const detailError = ref("");

function shortId(id) {
  return id.length > 12 ? `${id.slice(0, 8)}...${id.slice(-4)}` : id;
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  return date.toLocaleString("id-ID", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function loadSessions() {
  isLoadingSessions.value = true;
  sessionsError.value = "";
  try {
    const data = await fetchChatSessions(appStore.tenantId);
    sessions.value = data.sessions;
  } catch (err) {
    sessionsError.value = err.message || "Gagal memuat daftar sesi chat.";
  } finally {
    isLoadingSessions.value = false;
  }
}

async function loadDetail(sessionId) {
  if (!sessionId) {
    historyItems.value = [];
    return;
  }

  isLoadingDetail.value = true;
  detailError.value = "";
  try {
    const data = await fetchChatHistory(sessionId, appStore.tenantId);
    historyItems.value = data.items;
  } catch (err) {
    detailError.value = err.message || "Gagal memuat detail percakapan.";
  } finally {
    isLoadingDetail.value = false;
  }
}

function selectSession(sessionId) {
  selectedSessionId.value = sessionId;
  router.push({ name: "chat-history-detail", params: { sessionId } });
}

onMounted(() => {
  loadSessions();
  if (selectedSessionId.value) loadDetail(selectedSessionId.value);
});

watch(() => appStore.tenantId, () => {
  loadSessions();
  selectedSessionId.value = null;
  historyItems.value = [];
});

watch(selectedSessionId, loadDetail);

watch(() => route.params.sessionId, (newId) => {
  if (newId && newId !== selectedSessionId.value) {
    selectedSessionId.value = newId;
  }
});
</script>

<style scoped>
.history-layout {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 20px;
  align-items: start;
}

@media (max-width: 900px) {
  .history-layout {
    grid-template-columns: 1fr;
  }
}

.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  gap: 12px;
}
.list-header h2 {
  font-size: 15px;
  font-weight: 700;
  margin-bottom: 0;
}

.session-list-card,
.detail-card {
  min-height: 400px;
}

.session-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 70vh;
  overflow-y: auto;
}

.session-item {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 10px 12px;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.session-item:hover {
  border-color: #93c5fd;
  background: #f8fafc;
}
.session-item-active {
  border-color: #2563eb;
  background: #eff6ff;
}

.session-item-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}
.session-id {
  font-family: monospace;
  font-size: 11px;
  color: #64748b;
}
.session-preview {
  font-size: 12.5px;
  color: #334155;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.4;
}
.session-role {
  margin-right: 2px;
}
.session-time {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 6px;
}

.doc-id {
  font-size: 11px;
  background: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
  color: #64748b;
}

.conversation {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 70vh;
  overflow-y: auto;
}

.conv-row {
  display: flex;
}
.conv-row-user {
  justify-content: flex-end;
}
.conv-row-assistant {
  justify-content: flex-start;
}

.conv-bubble {
  max-width: 80%;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 13px;
}
.conv-bubble-user {
  background: #eff6ff;
  border: 1px solid #dbeafe;
}
.conv-bubble-assistant {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
}

.conv-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #94a3b8;
  margin-bottom: 6px;
}

.conv-text {
  white-space: pre-wrap;
  line-height: 1.5;
  color: #1e293b;
}

.conv-sources {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.conv-sources-label {
  font-size: 11px;
  color: #94a3b8;
  font-weight: 600;
}
</style>
