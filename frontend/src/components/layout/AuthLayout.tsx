import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ShieldCheck, Sparkles, TrendingUp } from "lucide-react";
import { Logo } from "@/components/layout/Logo";

const HIGHLIGHTS = [
  {
    icon: TrendingUp,
    title: "Multiple Linear Regression",
    body: "The primary prediction model, evaluated on a held-out 20% test split.",
  },
  {
    icon: Sparkles,
    title: "Explainable valuation",
    body: "Regression coefficients, residuals and cross-validation are visible, never hard-coded.",
  },
  {
    icon: ShieldCheck,
    title: "Secure by design",
    body: "Argon2 password hashing, JWT sessions and role-based access control.",
  },
];

/** Shared split-screen shell for the authentication pages. */
export function AuthLayout({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-surface dark:bg-background">
      {/* Brand panel */}
      <div className="relative hidden w-1/2 flex-col justify-between overflow-hidden bg-secondary p-10 text-white lg:flex">
        <div className="grid-pattern absolute inset-0 opacity-20" aria-hidden />
        <div className="relative">
          <Link to="/" className="inline-flex">
            <div className="flex items-center gap-2.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/10">
                <ShieldCheck className="h-6 w-6 text-brand-light" strokeWidth={2.4} />
              </div>
              <span className="font-display text-xl font-bold tracking-tight">
                PROPINTEL<span className="text-brand-light"> AI</span>
              </span>
            </div>
          </Link>
          <h2 className="mt-14 font-display text-3xl font-bold leading-tight">
            India real estate price intelligence, powered by a real regression model.
          </h2>
          <p className="mt-4 max-w-md text-sm text-emerald-50/80">
            Train, evaluate and deploy a Multiple Linear Regression valuation engine across Indian
            cities — with every metric computed from the actual dataset.
          </p>
        </div>

        <ul className="relative space-y-5">
          {HIGHLIGHTS.map((item) => (
            <li key={item.title} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white/10">
                <item.icon className="h-[18px] w-[18px] text-brand-light" strokeWidth={2.2} />
              </span>
              <div>
                <p className="text-sm font-semibold">{item.title}</p>
                <p className="text-xs text-emerald-50/70">{item.body}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>

      {/* Form panel */}
      <div className="flex w-full flex-col items-center justify-center px-5 py-10 lg:w-1/2">
        <div className="w-full max-w-md">
          <div className="mb-8 lg:hidden">
            <Logo size="lg" />
          </div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-foreground">{title}</h1>
          <p className="mt-1.5 text-sm text-muted-foreground">{subtitle}</p>
          <div className="mt-7">{children}</div>
          {footer && <div className="mt-6 text-center text-sm text-muted-foreground">{footer}</div>}
        </div>
      </div>
    </div>
  );
}
