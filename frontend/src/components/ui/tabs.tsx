import { useState } from "react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface TabItem {
  value: string;
  label: string;
  content: ReactNode;
  icon?: ReactNode;
}

export function Tabs({ items, className }: { items: TabItem[]; className?: string }) {
  const [active, setActive] = useState(items[0]?.value);
  const current = items.find((item) => item.value === active) ?? items[0];

  return (
    <div className={className}>
      <div role="tablist" className="flex flex-wrap gap-1 rounded-lg border border-border bg-muted/40 p-1">
        {items.map((item) => (
          <button
            key={item.value}
            role="tab"
            aria-selected={item.value === active}
            onClick={() => setActive(item.value)}
            className={cn(
              "inline-flex items-center gap-2 rounded-md px-3.5 py-1.5 text-sm font-medium transition-colors",
              item.value === active
                ? "bg-background text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            {item.icon}
            {item.label}
          </button>
        ))}
      </div>
      <div role="tabpanel" className="mt-6 animate-fade-in">
        {current?.content}
      </div>
    </div>
  );
}
