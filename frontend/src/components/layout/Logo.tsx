import { Building2 } from "lucide-react";
import { cn } from "@/lib/utils";

export function Logo({
  className,
  showText = true,
  size = "md",
}: {
  className?: string;
  showText?: boolean;
  size?: "sm" | "md" | "lg";
}) {
  const box = size === "lg" ? "h-11 w-11" : size === "sm" ? "h-8 w-8" : "h-9 w-9";
  const title = size === "lg" ? "text-xl" : "text-lg";

  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <div
        className={cn(
          "flex items-center justify-center rounded-xl bg-secondary text-brand-light shadow-sm",
          box,
        )}
      >
        <Building2 className={size === "lg" ? "h-6 w-6" : "h-5 w-5"} strokeWidth={2.4} />
      </div>
      {showText && (
        <div className="leading-none">
          <span className={cn("font-display font-bold tracking-tight text-foreground", title)}>
            PROPINTEL<span className="text-primary"> AI</span>
          </span>
        </div>
      )}
    </div>
  );
}
