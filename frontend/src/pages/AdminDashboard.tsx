import { useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  Database,
  HeartPulse,
  Search,
  ShieldCheck,
  TrendingUp,
  Users,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { Tabs } from "@/components/ui/tabs";
import { StatCard } from "@/components/ui/stat-card";
import { CardSkeleton, TableSkeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Pagination } from "@/pages/Explorer";
import { useFetch } from "@/hooks/useFetch";
import { useDebounced } from "@/hooks/useDebounced";
import { adminApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatDateTime, formatNumber } from "@/lib/format";
import type { AdminUser } from "@/types";

const PAGE_SIZE = 15;

export default function AdminDashboard() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Administration"
        description="System-wide users, dataset, model and training-job oversight. Restricted to administrators."
        actions={<Badge variant="secondary"><ShieldCheck className="h-3 w-3" /> Admin area</Badge>}
      />

      <Tabs
        items={[
          { value: "overview", label: "Overview", icon: <Activity className="h-4 w-4" />, content: <OverviewTab /> },
          { value: "users", label: "Users", icon: <Users className="h-4 w-4" />, content: <UsersTab /> },
          { value: "audit", label: "Audit trail", icon: <Search className="h-4 w-4" />, content: <AuditTab /> },
        ]}
      />
    </div>
  );
}

