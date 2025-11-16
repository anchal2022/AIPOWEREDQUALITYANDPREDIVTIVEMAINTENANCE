import axios from "axios";

// ================================
// BASE URL (LOCAL BACKEND)
// ================================
export const API_BASE = "http://127.0.0.1:5000";

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

// ================================
// 🔹 1. INSPECTION (AI + Blockchain + SC)
// ================================
export const runInspection = async (formData) => {
  return await axios.post(`${API_BASE}/inspect`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};

// ================================
// 🔹 2. YOLO PCB Defect Only
// ================================
export const detectPCBDefect = async (formData) => {
  return await axios.post(`${API_BASE}/detect_pcb_defect`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};

// ================================
// 🔹 3. Predictive Maintenance (UPDATED)
// ================================
// 🔥 Always call the EXACT Flask route `/predict_maintenance`
export const predictMaintenance = async (body) => {
  return await api.post("/predict_maintenance", body);
};

// ================================
// 🔹 4. Supply Chain – History
// ================================
export const getAssetHistory = async (assetId) => {
  return await api.get(`/assets/${assetId}`);
};

// ================================
// 🔹 5. Digital Twin
// ================================
export const getTwin = async (assetId) => {
  return await api.get(`/twin/${assetId}`);
};

// ================================
// 🔹 6. Full Blockchain
// ================================
export const getFullChain = async () => {
  return await api.get(`/blockchain`);
};

// ================================
// 🔹 7. Blockchain by asset
// ================================
export const getChainByAsset = async (assetId) => {
  return await api.get(`/blockchain/${assetId}`);
};

// ================================
// 🔹 8. Verify chain
// ================================
export const verifyChain = async () => {
  return await api.get(`/verify_blockchain`);
};

export default api;
