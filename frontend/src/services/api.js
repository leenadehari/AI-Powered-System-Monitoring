import axios from "axios";

export const api = axios.create({ baseURL: "/api/v1", timeout: 30000 });

export const getOverview = () => api.get("/system/overview");
export const getLatest = () => api.get("/metrics/latest");
export const getHistory = (hours = 1) => api.get("/metrics/history", { params: { hours } });
export const getProcesses = () => api.get("/system/processes");
export const getAnomalies = (params = {}) => api.get("/anomalies", { params });
export const getAlerts = (params = {}) => api.get("/alerts", { params });
export const acknowledgeAlert = (id) => api.patch(`/alerts/${id}/acknowledge`);
export const resolveAlert = (id) => api.patch(`/alerts/${id}/resolve`);
export const diagnose = (question, log_context = "") => api.post("/ai/diagnose", { question, log_context });
