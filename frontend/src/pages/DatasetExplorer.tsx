import { useRef, useState } from "react";
import { toast } from "sonner";
import {
  AlertCircle,
  CheckCircle2,
  Columns3,
  Database,
  FileSpreadsheet,
  Search,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select } from "@/components/ui/input";
import { Tabs } from "@/components/ui/tabs";
import { CardSkeleton, TableSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { SourceBadge } from "@/components/common/DisclaimerNote";
import { Pagination } from "@/pages/Explorer";
import { useFetch } from "@/hooks/useFetch";
import { useDebounced } from "@/hooks/useDebounced";
import { useAuth } from "@/contexts/AuthContext";
import { datasetApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import type { DatasetSummary, ValidationResult } from "@/types";

const CANONICAL_COLUMNS = [
  "city",
  "locality",
  "property_type",
  "area_sqft",
  "bedrooms",
  "bathrooms",
  "balconies",
  "age_years",
  "furnishing_status",
  "parking",
  "price_inr",
];

const PAGE_SIZE = 20;

export default function DatasetExplorer() {
  const { isAdmin } = useAuth();
  const summary = useFetch(datasetApi.summary);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounced(search, 350);

  const rows = useFetch(
    () => datasetApi.rows({ page, page_size: PAGE_SIZE, search: debouncedSearch || undefined }),
    [page, debouncedSearch],
  );

  const columns = summary.data?.columns ?? [];

  const previewTab = (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>Dataset preview</CardTitle>
        <div className="relative w-full max-w-xs">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-9"
            placeholder="Search any column…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {rows.error ? (
          <ErrorState message={rows.error} action={<Button onClick={rows.reload}>Retry</Button>} />
        ) : rows.loading ? (
          <TableSkeleton rows={8} cols={6} />
        ) : rows.data && rows.data.rows.length > 0 ? (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  {Object.keys(rows.data.rows[0]).slice(0, 8).map((key) => (
                    <TableHead key={key}>{key}</TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.data.rows.map((row, index) => (
                  <TableRow key={index}>
                    {Object.keys(row).slice(0, 8).map((key) => (
                      <TableCell key={key}>
                        {row[key] === null || row[key] === undefined || row[key] === ""
                          ? "—"
                          : typeof row[key] === "number"
                            ? formatNumber(row[key] as number)
                            : String(row[key])}
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <Pagination page={rows.data.page} totalPages={rows.data.total_pages} onPage={setPage} />
          </>
        ) : (
          <EmptyState title="No rows" description="No records matched the current search." />
        )}
      </CardContent>
    </Card>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dataset Explorer"
        description="Inspect the dataset the model was trained on: schema, data quality and raw records."
        actions={summary.data && <SourceBadge source={summary.data.info.source_label} />}
      />

      <Tabs
        items={[
          {
            value: "overview",
            label: "Overview",
            icon: <Database className="h-4 w-4" />,
            content: <OverviewTab summary={summary} />,
          },
          {
            value: "columns",
            label: "Columns",
            icon: <Columns3 className="h-4 w-4" />,
            content: (
              <Card>
                <CardHeader>
                  <CardTitle>Column schema &amp; data quality</CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Column</TableHead>
                        <TableHead>Type</TableHead>
                        <TableHead>Non-null</TableHead>
                        <TableHead>Missing</TableHead>
                        <TableHead>Missing %</TableHead>
                        <TableHead>Unique</TableHead>
                        <TableHead>Role</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {columns.map((column) => (
                        <TableRow key={column.name}>
                          <TableCell className="font-mono text-xs font-medium">{column.name}</TableCell>
                          <TableCell className="text-muted-foreground">{column.dtype}</TableCell>
                          <TableCell>{formatNumber(column.non_null)}</TableCell>
                          <TableCell>{formatNumber(column.missing)}</TableCell>
                          <TableCell>{column.missing_pct.toFixed(2)}%</TableCell>
                          <TableCell>{formatNumber(column.unique)}</TableCell>
                          <TableCell>
                            {column.is_target ? (
                              <Badge variant="warning">Target</Badge>
                            ) : column.is_feature ? (
                              <Badge variant="success">Feature</Badge>
                            ) : (
                              <Badge variant="muted">Unused</Badge>
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            ),
          },
          {
            value: "preview",
            label: "Preview",
            icon: <FileSpreadsheet className="h-4 w-4" />,
            content: previewTab,
          },
          ...(isAdmin
            ? [
                {
                  value: "upload",
                  label: "Upload (admin)",
                  icon: <Upload className="h-4 w-4" />,
                  content: <UploadTab onUploaded={() => { summary.reload(); rows.reload(); }} />,
                },
              ]
            : []),
        ]}
      />
    </div>
  );
}

function OverviewTab({
  summary,
}: {
  summary: {
    data: DatasetSummary | null;
    loading: boolean;
    error: string | null;
    reload: () => void;
  };
}) {
  if (summary.error) {
    return <ErrorState message={summary.error} action={<Button onClick={summary.reload}>Retry</Button>} />;
  }
  if (summary.loading || !summary.data) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    );
  }

  const { info, cleaning_report: cleaning } = summary.data;
  const missingEntries = Object.entries(cleaning.missing_values_filled ?? {});

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MiniStat label="Total records" value={formatNumber(summary.data.total_records)} />
        <MiniStat label="Total columns" value={formatNumber(summary.data.total_columns)} />
        <MiniStat label="Duplicate rows" value={formatNumber(summary.data.duplicate_rows)} />
        <MiniStat label="Missing cells" value={formatNumber(summary.data.missing_cells_total)} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Dataset information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <InfoRow label="Source" value={info.source_label ?? "—"} />
            <InfoRow label="Source tag" value={info.source_tag ?? "—"} />
            <InfoRow label="Filename" value={info.filename ?? "—"} />
            <InfoRow label="Records (final)" value={formatNumber(info.records_final ?? summary.data.total_records)} />
            <InfoRow label="Target column" value={summary.data.target.name} />
            <InfoRow
              label="Target range"
              value={
                summary.data.target.min != null && summary.data.target.max != null
                  ? `${formatNumber(summary.data.target.min)} – ${formatNumber(summary.data.target.max)}`
                  : "—"
              }
            />
            <InfoRow
              label="Target mean / median"
              value={`${formatNumber(summary.data.target.mean)} / ${formatNumber(summary.data.target.median)}`}
            />
            <InfoRow
              label="Area range (sq ft)"
              value={
                summary.data.area.min != null && summary.data.area.max != null
                  ? `${formatNumber(summary.data.area.min)} – ${formatNumber(summary.data.area.max)}`
                  : "—"
              }
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Data cleaning summary</CardTitle>
            <p className="text-sm text-muted-foreground">
              Operations applied by the reproducible preprocessing pipeline.
            </p>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <InfoRow label="Rows input" value={formatNumber(cleaning.rows_input)} />
            <InfoRow label="Rows output" value={formatNumber(cleaning.rows_output)} />
            <InfoRow label="Duplicates removed" value={formatNumber(cleaning.duplicates_removed)} />
            <InfoRow label="Outliers removed" value={formatNumber(cleaning.outliers_removed)} />
            {missingEntries.length > 0 && (
              <div className="pt-2">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Missing values filled
                </p>
                <div className="flex flex-wrap gap-2">
                  {missingEntries.map(([column, count]) => (
                    <Badge key={column} variant="muted">
                      {column}: {formatNumber(count as number)}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="flex flex-wrap gap-2">
        {(summary.data.cities ?? []).map((city) => (
          <Badge key={city} variant="outline">{city}</Badge>
        ))}
      </div>
    </div>
  );
}

function UploadTab({ onUploaded }: { onUploaded: () => void }) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [validation, setValidation] = useState<ValidationResult | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  /** Invert canonical->source into source->canonical for the editor. */
  const buildEditorState = (result: ValidationResult) => {
    const inverse: Record<string, string> = {};
    for (const source of result.detected_columns) inverse[source] = "";
    for (const [canonical, source] of Object.entries(result.column_mapping)) {
      if (source in inverse) inverse[source] = canonical;
    }
    return inverse;
  };

  const mappingPayload = () => {
    const manual: Record<string, string> = {};
    for (const [source, canonical] of Object.entries(mapping)) {
      if (canonical) manual[canonical] = source;
    }
    return Object.keys(manual).length > 0 ? manual : undefined;
  };

  const runValidation = async (target: File, useMapping: boolean) => {
    setBusy(true);
    try {
      const result = await datasetApi.validate(target, useMapping ? mappingPayload() : undefined);
      setValidation(result);
      setMapping(buildEditorState(result));
      if (result.valid) toast.success("Dataset validated successfully.");
      else toast.error("Validation found problems — see the report below.");
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  const handleFile = (selected: File | null) => {
    setFile(selected);
    setValidation(null);
    setMapping({});
    if (selected) void runValidation(selected, false);
  };

  const handleUpload = async () => {
    if (!file) return;
    setBusy(true);
    try {
      await datasetApi.upload(file, mappingPayload(), true);
      toast.success("Dataset uploaded and activated. Retrain the model to use it.");
      setFile(null);
      setValidation(null);
      if (fileInput.current) fileInput.current.value = "";
      onUploaded();
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader>
          <CardTitle>Upload a CSV dataset</CardTitle>
          <p className="text-sm text-muted-foreground">
            The file is validated before it is activated. Required canonical columns: city, area_sqft,
            price_inr.
          </p>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label htmlFor="dataset-file">CSV file</Label>
            <Input
              id="dataset-file"
              ref={fileInput}
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => handleFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <Button variant="outline" disabled={!file || busy} onClick={() => file && runValidation(file, true)}>
              Re-validate with mapping
            </Button>
            <Button
              disabled={!file || busy || !validation?.valid}
              loading={busy}
              onClick={handleUpload}
            >
              <Upload className="h-4 w-4" /> Upload &amp; activate
            </Button>
          </div>
          <div className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-xs text-muted-foreground">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
            <p>
              Uploading a dataset replaces the active dataset used for exploration. The production model
              is only replaced after a successful retrain that passes the validation gate.
            </p>
          </div>
        </CardContent>
      </Card>

      {validation && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              {validation.valid ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              ) : (
                <AlertCircle className="h-4 w-4 text-destructive" />
              )}
              Validation report
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {validation.errors.length > 0 && (
              <ul className="space-y-1 text-sm text-destructive">
                {validation.errors.map((error) => (
                  <li key={error}>• {error}</li>
                ))}
              </ul>
            )}
            {validation.warnings.length > 0 && (
              <ul className="space-y-1 text-sm text-amber-700 dark:text-amber-300">
                {validation.warnings.map((warning) => (
                  <li key={warning}>• {warning}</li>
                ))}
              </ul>
            )}
            {validation.errors.length === 0 && validation.warnings.length === 0 && (
              <p className="text-sm text-emerald-700 dark:text-emerald-300">No problems detected.</p>
            )}

            {validation.detected_columns.length > 0 && (
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Column mapping
                </p>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Source column</TableHead>
                      <TableHead>Maps to canonical field</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {validation.detected_columns.map((source) => (
                      <TableRow key={source}>
                        <TableCell className="font-mono text-xs">{source}</TableCell>
                        <TableCell>
                          <Select
                            value={mapping[source] ?? ""}
                            onChange={(e) =>
                              setMapping((prev) => ({ ...prev, [source]: e.target.value }))
                            }
                          >
                            <option value="">Ignore column</option>
                            {CANONICAL_COLUMNS.map((canonical) => (
                              <option key={canonical} value={canonical}>{canonical}</option>
                            ))}
                          </Select>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <Card className="p-5">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1.5 font-display text-2xl font-bold">{value}</p>
    </Card>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-border/60 pb-1.5 last:border-0">
      <span className="text-xs uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className="truncate font-medium" title={value}>{value}</span>
    </div>
  );
}
