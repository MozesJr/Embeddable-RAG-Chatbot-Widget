<template>
  <div>
    <!-- Upload Card -->
    <div class="card upload-card">
      <h2>Upload Dokumen Baru</h2>
      <p class="hint">
        Format yang didukung: <code>.pdf</code>, <code>.txt</code>, <code>.md</code>.
        Jika nama file sama dengan dokumen yang sudah ada, dokumen lama akan otomatis di-replace.
      </p>

      <div
        class="dropzone"
        :class="{ 'dropzone-active': isDragging }"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="onDrop"
        @click="fileInput.click()"
      >
        <input
          ref="fileInput"
          type="file"
          accept=".pdf,.txt,.md,.markdown"
          style="display: none"
          @change="onFileSelected"
        />
        <div class="dropzone-icon">📤</div>
        <div class="dropzone-text">
          <strong>Klik untuk pilih file</strong> atau drag & drop di sini
        </div>
      </div>

      <div v-if="selectedFile" class="selected-file">
        <span>📄 {{ selectedFile.name }}</span>
        <button class="btn btn-primary" :disabled="isUploading" @click="handleUpload">
          {{ isUploading ? "Mengunggah..." : "Upload & Index" }}
        </button>
        <button class="btn btn-secondary" :disabled="isUploading" @click="selectedFile = null">
          Batal
        </button>
      </div>

      <div v-if="uploadError" class="alert alert-error">{{ uploadError }}</div>
      <div v-if="uploadSuccess" class="alert alert-success">{{ uploadSuccess }}</div>
    </div>

    <!-- Documents List -->
    <div class="card" style="margin-top: 20px">
      <div class="list-header">
        <h2>Dokumen Terindeks</h2>
        <button class="btn btn-secondary" @click="loadDocuments" :disabled="isLoading">
          🔄 Refresh
        </button>
      </div>

      <div v-if="loadError" class="alert alert-error">{{ loadError }}</div>

      <div v-if="isLoading && documents.length === 0" class="empty-state">
        <div class="empty-state-icon">⏳</div>
        <p>Memuat dokumen...</p>
      </div>

      <div v-else-if="documents.length === 0" class="empty-state">
        <div class="empty-state-icon">📭</div>
        <p>Belum ada dokumen yang di-index untuk tenant ini.</p>
      </div>

      <table v-else>
        <thead>
          <tr>
            <th>Judul Dokumen</th>
            <th>Nama File</th>
            <th>Jumlah Chunk</th>
            <th>Document ID</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="doc in documents" :key="doc.document_id">
            <td><strong>{{ doc.doc_title || "-" }}</strong></td>
            <td>{{ doc.source }}</td>
            <td><span class="badge">{{ doc.total_chunks ?? "-" }} chunks</span></td>
            <td><code class="doc-id">{{ doc.document_id }}</code></td>
            <td style="text-align: right">
              <button
                class="btn btn-danger"
                :disabled="deletingId === doc.document_id"
                @click="handleDelete(doc)"
              >
                {{ deletingId === doc.document_id ? "Menghapus..." : "🗑️ Hapus" }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from "vue";
import { useAppStore } from "../stores/app";
import { fetchDocuments, uploadDocument, deleteDocument } from "../services/api";

const appStore = useAppStore();

const documents = ref([]);
const isLoading = ref(false);
const loadError = ref("");

const fileInput = ref(null);
const selectedFile = ref(null);
const isDragging = ref(false);
const isUploading = ref(false);
const uploadError = ref("");
const uploadSuccess = ref("");
const deletingId = ref(null);

async function loadDocuments() {
  isLoading.value = true;
  loadError.value = "";
  try {
    const data = await fetchDocuments(appStore.tenantId);
    documents.value = data.documents;
  } catch (err) {
    loadError.value = err.message || "Gagal memuat daftar dokumen.";
  } finally {
    isLoading.value = false;
  }
}

function onFileSelected(event) {
  const file = event.target.files?.[0];
  if (file) {
    selectedFile.value = file;
    uploadError.value = "";
    uploadSuccess.value = "";
  }
}

function onDrop(event) {
  isDragging.value = false;
  const file = event.dataTransfer.files?.[0];
  if (file) {
    selectedFile.value = file;
    uploadError.value = "";
    uploadSuccess.value = "";
  }
}

async function handleUpload() {
  if (!selectedFile.value) return;

  isUploading.value = true;
  uploadError.value = "";
  uploadSuccess.value = "";

  try {
    const result = await uploadDocument(selectedFile.value, appStore.tenantId);
    uploadSuccess.value = `Dokumen "${result.source}" berhasil di-index (${result.chunk_count} chunks).`;
    selectedFile.value = null;
    if (fileInput.value) fileInput.value.value = "";
    await loadDocuments();
  } catch (err) {
    uploadError.value = err.message || "Gagal mengunggah dokumen.";
  } finally {
    isUploading.value = false;
  }
}

async function handleDelete(doc) {
  if (!confirm(`Hapus dokumen "${doc.doc_title || doc.source}"? Aksi ini tidak dapat dibatalkan.`)) {
    return;
  }

  deletingId.value = doc.document_id;
  try {
    await deleteDocument(doc.document_id);
    documents.value = documents.value.filter((d) => d.document_id !== doc.document_id);
  } catch (err) {
    loadError.value = err.message || "Gagal menghapus dokumen.";
  } finally {
    deletingId.value = null;
  }
}

onMounted(loadDocuments);
watch(() => appStore.tenantId, loadDocuments);
</script>

<style scoped>
.upload-card h2,
.list-header h2 {
  font-size: 15px;
  font-weight: 700;
  margin-bottom: 4px;
}

.hint {
  font-size: 12.5px;
  color: #64748b;
  margin-bottom: 16px;
}
.hint code {
  background: #f1f5f9;
  padding: 1px 5px;
  border-radius: 4px;
}

.dropzone {
  border: 2px dashed #cbd5e1;
  border-radius: 10px;
  padding: 32px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.dropzone:hover,
.dropzone-active {
  border-color: #2563eb;
  background: #eff6ff;
}
.dropzone-icon {
  font-size: 28px;
  margin-bottom: 8px;
}
.dropzone-text {
  font-size: 13px;
  color: #64748b;
}

.selected-file {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  flex-wrap: wrap;
}

.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.list-header h2 {
  margin-bottom: 0;
}

.doc-id {
  font-size: 11px;
  background: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
  color: #64748b;
}
</style>
