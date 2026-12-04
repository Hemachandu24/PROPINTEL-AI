import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { formatINR, formatINRCompact } from "@/lib/format";
import type {
  CoefficientRow,
  ComparisonRow,
  CityAnalytics,
  PriceDistributionResponse,
  ResidualRow,
} from "@/types";

const BRAND = "#059669";
const BRAND_DARK = "#064E3B";
const BRAND_LIGHT = "#34D399";
const GRID = "hsl(214 32% 91%)";

const axisProps = {
  tick: { fontSize: 11, fill: "hsl(215 16% 47%)" },
  axisLine: { stroke: GRID },
  tickLine: false,
};

function ChartShell({ height, children }: { height: number; children: React.ReactNode }) {
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        {children as React.ReactElement}
      </ResponsiveContainer>
    </div>
  );
}

export function PriceDistributionChart({ data }: { data: PriceDistributionResponse | null }) {
  if (!data || data.bins.length === 0) {
    return <p className="text-sm text-muted-foreground">No price data available.</p>;
  }
  const chartData = data.bins.map((bin) => ({
    name: formatINRCompact(bin.bin_start_inr),
    count: bin.count,
    range: bin.label,
  }));
  return (
    <ChartShell height={300}>
      <BarChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
        <XAxis dataKey="name" {...axisProps} interval={0} angle={-25} textAnchor="end" height={60} />
        <YAxis {...axisProps} width={48} />
        <Tooltip
          formatter={(value: number) => [value.toLocaleString("en-IN"), "Properties"]}
          labelFormatter={(label, payload) => payload?.[0]?.payload?.range ?? String(label)}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <Bar dataKey="count" fill={BRAND} radius={[6, 6, 0, 0]} maxBarSize={54} />
      </BarChart>
    </ChartShell>
  );
}

export function CityPriceChart({ data, metric = "avg" }: { data: CityAnalytics[]; metric?: "avg" | "ppsf" }) {
  if (!data.length) return <p className="text-sm text-muted-foreground">No city data available.</p>;
  const chartData = data.map((c) => ({
    name: c.city,
    value: metric === "avg" ? c.avg_price_inr : c.avg_price_per_sqft_inr,
    count: c.count,
  }));
  return (
    <ChartShell height={320}>
      <BarChart data={chartData} margin={{ top: 8, right: 12, left: 8, bottom: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
        <XAxis dataKey="name" {...axisProps} angle={-30} textAnchor="end" height={70} interval={0} />
        <YAxis {...axisProps} width={70} tickFormatter={(v: number) => formatINRCompact(v)} />
        <Tooltip
          formatter={(value: number) => [formatINR(value), metric === "avg" ? "Average price" : "Avg price / sq ft"]}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={44}>
          {chartData.map((_, index) => (
            <Cell key={index} fill={index % 2 === 0 ? BRAND : BRAND_DARK} />
          ))}
        </Bar>
      </BarChart>
    </ChartShell>
  );
}

export function ActualVsPredictedChart({ residuals }: { residuals: ResidualRow[] }) {
  if (!residuals.length) return <p className="text-sm text-muted-foreground">No evaluation data available.</p>;
  const sample = residuals.length > 400 ? residuals.filter((_, i) => i % Math.ceil(residuals.length / 400) === 0) : residuals;
  const max = Math.max(...sample.map((r) => Math.max(r.actual, r.predicted)));
  return (
    <ChartShell height={340}>
      <ScatterChart margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} />
        <XAxis
          type="number"
          dataKey="actual"
          name="Actual"
          {...axisProps}
          tickFormatter={(v: number) => formatINRCompact(v)}
        />
        <YAxis
          type="number"
          dataKey="predicted"
          name="Predicted"
          {...axisProps}
          width={70}
          tickFormatter={(v: number) => formatINRCompact(v)}
        />
        <ZAxis range={[18, 18]} />
        <Tooltip
          formatter={(value: number) => formatINR(value)}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <ReferenceLine
          segment={[
            { x: 0, y: 0 },
            { x: max, y: max },
          ]}
          stroke={BRAND_DARK}
          strokeDasharray="5 5"
        />
        <Scatter data={sample} fill={BRAND} fillOpacity={0.45} />
      </ScatterChart>
    </ChartShell>
  );
}

export function ResidualChart({ residuals }: { residuals: ResidualRow[] }) {
  if (!residuals.length) return <p className="text-sm text-muted-foreground">No residual data available.</p>;
  const sample = residuals.length > 400 ? residuals.filter((_, i) => i % Math.ceil(residuals.length / 400) === 0) : residuals;
  return (
    <ChartShell height={320}>
      <ScatterChart margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} />
        <XAxis
          type="number"
          dataKey="predicted"
          name="Predicted"
          {...axisProps}
          tickFormatter={(v: number) => formatINRCompact(v)}
        />
        <YAxis
          type="number"
          dataKey="residual"
          name="Residual"
          {...axisProps}
          width={74}
          tickFormatter={(v: number) => formatINRCompact(v)}
        />
        <ZAxis range={[18, 18]} />
        <Tooltip
          formatter={(value: number) => formatINR(value)}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <ReferenceLine y={0} stroke={BRAND} strokeWidth={2} />
        <Scatter data={sample} fill="#0F172A" fillOpacity={0.4} />
      </ScatterChart>
    </ChartShell>
  );
}

