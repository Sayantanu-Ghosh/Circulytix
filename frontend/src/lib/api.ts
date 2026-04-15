/**
 * CircuLytix v2 — API Client
 * Axios-based client for communicating with FastAPI backend.
 */
import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Handle 401 responses
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (!window.location.pathname.startsWith("/auth")) {
        window.location.href = "/auth/login";
      }
    }
    return Promise.reject(error);
  }
);

// ── Auth ──────────────────────────────────────────────────────────
export const authAPI = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    api.post("/auth/register", data),
  login: (data: { email: string; password: string }) =>
    api.post("/auth/login", data),
  me: () => api.get("/auth/me"),
};

// ── Predictions ──────────────────────────────────────────────────
export interface PredictionInput {
  primary_content: number;
  secondary_content: number;
  transport_distance_km: number;
  production_efficiency: number;
  end_of_life_recycling: number;
}

export const predictAPI = {
  predict: (inputs: PredictionInput, functional_unit_kg: number = 1000) =>
    api.post("/predict", { inputs, functional_unit_kg }),
  modelInfo: () => api.get("/predict/model-info"),
};

// ── Monte Carlo ──────────────────────────────────────────────────
export const simulateAPI = {
  simulate: (
    inputs: Record<string, number>,
    functional_unit_kg: number = 1000,
    n_simulations: number = 1000,
    uncertainty_pct: number = 10
  ) =>
    api.post("/simulate", {
      inputs,
      functional_unit_kg,
      n_simulations,
      uncertainty_pct,
    }),
};

// ── MFA ──────────────────────────────────────────────────────────
export const mfaAPI = {
  getGraph: (params: Record<string, number>) =>
    api.get("/mfa/graph", { params }),
};

// ── Scenarios ────────────────────────────────────────────────────
export interface ScenarioInput {
  name: string;
  primary_content: number;
  secondary_content: number;
  transport_distance_km: number;
  production_efficiency: number;
  end_of_life_recycling: number;
  functional_unit_kg: number;
}

export const scenariosAPI = {
  compare: (scenarios: ScenarioInput[], criteria_weights?: Record<string, number>) =>
    api.post("/scenarios/compare", { scenarios, criteria_weights }),
};

// ── History ──────────────────────────────────────────────────────
export const historyAPI = {
  list: (page: number = 1, per_page: number = 20) =>
    api.get("/history", { params: { page, per_page } }),
  get: (id: string) => api.get(`/history/${id}`),
  delete: (id: string) => api.delete(`/history/${id}`),
};

export default api;
