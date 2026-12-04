import { CalendarClock, Cpu, Download, Ruler, TrendingUp, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DisclaimerNote } from "@/components/common/DisclaimerNote";
import { formatDateTime, formatINR, titleCase } from "@/lib/format";
import type { PredictionResponse } from "@/types";

export function PredictionResult({
  result,
  onDownload,
  downloading = false,
}: {
  result: PredictionResponse;
  onDownload?: () => void;
  downloading?: boolean;
}) {
  const features = result.input_features as Record<string, unknown>;
  const rows = Object.entries(features).filter(
    ([, value]) => value !== null && value !== undefined && value !== "",
  );

  return (
    <div className="space-y-5 animate-slide-up">
      <Card className="overflow-hidden">
        <div className="brand-gradient px-6 py-7 text-white">
          <p className="text-sm font-medium text-emerald-50/90">Estimated property value</p>
          <p data-testid="predicted-price" className="mt-1 font-display text-4xl font-bold tracking-tight sm:text-5xl">
            {result.predicted_price_formatted || formatINR(result.predicted_price_inr)}
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-4 text-sm text-emerald-50/90">
            {result.price_per_sqft_formatted && (
              <span className="inline-flex items-center gap-1.5">
                <Ruler className="h-4 w-4" />
                {result.price_per_sqft_formatted} / sq ft
              </span>
            )}
            <span className="inline-flex items-center gap-1.5">
              <CalendarClock className="h-4 w-4" />
              {formatDateTime(result.predicted_at)}
            </span>
          </div>
        </div>

        <div className="grid gap-4 p-6 sm:grid-cols-3">
          <div className="rounded-lg border border-border bg-muted/40 p-4">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              <Cpu className="h-3.5 w-3.5" /> Model
            </p>
            <p className="mt-1.5 text-sm font-semibold">{result.model?.name ?? "Multiple Linear Regression"}</p>
            {result.model?.version != null && (
              <p className="text-xs text-muted-foreground">Version v{result.model.version}</p>
            )}
          </div>
          <div className="rounded-lg border border-border bg-muted/40 p-4">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              <TrendingUp className="h-3.5 w-3.5" /> Test R²
            </p>
            <p className="mt-1.5 text-sm font-semibold">
              {result.model?.r2 != null ? result.model.r2.toFixed(4) : result.metrics?.r2?.toFixed(4) ?? "—"}
            </p>
            <p className="text-xs text-muted-foreground">Held-out evaluation score</p>
          </div>
          <div className="rounded-lg border border-border bg-muted/40 p-4">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              <Wallet className="h-3.5 w-3.5" /> Data source
            </p>
            <p className="mt-1.5 text-sm font-semibold">{result.data_source}</p>
            {result.prediction_id && (
              <p className="text-xs text-muted-foreground">Saved as record #{result.prediction_id}</p>
            )}
          </div>
        </div>

        {onDownload && result.prediction_id && (
          <div className="border-t border-border px-6 py-4">
            <Button variant="outline" onClick={onDownload} loading={downloading}>
              <Download className="h-4 w-4" /> Download valuation report (PDF)
            </Button>
          </div>
        )}
      </Card>

      <Card className="p-6">
        <h3 className="font-display text-base font-semibold">Submitted property details</h3>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3 lg:grid-cols-4">
          {rows.map(([key, value]) => (
            <div key={key}>
              <dt className="text-xs uppercase tracking-wide text-muted-foreground">{titleCase(key)}</dt>
              <dd className="mt-0.5 text-sm font-medium">
                {typeof value === "number" ? value.toLocaleString("en-IN") : String(value)}
              </dd>
            </div>
          ))}
        </dl>
        <div className="mt-4 flex flex-wrap gap-2">
          <Badge variant="muted">Target: price_inr</Badge>
          <Badge variant="muted">Algorithm: Linear Regression</Badge>
        </div>
      </Card>

      <DisclaimerNote text={result.disclaimer} />
    </div>
  );
}
