import { defineStore } from "pinia";

const TENANT_STORAGE_KEY = "rcw_admin_tenant_id";
const DEFAULT_TENANT_ID = import.meta.env.VITE_DEFAULT_TENANT_ID || "toko-maju-jaya";

export const useAppStore = defineStore("app", {
  state: () => ({
    tenantId: localStorage.getItem(TENANT_STORAGE_KEY) || DEFAULT_TENANT_ID,
  }),
  actions: {
    setTenantId(tenantId) {
      this.tenantId = tenantId;
      localStorage.setItem(TENANT_STORAGE_KEY, tenantId);
    },
  },
});
