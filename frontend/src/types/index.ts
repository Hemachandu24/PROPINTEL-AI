/**
 * Shared API types. These mirror the Pydantic schemas exposed by the FastAPI
 * backend (see backend/app/schemas). Keep them in sync.
 */

export type Role = "admin" | "user";

export interface UserPublic {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
  phone: string | null;
  city: string | null;
  bio: string | null;
  avatar_url: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserPublic;
}

export interface MessageResponse {
  message: string;
  detail?: string | null;
}

export interface PropertyFeatures {
  city: string;
  locality?: string | null;
  property_type?: string | null;
  area_sqft: number;
  bedrooms?: number | null;
  bathrooms?: number | null;
  balconies?: number | null;
  age_years?: number | null;
  furnishing_status?: string | null;
  parking?: number | null;
}

export interface PredictionRequest extends PropertyFeatures {
  save?: boolean;
}

export interface ModelSummary {
  name: string;
  estimator?: string | null;
  version?: number | null;
  trained_at?: string | null;
  r2?: number | null;
  rmse?: number | null;
  mae?: number | null;
}

export interface PredictionResponse {
  prediction_id: number | null;
  predicted_price_inr: number;
  predicted_price_formatted: string;
  price_per_sqft_inr: number | null;
  price_per_sqft_formatted: string | null;
  input_features: Record<string, unknown>;
  model: ModelSummary;
  metrics: Record<string, number>;
  data_source: string;
  predicted_at: string;
  disclaimer: string;
}

export interface CompareItem extends PropertyFeatures {
  label?: string | null;
}

export interface CompareRequest {
  properties: CompareItem[];
}

export interface CompareResultItem {
  label: string | null;
  features: PropertyFeatures;
  predicted_price_inr: number;
  predicted_price_formatted: string;
  price_per_sqft_inr: number | null;
  price_per_sqft_formatted: string | null;
  is_cheapest?: boolean;
  is_most_expansive?: boolean;
}

export interface CompareResponse {
  results: CompareResultItem[];
  cheapest?: { label: string | null; predicted_price_inr: number } | null;
  most_expensive?: { label: string | null; predicted_price_inr: number } | null;
  average_price_inr?: number | null;
  spread_inr?: number | null;
  model: ModelSummary;
  disclaimer: string;
}

export interface PredictionRecord {
  id: number;
  city: string;
  locality: string | null;
  property_type: string | null;
  area_sqft: number;
  bedrooms: number | null;
  bathrooms: number | null;
  balconies: number | null;
  age_years: number | null;
  furnishing_status: string | null;
  parking: number | null;
  predicted_price_inr: number;
  price_per_sqft_inr: number | null;
  model_name: string;
  model_version_label: string | null;
  created_at: string;
}

