import { useState } from "react";
import { toast } from "sonner";
import { Calculator, Info } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CardSkeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/empty-state";
import { PropertyForm } from "@/components/prediction/PropertyForm";
import { PredictionResult } from "@/components/prediction/PredictionResult";
import { useFetch } from "@/hooks/useFetch";
import { datasetApi, modelApi, predictionApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import type { PredictionResponse, PropertyFeatures } from "@/types";

export default function Predict() {
  const options = useFetch(datasetApi.options);
  const features = useFetch(modelApi.features);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);

  const handlePredict = async (values: PropertyFeatures) => {
    setLoading(true);
    setResult(null);
    try {
      const response = await predictionApi.predict({ ...values, save: true });
      setResult(response);
      toast.success("Valuation generated successfully.");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!result?.prediction_id) return;
    setDownloading(true);
    try {
      const blob = await predictionApi.downloadReport(result.prediction_id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `PROPINTEL-AI-valuation-${result.prediction_id}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      toast.success("Valuation report downloaded.");
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setDownloading(false);
    }
  };

  const supported = features.data
    ? {
        numeric: (features.data.numeric_features ?? []) as string[],
        categorical: (features.data.categorical_features ?? []) as string[],
      }
    : undefined;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Property Price Prediction"
        description="Enter the property characteristics supported by the trained regression model to receive a real valuation."
      />

      {result && (
        <PredictionResult result={result} onDownload={handleDownload} downloading={downloading} />
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calculator className="h-[18px] w-[18px] text-primary" /> Property details
          </CardTitle>
          <p className="text-sm text-muted-foreground">
            Only the features the model was trained on are requested. Fields without data are omitted.
          </p>
        </CardHeader>
        <CardContent>
          {options.error ? (
            <ErrorState
              message={options.error}
              action={<Button onClick={options.reload}>Retry</Button>}
            />
          ) : options.loading ? (
            <div className="space-y-4">
              <CardSkeleton />
            </div>
          ) : (
            <PropertyForm
              options={options.data}
              supportedFeatures={supported}
              onSubmit={handlePredict}
              loading={loading}
            />
          )}
        </CardContent>
      </Card>

      <div className="flex items-start gap-3 rounded-lg border border-border bg-muted/40 p-4 text-sm text-muted-foreground">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
        <div className="space-y-1">
          <p>
            Predictions are produced by loading the saved Scikit-learn pipeline and running it on your
            inputs — nothing is randomised or hard-coded.
          </p>
          {features.data && (
            <div className="flex flex-wrap gap-2 pt-1">
              <Badge variant="muted">Target: price_inr</Badge>
              <Badge variant="muted">Algorithm: {features.data.algorithm}</Badge>
              {features.data.numeric_features?.length > 0 && (
                <Badge variant="outline">Numeric: {features.data.numeric_features.join(", ")}</Badge>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
