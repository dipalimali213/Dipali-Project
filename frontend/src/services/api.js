import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 120000,
});

export const processDocument = (file, onUploadProgress) => {
  const formData = new FormData();
  formData.append("file", file);
  return api.post("/documents/process", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress,
  });
};

export const saveCorrections = (documentId, payload) =>
  api.put(`/documents/${documentId}/corrections`, payload);

export default api;
