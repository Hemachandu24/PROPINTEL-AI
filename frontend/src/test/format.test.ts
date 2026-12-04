import { describe, expect, it } from "vitest";
import { formatINR, formatINRCompact, formatNumber, titleCase } from "@/lib/format";

describe("formatINR", () => {
  it("uses the Indian grouping convention", () => {
    expect(formatINR(8500000)).toBe("₹85,00,000");
    expect(formatINR(100000)).toBe("₹1,00,000");
    expect(formatINR(999)).toBe("₹999");
    expect(formatINR(1000)).toBe("₹1,000");
    expect(formatINR(12345678)).toBe("₹1,23,45,678");
  });

  it("handles negative values and missing data", () => {
    expect(formatINR(-250000)).toBe("-₹2,50,000");
    expect(formatINR(null)).toBe("—");
    expect(formatINR(undefined)).toBe("—");
    expect(formatINR(Number.NaN)).toBe("—");
  });

  it("can omit the rupee symbol", () => {
    expect(formatINR(8500000, false)).toBe("85,00,000");
  });
});

describe("formatINRCompact", () => {
  it("formats crore, lakh and thousand scales", () => {
    expect(formatINRCompact(85000000)).toBe("₹8.50 Cr");
    expect(formatINRCompact(850000)).toBe("₹8.50 L");
    expect(formatINRCompact(8500)).toBe("₹8.5 K");
    expect(formatINRCompact(850)).toBe("₹850");
  });
});

describe("formatNumber", () => {
  it("formats counts with Indian separators", () => {
    expect(formatNumber(1234567)).toBe("12,34,567");
    expect(formatNumber(null)).toBe("—");
  });
});

describe("titleCase", () => {
  it("turns snake_case into readable labels", () => {
    expect(titleCase("area_sqft")).toBe("Area Sqft");
    expect(titleCase("price-inr")).toBe("Price Inr");
  });
});
