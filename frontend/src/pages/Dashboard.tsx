import { Link } from "react-router-dom";
import {
  Activity,
  Calculator,
  Cpu,
  Database,
  IndianRupee,
  Layers,
  MapPin,
  Target,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatCard } from "@/components/ui/stat-card";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { CardSkeleton, ChartSkeleton } from "@/components/ui/skeleton";
import { SourceBadge } from "@/components/common/DisclaimerNote";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CityPriceChart, PriceDistributionChart } from "@/components/charts";
import { useFetch } from "@/hooks/useFetch";
import { analyticsApi, modelApi } from "@/services/api";
import { formatDate, formatDateTime, formatINR, formatNumber } from "@/lib/format";

export default function Dashboard() {
  const overview = useFetch(analyticsApi.overview);
  const model = useFetch(modelApi.info);
  const distribution = useFetch(analyticsApi.priceDistribution);
  const cities = useFetch(analyticsApi.cities);

  const stats = overview.data;
  const metrics = stats?.model.metrics ?? {};
  const recent = stats?.predictions?.recent ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        description="Live overview of the dataset, the deployed regression model and prediction activity."
        actions={
          <Button asChild>
            <Link to="/app/predict">
              <Calculator className="h-4 w-4" /> Predict a property
            </Link>
          </Button>
        }
      />

      {overview.error ? (
        <ErrorState message={overview.error} action={<Button onClick={overview.reload}>Retry</Button>} />
      ) : overview.loading || !stats ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <CardSkeleton key={i} />
          ))}
        </div>
      ) : (
        <>
          <SourceBadge source={stats.dataset.source_label} />

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <StatCard
              label="Dataset records"
              value={formatNumber(stats.dataset.total_records)}
              hint={stats.dataset.filename ?? "Active dataset"}
              icon={<Database className="h-5 w-5" />}
            />
            <StatCard
              label="Total predictions"
              value={formatNumber(stats.predictions?.total_predictions ?? 0)}
              hint={`${formatNumber(stats.predictions?.my_predictions ?? 0)} created by you`}
              icon={<Activity className="h-5 w-5" />}
            />
            <StatCard
              label="Average property price"
              value={stats.prices.average_price_formatted ?? formatINR(stats.prices.average_price_inr)}
              hint="Mean price across the loaded dataset"
              icon={<IndianRupee className="h-5 w-5" />}
            />
            <StatCard
              label="Model algorithm"
              value={stats.model.algorithm}
              hint={stats.model.available ? `Production version v${stats.model.version}` : "No model trained yet"}
              icon={<Cpu className="h-5 w-5" />}
            />
            <StatCard
              label="Model trained"
              value={stats.model.trained_at ? formatDate(stats.model.trained_at) : "—"}
              hint={stats.model.trained_at ? formatDateTime(stats.model.trained_at) : "Training timestamp"}
              icon={<Layers className="h-5 w-5" />}
            />
            <StatCard
              label="Test R² score"
              value={metrics.r2 != null ? Number(metrics.r2).toFixed(4) : "—"}
              hint="Coefficient of determination on the held-out test set"
              icon={<Target className="h-5 w-5" />}
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <div>
                  <CardTitle>Price distribution</CardTitle>
                  <p className="text-sm text-muted-foreground">How property prices are spread across the dataset.</p>
                </div>
              </CardHeader>
              <CardContent>
                {distribution.loading ? (
                  <ChartSkeleton height={280} />
                ) : distribution.data ? (
                  <PriceDistributionChart data={distribution.data} />
                ) : (
                  <p className="text-sm text-muted-foreground">Price distribution is unavailable.</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <MapPin className="h-4 w-4 text-primary" /> Coverage
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <p className="font-display text-3xl font-bold">{formatNumber(stats.cities_count)}</p>
                  <p className="text-sm text-muted-foreground">Cities represented in the dataset</p>
                </div>
                <div>
                  <p className="font-display text-3xl font-bold">{formatNumber(stats.localities_count)}</p>
                  <p className="text-sm text-muted-foreground">Distinct localities</p>
                </div>
                {stats.prices.average_price_per_sqft_inr != null && (
                  <div>
                    <p className="font-display text-3xl font-bold">
                      {formatINR(stats.prices.average_price_per_sqft_inr)}
                    </p>
                    <p className="text-sm text-muted-foreground">Average price per sq ft</p>
                  </div>
                )}
                <Button variant="outline" asChild className="w-full">
                  <Link to="/app/explorer">Open market explorer</Link>
                </Button>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Average price by city</CardTitle>
              <p className="text-sm text-muted-foreground">
                Computed from the loaded dataset — only cities present in the data are shown.
              </p>
            </CardHeader>
            <CardContent>
              {cities.loading ? (
                <ChartSkeleton height={320} />
              ) : cities.data && cities.data.cities.length > 0 ? (
                <CityPriceChart data={cities.data.cities} metric="avg" />
              ) : (
                <p className="text-sm text-muted-foreground">City analytics are unavailable.</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle>Recent predictions</CardTitle>
              <Button variant="ghost" size="sm" asChild>
                <Link to="/app/history">View all</Link>
              </Button>
            </CardHeader>
            <CardContent className="pt-0">
              {recent.length === 0 ? (
                <EmptyState
                  title="No predictions yet"
                  description="Run your first valuation to see it appear here."
                  action={
                    <Button asChild>
                      <Link to="/app/predict">Predict a property</Link>
                    </Button>
                  }
                />
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>City</TableHead>
                      <TableHead>Locality</TableHead>
                      <TableHead>Area (sq ft)</TableHead>
                      <TableHead>Estimated price</TableHead>
                      <TableHead>When</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {recent.map((row) => (
                      <TableRow key={row.id}>
                        <TableCell className="font-medium">{row.city}</TableCell>
                        <TableCell className="text-muted-foreground">{row.locality ?? "—"}</TableCell>
                        <TableCell>{formatNumber(row.area_sqft)}</TableCell>
                        <TableCell className="font-semibold text-primary">
                          {row.predicted_price_formatted}
                        </TableCell>
                        <TableCell className="text-muted-foreground">{formatDateTime(row.created_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>

          {model.data && model.data.metrics && (
            <Card>
              <CardHeader>
                <CardTitle>Model evaluation summary</CardTitle>
                <p className="text-sm text-muted-foreground">
                  Reported directly from the trained pipeline's held-out test evaluation.
                </p>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <MetricTile label="MAE" value={formatINR(model.data.metrics.mae ?? null)} />
                <MetricTile label="RMSE" value={formatINR(model.data.metrics.rmse ?? null)} />
                <MetricTile
                  label="R²"
                  value={model.data.metrics.r2 != null ? Number(model.data.metrics.r2).toFixed(4) : "—"}
                />
                <MetricTile label="Training rows" value={formatNumber(model.data.n_train ?? 0)} />
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  );
}

function MetricTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-muted/40 p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1 font-display text-lg font-bold">{value}</p>
    </div>
  );
}