function OverviewTab() {
  const overview = useFetch(adminApi.overview);

  if (overview.error) {
    return <ErrorState message={overview.error} action={<Button onClick={overview.reload}>Retry</Button>} />;
  }
  if (overview.loading || !overview.data) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    );
  }

  const data = overview.data;

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total users" value={formatNumber(data.users.total)} hint={`${formatNumber(data.users.admins)} admin · ${formatNumber(data.users.standard)} standard`} icon={<Users className="h-5 w-5" />} />
        <StatCard label="Active users" value={formatNumber(data.users.active)} icon={<Activity className="h-5 w-5" />} />
        <StatCard label="Total predictions" value={formatNumber(data.predictions.total)} hint={data.predictions.average_predicted_price_formatted ? `Avg ${data.predictions.average_predicted_price_formatted}` : undefined} icon={<TrendingUp className="h-5 w-5" />} />
        <StatCard label="Model versions" value={formatNumber(data.models.versions)} hint={data.models.production ? `Production v${data.models.production.version}` : "No production model"} icon={<Database className="h-5 w-5" />} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <HeartPulse className="h-4 w-4 text-primary" /> Application health
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <Row label="Status" value={<Badge variant={data.health.status === "ok" ? "success" : "destructive"}>{data.health.status}</Badge>} />
            <Row label="Model available" value={<Badge variant={data.health.model_available ? "success" : "warning"}>{data.health.model_available ? "Yes" : "No"}</Badge>} />
            <Row label="Active dataset" value={data.dataset.active ? data.dataset.active.filename : "—"} />
            <Row label="Dataset records" value={data.dataset.active ? formatNumber(data.dataset.active.n_records) : "—"} />
            <Row label="Dataset source" value={data.dataset.active?.source_label ?? "—"} />
            <Row label="Training jobs" value={`${formatNumber(data.training.total_jobs)} (${formatNumber(data.training.failed_jobs)} failed)`} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Production model</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {data.models.production ? (
              <>
                <Row label="Version" value={`v${data.models.production.version}`} />
                <Row label="Algorithm" value={data.models.production.algorithm} />
                <Row label="Trained at" value={formatDateTime(data.models.production.trained_at)} />
                <Row
                  label="Test R²"
                  value={data.models.production.r2 != null ? data.models.production.r2.toFixed(4) : "—"}
                />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">No production model has been trained yet.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Top cities by predictions</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            {data.predictions.top_cities.length > 0 ? (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>City</TableHead>
                    <TableHead>Predictions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.predictions.top_cities.map((row) => (
                    <TableRow key={row.city}>
                      <TableCell className="font-medium">{row.city}</TableCell>
                      <TableCell>{formatNumber(row.count)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : (
              <EmptyState title="No predictions yet" />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent training jobs</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            {data.training.recent.length > 0 ? (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Status</TableHead>
                    <TableHead>Triggered by</TableHead>
                    <TableHead>Started</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.training.recent.map((job) => (
                    <TableRow key={job.id}>
                      <TableCell>
                        <Badge
                          variant={
                            job.status === "completed" ? "success" : job.status === "failed" ? "destructive" : "warning"
                          }
                        >
                          {job.status}
                        </Badge>
                      </TableCell>
                      <TableCell>{job.triggered_by ?? "—"}</TableCell>
                      <TableCell className="text-muted-foreground">{formatDateTime(job.started_at)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : (
              <EmptyState title="No training jobs recorded" />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function UsersTab() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);
  const debouncedSearch = useDebounced(search, 350);

  const users = useFetch(
    () => adminApi.users({ page, page_size: PAGE_SIZE, search: debouncedSearch || undefined }),
    [page, debouncedSearch],
  );

  const update = async (user: AdminUser, patch: { role?: string; is_active?: boolean }) => {
    setBusyId(user.id);
    try {
      await adminApi.updateUser(user.id, patch);
      toast.success("User updated.");
      users.reload();
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <Card>
      <CardHeader className="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle className="flex items-center gap-2">
          <Users className="h-4 w-4 text-primary" /> User management
          {users.data && <Badge variant="muted">{formatNumber(users.data.total)}</Badge>}
        </CardTitle>
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="w-64 pl-9"
            placeholder="Search name or email…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {users.error ? (
          <ErrorState message={users.error} action={<Button onClick={users.reload}>Retry</Button>} />
        ) : users.loading ? (
          <TableSkeleton rows={8} cols={6} />
        ) : users.data && users.data.items.length > 0 ? (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Last login</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {users.data.items.map((user) => (
                  <TableRow key={user.id}>
                    <TableCell className="font-medium">{user.full_name}</TableCell>
                    <TableCell className="text-muted-foreground">{user.email}</TableCell>
                    <TableCell>
                      <Select
                        value={user.role}
                        className="h-8 w-28"
                        disabled={busyId === user.id}
                        onChange={(e) => update(user, { role: e.target.value })}
                      >
                        <option value="user">user</option>
                        <option value="admin">admin</option>
                      </Select>
                    </TableCell>
                    <TableCell>
                      <Badge variant={user.is_active ? "success" : "destructive"}>
                        {user.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-muted-foreground">{formatDateTime(user.last_login_at)}</TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={busyId === user.id}
                        onClick={() => update(user, { is_active: !user.is_active })}
                      >
                        {user.is_active ? "Deactivate" : "Activate"}
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <Pagination page={users.data.page} totalPages={users.data.total_pages} onPage={setPage} />
          </>
        ) : (
          <EmptyState title="No users found" />
        )}
      </CardContent>
    </Card>
  );
}

function AuditTab() {
  const [action, setAction] = useState("");
  const logs = useFetch(() => adminApi.auditLogs({ limit: 100, action: action || undefined }), [action]);
  const actions = useFetch(adminApi.auditActions);

  return (
    <Card>
      <CardHeader className="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle className="flex items-center gap-2">
          <Search className="h-4 w-4 text-primary" /> Audit trail
        </CardTitle>
        <Select value={action} onChange={(e) => setAction(e.target.value)} className="w-64">
          <option value="">All actions</option>
          {(actions.data?.actions ?? []).map((item) => (
            <option key={item} value={item}>{item}</option>
          ))}
        </Select>
      </CardHeader>
      <CardContent className="pt-0">
        {logs.error ? (
          <ErrorState message={logs.error} action={<Button onClick={logs.reload}>Retry</Button>} />
        ) : logs.loading ? (
          <TableSkeleton rows={8} cols={4} />
        ) : logs.data && Array.isArray(logs.data.items) && logs.data.items.length > 0 ? (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Action</TableHead>
                <TableHead>User</TableHead>
                <TableHead>Resource</TableHead>
                <TableHead>When</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {logs.data.items.map((entry: { id: number; action: string; user_email: string | null; resource: string | null; resource_id: string | null; created_at: string | null }) => (
                <TableRow key={entry.id}>
                  <TableCell className="font-mono text-xs font-medium">{entry.action}</TableCell>
                  <TableCell>{entry.user_email ?? "system"}</TableCell>
                  <TableCell className="text-muted-foreground">
                    {entry.resource ?? "—"}
                    {entry.resource_id ? ` #${entry.resource_id}` : ""}
                  </TableCell>
                  <TableCell className="text-muted-foreground">{formatDateTime(entry.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ) : (
          <EmptyState title="No audit events" description="Administrative and authentication events appear here." />
        )}
      </CardContent>
    </Card>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-border/60 pb-1.5 last:border-0">
      <span className="text-xs uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className="truncate font-medium">{value}</span>
    </div>
  );
}
