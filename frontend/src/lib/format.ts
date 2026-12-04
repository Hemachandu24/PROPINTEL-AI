/**
 * Indian number formatting helpers.
 *
 * Indian grouping differs from the western convention: the last three digits
 * are grouped, then every two digits (e.g. 8500000 -> 85,00,000). The backend
 * already returns formatted strings, but these helpers are used for values the
 * client computes itself (chart axes, price-per-sqft etc.).
 */

function indianGroup(value: number): string {
  const rounded = Math.round(Math.abs(value));
  const str = String(rounded);
  if (str.length <= 3) return str;
  const last3 = str.slice(-3);
  const rest = str.slice(0, -3);
  return rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + last3;
}

/** Format a rupee amount using Indian grouping, e.g. ₹85,00,000. */
export function formatINR(value: number | null | undefined, withSymbol = true): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const sign = value < 0 ? "-" : "";
  const body = indianGroup(value);
  return `${sign}${withSymbol ? "₹" : ""}${body}`;
}

/** Compact Indian currency: ₹85.0 L (lakh) / ₹8.5 Cr (crore). */
export function formatINRCompact(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";
  if (abs >= 1_00_00_000) return `${sign}₹${(abs / 1_00_00_000).toFixed(2)} Cr`;
  if (abs >= 1_00_000) return `${sign}₹${(abs / 1_00_000).toFixed(2)} L`;
  if (abs >= 1_000) return `${sign}₹${(abs / 1_000).toFixed(1)} K`;
  return `${sign}₹${Math.round(abs)}`;
}

/** Format a number with plain thousands separators (for counts/areas). */
export function formatNumber(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toLocaleString("en-IN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/** Human-readable date-time for the Asia/Kolkata (IST) locale. */
export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function titleCase(value: string): string {
  return value
    .replace(/[_-]/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}
