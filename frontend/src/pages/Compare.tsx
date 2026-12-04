import { useState } from "react";
import { toast } from "sonner";
import { GitCompareArrows, Plus, Trash2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CardSkeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PropertyForm } from "@/components/prediction/PropertyForm";
import { ComparisonPriceChart } from "@/components/charts";
import { DisclaimerNote } from "@/components/common/DisclaimerNote";
import { useFetch } from "@/hooks/useFetch";
import { datasetApi, modelApi, predictionApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatINR, formatNumber } from "@/lib/format";
import type { CompareResponse, PropertyFeatures } from "@/types";

const MAX_PROPERTIES = 3;

export default function Compare() {
  const options = useFetch(datasetApi.options);
  const features = useFetch(modelApi.features);
  const [properties, setProperties] = useState<PropertyFeatures[]>([]);
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [comparing, setComparing] = useState(false);

  const supported = features.data
    ? {
        numeric: (features.data.numeric_features ?? []) as string[],
        categorical: (features.data.categorical_features ?? []) as string[],
      }
    : undefined;

  const addProperty = (values: PropertyFeatures) => {
    if (properties.length >= MAX_PROPERTIES) {
      toast.error(`You can compare at most ${MAX_PROPERTIES} properties.`);
      return;
    }
    setProperties((prev) => [...prev, values]);
    setResult(null);
  };

  const removeProperty = (index: number) => {
    setProperties((prev) => prev.filter((_, i) => i !== index));
    setResult(null);
  };

  const handleCompare = async () => {
    if (properties.length < 2) {
      toast.error("Add at least two properties to compare.");
      return;
    }
    setComparing(true);
    try {
      const response = await predictionApi.compare({
        properties: properties.map((p, index) => ({ ...p, label: `Property ${index + 1}` })),
      });
      setResult(response);
      toast.success("Comparison complete.");
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setComparing(false);
    }
  };

  const chartData =
    result?.results.map((item) => ({
      label: item.label ?? "Property",
      price: item.predicted_price_inr,
      ppsf: item.price_per_sqft_inr,
    })) ?? [];

  const featureKeys = result?.results[0]
    ? (Object.keys(result.results[0].features) as (keyof PropertyFeatures)[])
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Property Comparison"
        description={`Compare up to ${MAX_PROPERTIES} properties using the same regression model for every valuation.`}
      />

      <div className="grid gap-5 lg:grid-cols-3">
        {properties.map((property, index) => (
          <Card key={index} className="animate-slide-up">
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle className="text-base">Property {index + 1}</CardTitle>
              <Button variant="ghost" size="icon" onClick={() => removeProperty(index)} aria-label="Remove property">
                <Trash2 className="h-4 w-4 text-destructive" />
              </Button>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <SummaryRow label="City" value={property.city} />
              <SummaryRow label="Locality" value={property.locality ?? "—"} />
              <SummaryRow label="Type" value={property.property_type ?? "—"} />
              <SummaryRow label="Area" value={`${formatNumber(property.area_sqft)} sq ft`} />
              <SummaryRow label="Bedrooms" value={property.bedrooms ?? "—"} />
              <SummaryRow label="Bathrooms" value={property.bathrooms ?? "—"} />
            </CardContent>
          </Card>
        ))}

        {properties.length < MAX_PROPERTIES && (
          <Card className="border-dashed lg:col-span-1">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Plus className="h-4 w-4 text-primary" />
                Add property {properties.length + 1}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {options.error ? (
                <ErrorState message={options.error} action={<Button onClick={options.reload}>Retry</Button>} />
              ) : options.loading ? (
                <CardSkeleton />
              ) : (
                <PropertyForm
                  options={options.data}
                  supportedFeatures={supported}
                  onSubmit={addProperty}
                  submitLabel={`Add property ${properties.length + 1}`}
                  compact
                />
              )}
            </CardContent>
          </Card>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={handleCompare} loading={comparing} disabled={properties.length < 2} size="lg">
          <GitCompareArrows className="h-4 w-4" />
          Compare {properties.length > 0 ? properties.length : ""} properties
        </Button>
        {properties.length > 0 && (
          <Button variant="outline" onClick={() => { setProperties([]); setResult(null); }}>
            Clear all
          </Button>
        )}
        <p className="text-xs text-muted-foreground">
          {properties.length} of {MAX_PROPERTIES} properties added.
        </p>
      </div>

      {result && (
        <div className="space-y-5 animate-slide-up">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <InsightTile
              label="Cheapest option"
              value={result.cheapest?.predicted_price_inr != null ? formatINR(result.cheapest.predicted_price_inr) : "—"}
              hint={result.cheapest?.label ?? undefined}
            />
            <InsightTile
              label="Most expensive"
              value={
                result.most_expensive?.predicted_price_inr != null
                  ? formatINR(result.most_expensive.predicted_price_inr)
                  : "—"
              }
              hint={result.most_expensive?.label ?? undefined}
            />
            <InsightTile
              label="Average"
              value={result.average_price_inr != null ? formatINR(result.average_price_inr) : "—"}
            />
            <InsightTile
              label="Price spread"
              value={result.spread_inr != null ? formatINR(result.spread_inr) : "—"}
            />
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Estimated price comparison</CardTitle>
              <p className="text-sm text-muted-foreground">
                Model: {result.model?.name}
                {result.model?.version != null ? ` (v${result.model.version})` : ""}
              </p>
            </CardHeader>
            <CardContent>
              <ComparisonPriceChart data={chartData} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Detailed comparison</CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Attribute</TableHead>
                    {result.results.map((item, index) => (
                      <TableHead key={index}>
                        <span className="flex items-center gap-2">
                          {item.label ?? `Property ${index + 1}`}
                          {item.is_cheapest && <Badge variant="success">Cheapest</Badge>}
                          {item.is_most_expansive && <Badge variant="warning">Premium</Badge>}
                        </span>
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow>
                    <TableCell className="font-medium">Estimated price</TableCell>
                    {result.results.map((item, index) => (
                      <TableCell key={index} className="font-semibold text-primary">
                        {item.predicted_price_formatted}
                      </TableCell>
                    ))}
                  </TableRow>
                  <TableRow>
                    <TableCell className="font-medium">Price per sq ft</TableCell>
                    {result.results.map((item, index) => (
                      <TableCell key={index}>
                        {item.price_per_sqft_formatted ?? (item.price_per_sqft_inr != null ? formatINR(item.price_per_sqft_inr) : "—")}
                      </TableCell>
                    ))}
                  </TableRow>
                  {featureKeys.map((key) => (
                    <TableRow key={String(key)}>
                      <TableCell className="font-medium capitalize">{String(key).replace(/_/g, " ")}</TableCell>
                      {result.results.map((item, index) => {
                        const value = item.features[key];
                        return (
                          <TableCell key={index}>
                            {value === null || value === undefined || value === ""
                              ? "—"
                              : typeof value === "number"
                                ? formatNumber(value)
                                : String(value)}
                          </TableCell>
                        );
                      })}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <DisclaimerNote text={result.disclaimer} />
        </div>
      )}
    </div>
  );
}

function SummaryRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-border/60 pb-1.5 last:border-0">
      <span className="text-xs uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className="font-medium">{value}</span>
    </div>
  );
}

function InsightTile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <Card className="p-5">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1.5 font-display text-xl font-bold">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted-foreground">{hint}</p>}
    </Card>
  );
}
