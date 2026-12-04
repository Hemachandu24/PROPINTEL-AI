import { useMemo, useState } from "react";
import { Building2, Filter, MapPinned, Search } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { CardSkeleton, ChartSkeleton, TableSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CityPriceChart } from "@/components/charts";
import { SourceBadge } from "@/components/common/DisclaimerNote";
import { useFetch } from "@/hooks/useFetch";
import { useDebounced } from "@/hooks/useDebounced";
import { analyticsApi, datasetApi } from "@/services/api";
import { formatINR, formatNumber } from "@/lib/format";

const PAGE_SIZE = 15;

interface Filters {
  city: string;
  locality: string;
  property_type: string;
  min_price: string;
  max_price: string;
  search: string;
  page: number;
}

const EMPTY_FILTERS: Filters = {
  city: "",
  locality: "",
  property_type: "",
  min_price: "",
  max_price: "",
  search: "",
  page: 1,
};

export default function Explorer() {
  const options = useFetch(datasetApi.options);
  const cities = useFetch(analyticsApi.cities);
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const debouncedSearch = useDebounced(filters.search, 350);

  const rowsParams = useMemo(
    () => ({
      page: filters.page,
      page_size: PAGE_SIZE,
      search: debouncedSearch || undefined,
      city: filters.city || undefined,
      locality: filters.locality || undefined,
      property_type: filters.property_type || undefined,
      min_price: filters.min_price ? Number(filters.min_price) : undefined,
      max_price: filters.max_price ? Number(filters.max_price) : undefined,
    }),
    [filters.page, filters.city, filters.locality, filters.property_type, filters.min_price, filters.max_price, debouncedSearch],
  );

  const rows = useFetch(() => datasetApi.rows(rowsParams), [JSON.stringify(rowsParams)]);

  const update = (patch: Partial<Filters>) =>
    setFilters((prev) => ({ ...prev, ...patch, page: patch.page ?? 1 }));

  const localities = filters.city ? options.data?.localities_by_city?.[filters.city] ?? [] : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Indian Real Estate Explorer"
        description="Explore only the cities, localities and property types present in the loaded dataset."
        actions={<SourceBadge source={options.data?.source_label} />}
      />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-primary" /> Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          {options.loading ? (
            <CardSkeleton />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
              <div>
                <Label htmlFor="filter-city">City</Label>
                <Select
                  id="filter-city"
                  value={filters.city}
                  onChange={(e) => update({ city: e.target.value, locality: "" })}
                >
                  <option value="">All cities</option>
                  {(options.data?.cities ?? []).map((city) => (
                    <option key={city} value={city}>{city}</option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="filter-locality">Locality</Label>
                <Select
                  id="filter-locality"
                  value={filters.locality}
                  disabled={!filters.city || localities.length === 0}
                  onChange={(e) => update({ locality: e.target.value })}
                >
                  <option value="">{filters.city ? "All localities" : "Select a city"}</option>
                  {localities.map((locality) => (
                    <option key={locality} value={locality}>{locality}</option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="filter-type">Property type</Label>
                <Select
                  id="filter-type"
                  value={filters.property_type}
                  onChange={(e) => update({ property_type: e.target.value })}
                >
                  <option value="">All types</option>
                  {(options.data?.property_types ?? []).map((type) => (
                    <option key={type} value={type}>{type}</option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="filter-min">Min price (₹)</Label>
                <Input
                  id="filter-min"
                  type="number"
                  inputMode="numeric"
                  placeholder="e.g. 5000000"
                  value={filters.min_price}
                  onChange={(e) => update({ min_price: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="filter-max">Max price (₹)</Label>
                <Input
                  id="filter-max"
                  type="number"
                  inputMode="numeric"
                  placeholder="e.g. 20000000"
                  value={filters.max_price}
                  onChange={(e) => update({ max_price: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="filter-search">Search</Label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    id="filter-search"
                    className="pl-9"
                    placeholder="City, locality, type…"
                    value={filters.search}
                    onChange={(e) => update({ search: e.target.value })}
                  />
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-4 w-4 text-primary" /> Average price by city
            </CardTitle>
          </CardHeader>
          <CardContent>
            {cities.loading ? (
              <ChartSkeleton />
            ) : cities.data && cities.data.cities.length > 0 ? (
              <CityPriceChart data={cities.data.cities} metric="avg" />
            ) : (
              <p className="text-sm text-muted-foreground">No city analytics available.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MapPinned className="h-4 w-4 text-primary" /> Average price per sq ft
            </CardTitle>
          </CardHeader>
          <CardContent>
            {cities.loading ? (
              <ChartSkeleton />
            ) : cities.data && cities.data.cities.length > 0 ? (
              <CityPriceChart data={cities.data.cities} metric="ppsf" />
            ) : (
              <p className="text-sm text-muted-foreground">No city analytics available.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>City-wise summary</CardTitle>
          <p className="text-sm text-muted-foreground">
            All aggregates are computed from the records actually present in the dataset.
          </p>
        </CardHeader>
        <CardContent className="pt-0">
          {cities.loading ? (
            <TableSkeleton rows={5} cols={6} />
          ) : cities.data && cities.data.cities.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>City</TableHead>
                  <TableHead>Records</TableHead>
                  <TableHead>Avg price</TableHead>
                  <TableHead>Median price</TableHead>
                  <TableHead>Avg price / sq ft</TableHead>
                  <TableHead>Avg area (sq ft)</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {cities.data.cities.map((city) => (
                  <TableRow key={city.city}>
                    <TableCell className="font-medium">{city.city}</TableCell>
                    <TableCell>{formatNumber(city.count)}</TableCell>
                    <TableCell>{city.avg_price_formatted}</TableCell>
                    <TableCell>{formatINR(city.median_price_inr)}</TableCell>
                    <TableCell>{formatINR(city.avg_price_per_sqft_inr)}</TableCell>
                    <TableCell>{formatNumber(city.avg_area_sqft)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <EmptyState title="No city data" description="The dataset contains no city records." />
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle>Property dataset</CardTitle>
          {rows.data && (
            <Badge variant="muted">{formatNumber(rows.data.total)} matching records</Badge>
          )}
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
                    <TableHead>City</TableHead>
                    <TableHead>Locality</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Area (sq ft)</TableHead>
                    <TableHead>Bedrooms</TableHead>
                    <TableHead>Price</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rows.data.rows.map((row, index) => (
                    <TableRow key={index}>
                      <TableCell className="font-medium">{String(row.city ?? "—")}</TableCell>
                      <TableCell className="text-muted-foreground">{String(row.locality ?? "—")}</TableCell>
                      <TableCell>{String(row.property_type ?? "—")}</TableCell>
                      <TableCell>{formatNumber(Number(row.area_sqft))}</TableCell>
                      <TableCell>{row.bedrooms != null ? String(row.bedrooms) : "—"}</TableCell>
                      <TableCell className="font-semibold text-primary">
                        {row.price_inr != null ? formatINR(Number(row.price_inr)) : "—"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Pagination
                page={rows.data.page}
                totalPages={rows.data.total_pages}
                onPage={(page) => setFilters((prev) => ({ ...prev, page }))}
              />
            </>
          ) : (
            <EmptyState
              title="No matching records"
              description="Adjust the filters or clear the search to see dataset rows."
              action={
                <Button variant="outline" onClick={() => setFilters(EMPTY_FILTERS)}>
                  Clear filters
                </Button>
              }
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export function Pagination({
  page,
  totalPages,
  onPage,
}: {
  page: number;
  totalPages: number;
  onPage: (page: number) => void;
}) {
  return (
    <div className="mt-4 flex items-center justify-between gap-3">
      <p className="text-xs text-muted-foreground">
        Page {page} of {totalPages}
      </p>
      <div className="flex gap-2">
        <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          Previous
        </Button>
        <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => onPage(page + 1)}>
          Next
        </Button>
      </div>
    </div>
  );
}
