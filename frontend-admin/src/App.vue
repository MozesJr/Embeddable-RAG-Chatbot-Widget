<template>
  <div class="layout">
    <Sidebar />
    <main class="main-content">
      <header class="page-header">
        <h1>{{ pageTitle }}</h1>
      </header>
      <div class="page-body">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import Sidebar from "./components/Sidebar.vue";

const route = useRoute();
const pageTitle = computed(() => route.meta?.title || "Admin Panel");
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
  background: #f1f5f9;
}

.main-content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.page-header {
  padding: 24px 32px;
  border-bottom: 1px solid #e2e8f0;
  background: #fff;
}
.page-header h1 {
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
}

.page-body {
  flex: 1;
  padding: 24px 32px;
}
</style>
