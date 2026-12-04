/** Typed wrappers around every PROPINTEL AI backend endpoint. */
import { api } from "@/lib/api";
import type {
  AdminOverview,
  AdminUsersResponse,
  AnalyticsOverview,
  AuthResponse,
  CitiesResponse,
  CompareRequest,
  CompareResponse,
  DatasetRowsResponse,
  DatasetSummary,
  FilterOptions,
  HealthStatus,
  MessageResponse,
  ModelInfo,
  ModelMetricsPayload,
  PredictionListResponse,
  PredictionRecord,
  PredictionRequest,
  PredictionResponse,
  PriceDistributionResponse,
  UserPublic,
  ValidationResult,
} from "@/types";

export const healthApi = {
  get: async (): Promise<HealthStatus> => (await api.get("/health")).data,
};

export const authApi = {
  register: async (payload: { full_name: string; email: string; password: string }) =>
    (await api.post<AuthResponse>("/auth/register", payload)).data,
  login: async (payload: { email: string; password: string }) =>
    (await api.post<AuthResponse>("/auth/login", payload)).data,
  me: async (): Promise<UserPublic> => (await api.get("/auth/me")).data,
  updateProfile: async (payload: Record<string, unknown>): Promise<UserPublic> =>
    (await api.patch("/auth/profile", payload)).data,
  changePassword: async (payload: { current_password: string; new_password: string }) =>
    (await api.post<MessageResponse>("/auth/change-password", payload)).data,
  forgotPassword: async (payload: { email: string }) =>
    (await api.post<{ message: string; reset_token?: string; expires_in_minutes?: number; note?: string }>(
      "/auth/forgot-password",
      payload,
    )).data,
  resetPassword: async (payload: { email: string; reset_token: string; new_password: string }) =>
    (await api.post<MessageResponse>("/auth/reset-password", payload)).data,
  logout: async () => (await api.post<MessageResponse>("/auth/logout")).data,
};

export const predictionApi = {
  predict: async (payload: PredictionRequest): Promise<PredictionResponse> =>
    (await api.post("/predict", payload)).data,
  compare: async (payload: CompareRequest): Promise<CompareResponse> =>
    (await api.post("/compare", payload)).data,
  list: async (params: {
    page?: number;
    page_size?: number;
    city?: string;
    search?: string;
  }): Promise<PredictionListResponse> => (await api.get("/predictions", { params })).data,
  get: async (id: number): Promise<PredictionRecord> => (await api.get(`/predictions/${id}`)).data,
  remove: async (id: number): Promise<void> => {
    await api.delete(`/predictions/${id}`);
  },
  reportUrl: (id: number) => `${api.defaults.baseURL}/reports/prediction/${id}`,
  downloadReport: async (id: number): Promise<Blob> =>
    (await api.get(`/reports/prediction/${id}`, { responseType: "blob" })).data,
};

export const datasetApi = {
  rows: async (params: Record<string, unknown>): Promise<DatasetRowsResponse> =>
    (await api.get("/dataset", { params })).data,
  summary: async (): Promise<DatasetSummary> => (await api.get("/dataset/summary")).data,
  options: async (): Promise<FilterOptions> => (await api.get("/dataset/options")).data,
  validate: async (file: File, columnMapping?: Record<string, string>): Promise<ValidationResult> => {
    const form = new FormData();
    form.append("file", file);
    if (columnMapping) form.append("column_mapping", JSON.stringify(columnMapping));
    return (await api.post("/dataset/validate", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })).data;
  },
  upload: async (
    file: File,
    columnMapping?: Record<string, string>,
    activate = true,
  ): Promise<MessageResponse> => {
    const form = new FormData();
    form.append("file", file);
    form.append("activate", String(activate));
    if (columnMapping) form.append("column_mapping", JSON.stringify(columnMapping));
    return (await api.post("/dataset/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })).data;
  },
};

export const modelApi = {
  info: async (): Promise<ModelInfo> => (await api.get("/model/info")).data,
  metrics: async (): Promise<ModelMetricsPayload> => (await api.get("/model/metrics")).data,
  history: async (): Promise<{ versions: Record<string, unknown>[]; current_version: number | null }> =>
    (await api.get("/model/history")).data,
  features: async () => (await api.get("/model/features")).data,
  train: async (payload: {
    promote?: boolean;
    run_comparison?: boolean;
    regenerate_dataset?: boolean;
    rows?: number;
  }) => (await api.post("/model/train", payload)).data,
};

export const analyticsApi = {
  overview: async (): Promise<AnalyticsOverview> => (await api.get("/analytics/overview")).data,
  cities: async (): Promise<CitiesResponse> => (await api.get("/analytics/cities")).data,
  priceDistribution: async (): Promise<PriceDistributionResponse> =>
    (await api.get("/analytics/price-distribution")).data,
  mySummary: async () => (await api.get("/analytics/my-summary")).data,
};

export const adminApi = {
  users: async (params: { page?: number; page_size?: number; search?: string }): Promise<AdminUsersResponse> =>
    (await api.get("/admin/users", { params })).data,
  updateUser: async (id: number, payload: { role?: string; is_active?: boolean }) =>
    (await api.patch(`/admin/users/${id}`, payload)).data,
  overview: async (): Promise<AdminOverview> => (await api.get("/admin/overview")).data,
  auditLogs: async (params?: { limit?: number; action?: string }) =>
    (await api.get("/admin/audit-logs", { params })).data,
  auditActions: async (): Promise<{ actions: string[] }> => (await api.get("/admin/audit-actions")).data,
  userDetail: async (id: number) => (await api.get(`/admin/users/${id}`)).data,
};
