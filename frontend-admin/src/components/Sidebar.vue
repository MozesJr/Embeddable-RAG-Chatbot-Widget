<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="sidebar-logo">🤖</div>
      <div>
        <div class="sidebar-title">RAG Chatbot</div>
        <div class="sidebar-subtitle">Admin Panel</div>
      </div>
    </div>

    <nav class="sidebar-nav">
      <RouterLink to="/documents" class="sidebar-link" active-class="sidebar-link-active">
        <span class="sidebar-icon">📄</span>
        <span>Kelola Dokumen</span>
      </RouterLink>
      <RouterLink to="/chat-history" class="sidebar-link" active-class="sidebar-link-active">
        <span class="sidebar-icon">💬</span>
        <span>Riwayat Chat</span>
      </RouterLink>
    </nav>

    <div class="sidebar-footer">
      <label class="sidebar-tenant-label">Tenant ID</label>
      <input
        class="sidebar-tenant-input"
        :value="appStore.tenantId"
        @change="onTenantChange"
        placeholder="tenant-id"
      />
    </div>
  </aside>
</template>

<script setup>
import { useAppStore } from "../stores/app";

const appStore = useAppStore();

function onTenantChange(event) {
  const value = event.target.value.trim();
  if (value) appStore.setTenantId(value);
}
</script>

<style scoped>
.sidebar {
  width: 240px;
  flex-shrink: 0;
  background: #1e293b;
  color: #e2e8f0;
  display: flex;
  flex-direction: column;
  height: 100vh;
  position: sticky;
  top: 0;
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 16px;
  border-bottom: 1px solid #334155;
}
.sidebar-logo {
  width: 36px;
  height: 36px;
  background: #2563eb;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}
.sidebar-title {
  font-weight: 600;
  font-size: 14px;
}
.sidebar-subtitle {
  font-size: 11px;
  color: #94a3b8;
}

.sidebar-nav {
  flex: 1;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.sidebar-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  color: #cbd5e1;
  text-decoration: none;
  font-size: 13.5px;
  transition: background 0.15s ease, color 0.15s ease;
}
.sidebar-link:hover {
  background: #334155;
  color: #fff;
}
.sidebar-link-active {
  background: #2563eb;
  color: #fff;
}
.sidebar-icon {
  font-size: 16px;
  width: 20px;
  text-align: center;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #334155;
}
.sidebar-tenant-label {
  display: block;
  font-size: 11px;
  color: #94a3b8;
  margin-bottom: 6px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.sidebar-tenant-input {
  width: 100%;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px solid #475569;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 12.5px;
  outline: none;
}
.sidebar-tenant-input:focus {
  border-color: #2563eb;
}
</style>
