import { createRouter, createWebHistory } from "vue-router";

const routes = [
  {
    path: "/",
    redirect: "/documents",
  },
  {
    path: "/documents",
    name: "documents",
    component: () => import("../views/DocumentsView.vue"),
    meta: { title: "Kelola Dokumen" },
  },
  {
    path: "/chat-history",
    name: "chat-history",
    component: () => import("../views/ChatHistoryView.vue"),
    meta: { title: "Riwayat Chat" },
  },
  {
    path: "/chat-history/:sessionId",
    name: "chat-history-detail",
    component: () => import("../views/ChatHistoryView.vue"),
    meta: { title: "Riwayat Chat" },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
