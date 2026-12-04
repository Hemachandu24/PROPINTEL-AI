import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Calculator,
  Database,
  FlaskConical,
  GitCompareArrows,
  History,
  LayoutDashboard,
  MapPinned,
  ShieldCheck,
  UserCircle,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { cn } from "@/lib/utils";
import { Logo } from "@/components/layout/Logo";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  end?: boolean;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/predict", label: "Predict Price", icon: Calculator },
  { to: "/app/compare", label: "Compare", icon: GitCompareArrows },
  { to: "/app/explorer", label: "Market Explorer", icon: MapPinned },
  { to: "/app/dataset", label: "Dataset Explorer", icon: Database },
  { to: "/app/ml-lab", label: "ML Laboratory", icon: FlaskConical },
  { to: "/app/history", label: "Prediction History", icon: History },
  { to: "/app/profile", label: "Profile", icon: UserCircle },
  { to: "/app/admin", label: "Admin", icon: ShieldCheck, adminOnly: true },
];

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const { isAdmin } = useAuth();
  const items = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin);

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center border-b border-border px-5">
        <Logo />
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={onNavigate}
            className={({ isActive }) =>
              cn(
                "group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all",
                isActive
                  ? "bg-primary/10 text-primary shadow-sm"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )
            }
          >
            <item.icon className="h-[18px] w-[18px] shrink-0" strokeWidth={2.1} />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-border p-4">
        <div className="rounded-lg bg-muted/60 p-3">
          <p className="flex items-center gap-2 text-xs font-semibold text-foreground">
            <BarChart3 className="h-3.5 w-3.5 text-primary" />
            Multiple Linear Regression
          </p>
          <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground">
            Primary prediction model. Metrics are computed on a held-out test split.
          </p>
        </div>
      </div>
    </div>
  );
}
