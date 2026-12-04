import { useState } from "react";
import { toast } from "sonner";
import { Download, History as HistoryIcon, Search, Trash2, X } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { TableSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Pagination } from "@/pages/Explorer";
import { useFetch } from "@/hooks/useFetch";
import { useDebounced } from "@/hooks/useDebounced";
import { datasetApi, predictionApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatDateTime, formatINR, formatNumber, titleCase } from "@/lib/format";
import type { PredictionRecord } from "@/types";

const PAGE_SIZE = 12;

export default function History() {
  const options = useFetch(datasetApi.options);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [detail, setDetail] = useState<PredictionRecord | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const debouncedSearch = useDebounced(search, 350);

  const list = useFetch(
    () =>
      predictionApi.list({
        page,
        page_size: PAGE_SIZE,
        search: debouncedSearch || undefined,
        city: city || undefined,
      }),
    [page, debouncedSearch, city],
  );

  const handleDelete = async (record: PredictionRecord) => {
    setBusyId(record.id);
    try {
      await predictionApi.remove(record.id);
      toast.success("Prediction deleted from your history.");
      list.reload();
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setBusyId(null);
    }
  };

  const handleDownload = async (record: PredictionRecord) => {
    setBusyId(record.id);
    try {
      const blob = await predictionApi.downloadReport(record.id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `PROPINTEL-AI-valuation-${record.id}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      toast.success("Valuation report downloaded.");
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Prediction History"
        description="Your saved valuations. Search, filter, review, download a report or delete a record."
      />

      <Card>
        <CardHeader className="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
          <CardTitle className="flex items-center gap-2">
            <HistoryIcon className="h-4 w-4 text-primary" /> Saved predictions
            {list.data && <Badge variant="muted">{formatNumber(list.data.total)}</Badge>}
          </CardTitle>
          <div className="flex flex-wrap gap-2">
            <Select
              value={city}
              onChange={(e) => {
                setCity(e.target.value);
                setPage(1);
              }}
              className="w-44"
            >
              <option value="">All cities</option>
              {(options.data?.cities ?? []).map((option) => (
                <option key={option} value={option}>{option}</option>
              ))}
            </Select>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="w-56 pl-9"
                placeholder="Search city or locality…"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {list.error ? (
            <ErrorState message={list.error} action={<Button onClick={list.reload}>Retry</Button>} />
          ) : list.loading ? (
            <TableSkeleton rows={8} cols={6} />
          ) : list.data && list.data.items.length > 0 ? (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>City</TableHead>
                    <TableHead>Locality</TableHead>
                    <TableHead>Area (sq ft)</TableHead>
                    <TableHead>Estimated price</TableHead>
                    <TableHead>Price / sq ft</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {list.data.items.map((record) => (
                    <TableRow key={record.id}>
                      <TableCell className="font-medium">{record.city}</TableCell>
                      <TableCell className="text-muted-foreground">{record.locality ?? "—"}</TableCell>
                      <TableCell>{formatNumber(record.area_sqft)}</TableCell>
                      <TableCell className="font-semibold text-primary">
                        {formatINR(record.predicted_price_inr)}
                      </TableCell>
                      <TableCell>{record.price_per_sqft_inr != null ? formatINR(record.price_per_sqft_inr) : "—"}</TableCell>
                      <TableCell className="text-muted-foreground">{formatDateTime(record.created_at)}</TableCell>
                      <TableCell>
                        <div className="flex items-center justify-end gap-1">
                          <Button variant="ghost" size="sm" onClick={() => setDetail(record)}>
                            View
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label="Download report"
                            disabled={busyId === record.id}
                            onClick={() => handleDownload(record)}
                          >
                            <Download className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label="Delete prediction"
                            disabled={busyId === record.id}
                            onClick={() => handleDelete(record)}
                          >
                            <Trash2 className="h-4 w-4 text-destructive" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Pagination page={list.data.page} totalPages={list.data.total_pages} onPage={setPage} />
            </>
          ) : (
            <EmptyState
              title="No saved predictions"
              description="Valuations you generate while signed in appear here."
            />
          )}
        </CardContent>
      </Card>

      {detail && <DetailModal record={detail} onClose={() => setDetail(null)} />}
    </div>
  );
}

function DetailModal({ record, onClose }: { record: PredictionRecord; onClose: () => void }) {
  const fields: [string, string][] = [
    ["City", record.city],
    ["Locality", record.locality ?? "—"],
    ["Property type", record.property_type ?? "—"],
    ["Area (sq ft)", formatNumber(record.area_sqft)],
    ["Bedrooms", record.bedrooms != null ? String(record.bedrooms) : "—"],
    ["Bathrooms", record.bathrooms != null ? String(record.bathrooms) : "—"],
    ["Balconies", record.balconies != null ? String(record.balconies) : "—"],
    ["Property age (years)", record.age_years != null ? String(record.age_years) : "—"],
    ["Furnishing", record.furnishing_status ?? "—"],
    ["Parking", record.parking != null ? String(record.parking) : "—"],
    ["Estimated price", formatINR(record.predicted_price_inr)],
    ["Price / sq ft", record.price_per_sqft_inr != null ? formatINR(record.price_per_sqft_inr) : "—"],
    ["Model", `${record.model_name}${record.model_version_label ? ` (${record.model_version_label})` : ""}`],
    ["Predicted at", formatDateTime(record.created_at)],
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50" onClick={onClose} />
      <Card className="relative z-10 w-full max-w-lg animate-slide-up">
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle>Prediction #{record.id}</CardTitle>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close">
            <X className="h-4 w-4" />
          </Button>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-x-6 gap-y-3">
          {fields.map(([label, value]) => (
            <div key={label}>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">{titleCase(label)}</p>
              <p className="mt-0.5 text-sm font-medium">{value}</p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