export interface PredictionListResponse {
  items: PredictionRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DatasetInfo {
  filename?: string;
  source_tag?: string;
  source_label?: string;
  description?: string;
  records_final?: number;
  records_generated?: number;
  created_at?: string;
  version?: number;
  column_mapping?: Record<string, string>;
  [key: string]: unknown;
}

export interface DatasetColumn {
  name: string;
  dtype: string;
  non_null: number;
  missing: number;
  missing_pct: number;
  unique: number;
  is_target: boolean;
  is_feature: boolean;
}

export interface CleaningReport {
  rows_input: number;
  rows_output: number;
  duplicates_removed: number;
  outliers_removed: number;
  missing_values_filled?: Record<string, number>;
  [key: string]: unknown;
}

export interface DatasetSummary {
  info: DatasetInfo;
  cleaning_report: CleaningReport;
  total_records: number;
  total_columns: number;
  duplicate_rows: number;
  missing_cells_total: number;
  columns: DatasetColumn[];
  target: { name: string; min: number | null; max: number | null; mean: number | null; median: number | null };
  area: { min: number | null; max: number | null; mean: number | null };
  cities: string[];
  localities_by_city: Record<string, string[]>;
  property_types: string[];
}

export interface DatasetRowsResponse {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  rows: Record<string, unknown>[];
}

export interface FilterOptions {
  cities: string[];
  localities_by_city: Record<string, string[]>;
  property_types: string[];
  furnishing_status: string[];
  source_label?: string;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  column_mapping: Record<string, string>;
  detected_columns: string[];
  preview?: Record<string, unknown>[];
}

export interface ModelMetricsPayload {
  version: number;
  algorithm: string;
  metrics: Record<string, number>;
  cross_validation: {
    folds?: number;
    r2_scores?: number[];
    r2_mean?: number;
    r2_std?: number;
    rmse_mean?: number;
    rmse_std?: number;
  };
  comparison: ComparisonRow[];
  intercept: number | null;
  coefficients: CoefficientRow[];
  residuals: ResidualRow[];
  numeric_features: string[];
  categorical_features: string[];
  notes: string[];
}

export interface ComparisonRow {
  model: string;
  is_primary: boolean;
  mae: number;
  mse: number;
  rmse: number;
  r2: number;
}

export interface CoefficientRow {
  feature: string;
  coefficient: number;
  direction: string;
}

export interface ResidualRow {
  actual: number;
  predicted: number;
  residual: number;
}

export interface ModelInfo {
  model_available: boolean;
  algorithm?: string;
  estimator?: string;
  version?: number;
  trained_at?: string;
  training_duration_seconds?: number;
  n_samples?: number;
  n_train?: number;
  n_test?: number;
  numeric_features?: string[];
  categorical_features?: string[];
  target?: string;
  metrics?: Record<string, number>;
  dataset_version?: number;
  dataset_source_label?: string;
  dataset_filename?: string;
  triggered_by?: string;
  versions?: Record<string, unknown>[];
  current_version?: number;
  message?: string;
}

export interface AnalyticsOverview {
  dataset: {
    total_records: number;
    source_label?: string;
    source_tag?: string;
    filename?: string;
  };
  prices: {
    average_price_inr: number | null;
    average_price_formatted: string | null;
    median_price_inr: number | null;
    min_price_inr: number | null;
    max_price_inr: number | null;
    average_price_per_sqft_inr: number | null;
  };
  model: {
    algorithm: string;
    version?: number | null;
    trained_at?: string | null;
    metrics: Record<string, number>;
    available: boolean;
  };
  cities_count: number;
  localities_count: number;
  predictions?: {
    total_predictions: number;
    my_predictions: number;
    recent: {
      id: number;
      city: string;
      locality: string | null;
      area_sqft: number;
      predicted_price_inr: number;
      predicted_price_formatted: string;
      created_at: string | null;
    }[];
  };
  users?: { total_users: number };
}

export interface CityAnalytics {
  city: string;
  count: number;
  avg_price_inr: number;
  avg_price_formatted: string;
  median_price_inr: number;
  min_price_inr: number;
  max_price_inr: number;
  avg_price_per_sqft_inr: number;
  avg_area_sqft: number;
}

export interface LocalityAnalytics {
  city: string;
  locality: string;
  count: number;
  avg_price_inr: number;
  avg_price_formatted: string;
  avg_price_per_sqft_inr: number;
}

export interface CitiesResponse {
  cities: CityAnalytics[];
  localities: LocalityAnalytics[];
  source_label?: string;
}

export interface PriceDistributionResponse {
  bins: { bin_start_inr: number; bin_end_inr: number; label: string; count: number }[];
  property_types: { property_type: string; count: number; avg_price_inr: number; avg_price_formatted: string }[];
  mean_inr?: number;
  median_inr?: number;
  source_label?: string;
}

export interface AdminOverview {
  users: { total: number; active: number; admins: number; standard: number };
  predictions: {
    total: number;
    average_predicted_price_inr: number | null;
    average_predicted_price_formatted: string | null;
    top_cities: { city: string; count: number }[];
  };
  dataset: {
    count: number;
    active: {
      id: number;
      filename: string;
      source_label: string;
      source_tag: string;
      n_records: number;
      n_columns: number;
    } | null;
  };
  models: {
    versions: number;
    production: { version: number; algorithm: string; trained_at: string | null; r2: number | null } | null;
  };
  training: {
    total_jobs: number;
    failed_jobs: number;
    recent: {
      id: number;
      status: string;
      triggered_by: string | null;
      started_at: string | null;
      finished_at: string | null;
      error: string | null;
    }[];
  };
  health: { status: string; model_available: boolean };
}

export interface AdminUser {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface AdminUsersResponse {
  items: AdminUser[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface AuditLogEntry {
  id: number;
  action: string;
  resource: string | null;
  resource_id: string | null;
  detail: Record<string, unknown> | null;
  created_at: string | null;
  user_email: string | null;
}

export interface HealthStatus {
  status: string;
  app: string;
  version: string;
  environment: string;
  database: string;
  database_engine: string;
  model_available: boolean;
  model_version: number | null;
  timestamp: string;
}