export function CoefficientChart({ coefficients }: { coefficients: CoefficientRow[] }) {
  if (!coefficients.length) return <p className="text-sm text-muted-foreground">No coefficients available.</p>;
  const top = [...coefficients]
    .sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient))
    .slice(0, 12)
    .map((c) => ({
      name: c.feature.replace("num__", "").replace("cat__", ""),
      value: c.coefficient,
    }));

  return (
    <ChartShell height={Math.max(320, top.length * 34)}>
      <BarChart data={top} layout="vertical" margin={{ top: 8, right: 24, left: 8, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} horizontal={false} />
        <XAxis type="number" {...axisProps} tickFormatter={(v: number) => formatINRCompact(v)} />
        <YAxis type="category" dataKey="name" {...axisProps} width={150} />
        <Tooltip
          formatter={(value: number) => [formatINR(value), "Coefficient"]}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <ReferenceLine x={0} stroke={GRID} />
        <Bar dataKey="value" radius={[0, 5, 5, 0]} maxBarSize={22}>
          {top.map((entry, index) => (
            <Cell key={index} fill={entry.value >= 0 ? BRAND : "#B91C1C"} />
          ))}
        </Bar>
      </BarChart>
    </ChartShell>
  );
}

export function AlgorithmComparisonChart({ comparison }: { comparison: ComparisonRow[] }) {
  if (!comparison.length) return <p className="text-sm text-muted-foreground">No comparison available.</p>;
  const data = comparison.map((row) => ({
    name: row.model.replace(" Regressor", "").replace(" Regression", ""),
    r2: Number(row.r2.toFixed(4)),
    primary: row.is_primary,
  }));
  return (
    <ChartShell height={300}>
      <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 30 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
        <XAxis dataKey="name" {...axisProps} angle={-18} textAnchor="end" height={60} interval={0} />
        <YAxis {...axisProps} width={44} domain={[0, 1]} />
        <Tooltip
          formatter={(value: number) => [value.toFixed(4), "R² (test set)"]}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <Bar dataKey="r2" radius={[6, 6, 0, 0]} maxBarSize={72}>
          {data.map((entry, index) => (
            <Cell key={index} fill={entry.primary ? BRAND_DARK : BRAND_LIGHT} />
          ))}
        </Bar>
      </BarChart>
    </ChartShell>
  );
}

export function ComparisonPriceChart({
  data,
}: {
  data: { label: string; price: number; ppsf: number | null }[];
}) {
  return (
    <ChartShell height={320}>
      <BarChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
        <XAxis dataKey="label" {...axisProps} />
        <YAxis {...axisProps} width={70} tickFormatter={(v: number) => formatINRCompact(v)} />
        <Tooltip
          formatter={(value: number) => formatINR(value)}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Bar dataKey="price" name="Estimated price" fill={BRAND} radius={[6, 6, 0, 0]} maxBarSize={64} />
      </BarChart>
    </ChartShell>
  );
}

export function PredictionTrendChart({
  data,
}: {
  data: { date: string; price: number }[];
}) {
  if (!data.length) return <p className="text-sm text-muted-foreground">No predictions yet.</p>;
  return (
    <ChartShell height={280}>
      <LineChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID} vertical={false} />
        <XAxis dataKey="date" {...axisProps} />
        <YAxis {...axisProps} width={70} tickFormatter={(v: number) => formatINRCompact(v)} />
        <Tooltip
          formatter={(value: number) => formatINR(value)}
          contentStyle={{ borderRadius: 10, border: `1px solid ${GRID}`, fontSize: 12 }}
        />
        <Line
          type="monotone"
          dataKey="price"
          stroke={BRAND}
          strokeWidth={2.5}
          dot={{ r: 3, fill: BRAND }}
          activeDot={{ r: 5 }}
        />
      </LineChart>
    </ChartShell>
  );
}
