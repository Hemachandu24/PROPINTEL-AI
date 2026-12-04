import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { PredictionResult } from "@/components/prediction/PredictionResult";
import type { PredictionResponse } from "@/types";

const RESULT: PredictionResponse = {
  prediction_id: 42,
  predicted_price_inr: 16483698,
  predicted_price_formatted: "₹1,64,83,698",
  price_per_sqft_inr: 11368,
  price_per_sqft_formatted: "₹11,368",
  input_features: { city: "Bengaluru", area_sqft: 1450, bedrooms: 3 },
  model: {
    name: "Multiple Linear Regression",
    estimator: "LinearRegression",
    version: 3,
    trained_at: "2026-01-01T00:00:00Z",
    r2: 0.8609,
  },
  metrics: { r2: 0.8609 },
  data_source: "SYNTHETIC demo dataset",
  predicted_at: "2026-01-02T10:00:00Z",
  disclaimer: "Statistical estimate. Not a certified appraisal.",
};

describe("PredictionResult", () => {
  it("renders the model's predicted price and per-sqft value", () => {
    render(<PredictionResult result={RESULT} />);

    expect(screen.getByTestId("predicted-price")).toHaveTextContent("₹1,64,83,698");
    expect(screen.getByText(/₹11,368 \/ sq ft/)).toBeInTheDocument();
  });

  it("shows the model name, version and R² from the response", () => {
    render(<PredictionResult result={RESULT} />);

    expect(screen.getByText("Multiple Linear Regression")).toBeInTheDocument();
    expect(screen.getByText("Version v3")).toBeInTheDocument();
    expect(screen.getByText("0.8609")).toBeInTheDocument();
  });

  it("renders the backend disclaimer verbatim", () => {
    render(<PredictionResult result={RESULT} />);
    expect(screen.getByText(/Not a certified appraisal/)).toBeInTheDocument();
  });

  it("offers a PDF download when a prediction was saved", async () => {
    const onDownload = vi.fn();
    render(<PredictionResult result={RESULT} onDownload={onDownload} />);
    expect(screen.getByRole("button", { name: /download valuation report/i })).toBeInTheDocument();
  });

  it("hides the download button for unsaved predictions", () => {
    render(<PredictionResult result={{ ...RESULT, prediction_id: null }} onDownload={vi.fn()} />);
    expect(screen.queryByRole("button", { name: /download valuation report/i })).not.toBeInTheDocument();
  });
});
