import { useState } from "react";
import { toast } from "sonner";
import { FlaskConical, Play, RefreshCw, Target } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs } from "@/components/ui/tabs";
import { CardSkeleton, ChartSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  ActualVsPredictedChart,
  AlgorithmComparisonChart,
  CoefficientChart,
  PriceDistributionChart,
  ResidualChart,
} from "@/components/charts";
import { useFetch } from "@/hooks/useFetch";
import { useAuth } from "@/contexts/AuthContext";
import { analyticsApi, modelApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatDateTime, formatINR, formatNumber } from "@/lib/format";

export default function MLLab() {
  const { isAdmin } = useAuth();
  const info = useFetch(modelApi.info);
  const metrics = useFetch(modelApi.metrics);
  const distribution = useFetch(analyticsApi.priceDistribution);
  const [training, setTraining] = useState(false);

  const handleRetrain = async () => {
    setTraining(true);
    try {
      const result = await modelApi.train({ promote: true, run_comparison: true });
      toast.success(result.message ?? "Training complete.");
      info.reload();
      metrics.reload();
      distribution.reload();
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setTraining(false);
    }
  };

  const m = metrics.data;
  const modelMetrics = m?.metrics ?? {};

  const evaluationTab = (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <Metric label="MAE" value={formatINR(modelMetrics.mae ?? null)} />
        <Metric label="MSE" value={modelMetrics.mse != null ? modelMetrics.mse.toExponential(3) : "—"} />
        <Metric label="RMSE" value={formatINR(modelMetrics.rmse ?? null)} />
        <Metric label="R² score" value={modelMetrics.r2 != null ? modelMetrics.r2.toFixed(4) : "—"} />
        <Metric
          label="CV R² (mean)"
          value={m?.cross_validation.r2_mean != null ? Number(m.cross_validation.r2_mean).toFixed(4) : "—"}
        />
        <Metric
          label="CV R² (std)"
          value={m?.cross_validation.r2_std != null ? `± ${Number(m.cross_validation.r2_std).toFixed(4)}` : "—"}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Cross-validation results</CardTitle>
          <p className="text-sm text-muted-foreground">
            {m?.cross_validation.folds ?? "—"}-fold cross-validation on the training split.
          </p>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <InfoTile
            label="Folds"
            value={m?.cross_validation.folds != null ? String(m.cross_validation.folds) : "—"}
          />
          <InfoTile
            label="RMSE (mean)"
            value={m?.cross_validation.rmse_mean != null ? formatINR(m.cross_validation.rmse_mean) : "—"}
          />
          <InfoTile
            label="RMSE (std)"
            value={m?.cross_validation.rmse_std != null ? `± ${formatINR(m.cross_validation.rmse_std)}` : "—"}
          />
          <InfoTile label="Intercept" value={m?.intercept != null ? formatINR(m.intercept) : "—"} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Algorithm comparison (academic)</CardTitle>
          <p className="text-sm text-muted-foreground">
            Evaluated on the same held-out test split. Multiple Linear Regression remains the deployed
            primary model.
          </p>
        </CardHeader>
        <CardContent className="space-y-5">
          <AlgorithmComparisonChart comparison={m?.comparison ?? []} />
          {m && m.comparison.length > 0 && (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Model</TableHead>
                  <TableHead>MAE</TableHead>
                  <TableHead>RMSE</TableHead>
                  <TableHead>R²</TableHead>
                  <TableHead>Role</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {m.comparison.map((row) => (
                  <TableRow key={row.model}>
                    <TableCell className="font-medium">{row.model}</TableCell>
                    <TableCell>{formatINR(row.mae)}</TableCell>
                    <TableCell>{formatINR(row.rmse)}</TableCell>
                    <TableCell>{row.r2.toFixed(4)}</TableCell>
                    <TableCell>
                      {row.is_primary ? <Badge variant="success">Primary</Badge> : <Badge variant="muted">Comparison</Badge>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Actual vs predicted</CardTitle>
            <p className="text-sm text-muted-foreground">
              Each point is a held-out test observation; the dashed line is the ideal y = x.
            </p>
          </CardHeader>
          <CardContent>
            {metrics.loading ? <ChartSkeleton /> : <ActualVsPredictedChart residuals={m?.residuals ?? []} />}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Residual plot</CardTitle>
            <p className="text-sm text-muted-foreground">
              Residuals (actual − predicted) should scatter evenly around zero.
            </p>
          </CardHeader>
          <CardContent>
            {metrics.loading ? <ChartSkeleton /> : <ResidualChart residuals={m?.residuals ?? []} />}
          </CardContent>
        </Card>
      </div>
    </div>
  );

  const coefficientsTab = (
    <Card>
      <CardHeader>
        <CardTitle>Feature coefficients</CardTitle>
        <p className="text-sm text-muted-foreground">
          Coefficients describe the model's learned relationships. They do not establish causality.
        </p>
      </CardHeader>
      <CardContent className="space-y-5">
        {metrics.loading ? (
          <ChartSkeleton />
        ) : (
          <CoefficientChart coefficients={m?.coefficients ?? []} />
        )}
        {m && m.coefficients.length > 0 && (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Feature</TableHead>
                <TableHead>Coefficient (INR)</TableHead>
                <TableHead>Direction</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {m.coefficients.map((row) => (
                <TableRow key={row.feature}>
                  <TableCell className="font-mono text-xs">{row.feature}</TableCell>
                  <TableCell>{formatINR(row.coefficient)}</TableCell>
                  <TableCell>
                    <Badge variant={row.coefficient >= 0 ? "success" : "destructive"}>{row.direction}</Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Machine Learning Laboratory"
        description="Training configuration, model evaluation and explainability — every figure computed from the real dataset."
        actions={
          isAdmin ? (
            <Button onClick={handleRetrain} loading={training}>
              {!training && <Play className="h-4 w-4" />} Retrain model
            </Button>
          ) : (
            <Badge variant="muted">Retraining requires an administrator</Badge>
          )
        }
      />

      {info.error ? (
        <ErrorState message={info.error} action={<Button onClick={info.reload}>Retry</Button>} />
      ) : info.loading || !info.data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <CardSkeleton key={i} />
          ))}
        </div>
      ) : !info.data.model_available ? (
        <EmptyState
          title="No trained model available"
          description="Train the model from the ML Laboratory to populate evaluation metrics."
          action={isAdmin ? <Button onClick={handleRetrain} loading={training}>Train model</Button> : undefined}
        />
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FlaskConical className="h-4 w-4 text-primary" /> Model configuration
              </CardTitle>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <InfoTile label="Algorithm" value={info.data.algorithm ?? "—"} />
              <InfoTile label="Version" value={info.data.version != null ? `v${info.data.version}` : "—"} />
              <InfoTile label="Trained at" value={formatDateTime(info.data.trained_at)} />
              <InfoTile
                label="Training duration"
                value={info.data.training_duration_seconds != null ? `${info.data.training_duration_seconds.toFixed(2)} s` : "—"}
              />
              <InfoTile label="Total samples" value={formatNumber(info.data.n_samples ?? 0)} />
              <InfoTile label="Training rows" value={formatNumber(info.data.n_train ?? 0)} />
              <InfoTile label="Testing rows" value={formatNumber(info.data.n_test ?? 0)} />
              <InfoTile label="Target" value={info.data.target ?? "price_inr"} />
            </CardContent>
            <CardContent className="pt-0">
              <div className="flex flex-wrap gap-2">
                <Badge variant="muted">
                  <Target className="h-3 w-3" /> Target: {info.data.target ?? "price_inr"}
                </Badge>
                {info.data.numeric_features?.map((feature) => (
                  <Badge key={feature} variant="outline">num: {feature}</Badge>
                ))}
                {info.data.categorical_features?.map((feature) => (
                  <Badge key={feature} variant="secondary">cat: {feature}</Badge>
                ))}
              </div>
            </CardContent>
          </Card>

          <Tabs
            items={[
              { value: "evaluation", label: "Evaluation", content: evaluationTab },
              { value: "coefficients", label: "Coefficients", content: coefficientsTab },
              {
                value: "distribution",
                label: "Price distribution",
                content: (
                  <Card>
                    <CardHeader>
                      <CardTitle>Dataset price distribution</CardTitle>
                    </CardHeader>
                    <CardContent>
                      {distribution.loading ? (
                        <ChartSkeleton />
                      ) : (
                        <PriceDistributionChart data={distribution.data} />
                      )}
                    </CardContent>
                  </Card>
                ),
              },
            ]}
          />

          <div className="flex items-start gap-3 rounded-lg border border-border bg-muted/40 p-4 text-xs text-muted-foreground">
            <RefreshCw className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <p>
              A newly trained model only replaces the production model when it passes the validation gate
              (minimum R² and no significant regression versus the incumbent). Evaluation metrics are
              calculated from the held-out test split — never hard-coded.
            </p>
          </div>
        </>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <Card className="p-5">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1.5 font-display text-xl font-bold">{value}</p>
    </Card>
  );
}

function InfoTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-muted/40 p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1 break-words text-sm font-semibold">{value}</p>
    </div>
  );
}
