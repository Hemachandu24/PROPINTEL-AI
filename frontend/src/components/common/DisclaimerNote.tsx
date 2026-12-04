import { AlertTriangle, Info } from "lucide-react";
import { cn } from "@/lib/utils";

/** The valuation disclaimer returned by the backend (single source of truth). */
export function DisclaimerNote({ text, className }: { text?: string; className?: string }) {
  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-lg border border-amber-300/60 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-200",
        className,
      )}
      role="note"
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <p>
        {text ??
          "This valuation is a statistical estimate produced by a Multiple Linear Regression model trained on historical data. It is indicative only and is not a certified property appraisal."}
      </p>
    </div>
  );
}

/** Prominent, honest dataset-provenance badge (SYNTHETIC / UPLOADED / REAL). */
export function SourceBadge({ source, className }: { source?: string | null; className?: string }) {
  if (!source) return null;
  const isSynthetic = source.toUpperCase().includes("SYNTHETIC");
  return (
    <div
      className={cn(
        "inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium",
        isSynthetic
          ? "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-950/40 dark:text-amber-300"
          : "border-border bg-muted text-muted-foreground",
        className,
      )}
    >
      <Info className="h-3.5 w-3.5" />
      <span>
        Dataset source: <strong>{source}</strong>
        {isSynthetic && " — demonstration data, not real market transactions."}
      </span>
    </div>
  );
}
